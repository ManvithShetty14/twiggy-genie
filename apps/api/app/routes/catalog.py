from fastapi import APIRouter, Depends, Query
from sqlmodel import Session

from apps.api.app import catalog
from apps.api.app.db import get_session
from apps.api.app.models import User
from apps.api.app.security import get_current_user

router = APIRouter()


@router.get("/restaurants")
def search(
    query: str | None = None,
    cuisine: str | None = None,
    veg_only: bool = False,
    max_price: int | None = Query(default=None, gt=0),
    min_rating: float | None = Query(default=None, ge=0, le=5),
    min_spice: int | None = Query(default=None, ge=0, le=5),
    max_spice: int | None = Query(default=None, ge=0, le=5),
    max_eta: int | None = Query(default=None, gt=0),
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    return catalog.search_restaurants(
        session, user, query, cuisine, veg_only, max_price,
        min_rating, min_spice, max_spice, max_eta,
    )


@router.get("/restaurants/{restaurant_id}/menu")
def menu(
    restaurant_id: str,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    return catalog.get_menu(session, user, restaurant_id)