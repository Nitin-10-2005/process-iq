"""Local analytics and authenticated simulation workspace."""
import os
from contextlib import asynccontextmanager
from datetime import UTC, date
from pathlib import Path
from time import monotonic
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from .agent_api import router as agent_router
from .analytics import calculate, case_summary, compliance
from .ingestion import checksum, ingest_xes
from .knowledge_api import router as knowledge_router
from .metrics import HTTP_LATENCY, HTTP_REQUESTS, prometheus_response
from .operations_api import router as operations_router
from .workspace_api import current_user, router

ROOT = Path(__file__).resolve().parents[2]


@asynccontextmanager
async def lifespan(app):
    source = Path(os.environ.get("PROCESSIQ_XES", ROOT / "data/fixtures/procurement.xes"))
    provenance = os.environ.get("PROCESSIQ_PROVENANCE", "synthetic")
    if provenance not in {"synthetic", "bpi2019"}:
        raise ValueError("Invalid PROCESSIQ_PROVENANCE")
    if "PROCESSIQ_XES" in os.environ and "PROCESSIQ_PROVENANCE" not in os.environ:
        raise ValueError("Custom sources require explicit PROCESSIQ_PROVENANCE")
    app.state.database_enabled = bool(os.environ.get("DATABASE_URL"))
    digest = checksum(source)
    if provenance == "bpi2019":
        if not app.state.database_enabled:
            raise ValueError("BPI data requires an authenticated workspace")
        if digest != os.environ.get("PROCESSIQ_XES_SHA256"):
            raise ValueError("BPI data requires a matching PROCESSIQ_XES_SHA256")
    profile = os.environ.get("PROCESSIQ_PROFILE", "smoke")
    cases, quality = ingest_xes(source, profile)
    if not cases:
        raise ValueError("Dataset has no valid cases")
    app.state.cases = {case.case_id: case for case in cases}
    app.state.analytics = calculate(cases)
    app.state.meta = {"provenance": provenance, "source": source.name, "quality": quality.to_dict(),
                      "mode": "local", "ai_inference": False,
                      "dataset": {"sha256": digest, "provenance": provenance, "profile": profile}}
    app.state.worker_enabled = app.state.database_enabled and os.environ.get("PROCESSIQ_AGENT_WORKER") == "1"
    stop = None
    if app.state.worker_enabled:
        from .services.worker import start_worker
        stop = start_worker(app.state.cases, app.state.meta["dataset"])
    try:
        yield
    finally:
        if stop:
            stop.set()


app = FastAPI(title="ProcessIQ API", version="0.1.0", lifespan=lifespan)
app.include_router(router)
app.include_router(agent_router)
app.include_router(knowledge_router)
app.include_router(operations_router)


@app.exception_handler(SQLAlchemyError)
async def database_error(request: Request, exc: SQLAlchemyError):
    return JSONResponse({"detail": "PostgreSQL workspace unavailable"}, status_code=503)


def analytics_access(request: Request):
    if request.app.state.meta["provenance"] != "synthetic":
        current_user(request)


@app.middleware("http")
async def local_only(request: Request, call_next):
    host = request.headers.get("host", "").split(":")[0]
    internal_scrape = host == "api" and request.url.path == "/metrics"
    if not internal_scrape and host not in {"127.0.0.1", "localhost", "testserver"}:
        return JSONResponse({"detail": "Local development only"}, status_code=403)
    start = monotonic()
    response = await call_next(request)
    route = getattr(request.scope.get("route"), "path", "unmatched")
    HTTP_REQUESTS.labels(request.method if request.method in {"GET", "POST", "DELETE"} else "other",
                         route, response.status_code).inc()
    HTTP_LATENCY.labels(route).observe(monotonic() - start)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/metrics", include_in_schema=False)
def metrics():
    return prometheus_response()


@app.get("/api/v1/health")
def health():
    return {"status": "ok"}


@app.get("/api/v1/readiness")
def readiness():
    result = {"status": "ready"}
    if app.state.meta["provenance"] == "synthetic":
        result["cases"] = len(app.state.cases)
    return result


def select_cases(category, company, start, end):
    if start and end and start > end:
        raise HTTPException(422, "Start date must be on or before end date")
    for case in app.state.cases.values():
        if category is not None and case.attributes.get("Item Category", "Unknown") != category:
            continue
        if company is not None and case.attributes.get("Company", "Unknown") != company:
            continue
        if start or end:
            first = case.ordered[0].timestamp.astimezone(UTC).date()
            if (start and first < start) or (end and first > end):
                continue
        yield case


@app.get("/api/v1/analytics", dependencies=[Depends(analytics_access)])
def analytics(category: str | None = None, company: str | None = None,
              start: date | None = None, end: date | None = None):
    result = calculate(list(select_cases(category, company, start, end))) if any(
        (category, company, start, end)
    ) else app.state.analytics
    return {**result, "metadata": app.state.meta}


@app.get("/api/v1/cases", dependencies=[Depends(analytics_access)])
def search_cases(q: str = Query("", max_length=120), category: str | None = None,
                 company: str | None = None, start: date | None = None, end: date | None = None,
                 activity: str | None = Query(None, max_length=300),
                 offset: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=100),
                 sort: Literal["source", "case_id", "event_count", "observed_hours", "finding_count"] = "source",
                 descending: bool = False):
    search = q.casefold()
    matches = [case for case in select_cases(category, company, start, end)
               if search in case.case_id.casefold()
               and (activity is None or any(event.activity == activity for event in case.events))]
    if sort != "source":
        summaries = [case_summary(case) for case in matches]
        summaries.sort(key=lambda case: (case[sort], case["case_id"]), reverse=descending)
        return {"total": len(matches), "items": summaries[offset:offset + limit]}
    return {"total": len(matches), "items": [case_summary(case) for case in matches[offset:offset + limit]]}


@app.get("/api/v1/cases/{case_id}", dependencies=[Depends(analytics_access)])
def timeline(case_id: str):
    case = app.state.cases.get(case_id)
    if case is None:
        raise HTTPException(404, "Case not found")
    return {**case_summary(case), "attributes": case.attributes,
            "events": [{"activity": event.activity, "timestamp": event.timestamp.isoformat(),
                        "resource": event.resource, "source_index": event.source_index} for event in case.ordered],
            "findings": compliance(case)}
