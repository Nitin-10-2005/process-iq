# System architecture

ProcessIQ is a local modular monolith. The API and investigation worker share domain functions. PostgreSQL stores transactional state and provides document search. DuckDB exports offline event snapshots to Parquet. The application loads one XES dataset at startup and calculates live analytics in Python.

```mermaid
flowchart LR
  UI["React / TypeScript"] -->|"same-origin HTTP and SSE"| N["Nginx loopback proxy"]
  N --> F["FastAPI"]
  F --> X["In-memory item traces and deterministic analytics"]
  F --> P[("PostgreSQL / pgvector / full-text search")]
  P --> W["Single investigation worker"]
  W --> G["LangGraph"]
  G -->|"tool selection or structured answer"| O["Native Ollama on host"]
  G -->|"validated tool execution"| X
  G -->|"permitted retrieval and checkpoints"| P
  F -->|"embedding requests"| O
  F -->|"Prometheus metrics"| M["Prometheus"]
  M --> D["Grafana"]
```

## Boundaries

| Boundary | Responsibility |
|---|---|
| Browser and API | [API routes](API.md), secure sessions and same-origin writes. React Query manages fetch state and EventSource replays durable execution events. |
| Item traces | [Process mining](PROCESS_MINING.md) constructs transitions, variants and screening results from ordered events. |
| Documents | [RAG pipeline](RAG_PIPELINE.md) publishes versions atomically, filters candidates by ACL and reopens exact citations. |
| Inference | [Agent architecture](AGENT_ARCHITECTURE.md) covers the queue, deterministic routing and gates, native tool selection, structured fallback and evidence-backed answers. |
| Business decisions | [Workflow engine](WORKFLOW_ENGINE.md) controls drafts, independent approval and simulation with revision checks and append-only audit. |
| Operations | [Database](DATABASE.md), [LLMOps](LLMOPS.md) and [DevOps](DEVOPS.md) cover operational state, telemetry and delivery gates. |
