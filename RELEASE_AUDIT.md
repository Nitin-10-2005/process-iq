# Release audit

The primary native investigation and independent approval path has been demonstrated in a local ProcessIQ workspace. Release acceptance remains open.

| Requirement | Executed evidence | Remaining acceptance |
|---|---|---|
| Whole-case ingestion, deterministic analytics, DuckDB and Parquet | Synthetic regression and all three verified BPI profiles. [Profile results](docs/experiments/bpi-profiles-2026-12-12.json) | Complete operator-side provenance and visual checks on expanded data |
| BPI licensing and matching bytes | Repository CC BY 4.0 record and conference XES matching the full uncompressed file size and MD5. [Provenance](docs/data-provenance.md) | Keep raw data and case-level artifacts local |
| Knowledge, embeddings, versions and citations | Native Ollama embedding, PostgreSQL lexical retrieval, pgvector semantic search and hybrid fusion. PDF text extraction, direct citation reopening and version ACL denial verified. [Native results](docs/experiments/native-workspace-final-2026-12-12.json) | Larger held-out cases and positive PDF extraction coverage |
| Genuine, persistent investigations | Live native Qwen calls to analytics and policy tools, structured output, persisted events and checkpoints, exact numerical tool results and independent approval. Chromium verified live execution through Compose, citation inspection and persistence after reload | Broader semantic factuality, abstention, load and restart recovery measurements |
| Human review and audit | Row-locked concurrent approval and idempotency tests. Genuine investigation linked to a proposal and independently approved and simulated. On-demand screening generates idempotent review drafts | Scheduled triggering and broader audit lifecycle checks |
| Ten integrated workspace views | Chromium across three viewport sizes. Primary analytics axe coverage in both themes and timeline keyboard verification | Expand scanner coverage to all views and flesh out remaining executive/operational controls |
| Deployability and recovery | Local Compose, reverse proxy, Prometheus/Grafana and PostgreSQL restore for investigation, checkpoint, retrieval, workflow and audit records | Hosted CI execution and clean image scans |
| Supply chain gates | npm, pip-audit and Trivy source gates passed. Rebuilt images still report 47 high findings in the API and 2 high plus 4 critical findings in the web image | Resolve the remaining OS and Nginx findings before release |
