"""Persist a login attempt budget across API workers."""

from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade():
    op.execute("""
        CREATE TABLE login_budget (
            id boolean PRIMARY KEY CHECK (id),
            window_started timestamptz NOT NULL,
            attempts integer NOT NULL CHECK (attempts > 0)
        )
    """)


def downgrade():
    raise RuntimeError("Destructive downgrade disabled")
