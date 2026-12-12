# ProcessIQ AI

Local procurement process intelligence, evidence-backed Ollama investigations and human-reviewed workflow simulation. The current demo uses a fictional fixture. See [PROGRESS.md](PROGRESS.md) and [RELEASE_AUDIT.md](RELEASE_AUDIT.md) for acceptance status.

## Quick start

```sh
uv sync --python 3.12 --locked --extra dev
.venv/bin/python -m pytest
.venv/bin/uvicorn processiq.api:app --host 127.0.0.1 --port 8000
```

In another terminal, run `cd frontend && npm ci && npm run dev`, then open [ProcessIQ](http://127.0.0.1:5173). Command Center, Process Intelligence, Transactions and Compliance & Risk use the synthetic fixture by default. [Local deployment](docs/deployment.md) covers optional PostgreSQL setup and the separate analyst and manager accounts for Workflow Automation. The same guide covers the ten-view workspace, native investigations and optional Compose monitoring.

For ingestion with only Python 3.12 and the standard library:

```sh
PYTHONPATH=backend python3.12 -m processiq.cli data/fixtures/procurement.xes --provenance synthetic --json-only
```

[Data provenance](docs/data-provenance.md) records the BPI attribution, license and acquisition status. [Learning guide](LEARNING_GUIDE.md) maps the running demo to the implementation.
