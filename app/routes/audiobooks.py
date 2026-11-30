"""Audiobook detail plus create / edit / delete with chapter rows."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from ..auth import csrf_valid, flash, require_user
from ..db import get_session
from ..forms import BookDraft, validate_book_form
from ..models import Audiobook, Chapter, ListeningProgress, User
from ..progress import (
    audiobook_progress,
    chapter_state,
    chapter_state_label,
    progress_map,
    series_summaries,
)
from ..queries import get_audiobook
from ..templating import render

router = APIRouter()


def _render_missing(request, user, page_title="Audiobook not found"):
    return render(
        request,
        "error.html",
        user=user,
        status_code=404,
        page_title=page_title,
        heading="We can't find that audiobook",
        message="It may have been deleted, or it belongs to another household's shelf.",
    )


def _chapter_percent(progress: ListeningProgress | None, chapter: Chapter) -> int:
    if progress is None:
        return 0
    if progress.completed:
        return 100
    if not chapter.duration_seconds:
        return 0
    return round(progress.position_seconds / chapter.duration_seconds * 100)


@router.get("/audiobooks/new")
def new_audiobook(request: Request, user: User = Depends(require_user)):
    return render(
        request,
        "audiobook_form.html",
        user=user,
        mode="create",
        audiobook=None,
        draft=BookDraft(),
        errors={},
        page_title="Add audiobook",
    )


@router.post("/audiobooks")
async def create_audiobook(
    request: Request,
    user: User = Depends(require_user),
    db: Session = Depends(get_session),
):
    form = await request.form()
    if not csrf_valid(request, form.get("csrf_token")):
        flash(request, "Your session expired. Please try again.", "error")
        return RedirectResponse("/audiobooks/new", status_code=303)

    validation = validate_book_form(form)
    if not validation.ok:
        return render(
            request,
            "audiobook_form.html",
            user=user,
            status_code=400,
            mode="create",
            audiobook=None,
            draft=validation.draft,
            errors=validation.errors,
            page_title="Add audiobook",
        )

    audiobook = Audiobook(
        household_id=user.household_id,
        title=validation.draft.title,
        author=validation.draft.author,
        narrator=validation.draft.narrator,
        series_name=validation.draft.series_name or None,
        series_index=validation.series_index,
        description=validation.draft.description or None,
        cover_color=validation.draft.cover_color,
        created_by_user_id=user.id,
    )
    for index, (title, duration_seconds) in enumerate(validation.chapters, start=1):
        audiobook.chapters.append(
            Chapter(number=index, title=title, duration_seconds=duration_seconds)
        )

    db.add(audiobook)
    db.commit()

    flash(request, f"Added “{audiobook.title}” to the household shelf.", "success")
    return RedirectResponse(f"/audiobooks/{audiobook.id}", status_code=303)


@router.get("/audiobooks/{audiobook_id}")
def audiobook_detail(
    audiobook_id: int,
    request: Request,
    user: User = Depends(require_user),
    db: Session = Depends(get_session),
):
    audiobook = get_audiobook(db, user.household_id, audiobook_id)
    if audiobook is None:
        return _render_missing(request, user)

    rows = progress_map(db, user.id, [chapter.id for chapter in audiobook.chapters])
    chapters = []
    for chapter in audiobook.chapters:
        row = rows.get(chapter.id)
        chapters.append(
            {
                "chapter": chapter,
                "progress": row,
                "state": chapter_state(row),
                "state_label": chapter_state_label(row),
                "percent": _chapter_percent(row, chapter),
            }
        )

    series_bar = None
    if audiobook.series_name:
        series_bar = next(
            (
                summary
                for summary in series_summaries(db, user.id, user.household_id)
                if summary["series_name"] == audiobook.series_name
            ),
            None,
        )

    return render(
        request,
        "audiobook_detail.html",
        user=user,
        audiobook=audiobook,
        chapters=chapters,
        progress=audiobook_progress(db, user.id, audiobook),
        series_bar=series_bar,
        page_title=audiobook.title,
    )


@router.get("/audiobooks/{audiobook_id}/edit")
def edit_audiobook(
    audiobook_id: int,
    request: Request,
    user: User = Depends(require_user),
    db: Session = Depends(get_session),
):
    audiobook = get_audiobook(db, user.household_id, audiobook_id)
    if audiobook is None:
        return _render_missing(request, user)

    return render(
        request,
        "audiobook_form.html",
        user=user,
        mode="edit",
        audiobook=audiobook,
        draft=BookDraft.from_model(audiobook),
        errors={},
        page_title=f"Edit {audiobook.title}",
    )


def _sync_chapters(audiobook: Audiobook, rows: list[tuple[str, int]]) -> None:
    """Match submitted rows onto existing chapters so listening progress survives edits."""
    existing = sorted(audiobook.chapters, key=lambda chapter: chapter.number)
    for index, (title, duration_seconds) in enumerate(rows):
        if index < len(existing):
            chapter = existing[index]
            chapter.number = index + 1
            chapter.title = title
            chapter.duration_seconds = duration_seconds
        else:
            audiobook.chapters.append(
                Chapter(number=index + 1, title=title, duration_seconds=duration_seconds)
            )
    for chapter in existing[len(rows):]:
        audiobook.chapters.remove(chapter)


@router.post("/audiobooks/{audiobook_id}")
async def update_audiobook(
    audiobook_id: int,
    request: Request,
    user: User = Depends(require_user),
    db: Session = Depends(get_session),
):
    audiobook = get_audiobook(db, user.household_id, audiobook_id)
    if audiobook is None:
        return _render_missing(request, user)

    form = await request.form()
    if not csrf_valid(request, form.get("csrf_token")):
        flash(request, "Your session expired. Please try again.", "error")
        return RedirectResponse(f"/audiobooks/{audiobook_id}/edit", status_code=303)

    validation = validate_book_form(form)
    if not validation.ok:
        return render(
            request,
            "audiobook_form.html",
            user=user,
            status_code=400,
            mode="edit",
            audiobook=audiobook,
            draft=validation.draft,
            errors=validation.errors,
            page_title=f"Edit {audiobook.title}",
        )

    audiobook.title = validation.draft.title
    audiobook.author = validation.draft.author
    audiobook.narrator = validation.draft.narrator
    audiobook.series_name = validation.draft.series_name or None
    audiobook.series_index = validation.series_index
    audiobook.description = validation.draft.description or None
    audiobook.cover_color = validation.draft.cover_color
    _sync_chapters(audiobook, validation.chapters)
    db.commit()

    flash(request, f"Saved changes to “{audiobook.title}”.", "success")
    return RedirectResponse(f"/audiobooks/{audiobook.id}", status_code=303)


@router.post("/audiobooks/{audiobook_id}/delete")
async def delete_audiobook(
    audiobook_id: int,
    request: Request,
    user: User = Depends(require_user),
    db: Session = Depends(get_session),
):
    audiobook = get_audiobook(db, user.household_id, audiobook_id)
    if audiobook is None:
        return _render_missing(request, user)

    form = await request.form()
    if not csrf_valid(request, form.get("csrf_token")):
        flash(request, "Your session expired. Please try again.", "error")
        return RedirectResponse(f"/audiobooks/{audiobook_id}", status_code=303)

    title = audiobook.title
    db.delete(audiobook)
    db.commit()
    flash(request, f"Deleted “{title}” along with its chapters and progress.", "success")
    return RedirectResponse("/library", status_code=303)
