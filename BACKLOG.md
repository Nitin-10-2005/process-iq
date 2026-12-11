# Implementation backlog

| Batch | Work | Status | Acceptance evidence or remaining check |
|---|---|---|---|
| A | Streaming XES, deterministic analytics, FastAPI, DuckDB/Parquet | Verified on the synthetic fixture | Core, API and Parquet tests passed |
| A | BPI Challenge 2019 provenance and real profiles | License verified, acquisition blocked | Version 1 metadata confirmed. Both binary endpoints returned HTTP 504. Verify bytes and run all profiles |
| B | Fictional corpus, chunking, ACLs, pgvector/FTS/RRF, citations | Service trial verified | Indexing, retrieval and isolation ran on PostgreSQL and native Ollama. Add authenticated upload, version history and citation views, then expand held-out evaluation |
| C | Qwen provider, LangGraph, tools and durable execution | In progress | Narrow tool selection passed. Full graph emitted zero tool calls in its first trial. Complete queue/API/stream integration, persistence, retry and cancellation checks |
| D | Sessions, draft, review, simulation and audit | Core path verified on PostgreSQL | Concurrency, idempotency, role checks and revocation passed. Add exception triggers and recovery verification |
| E | Ten integrated views, accessibility and visual QA | In progress | Four analytics views and Workflow Automation are implemented. Add the other views, requested filters, keyboard and axe verification |
| F | Evaluation, telemetry, CI, security and backups | In progress | Local database dump and restore verified. Expand evaluation and verify telemetry, scans and CI |
| G | Release audit, learning guide and clean checkout | In progress | Initial audit and file map available. Resolve outstanding acceptance checks and rehearse clean checkout |
