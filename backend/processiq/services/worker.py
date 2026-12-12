"""PostgreSQL-backed investigation worker with bounded runs and durable events."""

import json
import logging
import os
from threading import Event, Thread

from langgraph.checkpoint.postgres import PostgresSaver
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from processiq.ai.agent import GRAPH_VERSION, PROMPT_VERSION, InvestigationFailure, build_graph, initial_state
from processiq.ai.provider import OllamaProvider, ProviderError
from processiq.database import engine, one
from processiq.metrics import RUN_OUTCOMES, instrument_event
from processiq.security import Principal
from processiq.services.investigations import record_event

logger = logging.getLogger("uvicorn.error").getChild("processiq.worker")


def log_execution(identifier, attempt, kind, fields):
    logger.info("%s", json.dumps({"event": kind, "investigation_id": identifier, "attempt": attempt, **fields}))


def checkpoint_url(variable="DATABASE_URL"):
    return os.environ[variable].replace("postgresql+psycopg://", "postgresql://", 1)


def finish(job, status, result=None, error=None):
    with engine().begin() as connection:
        changed = one(connection, """
            UPDATE agent_runs
            SET status=CASE WHEN cancel_requested THEN 'cancelled' ELSE :status END,
                result=CASE WHEN cancel_requested THEN NULL ELSE CAST(:result AS jsonb) END,
                error=:error, updated_at=now()
            WHERE id=:id AND attempt=:attempt AND status='running'
            RETURNING status
        """, {"id": job["id"], "attempt": job["attempt"], "status": status,
              "result": json.dumps(result) if result is not None else None, "error": error})
        if changed:
            record_event(connection, job["id"], changed["status"], {"attempt": job["attempt"], "error": error})
    if changed:
        RUN_OUTCOMES.labels(changed["status"]).inc()
        log_execution(job["id"], job["attempt"], "investigation.finished", {"status": changed["status"]})


def run_job(job, cases, dataset, stop):
    def emit(kind, payload):
        with engine().begin() as connection:
            changed = connection.execute(text("""
                UPDATE agent_runs SET updated_at=now() WHERE id=:id AND attempt=:attempt AND status='running'
            """), {"id": job["id"], "attempt": job["attempt"]})
            if changed.rowcount:
                record_event(connection, job["id"], kind, {**payload, "attempt": job["attempt"]})
        if changed.rowcount:
            instrument_event(kind, payload)
            if kind == "model":
                log_execution(job["id"], job["attempt"], "investigation.model_turn", {
                    key: payload.get(key) for key in ("stage", "model", "latency_ms", "input_tokens",
                                                      "output_tokens", "done_reason")
                })

    def cancelled():
        if stop.is_set():
            return True
        with engine().connect() as connection:
            row = one(connection, """
                SELECT r.cancel_requested,u.active,u.role,r.status,r.attempt FROM agent_runs r
                JOIN app_users u ON u.id=r.owner_id WHERE r.id=:id
            """, {"id": job["id"]})
        return (not row or row["cancel_requested"] or not row["active"] or row["role"] != job["role"]
                or row["attempt"] != job["attempt"] or row["status"] != "running")

    try:
        if cancelled():
            raise InterruptedError("Investigation cancelled")
        if dataset != job["config"].get("dataset"):
            raise InvestigationFailure("The selected dataset changed")
        provider = OllamaProvider()
        inventory = provider.inventory()
        requested = {provider.model, provider.embedding_model, provider.embedding_model + ":latest"}
        emit("configuration", {"models": [{"name": m["name"], "digest": m["digest"]}
                                         for m in inventory.get("models", []) if m["name"] in requested],
                               "prompt_version": PROMPT_VERSION, "graph_version": GRAPH_VERSION})
        with PostgresSaver.from_conn_string(checkpoint_url()) as saver:
            graph = build_graph(provider, Principal(job["owner_id"], job["role"]), cases, emit, cancelled, saver)
            state = graph.invoke(initial_state(job["question"], job["config"]["mode"]), {
                "configurable": {"thread_id": f"{job['id']}:{job['attempt']}"},
                "recursion_limit": 20,
            })
        if cancelled():
            raise InterruptedError("Investigation cancelled")
        finish(job, "completed", state["result"])
    except InterruptedError:
        status = "failed" if stop.is_set() else "cancelled"
        finish(job, status, error="Worker stopped; retry the investigation" if stop.is_set() else None)
    except (InvestigationFailure, ProviderError) as exc:
        finish(job, "failed", error=str(exc))
    except Exception as exc:  # noqa: BLE001 - persist a sanitized terminal state at the worker boundary
        logger.error("Investigation worker failed: %s", type(exc).__name__)
        finish(job, "failed", error="Investigation could not be completed. Check local service readiness.")


def claim_job():
    with engine().begin() as connection:
        connection.execute(text("SELECT pg_advisory_xact_lock(413900064)"))
        expired = connection.execute(text("""
            UPDATE agent_runs SET status=CASE WHEN cancel_requested THEN 'cancelled' ELSE 'failed' END,
                error='Worker lease expired; explicit retry required',updated_at=now()
            WHERE status='running' AND updated_at<now()-interval '7 minutes' RETURNING id,status,attempt
        """)).mappings()
        for row in expired:
            record_event(connection, row["id"], row["status"], {"attempt": row["attempt"], "reason": "lease"})
        job = one(connection, """
            SELECT r.*,u.role FROM agent_runs r JOIN app_users u ON u.id=r.owner_id
            WHERE r.status='queued' AND NOT EXISTS (SELECT 1 FROM agent_runs WHERE status='running')
            ORDER BY r.created_at,r.id FOR UPDATE OF r SKIP LOCKED LIMIT 1
        """)
        if job:
            connection.execute(text("""
                UPDATE agent_runs SET status='running',attempt=attempt+1,updated_at=now() WHERE id=:id
            """), {"id": job["id"]})
            job["attempt"] += 1
            record_event(connection, job["id"], "running", {"attempt": job["attempt"]})
        return job


def run_worker(cases, dataset, stop):
    while not stop.is_set():
        try:
            job = claim_job()
            if job:
                run_job(job, cases, dataset, stop)
            else:
                stop.wait(0.5)
        except SQLAlchemyError:
            logger.error("Worker database operation failed")
            stop.wait(5)


def start_worker(cases, dataset):
    stop = Event()
    thread = Thread(target=run_worker, args=(cases, dataset, stop), daemon=True, name="processiq-worker")
    thread.start()
    return stop


if __name__ == "__main__":
    with PostgresSaver.from_conn_string(checkpoint_url("MIGRATION_DATABASE_URL")) as checkpointer:
        checkpointer.setup()
