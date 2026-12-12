"""Install PostgreSQL privileges for the ProcessIQ runtime identity."""

import os

import psycopg
from psycopg import sql

GRANTS = {
    "SELECT": ["app_users", "evaluation_runs"],
    "SELECT, INSERT, UPDATE": ["login_budget", "workflows", "documents", "agent_runs",
                               "checkpoints", "checkpoint_blobs", "checkpoint_writes"],
    "SELECT, INSERT, DELETE": ["sessions"],
    "SELECT, INSERT": ["workflow_actions", "run_events", "document_versions", "chunks", "audit_events"],
}


def provision():
    url = os.environ["MIGRATION_DATABASE_URL"].replace("postgresql+psycopg://", "postgresql://", 1)
    role = os.environ.get("PROCESSIQ_RUNTIME_ROLE", "processiq_runtime")
    password = os.environ["PROCESSIQ_RUNTIME_PASSWORD"]
    if len(password) < 16:
        raise ValueError("Provide a runtime password with at least sixteen characters")
    identifier = sql.Identifier(role)
    with psycopg.connect(url) as connection:
        if not connection.execute("SELECT 1 FROM pg_roles WHERE rolname=%s", (role,)).fetchone():
            connection.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(identifier, sql.Literal(password)))
        connection.execute(sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(identifier))
        for privileges, names in GRANTS.items():
            for table in names:
                connection.execute(sql.SQL("GRANT {} ON {} TO {}").format(
                    sql.SQL(privileges), sql.Identifier(table), identifier,
                ))
        for sequence in ("audit_events_id_seq", "run_events_id_seq"):
            connection.execute(sql.SQL("GRANT USAGE ON SEQUENCE {} TO {}").format(
                sql.Identifier(sequence), identifier,
            ))
        connection.execute(sql.SQL("GRANT UPDATE (role,active) ON app_users TO {}").format(identifier))


if __name__ == "__main__":
    provision()
