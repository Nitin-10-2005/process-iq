# Actual progress

## 2026-12-12

- Native Qwen protocol tests reproduced the generation limit with the full registry and confirmed isolated tool calls with thinking enabled and disabled. Scoped analytical and policy stages now select tools through native Ollama, with bounded retries and explicit terminal states.
- The genuine persistent investigation selected the item timeline and policy search, cited the correct fictional invoice source, and passed through independent manager approval and simulation. The follow-up obtained the correct deterministic totals. The injection test retrieved the adversarial document and generated no workflow; the model declined real-world execution in prose while returning a finding rather than an abstention. See [native evaluation results](docs/experiments/native-workspace-final-2026-12-12.json).
- The checksum-matched conference XES passed all three BPI snapshot profiles. The 100-, 2,500-, and 25,000-item samples are nested and their Parquet counts match the manifests. See [data provenance](docs/data-provenance.md).
- Added Knowledge Intelligence, AI Investigation, Agent Operations, Evaluation & LLMOps and Administration. After fixing contrast and keyboard table access, 15 Chromium checks passed across desktop, tablet and mobile. The tested axe coverage included Command Center and Process Intelligence in both themes, with keyboard checks for opening and dismissing transaction timelines.
- Docker Compose built and ran locally. The reverse proxy returned readiness, Prometheus reported a successful scrape, Grafana loaded its provisioned dashboard, and the API container reached the host's native Ollama. npm audit, the locked Python audit and the Trivy source gates passed. Initial container scans found high and critical OS-package vulnerabilities. The image gate remains mandatory.

## 2026-12-11

### Working milestone

Installed the locked Python environment and built the Vite frontend. Added PostgreSQL sessions, a login attempt budget, a same-origin workflow API and the Workflow Automation view. The workflow freezes deterministic case evidence and dataset identity, uses independent manager approval and writes simulated transitions to append-only history.

- **Backend** — 18 tests passed against the local pgvector/PostgreSQL 17 test database. The suite covers synthetic ingestion and analytical totals, FastAPI, Parquet, concurrent approval, idempotency, role checks and session revocation. Local migrations ran through `0002`. The backend test suite used the disposable database owner. A separate restricted runtime role passed the browser workflow checks.
- **Frontend** — TypeScript and Vite build passed. All 6 Chromium checks passed against the production bundle across desktop, tablet and mobile. They cover analytics, timelines, screening, theme switching and the separate analyst and manager simulation flow. Screenshots are in ignored `frontend/test-results/`. The build reports a large JavaScript chunk.
- **Recovery** — A PostgreSQL custom-format dump restored into a fresh database. Counts matched for 7 workflows, 21 decisions and 32 audit events. Both databases loaded pgvector 1.0.0 and rejected an attempted audit update.
- **Lint** — Ruff passed on the changed backend files checked. Full-repository Ruff reported outstanding findings in existing source.
- **BPI** — Retrieved the official version 1 metadata and confirmed the CC BY 4.0 license and published MD5. Both binary endpoints returned HTTP 504. Real ingestion remains pending. See [data provenance](docs/data-provenance.md).

### Local inference and retrieval

The saved earlier narrow [Ollama baseline](docs/experiments/ollama-baseline.json) recorded two correct single-tool selections, one structured abstention and an embedding with 768 dimensions.

The [workspace trial](docs/experiments/workspace-baseline.json) used native Ollama with `nomic-embed-text` and `qwen3:4b`, plus the migrated PostgreSQL test database. Three fictional corpus documents were indexed. Three document-level evaluation queries ranked the expected source first in lexical, semantic and hybrid modes. An unrelated analyst was excluded from a private test document by both search and direct citation resolution. The full investigative graph attempted a synthetic case question and reached 1,024 output tokens without calling a tool. It returned an abstention. The experiment did not use the durable worker or exercise the streaming API.

The synthetic source contains 36 item traces and 146 events. Its 6 repeated-activity cases and 10 review findings describe the fictional fixture.
