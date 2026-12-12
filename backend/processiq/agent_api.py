"""Authenticated durable investigations and resumable execution event streams."""

import asyncio
import json
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import Field
from starlette.concurrency import run_in_threadpool

from .ai.agent import Mode
from .services import investigations, sessions
from .workspace_api import COOKIE, Actor, Input, Nonempty, SameOrigin

router = APIRouter(prefix="/api/v1")


class Investigation(Input):
    question: Nonempty = Field(max_length=1000)
    mode: Mode = "auto"
    idempotency_key: UUID
    parent_investigation_id: UUID | None = None


@router.post("/investigations", status_code=202, dependencies=[SameOrigin])
def create(payload: Investigation, actor: Actor, request: Request):
    if not request.app.state.worker_enabled:
        raise HTTPException(503, "Start the local investigation worker")
    try:
        return investigations.create(actor, payload.question, payload.mode, request.app.state.meta["dataset"],
                                     str(payload.idempotency_key),
                                     payload.parent_investigation_id.hex if payload.parent_investigation_id else None)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc


@router.get("/investigations")
def listing(actor: Actor):
    return investigations.list_runs(actor)


@router.get("/investigations/{identifier}")
def detail(identifier: UUID, actor: Actor):
    try:
        return investigations.get_run(actor, identifier.hex)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc


@router.get("/investigations/{identifier}/workflows")
def linked_workflows(identifier: UUID, actor: Actor):
    try:
        return investigations.linked_workflows(actor, identifier.hex)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc


@router.post("/investigations/{identifier}/{action}", dependencies=[SameOrigin])
def command(identifier: UUID, action: Literal["cancel", "retry"], actor: Actor):
    try:
        return investigations.command(actor, identifier.hex, action)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc


@router.get("/investigations/{identifier}/events")
async def stream(identifier: UUID, request: Request, actor: Actor, after: int = 0):
    token = request.cookies[COOKIE]
    header = request.headers.get("last-event-id", "")
    try:
        cursor = max(after, int(header), 0) if header else max(after, 0)
        if cursor > 9223372036854775807:
            raise ValueError
        await run_in_threadpool(investigations.events, actor, identifier.hex, cursor)
    except ValueError as exc:
        raise HTTPException(422, "Invalid event cursor") from exc
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc

    async def generate():
        latest = cursor
        for _ in range(50):
            if await request.is_disconnected() or await run_in_threadpool(sessions.resolve, token) != actor:
                return
            status, entries = await run_in_threadpool(investigations.events, actor, identifier.hex, latest)
            for entry in entries:
                latest = entry["id"]
                yield f"id: {latest}\ndata: {json.dumps(entry, default=str)}\n\n"
            if len(entries) < 100 and status in investigations.TERMINAL:
                yield "event: settled\ndata: {}\n\n"
                return
            if not entries:
                yield ": waiting\n\n"
                await asyncio.sleep(0.5)

    return StreamingResponse(generate(), media_type="text/event-stream", headers={"X-Accel-Buffering": "no"})
