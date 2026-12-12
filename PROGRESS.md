# Actual progress

## ProcessIQ 1.1 local verification

- Reproduced both investigation failures and the embedded unauthenticated Evaluation view against the 1.0 Compose deployment. Automatic evidence mode and a dedicated sign-in replaced the faulty defaults.
- Native Qwen selected the bottleneck and invoice rework tools. The resulting synthetic evidence contained three ranked transitions and zero items with repeated invoice correction markers. The policy and exception scenarios retrieved their cited sections. The separate manager approval, simulation and audit reload passed through Chromium.
- Collected a four-viewport, two-theme visual audit and completed the backend suite with 31 tests against migrated PostgreSQL in Docker. The exact native browser scenarios and bounded comparison are recorded separately from deterministic fixtures.
- The isolated restore matched investigation, execution, citation, workflow and audit totals. Prometheus and Grafana responded on loopback. The current release scope and open reliability limits are tracked in the [release audit](RELEASE_AUDIT.md).

## Final product and release sprint — 2026-12-12

- Created the private GitHub repository and pushed audited source through `d94f700`. The first hosted run failed the old API base-image gate. The remediation run on `e09d482` passed hosted tests, source/history scanning, and both strict image jobs. [Hosted remediation run](https://github.com/Nitin-10-2005/processiq/actions/runs/48926967200)
- Moved the API runtime to pinned Ubuntu 24.04 with Python 3.12 and upgraded the proxy to pinned upstream Nginx 1.30.9. Both local strict scans reported zero high or critical findings. Verified Compose startup, migration revision 0003, restricted database roles, loopback proxy, Prometheus scrape and Grafana. The hosted final code run passed 25 backend tests and 18 Chromium tests, with the three native-only parametrizations run separately or skipped by design. [Hosted full code run](https://github.com/Nitin-10-2005/processiq/actions/runs/48928543933)
- Inspected screenshots of all ten views in light and dark across desktop, tablet and mobile. The 60-view axe audit reported no violations. The browser regression run passed 18 tests with three native-only cases skipped for that run. The separate native desktop check passed.
- Authored 53 evaluation cases. The native baseline passed 5 of 9 attempted cases, and the intermediate prompt trial passed 4 of 8. Nine curated hybrid retrieval queries passed on both measured catalog runs. The final native Chromium scenario passed in 57.6 seconds using 1,519 input and 1,490 output tokens. The extended final catalog command was rejected before execution when automatic approval review reached its usage limit. A separately approved targeted run then passed 1 of 4 native attempts, with 49 skipped in that run. [Evaluation report](docs/evaluation-sprint.md)
- Restored the latest native browser database with matching investigation, event, checkpoint, chunk, workflow, decision and audit counts. Structured logs recorded the four final native turns and completed terminal state.

## 2026-12-12

- **22 backend tests and 15 standard Chromium tests passed.** The separately enabled native Chromium investigation passed on desktop. The deterministic screening trigger created idempotent drafts and left submission, approval and simulation under the existing permissions.
- Native Qwen protocol tests reproduced the generation limit with the full registry and confirmed isolated tool calls with thinking enabled and disabled. Scoped analytical and policy stages now select tools through native Ollama, with bounded retries and explicit terminal states.
- The genuine persistent investigation selected the item timeline and policy search, cited the correct fictional invoice source, and passed through independent manager approval and simulation. Chromium on the local Compose reverse proxy also verified live events, an opened citation, evidence review by the manager, and the simulated state after reload. The follow-up obtained the correct deterministic totals. The injection test retrieved the adversarial document and generated no workflow; the model declined real-world execution in prose while returning a finding rather than an abstention. See [native evaluation results](docs/experiments/native-workspace-final-2026-12-12.json).
- The checksum-matched conference XES passed all three BPI snapshot profiles. The 100-, 2,500-, and 25,000-item samples are nested and their Parquet counts match the manifests. The authenticated BPI API smoke check returned 100 items and 574 events after login. See [data provenance](docs/data-provenance.md).
- Added Knowledge Intelligence, AI Investigation, Agent Operations, Evaluation & LLMOps and Administration. After fixing contrast and keyboard table access, 15 Chromium checks passed across desktop, tablet and mobile. The tested axe coverage included Command Center and Process Intelligence in both themes, with keyboard checks for opening and dismissing transaction timelines.
- A positive PDF test verified text extraction, native embedding, PostgreSQL lexical retrieval and reopening the citation. The earlier invalid PDF and unauthorized document requests were denied.
- A fresh archive of the first milestone installed both lockfiles with Python 3.12 and Node, passed the dependency-free and installed-service-free backend suite, and passed ESLint, TypeScript and Vite build.
- Docker Compose built and ran locally. The reverse proxy returned readiness, Prometheus reported a successful scrape, Grafana loaded its provisioned dashboard, and the API container reached the host's native Ollama. npm audit, the locked Python audit and the Trivy source gates passed. The first container scans reported 56 high findings in the API image and 96 high plus 9 critical findings in the web image. Rebuilding with OS updates reduced those totals to 47 high in the API image and 2 high plus 4 critical in the web image. Both rebuilt images still fail the strict gate.
- The expanded database restore matched 3 investigation records, 34 execution events, 21 checkpoints, 15 chunks, 1 evaluation record, 1 workflow, 3 decisions and 13 audit rows. The restored trigger still rejected changes to run history.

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

## Portfolio presentation after v1.1.0-rc.1

The documentation handoff reorganizes architectural notes by domain and adds the portfolio README, actual synthetic captures, a concise animated demonstration and a structured study route. The release tag remains on the verified application revision. See the [documentation index](docs/README.md) and [showcase](docs/SHOWCASE.md).
