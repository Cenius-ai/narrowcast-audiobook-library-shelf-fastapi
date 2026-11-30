"""Session, CSRF and current-user helpers."""

from __future__ import annotations

import hmac
import secrets

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from .db import get_session
from .models import User
from .security import normalise_email, verify_password

SESSION_USER_KEY = "user_id"
SESSION_CSRF_KEY = "csrf_token"
FLASH_KEY = "flash"


class LoginRequired(Exception):
    """Raised by `require_user`; handled by a redirect to the login page."""

    def __init__(self, next_path: str = "/dashboard") -> None:
        super().__init__("login required")
        self.next_path = next_path


def ensure_csrf_token(request: Request) -> str:
    token = request.session.get(SESSION_CSRF_KEY)
    if not token:
        token = secrets.token_urlsafe(32)
        request.session[SESSION_CSRF_KEY] = token
    return token


def csrf_valid(request: Request, submitted: str | None) -> bool:
    expected = request.session.get(SESSION_CSRF_KEY) or ""
    if not expected or not submitted:
        return False
    return hmac.compare_digest(expected, submitted)


def start_session(request: Request, user: User) -> None:
    """Rotate the session on login so a fixed session id cannot be reused."""
    request.session.clear()
    request.session[SESSION_USER_KEY] = user.id
    request.session[SESSION_CSRF_KEY] = secrets.token_urlsafe(32)


def end_session(request: Request) -> None:
    request.session.clear()


def flash(request: Request, message: str, category: str = "success") -> None:
    messages = list(request.session.get(FLASH_KEY) or [])
    messages.append({"message": message, "category": category})
    request.session[FLASH_KEY] = messages


def get_optional_user(request: Request, db: Session) -> User | None:
    user_id = request.session.get(SESSION_USER_KEY)
    if not user_id:
        return None
    return db.get(User, user_id)


def require_user(request: Request, db: Session = Depends(get_session)) -> User:
    """Dependency for every household screen: signed out -> login redirect."""
    user = get_optional_user(request, db)
    if user is None:
        target = request.url.path
        if request.url.query:
            target = f"{target}?{request.url.query}"
        raise LoginRequired(target)
    request.state.user = user
    return user


def authenticate(db: Session, email: str, password: str) -> User | None:
    """One credential check used by login and by the test suite."""
    user = db.scalars(select(User).where(User.email == normalise_email(email))).first()
    if user is None:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


def safe_next_path(candidate: str | None) -> str:
    """Only allow local, single-slash paths as post-login redirect targets."""
    value = (candidate or "").strip()
    if not value.startswith("/") or value.startswith("//"):
        return "/dashboard"
    if value.startswith("/login") or value.startswith("/signup"):
        return "/dashboard"
    return value
