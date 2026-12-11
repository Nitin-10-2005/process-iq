"""SQLAlchemy transaction boundary; PostgreSQL is required, no silent SQLite fallback."""
import os
from functools import lru_cache

from sqlalchemy import create_engine, text


@lru_cache
def engine():
    url = os.environ.get("DATABASE_URL", "")
    if not url.startswith("postgresql+psycopg://"):
        raise RuntimeError("DATABASE_URL must use PostgreSQL/psycopg")
    return create_engine(url, pool_size=3, max_overflow=1, pool_pre_ping=True,
                         connect_args={"options": "-c statement_timeout=10000 -c lock_timeout=3000"})


def rows(connection, statement, parameters=None):
    return [dict(row) for row in connection.execute(text(statement), parameters or {}).mappings()]


def one(connection, statement, parameters=None):
    values = rows(connection, statement, parameters)
    return values[0] if values else None
