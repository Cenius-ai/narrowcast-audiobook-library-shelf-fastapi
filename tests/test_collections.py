"""Shared household collections: create, add, remove, delete, shared visibility."""

from __future__ import annotations

import re

from sqlalchemy import select

from app.main import app
from app.models import Audiobook, Collection
from fastapi.testclient import TestClient


def _collection(db, name: str) -> Collection:
    collection = db.scalars(select(Collection).where(Collection.name == name)).first()
    assert collection is not None, f"{name} not found"
    return collection


def test_create_collection_shows_card_and_detail(logged_client, csrf, db):
    token = csrf("/collections")
    response = logged_client.post(
        "/collections",
        data={
            "csrf_token": token,
            "name": "Weekend Road Trip",
            "description": "Driving to the coast, one chapter at a time.",
        },
        follow_redirects=False,
    )
    assert response.status_code == 303
    collection_id = int(response.headers["location"].rstrip("/").split("/")[-1])

    listing = logged_client.get("/collections")
    assert "Weekend Road Trip" in listing.text
    assert "Driving to the coast, one chapter at a time." in listing.text

    detail = logged_client.get(f"/collections/{collection_id}")
    assert detail.status_code == 200
    assert "Weekend Road Trip" in detail.text
    assert "0 audiobooks" in detail.text


def test_create_collection_requires_a_name(logged_client, csrf, db):
    token = csrf("/collections")
    response = logged_client.post(
        "/collections", data={"csrf_token": token, "name": "", "description": "no name"}
    )
    assert response.status_code == 400
    assert "Collection name is required." in response.text
    assert db.scalars(select(Collection).where(Collection.description == "no name")).first() is None


def test_add_and_remove_audiobook(logged_client, csrf, db):
    collection = _collection(db, "Rainy Sunday Listening")
    book = db.scalars(select(Audiobook).where(Audiobook.title == "Tidewater")).first()
    token = csrf(f"/collections/{collection.id}")

    added = logged_client.post(
        f"/collections/{collection.id}/items",
        data={"csrf_token": token, "audiobook_id": str(book.id)},
        follow_redirects=False,
    )
    assert added.status_code == 303

    detail = logged_client.get(f"/collections/{collection.id}")
    assert "Tidewater" in detail.text

    token = csrf(f"/collections/{collection.id}")
    removed = logged_client.post(
        f"/collections/{collection.id}/items/{book.id}/delete",
        data={"csrf_token": token},
        follow_redirects=False,
    )
    assert removed.status_code == 303
    after = logged_client.get(f"/collections/{collection.id}")
    assert f'href="/audiobooks/{book.id}"' not in after.text
    assert db.scalars(select(Collection).where(Collection.id == collection.id)).first() is not None


def test_duplicate_add_is_refused_with_a_message(logged_client, csrf, db):
    collection = _collection(db, "Weekend Road Trip")
    book = db.scalars(select(Audiobook).where(Audiobook.title == "Tidewater")).first()
    token = csrf(f"/collections/{collection.id}")

    response = logged_client.post(
        f"/collections/{collection.id}/items",
        data={"csrf_token": token, "audiobook_id": str(book.id)},
    )
    assert response.status_code == 400
    assert "already in this collection" in response.text


def test_collection_is_shared_with_the_second_listener(logged_client, csrf, db):
    collection = _collection(db, "Rainy Sunday Listening")
    book = db.scalars(select(Audiobook).where(Audiobook.title == "Tidewater")).first()

    token = csrf(f"/collections/{collection.id}")
    logged_client.post(
        f"/collections/{collection.id}/items",
        data={"csrf_token": token, "audiobook_id": str(book.id)},
        follow_redirects=False,
    )

    with TestClient(app) as jules_client:
        page = jules_client.get("/login")
        token = re.search(r'name="csrf_token" value="([^"]+)"', page.text).group(1)
        jules_client.post(
            "/login",
            data={"email": "jules@cenius.ai", "password": "jules", "csrf_token": token},
            follow_redirects=False,
        )

        listing = jules_client.get("/collections")
        assert "Rainy Sunday Listening" in listing.text

        detail = jules_client.get(f"/collections/{collection.id}")
        assert detail.status_code == 200
        assert "Tidewater" in detail.text


def test_delete_collection_keeps_the_audiobooks(logged_client, csrf, db):
    collection = _collection(db, "Weekend Road Trip")
    token = csrf(f"/collections/{collection.id}")

    response = logged_client.post(
        f"/collections/{collection.id}/delete",
        data={"csrf_token": token},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/collections"

    listing = logged_client.get("/collections")
    assert f'href="/collections/{collection.id}"' not in listing.text

    library = logged_client.get("/library")
    assert "Tidewater" in library.text
    assert "Nightjar" in library.text


def test_empty_household_gets_an_invitation(logged_client, csrf, db):
    collection = _collection(db, "Weekend Road Trip")
    token = csrf(f"/collections/{collection.id}")
    logged_client.post(
        f"/collections/{collection.id}/delete", data={"csrf_token": token}, follow_redirects=False
    )
    other = _collection(db, "Rainy Sunday Listening")
    token = csrf(f"/collections/{other.id}")
    logged_client.post(
        f"/collections/{other.id}/delete", data={"csrf_token": token}, follow_redirects=False
    )

    listing = logged_client.get("/collections")
    assert "No collections yet" in listing.text


def test_collection_from_another_household_is_a_404(logged_client):
    response = logged_client.get("/collections/999999")
    assert response.status_code == 404
    assert "find that collection" in response.text
