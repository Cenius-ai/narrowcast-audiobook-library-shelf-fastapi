"""Runtime configuration for Narrowcast.

Everything has a working default so a fresh clone boots with no `.env` at all.
The session signing key is never a hardcoded literal: it comes from the
environment, or from a locally generated key file created on first boot.
"""

from __future__ import annotations

import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

APP_NAME = "Narrowcast Audiobook Library Shelf"
APP_TAGLINE = "A household shelf for the audiobooks you listen to together."

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

load_dotenv(BASE_DIR / ".env")


def _session_secret() -> str:
    """Session signing key: env value, else a locally generated persisted key."""
    configured = os.getenv("SESSION_SECRET", "").strip()
    if configured:
        return configured

    key_file = DATA_DIR / "session_secret"
    if key_file.exists():
        stored = key_file.read_text(encoding="utf-8").strip()
        if stored:
            return stored

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    generated = secrets.token_hex(32)
    key_file.write_text(generated + "\n", encoding="utf-8")
    try:
        key_file.chmod(0o600)
    except OSError:  # filesystem without POSIX permissions
        pass
    return generated


def _database_url() -> str:
    """Resolve DATABASE_URL, keeping SQLite files relative to the project root."""
    raw = os.getenv("DATABASE_URL", "").strip() or "sqlite:///./narrowcast.db"
    prefix = "sqlite:///"
    if not raw.startswith(prefix):
        return raw

    path = raw[len(prefix):]
    if path in {"", ":memory:"}:
        return raw

    resolved = Path(path)
    if not resolved.is_absolute():
        resolved = (BASE_DIR / resolved).resolve()
    resolved.parent.mkdir(parents=True, exist_ok=True)
    return f"{prefix}{resolved}"


SESSION_SECRET = _session_secret()
DATABASE_URL = _database_url()
SESSION_COOKIE_NAME = os.getenv("SESSION_COOKIE", "").strip() or "narrowcast_session"
SESSION_MAX_AGE_SECONDS = 60 * 60 * 24 * 14
