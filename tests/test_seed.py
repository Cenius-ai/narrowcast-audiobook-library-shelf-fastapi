"""Seed data: idempotency, the demo household and the demo credential."""

from __future__ import annotations

from sqlalchemy import select

from app.db import SessionLocal
from app.models import Audiobook, Chapter, Collection, Household, ListeningProgress, User
from app.seed import seed_all
from app.security import verify_password


def _counts() -> dict[str, int]:
    session = SessionLocal()
    try:
        return {
            "households": len(session.scalars(select(Household.id)).all()),
            "users": len(session.scalars(select(User.id)).all()),
            "audiobooks": len(session.scalars(select(Audiobook.id)).all()),
            "chapters": len(session.scalars(select(Chapter.id)).all()),
            "progress": len(session.scalars(select(ListeningProgress.id)).all()),
            "collections": len(session.scalars(select(Collection.id)).all()),
        }
    finally:
        session.close()


def test_seed_creates_the_demo_household_with_content():
    counts = _counts()
    assert counts["households"] >= 2
    assert counts["users"] >= 3
    assert counts["audiobooks"] >= 10
    assert counts["chapters"] >= 50
    assert counts["progress"] >= 20
    assert counts["collections"] >= 2

    session = SessionLocal()
    try:
        mara = session.scalars(select(User).where(User.email == "cenius@cenius.ai")).first()
        assert mara is not None
        assert mara.display_name == "Mara Marlowe"
        assert verify_password("cenius", mara.password_hash)
        assert mara.household.name == "Marlowe House"
    finally:
        session.close()


def test_seed_is_idempotent():
    before = _counts()
    seed_all()
    seed_all()
    after = _counts()
    assert before == after


def test_seeded_series_and_standalones_are_varied():
    session = SessionLocal()
    try:
        books = session.scalars(select(Audiobook)).all()
        assert len({book.narrator for book in books}) >= 4
        assert len({book.author for book in books}) >= 5
        assert sum(1 for book in books if book.series_name) >= 4
    finally:
        session.close()
