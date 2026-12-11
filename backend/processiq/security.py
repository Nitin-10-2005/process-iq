"""Explicit backend authorization and password/session primitives."""
import hashlib
import hmac
import secrets
from dataclasses import dataclass

ROLES = {"analyst", "manager", "admin"}


@dataclass(frozen=True)
class Principal:
    user_id: str
    role: str


def require_role(principal: Principal, roles: set[str]):
    if principal.role not in ROLES or principal.role not in roles:
        raise PermissionError("Role is not authorized")


def require_owner(principal: Principal, owner_id: str):
    if principal.role != "admin" and principal.user_id != owner_id:
        raise PermissionError("Record belongs to another user")


def hash_password(password: str, salt: str | None = None):
    if len(password) < 12 or len(password) > 256:
        raise ValueError("Password must be 12–256 characters")
    salt = salt or secrets.token_hex(16)
    derived = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()
    return f"scrypt${salt}${derived}"


def verify_password(password: str, encoded: str):
    try:
        algorithm, salt, expected = encoded.split("$")
        if algorithm != "scrypt":
            return False
        return hmac.compare_digest(hash_password(password, salt).split("$")[2], expected)
    except (ValueError, TypeError):
        return False


def token_hash(token: str):
    return hashlib.sha256(token.encode()).hexdigest()
