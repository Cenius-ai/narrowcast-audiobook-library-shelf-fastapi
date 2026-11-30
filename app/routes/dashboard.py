"""The household dashboard: continue listening, series momentum, collections."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from ..auth import require_user
from ..db import get_session
from ..models import User
from ..progress import continue_listening, household_stats, series_summaries
from ..queries import collections_for_household
from ..templating import render

router = APIRouter()


def _greeting(moment: datetime) -> str:
    if moment.hour < 12:
        return "Good morning"
    if moment.hour < 18:
        return "Good afternoon"
    return "Good evening"


def _dashboard_page(request: Request, user: User, db: Session):
    """The household dashboard, shared by `/` and `/dashboard`."""

    listening = continue_listening(db, user, limit=4)
    series = series_summaries(db, user.id, user.household_id)
    collections = collections_for_household(db, user.household_id)[:3]
    stats = household_stats(db, user)

    return render(
        request,
        "dashboard.html",
        user=user,
        greeting=_greeting(datetime.now()),
        listening=listening,
        series=series,
        collections=collections,
        stats=stats,
        page_title="Dashboard",
    )


@router.get("/")
def index(
    request: Request,
    user: User = Depends(require_user),
    db: Session = Depends(get_session),
):
    return _dashboard_page(request, user, db)


@router.get("/dashboard")
def dashboard(
    request: Request,
    user: User = Depends(require_user),
    db: Session = Depends(get_session),
):
    return _dashboard_page(request, user, db)
