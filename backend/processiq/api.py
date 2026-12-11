"""Local analytics and authenticated simulation workspace."""
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from .analytics import calculate, case_summary, compliance
from .ingestion import checksum, ingest_xes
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
    yield


app = FastAPI(title="ProcessIQ API", version="0.1.0", lifespan=lifespan)
app.include_router(router)


@app.exception_handler(SQLAlchemyError)
async def database_error(request: Request, exc: SQLAlchemyError):
    return JSONResponse({"detail": "PostgreSQL workspace unavailable"}, status_code=503)


def analytics_access(request: Request):
    if request.app.state.meta["provenance"] != "synthetic":
        current_user(request)


@app.middleware("http")
async def local_only(request: Request, call_next):
    host = request.headers.get("host", "").split(":")[0]
    if host not in {"127.0.0.1", "localhost", "testserver"}:
        return JSONResponse({"detail": "Local development only"}, status_code=403)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/api/v1/health")
def health():
    return {"status": "ok"}


@app.get("/api/v1/readiness")
def readiness():
    result = {"status": "ready"}
    if app.state.meta["provenance"] == "synthetic":
        result["cases"] = len(app.state.cases)
    return result


@app.get("/api/v1/analytics", dependencies=[Depends(analytics_access)])
def analytics():
    return {**app.state.analytics, "metadata": app.state.meta}


@app.get("/api/v1/cases", dependencies=[Depends(analytics_access)])
def search_cases(q: str = Query("", max_length=120), category: str | None = None,
                 offset: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=100)):
    matches = [case_summary(case) for case in app.state.cases.values()
               if q.casefold() in case.case_id.casefold()
               and (category is None or case.attributes.get("Item Category", "Unknown") == category)]
    return {"total": len(matches), "items": matches[offset:offset + limit]}


@app.get("/api/v1/cases/{case_id}", dependencies=[Depends(analytics_access)])
def timeline(case_id: str):
    case = app.state.cases.get(case_id)
    if case is None:
        raise HTTPException(404, "Case not found")
    return {**case_summary(case), "attributes": case.attributes,
            "events": [{"activity": event.activity, "timestamp": event.timestamp.isoformat(),
                        "resource": event.resource, "source_index": event.source_index} for event in case.ordered],
            "findings": compliance(case)}
