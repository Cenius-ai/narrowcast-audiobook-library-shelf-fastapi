"""Idempotent seed data for the Narrowcast shelf.

Running this twice never duplicates a row: every insert is guarded by a lookup
on the natural key (email, household + title, chapter number, collection name).
The demo listener is hashed through `app.security.hash_password`, the same path
login verifies with.
"""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from .db import SessionLocal, init_db
from .models import (
    Audiobook,
    Chapter,
    Collection,
    CollectionItem,
    Household,
    ListeningProgress,
    User,
    utcnow,
)
from .security import hash_password

DEMO_EMAIL = "cenius@cenius.ai"
DEMO_PASSWORD = "cenius"
DEMO_NAME = "Mara Marlowe"
HOUSEHOLD_NAME = "Marlowe House"

SECOND_EMAIL = "jules@cenius.ai"
SECOND_PASSWORD = "jules"
SECOND_NAME = "Jules Marlowe"

OTHER_HOUSEHOLD_NAME = "Ashgrove Flat"
OTHER_EMAIL = "tess@ashgrove.example"
OTHER_PASSWORD = "ashgrove"
OTHER_NAME = "Tess Ashgrove"


BOOKS = [
    {
        "title": "Tidewater",
        "author": "Ilse Verhoeven",
        "narrator": "Ruth Okafor",
        "series_name": "The Salt March Chronicles",
        "series_index": 1,
        "cover_color": "#4f6b7a",
        "description": (
            "A harbour town keeps its own accounting. When Marijke inherits her "
            "grandmother's ferry ledger, the debts written in the margins point "
            "somewhere nobody in the family will talk about."
        ),
        "chapters": [
            ("The Ferry at Low Tide", 38),
            ("Salt in the Floorboards", 42),
            ("A Ledger of Small Debts", 35),
            ("What the Harbour Master Knew", 47),
            ("Two Kinds of Weather", 40),
            ("The Long Way Home", 52),
        ],
    },
    {
        "title": "Salt & Ember",
        "author": "Ilse Verhoeven",
        "narrator": "Ruth Okafor",
        "series_name": "The Salt March Chronicles",
        "series_index": 2,
        "cover_color": "#8c5a7d",
        "description": (
            "Fifteen years after the fire at the cannery, the second generation "
            "comes home to divide what is left. The ledger has one page missing, "
            "and everyone remembers a different summer."
        ),
        "chapters": [
            ("Embers, 1962", 36),
            ("The Second Crossing", 44),
            ("Ash on the Windowsill", 39),
            ("A Room Above the Cannery", 41),
            ("What Survives the Fire", 55),
        ],
    },
    {
        "title": "The Long Crossing",
        "author": "Ilse Verhoeven",
        "narrator": "Ruth Okafor",
        "series_name": "The Salt March Chronicles",
        "series_index": 3,
        "cover_color": "#7a6a4f",
        "description": (
            "The last of the Salt March books follows a single crossing in a "
            "borrowed boat, carrying four passengers and the ledger's final entry."
        ),
        "chapters": [
            ("Provisioning", 33),
            ("Open Water", 49),
            ("The Storm Ledger", 46),
            ("Landfall", 58),
        ],
    },
    {
        "title": "Hollow Signal",
        "author": "Desmond Achebe",
        "narrator": "Marcus Bell",
        "series_name": "Hollow Signal",
        "series_index": 1,
        "cover_color": "#2c1a0e",
        "description": (
            "A night-shift operator at a coastal listening post logs a repeating "
            "transmission that nobody else on the schedule can hear. The tapes "
            "keep arriving anyway."
        ),
        "chapters": [
            ("Static on Band Three", 28),
            ("The Listening Post", 34),
            ("A Message in Repeats", 31),
            ("Cipher Sunday", 37),
            ("The Man Who Answered", 33),
            ("Dead Air", 29),
            ("Signal Lost", 41),
        ],
    },
    {
        "title": "Static Bloom",
        "author": "Desmond Achebe",
        "narrator": "Marcus Bell",
        "series_name": "Hollow Signal",
        "series_index": 2,
        "cover_color": "#b8862b",
        "description": (
            "Six years on, the tapes are a collector's item and the listening post "
            "is a greenhouse. Then the frequency opens again, in daylight."
        ),
        "chapters": [
            ("After the Broadcast", 30),
            ("Greenhouse Frequencies", 35),
            ("The Archivist's Tape", 32),
            ("Bloom", 38),
            ("Interference", 34),
            ("Carrier Wave", 44),
        ],
    },
    {
        "title": "Weather for the Recently Deceased",
        "author": "Priya Nandakumar",
        "narrator": "Anika Rao",
        "cover_color": "#c66846",
        "series_name": None,
        "series_index": None,
        "description": (
            "A gentle comic novel about a weather clerk who takes a new post in a "
            "reading room where the patrons have already read the last page."
        ),
        "chapters": [
            ("An Unseasonable Warmth", 26),
            ("The Reading Room", 31),
            ("Clouds, Inland", 29),
            ("A Brief Squall", 33),
            ("Clearing", 28),
        ],
    },
    {
        "title": "The Cartographer's Apprentice",
        "author": "Elena Sowande",
        "narrator": "Ruth Okafor",
        "cover_color": "#4f6b7a",
        "series_name": None,
        "series_index": None,
        "description": (
            "In a guild where every coastline must be re-surveyed by hand, an "
            "apprentice notices that one quarter of the official map is blank."
        ),
        "chapters": [
            ("An Unfinished Map", 24),
            ("Ink and Pumice", 27),
            ("The Guild Exam", 31),
            ("Coastline Errors", 25),
            ("A Letter from the North", 30),
            ("The Blank Quarter", 28),
            ("Where the River Ends", 34),
            ("The Final Sheet", 39),
        ],
    },
    {
        "title": "Kitchen Table Economics",
        "author": "Hal Bramwell",
        "narrator": "Hal Bramwell",
        "cover_color": "#7a6a4f",
        "series_name": None,
        "series_index": None,
        "description": (
            "Plain-spoken essays on rent, bread and interest, read by the author, "
            "for anyone who has ever argued about money over dinner."
        ),
        "chapters": [
            ("Why Rents Only Go One Way", 41),
            ("The Price of Bread", 38),
            ("Invisible Hands at the Table", 44),
            ("Interest, Explained Slowly", 36),
            ("The Housing Ledger", 42),
            ("What We Owe Each Other", 47),
        ],
    },
    {
        "title": "Nightjar",
        "author": "Tam Oyelaran",
        "narrator": "Sofia Marchetti",
        "cover_color": "#8c5a7d",
        "series_name": None,
        "series_index": None,
        "description": (
            "A field ornithologist spends a season on a ridge waiting for a bird "
            "that the record says should not be there."
        ),
        "chapters": [
            ("Dusk on the Ridge", 32),
            ("The Bird That Isn't There", 37),
            ("Field Notes, October", 29),
            ("A Call and No Answer", 35),
            ("Before Dawn", 40),
        ],
    },
]

