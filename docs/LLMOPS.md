# LLMOps and observability

```mermaid
flowchart LR
  W["Worker and Ollama adapter"] --> E["Persisted run events and LangGraph checkpoints"]
  E --> S["EventSource replay and Agent Operations"]
  W --> L["Structured model-turn logs"]
  W --> M["Prometheus model, token and outcome metrics"]
  API["FastAPI routes"] --> M
  M --> G["Grafana runtime dashboard"]
  B["Curated benchmark runner"] --> R["Recorded evaluation comparisons"]
```

| Surface | What it shows |
|---|---|
| Agent Operations | Durable attempt events, selection protocol, tool name, stop reason, latency and token counts |
| Structured logs | Investigation ID, attempt, stage, model identity, token totals, latency and terminal outcome |
| Prometheus and Grafana | HTTP route rates, outcome counters, generated tokens and latency histograms |
| Evaluation & LLMOps | Native benchmark counts, deterministic checks, retrieval metrics and supported latency summaries |

[Metrics code](../backend/processiq/metrics.py) and [worker](../backend/processiq/services/worker.py) define the emitted fields. [Grafana provisioning](../infra/grafana/provisioning/) checks the actual Prometheus series. Metrics omit question, actor and item labels. Counters reset on API restart. Benchmark wall time includes queueing and retrieval, so a per-turn model latency answers a different question. [Evaluation results](AI_EVALUATION.md)
