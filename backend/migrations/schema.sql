CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE app_users (
 id text PRIMARY KEY, email text UNIQUE NOT NULL, password_hash text NOT NULL,
 role text NOT NULL CHECK (role IN ('analyst','manager','admin')), active boolean NOT NULL DEFAULT true,
 created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE sessions (
 token_hash text PRIMARY KEY, user_id text NOT NULL REFERENCES app_users(id),
 expires_at timestamptz NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX sessions_expiry ON sessions(expires_at);
CREATE TABLE documents (
 id text PRIMARY KEY, owner_id text NOT NULL REFERENCES app_users(id), title text NOT NULL,
 allowed_roles jsonb NOT NULL, deleted boolean NOT NULL DEFAULT false,
 current_version integer NOT NULL DEFAULT 0, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE document_versions (
 document_id text NOT NULL REFERENCES documents(id), version integer NOT NULL,
 checksum text NOT NULL, filename text NOT NULL, text_content text NOT NULL,
 embedding_model text NOT NULL, embedding_digest text NOT NULL, chunk_config jsonb NOT NULL,
 created_at timestamptz NOT NULL DEFAULT now(), PRIMARY KEY(document_id, version)
);
CREATE TABLE chunks (
 citation text PRIMARY KEY, document_id text NOT NULL, version integer NOT NULL,
 ordinal integer NOT NULL, heading text NOT NULL, content text NOT NULL,
 embedding vector(768) NOT NULL,
 lexemes tsvector GENERATED ALWAYS AS (to_tsvector('english', content)) STORED,
 FOREIGN KEY(document_id,version) REFERENCES document_versions(document_id,version)
);
CREATE INDEX chunks_lexical ON chunks USING gin(lexemes);
-- Exact vector search is deliberate for a small corpus. Measure before adding HNSW RAM cost.
CREATE TABLE agent_runs (
 id text PRIMARY KEY, owner_id text NOT NULL REFERENCES app_users(id), question text NOT NULL,
 status text NOT NULL DEFAULT 'queued' CHECK(status IN ('queued','running','completed','failed','cancelled')),
 cancel_requested boolean NOT NULL DEFAULT false, attempt integer NOT NULL DEFAULT 0,
 result jsonb, error text, config jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT now(),
 updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX agent_queue ON agent_runs(status,created_at);
CREATE TABLE run_events (
 id bigserial PRIMARY KEY, run_id text NOT NULL REFERENCES agent_runs(id),
 kind text NOT NULL, payload jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE workflows (
 id text PRIMARY KEY, owner_id text NOT NULL REFERENCES app_users(id), template text NOT NULL,
 case_id text NOT NULL, proposal text NOT NULL, evidence jsonb NOT NULL,
 status text NOT NULL DEFAULT 'draft' CHECK(status IN ('draft','pending_approval','approved','rejected','simulated')),
 revision integer NOT NULL DEFAULT 1, idempotency_key text NOT NULL, created_at timestamptz NOT NULL DEFAULT now(),
 UNIQUE(owner_id,idempotency_key)
);
CREATE TABLE workflow_actions (
 workflow_id text NOT NULL REFERENCES workflows(id), idempotency_key text NOT NULL,
 actor_id text NOT NULL REFERENCES app_users(id), action text NOT NULL, result jsonb NOT NULL,
 created_at timestamptz NOT NULL DEFAULT now(), PRIMARY KEY(workflow_id,idempotency_key)
);
CREATE TABLE audit_events (
 id bigserial PRIMARY KEY, actor_id text NOT NULL, action text NOT NULL, target_id text NOT NULL,
 details jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE FUNCTION forbid_history_mutation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN RAISE EXCEPTION 'Append-only history'; END; $$;
CREATE TRIGGER audit_immutable BEFORE UPDATE OR DELETE ON audit_events FOR EACH ROW EXECUTE FUNCTION forbid_history_mutation();
CREATE TRIGGER run_events_immutable BEFORE UPDATE OR DELETE ON run_events FOR EACH ROW EXECUTE FUNCTION forbid_history_mutation();
CREATE TRIGGER workflow_actions_immutable BEFORE UPDATE OR DELETE ON workflow_actions FOR EACH ROW EXECUTE FUNCTION forbid_history_mutation();
CREATE TABLE evaluation_runs (
 id text PRIMARY KEY, owner_id text NOT NULL REFERENCES app_users(id), kind text NOT NULL,
 config jsonb NOT NULL, results jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
);