OTHER_BOOK = {
    "title": "Glasshouse Hours",
    "author": "Noor Halvorsen",
    "narrator": "Ines Duarte",
    "series_name": None,
    "series_index": None,
    "cover_color": "#b8862b",
    "description": (
        "A different household entirely: a short memoir of a winter spent tending "
        "tomatoes under glass on a rooftop in Lisbon."
    ),
    "chapters": [("First Frost", 22), ("Rooftop Watering", 27)],
}

# (household email -> [(book title, chapter number, position seconds, completed, hours ago)])
PROGRESS = {
    DEMO_EMAIL: [
        ("Tidewater", 1, 2280, True, 90),
        ("Tidewater", 2, 2520, True, 72),
        ("Tidewater", 3, 1150, False, 6),
        ("Salt & Ember", 1, 2160, True, 140),
        ("Salt & Ember", 2, 2640, True, 120),
        ("Salt & Ember", 3, 2340, True, 98),
        ("Salt & Ember", 4, 900, False, 26),
        ("Hollow Signal", 1, 1680, True, 200),
        ("Hollow Signal", 2, 2040, True, 176),
        ("Hollow Signal", 3, 1860, True, 150),
        ("Hollow Signal", 4, 620, False, 2),
        ("Weather for the Recently Deceased", 1, 1560, True, 60),
        ("Weather for the Recently Deceased", 2, 700, False, 30),
        ("The Cartographer's Apprentice", 1, 1440, True, 220),
        ("The Cartographer's Apprentice", 2, 1620, True, 210),
        ("The Cartographer's Apprentice", 3, 1860, True, 190),
        ("The Cartographer's Apprentice", 4, 1500, True, 168),
        ("The Cartographer's Apprentice", 5, 1800, True, 144),
        ("Kitchen Table Economics", 1, 2460, True, 40),
    ],
    SECOND_EMAIL: [
        ("Nightjar", 1, 1920, True, 12),
        ("Nightjar", 2, 2220, True, 8),
        ("Nightjar", 3, 480, False, 1),
        ("Static Bloom", 1, 300, False, 4),
        ("Hollow Signal", 1, 1680, True, 48),
    ],
}

COLLECTIONS = [
    {
        "name": "Weekend Road Trip",
        "description": "Two novels and a mystery for the drive to the coast.",
        "titles": ["Tidewater", "Hollow Signal", "Nightjar"],
    },
    {
        "name": "Rainy Sunday Listening",
        "description": "Slow books for slow afternoons, best with the kettle on.",
        "titles": [
            "The Cartographer's Apprentice",
            "Kitchen Table Economics",
            "Weather for the Recently Deceased",
        ],
    },
]


def _household(db: Session, name: str) -> Household:
    household = db.scalars(select(Household).where(Household.name == name)).first()
    if household is None:
        household = Household(name=name)
        db.add(household)
        db.flush()
    return household


def _user(db: Session, household: Household, email: str, password: str, display_name: str) -> User:
    user = db.scalars(select(User).where(User.email == email)).first()
    if user is None:
        user = User(
            email=email,
            display_name=display_name,
            password_hash=hash_password(password),
            household_id=household.id,
        )
        db.add(user)
        db.flush()
    return user


