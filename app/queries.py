"""Household-scoped reads.

Every helper here takes the caller's household and filters on it, so a direct
URL to another household's record resolves to `None` and the route renders 404.
"""

from __future__ import annotations

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from .models import Audiobook, Chapter, Collection, CollectionItem


def library_books(
    db: Session, household_id: int, search: str = "", series: str = ""
) -> list[Audiobook]:
    statement = (
        select(Audiobook)
        .where(Audiobook.household_id == household_id)
        .options(selectinload(Audiobook.chapters))
    )
    term = (search or "").strip()
    if term:
        pattern = f"%{term}%"
        statement = statement.where(
            or_(
                Audiobook.title.ilike(pattern),
                Audiobook.author.ilike(pattern),
                Audiobook.narrator.ilike(pattern),
                Audiobook.series_name.ilike(pattern),
            )
        )
    if (series or "").strip():
        statement = statement.where(Audiobook.series_name == series.strip())
    return db.scalars(statement.order_by(Audiobook.title)).all()


def series_names(db: Session, household_id: int) -> list[str]:
    rows = db.scalars(
        select(Audiobook.series_name)
        .where(Audiobook.household_id == household_id, Audiobook.series_name.is_not(None))
        .distinct()
        .order_by(Audiobook.series_name)
    ).all()
    return [name for name in rows if name]


def get_audiobook(db: Session, household_id: int, audiobook_id: int) -> Audiobook | None:
    return db.scalars(
        select(Audiobook)
        .where(Audiobook.id == audiobook_id, Audiobook.household_id == household_id)
        .options(selectinload(Audiobook.chapters))
    ).first()


def get_chapter(db: Session, household_id: int, chapter_id: int) -> Chapter | None:
    return db.scalars(
        select(Chapter)
        .join(Audiobook, Chapter.audiobook_id == Audiobook.id)
        .where(Chapter.id == chapter_id, Audiobook.household_id == household_id)
        .options(selectinload(Chapter.audiobook).selectinload(Audiobook.chapters))
    ).first()


def collections_for_household(db: Session, household_id: int) -> list[Collection]:
    return db.scalars(
        select(Collection)
        .where(Collection.household_id == household_id)
        .options(selectinload(Collection.items).selectinload(CollectionItem.audiobook))
        .order_by(Collection.created_at.desc(), Collection.name)
    ).all()


def get_collection(db: Session, household_id: int, collection_id: int) -> Collection | None:
    return db.scalars(
        select(Collection)
        .where(Collection.id == collection_id, Collection.household_id == household_id)
        .options(selectinload(Collection.items).selectinload(CollectionItem.audiobook))
    ).first()
