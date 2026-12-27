from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlmodel import Session

from apps.api.app import orders
from apps.api.app.db import get_session
from apps.api.app.models import User
from apps.api.app.security import get_current_user

router = APIRouter(prefix="/orders")


class PlaceOrder(BaseModel):
    confirmation_id: str
    confirm_big_order: bool = False


@router.post("/preview")
def preview(user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    return orders.preview_order(session, user)


@router.post("", status_code=201)
def place(body: PlaceOrder, user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    return orders.place_order(session, user, body.confirmation_id, body.confirm_big_order)


@router.get("/{order_id}")
def track(order_id: str, user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    return orders.track_order(session, user, order_id)


@router.post("/{order_id}/cancel")
def cancel(order_id: str, user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    return orders.cancel_order(session, user, order_id)