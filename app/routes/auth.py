"""Sign-up, login and logout."""

from __future__ import annotations

import time
from collections import defaultdict

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth import (
    authenticate,
    csrf_valid,
    end_session,
    flash,
    get_optional_user,
    safe_next_path,
    start_session,
)
from ..db import get_session
from ..forms import EMAIL_PATTERN, PASSWORD_MIN_LENGTH, clean_email, clean_text
from ..models import Household, User
from ..security import hash_password
from ..templating import render

router = APIRouter()

DEMO_EMAIL = "cenius@cenius.ai"
DEMO_PASSWORD = "cenius"

FAILURE_WINDOW_SECONDS = 300
FAILURE_LIMIT = 8
_failed_attempts: dict[str, list[float]] = defaultdict(list)


def _throttle_key(request: Request, email: str) -> str:
    host = request.client.host if request.client else "unknown"
    return f"{host}:{email}"


def _recent_failures(key: str) -> list[float]:
    cutoff = time.monotonic() - FAILURE_WINDOW_SECONDS
    recent = [stamp for stamp in _failed_attempts[key] if stamp >= cutoff]
    if recent:
        _failed_attempts[key] = recent
    else:
        _failed_attempts.pop(key, None)
    return recent


def record_login_failure(request: Request, email: str) -> None:
    key = _throttle_key(request, email)
    if len(_failed_attempts) > 2000:  # bound memory on a long-running instance
        _failed_attempts.clear()
    _failed_attempts[key].append(time.monotonic())


def clear_login_failures(request: Request, email: str) -> None:
    _failed_attempts.pop(_throttle_key(request, email), None)


def login_is_throttled(request: Request, email: str) -> bool:
    return len(_recent_failures(_throttle_key(request, email))) >= FAILURE_LIMIT


@router.get("/login")
def login_page(
    request: Request,
    next: str = "",
    db: Session = Depends(get_session),
):
    if get_optional_user(request, db) is not None:
        return RedirectResponse("/dashboard", status_code=303)
    return render(
        request,
        "login.html",
        values={"email": DEMO_EMAIL, "password": ""},
        errors={},
        banner="",
        next_path=safe_next_path(next),
        demo_email=DEMO_EMAIL,
        demo_password=DEMO_PASSWORD,
        page_title="Log in",
    )


@router.post("/login")
async def login_submit(request: Request, db: Session = Depends(get_session)):
    form = await request.form()
    next_path = safe_next_path(form.get("next"))
    email = clean_email(form.get("email"))
    password = str(form.get("password") or "")

    if not csrf_valid(request, form.get("csrf_token")):
        flash(request, "Your session expired. Please try again.", "error")
        return RedirectResponse("/login", status_code=303)

    errors: dict[str, str] = {}
    if not email:
        errors["email"] = "Email is required."
    elif not EMAIL_PATTERN.match(email):
        errors["email"] = "Enter a valid email address."
    if not password:
        errors["password"] = "Password is required."

    if errors:
        return render(
            request,
            "login.html",
            status_code=400,
            values={"email": email, "password": ""},
            errors=errors,
            banner="",
            next_path=next_path,
            demo_email=DEMO_EMAIL,
            demo_password=DEMO_PASSWORD,
            page_title="Log in",
        )

    if login_is_throttled(request, email):
        return render(
            request,
            "login.html",
            status_code=429,
            values={"email": email, "password": ""},
            errors={},
            banner="Too many attempts. Wait a few minutes and try again.",
            next_path=next_path,
            demo_email=DEMO_EMAIL,
            demo_password=DEMO_PASSWORD,
            page_title="Log in",
        )

    user = authenticate(db, email, password)
    if user is None:
        record_login_failure(request, email)
        return render(
            request,
            "login.html",
            status_code=400,
            values={"email": email, "password": ""},
            errors={},
            banner="That email or password is not correct.",
            next_path=next_path,
            demo_email=DEMO_EMAIL,
            demo_password=DEMO_PASSWORD,
            page_title="Log in",
        )

    clear_login_failures(request, email)
    start_session(request, user)
    flash(request, f"Welcome back, {user.display_name}.", "success")
    return RedirectResponse(next_path, status_code=303)


@router.get("/signup")
def signup_page(request: Request, db: Session = Depends(get_session)):
    if get_optional_user(request, db) is not None:
        return RedirectResponse("/dashboard", status_code=303)
    return render(
        request,
        "signup.html",
        values={"display_name": "", "email": "", "household_name": ""},
        errors={},
        page_title="Create your household",
    )


@router.post("/signup")
async def signup_submit(request: Request, db: Session = Depends(get_session)):
    form = await request.form()

    if not csrf_valid(request, form.get("csrf_token")):
        flash(request, "Your session expired. Please try again.", "error")
        return RedirectResponse("/signup", status_code=303)

    display_name = clean_text(form.get("display_name"), 120)
    email = clean_email(form.get("email"))
    household_name = clean_text(form.get("household_name"), 120)
    password = str(form.get("password") or "")
    values = {"display_name": display_name, "email": email, "household_name": household_name}

    errors: dict[str, str] = {}
    if not display_name:
        errors["display_name"] = "Your name is required."
    elif len(display_name) < 2:
        errors["display_name"] = "Use at least 2 characters."
    if not email:
        errors["email"] = "Email is required."
    elif not EMAIL_PATTERN.match(email):
        errors["email"] = "Enter a valid email address."
    if not password:
        errors["password"] = "Password is required."
    elif len(password) < PASSWORD_MIN_LENGTH:
        errors["password"] = f"Use at least {PASSWORD_MIN_LENGTH} characters."

    if not errors and db.scalars(select(User).where(User.email == email)).first():
        errors["email"] = "An account with that email already exists."

    if errors:
        return render(request, "signup.html", status_code=400, values=values, errors=errors, page_title="Create your household")

    household = Household(name=household_name or f"{display_name}'s household")
    db.add(household)
    db.flush()

    user = User(
        email=email,
        display_name=display_name,
        password_hash=hash_password(password),
        household_id=household.id,
    )
    db.add(user)
    db.commit()

    start_session(request, user)
    flash(request, f"Household created. Welcome, {user.display_name}.", "success")
    return RedirectResponse("/dashboard", status_code=303)


@router.post("/logout")
async def logout(request: Request, db: Session = Depends(get_session)):
    form = await request.form()
    if csrf_valid(request, form.get("csrf_token")):
        end_session(request)
    return RedirectResponse("/login", status_code=303)
