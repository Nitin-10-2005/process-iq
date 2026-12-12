# Learning guide

1. Start with the [local setup](docs/deployment.md). The synthetic fixture is the reproducible demo. The [data provenance](docs/data-provenance.md) shows how the real BPI bytes and derived profiles were verified.
2. Follow [ingestion](backend/processiq/ingestion.py) from bounded XES parsing through whole-case SHA-256 sampling. [Analytics](backend/processiq/analytics.py) computes durations, transitions and screening findings. [Storage](backend/processiq/storage.py) preserves timezone-aware events in DuckDB/Parquet.
3. Trace the [knowledge API](backend/processiq/knowledge_api.py) into [document indexing](backend/processiq/services/knowledge.py). The PostgreSQL version rows retain the checksum, embedding model digest and chunk configuration. The same ACL is checked during candidate selection, citation reopen and result display. The [fictional corpus](corpus/) provides the exercise material.
4. Follow [the investigation API](backend/processiq/agent_api.py) to the [queue](backend/processiq/services/investigations.py) and [worker](backend/processiq/services/worker.py). Inspect the [graph](backend/processiq/ai/agent.py), [native provider](backend/processiq/ai/provider.py) and [tool registry](backend/processiq/ai/tools.py). Read the [protocol experiment](docs/experiments/ollama-protocol-2026-12-12.json) alongside the [native end-to-end evaluation](docs/experiments/native-workspace-final-2026-12-12.json) to see which changes addressed the generation limit and which errors remain measured.
5. Follow an approved draft from [the React view](frontend/src/workflows.tsx) through [the session-protected API](backend/processiq/workspace_api.py), [the state policy](backend/processiq/services/workflow.py) and [the transactional store](backend/processiq/services/workflow_store.py). The same revision is locked before a decision, the outcome is idempotent, and the audit row is appended inside the transaction.
6. Read [sessions](backend/processiq/services/sessions.py) and the [initial schema](backend/migrations/schema.sql) for role checks, expiry, revocation and append-only constraints. Use the [release audit](RELEASE_AUDIT.md) to identify verified paths and release gates.

```mermaid
flowchart LR
  A[Analyst submits a question] --> Q[PostgreSQL investigation queue]
  Q --> G[LangGraph worker]
  G <--> M[Native Ollama Qwen]
  G --> T[Typed analytical tools]
  G --> R[Authorized policy retrieval]
  T --> E[Stored evidence and event trace]
  R --> E
  E --> D[Analyst drafts a proposal]
  D --> H[Independent manager review]
  H --> S[Local simulation and append-only audit]
```

## Read the important code in place

| Path | What to trace |
|---|---|
| [ingestion.py](backend/processiq/ingestion.py) | The XES streaming parser, timestamp normalization and deterministic case selection. Notice that ordering and sampling happen at case granularity. |
| [analytics.py](backend/processiq/analytics.py) | The adjacent-event iteration and percentile interpolation. Read the screen rules with the synthetic fixture open. |
| [agent.py](backend/processiq/ai/agent.py) | The graph nodes and conditional edges for proposal, tool execution and final evidence-backed composition. Read the retry predicates with their deterministic protocol tests. |
| [tools.py](backend/processiq/ai/tools.py) | Pydantic schemas document data types for the model. The execution function applies its own allowlist, role check and validation. |
| [knowledge.py](backend/processiq/services/knowledge.py) | Parameterized PostgreSQL queries, source version checks, ACLs and fusion of two rankings. |
| [workflow_store.py](backend/processiq/services/workflow_store.py) | `SELECT … FOR UPDATE`, concurrent revision checks, replay of an idempotency response and append-only audit. |
| [investigations.tsx](frontend/src/investigations.tsx) | Query caching, EventSource lifecycle, exact item measurements and citation inspection. |
| [verify.yml](.github/workflows/verify.yml) | Isolation of the paid-service-free test job and the strict security job. |