def _audiobook(db: Session, household: Household, author: User, spec: dict) -> Audiobook:
    book = db.scalars(
        select(Audiobook).where(
            Audiobook.household_id == household.id,
            Audiobook.title == spec["title"],
            Audiobook.author == spec["author"],
        )
    ).first()
    if book is not None:
        return book

    book = Audiobook(
        household_id=household.id,
        title=spec["title"],
        author=spec["author"],
        narrator=spec["narrator"],
        series_name=spec["series_name"],
        series_index=spec["series_index"],
        description=spec["description"],
        cover_color=spec["cover_color"],
        created_by_user_id=author.id,
    )
    for number, (title, minutes) in enumerate(spec["chapters"], start=1):
        book.chapters.append(
            Chapter(number=number, title=title, duration_seconds=minutes * 60)
        )
    db.add(book)
    db.flush()
    return book


def _chapter(db: Session, book: Audiobook, number: int) -> Chapter | None:
    return db.scalars(
        select(Chapter).where(Chapter.audiobook_id == book.id, Chapter.number == number)
    ).first()


def _seed_progress(
    db: Session, user: User, books: dict[str, Audiobook], rows: list[tuple]
) -> int:
    created = 0
    for title, chapter_number, position, completed, hours_ago in rows:
        book = books.get(title)
        if book is None:
            continue
        chapter = _chapter(db, book, chapter_number)
        if chapter is None:
            continue
        existing = db.scalars(
            select(ListeningProgress).where(
                ListeningProgress.user_id == user.id,
                ListeningProgress.chapter_id == chapter.id,
            )
        ).first()
        if existing is not None:
            continue
        db.add(
            ListeningProgress(
                user_id=user.id,
                chapter_id=chapter.id,
                position_seconds=min(position, chapter.duration_seconds),
                completed=completed,
                updated_at=utcnow() - timedelta(hours=hours_ago),
            )
        )
        created += 1
    return created


def _collection(db: Session, household: Household, author: User, spec: dict) -> Collection:
    collection = db.scalars(
        select(Collection).where(
            Collection.household_id == household.id, Collection.name == spec["name"]
        )
    ).first()
    if collection is None:
        collection = Collection(
            household_id=household.id,
            name=spec["name"],
            description=spec["description"],
            created_by_user_id=author.id,
        )
        db.add(collection)
        db.flush()
    return collection


def seed_all(session: Session | None = None) -> dict:
    """Create (or top up) the demo household. Returns a small summary."""
    owns_session = session is None
    db = session or SessionLocal()
    try:
        household = _household(db, HOUSEHOLD_NAME)
        mara = _user(db, household, DEMO_EMAIL, DEMO_PASSWORD, DEMO_NAME)
        jules = _user(db, household, SECOND_EMAIL, SECOND_PASSWORD, SECOND_NAME)

        books: dict[str, Audiobook] = {}
        for spec in BOOKS:
            books[spec["title"]] = _audiobook(db, household, mara, spec)

        mara_progress = _seed_progress(db, mara, books, PROGRESS[DEMO_EMAIL])
        jules_progress = _seed_progress(db, jules, books, PROGRESS[SECOND_EMAIL])

        for spec in COLLECTIONS:
            collection = _collection(db, household, mara, spec)
            existing_ids = {item.audiobook_id for item in collection.items}
            for title in spec["titles"]:
                book = books.get(title)
                if book is not None and book.id not in existing_ids:
                    collection.items.append(CollectionItem(audiobook_id=book.id))

        other_household = _household(db, OTHER_HOUSEHOLD_NAME)
        tess = _user(db, other_household, OTHER_EMAIL, OTHER_PASSWORD, OTHER_NAME)
        _audiobook(db, other_household, tess, OTHER_BOOK)

        db.commit()

        return {
            "households": 2,
            "users": 3,
            "audiobooks": len(BOOKS) + 1,
            "chapters_added": mara_progress + jules_progress,
            "collections": len(COLLECTIONS),
        }
    except Exception:
        db.rollback()
        raise
    finally:
        if owns_session:
            db.close()


def main() -> None:
    """`python3 -m seed` — creates the schema, seeds, prints counts, exits."""
    init_db()
    summary = seed_all()

    db = SessionLocal()
    try:
        user_count = len(db.scalars(select(User.id)).all())
        book_count = len(db.scalars(select(Audiobook.id)).all())
        chapter_count = len(db.scalars(select(Chapter.id)).all())
        progress_count = len(db.scalars(select(ListeningProgress.id)).all())
        collection_count = len(db.scalars(select(Collection.id)).all())
    finally:
        db.close()

    print(
        "Seeded Narrowcast: "
        f"{user_count} users, {book_count} audiobooks, {chapter_count} chapters, "
        f"{progress_count} progress rows, {collection_count} collections "
        f"({summary['chapters_added']} progress rows added this run)."
    )
    print(f"Demo account seeded: {DEMO_EMAIL} (password shown on the login page).")


if __name__ == "__main__":
    main()
