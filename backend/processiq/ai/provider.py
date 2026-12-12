"""Ollama adapter. Never silently substitutes a deterministic model."""
import json
import math
import os
import re
import time
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener


class ProviderError(RuntimeError):
    pass


class LocalOnlyRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def public_message(message):
    content = message.get("content", "")
    if "</think>" in content:
        content = content.rsplit("</think>", 1)[-1]
    content = re.sub(r"<think>.*", "", content, flags=re.DOTALL)
    result = {"role": "assistant", "content": content.strip()}
    if message.get("tool_calls"):
        result["tool_calls"] = message["tool_calls"]
        result["content"] = ""
    return result


class Provider(Protocol):
    name: str

    def chat(self, messages: list[dict], tools: list[dict] | None = None,
             schema: dict | None = None, *, think: bool = False, budget: int = 384) -> dict: ...
    def embed(self, texts: list[str], query: bool = False) -> list[list[float]]: ...


class OllamaProvider:
    name = "ollama"

    def __init__(self):
        self.url = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
        parsed = urlparse(self.url)
        if (parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "host.docker.internal"}
                or parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment):
            raise ValueError("Only configured local Ollama endpoints are allowed")
        self.opener = build_opener(ProxyHandler({}), LocalOnlyRedirect)
        self.model = os.environ.get("OLLAMA_MODEL", "qwen3:4b")
        self.embedding_model = os.environ.get("OLLAMA_EMBED_MODEL", "nomic-embed-text")

    def request(self, endpoint, payload=None, timeout=60):
        request = Request(self.url + endpoint, data=None if payload is None else json.dumps(payload).encode(),
                          headers={"Content-Type": "application/json"})
        started = time.monotonic()
        for attempt in range(2):
            try:
                with self.opener.open(request, timeout=timeout) as response:
                    raw = response.read(8 * 1024 * 1024 + 1)
                    if len(raw) > 8 * 1024 * 1024:
                        raise ProviderError("Model response exceeds limit")
                    result = json.loads(raw)
                    result["latency_ms"] = round((time.monotonic() - started) * 1000)
                    return result
            except HTTPError as exc:
                if exc.code < 500 or attempt:
                    raise ProviderError(f"Ollama returned HTTP {exc.code}") from exc
            except (URLError, TimeoutError, OSError, ValueError) as exc:
                if attempt:
                    raise ProviderError("Local inference unavailable or invalid response") from exc
        raise ProviderError("Local inference unavailable")

    def inventory(self):
        return self.request("/api/tags", timeout=5)

    def chat(self, messages, tools=None, schema=None, *, think=False, budget=384):
        payload = {"model": self.model, "messages": messages, "stream": False, "think": False,
                   "keep_alive": "2m", "options": {"temperature": 0, "num_ctx": 6144, "num_predict": budget}}
        payload["think"] = think
        if tools:
            payload["tools"] = tools
        if schema:
            payload["format"] = schema
        prompt_bytes = len(json.dumps(payload).encode("utf-8"))
        if prompt_bytes > 20000 or not 1 <= budget <= 1024:
            raise ProviderError("Context or generation budget exceeded")
        response = self.request("/api/chat", payload)
        message = response.get("message", {})
        # Do not persist or surface model thinking, even if a runtime ignores think=False.
        return {"message": public_message(message),
                "model": response.get("model", self.model), "latency_ms": response["latency_ms"],
                "input_tokens": response.get("prompt_eval_count"), "output_tokens": response.get("eval_count"),
                "done_reason": response.get("done_reason"), "prompt_bytes": prompt_bytes,
                "generation_budget": budget, "think": think}

    def embed(self, texts, query=False):
        if not texts or len(texts) > 16 or any(len(text) > 6000 for text in texts):
            raise ValueError("Embedding batch or text exceeds limits")
        prefix = "search_query: " if query else "search_document: "
        response = self.request("/api/embed", {"model": self.embedding_model,
                                "input": [prefix + text for text in texts], "truncate": False, "keep_alive": "2m"})
        vectors = response.get("embeddings", [])
        if len(vectors) != len(texts) or any(len(vector) != 768 or any(not math.isfinite(v) for v in vector) for vector in vectors):
            raise ProviderError("Expected finite 768-dimensional nomic embeddings")
        return vectors
