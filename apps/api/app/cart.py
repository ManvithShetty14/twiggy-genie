from fastapi import HTTPException
from sqlmodel import Session, select

from apps.api.app.models import Cart, CartItem, Dish, Restaurant, User
from apps.api.app.rules import dish_problem, restaurant_problem, travel_minutes

MAX_QUANTITY = 20


def get_cart(session: Session, user: User) -> Cart:
    cart = session.exec(select(Cart).where(Cart.user_id == user.id)).first()
    if cart is None:
        cart = Cart(user_id=user.id)
        session.add(cart)
        session.commit()
        session.refresh(cart)
    return cart


def cart_rows(session: Session, cart: Cart) -> list[tuple[CartItem, Dish]]:
    return session.exec(
        select(CartItem, Dish)
        .join(Dish, Dish.id == CartItem.dish_id)
        .where(CartItem.cart_id == cart.id)
        .order_by(Dish.id)
    ).all()


def view_cart(session: Session, user: User) -> dict:
    rows = cart_rows(session, get_cart(session, user))
    if not rows:
        return {"restaurant": None, "items": [], "total": 0, "eta_minutes": None}
    restaurant = session.get(Restaurant, rows[0][1].restaurant_id)
    items = [
        {
            "dish_id": dish.id,
            "name": dish.name,
            "price": dish.price,
            "quantity": item.quantity,
            "subtotal": dish.price * item.quantity,
        }
        for item, dish in rows
    ]
    return {
        "restaurant": {"id": restaurant.id, "name": restaurant.name},
        "items": items,
        "total": sum(item["subtotal"] for item in items),
        "eta_minutes": max(d.prep_minutes for _, d in rows) + travel_minutes(user, restaurant),
    }


def add_to_cart(session: Session, user: User, dish_id: str, quantity: int = 1) -> dict:
    dish = session.get(Dish, dish_id)
    if dish is None:
        raise HTTPException(404, "Dish not found")
    restaurant = session.get(Restaurant, dish.restaurant_id)
    problem = restaurant_problem(user, restaurant) or dish_problem(user, dish)
    if problem:
        raise HTTPException(422, problem)

    cart = get_cart(session, user)
    rows = cart_rows(session, cart)
    if any(d.restaurant_id != dish.restaurant_id for _, d in rows):
        raise HTTPException(409, "Your cart has food from another restaurant. Empty it first")
    item = next((i for i, d in rows if d.id == dish_id), None)
    if item is None:
        item = CartItem(cart_id=cart.id, dish_id=dish_id, quantity=0)
    item.quantity += quantity
    if quantity < 1 or item.quantity > MAX_QUANTITY:
        raise HTTPException(422, f"Quantity must be between 1 and {MAX_QUANTITY}")
    session.add(item)
    session.commit()
    return view_cart(session, user)


def set_quantity(session: Session, user: User, dish_id: str, quantity: int) -> dict:
    """0 removes the dish."""
    if not 0 <= quantity <= MAX_QUANTITY:
        raise HTTPException(422, f"Quantity must be between 0 and {MAX_QUANTITY}")
    rows = cart_rows(session, get_cart(session, user))
    item = next((i for i, d in rows if d.id == dish_id), None)
    if item is None:
        raise HTTPException(404, "That dish is not in your cart")
    if quantity == 0:
        session.delete(item)
    else:
        item.quantity = quantity
        session.add(item)
    session.commit()
    return view_cart(session, user)