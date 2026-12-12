"""Authenticated local workspace endpoints for human-reviewed simulations."""

from dataclasses import asdict
from typing import Annotated, Literal
from uuid import NAMESPACE_URL, UUID, uuid5

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from .analytics import case_summary, compliance
from .security import Principal
from .services import investigations, sessions, workflow_store
from .services.workflow import TEMPLATES

router = APIRouter(prefix="/api/v1")
COOKIE = "processiq_session"
Nonempty = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Credentials(Input):
    email: Nonempty = Field(max_length=254)
    password: str = Field(min_length=1, max_length=256)


class Draft(Input):
    template: Nonempty = Field(max_length=32)
    case_id: Nonempty = Field(max_length=150)
    proposal: Nonempty = Field(max_length=3000)
    idempotency_key: UUID
    investigation_id: UUID | None = None


class Decision(Input):
    action: Literal["submit", "approve", "reject", "simulate"]
    revision: int = Field(ge=1)
    idempotency_key: UUID


def browser_origin(request: Request):
    if request.headers.get("origin") != f"{request.url.scheme}://{request.headers.get('host')}":
        raise HTTPException(403, "Same-origin browser request required")


def require_database(request: Request):
    if not request.app.state.database_enabled:
        raise HTTPException(503, "Configure the PostgreSQL workspace to sign in")


def current_user(request: Request):
    require_database(request)
    token = request.cookies.get(COOKIE, "")
    user = sessions.resolve(token) if len(token) == 43 else None
    if not user:
        raise HTTPException(401, "Sign in to access the workspace")
    return user


Actor = Annotated[Principal, Depends(current_user)]
SameOrigin = Depends(browser_origin)


@router.post("/session", dependencies=[SameOrigin])
def login(payload: Credentials, request: Request, response: Response):
    require_database(request)
    try:
        result = sessions.authenticate(payload.email, payload.password)
    except sessions.LoginRateLimit as exc:
        raise HTTPException(429, "Login limit reached. Try again in a minute.",
                            headers={"Retry-After": "60"}) from exc
    if not result:
        raise HTTPException(401, "Invalid credentials")
    token, actor = result
    prior = request.cookies.get(COOKIE, "")
    if len(prior) == 43:
        sessions.revoke(prior)
    response.set_cookie(COOKIE, token, httponly=True, secure=True, samesite="strict",
                        max_age=sessions.SESSION_SECONDS, path="/api/v1")
    return asdict(actor)


@router.get("/session")
def session(actor: Actor):
    return asdict(actor)


@router.delete("/session", status_code=204, dependencies=[SameOrigin])
def logout(request: Request, response: Response, actor: Actor):
    sessions.revoke(request.cookies[COOKIE])
    response.delete_cookie(COOKIE, path="/api/v1", secure=True, httponly=True, samesite="strict")


@router.get("/workflow-templates")
def templates(actor: Actor):
    return TEMPLATES


@router.get("/workflows")
def workflows(actor: Actor):
    return workflow_store.list_workflows(actor)


@router.get("/workflows/summary")
def workflow_summary(actor: Actor):
    return workflow_store.pending_approvals(actor)


@router.post("/workflow-triggers/screening", dependencies=[SameOrigin])
def screening_trigger(request: Request, actor: Actor, offset: Annotated[int, Query(ge=0)] = 0):
    dataset = request.app.state.meta["dataset"]
    candidates = dict.fromkeys(finding["case_id"] for finding in request.app.state.analytics["findings"])
    drafts = []
    for case_id in list(candidates)[offset:offset + 20]:
        case = request.app.state.cases[case_id]
        snapshot = {"case": case_summary(case), "screening": compliance(case), "dataset": dataset,
                    "trigger": "deterministic_screening"}
        key = uuid5(NAMESPACE_URL, f"processiq/screening/{dataset['sha256']}/{case_id}")
        workflow = workflow_store.create(actor, "evidence", case_id, "Review recorded screening evidence.",
                                         snapshot, str(key))
        drafts.append({"id": workflow["id"], "case_id": case_id, "status": workflow["status"]})
    next_offset = offset + 20 if offset + 20 < len(candidates) else None
    return {"workflows": drafts, "matched_items": len(candidates), "next_offset": next_offset}


@router.post("/workflows", dependencies=[SameOrigin])
def create_workflow(payload: Draft, request: Request, actor: Actor):
    case = request.app.state.cases.get(payload.case_id)
    if case is None:
        raise HTTPException(404, "Item not found in the selected dataset")
    try:
        evidence = {
            "case": case_summary(case),
            "screening": compliance(case),
            "dataset": request.app.state.meta["dataset"],
        }
        if payload.investigation_id:
            evidence["investigation"] = investigations.workflow_link(
                actor, payload.investigation_id.hex, case.case_id, evidence["dataset"],
            )
        return workflow_store.create(actor, payload.template, case.case_id, payload.proposal,
                                     evidence, str(payload.idempotency_key))
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc


@router.post("/workflows/{identifier}/decisions", dependencies=[SameOrigin])
def decide(identifier: UUID, payload: Decision, actor: Actor):
    try:
        return workflow_store.act(actor, identifier.hex, payload.action, payload.revision,
                                  str(payload.idempotency_key))
    except LookupError as exc:
        raise HTTPException(404, "Workflow not found") from exc
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc


@router.get("/workflows/{identifier}/history")
def history(identifier: UUID, actor: Actor):
    try:
        return workflow_store.history(actor, identifier.hex)
    except LookupError as exc:
        raise HTTPException(404, "Workflow not found") from exc
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from exc


@router.get("/workflows/{identifier}/investigation")
def workflow_investigation(identifier: UUID, actor: Actor):
    try:
        record = workflow_store.read(actor, identifier.hex)
        linked = record["evidence"].get("investigation")
        if not linked:
            raise LookupError("No investigation attached")
        run = investigations.get_run(actor, linked["id"], owner=record["owner_id"])
        if not run["result"] or run["attempt"] != linked["attempt"]:
            raise LookupError("Investigation evidence unavailable")
        return {"id": run["id"], "result": run["result"]}
    except (LookupError, PermissionError) as exc:
        raise HTTPException(404, "Investigation evidence unavailable") from exc
