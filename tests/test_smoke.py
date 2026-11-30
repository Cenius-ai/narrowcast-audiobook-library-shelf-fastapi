"""Shell, security headers, static assets and the end-to-end tour."""

from __future__ import annotations

import re

import pytest
from sqlalchemy import select

from app.models import Audiobook


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_security_headers_are_present(client):
    response = client.get("/login")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "strict-origin-when-cross-origin"
    csp = response.headers["content-security-policy"]
    assert "default-src 'self'" in csp
    assert "script-src 'self'" in csp


def test_pages_have_no_inline_scripts_or_remote_assets(logged_client):
    for path in ["/login", "/dashboard", "/library", "/collections", "/audiobooks/new"]:
        response = logged_client.get(path)
        assert response.status_code == 200, path
        body = response.text
        assert "http://" not in body, f"remote http asset on {path}"
        assert "https://" not in body, f"remote https asset on {path}"
        assert "<script>" not in body, f"inline script on {path}"
        for match in re.findall(r'<script[^>]*src="([^"]+)"', body):
            assert match.startswith("/static/"), match


def test_static_assets_are_served_from_the_same_origin(client):
    css = client.get("/static/css/app.css")
    assert css.status_code == 200
    assert "text/css" in css.headers["content-type"]
    assert css.text.count(":root {") == 1
    assert css.text.count("{") == css.text.count("}")

    js = client.get("/static/js/app.js")
    assert js.status_code == 200
    assert "javascript" in js.headers["content-type"]

    for font in [
        "/static/fonts/atkinson-400-latin.woff2",
        "/static/fonts/atkinson-700-latin.woff2",
    ]:
        response = client.get(font)
        assert response.status_code == 200, font

    icon = client.get("/static/favicon.svg")
    assert icon.status_code == 200


def test_every_static_reference_in_the_shell_resolves(logged_client):
    body = logged_client.get("/dashboard").text
    references = re.findall(r'(?:href|src)="(/static/[^"]+)"', body)
    assert references, "the shell should reference local static assets"
    for reference in set(references):
        assert logged_client.get(reference).status_code == 200, reference


def test_unknown_page_renders_the_styled_404_shell(logged_client):
    response = logged_client.get("/no-such-page")
    assert response.status_code == 404
    assert "on the shelf" in response.text
    assert "Narrowcast" in response.text


@pytest.mark.parametrize(
    "path",
    [
        "/dashboard",
        "/library",
        "/collections",
        "/audiobooks/new",
    ],
)
def test_core_screens_render_seeded_content(logged_client, path):
    response = logged_client.get(path)
    assert response.status_code == 200
    main = response.text.split('<main id="main"', 1)[1]
    assert len(main) > 2000, f"{path} looks empty"


def test_three_distinct_screens(logged_client, db):
    book = db.scalars(select(Audiobook).where(Audiobook.title == "Tidewater")).first()
    detail = logged_client.get(f"/audiobooks/{book.id}")

    dashboard = logged_client.get("/dashboard")
    library = logged_client.get("/library")

    for response in (dashboard, library, detail):
        assert response.status_code == 200

    def heading(response):
        return re.search(r'<h1 class="page-title"[^>]*>(.*?)</h1>', response.text, re.S).group(1).strip()

    headings = {heading(dashboard), heading(library), heading(detail)}
    assert len(headings) == 3
    assert "Tidewater" in heading(detail)


def test_full_demo_walkthrough(logged_client, db, csrf):
    """Login -> dashboard -> library -> detail -> chapter -> collections."""
    from app.models import Chapter

    dashboard = logged_client.get("/dashboard")
    assert dashboard.status_code == 200 and "Continue listening" in dashboard.text

    library = logged_client.get("/library")
    assert "Tidewater" in library.text

    book = db.scalars(select(Audiobook).where(Audiobook.title == "Tidewater")).first()
    detail = logged_client.get(f"/audiobooks/{book.id}")
    assert "Chapters" in detail.text

    chapter = db.scalars(
        select(Chapter).where(Chapter.audiobook_id == book.id, Chapter.number == 3)
    ).first()
    chapter_page = logged_client.get(f"/chapters/{chapter.id}")
    assert chapter_page.status_code == 200
    assert "Listening position" in chapter_page.text

    token = csrf(f"/chapters/{chapter.id}")
    saved = logged_client.post(
        f"/chapters/{chapter.id}/progress",
        data={"csrf_token": token, "position_seconds": "600", "action": "save"},
        follow_redirects=False,
    )
    assert saved.status_code == 303
    assert "10:00" in logged_client.get(f"/chapters/{chapter.id}").text

    collections = logged_client.get("/collections")
    assert collections.status_code == 200
    assert "Weekend Road Trip" in collections.text


def test_session_cookie_is_httponly_and_lax(client, csrf):
    token = csrf("/login")
    response = client.post(
        "/login",
        data={"email": "cenius@cenius.ai", "password": "cenius", "csrf_token": token},
        follow_redirects=False,
    )
    cookie_header = response.headers.get("set-cookie", "")
    assert "httponly" in cookie_header.lower()
    assert "samesite=lax" in cookie_header.lower().replace(" ", "")
