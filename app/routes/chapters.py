"""Per-chapter listening progress and resume links."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth import csrf_valid, flash, require_user
from ..db import get_session
from ..models import ListeningProgress, User
from ..progress import chapter_state, format_duration
from ..queries import get_chapter
from ..templating import render

router = APIRouter()


def _render_missing(request, user):
    return render(
        request,
        "error.html",
        user=user,
        status_code=404,
        page_title="Chapter not found",
        heading="We can't find that chapter",
        message="It may have been deleted, or it belongs to another household's shelf.",
    )


def _chapter_context(db: Session, chapter, user: User) -> dict:
    progress = db.scalars(
        select(ListeningProgress).where(
            ListeningProgress.user_id == user.id,
            ListeningProgress.chapter_id == chapter.id,
        )
    ).first()
    audiobook = chapter.audiobook
    ordered = sorted(audiobook.chapters, key=lambda item: item.number)
    position = ordered.index(chapter)
    previous_chapter = ordered[position - 1] if position > 0 else None
    next_chapter = ordered[position + 1] if position + 1 < len(ordered) else None

    return {
        "chapter": chapter,
        "audiobook": audiobook,
        "progress": progress,
        "state": chapter_state(progress),
        "position_seconds": progress.position_seconds if progress else 0,
        "completed": bool(progress and progress.completed),
        "previous_chapter": previous_chapter,
        "next_chapter": next_chapter,
        "chapter_count": len(ordered),
        "chapter_position": position + 1,
    }


@router.get("/chapters/{chapter_id}")
def chapter_page(
    chapter_id: int,
    request: Request,
    user: User = Depends(require_user),
    db: Session = Depends(get_session),
):
    chapter = get_chapter(db, user.household_id, chapter_id)
    if chapter is None:
        return _render_missing(request, user)

    context = _chapter_context(db, chapter, user)
    return render(
        request,
        "chapter.html",
        user=user,
        error="",
        submitted_position=context["position_seconds"],
        page_title=f"{chapter.title} · {chapter.audiobook.title}",
        **context,
    )


@router.post("/chapters/{chapter_id}/progress")
async def save_progress(
    chapter_id: int,
    request: Request,
    user: User = Depends(require_user),
    db: Session = Depends(get_session),
):
    chapter = get_chapter(db, user.household_id, chapter_id)
    if chapter is None:
        return _render_missing(request, user)

    form = await request.form()
    if not csrf_valid(request, form.get("csrf_token")):
        flash(request, "Your session expired. Please try again.", "error")
        return RedirectResponse(f"/chapters/{chapter_id}", status_code=303)

    progress = db.scalars(
        select(ListeningProgress).where(
            ListeningProgress.user_id == user.id,
            ListeningProgress.chapter_id == chapter.id,
        )
    ).first()
    if progress is None:
        progress = ListeningProgress(user_id=user.id, chapter_id=chapter.id, position_seconds=0)
        db.add(progress)

    action = str(form.get("action") or "save")
    context = _chapter_context(db, chapter, user)
    context["progress"] = progress

    if action == "complete":
        progress.completed = True
        db.commit()
        flash(request, f"Marked “{chapter.title}” complete.", "success")
        return RedirectResponse(f"/chapters/{chapter_id}", status_code=303)

    if action == "reopen":
        progress.completed = False
        db.commit()
        flash(request, f"Reopened “{chapter.title}”.", "info")
        return RedirectResponse(f"/chapters/{chapter_id}", status_code=303)

    raw_position = form.get("position_seconds")
    if raw_position is None or str(raw_position).strip() == "":
        raw_position = form.get("position_slider")

    error = ""
    try:
        position = int(str(raw_position).strip())
    except (TypeError, ValueError):
        error = "Enter the listening position in whole seconds."
        position = None

    if not error and position is not None:
        if position < 0:
            error = "Position cannot be negative."
        elif position > chapter.duration_seconds:
            error = (
                f"Position must be within the chapter length "
                f"({format_duration(chapter.duration_seconds)})."
            )

    if error:
        db.rollback()
        fresh = get_chapter(db, user.household_id, chapter_id)
        context = _chapter_context(db, fresh, user)
        safe_position = position if position is not None and position >= 0 else 0
        safe_position = min(safe_position, fresh.duration_seconds)
        return render(
            request,
            "chapter.html",
            user=user,
            status_code=400,
            error=error,
            submitted_position=safe_position,
            page_title=f"{fresh.title} · {fresh.audiobook.title}",
            **context,
        )

    progress.position_seconds = position
    if position >= chapter.duration_seconds and chapter.duration_seconds > 0:
        progress.completed = True
    db.commit()

    flash(
        request,
        f"Saved {format_duration(position)} in “{chapter.title}”.",
        "success",
    )
    return RedirectResponse(f"/chapters/{chapter_id}", status_code=303)
