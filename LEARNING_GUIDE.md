# Learning guide

1. Start with the [local setup](docs/DEPLOYMENT.md). The synthetic fixture is the reproducible demo. The [data provenance](docs/data-provenance.md) shows how the real BPI bytes and derived profiles were verified.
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

## An independent study route

Work through the modules in order. Start with the loopback analytics demo and use a disposable database for writes. Treat the native benchmark as a measurement exercise, with a record of timeouts and skipped cases.

### 1. Python and FastAPI

Open [domain.py](backend/processiq/domain.py), then trace `search_cases` in [api.py](backend/processiq/api.py). Python type annotations describe expected values. FastAPI and Pydantic use annotations and explicit query constraints to validate HTTP inputs and describe them in OpenAPI.

```python
@app.get("/api/v1/cases", dependencies=[Depends(analytics_access)])
```

**Practice.** Query by an item fragment, sort by observed hours, then send a limit above the declared maximum. Compare the output ordering and the validation error.

**Debug.** A request can fail at query validation, at the access dependency or during execution. Compare status codes and the server logs before changing the function.

**Interview.** Which guarantees come from a type hint, from Pydantic and from the endpoint's access dependency?

### 2. TypeScript, React and streaming

Follow `InvestigationWorkspace` in [investigations.tsx](frontend/src/investigations.tsx) from its typed query results and `useState` calls to the `useEffect` that opens a named event stream.

```ts
const source = new EventSource(`/api/v1/investigations/${selectedId}/events`);
```

**Practice.** Open a saved run, reload its URL and compare the visible timeline. Then disconnect a synthetic run briefly in Chromium's network tools and observe the replay.

**Debug.** Separate query-cache state from stream state. Trace owner and run IDs in query keys, stream cleanup on navigation and the last-event cursor in [the API](backend/processiq/agent_api.py).

**Interview.** Which UI state can be recreated after reload and which decisions require a durable server record?

### 3. SQL, PostgreSQL and workflow persistence

Start with [the schema](backend/migrations/schema.sql). Follow `act` in [workflow_store.py](backend/processiq/services/workflow_store.py). A transaction locks the selected workflow row, checks the expected revision and commits the outcome with the idempotency receipt and audit.

```python
row = one(connection, 'SELECT * FROM workflows WHERE id=:id FOR UPDATE', {'id': identifier})
```

**Practice.** Reproduce the independent-review path in a fresh fixture database. Run the concurrent-decision test and compare the final revision with the number of decision records.

**Debug.** A stale revision, duplicate request and forbidden self-approval have different causes. Inspect the returned status and the read-only history before retrying.

**Interview.** Why do revision checks, row locks and idempotency keys solve different problems?

### 4. Event data and process-mining algorithms

Read `ingest_xes` in [ingestion.py](backend/processiq/ingestion.py), `calculate` in [analytics.py](backend/processiq/analytics.py) and `export_parquet` in [storage.py](backend/processiq/storage.py). Complete-case sampling keeps a selected transaction's chronology intact. The adjacent-event loop and exact variants derive distinct operational views.

**Practice.** Compute one fixture transition gap manually, then inspect both the graph and the corresponding item timeline. Export a sample and compare its event rows using DuckDB.

**Debug.** Start with timestamp parsing, case selection and source positions if an edge appears to disagree with the timeline. Record which filters change the evidence.

**Interview.** Why can a long observed transition support a review while leaving causation unresolved?

### 5. Transformers, tokenization and native inference

A language model turns text into vocabulary tokens. Transformer attention weights information from preceding tokens, and autoregressive decoding produces output tokens iteratively. ProcessIQ calls a pre-trained local model. Read `OllamaProvider.chat` and `public_message` in [provider.py](backend/processiq/ai/provider.py). The adapter separates configured output budget, prompt bytes, measured token counts and stop reason.

**Practice.** Choose two prompts from [the protocol experiments](docs/experiments/ollama-protocol-2026-12-12.json). Compare their reported token use, answer shape and stop reason with a bounded new local run.

**Debug.** Determine whether a failing request exhausted generation length, failed to produce the tool envelope, or produced arguments that failed validation. Prompt bytes and tokens describe different measures of input size.

**Interview.** How do context length, decoding budget and a structured response format affect the reliability of a tool call?

### 6. Embeddings, pgvector, lexical search and RAG

Open `OllamaProvider.embed` in [provider.py](backend/processiq/ai/provider.py). The adapter supplies query and document prefixes to an embedding model and checks the vector dimensions. In `search` in [knowledge.py](backend/processiq/services/knowledge.py), PostgreSQL uses lexical terms and exact cosine distance for authorized candidates. [retrieval.py](backend/processiq/ai/retrieval.py) combines ranking positions.

```python
scores[identifier] = scores.get(identifier, 0.0) + 1 / (constant + rank)
```

**Practice.** Compare lexical, semantic and hybrid results for an exact approval phrase and a paraphrase. Change a document version in the disposable workspace and revisit a previous citation.

**Debug.** Inspect role access, selected version, model digest and lexical wording before tuning rank fusion. A relevant retrieved source and a correctly cited answer are separate checks.

**Interview.** Why fuse ranks instead of adding lexical scores to vector distances? How should saved citations behave after an ACL change?

### 7. LangGraph, tool calling, structured outputs and authorization

Trace `initial_state`, `build_graph` and `validate_answer` in [agent.py](backend/processiq/ai/agent.py). Compare `tool_schemas` with `execute_tool` in [tools.py](backend/processiq/ai/tools.py). The application narrows the candidate tools and validates any proposed call. Structured fallback retains model selection and uses a typed envelope. Some answers use deterministic evidence presentation.

**Practice.** Compare an observed process question, a missing-data question and an unauthorized action request. Mark where deterministic processing starts and where the model contributes.

**Debug.** Follow the attempt's checkpoint and execution events. Check the actor's role and tool arguments before interpreting model prose.

**Interview.** What could happen if a system enforced allowed operations only in the model prompt? Where should result authorization occur?

### 8. Evaluation, LLMOps, security and DevOps

Read [evaluate_sprint.py](scripts/evaluate_sprint.py), [metrics.py](backend/processiq/metrics.py), [verify.yml](.github/workflows/verify.yml) and [compose.yaml](compose.yaml). The workflow separates bounded native evaluation from hosted synthetic regression. Source, history, dependencies and both images have distinct gates. Prometheus labels are kept low-cardinality and Grafana aggregates process metrics.

**Practice.** Run a small native and retrieval subset, compute Recall@3 and MRR by hand, then compare it with the benchmark report and the runtime dashboard. Rehearse a database restore with the [runbook](docs/DEPLOYMENT.md).

**Debug.** Identify whether a zero series is missing telemetry, a completed zero count or a stopped scrape. For audit and ACL failures, inspect the runtime role before attempting changes.

**Interview.** What would you need to measure before claiming that the local benchmark predicts behavior under a real operator workload?
