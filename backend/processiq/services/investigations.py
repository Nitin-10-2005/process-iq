"""Durable investigation queue and evidence access checks."""

import json
import uuid

from sqlalchemy import text

from processiq.database import engine, one, rows
from processiq.services.knowledge import audit, inspect_many

MAX_ATTEMPTS = 3
TERMINAL = {"failed", "cancelled", "completed"}


def record_event(connection, identifier, kind, payload):
    connection.execute(text("""
        INSERT INTO run_events(run_id,kind,payload) VALUES(:id,:kind,CAST(:payload AS jsonb))
    """), {"id": identifier, "kind": kind, "payload": json.dumps(payload, default=str)})


def create(actor, question, mode, dataset, key, parent=None):
    config = {"mode": mode, "dataset": dataset}
    if parent:
        config["parent_investigation_id"] = parent
    with engine().begin() as connection:
        connection.execute(text("SELECT pg_advisory_xact_lock(hashtext(:owner))"), {"owner": actor.user_id})
        prior = one(connection, """
            SELECT id,question,status,config FROM agent_runs WHERE owner_id=:owner AND idempotency_key=:key
        """, {"owner": actor.user_id, "key": key})
        if prior:
            if prior["question"] != question or prior["config"] != config:
                raise ValueError("Request key belongs to a different investigation")
            return prior
        if parent:
            source = lookup(connection, parent, actor.user_id)
            if source["status"] != "completed" or source["config"]["dataset"] != dataset:
                raise ValueError("The source investigation must be completed on this dataset")
        active = one(connection, """
            SELECT count(*) AS n FROM agent_runs WHERE owner_id=:owner AND status IN ('queued','running')
        """, {"owner": actor.user_id})
        if active["n"] >= 3:
            raise ValueError("Finish or cancel an active investigation first")
        identifier = uuid.uuid4().hex
        connection.execute(text("""
            INSERT INTO agent_runs(id,owner_id,question,config,idempotency_key)
            VALUES(:id,:owner,:question,CAST(:config AS jsonb),:key)
        """), {"id": identifier, "owner": actor.user_id, "question": question,
               "config": json.dumps(config), "key": key})
        record_event(connection, identifier, "queued", {"attempt": 1})
        audit(connection, actor, "investigation.queued", identifier, {
            "mode": mode, "parent_investigation_id": parent,
        })
    return {"id": identifier, "status": "queued", "question": question, "config": config}


def list_runs(actor):
    with engine().connect() as connection:
        return rows(connection, """
            SELECT id,question,status,attempt,config,error,created_at,updated_at
            FROM agent_runs WHERE owner_id=:owner ORDER BY created_at DESC,id LIMIT 50
        """, {"owner": actor.user_id})


def lookup(connection, identifier, owner, lock=False):
    suffix = " FOR UPDATE" if lock else ""
    run = one(connection, """
        SELECT id,question,status,attempt,config,error,result,cancel_requested,created_at,updated_at
        FROM agent_runs WHERE id=:id AND owner_id=:owner
    """ + suffix, {"id": identifier, "owner": owner})
    if run is None:
        raise LookupError("Investigation unavailable")
    return run


def evidence_citations(result):
    citations = []
    for row in result.get("evidence", []):
        if row["tool"] == "search_documents":
            citations.extend(passage["citation"] for passage in row["output"])
        elif row["tool"] == "inspect_citation":
            citations.append(row["output"]["citation"])
    return citations


def readable_result(actor, result):
    if result is None:
        return None
    citations = set(evidence_citations(result))
    if citations - inspect_many(actor, citations).keys():
        return None
    return result


def get_run(actor, identifier, owner=None):
    with engine().connect() as connection:
        run = lookup(connection, identifier, owner or actor.user_id)
    if run["result"] is not None and readable_result(actor, run["result"]) is None:
        run["result"] = None
        run["evidence_unavailable"] = True
    return run


def events(actor, identifier, cursor):
    with engine().connect() as connection:
        run = lookup(connection, identifier, actor.user_id)
        entries = rows(connection, """
            SELECT id,kind,payload,created_at FROM run_events
            WHERE run_id=:id AND id>:cursor ORDER BY id LIMIT 100
        """, {"id": identifier, "cursor": cursor})
    return run["status"], entries


def command(actor, identifier, action):
    with engine().begin() as connection:
        run = lookup(connection, identifier, actor.user_id, lock=True)
        status, attempt = run["status"], run["attempt"]
        if action == "cancel" and status in {"queued", "running"}:
            if status == "queued":
                status = "cancelled"
            connection.execute(text("""
                UPDATE agent_runs SET status=:status,cancel_requested=true,updated_at=now() WHERE id=:id
            """), {"id": identifier, "status": status})
            kind = "cancel_requested" if status == "running" else "cancelled"
        elif action == "retry" and status in {"failed", "cancelled"} and attempt < MAX_ATTEMPTS:
            status, kind = "queued", "queued"
            connection.execute(text("""
                UPDATE agent_runs SET status='queued',cancel_requested=false,error=NULL,result=NULL,updated_at=now()
                WHERE id=:id
            """), {"id": identifier})
        else:
            raise ValueError("This request cannot be changed in its current state")
        record_event(connection, identifier, kind, {"attempt": attempt + (kind == "queued")})
        audit(connection, actor, "investigation." + action, identifier, {"status": status})
        return {"id": identifier, "status": status}


def workflow_link(actor, identifier, case_id, dataset):
    run = get_run(actor, identifier)
    result = run["result"]
    if run["status"] != "completed" or not result or result["abstained"] or result.get("partial"):
        raise ValueError("A completed investigation with accessible findings is required")
    if run["config"]["dataset"] != dataset or not any(
        row["tool"] in {"case_timeline", "compliance_checks"} and row["arguments"].get("case_id") == case_id
        for row in result["evidence"]
    ):
        raise ValueError("The investigation must support this item and dataset")
    return {"id": identifier, "attempt": run["attempt"], "citations": evidence_citations(result)}


def linked_workflows(actor, identifier):
    with engine().connect() as connection:
        lookup(connection, identifier, actor.user_id)
        return rows(connection, """
            SELECT id,status,created_at
            FROM workflows
            WHERE owner_id=:owner AND evidence #>> '{investigation,id}'=:id
            ORDER BY created_at DESC,id LIMIT 50
        """, {"id": identifier, "owner": actor.user_id})
