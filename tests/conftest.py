"""Test harness: an isolated SQLite file, a fresh seeded shelf per test."""

from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path

import pytest

TEST_DB = Path(tempfile.gettempdir()) / "narrowcast_test.db"
if TEST_DB.exists():
    TEST_DB.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB}"
os.environ["SESSION_SECRET"] = "narrowcast-test-session-key-0123456789"

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app.db import Base, SessionLocal, engine, init_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Audiobook, Chapter  # noqa: E402
from app.seed import seed_all  # noqa: E402

CSRF_PATTERN = re.compile(r'name="csrf_token" value="([^"]+)"')
DEMO_EMAIL = "cenius@cenius.ai"
DEMO_PASSWORD = "cenius"
SECOND_EMAIL = "jules@cenius.ai"
SECOND_PASSWORD = "jules"


def extract_csrf(response, where: str = "page") -> str:
    match = CSRF_PATTERN.search(response.text)
    assert match, f"no csrf token found on {where}"
    return match.group(1)


@pytest.fixture(autouse=True)
def fresh_database():
    """Every test starts from the same seeded household."""
    Base.metadata.drop_all(engine)
    init_db()
    seed_all()
    yield


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def csrf(client):
    def _csrf(path: str = "/login", http_client=None) -> str:
        target = http_client or client
        response = target.get(path)
        assert response.status_code == 200, f"GET {path} returned {response.status_code}"
        return extract_csrf(response, path)

    return _csrf


@pytest.fixture
def login(client, csrf):
    def _login(
        email: str = DEMO_EMAIL,
        password: str = DEMO_PASSWORD,
        follow: bool = False,
        http_client=None,
    ):
        target = http_client or client
        token = csrf("/login", http_client=target)
        return target.post(
            "/login",
            data={"email": email, "password": password, "csrf_token": token, "next": "/dashboard"},
            follow_redirects=follow,
        )

    return _login


@pytest.fixture
def logged_client(client, login):
    response = login()
    assert response.status_code == 303, response.text[:400]
    return client


@pytest.fixture
def create_book(client, csrf):
    """POST the create-audiobook form exactly as the browser would."""

    def _create(
        title: str = "The Quiet Ledger",
        author: str = "Nadia Frost",
        narrator: str = "Imogen Shaw",
        series_name: str = "",
        series_index: str = "",
        cover_color: str = "#4f6b7a",
        chapters=(("A First Chapter", "20"),),
        csrf_token: str | None = None,
        http_client=None,
    ):
        target = http_client or client
        token = csrf_token or csrf("/audiobooks/new", http_client=target)
        data: dict[str, object] = {
            "csrf_token": token,
            "title": title,
            "author": author,
            "narrator": narrator,
            "series_name": series_name,
            "series_index": series_index,
            "description": "An audiobook added by the test suite.",
            "cover_color": cover_color,
            "chapter_title": [chapter_title for chapter_title, _ in chapters],
            "chapter_minutes": [minutes for _, minutes in chapters],
        }
        return target.post("/audiobooks", data=data, follow_redirects=False)

    return _create


@pytest.fixture
def book_id(db, create_book):
    """Id of a freshly created audiobook (from the redirect after create)."""

    def _book_id(**kwargs) -> int:
        response = create_book(**kwargs)
        assert response.status_code == 303, response.text[:400]
        return int(response.headers["location"].rstrip("/").split("/")[-1])

    return _book_id


@pytest.fixture
def chapter_ids(db):
    def _chapters(book_title: str) -> list[int]:
        book = db.scalars(select(Audiobook).where(Audiobook.title == book_title)).first()
        assert book is not None, f"{book_title} not seeded"
        return [
            chapter.id
            for chapter in db.scalars(
                select(Chapter)
                .where(Chapter.audiobook_id == book.id)
                .order_by(Chapter.number)
            ).all()
        ]

    return _chapters
