# Implementation backlog

| Batch | Work | Status | Acceptance evidence or remaining check |
|---|---|---|---|
| A | Streaming XES, deterministic analytics, FastAPI and DuckDB/Parquet | Verified | Synthetic regression, checksum-matched BPI ingestion and nested smoke/development/expanded Parquet counts |
| B | Fictional corpus, version history, ACLs, pgvector/FTS/RRF, uploads and citations | Local integration verified | Native embedding and retrieval, versioned text/Markdown uploads, inaccessible passages and invalid PDF tested. Expand held-out cases and upload workload/security tests |
| C | Qwen tool calls, LangGraph checkpoints, events, retries and human workflow handoff | Primary path verified | Native combined and numerical investigations passed. Expand factuality, abstention, shutdown recovery and load testing. The v5 targeted suite passed one of four attempts |
| D | Sessions, draft, independent review, simulation and audit | Human approval verified | PostgreSQL concurrency, idempotency, separate staff roles and durable linked evidence. On-demand screening drafts are idempotent. Scheduled triggering remains open |
| E | Ten integrated product views, filtering and visual QA | Core views verified | Three viewport sizes and both themes captured for new views and primary analytics. Extend automated accessibility coverage and acceptance of all controls |
| F | Evaluation, telemetry, CI, security and backups | Release gate open | Local Compose, Prometheus/Grafana, dependency audits, hosted strict scans and the expanded database restore passed. External deployment and operational load remain open |
| G | Release audit, learning guide and clean checkout | In progress | Requirements mapped to evidence. Clean hosted checkout, audited source history and the private candidate are tracked in the release audit |

## ProcessIQ 1.1 verification

| Batch | Scope | Evidence |
|---|---|---|
| A | Deployed defects and session navigation | Both reported questions failed against the previous Compose deployment. The dedicated sign-in and valid-session reload passed in Chromium. |
| B | Automatic evidence scope, bounded model selection and partial results | The new graph preserves model-selected evidence, logs the protocol for each selection and reports missing evidence. The restart experiment recovered an interrupted run. |
| C | Native reliability and retrieval evaluation | The manual questions, holdouts, retrieval tracks and skipped cases are enumerated in the 64-case catalog. See the 1.1 evaluation report. |
| D–E | Product changes and responsive QA | The ten views were captured at four viewport sizes in both themes. The local acceptance test produced evidence-linked approval and simulation with a durable follow-up link. |
| F–G | Deployment, security and release | Consult the 1.1 requirements matrix in the release audit for measured evidence and open gates. |

## Portfolio handoff

Repository presentation is tracked in the [documentation index](docs/README.md). The application stays frozen at the verified release candidate. The [release audit](RELEASE_AUDIT.md) tracks production validation and broader reliability as open.
