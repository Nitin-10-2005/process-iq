"""Create browser accounts in a disposable integration test database."""

import os
from uuid import uuid4

import psycopg
from processiq.security import hash_password


def seed():
    url = os.environ["PROCESSIQ_TEST_DATABASE_URL"].replace("postgresql+psycopg://", "postgresql://", 1)
    with psycopg.connect(url) as connection:
        for role in ("analyst", "manager", "admin"):
            email = os.environ[f"PROCESSIQ_E2E_{role.upper()}"]
            connection.execute("""
                INSERT INTO app_users(id,email,password_hash,role) VALUES (%s,%s,%s,%s)
                ON CONFLICT (email) DO NOTHING
            """, (uuid4().hex, email, hash_password(os.environ["PROCESSIQ_E2E_PASSWORD"]), role))


if __name__ == "__main__":
    seed()
