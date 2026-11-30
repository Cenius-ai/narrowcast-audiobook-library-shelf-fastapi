"""Jinja2 environment, template filters and the shared render helper."""

from __future__ import annotations

from pathlib import Path

from fastapi import Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from .auth import ensure_csrf_token
from .config import APP_NAME, APP_TAGLINE, SESSION_COOKIE_NAME
from .forms import COVER_COLORS
from .progress import format_duration, format_minutes, format_relative

TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"

templates = Jinja2Templates(directory=str(TEMPLATE_DIR))
templates.env.filters["duration"] = format_duration
templates.env.filters["minutes"] = format_minutes
templates.env.filters["relative"] = format_relative
templates.env.filters["date_label"] = lambda moment: moment.strftime("%d %b %Y") if moment else "—"
templates.env.globals["app_name"] = APP_NAME
templates.env.globals["app_tagline"] = APP_TAGLINE
templates.env.globals["cover_colors"] = COVER_COLORS


def render(
    request: Request,
    template_name: str,
    *,
    user=None,
    status_code: int = 200,
    headers: dict[str, str] | None = None,
    **context,
) -> HTMLResponse:
    """Render a template with the shared shell context every page expects."""
    flash_messages = list(request.session.pop("flash", []) or [])
    payload = {
        "current_user": user,
        "csrf_token": ensure_csrf_token(request),
        "flash_messages": flash_messages,
        "current_path": request.url.path,
        "session_cookie_name": SESSION_COOKIE_NAME,
        **context,
    }
    return templates.TemplateResponse(
        request, template_name, payload, status_code=status_code, headers=headers
    )
