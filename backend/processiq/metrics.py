"""Prometheus instrumentation with bounded route labels."""

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from starlette.responses import Response

HTTP_REQUESTS = Counter("processiq_http_requests", "Handled HTTP requests", ["method", "route", "status"])
HTTP_LATENCY = Histogram("processiq_http_request_seconds", "HTTP time to response headers", ["route"])
RUN_OUTCOMES = Counter("processiq_investigation_outcomes", "Persisted terminal investigation states", ["status"])
MODEL_LATENCY = Histogram("processiq_ollama_turn_seconds", "Native model turn latency", ["stage"])
MODEL_TOKENS = Counter("processiq_ollama_tokens", "Reported native model token consumption", ["direction"])


def instrument_event(kind, payload):
    if kind == "model":
        MODEL_LATENCY.labels(payload["stage"]).observe((payload.get("latency_ms") or 0) / 1000)
        for direction, field in (("input", "input_tokens"), ("output", "output_tokens")):
            MODEL_TOKENS.labels(direction).inc(payload.get(field) or 0)


def prometheus_response():
    return Response(generate_latest(), headers={"Content-Type": CONTENT_TYPE_LATEST})
