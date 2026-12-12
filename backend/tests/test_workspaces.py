"""Workspace HTTP regressions plus opt-in tests against a migrated disposable database."""

import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from processiq.api import app
from processiq.database import engine, one
from processiq.security import hash_password
from processiq.workspace_api import COOKIE
from sqlalchemy import text

ORIGIN = {"Origin": "https://testserver"}
PASSWORD = "fixture-password-for-http-tests"


def test_workflow_routes_require_database_and_same_origin(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with TestClient(app, base_url="https://testserver") as client:
        assert client.get("/api/v1/workflows").status_code == 503
        assert client.post("/api/v1/session", json={"email": "x@example.test", "password": PASSWORD},
                           headers={"Origin": "https://outside.example"}).status_code == 403


@pytest.fixture
def database(monkeypatch):
    url = os.environ.get("PROCESSIQ_TEST_DATABASE_URL", "")
    if not url:
        pytest.skip("Requires a migrated disposable PROCESSIQ_TEST_DATABASE_URL")
    monkeypatch.setenv("DATABASE_URL", url)
    engine.cache_clear()
    try:
        yield engine()
    finally:
        engine().dispose()
        engine.cache_clear()


def make_account(database, role):
    identifier = uuid4().hex
    email = f"{identifier}@example.test"
    with database.begin() as connection:
        connection.execute(text("""
            INSERT INTO app_users(id,email,password_hash,role)
            VALUES (:id,:email,:password,:role)
        """), {"id": identifier, "email": email, "password": hash_password(PASSWORD), "role": role})
    return identifier, email


def sign_in(client, email):
    result = client.post("/api/v1/session", json={"email": email, "password": PASSWORD}, headers=ORIGIN)
    assert result.status_code == 200, result.text
    assert "HttpOnly" in result.headers["set-cookie"]
    assert "Secure" in result.headers["set-cookie"]
    assert "SameSite=strict" in result.headers["set-cookie"]
    return client.cookies.get(COOKIE)


def test_review_concurrency_idempotency_and_session_revocation(database):
    analyst_id, analyst = make_account(database, "analyst")
    _, other_analyst = make_account(database, "analyst")
    _, first_manager = make_account(database, "manager")
    _, second_manager = make_account(database, "manager")
    with TestClient(app, base_url="https://testserver") as client:
        assert client.get("/api/v1/workflows").status_code == 401
        analyst_cookie = sign_in(client, analyst)
        # Independent clients model separate browser sessions.
        others = [TestClient(app, base_url="https://testserver") for _ in range(3)]
        for browser, email in zip(others, (other_analyst, first_manager, second_manager), strict=True):
            sign_in(browser, email)
        unrelated, reviewer_a, reviewer_b = others

        draft = {"template": "delay", "case_id": "DEMO-0001", "proposal": "Review recorded events",
                 "idempotency_key": str(uuid4())}
        created = client.post("/api/v1/workflows", json=draft, headers=ORIGIN)
        assert created.status_code == 200, created.text
        record = created.json()
        identifier = record["id"]
        assert record["owner_id"] == analyst_id
        assert record["evidence"]["simulation_only"] is True
        assert record["evidence"]["dataset"]["provenance"] == "synthetic"
        assert record["evidence"]["case"]["case_id"] == draft["case_id"]
        assert client.post("/api/v1/workflows", json=draft, headers=ORIGIN).json()["id"] == identifier
        conflict = client.post("/api/v1/workflows", json={**draft, "proposal": "Different"}, headers=ORIGIN)
        assert conflict.status_code == 409
        assert not unrelated.get("/api/v1/workflows").json()
        assert identifier not in {item["id"] for item in reviewer_a.get("/api/v1/workflows").json()}

        decisions = f"/api/v1/workflows/{identifier}/decisions"
        bad = {"action": "approve", "revision": 1, "idempotency_key": str(uuid4())}
        assert reviewer_a.post(decisions, json=bad, headers=ORIGIN).status_code == 404
        assert unrelated.post(decisions, json={**bad, "action": "submit"}, headers=ORIGIN).status_code == 403
        submitted = client.post(decisions, json={**bad, "action": "submit"}, headers=ORIGIN)
        assert submitted.json()["status"] == "pending_approval"
        assert client.post(decisions, json=bad, headers=ORIGIN).status_code == 403

        gate = Barrier(2)

        def approve(browser):
            body = {"action": "approve", "revision": 2, "idempotency_key": str(uuid4())}
            gate.wait(timeout=5)
            return browser, body, browser.post(decisions, json=body, headers=ORIGIN)

        with ThreadPoolExecutor(max_workers=2) as pool:
            approvals = list(pool.map(approve, [reviewer_a, reviewer_b]))
        assert sorted(response.status_code for _, _, response in approvals) == [200, 409]
        browser, body, approval = next(outcome for outcome in approvals if outcome[2].is_success)
        assert browser.post(decisions, json=body, headers=ORIGIN).json() == approval.json()
        changed = browser.post(decisions, json={**body, "revision": 1}, headers=ORIGIN)
        assert changed.status_code == 409
        simulation = browser.post(decisions, json={"action": "simulate", "revision": 3,
                                  "idempotency_key": str(uuid4())}, headers=ORIGIN)
        assert simulation.json() == {"id": identifier, "revision": 4, "status": "simulated",
                                     "simulation_only": True}
        history = client.get(f"/api/v1/workflows/{identifier}/history").json()
        assert [entry["action"] for entry in history] == ["submit", "approve", "simulate"]
        with database.connect() as connection:
            audit_count = one(connection, "SELECT count(*) AS n FROM audit_events WHERE target_id=:id",
                              {"id": identifier})
            assert audit_count["n"] == 4
        assert client.delete("/api/v1/session", headers=ORIGIN).status_code == 204
        assert client.get("/api/v1/session", headers={"Cookie": f"{COOKIE}={analyst_cookie}"}).status_code == 401


def test_investigation_queue_idempotency_and_resumable_events(database):
    _, owner_email = make_account(database, "analyst")
    _, unrelated_email = make_account(database, "manager")
    with TestClient(app, base_url="https://testserver") as owner:
        # Exercise PostgreSQL queue/event behavior with the inference worker disabled.
        app.state.worker_enabled = True
        unrelated = TestClient(app, base_url="https://testserver")
        sign_in(owner, owner_email)
        sign_in(unrelated, unrelated_email)
        draft = {"question": "Get the timeline for DEMO-0001", "mode": "analytics",
                 "idempotency_key": str(uuid4())}
        created = owner.post("/api/v1/investigations", json=draft, headers=ORIGIN)
        assert created.status_code == 202
        identifier = created.json()["id"]
        assert owner.post("/api/v1/investigations", json=draft, headers=ORIGIN).json()["id"] == identifier
        conflicting = owner.post("/api/v1/investigations", json={**draft, "mode": "policy"}, headers=ORIGIN)
        assert conflicting.status_code == 409
        path = f"/api/v1/investigations/{identifier}"
        assert unrelated.get(path).status_code == 404
        assert unrelated.get(path + "/events").status_code == 404
        assert unrelated.post(path + "/cancel", headers=ORIGIN).status_code == 404
        assert owner.post(path + "/cancel", headers=ORIGIN).json()["status"] == "cancelled"
        stream = owner.get(path + "/events")
        assert stream.status_code == 200
        cursor = next(line[4:] for line in stream.text.splitlines() if line.startswith("id: "))
        replay = owner.get(path + "/events", headers={"Last-Event-ID": cursor})
        assert '"kind": "queued"' not in replay.text
        assert '"kind": "cancelled"' in replay.text
        assert owner.post(path + "/retry", headers=ORIGIN).json()["status"] == "queued"
        assert owner.post(path + "/cancel", headers=ORIGIN).json()["status"] == "cancelled"


def test_screening_trigger_creates_idempotent_review_drafts(database):
    _, email = make_account(database, "analyst")
    with TestClient(app, base_url="https://testserver") as analyst:
        sign_in(analyst, email)
        path = "/api/v1/workflow-triggers/screening"
        expected = {row["case_id"] for row in analyst.get("/api/v1/analytics").json()["findings"]}
        first = analyst.post(path, headers=ORIGIN)
        assert first.status_code == 200, first.text
        assert first.json()["matched_items"] == len(expected)
        assert {row["case_id"] for row in first.json()["workflows"]} == expected
        assert analyst.post(path, headers=ORIGIN).json() == first.json()
        records = analyst.get("/api/v1/workflows").json()
        assert len(records) == len(expected)
        assert all(row["status"] == "draft" and row["evidence"]["trigger"] == "deterministic_screening"
                   for row in records)
