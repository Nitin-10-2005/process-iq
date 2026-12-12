# Human approval and workflow persistence

The [state policy](../backend/processiq/services/workflow.py) declares valid transitions. The [persistence layer](../backend/processiq/services/workflow_store.py) checks access, revision and idempotency inside a row-locked transaction.

```mermaid
stateDiagram-v2
  [*] --> Draft
  Draft --> PendingApproval: Owner or administrator submits
  PendingApproval --> Approved: Independent manager or administrator approves
  PendingApproval --> Rejected: Independent manager or administrator rejects
  Approved --> Simulated: Authorized role runs local simulation
```

An analyst can draft a proposal with frozen item evidence and an eligible completed investigation reference. Current authorization governs re-opening linked citation text. Draft authors cannot approve or reject their own proposals, including authors with an elevated role.

A replay with a matching idempotency key returns the prior decision. Revision checks reject stale writes. The decision receipt, workflow state and append-only audit row commit together. Simulation advances the local state with a recorded receipt. External business actions are outside this workflow. [API routes](API.md) · [Database boundaries](DATABASE.md)
