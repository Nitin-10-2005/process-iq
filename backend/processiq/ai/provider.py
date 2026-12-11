"""Ollama adapter. Never silently substitutes a deterministic model."""
import json
import math
import os
import re
import time
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


class ProviderError(RuntimeError):
    pass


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
    def chat(self, messages: list[dict], tools: list[dict] | None = None,
             schema: dict | None = None) -> dict: ...
    def embed(self, texts: list[str], query: bool = False) -> list[list[float]]: ...


class OllamaProvider:
    def __init__(self):
        self.url = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
        parsed = urlparse(self.url)
        if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "host.docker.internal"} or parsed.username or parsed.password:
            raise ValueError("Only configured local Ollama endpoints are allowed")
        self.model = os.environ.get("OLLAMA_MODEL", "qwen3:4b")
        self.embedding_model = os.environ.get("OLLAMA_EMBED_MODEL", "nomic-embed-text")

    def request(self, endpoint, payload=None, timeout=60):
        request = Request(self.url + endpoint, data=None if payload is None else json.dumps(payload).encode(),
                          headers={"Content-Type": "application/json"})
        started = time.monotonic()
        for attempt in range(2):
            try:
                with urlopen(request, timeout=timeout) as response:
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

    def chat(self, messages, tools=None, schema=None):
        if len(json.dumps(messages)) > 48000:
            raise ProviderError("Context budget exceeded")
        payload = {"model": self.model, "messages": messages, "stream": False, "think": False,
                   "keep_alive": "2m", "options": {"temperature": 0, "num_ctx": 8192, "num_predict": 1024}}
        if tools:
            payload["tools"] = tools
        if schema:
            payload["format"] = schema
        response = self.request("/api/chat", payload)
        message = response.get("message", {})
        # Do not persist or surface model thinking, even if a runtime ignores think=False.
        return {"message": public_message(message),
                "model": response.get("model", self.model), "latency_ms": response["latency_ms"],
                "input_tokens": response.get("prompt_eval_count"), "output_tokens": response.get("eval_count")}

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
