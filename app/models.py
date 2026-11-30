"""Persistence models for the Narrowcast shelf.

Every audiobook, progress row and collection hangs off a household; queries are
scoped to the signed-in user's household so one household can never read or
write another's shelf.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def utcnow() -> datetime:
    """Naive UTC timestamp (SQLite has no timezone-aware storage)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Household(Base):
    __tablename__ = "households"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    users: Mapped[list["User"]] = relationship(back_populates="household")
    audiobooks: Mapped[list["Audiobook"]] = relationship(
        back_populates="household", cascade="all, delete-orphan"
    )
    collections: Mapped[list["Collection"]] = relationship(
        back_populates="household", cascade="all, delete-orphan"
    )


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    household_id: Mapped[int] = mapped_column(
        ForeignKey("households.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    household: Mapped[Household] = relationship(back_populates="users")
    progress: Mapped[list["ListeningProgress"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class Audiobook(Base):
    __tablename__ = "audiobooks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    household_id: Mapped[int] = mapped_column(
        ForeignKey("households.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    author: Mapped[str] = mapped_column(String(160), nullable=False)
    narrator: Mapped[str] = mapped_column(String(160), nullable=False)
    series_name: Mapped[str | None] = mapped_column(String(160), nullable=True, index=True)
    series_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    cover_color: Mapped[str] = mapped_column(String(7), default="#c66846", nullable=False)
    created_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, onupdate=utcnow, nullable=False
    )

    household: Mapped[Household] = relationship(back_populates="audiobooks")
    chapters: Mapped[list["Chapter"]] = relationship(
        back_populates="audiobook",
        cascade="all, delete-orphan",
        order_by="Chapter.number",
    )
    collection_items: Mapped[list["CollectionItem"]] = relationship(
        back_populates="audiobook", cascade="all, delete-orphan"
    )

    @property
    def total_duration_seconds(self) -> int:
        return sum(chapter.duration_seconds for chapter in self.chapters)

    @property
    def monogram(self) -> str:
        return (self.title.strip()[:1] or "?").upper()


class Chapter(Base):
    __tablename__ = "chapters"
    __table_args__ = (UniqueConstraint("audiobook_id", "number", name="uq_chapter_number"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    audiobook_id: Mapped[int] = mapped_column(
        ForeignKey("audiobooks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    duration_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    audiobook: Mapped[Audiobook] = relationship(back_populates="chapters")
    progress: Mapped[list["ListeningProgress"]] = relationship(
        back_populates="chapter", cascade="all, delete-orphan"
    )


class ListeningProgress(Base):
    __tablename__ = "listening_progress"
    __table_args__ = (UniqueConstraint("user_id", "chapter_id", name="uq_progress_user_chapter"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    chapter_id: Mapped[int] = mapped_column(
        ForeignKey("chapters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    position_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, onupdate=utcnow, nullable=False
    )

    user: Mapped[User] = relationship(back_populates="progress")
    chapter: Mapped[Chapter] = relationship(back_populates="progress")


class Collection(Base):
    __tablename__ = "collections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    household_id: Mapped[int] = mapped_column(
        ForeignKey("households.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    household: Mapped[Household] = relationship(back_populates="collections")
    items: Mapped[list["CollectionItem"]] = relationship(
        back_populates="collection", cascade="all, delete-orphan"
    )


class CollectionItem(Base):
    __tablename__ = "collection_items"
    __table_args__ = (
        UniqueConstraint("collection_id", "audiobook_id", name="uq_collection_item"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    collection_id: Mapped[int] = mapped_column(
        ForeignKey("collections.id", ondelete="CASCADE"), nullable=False, index=True
    )
    audiobook_id: Mapped[int] = mapped_column(
        ForeignKey("audiobooks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    added_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    collection: Mapped[Collection] = relationship(back_populates="items")
    audiobook: Mapped[Audiobook] = relationship(back_populates="collection_items")
