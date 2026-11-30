"""Shared household collections."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from ..auth import csrf_valid, flash, require_user
from ..db import get_session
from ..forms import clean_text
from ..models import Collection, CollectionItem, User
from ..progress import audiobook_progress
from ..queries import collections_for_household, get_audiobook, get_collection, library_books
from ..templating import render

router = APIRouter()


def _render_missing(request, user):
    return render(
        request,
        "error.html",
        user=user,
        status_code=404,
        page_title="Collection not found",
        heading="We can't find that collection",
        message="It may have been deleted, or it belongs to another household's shelf.",
    )


@router.get("/collections")
def collections_page(
    request: Request,
    user: User = Depends(require_user),
    db: Session = Depends(get_session),
):
    collections = collections_for_household(db, user.household_id)
    return render(
        request,
        "collections.html",
        user=user,
        collections=collections,
        book_count=len(library_books(db, user.household_id)),
        values={"name": "", "description": ""},
        errors={},
        page_title="Collections",
    )


@router.post("/collections")
async def create_collection(
    request: Request,
    user: User = Depends(require_user),
    db: Session = Depends(get_session),
):
    form = await request.form()
    if not csrf_valid(request, form.get("csrf_token")):
        flash(request, "Your session expired. Please try again.", "error")
        return RedirectResponse("/collections", status_code=303)

    name = clean_text(form.get("name"), 160)
    description = clean_text(form.get("description"), 1000)
    values = {"name": name, "description": description}
    errors: dict[str, str] = {}
    if not name:
        errors["name"] = "Collection name is required."

    if errors:
        return render(
            request,
            "collections.html",
            user=user,
            status_code=400,
            collections=collections_for_household(db, user.household_id),
            book_count=len(library_books(db, user.household_id)),
            values=values,
            errors=errors,
            page_title="Collections",
        )

    collection = Collection(
        household_id=user.household_id,
        name=name,
        description=description or None,
        created_by_user_id=user.id,
    )
    db.add(collection)
    db.commit()

    flash(request, f"Created the “{collection.name}” collection.", "success")
    return RedirectResponse(f"/collections/{collection.id}", status_code=303)


@router.get("/collections/{collection_id}")
def collection_detail(
    collection_id: int,
    request: Request,
    user: User = Depends(require_user),
    db: Session = Depends(get_session),
):
    collection = get_collection(db, user.household_id, collection_id)
    if collection is None:
        return _render_missing(request, user)

    member_ids = {item.audiobook_id for item in collection.items}
    available = [
        book
        for book in library_books(db, user.household_id)
        if book.id not in member_ids
    ]
    progress_by_book = {
        item.audiobook_id: audiobook_progress(db, user.id, item.audiobook)
        for item in collection.items
    }

    return render(
        request,
        "collection_detail.html",
        user=user,
        collection=collection,
        items=sorted(collection.items, key=lambda item: item.added_at),
        available_books=available,
        progress_by_book=progress_by_book,
        error="",
        page_title=collection.name,
    )


@router.post("/collections/{collection_id}/items")
async def add_collection_item(
    collection_id: int,
    request: Request,
    user: User = Depends(require_user),
    db: Session = Depends(get_session),
):
    collection = get_collection(db, user.household_id, collection_id)
    if collection is None:
        return _render_missing(request, user)

    form = await request.form()
    if not csrf_valid(request, form.get("csrf_token")):
        flash(request, "Your session expired. Please try again.", "error")
        return RedirectResponse(f"/collections/{collection_id}", status_code=303)

    raw_id = str(form.get("audiobook_id") or "").strip()
    try:
        audiobook_id = int(raw_id)
    except ValueError:
        audiobook_id = 0

    audiobook = get_audiobook(db, user.household_id, audiobook_id) if audiobook_id else None
    error = ""
    if audiobook is None:
        error = "Choose an audiobook from this household's shelf."
    elif any(item.audiobook_id == audiobook.id for item in collection.items):
        error = f"“{audiobook.title}” is already in this collection."

    if error:
        member_ids = {item.audiobook_id for item in collection.items}
        return render(
            request,
            "collection_detail.html",
            user=user,
            status_code=400,
            collection=collection,
            items=sorted(collection.items, key=lambda item: item.added_at),
            available_books=[
                book for book in library_books(db, user.household_id) if book.id not in member_ids
            ],
            progress_by_book={
                item.audiobook_id: audiobook_progress(db, user.id, item.audiobook)
                for item in collection.items
            },
            error=error,
            page_title=collection.name,
        )

    collection.items.append(CollectionItem(audiobook_id=audiobook.id))
    db.commit()
    flash(request, f"Added “{audiobook.title}” to “{collection.name}”.", "success")
    return RedirectResponse(f"/collections/{collection_id}", status_code=303)


@router.post("/collections/{collection_id}/items/{audiobook_id}/delete")
async def remove_collection_item(
    collection_id: int,
    audiobook_id: int,
    request: Request,
    user: User = Depends(require_user),
    db: Session = Depends(get_session),
):
    collection = get_collection(db, user.household_id, collection_id)
    if collection is None:
        return _render_missing(request, user)

    form = await request.form()
    if not csrf_valid(request, form.get("csrf_token")):
        flash(request, "Your session expired. Please try again.", "error")
        return RedirectResponse(f"/collections/{collection_id}", status_code=303)

    item = next(
        (entry for entry in collection.items if entry.audiobook_id == audiobook_id), None
    )
    if item is None:
        flash(request, "That audiobook is not in this collection.", "error")
        return RedirectResponse(f"/collections/{collection_id}", status_code=303)

    title = item.audiobook.title
    collection.items.remove(item)
    db.commit()
    flash(request, f"Removed “{title}” from “{collection.name}”.", "info")
    return RedirectResponse(f"/collections/{collection_id}", status_code=303)


@router.post("/collections/{collection_id}/delete")
async def delete_collection(
    collection_id: int,
    request: Request,
    user: User = Depends(require_user),
    db: Session = Depends(get_session),
):
    collection = get_collection(db, user.household_id, collection_id)
    if collection is None:
        return _render_missing(request, user)

    form = await request.form()
    if not csrf_valid(request, form.get("csrf_token")):
        flash(request, "Your session expired. Please try again.", "error")
        return RedirectResponse(f"/collections/{collection_id}", status_code=303)

    name = collection.name
    db.delete(collection)
    db.commit()
    flash(request, f"Deleted the “{name}” collection. The audiobooks are still on the shelf.", "info")
    return RedirectResponse("/collections", status_code=303)
