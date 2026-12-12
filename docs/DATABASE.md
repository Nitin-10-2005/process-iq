# PostgreSQL and entity relationships

Read the [initial schema](../backend/migrations/schema.sql), [Alembic revisions](../backend/migrations/versions/) and [runtime grants](../scripts/provision_runtime.py). Revision 0003 is the latest application release migration. The worker initializes its LangGraph checkpoint schema separately.

```mermaid
erDiagram
  APP_USERS ||--o{ SESSIONS : owns
  APP_USERS ||--o{ DOCUMENTS : owns
  DOCUMENTS ||--o{ DOCUMENT_VERSIONS : versions
  DOCUMENT_VERSIONS ||--o{ CHUNKS : contains
  APP_USERS ||--o{ AGENT_RUNS : requests
  AGENT_RUNS ||--o{ RUN_EVENTS : emits
  APP_USERS ||--o{ WORKFLOWS : drafts
  WORKFLOWS ||--o{ WORKFLOW_ACTIONS : records
  APP_USERS ||--o{ WORKFLOW_ACTIONS : acts
  APP_USERS ||--o{ EVALUATION_RUNS : owns
```

- Document version identity is a composite key. A chunk has a stable citation ID and a foreign key to its originating version.
- Investigations have owner-scoped idempotency and a persisted dataset digest. Reconnected clients use event identifiers. Worker checkpoints refer to a run and attempt through their thread ID.
- Proposal evidence, including the optional linked investigation, is stored in JSONB. That link is checked by the application. The ER diagram shows declared relationships.
- Audit events record actor, action, target and details. Triggers protect append-only history. A separate login budget tracks attempts.
- The migration owner changes schema and imports evaluation results. The runtime uses limited grants, including read-only evaluation access and audit inserts.

The [deployment runbook](DEPLOYMENT.md#database-recovery-rehearsal) covers restoring an isolated database and verifying record counts, extension availability and audit integrity.
