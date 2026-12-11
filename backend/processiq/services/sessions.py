"""Database-backed browser sessions and operator-managed accounts."""

import argparse
import secrets
import uuid
from getpass import getpass

from sqlalchemy import text

from processiq.database import engine, one
from processiq.security import ROLES, Principal, hash_password, token_hash, verify_password

SESSION_SECONDS = 8 * 60 * 60
LOGIN_ATTEMPTS_PER_MINUTE = 30
DUMMY_HASH = hash_password("unused-account-comparison")


class LoginRateLimit(Exception):
    pass


def authenticate(email: str, password: str):
    with engine().begin() as connection:
        budget = one(connection, """
            INSERT INTO login_budget VALUES (true, now(), 1)
            ON CONFLICT (id) DO UPDATE
            SET attempts = CASE WHEN login_budget.window_started <= now() - interval '1 minute'
                                THEN 1 ELSE login_budget.attempts + 1 END,
                window_started = CASE WHEN login_budget.window_started <= now() - interval '1 minute'
                                      THEN now() ELSE login_budget.window_started END
            RETURNING attempts
        """)
    if budget["attempts"] > LOGIN_ATTEMPTS_PER_MINUTE:
        raise LoginRateLimit

    with engine().begin() as connection:
        account = one(connection, """
            SELECT id, role, password_hash FROM app_users WHERE email=:email AND active
        """, {"email": email.strip().casefold()})
        valid = verify_password(password, account["password_hash"] if account else DUMMY_HASH)
        if not account or not valid:
            return None
        token = secrets.token_urlsafe(32)
        connection.execute(text("DELETE FROM sessions WHERE expires_at <= now()"))
        connection.execute(text("""
            INSERT INTO sessions(token_hash, user_id, expires_at)
            VALUES (:hash, :user, now() + :duration * interval '1 second')
        """), {"hash": token_hash(token), "user": account["id"], "duration": SESSION_SECONDS})
        return token, Principal(account["id"], account["role"])


def resolve(token: str):
    with engine().connect() as connection:
        account = one(connection, """
            SELECT u.id, u.role FROM sessions s JOIN app_users u ON u.id=s.user_id
            WHERE s.token_hash=:hash AND s.expires_at>now() AND u.active
        """, {"hash": token_hash(token)})
    return Principal(account["id"], account["role"]) if account else None


def revoke(token: str):
    with engine().begin() as connection:
        connection.execute(text("DELETE FROM sessions WHERE token_hash=:hash"), {"hash": token_hash(token)})


def main():
    parser = argparse.ArgumentParser(description="Create a local ProcessIQ account")
    parser.add_argument("email")
    parser.add_argument("role", choices=sorted(ROLES))
    args = parser.parse_args()
    email = args.email.strip().casefold()
    if len(email) > 254 or email.count("@") != 1 or any(not part for part in email.split("@")):
        parser.error("Provide a valid account email")
    password = getpass("New password: ")
    if password != getpass("Repeat password: "):
        parser.error("Passwords differ")
    password_digest = hash_password(password)
    with engine().begin() as connection:
        connection.execute(text("""
            INSERT INTO app_users(id, email, password_hash, role)
            VALUES (:id, :email, :password, :role)
        """), {"id": uuid.uuid4().hex, "email": email, "password": password_digest, "role": args.role})
    print(f"Created {args.role} account {email}")


if __name__ == "__main__":
    main()
