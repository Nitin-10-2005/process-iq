"""Bounded authenticated document ingestion and citation inspection."""

from functools import partial
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request
from pypdf.errors import PyPdfError
from starlette.concurrency import run_in_threadpool

from .ai.provider import ProviderError
from .services import knowledge
from .workspace_api import Actor, SameOrigin

router = APIRouter(prefix="/api/v1")


@router.get("/documents")
def documents(actor: Actor):
    return knowledge.documents(actor)


@router.get("/documents/{identifier}/versions")
def versions(identifier: UUID, actor: Actor):
    versions = knowledge.versions(actor, identifier.hex)
    if not versions:
        raise HTTPException(404, "Document unavailable")
    return versions


@router.post("/documents", dependencies=[SameOrigin])
async def upload(
    request: Request,
    actor: Actor,
    title: Annotated[str, Query(min_length=1, max_length=200)],
    filename: Annotated[str, Query(min_length=1, max_length=200)],
    document: UUID | None = None,
    share: Annotated[list[Literal["analyst", "manager", "admin"]] | None, Query(max_length=3)] = None,
):
    content = bytearray()
    async for block in request.stream():
        if len(content) + len(block) > knowledge.MAX_UPLOAD:
            raise HTTPException(413, "Document exceeds the upload limit")
        content.extend(block)
    if not title.strip() or any(character in filename for character in "/\\\x00"):
        raise HTTPException(422, "Provide a title and plain filename")
    try:
        return await run_in_threadpool(partial(
            knowledge.ingest_document, actor, title.strip(), filename, bytes(content), share or [],
            document.hex if document else None,
        ))
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from exc
    except (ValueError, PyPdfError) as exc:
        raise HTTPException(422, "Document or indexing configuration is invalid") from exc
    except ProviderError as exc:
        raise HTTPException(503, "Native embedding service unavailable") from exc


@router.get("/knowledge/search")
def search(actor: Actor, q: Annotated[str, Query(min_length=1, max_length=1000)],
           mode: Literal["hybrid", "lexical", "semantic"] = "hybrid"):
    try:
        return knowledge.search(actor, q, mode=mode)
    except ProviderError as exc:
        raise HTTPException(503, "Native embedding service unavailable") from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/knowledge/citations/{citation}")
def citation(citation: str, actor: Actor):
    result = knowledge.inspect_many(actor, [citation]).get(citation)
    if not result:
        raise HTTPException(404, "Citation unavailable")
    return result
