# Local development setup

The default analytics views use the synthetic fixture. Workflow Automation requires a local PostgreSQL database with pgvector and two separate users for the happy path.

## Install and start

Use Python 3.12 and the committed locks. Keep at least 3 GiB free after downloading dependencies.

```sh
uv sync --python 3.12 --locked --extra dev
cd frontend && npm ci && cd ..
```

Use a dedicated ProcessIQ PostgreSQL database. Provision pgvector and a migration role with ownership of the application schema. Keep migration credentials separate from the API’s runtime role.

```sh
MIGRATION_DATABASE_URL='<migration-role URL using postgresql+psycopg>' .venv/bin/alembic upgrade head
DATABASE_URL='<migration-role URL>' .venv/bin/python -m processiq.services.sessions analyst@example.test analyst
DATABASE_URL='<migration-role URL>' .venv/bin/python -m processiq.services.sessions manager@example.test manager
```

For the verified local workflow slice, grant the runtime role access in the dedicated database. Replace `processiq_runtime` with the configured role.

```sql
GRANT USAGE ON SCHEMA public TO processiq_runtime;
GRANT SELECT ON app_users TO processiq_runtime;
GRANT SELECT, INSERT, DELETE ON sessions TO processiq_runtime;
GRANT SELECT, INSERT, UPDATE ON login_budget, workflows TO processiq_runtime;
GRANT SELECT, INSERT ON workflow_actions TO processiq_runtime;
GRANT INSERT ON audit_events TO processiq_runtime;
GRANT USAGE ON SEQUENCE audit_events_id_seq TO processiq_runtime;
```

Start the API on loopback and start Vite in a second terminal.

```sh
DATABASE_URL='<runtime-role URL using postgresql+psycopg>' \
  .venv/bin/uvicorn processiq.api:app --host 127.0.0.1 --port 8000
```

```sh
cd frontend
npm run dev
```

