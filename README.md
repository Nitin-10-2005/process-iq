# ProcessIQ AI

Local procurement process intelligence, evidence-backed Ollama investigations and human-reviewed workflow simulation. The current demo uses a fictional fixture. See [the release audit](RELEASE_AUDIT.md) for verified scope and outstanding release requirements.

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

## Engineering reference

- [Architecture and database](docs/architecture.md) and [API and tool contracts](docs/api.md)
- [Process mining and retrieval methodology](docs/methodology.md) and [dataset provenance](docs/data-provenance.md)
- [Native investigation guide](docs/investigations.md) and [curated evaluation cases](evaluation/sprint-cases.tsv)
- [Threat model](docs/threat-model.md), [container remediation](docs/container-security.md) and [deployment runbook](docs/deployment.md)

The synthetic fixture, fictional policy corpus and deterministic test providers are suitable for a local demonstration. The real BPI event log, model weights, database dumps and generated screenshots stay outside version control.
