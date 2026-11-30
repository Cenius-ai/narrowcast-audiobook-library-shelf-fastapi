"""Household library: search, series filter and per-book progress."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from ..auth import require_user
from ..db import get_session
from ..models import User
from ..progress import progress_map, series_summaries
from ..queries import library_books, series_names
from ..templating import render

router = APIRouter()


@router.get("/library")
def library(
    request: Request,
    q: str = "",
    series: str = "",
    user: User = Depends(require_user),
    db: Session = Depends(get_session),
):
    books = library_books(db, user.household_id, search=q, series=series)
    chapter_ids = [chapter.id for book in books for chapter in book.chapters]
    rows = progress_map(db, user.id, chapter_ids)

    progress_by_book: dict[int, dict] = {}
    resume_by_book: dict[int, int | None] = {}
    for book in books:
        ordered = sorted(book.chapters, key=lambda chapter: chapter.number)
        completed = sum(
            1 for chapter in ordered if rows.get(chapter.id) and rows[chapter.id].completed
        )
        total = len(ordered)
        progress_by_book[book.id] = {
            "completed": completed,
            "total": total,
            "percent": round(completed / total * 100) if total else 0,
            "label": f"{completed} of {total} chapters",
        }
        resume_by_book[book.id] = next(
            (
                chapter.id
                for chapter in ordered
                if not (rows.get(chapter.id) and rows[chapter.id].completed)
            ),
            None,
        )

    available_series = series_names(db, user.household_id)
    series_bars = series_summaries(db, user.id, user.household_id)
    has_library = bool(library_books(db, user.household_id))

    return render(
        request,
        "library.html",
        user=user,
        books=books,
        progress_by_book=progress_by_book,
        resume_by_book=resume_by_book,
        series_options=available_series,
        series=series_bars,
        search_term=q.strip(),
        selected_series=series.strip(),
        has_library=has_library,
        page_title="Library",
    )
