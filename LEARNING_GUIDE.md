# Learning guide

1. Start with the [local setup](docs/deployment.md). The synthetic fixture is the reproducible demo. The [data provenance](docs/data-provenance.md) shows how the real BPI bytes and derived profiles were verified.
2. Follow [ingestion](backend/processiq/ingestion.py) from bounded XES parsing through whole-case SHA-256 sampling. [Analytics](backend/processiq/analytics.py) computes durations, transitions and screening findings. [Storage](backend/processiq/storage.py) preserves timezone-aware events in DuckDB/Parquet.
3. Trace the [knowledge API](backend/processiq/knowledge_api.py) into [document indexing](backend/processiq/services/knowledge.py). The PostgreSQL version rows retain the checksum, embedding model digest and chunk configuration. The same ACL is checked during candidate selection, citation reopen and result display. The [fictional corpus](corpus/) provides the exercise material.
4. Follow [the investigation API](backend/processiq/agent_api.py) to the [queue](backend/processiq/services/investigations.py) and [worker](backend/processiq/services/worker.py). Inspect the [graph](backend/processiq/ai/agent.py), [native provider](backend/processiq/ai/provider.py) and [tool registry](backend/processiq/ai/tools.py). Read the [protocol experiment](docs/experiments/ollama-protocol-2026-12-12.json) alongside the [native end-to-end evaluation](docs/experiments/native-workspace-final-2026-12-12.json) to see which changes addressed the generation limit and which errors remain measured.
5. Follow an approved draft from [the React view](frontend/src/workflows.tsx) through [the session-protected API](backend/processiq/workspace_api.py), [the state policy](backend/processiq/services/workflow.py) and [the transactional store](backend/processiq/services/workflow_store.py). The same revision is locked before a decision, the outcome is idempotent, and the audit row is appended inside the transaction.
6. Read [sessions](backend/processiq/services/sessions.py) and the [initial schema](backend/migrations/schema.sql) for role checks, expiry, revocation and append-only constraints. Use the [release audit](RELEASE_AUDIT.md) to identify verified paths and release gates.

```mermaid
flowchart LR
  A[Analyst submits a question] --> Q[PostgreSQL investigation queue]
  Q --> G[LangGraph worker]
  G <--> M[Native Ollama Qwen]
  G --> T[Typed analytical tools]
  G --> R[Authorized policy retrieval]
  T --> E[Stored evidence and event trace]
  R --> E
  E --> D[Analyst drafts a proposal]
  D --> H[Independent manager review]
  H --> S[Local simulation and append-only audit]
```
