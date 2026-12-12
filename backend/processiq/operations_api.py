"""Measured evaluations and administrator-only workspace inspection."""

from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from sqlalchemy import text

from .ai.provider import OllamaProvider, ProviderError
from .database import engine, one, rows
from .services.knowledge import audit
from .workspace_api import Actor, Input, SameOrigin

router = APIRouter(prefix="/api/v1")


def administrator(actor):
    if actor.role != "admin":
        raise HTTPException(403, "Administrator role required")


@router.get("/evaluations")
def evaluations(actor: Actor):
    with engine().connect() as connection:
        return rows(connection, """
            SELECT id,kind,config,results,created_at FROM evaluation_runs
            WHERE owner_id=:owner OR :role='admin' ORDER BY created_at DESC LIMIT 25
        """, {"owner": actor.user_id, "role": actor.role})


@router.get("/administration")
def administration(actor: Actor, request: Request):
    administrator(actor)
    with engine().connect() as connection:
        accounts = rows(connection, "SELECT id,email,role,active,created_at FROM app_users ORDER BY email LIMIT 100")
        events = rows(connection, """
            SELECT id,actor_id,action,target_id,created_at FROM audit_events ORDER BY id DESC LIMIT 50
        """)
    try:
        models = [{"name": model["name"], "digest": model["digest"]}
                  for model in OllamaProvider().inventory().get("models", [])]
        ollama = "available"
    except (ValueError, ProviderError):
        models, ollama = [], "unavailable"
    return {"accounts": accounts, "events": events, "models": models, "ollama": ollama,
            "worker_enabled": request.app.state.worker_enabled, "dataset": request.app.state.meta["dataset"],
            "ingestion": request.app.state.meta["quality"]}


class Access(Input):
    role: Literal["analyst", "manager", "admin"]
    active: bool


@router.post("/administration/users/{identifier}", dependencies=[SameOrigin])
def update_access(identifier: str, body: Access, actor: Actor):
    administrator(actor)
    if identifier == actor.user_id:
        raise HTTPException(409, "Use a different administrator account to change your access")
    with engine().begin() as connection:
        connection.execute(text("SELECT pg_advisory_xact_lock(413900065)"))
        if not one(connection, "SELECT id FROM app_users WHERE id=:id AND active AND role='admin'",
                   {"id": actor.user_id}):
            raise HTTPException(403, "Administrator role required")
        changed = connection.execute(text("""
            UPDATE app_users SET role=:role,active=:active WHERE id=:id
        """), {"role": body.role, "active": body.active, "id": identifier})
        if not changed.rowcount:
            raise HTTPException(404, "Account unavailable")
        connection.execute(text("DELETE FROM sessions WHERE user_id=:id"), {"id": identifier})
        audit(connection, actor, "account.access_changed", identifier, body.model_dump())
    return body
