# Release audit

ProcessIQ is in local development. Release acceptance is open.

| Requirement | Evidence | Remaining acceptance |
|---|---|---|
| Whole-case ingestion, deterministic analytics and Parquet | Synthetic regression suite, ASGI API checks and DuckDB round trip | Real BPI profiles, remaining interactive filters |
| BPI provenance | [Versioned license and checksum record](docs/data-provenance.md) | Acquire matching raw bytes, record SHA-256 and measure all three profiles |
| Knowledge and retrieval | [Native Ollama/Pgvector trial](docs/experiments/workspace-baseline.json) verified indexing, ranking and citation ACLs on fictional inputs | Knowledge UI, upload isolation and larger held-out retrieval/citation evaluation |
| Model-selected investigations | [Adapter baseline](docs/experiments/ollama-baseline.json) recorded narrow tool selection and abstention. [Full graph trial](docs/experiments/workspace-baseline.json) abstained after reaching the generation limit without a tool call | Successful graph tool loop, persistent public entry points, event stream and recovery |
| Human-reviewed simulation | Live PostgreSQL tests covered a competing approval, revision and idempotency checks, session revocation and audit writes. The documented runtime grants passed the browser workflow | Exception triggers and recovery integration |
| Ten product views and accessible interaction | Six Chromium checks passed across desktop, tablet and mobile, with screenshots for the analytics and workflow scenarios | Five more views, keyboard and axe audits, complete visual coverage |
| Deployment and supply chain | Versioned locks, [local setup](docs/deployment.md) and a verified disposable PostgreSQL dump and restore | CI and security scans, telemetry, Compose, reverse proxy and broader operational recovery |
| Documentation and release | [Learning map](LEARNING_GUIDE.md) and initial requirement audit | Complete architecture, API, evaluation and operations documentation. Rehearse from a clean checkout |
