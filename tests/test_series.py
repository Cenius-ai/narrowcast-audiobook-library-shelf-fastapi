"""Series progress bars computed from chapter completion."""

from __future__ import annotations

from sqlalchemy import select

from app.models import Audiobook, Chapter


def _chapters_of(db, title: str) -> list[Chapter]:
    book = db.scalars(select(Audiobook).where(Audiobook.title == title)).first()
    return sorted(book.chapters, key=lambda chapter: chapter.number)


def _complete(logged_client, csrf, chapter_id: int):
    token = csrf(f"/chapters/{chapter_id}")
    return logged_client.post(
        f"/chapters/{chapter_id}/progress",
        data={"csrf_token": token, "action": "complete"},
        follow_redirects=False,
    )


def test_series_bar_counts_completed_chapters(book_id, logged_client, csrf, db):
    first_id = book_id(
        title="Beacon One",
        author="Iris Bell",
        narrator="Iris Bell",
        series_name="Beacon Cycle",
        series_index="1",
        chapters=(("Opening Beacon", "10"),),
    )
    second_id = book_id(
        title="Beacon Two",
        author="Iris Bell",
        narrator="Iris Bell",
        series_name="Beacon Cycle",
        series_index="2",
        chapters=(("Closing Beacon", "10"),),
    )
    assert first_id and second_id

    dashboard = logged_client.get("/dashboard")
    assert "Beacon Cycle" in dashboard.text
    assert "0 of 2 chapters" in dashboard.text

    _complete(logged_client, csrf, _chapters_of(db, "Beacon One")[0].id)
    dashboard = logged_client.get("/dashboard")
    assert "1 of 2 chapters" in dashboard.text
    assert "50% complete" in dashboard.text

    library = logged_client.get("/library")
    assert "1 of 2 chapters" in library.text
    assert "50% complete" in library.text

    detail = logged_client.get(f"/audiobooks/{first_id}")
    assert "1 of 2 chapters" in detail.text
    assert "50% complete" in detail.text

    _complete(logged_client, csrf, _chapters_of(db, "Beacon Two")[0].id)
    dashboard = logged_client.get("/dashboard")
    assert "2 of 2 chapters" in dashboard.text
    assert "100% complete" in dashboard.text

    detail = logged_client.get(f"/audiobooks/{second_id}")
    assert "2 of 2 chapters" in detail.text
    assert "100% complete" in detail.text


def test_seeded_series_bar_matches_seeded_progress(logged_client):
    # 15 chapters in The Salt March Chronicles, 5 completed by the demo listener.
    response = logged_client.get("/dashboard")
    assert "The Salt March Chronicles" in response.text
    assert "5 of 15 chapters" in response.text
