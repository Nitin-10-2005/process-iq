# Read-only agent tool contracts

[The registry](../backend/processiq/ai/tools.py) exposes a subset of operations per stage. `tool_schemas` describes arguments to Ollama. `execute_tool` checks the actor and the allowlist, validates the structured arguments and calls the domain function.

| Tool | Inputs | Result |
|---|---|---|
| `search_cases` | Item ID substring and bounded limit | Matching item summaries |
| `case_timeline` | Exact item ID | Summary and ordered recorded events |
| `operational_kpis` | Optional category | Deterministic counts, percentiles and review totals |
| `process_diagnostics` | Diagnostic kind and bounded limit | Ranked gaps, variants or cases with repeated activities |
| `invoice_rework` | Empty object | Matches for repeated correction or reversal event types and comparison examples |
| `find_exceptions` | Screening rule and bounded limit | Items whose deterministic rules request review |
| `compliance_checks` | Exact item ID | Screening findings for that item |
| `search_documents` | Query and bounded limit | Authorized fictional policy passages with stable citation IDs |
| `inspect_citation` | Citation ID | Exact permitted passage at its saved version |

Read the Pydantic models for the accepted enums and limits. The Python implementation supplies business counts and timestamps. A model may select a tool and interpret its result. Approval, payment and external execution have no registered tool. [Workflow boundaries](WORKFLOW_ENGINE.md)
