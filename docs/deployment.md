# Local development setup

The default analytics views use the synthetic fixture. Workflow Automation requires a local PostgreSQL database with pgvector and two separate users for the happy path.

## Install and start

Use Python 3.12 and the committed locks. Keep at least 3 GiB free after downloading dependencies.

```sh
uv sync --locked --extra dev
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
