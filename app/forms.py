"""Input parsing and validation for the server-rendered forms."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[a-zA-Z]{2,}$")
HEX_COLOR_PATTERN = re.compile(r"^#[0-9a-fA-F]{6}$")

PASSWORD_MIN_LENGTH = 8
MAX_CHAPTER_MINUTES = 600
DEFAULT_CHAPTER_MINUTES = 30
COVER_COLORS = [
    ("#c66846", "Terracotta"),
    ("#2c1a0e", "Ink"),
    ("#7a6a4f", "Olive khaki"),
    ("#4f6b7a", "Slate blue"),
    ("#8c5a7d", "Plum"),
    ("#b8862b", "Amber"),
]
DEFAULT_COVER_COLOR = COVER_COLORS[0][0]


def clean_text(value: object, limit: int = 400) -> str:
    return str(value or "").strip()[:limit]


def clean_email(value: object) -> str:
    return clean_text(value, 255).lower()


def parse_int(value: object, *, minimum: int | None = None, maximum: int | None = None) -> int | None:
    """Parse an optional whole number; None when blank or out of range."""
    raw = clean_text(value, 20)
    if not raw:
        return None
    try:
        number = int(raw)
    except ValueError:
        return None
    if minimum is not None and number < minimum:
        return None
    if maximum is not None and number > maximum:
        return None
    return number


def cover_color_or_default(value: object) -> str:
    candidate = clean_text(value, 7)
    if HEX_COLOR_PATTERN.match(candidate):
        return candidate.lower()
    return DEFAULT_COVER_COLOR


@dataclass
class ChapterDraft:
    title: str = ""
    minutes: str = ""
    duration_seconds: int = 0
    error: str = ""


@dataclass
class BookDraft:
    """What the audiobook form holds, both on first render and after an error."""

    title: str = ""
    author: str = ""
    narrator: str = ""
    series_name: str = ""
    series_index: str = ""
    description: str = ""
    cover_color: str = DEFAULT_COVER_COLOR
    chapters: list[ChapterDraft] = field(default_factory=lambda: [ChapterDraft()])

    @classmethod
    def from_model(cls, audiobook) -> "BookDraft":
        chapters = [
            ChapterDraft(
                title=chapter.title,
                minutes=str(max(round(chapter.duration_seconds / 60), 1)),
                duration_seconds=chapter.duration_seconds,
            )
            for chapter in audiobook.chapters
        ]
        return cls(
            title=audiobook.title,
            author=audiobook.author,
            narrator=audiobook.narrator,
            series_name=audiobook.series_name or "",
            series_index=str(audiobook.series_index) if audiobook.series_index else "",
            description=audiobook.description or "",
            cover_color=audiobook.cover_color or DEFAULT_COVER_COLOR,
            chapters=chapters or [ChapterDraft()],
        )


@dataclass
class BookValidation:
    draft: BookDraft
    errors: dict[str, str]
    chapters: list[tuple[str, int]] = field(default_factory=list)
    series_index: int | None = None

    @property
    def ok(self) -> bool:
        return not self.errors


def validate_book_form(form) -> BookValidation:
    """Validate the audiobook create/edit form; keep every typed value."""
    titles = list(form.getlist("chapter_title"))
    minutes = list(form.getlist("chapter_minutes"))
    row_count = max(len(titles), len(minutes), 1)

    chapters: list[ChapterDraft] = []
    for index in range(row_count):
        chapters.append(
            ChapterDraft(
                title=clean_text(titles[index] if index < len(titles) else "", 200),
                minutes=clean_text(minutes[index] if index < len(minutes) else "", 20),
            )
        )

    draft = BookDraft(
        title=clean_text(form.get("title"), 200),
        author=clean_text(form.get("author"), 160),
        narrator=clean_text(form.get("narrator"), 160),
        series_name=clean_text(form.get("series_name"), 160),
        series_index=clean_text(form.get("series_index"), 10),
        description=clean_text(form.get("description"), 2000),
        cover_color=cover_color_or_default(form.get("cover_color")),
        chapters=chapters,
    )

    errors: dict[str, str] = {}
    if not draft.title:
        errors["title"] = "Title is required."
    if not draft.author:
        errors["author"] = "Author is required."
    if not draft.narrator:
        errors["narrator"] = "Narrator is required."

    series_index: int | None = None
    if draft.series_index:
        series_index = parse_int(draft.series_index, minimum=1, maximum=999)
        if series_index is None:
            errors["series_index"] = "Book number must be a whole number of 1 or more."

    # Chapter rows are forgiving on purpose: a half-filled row should never block
    # saving the audiobook. A blank title is named for its position and an
    # unusable length falls back to 30 minutes.
    parsed_chapters: list[tuple[str, int]] = []
    for position, chapter in enumerate(draft.chapters, start=1):
        title = chapter.title.strip()
        raw_minutes = chapter.minutes.strip()
        if not title and not raw_minutes:
            continue

        chapter_minutes = parse_int(raw_minutes, minimum=1, maximum=MAX_CHAPTER_MINUTES)
        if chapter_minutes is None:
            chapter_minutes = DEFAULT_CHAPTER_MINUTES
        chapter.minutes = str(chapter_minutes)

        if not title:
            title = f"Chapter {position}"
            chapter.title = title

        chapter.duration_seconds = chapter_minutes * 60
        parsed_chapters.append((title, chapter.duration_seconds))

    return BookValidation(
        draft=draft, errors=errors, chapters=parsed_chapters, series_index=series_index
    )
