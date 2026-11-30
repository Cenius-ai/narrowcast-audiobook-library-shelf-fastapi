"""Household library browse, search and series filter."""

from __future__ import annotations


def test_library_lists_seeded_books_with_metadata(logged_client):
    response = logged_client.get("/library")
    assert response.status_code == 200
    body = response.text
    assert "Tidewater" in body
    assert "Ilse Verhoeven" in body
    assert "Narrated by Ruth Okafor" in body
    assert "The Salt March Chronicles" in body
    assert "Book 1" in body


def test_search_by_narrator_narrows_results(logged_client):
    everything = logged_client.get("/library").text.count('class="shelf-row"')
    filtered = logged_client.get("/library", params={"q": "Marcus Bell"})

    assert filtered.status_code == 200
    body = filtered.text
    assert "Hollow Signal" in body
    assert "Static Bloom" in body
    assert "Tidewater" not in body
    assert body.count('class="shelf-row"') < everything


def test_series_filter_only_keeps_that_series(logged_client):
    response = logged_client.get("/library", params={"series": "Hollow Signal"})
    assert response.status_code == 200
    body = response.text
    assert "Hollow Signal" in body
    assert "Static Bloom" in body
    assert "Tidewater" not in body
    assert "Nightjar" not in body


def test_no_results_shows_empty_state_with_add_link(logged_client):
    response = logged_client.get("/library", params={"q": "zzzz-no-such-book"})
    assert response.status_code == 200
    assert "No matches on this shelf" in response.text
    assert 'href="/audiobooks/new"' in response.text
    assert 'href="/library"' in response.text


def test_library_shows_series_progress_for_seeded_household(logged_client):
    response = logged_client.get("/library")
    # Mara has finished five chapters across the three Salt March books.
    assert "The Salt March Chronicles" in response.text
    assert "chapters" in response.text
