"""Listening-progress maths and the formatting helpers the templates use."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .models import Audiobook, Chapter, ListeningProgress, User, utcnow


def _as_int(value: object) -> int:
    try:
        return int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 0


def format_duration(seconds: int | None) -> str:
    """Seconds to a clock-style label: 245 -> '4:05', 3725 -> '1:02:05'."""
    total = max(_as_int(seconds), 0)
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def format_minutes(seconds: int | None) -> str:
    """Seconds to a coarse length label: 2520 -> '42 min'."""
    total = max(_as_int(seconds), 0)
    if total < 60:
        return f"{total}s"
    hours, minutes = divmod(total // 60, 60)
    if hours and minutes:
        return f"{hours}h {minutes}m"
    if hours:
        return f"{hours}h"
    return f"{minutes} min"


def format_relative(moment: datetime | None) -> str:
    """Humanised 'when': 'just now', '3 hours ago', '2 days ago', or a date."""
    if moment is None:
        return "—"
    reference = utcnow()
    delta = (reference - moment).total_seconds()
    if delta < 60:
        return "just now"
    if delta < 3600:
        count = int(delta // 60)
        return f"{count} minute{'s' if count != 1 else ''} ago"
    if delta < 86_400:
        count = int(delta // 3600)
        return f"{count} hour{'s' if count != 1 else ''} ago"
    if delta < 86_400 * 30:
        count = int(delta // 86_400)
        return f"{count} day{'s' if count != 1 else ''} ago"
    return moment.strftime("%d %b %Y")


def clamp_position(position_seconds: int, duration_seconds: int) -> int:
    return max(0, min(position_seconds, max(duration_seconds, 0)))


def chapter_state(progress: ListeningProgress | None) -> str:
    if progress is None or (progress.position_seconds <= 0 and not progress.completed):
        return "not-started"
    if progress.completed:
        return "completed"
    return "in-progress"


def chapter_state_label(progress: ListeningProgress | None) -> str:
    state = chapter_state(progress)
    if state == "completed":
        return "Completed"
    if state == "in-progress":
        return f"Resume at {format_duration(progress.position_seconds)}"
    return "Not started"


def progress_map(db: Session, user_id: int, chapter_ids: list[int]) -> dict[int, ListeningProgress]:
    """Chapter id -> this listener's progress row for that chapter."""
    if not chapter_ids:
        return {}
    rows = db.scalars(
        select(ListeningProgress).where(
            ListeningProgress.user_id == user_id,
            ListeningProgress.chapter_id.in_(chapter_ids),
        )
    ).all()
    return {row.chapter_id: row for row in rows}


def audiobook_progress(db: Session, user_id: int, audiobook: Audiobook) -> dict:
    """Completed chapter count and percent for one book."""
    chapter_ids = [chapter.id for chapter in audiobook.chapters]
    rows = progress_map(db, user_id, chapter_ids)
    completed = sum(1 for row in rows.values() if row.completed)
    total = len(chapter_ids)
    percent = round(completed / total * 100) if total else 0
    return {
        "completed": completed,
        "total": total,
        "percent": percent,
        "label": f"{completed} of {total} chapters",
    }


def series_summaries(db: Session, user_id: int, household_id: int) -> list[dict]:
    """One row per series in the household, with chapters completed by this listener."""
    books = db.scalars(
        select(Audiobook)
        .where(Audiobook.household_id == household_id, Audiobook.series_name.is_not(None))
        .options(selectinload(Audiobook.chapters))
        .order_by(Audiobook.series_name, Audiobook.series_index)
    ).all()

    grouped: dict[str, list[Audiobook]] = {}
    for book in books:
        name = (book.series_name or "").strip()
        if not name:
            continue
        grouped.setdefault(name, []).append(book)

    summaries: list[dict] = []
    for name, series_books in sorted(grouped.items()):
        chapter_ids = [chapter.id for book in series_books for chapter in book.chapters]
        rows = progress_map(db, user_id, chapter_ids)
        completed = sum(1 for row in rows.values() if row.completed)
        total = len(chapter_ids)
        summaries.append(
            {
                "series_name": name,
                "book_count": len(series_books),
                "chapter_count": total,
                "completed_count": completed,
                "percent": round(completed / total * 100) if total else 0,
                "label": f"{completed} of {total} chapters",
                "books": sorted(
                    series_books, key=lambda book: (book.series_index or 0, book.title)
                ),
            }
        )
    return summaries


def continue_listening(db: Session, user: User, limit: int = 4) -> list[dict]:
    """Most recent unfinished chapters for this listener, newest first."""
    rows = db.scalars(
        select(ListeningProgress)
        .join(Chapter, ListeningProgress.chapter_id == Chapter.id)
        .join(Audiobook, Chapter.audiobook_id == Audiobook.id)
        .where(
            ListeningProgress.user_id == user.id,
            ListeningProgress.completed.is_(False),
            ListeningProgress.position_seconds > 0,
            Audiobook.household_id == user.household_id,
        )
        .options(selectinload(ListeningProgress.chapter).selectinload(Chapter.audiobook))
        .order_by(ListeningProgress.updated_at.desc())
        .limit(limit)
    ).all()

    entries = []
    for row in rows:
        chapter = row.chapter
        entries.append(
            {
                "progress": row,
                "chapter": chapter,
                "audiobook": chapter.audiobook,
                "position_label": format_duration(row.position_seconds),
                "duration_label": format_duration(chapter.duration_seconds),
                "percent": round(
                    row.position_seconds / chapter.duration_seconds * 100
                )
                if chapter.duration_seconds
                else 0,
            }
        )
    return entries


def household_stats(db: Session, user: User) -> dict:
    """Small derived counters for the dashboard ticker (no invented numbers)."""
    book_count = len(
        db.scalars(select(Audiobook.id).where(Audiobook.household_id == user.household_id)).all()
    )
    rows = db.scalars(
        select(ListeningProgress)
        .join(Chapter, ListeningProgress.chapter_id == Chapter.id)
        .join(Audiobook, Chapter.audiobook_id == Audiobook.id)
        .where(
            ListeningProgress.user_id == user.id,
            Audiobook.household_id == user.household_id,
        )
    ).all()
    completed = sum(1 for row in rows if row.completed)
    listened_seconds = sum(row.position_seconds for row in rows if not row.completed)
    return {
        "book_count": book_count,
        "chapters_completed": completed,
        "listening_label": format_minutes(listened_seconds),
        "in_progress": sum(1 for row in rows if not row.completed and row.position_seconds > 0),
    }
