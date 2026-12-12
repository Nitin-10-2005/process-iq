# ProcessIQ AI showcase

The gallery captures the frozen `v1.1.0-rc.1` application at 1440 × 900 in a separate loopback workspace. Every screen uses synthetic item traces, fictional policies and example accounts. The demo timeline, workflow and monitoring data were recorded in that workspace. The evaluation screen displays the frozen [benchmark record](experiments/processiq-11-acceptance.json).

## From question to audit

[Open the animated WebP](assets/demo/native-investigation.webp) for a condensed sequence of actual browser frames. The sequence omits waiting time. The stills below show the same evidence and decisions at desktop resolution.

![Completed Qwen investigation with model interpretation, separate recorded data and opened fictional policy](assets/screenshots/investigation-hero.webp)

The analyst asked for the timeline of **DEMO-0001** and the fictional invoice intake policy on receipt references. Qwen3 4B made a native timeline tool call. After the policy tool envelope reached its generation limit, Qwen selected policy retrieval through the schema-constrained retry. The completed answer was a model interpretation with linked evidence. The capture recorded five model turns with 1,171 input and 1,131 output tokens. This run illustrates the workflow and sits outside the frozen evaluation denominators.

| Step | Capture |
|---|---|
| Ask about the recorded item and fictional policy | [Question composer](assets/screenshots/demo-question.webp) |
| Watch the worker execute the tool | [Live execution events](assets/screenshots/live-tool-execution.webp) |
| Inspect versioned source text and recorded events | [Expanded evidence in dark mode](assets/screenshots/expanded-evidence.webp) |
| Submit the evidence-linked proposal as analyst | [Pending proposal](assets/screenshots/analyst-submission.webp) |
| Inspect linked investigation as manager | [Independent approval](assets/screenshots/manager-approval.webp) |
| Reload the manager workspace after simulation | [Persisted approval, simulation and audit history](assets/screenshots/simulation-audit.webp) |

## Process and transaction views

### Executive Command Center

![Executive command center with actual synthetic item counts and category comparison](assets/screenshots/command-center.webp)

### Process Intelligence

![Dark directly-follows graph focused on Clear Invoice, with adjacent activities and measured gaps](assets/screenshots/process-intelligence.webp)

### Transaction Explorer

![Dark transaction view with the ordered event timeline for synthetic item DEMO-0001](assets/screenshots/transaction-timeline.webp)

### Compliance & Risk

![Screening review queue for synthetic process events](assets/screenshots/compliance-risk.webp)

## Knowledge, agent and operations views

### Knowledge Intelligence

![Hybrid search over the fictional corpus with an opened policy passage](assets/screenshots/knowledge-retrieval.webp)

### Agent Operations

![Persisted trace with native model turns, tool execution, latency and token counts](assets/screenshots/agent-operations.webp)

### Workflow Automation

![Manager workspace after reload with simulated status and the append-only decision history visible](assets/screenshots/simulation-audit.webp)

### Evaluation & LLMOps

![Frozen benchmark scorecard with document Recall at three, MRR and native pass count](assets/screenshots/evaluation.webp)

### Administration

![Runtime readiness, model identities and example accounts in the isolated workspace](assets/screenshots/administration.webp)

### Grafana

![Grafana showing request rates, a completed investigation outcome, model tokens and latency from the synthetic capture run](assets/screenshots/grafana.webp)

[Architecture](ARCHITECTURE.md) · [Local reproduction](DEPLOYMENT.md) · [Evaluation limits](AI_EVALUATION.md) · [Documentation index](README.md)
