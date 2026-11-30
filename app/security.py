"""Password hashing and credential checks.

Passwords use PBKDF2-HMAC-SHA256 with a per-user random salt and a constant-time
comparison. The seed script hashes with `hash_password`, exactly the function
login verifies with, so the demo credential always works.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets

ALGORITHM = "pbkdf2_sha256"
ITERATIONS = 200_000
SALT_BYTES = 16


def hash_password(password: str) -> str:
    salt = secrets.token_hex(SALT_BYTES)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), ITERATIONS)
    return f"{ALGORITHM}${ITERATIONS}${salt}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, iterations, salt, expected = stored_hash.split("$", 3)
        rounds = int(iterations)
    except (AttributeError, ValueError):
        return False

    if algorithm != ALGORITHM or rounds <= 0:
        return False

    candidate = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), rounds
    ).hex()
    return hmac.compare_digest(candidate, expected)


def normalise_email(value: str) -> str:
    return (value or "").strip().lower()
