from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlmodel import Session

from apps.api.app import cart
from apps.api.app.db import get_session
from apps.api.app.models import User
from apps.api.app.security import get_current_user

router = APIRouter(prefix="/cart")


class AddItem(BaseModel):
    dish_id: str
    quantity: int = 1


class SetQuantity(BaseModel):
    quantity: int


@router.get("")
def view(user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    return cart.view_cart(session, user)


@router.post("/items")
def add(body: AddItem, user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    return cart.add_to_cart(session, user, body.dish_id, body.quantity)


@router.patch("/items/{dish_id}")
def change(dish_id: str, body: SetQuantity, user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    return cart.set_quantity(session, user, dish_id, body.quantity)


@router.delete("/items/{dish_id}")
def remove(dish_id: str, user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    return cart.set_quantity(session, user, dish_id, 0)