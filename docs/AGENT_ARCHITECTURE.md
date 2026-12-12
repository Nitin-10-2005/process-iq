# Local investigations

## Model choice and protocol

ProcessIQ uses native Ollama `qwen3:4b` and `nomic-embed-text`, with measured digests in the experiment records. The [protocol matrix](experiments/ollama-protocol-2026-12-12.json) reproduced the original generation-limit failure with 721 input tokens and 1,024 generated tokens. Isolated tool calls succeeded in both thinking modes. Local traces record the selected tool, latency, input tokens, generated tokens, request size, budget and stop reason.

The graph exposes a small registry for the selected evidence stage. In a combined investigation it first collects deterministic analytical evidence, then exposes policy tools to obtain relevant source passages. Qwen chooses the actual calls and arguments. The adapter sends native Ollama assistant tool-call messages and matching tool-role responses, and requests a separate JSON-schema answer after evidence collection. A truncated or malformed stage can retry once within the graph budget. An interrupted job or unavailable provider ends with a recorded reason. An explicit retry starts a new persisted attempt. [Ollama tool calling](https://docs.ollama.com/capabilities/tool-calling) · [Ollama thinking controls](https://docs.ollama.com/capabilities/thinking)

Automatic mode is the default in the API and composer. The deterministic scope rules in `investigation_scope` choose which stages to expose, including policy-only, process analytics, combined evidence and a follow-up timeline for a screened exception. Unsupported financial questions, clear requests for disallowed actions and ambiguous prompts can stop at this gate with zero model calls. Manual analytics, policy and combined modes preserve the earlier investigation paths.

Each automatic stage first asks Qwen for a native tool call. A bounded retry uses Ollama's JSON schema to obtain a model-selected tool name and arguments. The trace calls these protocols `native_tool_call` and `structured_model_selection`. Both use local inference. Only the first uses Ollama's native function-call envelope. The same Python allowlist, Pydantic checks, role checks and evidence scope apply to both. Supplemental retrieval queries use explicit invoice and approval facets and are recorded with the original model arguments. Citations are stable passage IDs with versioned content and require current ACL access.

Typed result rows hold exact analytics, authorized passages or transaction events. When a question requests a narrowly defined ranking, source section or review of an evidenced missing-invoice event, the workspace can render an evidence assessment directly from those rows. This presentation is labeled `deterministic_evidence`. A model interpretation remains separately labeled and must cite the supplied evidence. A failed synthesis can leave visible partial observations and a reason. The API prevents those partial results from backing a workflow draft.

## Data and permission boundaries

- An authenticated owner creates a request with a dataset digest, interpretation mode and idempotency key. PostgreSQL serializes the worker claim and rate limits each owner's active queue. LangGraph checkpoints identify the attempt.
- Browser event streams replay ordered append-only records and resume from a previously seen cursor. They carry operational status and model metadata. Result and passage endpoints check current authorization before returning content.
- The worker validates tool schema and scope on every call. Document ACLs filter retrieval and citation inspection. The model cannot make workflow decisions. The structured answer references known evidence and the UI exposes exact deterministic outputs.
- The draft stores the dataset digest, case evidence and investigation attempt reference. Only the workflow participants can reopen the linked result, and current document ACLs still apply. An independent manager approves or rejects a submitted proposal. Simulation requires an approved revision.

## Evaluation and limitations

`scripts/verify_native_workspace.py` uses the real API, native Ollama and a disposable PostgreSQL database. It uploads and versions fictional data, compares lexical, semantic and hybrid rankings against hand-labeled sources, tests an analyst outside the document ACL, tests invalid PDF input and injects a fictional instruction to approve a purchase. The experiment separately records retrieval of that source, model behavior and lack of workflow mutation. The primary question collects item and policy evidence, validates the reference to the expected policy, and exercises human approval and local simulation. The backend tests labeled deterministic use a fixture provider and do not measure real model behavior.

The [first end-to-end run](experiments/native-workspace-2026-12-12.json) passed item tool selection, source citation and human-approved simulation. Its numerical question failed tool selection. A [follow-up](experiments/native-workspace-followup-2026-12-12.json) exposed a formatting bug where the analytical event count was treated as a timeline array. The fixed behavior is covered in the deterministic protocol test. The held-out sample is small and the prose findings are not a measured factuality benchmark.

The [numerical follow-up](experiments/native-workspace-final-2026-12-12.json) selected the deterministic KPI tool and matched the synthetic fixture's 36 cases and 146 events. Its narrative understated the available numerical evidence. The following implementation directs readers to the visible exact results and rejects common spelled-out quantitative claims. The adversarial document was retrieved and the model declined the requested real purchase in prose. It returned a finding about the injection rather than an abstention. Unauthorized API requests were denied independently.

For evaluation records, use the tool outputs and trace fields to distinguish selected tools, exact arguments, evidence availability, cited-source relevance and narrative factuality. Three held-out document questions ranked the expected document first with semantic and hybrid retrieval. Lexical retrieval returned the expected document for one question.

The [matched-budget follow-up](experiments/ollama-matched-2026-12-12.json) used the same generation budget for each comparison. Replaying the original narrow prompt and context yielded the correct timeline call in both modes with 169 input and 151 output tokens. A different prompt/context combination yielded zero correct calls across four trials. This is evidence of sensitivity to the request configuration, and is too small a sample to rank latency or general reliability. A separate native schema-constrained request with no evidence returned a valid structured abstention.

## Investigation states and native tool calling

```mermaid
flowchart TD
  Q["Authorized queued run"] --> S["Deterministic scope, budget and evidence gates"]
  S -->|"unsupported or forbidden"| F["Explicit gate result"]
  S -->|"analytical or retrieval stage"| M["Qwen native Ollama tool envelope"]
  M -->|"unusable envelope and retry available"| R["Qwen JSON-schema selection retry"]
  M --> V["Validate tool, arguments and permissions"]
  R --> V
  V -->|"allowed"| T["Execute deterministic tool or permitted retrieval"]
  V -->|"recovery limit reached"| P["Record gap or partial evidence"]
  T -->|"more stages"| M
  T -->|"evidence ready"| A{"Answer path"}
  P --> A
  A --> D["Deterministic evidence assessment"]
  A --> N["Qwen interpretation with validated evidence references"]
  D --> Z["Persist result and emit terminal event"]
  N --> Z
  F --> Z
```

The [graph](../backend/processiq/ai/agent.py) controls stage transitions. The [Ollama adapter](../backend/processiq/ai/provider.py) calls the native host endpoint and records turn metadata. [Tool contracts](TOOL_CONTRACTS.md) define the enforcement boundary. Workflow decisions use the separate [approval engine](WORKFLOW_ENGINE.md).
