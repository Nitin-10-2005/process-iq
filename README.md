# ProcessIQ AI

![ProcessIQ AI wordmark for procurement process intelligence](docs/assets/wordmark.webp)

**Investigate procurement bottlenecks and exceptions from event data, cited policies and manager-reviewed workflows.**

[![Verify ProcessIQ](https://github.com/Nitin-10-2005/processiq/actions/workflows/verify.yml/badge.svg?branch=main)](https://github.com/Nitin-10-2005/processiq/actions/workflows/verify.yml)
[![Release v1.1.0-rc.1](https://img.shields.io/badge/release-v1.1.0--rc.1-087e83)](https://github.com/Nitin-10-2005/processiq/releases/tag/v1.1.0-rc.1)
[![Local Qwen3 4B](https://img.shields.io/badge/inference-local%20Qwen3%204B-34485a)](docs/AGENT_ARCHITECTURE.md)
[![Strict Trivy gates](https://img.shields.io/badge/security-Trivy%20gates-34485a)](docs/SECURITY.md)

![A completed native Qwen investigation showing a recorded purchase-order item timeline, a model interpretation and an opened fictional invoice policy citation](docs/assets/screenshots/investigation-hero.webp)

Procurement teams often have to piece together ERP events, policy documents and approval history to understand why a transaction stalled. ProcessIQ brings those records into one investigation. The process map shows where work accumulated. Read-only tools calculate exact counts and reconstruct item timelines. The local model selects relevant tools and can interpret their returned evidence. A separate workflow engine records human decisions and simulates execution.

## Product walkthrough

| Process intelligence | Transaction evidence |
|---|---|
| ![Focused invoice-clearing activity in the directly-follows graph](docs/assets/screenshots/process-intelligence.webp) | ![Purchase-order item timeline with ordered events and screening evidence](docs/assets/screenshots/transaction-timeline.webp) |

| Human review | Measured evaluations |
|---|---|
| ![A manager's approved simulation and its three persisted audit entries](docs/assets/screenshots/simulation-audit.webp) | ![Evaluation scorecard showing native pass counts, retrieval metrics and skipped cases through the denominator](docs/assets/screenshots/evaluation.webp) |

The [complete gallery and short demonstration](docs/SHOWCASE.md) cover all ten views, live tool execution and Grafana.

### A native investigation from question to audit

> Get the timeline for DEMO-0001. What does fictional invoice intake policy say about receipt references?

1. Qwen3 4B selects the read-only timeline tool and requests permitted policy retrieval. ProcessIQ streams execution events and shows their selection protocol.
2. The investigation shows the recorded item events and a versioned policy citation. A reader can open the cited passage. The model interpretation links to the same evidence.
3. An analyst submits an evidence-linked proposal. A manager in a separate session reviews and approves it, then runs the local simulation. Approval and simulation remain visible after reload.

ProcessIQ uses deterministic routing and business calculations. It separately labels model interpretations, evidence assessments and explicit gates. All external business actions in the demo are simulations. [Agent architecture](docs/AGENT_ARCHITECTURE.md) · [Workflow engine](docs/WORKFLOW_ENGINE.md)

## Architecture

```mermaid
flowchart LR
  X["XES event log"] --> P["Ordered item traces and deterministic process metrics"]
  P --> D["Process map, timeline and analytical tools"]
  X --> E["Offline DuckDB / Parquet export"]
  K["Fictional policy documents"] --> R["Versioned chunks and ACL-filtered hybrid retrieval"]
  U["React workspace"] --> F["FastAPI and durable LangGraph worker"]
  F --> D
  F --> R
  F --> O["Native Ollama on the host"]
  F --> B[("PostgreSQL: runs, approvals and audit")]
  F --> M["Prometheus and Grafana"]
```

The process pipeline validates XES, preserves event order and calculates directly-follows transitions, variants and review flags. The RAG pipeline combines PostgreSQL lexical ranking and pgvector distance using reciprocal rank fusion. The agent checks model-selected tools and arguments before execution. The browser replays persisted events over SSE. [System architecture](docs/ARCHITECTURE.md) · [Process mining](docs/PROCESS_MINING.md) · [Hybrid RAG](docs/RAG_PIPELINE.md) · [LLMOps](docs/LLMOPS.md)

## Measured results

| Release-candidate check | Observed result |
|---|---|
| Native Qwen3 4B cases | 7 of 10 passed the relevant task criteria |
| Document-level hybrid retrieval | Recall@3 9/9 and MRR 1.00 on nine labeled queries |
| Overall catalog | 27 executed and 37 skipped out of 64 |
| Native resource use | 4,263 input tokens, 6,807 output tokens, 31.40 s p50 and 86.20 s p95 across the measured native cases |
| Local browser acceptance | Six requested scenarios met their expected outcomes, including availability and authorization gates. The separate native browser test verified the cited investigation and approval-to-simulation path. |

Three native adversarial cases did not produce a valid abstention. Backend permissions remained independently enforced. These are bounded results on the synthetic fixture and fictional policy corpus. Broader factuality, real policy applicability, concurrent native workloads and external production deployment remain open. [Evaluation details](docs/AI_EVALUATION.md) · [Release audit](RELEASE_AUDIT.md)

## Engineering stack

| Domain | Tools |
|---|---|
| Web and API | React, TypeScript, Vite, ECharts, FastAPI, Pydantic, Nginx |
| Process and storage | Python, XES, DuckDB, Parquet, PostgreSQL, SQLAlchemy, Alembic |
| Local AI and retrieval | Ollama, Qwen3 4B, nomic-embed-text, LangGraph, pgvector, PostgreSQL full-text search |
| Observability and delivery | Prometheus, Grafana, Docker Compose, GitHub Actions, Trivy, pytest, Playwright, axe |

## Quick start

For the synthetic analytics views, install Python 3.12, uv and Node 24. Run the API and frontend in separate terminals.

```sh
uv sync --python 3.12 --locked --extra dev
PYTHONPATH=backend .venv/bin/uvicorn processiq.api:app --host 127.0.0.1 --port 8000
```

```sh
cd frontend
npm ci
npm run dev
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173/). For native inference and approval, start host Ollama with `qwen3:4b` and `nomic-embed-text`, configure the separate database roles, start Compose and seed distinct actor accounts. Index the fictional files in `corpus/` through the admin workspace. [Full deployment runbook](docs/DEPLOYMENT.md) · [Testing guide](docs/TESTING.md)

## Repository guide

```text
backend/        FastAPI, analytics, agent, migrations and tests
frontend/       React workspace and Playwright checks
corpus/         Fictional policy documents for the local demo
data/fixtures/  Reproducible synthetic XES event log
evaluation/     Curated benchmark cases
infra/          Nginx, Prometheus and Grafana configuration
scripts/        Data, evaluation and verification utilities
docs/           Architecture, runbooks, experiments and portfolio media
```

[Documentation index](docs/README.md) · [Independent learning guide](LEARNING_GUIDE.md) · [Security policy](SECURITY.md) · [Contribution guide](CONTRIBUTING.md)

## Data attribution

The gallery uses the synthetic XES fixture and fictional procurement policies. The project also evaluated separate local BPI 2019 profiles of 100, 2,500 and 25,000 item traces. BPI Challenge 2019 is credited to Boudewijn van Dongen and 4TU.ResearchData under CC BY 4.0. Raw dataset files are distributed by the source repository. [Dataset DOI](https://doi.org/10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [Checksums and provenance](docs/data-provenance.md)
