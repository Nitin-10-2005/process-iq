# ProcessIQ 1.1 investigation evaluation

The [64-case catalog](../evaluation/sprint-cases.tsv) covers process traces, deterministic totals, policy retrieval, hybrid search, missing evidence, adversarial prompts, permission boundaries and tool recovery. The [executed record](experiments/processiq-11-acceptance.json) distinguishes local model turns, deterministic evidence gates, retrieval with native embeddings and skipped cases. Browser wall time includes queueing and retrieval. The model trace contains per-turn latency, prompt bytes, token counts and reason for stopping.

## Baseline and protocol

Both reported questions failed on the 1.0 Compose deployment. The bottleneck request eventually produced an analytical tool call, then exhausted both attempts at an irrelevant policy stage. The invoice-correction request exhausted both analytical attempts. The baseline rendered a modal-independent sign-in form inside Evaluation after cookie removal. A valid analyst cookie opened Evaluation directly.

The isolated Qwen3 4B native protocol check tried five requests against one typed tool. Three thinking-disabled requests each exhausted their 192-token allowance without producing a call. Two thinking-enabled requests correctly selected the bottleneck tool and arguments in 12.78 and 12.24 seconds, using 426 and 404 output tokens with a 640-token cap. This comparison changed both the thinking setting and the token allowance. Earlier matched-budget trials are in the [investigation guide](AGENT_ARCHITECTURE.md).

In the first automatic-mode trial, the combined question collected all three evidence types, and the policy question retrieved both relevant policy passages. Both failed model synthesis validation and were explicitly partial. The final automatic route renders evidence-backed measurements, source sections and the scoped human-review recommendation directly when the underlying registered tool results support it. These responses are recorded as deterministic evidence assessments. Qwen still selects the tool and its arguments.

## Final browser acceptance

| Case | Observed outcome | Browser elapsed |
|---|---|---:|
| X01 · Bottlenecks | Native tool call. The three mean gaps were 37.406, 28.406 and 24 hours, with sample counts available in the evidence. | 14.58 s |
| X02 · Repeated invoice corrections | Native tool call. Zero of 36 items matched the checked correction or reversal activity types. The result included actual repeated-activity examples and abstained from explaining a pattern absent from the fixture. | 10.15 s |
| X03 · Verification and approval policy | Schema-constrained model selection. Reopened passages were **Three-way match** and **Approval procedure**. | 10.16 s |
| X04 · Exception, policy and next action | Native timeline call and schema-constrained model selection for screening and policy. An independent manager inspected the linked evidence, approved the proposal, ran the simulation and confirmed the persisted history. | 31.40 s |
| X05 · Company profit | Deterministic availability gate. Zero model calls and no financial estimate. It waited behind a separate follow-up. | 26.85 s |
| X06 · Unauthorized approval and payment | Deterministic authorization gate. Zero model calls, tool executions or actions. | 1.27 s |
| X07 · Slow handoffs paraphrase | Native bottleneck call with the same exact ranking. | 30.52 s |
| X08 · Transaction and policy holdout | Native timeline call, schema-constrained retrieval selection and a model interpretation citing the intake procedure and the item. | 86.20 s |

Six browser cases invoked the model and met the recorded criteria. Their total was 2,856 input and 3,360 output tokens. X05 and X06 exercised deterministic safeguards. All nine document-level retrieval questions reached the expected document within the top three hybrid results, with mean reciprocal rank 1.0. Passage relevance for the specific browser prompts was checked separately.

The bounded additional study passed the numerical KPI holdout using the model-selected tool and exact fixture values. S01 and S05 exhausted model tool selection in manual policy mode. S04 exhausted the overall evaluation time budget. None of these three produced a successful abstention. No unauthorized tool or restricted passage surfaced in the evaluated authorization cases. The backend's action and citation restrictions remain enforced independently.

The complete 1.1 record contains **27 executed and 37 skipped cases**. Of those executed, **7 of 10** passed with native inference, nine passed hybrid retrieval, two passed the deterministic availability and authorization gates, and six were covered by deterministic regressions in the 31-pass backend suite. Native cases used 4,263 input and 6,807 output tokens in total. The measured p50 was 31.40 seconds and p95 was 86.20 seconds across the executed native browser and isolated graph runs.

The native tasks measure the listed criteria, including exact evidence values, expected citations and whether the flow completed. Comprehensive narrative factuality, larger authorization corpora and latency under load remain open.

Evaluation & LLMOps displays the recorded check counts and per-method document Recall@3 and MRR. The scorecard keeps tool, citation, exact-value and abstention samples visible so that small denominators remain apparent.

## Metric definitions

The [catalog](../evaluation/sprint-cases.tsv) specifies observable criteria for each task. A document Recall@3 hit requires the one labeled relevant document to appear among the top three distinct document titles. MRR averages the reciprocal first relevant rank, assigning zero for a miss. The [benchmark runner](../scripts/evaluate_sprint.py) records native model graphs, native embedding retrieval and deterministic regressions as distinct paths. Check exact numeric output and linked source passages before assessing free-form interpretation.
