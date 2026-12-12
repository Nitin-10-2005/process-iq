"""Persist investigation idempotency keys and ownership indexes."""

from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade():
    op.execute("ALTER TABLE agent_runs ADD COLUMN idempotency_key text")
    op.execute("CREATE UNIQUE INDEX agent_request_key ON agent_runs(owner_id,idempotency_key)")
    op.execute("CREATE INDEX agent_owner_created ON agent_runs(owner_id,created_at DESC)")
    op.execute("CREATE INDEX run_event_cursor ON run_events(run_id,id)")


def downgrade():
    raise RuntimeError("Destructive downgrade disabled")