Open [the local workspace](http://127.0.0.1:5173). Under **Workflow Automation**, sign in as the analyst, select a template, draft a proposal for `DEMO-0001`, and submit it. Sign out and sign in as the independent manager to approve and simulate it. The simulation writes local workflow and audit records. Running the synthetic analytics alone requires only the API and frontend commands with the database variable omitted.

## Verification

Run `.venv/bin/python -m pytest`. Set `PROCESSIQ_TEST_DATABASE_URL` to a **migrated disposable database** URL to include the live concurrent-approval test. That test creates fixture accounts and audit records.

Run `npx playwright install chromium` from `frontend`, then `npm run test:e2e`. To enable the workflow checks, configure `DATABASE_URL` for a migrated disposable database and set `PROCESSIQ_E2E_ANALYST`, `PROCESSIQ_E2E_MANAGER` and `PROCESSIQ_E2E_PASSWORD` for two pre-created fixture accounts sharing the given fixture-only test password.

Local verification uses loopback HTTP with Chromium. The six browser checks ran with this restricted runtime role. External reverse-proxy deployment and security scans remain release checks.

## Database recovery rehearsal

Create an empty destination database on the same PostgreSQL major version with pgvector available. Use a protected path for the dump and keep connection credentials in the operator environment or credential store.

```sh
pg_dump --format=custom --file=processiq.dump "$PROCESSIQ_SOURCE_DATABASE"
pg_restore --exit-on-error --no-owner --no-privileges \
  --dbname="$PROCESSIQ_RESTORE_DATABASE" processiq.dump
```

Compare workflow, decision and audit counts with the source. Verify the vector extension and the append-only audit trigger. Apply deployment-specific grants separately before bringing a restored database online. The local rehearsal restored into a fresh database with matching counts and triggered the expected rejection of an audit update.

## Native investigations

Install and start the native Ollama service with the pinned models listed in [the investigation guide](AGENT_ARCHITECTURE.md). Prepare the owner-managed schema and the checkpoint tables, then grant privileges to the runtime identity.

```sh
export PYTHONPATH=backend
.venv/bin/alembic upgrade head
.venv/bin/python -m processiq.services.worker
.venv/bin/python scripts/provision_runtime.py
```

These commands use `MIGRATION_DATABASE_URL`. The provisioning script takes `PROCESSIQ_RUNTIME_PASSWORD` and optionally `PROCESSIQ_RUNTIME_ROLE`. The API uses the corresponding `DATABASE_URL` and `PROCESSIQ_AGENT_WORKER=1`. Start it on loopback with Uvicorn. Create a separate admin account to upload the fictional corpus through Knowledge Intelligence and share it with analysts and managers.

Use the following question in AI Investigation with the combined evidence mode.

> Get the timeline for DEMO-0001. What does fictional invoice intake policy say about receipt references?

Review the execution events, item output and selected source passages. Draft a workflow from the completed finding, submit it, then reopen the source evidence and simulate it as a separate authorized manager. The on-demand screening trigger also creates review drafts for deterministic findings in bounded groups. It reuses each dataset/item draft across retries and leaves submission and approval to staff.

## Local Compose and monitoring

Set `PROCESSIQ_MIGRATION_PASSWORD`, `PROCESSIQ_RUNTIME_PASSWORD`, `PROCESSIQ_MIGRATION_URL` and `PROCESSIQ_RUNTIME_URL` with distinct local credentials. Compose URLs use `postgresql+psycopg`, database `processiq`, hostname `db`, and users `processiq_migrator` and `processiq_runtime`. If enabling monitoring, set `PROCESSIQ_GRAFANA_AUTH_BASIC_ENABLED=true` and a separate `PROCESSIQ_GRAFANA_PASSWORD`.

```sh
docker compose up --build -d --wait
docker compose run --rm migrate .venv/bin/python -m processiq.services.sessions admin@example.test admin
docker compose --profile monitoring up -d --wait
```

The reverse proxy exposes only the chosen loopback port, default `5173`. The API reaches native Ollama through Docker Desktop's `host.docker.internal` address. Prometheus is on loopback port `9095` and Grafana on `3100` with the provisioned **ProcessIQ runtime** dashboard. Event row IDs, model turns and workflow state are persisted in PostgreSQL. Prometheus aggregates counters and latency without question, actor or case labels. The metrics process resets its counters on API restart.

Stop services with `docker compose down`. A normal shutdown preserves the named PostgreSQL volume. Backups contain user records, retrieval sources and investigation evidence and require the same access controls as the database.

## Security gates

GitHub Actions runs Ruff, backend and PostgreSQL tests, ESLint, TypeScript, Chromium, axe and strict dependency audits. The separate security job scans source for secrets and checks source and runtime images for high and critical vulnerabilities. Native model evaluations require an operator's native Ollama and a disposable database.

```sh
PYTHONPATH=backend PROCESSIQ_AGENT_WORKER=1 \
  .venv/bin/python scripts/verify_native_workspace.py --output /tmp/processiq-native-evaluation.json
```

Provide `DATABASE_URL` for a fresh migrated test database with LangGraph checkpoints. See the release audit for executed security checks and outstanding findings.

## Release sprint checks

The final runtime image uses pinned Ubuntu 24.04 and Python 3.12. The proxy uses the pinned upstream Nginx unprivileged 1.30.9 image. The installer runs in the build stage, and the API still runs as UID 10001. [Container security](container-security.md) records the strict scan and original affected packages.

Use the hosted workflow for clean-checkout backend, synthetic-demo, lint, browser, source/history and image tests. Native Ollama evidence is measured on a separately provisioned local host without hosted model inference.

```sh
PYTHONPATH=backend .venv/bin/python scripts/evaluate_sprint.py \
  --native-limit 12 --seconds 480 --fixtures --persist --output /tmp/processiq-evaluation.json
```

The benchmark expects a disposable migrated database. The optional deterministic tests require `PROCESSIQ_TEST_DATABASE_URL`. It writes completed rows incrementally, and the report distinguishes skipped cases, native graph scoring, retrieval with native embeddings and deterministic fixture results.

To run the native browser scenario, configure the three fixture accounts and the Compose proxy URL, then select only the dedicated test.

```sh
cd frontend
npm run test:e2e -- --project=desktop native-investigation.spec.ts
```

Set `PROCESSIQ_E2E_NATIVE_URL`, `PROCESSIQ_E2E_ANALYST`, `PROCESSIQ_E2E_MANAGER`, `PROCESSIQ_E2E_ADMIN` and `PROCESSIQ_E2E_PASSWORD` in the test environment. Live investigation events and curated benchmark JSON identify the evaluated model and prompt version. Worker log messages contain structured event type, attempt, stage, stop reason and token counts. They omit questions, document bodies and credentials.
## ProcessIQ 1.1 local verification endpoints

- The Compose proxy binds to loopback. Set `PROCESSIQ_PORT=15173` to use the local review URL.
- Reopen a protected view with `?view=evaluation` or `?view=investigate`. The workspace loads the dedicated sign-in screen when the session has expired.
- The separate worker lock is released when its PostgreSQL session ends. After a restart, an abandoned run becomes failed or cancelled and records `worker_restart`. Use the displayed Retry control to start another recorded attempt.
- The optional monitoring profile exposes Prometheus on port 9095 and Grafana on port 3100. Keep credentials in local environment configuration.
- Import measured synthetic evaluation reports using the database operator role. The API runtime role reads evaluation rows and has no insert permission. The workspace displays retrieval and evidence-check scores from the saved rows.
