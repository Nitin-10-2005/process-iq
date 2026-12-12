"""PostgreSQL persistence and role-independent database integrity constraints."""
from pathlib import Path

from alembic import op

revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    sql = (Path(__file__).resolve().parents[1] / 'schema.sql').read_text()
    # psycopg accepts the full migration using the underlying driver connection.
    op.get_bind().exec_driver_sql(sql)


def downgrade():
    raise RuntimeError('Destructive downgrade disabled; restore a verified backup instead')
