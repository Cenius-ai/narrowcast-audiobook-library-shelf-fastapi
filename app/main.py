"""FastAPI application: middleware, routes, error pages and boot-time seeding."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware

from .auth import LoginRequired, get_optional_user
from .config import (
    APP_NAME,
    APP_TAGLINE,
    SESSION_COOKIE_NAME,
    SESSION_MAX_AGE_SECONDS,
    SESSION_SECRET,
)
from .db import SessionLocal, init_db
from .routes import audiobooks, chapters, collections, dashboard, library
from .routes import auth as auth_routes
from .seed import seed_all
from .templating import render

logger = logging.getLogger("narrowcast")

STATIC_DIR = Path(__file__).resolve().parent / "static"

CONTENT_SECURITY_POLICY = "; ".join(
    [
        "default-src 'self'",
        "script-src 'self'",
        "style-src 'self' 'unsafe-inline'",
        "img-src 'self' data:",
        "font-src 'self'",
        "connect-src 'self'",
        "form-action 'self'",
        "base-uri 'none'",
        "frame-ancestors 'none'",
    ]
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    try:
        seed_all()
    except Exception:  # seeding must never stop the app from serving
        logger.exception("seed step failed; the app will start with existing data")
    logger.info("%s ready on 0.0.0.0 (demo login: cenius@cenius.ai / cenius)", APP_NAME)
    yield


app = FastAPI(
    title=APP_NAME,
    description=APP_TAGLINE,
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET,
    session_cookie=SESSION_COOKIE_NAME,
    max_age=SESSION_MAX_AGE_SECONDS,
    same_site="lax",
    https_only=False,  # the preview runs over plain HTTP; enable behind TLS at deploy
)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.middleware("http")
async def security_headers(request: Request, call_next):
    # FastAPI routes do not answer HEAD; serve it as GET without the body.
    is_head = request.method == "HEAD"
    if is_head:
        request.scope["method"] = "GET"

    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Content-Security-Policy", CONTENT_SECURITY_POLICY)
    response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")

    if is_head:
        return Response(status_code=response.status_code, headers=dict(response.headers))
    return response


@app.exception_handler(LoginRequired)
async def login_required_handler(request: Request, exc: LoginRequired):
    return RedirectResponse(f"/login?next={quote(exc.next_path)}", status_code=303)


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(request: Request, exc: StarletteHTTPException):
    if exc.status_code != 404:
        return JSONResponse({"detail": exc.detail}, status_code=exc.status_code, headers=exc.headers)

    session = SessionLocal()
    try:
        try:
            user = get_optional_user(request, session)
        except Exception:  # a broken session cookie must not 500 the 404 page
            logger.exception("could not resolve the user while rendering 404")
            user = None

        return render(
            request,
            "error.html",
            user=user,
            status_code=404,
            page_title="Page not found",
            heading="This page isn't on the shelf",
            message="The link may be out of date. Head back to the library to keep listening.",
        )
    finally:
        session.close()


app.include_router(auth_routes.router)
app.include_router(dashboard.router)
app.include_router(library.router)
app.include_router(audiobooks.router)
app.include_router(chapters.router)
app.include_router(collections.router)


@app.get("/health")
def health():
    return {"status": "ok"}
