"""Authentication: login, logout, sign-up, hashing and session guarding."""

from __future__ import annotations

import re

from sqlalchemy import select

from app.models import Household, User
from app.security import hash_password, verify_password

DEMO_EMAIL = "cenius@cenius.ai"
DEMO_PASSWORD = "cenius"


def test_login_page_shows_product_name_and_demo_credential(client):
    response = client.get("/login")
    assert response.status_code == 200
    assert "Narrowcast Audiobook Library Shelf" in response.text
    assert "Demo: cenius@cenius.ai / cenius" in response.text
    assert 'name="email"' in response.text
    assert 'type="password"' in response.text


def test_seeded_demo_password_is_hashed_and_verifiable(db):
    user = db.scalars(select(User).where(User.email == DEMO_EMAIL)).first()
    assert user is not None
    assert user.password_hash != DEMO_PASSWORD
    assert user.password_hash.startswith("pbkdf2_sha256$")
    assert verify_password(DEMO_PASSWORD, user.password_hash) is True
    assert verify_password("not-the-password", user.password_hash) is False

    same_password = hash_password(DEMO_PASSWORD)
    assert same_password != user.password_hash  # per-user salt
    assert verify_password(DEMO_PASSWORD, same_password)


def test_login_success_redirects_to_dashboard(client, login):
    response = login()
    assert response.status_code == 303
    assert response.headers["location"] == "/dashboard"

    dashboard = client.get("/dashboard")
    assert dashboard.status_code == 200
    assert "Mara Marlowe" in dashboard.text
    assert "Marlowe House" in dashboard.text


def test_wrong_password_is_one_non_enumerating_message(client, csrf):
    token = csrf("/login")
    response = client.post(
        "/login",
        data={"email": DEMO_EMAIL, "password": "wrong-password", "csrf_token": token},
        follow_redirects=False,
    )
    assert response.status_code == 400
    assert "That email or password is not correct." in response.text
    assert "no account" not in response.text.lower()
    assert client.get("/dashboard", follow_redirects=False).status_code == 303


def test_blank_email_shows_inline_error(client, csrf):
    token = csrf("/login")
    response = client.post(
        "/login", data={"email": "", "password": "whatever", "csrf_token": token}
    )
    assert response.status_code == 400
    assert "Email is required." in response.text
    assert client.get("/dashboard", follow_redirects=False).status_code == 303


def test_login_post_without_csrf_does_not_start_session(client):
    response = client.post(
        "/login", data={"email": DEMO_EMAIL, "password": DEMO_PASSWORD}, follow_redirects=False
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/login"
    assert client.get("/dashboard", follow_redirects=False).status_code == 303


def test_logout_clears_the_session(logged_client):
    page = logged_client.get("/dashboard")
    token = re.search(r'name="csrf_token" value="([^"]+)"', page.text).group(1)

    response = logged_client.post("/logout", data={"csrf_token": token}, follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/login"
    assert logged_client.get("/dashboard", follow_redirects=False).status_code == 303


def test_signup_creates_household_and_user(client, csrf, db):
    token = csrf("/signup")
    response = client.post(
        "/signup",
        data={
            "display_name": "Robin Vale",
            "email": "robin@vale.example",
            "household_name": "Vale Cottage",
            "password": "longenoughpassword",
            "csrf_token": token,
        },
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/dashboard"

    household = db.scalars(select(Household).where(Household.name == "Vale Cottage")).first()
    assert household is not None
    user = db.scalars(select(User).where(User.email == "robin@vale.example")).first()
    assert user is not None
    assert user.household_id == household.id
    assert verify_password("longenoughpassword", user.password_hash)

    dashboard = client.get("/dashboard")
    assert dashboard.status_code == 200
    assert "Vale Cottage" in dashboard.text


def test_signup_validation_keeps_values(client, csrf):
    token = csrf("/signup")
    response = client.post(
        "/signup",
        data={
            "display_name": "R",
            "email": "not-an-email",
            "household_name": "",
            "password": "short",
            "csrf_token": token,
        },
    )
    assert response.status_code == 400
    assert "Use at least 2 characters." in response.text
    assert "Enter a valid email address." in response.text
    assert "Use at least 8 characters." in response.text
    assert 'value="not-an-email"' in response.text


def test_open_redirect_target_is_ignored(client, csrf):
    token = csrf("/login")
    response = client.post(
        "/login",
        data={
            "email": DEMO_EMAIL,
            "password": DEMO_PASSWORD,
            "csrf_token": token,
            "next": "//evil.example/steal",
        },
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/dashboard"


def test_anonymous_visitors_are_sent_to_login(client):
    response = client.get("/dashboard", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"].startswith("/login?next=")

    root = client.get("/", follow_redirects=False)
    assert root.status_code == 303
    assert root.headers["location"].startswith("/login")


def test_root_serves_the_dashboard_once_signed_in(logged_client):
    root = logged_client.get("/")
    assert root.status_code == 200
    assert "Continue listening" in root.text
    assert "Marlowe House" in root.text
