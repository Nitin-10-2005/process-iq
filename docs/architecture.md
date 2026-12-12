# ProcessIQ architecture

ProcessIQ uses a local modular monolith. React talks to FastAPI through a same-origin reverse proxy. API and worker code share the deterministic domain functions. PostgreSQL is the transactional store and vector/lexical search engine. DuckDB and Parquet serve offline event-log exports. Native Ollama runs on the host.

```mermaid
flowchart LR
    B[Browser] --> N[Loopback reverse proxy]
    N --> F[FastAPI]
    F --> C[Deterministic event analytics]
    F --> D[(PostgreSQL and pgvector)]
    D --> W[Investigation worker]
    W --> G[LangGraph]
    G --> O[Native Ollama]
    G --> C
    G --> D
    F --> P[Prometheus scrape]
    P --> V[Grafana]
```

## Data flow and commit boundaries

- Ingestion reads XES incrementally, normalizes timestamp order, samples complete cases and records an input digest. The API loads one dataset during startup. DuckDB writes an event-level Parquet file for each requested profile.
- Knowledge indexing parses bounded upload bytes, generates stable versioned passages, embeds the passages and publishes the new version transactionally. PostgreSQL filters document ACLs before ranking; role-labeled users and owners are rechecked when a citation is opened.
- The investigation request contains an idempotency key and dataset digest. A single worker claim can run at a time. LangGraph checkpoints and append-only stream events identify the run attempt. A worker lease can expire, and an explicit retry starts a fresh attempt.
- The workflow draft points to a frozen item snapshot and optionally a completed investigation attempt. The submit, approve, reject and simulate transitions are checked under a row lock. The state, idempotency receipt and audit event commit in one database transaction.
- Telemetry distinguishes HTTP response latency, Ollama turn latency, token counts and terminal investigation outcomes. The browser event stream carries run state and named tool events. The result endpoint performs current evidence authorization again.

## Database schema

| Tables | Responsibility and constraints |
|---|---|
| `app_users`, `sessions`, `login_budget` | Role and account status, hashed expiring session tokens, bounded login rates |
| `documents`, `document_versions`, `chunks` | Owner and role ACLs, monotonically increasing versions, checksums and embedding digest, citation keys, pgvector similarities and generated FTS index |
| `agent_runs`, `run_events` | Request idempotency, attempt state, cancellation, result; ordered append-only events |
| `checkpoints`, `checkpoint_blobs`, `checkpoint_writes` | LangGraph state and writes keyed by run and attempt |
| `workflows`, `workflow_actions` | Frozen evidence, optimistic revision and row locking, request/decision idempotency |
| `audit_events`, `evaluation_runs` | Append-only staff and workflow actions, recorded evaluation reports |

The application schema starts in [schema.sql](../backend/migrations/schema.sql). [Alembic migrations](../backend/migrations/versions/) evolve the schema; [runtime provisioning](../scripts/provision_runtime.py) grants the API the specific access it needs. The runtime role and process identity are distinct from the migration owner.
