"""Audiobook detail, create, edit and delete."""

from __future__ import annotations

from sqlalchemy import select

from app.models import Audiobook, Chapter, CollectionItem, ListeningProgress

SEEDED_BOOK = "Tidewater"


def test_detail_page_shows_narrator_series_and_ordered_chapters(logged_client, db):
    book = db.scalars(select(Audiobook).where(Audiobook.title == SEEDED_BOOK)).first()
    response = logged_client.get(f"/audiobooks/{book.id}")

    assert response.status_code == 200
    body = response.text
    assert "Ruth Okafor" in body
    assert "The Salt March Chronicles" in body
    assert "Book 1" in body
    assert "Ilse Verhoeven" in body
    assert body.index("The Ferry at Low Tide") < body.index("Salt in the Floorboards")
    assert "38:00" in body  # duration formatting for a 38 minute chapter


def test_unknown_and_cross_household_ids_render_a_friendly_404(logged_client, db):
    missing = logged_client.get("/audiobooks/999999")
    assert missing.status_code == 404
    assert "find that audiobook" in missing.text

    other_household_book = db.scalars(
        select(Audiobook).where(Audiobook.title == "Glasshouse Hours")
    ).first()
    cross = logged_client.get(f"/audiobooks/{other_household_book.id}")
    assert cross.status_code == 404


def test_chapterless_book_shows_empty_state_with_edit_link(logged_client, db):
    from datetime import datetime, timezone

    book = Audiobook(
        household_id=1,
        title="Sparse Notes",
        author="A. Author",
        narrator="A. Narrator",
        cover_color="#7a6a4f",
        created_at=datetime.now(timezone.utc).replace(tzinfo=None),
        updated_at=datetime.now(timezone.utc).replace(tzinfo=None),
    )
    db.add(book)
    db.commit()

    response = logged_client.get(f"/audiobooks/{book.id}")
    assert response.status_code == 200
    assert "This audiobook has no chapters yet" in response.text
    assert f'href="/audiobooks/{book.id}/edit"' in response.text


def test_create_audiobook_with_two_chapters(book_id, logged_client, db):
    new_id = book_id(
        title="Glass Harbour",
        author="Noor Halvorsen",
        narrator="Ines Duarte",
        series_name="Harbour Cycle",
        series_index="2",
        chapters=(("First Light", "22"), ("Last Ferry", "31")),
    )

    detail = logged_client.get(f"/audiobooks/{new_id}")
    assert detail.status_code == 200
    assert "First Light" in detail.text
    assert "Last Ferry" in detail.text
    assert "Noor Halvorsen" in detail.text
    assert "Book 2" in detail.text

    library = logged_client.get("/library")
    assert "Glass Harbour" in library.text

    chapter_count = len(
        db.scalars(select(Chapter).where(Chapter.audiobook_id == new_id)).all()
    )
    assert chapter_count == 2


def test_blank_title_shows_inline_error_and_creates_nothing(client, csrf, logged_client, db, create_book):
    before = len(db.scalars(select(Audiobook.id)).all())
    response = create_book(title="", chapters=(("Only Chapter", "20"),))

    assert response.status_code == 400
    assert "Title is required." in response.text
    after = len(db.scalars(select(Audiobook.id)).all())
    assert after == before


def test_half_filled_chapter_row_still_saves(logged_client, db, create_book):
    """A chapter row with a title but no length defaults to 30 minutes."""
    response = create_book(
        title="Half Filled",
        author="Someone",
        narrator="Someone Else",
        chapters=(("Chapter without length", ""),),
    )
    assert response.status_code == 303, response.text[:400]
    book = db.scalars(select(Audiobook).where(Audiobook.title == "Half Filled")).first()
    assert book is not None
    chapters = sorted(book.chapters, key=lambda chapter: chapter.number)
    assert [chapter.title for chapter in chapters] == ["Chapter without length"]
    assert chapters[0].duration_seconds == 30 * 60


def test_edit_changes_narrator_and_keeps_progress(logged_client, db, csrf, chapter_ids):
    book = db.scalars(select(Audiobook).where(Audiobook.title == SEEDED_BOOK)).first()
    token = csrf(f"/audiobooks/{book.id}/edit")

    ordered = sorted(book.chapters, key=lambda item: item.number)
    data: dict[str, object] = {
        "csrf_token": token,
        "title": book.title,
        "author": book.author,
        "narrator": "Ruth Okafor-Mbeki",
        "series_name": book.series_name,
        "series_index": str(book.series_index),
        "description": book.description or "",
        "cover_color": book.cover_color,
        "chapter_title": [chapter.title for chapter in ordered],
        "chapter_minutes": [
            str(max(round(chapter.duration_seconds / 60), 1)) for chapter in ordered
        ],
    }

    response = logged_client.post(f"/audiobooks/{book.id}", data=data, follow_redirects=False)
    assert response.status_code == 303

    detail = logged_client.get(f"/audiobooks/{book.id}")
    assert "Ruth Okafor-Mbeki" in detail.text

    progress_rows = len(
        db.scalars(
            select(ListeningProgress).where(
                ListeningProgress.chapter_id.in_(chapter_ids(SEEDED_BOOK))
            )
        ).all()
    )
    assert progress_rows >= 2  # editing chapters did not wipe saved positions


def test_delete_cascades_chapters_progress_and_collection_items(logged_client, db, csrf):
    book = db.scalars(select(Audiobook).where(Audiobook.title == "Nightjar")).first()
    chapter_id_list = [chapter.id for chapter in book.chapters]
    collection_items = db.scalars(
        select(CollectionItem).where(CollectionItem.audiobook_id == book.id)
    ).all()
    assert collection_items, "seed expected Nightjar in a collection"
    assert db.scalars(
        select(ListeningProgress).where(ListeningProgress.chapter_id.in_(chapter_id_list))
    ).first()

    token = csrf(f"/audiobooks/{book.id}")
    response = logged_client.post(
        f"/audiobooks/{book.id}/delete", data={"csrf_token": token}, follow_redirects=False
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/library"

    library = logged_client.get("/library")
    assert f'href="/audiobooks/{book.id}"' not in library.text
    assert db.scalars(select(Audiobook).where(Audiobook.title == "Nightjar")).first() is None
    assert db.scalars(
        select(Chapter).where(Chapter.id.in_(chapter_id_list))
    ).all() == []
    assert db.scalars(
        select(ListeningProgress).where(ListeningProgress.chapter_id.in_(chapter_id_list))
    ).all() == []
    assert db.scalars(
        select(CollectionItem).where(CollectionItem.audiobook_id == book.id)
    ).all() == []
