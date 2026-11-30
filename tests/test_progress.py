"""Per-chapter listening progress, resume links and per-user isolation."""

from __future__ import annotations

from sqlalchemy import select

from app.main import app
from app.models import ListeningProgress

from fastapi.testclient import TestClient


def _progress_row(db, chapter_id: int) -> ListeningProgress | None:
    return db.scalars(select(ListeningProgress).where(ListeningProgress.chapter_id == chapter_id)).first()


def test_save_position_persists_two_minutes(logged_client, db, csrf, chapter_ids):
    chapter_id = chapter_ids("Tidewater")[3]  # chapter 4: no seeded progress for Mara
    token = csrf(f"/chapters/{chapter_id}")

    response = logged_client.post(
        f"/chapters/{chapter_id}/progress",
        data={"csrf_token": token, "position_seconds": "120", "action": "save"},
        follow_redirects=False,
    )
    assert response.status_code == 303

    page = logged_client.get(f"/chapters/{chapter_id}")
    assert page.status_code == 200
    assert "2:00" in page.text
    assert "Saved 2:00" in page.text or "Resume at 2:00" in page.text
    assert _progress_row(db, chapter_id).position_seconds == 120


def test_resume_link_opens_the_saved_position(logged_client, db, chapter_ids):
    book_page = logged_client.get("/library")
    tidewater_progress_link = f"/chapters/{chapter_ids('Tidewater')[2]}"
    assert tidewater_progress_link in book_page.text

    chapter_page = logged_client.get(tidewater_progress_link)
    assert chapter_page.status_code == 200
    assert "Resume at 19:10" in chapter_page.text  # seeded position 1150s
    assert 'value="1150"' in chapter_page.text


def test_mark_complete_keeps_the_saved_position(logged_client, db, csrf, chapter_ids):
    chapter_id = chapter_ids("Tidewater")[2]  # seeded at 1150s, not completed
    token = csrf(f"/chapters/{chapter_id}")

    response = logged_client.post(
        f"/chapters/{chapter_id}/progress",
        data={"csrf_token": token, "action": "complete"},
        follow_redirects=False,
    )
    assert response.status_code == 303

    page = logged_client.get(f"/chapters/{chapter_id}")
    assert "Completed" in page.text
    row = _progress_row(db, chapter_id)
    assert row.completed is True
    assert row.position_seconds == 1150


def test_second_listener_sees_their_own_state(logged_client, chapter_ids, csrf):
    chapter_id = chapter_ids("Tidewater")[0]  # Mara completed chapter 1

    mara_view = logged_client.get(f"/chapters/{chapter_id}")
    assert "Completed" in mara_view.text

    with TestClient(app) as jules_client:
        page = jules_client.get("/login")
        import re

        token = re.search(r'name="csrf_token" value="([^"]+)"', page.text).group(1)
        jules_client.post(
            "/login",
            data={"email": "jules@cenius.ai", "password": "jules", "csrf_token": token},
            follow_redirects=False,
        )

        jules_view = jules_client.get(f"/chapters/{chapter_id}")
        assert jules_view.status_code == 200
        assert "Not started" in jules_view.text
        assert "Completed" not in jules_view.text


def test_negative_position_is_rejected_and_stored_value_is_unchanged(
    logged_client, db, csrf, chapter_ids
):
    chapter_id = chapter_ids("Tidewater")[2]
    before = _progress_row(db, chapter_id).position_seconds
    token = csrf(f"/chapters/{chapter_id}")

    response = logged_client.post(
        f"/chapters/{chapter_id}/progress",
        data={"csrf_token": token, "position_seconds": "-30", "action": "save"},
    )
    assert response.status_code == 400
    assert "Position cannot be negative." in response.text
    assert _progress_row(db, chapter_id).position_seconds == before


def test_position_beyond_the_chapter_length_is_rejected(logged_client, csrf, chapter_ids):
    chapter_id = chapter_ids("Tidewater")[2]
    token = csrf(f"/chapters/{chapter_id}")

    response = logged_client.post(
        f"/chapters/{chapter_id}/progress",
        data={"csrf_token": token, "position_seconds": "999999", "action": "save"},
    )
    assert response.status_code == 400
    assert "within the chapter length" in response.text


def test_non_numeric_position_is_rejected(logged_client, csrf, chapter_ids):
    chapter_id = chapter_ids("Tidewater")[2]
    token = csrf(f"/chapters/{chapter_id}")

    response = logged_client.post(
        f"/chapters/{chapter_id}/progress",
        data={"csrf_token": token, "position_seconds": "halfway", "action": "save"},
    )
    assert response.status_code == 400
    assert "whole seconds" in response.text


def test_progress_on_another_households_chapter_is_a_404(logged_client, db, csrf):
    from app.models import Audiobook

    foreign = db.scalars(select(Audiobook).where(Audiobook.title == "Glasshouse Hours")).first()
    foreign_chapter = sorted(foreign.chapters, key=lambda chapter: chapter.number)[0]

    page = logged_client.get(f"/chapters/{foreign_chapter.id}")
    assert page.status_code == 404
    assert "find that chapter" in page.text


def test_dashboard_continue_listening_shows_recent_chapter(logged_client):
    dashboard = logged_client.get("/dashboard")
    assert dashboard.status_code == 200
    assert "Continue listening" in dashboard.text
    assert "Cipher Sunday" in dashboard.text  # Mara's freshest unfinished chapter
    assert "/chapters/" in dashboard.text