## ProcessIQ 1.1 investigation walkthrough

Open [the graph](backend/processiq/ai/agent.py) at `initial_state`. The scope and stage tuple constrain which questions reach which tools. The model chooses a typed call from the offered tools. In automatic mode the second attempt accepts a JSON-schema selection when the first Ollama tool envelope is absent or unusable.

```python
if state["stage"] == len(state["stages"]):
    return "final"
return "tools" if state["calls"] else "model"
```

The first branch lets unsupported or unauthorized requests finish immediately. The final state distinguishes an evidence gate, a directly rendered evidence assessment and a validated model interpretation. The two tool-selection protocols converge at the same execution and authorization checks. Follow a saved run in [the investigator](frontend/src/investigations.tsx) to see the resulting evidence and trace labels.

Read the session-level advisory lock in [the worker](backend/processiq/services/worker.py). It lets one worker own the queue while PostgreSQL sees the connection. Closing that connection releases the lock so a restarted worker can mark the previous attempt interrupted and continue queued work. The former timeout-only design allowed an abandoned run to stall subsequent work.

Practice with the synthetic fixture.

1. Select a frequent process activity, open related transactions and sort by observed span. Trace the query parameters in [the cases API](backend/processiq/api.py). Explain why sorting after cutting the page would give the wrong result.
2. Ask for bottlenecks, invoice corrections and invoice policy. Compare the model selection origin with each result's evidence origin. Find the point where deterministic measurements enter the UI.
3. Submit an item-linked draft, inspect it from an independent manager account and open its audit history after simulation. Explain why evidence access is checked again when a citation is reopened.
4. Compare the protocol and benchmark rows for the same question. Explain what a generation-limit failure can reveal about model or prompt behavior and what it leaves unknown.

Interview question. How would you make the policy query expansion more general without increasing exposure to prompt injection? Discuss retrieval coverage, section-level relevance labels, citation ACLs and the distinction between model judgment and data-backed measurements.

### Two short code readings

The analytics module constructs adjacent pairs directly.

```python
for left, right in pairwise(ordered):
    edges[(left.activity, right.activity)].append(
        (right.timestamp - left.timestamp).total_seconds() / 3600)
```

`pairwise` never combines separate traces. The edge count measures repeated occurrences of the same ordered pair and supports both mean and tail gap statistics. Item count, case count and transition count answer different procurement questions.

The graph uses conditional edges and a separate final node.

```python
graph.add_conditional_edges("model", route_after_model)
graph.add_conditional_edges("tools", route_after_tools)
graph.add_edge("final", END)
```

Inspect how an Ollama turn contributes validated evidence before the response model can cite it. A retry changes the prompt and tracks its own attempt; it never adds an approval capability.

### Interview questions

1. Why is hashing case IDs before sampling preferable to sampling individual XES events for process discovery?
2. Where is a correlation between a long transition and a supplier handed off to human review?
3. When a document version changes, how does a historical citation remain stable while access is rechecked?
4. How would you distinguish a retrieve failure, a wrong tool argument and an unsupported numerical claim in the benchmark?
5. Why is a row lock needed in addition to an idempotency key? What should happen if two managers act at the same time?
6. What does an SSE cursor guarantee after reconnecting? What state belongs in the database instead of the browser?
7. How can a synthetic demonstration pass while the container security gate remains red?

### Practical exercises

- Generate or inspect the synthetic trace and calculate one transition gap by hand. Check the result against the API and Parquet row count.
- Pick a case from [the benchmark catalog](evaluation/sprint-cases.tsv). Compare the model-selected arguments with the expected criterion, then trace the value through the evidence panel.
- Run lexical and hybrid search for the same fictional policy. Explain differences using the passage text and document rank.
- As an analyst, draft a simulation and then attempt to approve your own draft. Repeat as an independent manager and inspect the audit row and stream trace.
- Restore a disposable database from the custom-format backup and verify counts, citations and append-only behavior.
