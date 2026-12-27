from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlmodel import Session, select

from apps.api.app.cart import cart_rows, get_cart, view_cart
from apps.api.app.models import Dish, Order, OrderItem, Quote, Restaurant, User
from apps.api.app.rules import dish_problem, restaurant_problem

QUOTE_MINUTES = 10
BIG_ORDER = 2000
DEMO_SPEED = 10  # the simulator runs 10x faster than real life
# How much of the ETA must pass before each status starts
STAGES = [
    (1.0, "DELIVERED"),
    (0.6, "OUT_FOR_DELIVERY"),
    (0.15, "PREPARING"),
    (0.05, "ACCEPTED"),
]


def check_cart(session: Session, user: User) -> dict:
    """The cart, after checking again that every dish is still allowed."""
    cart = view_cart(session, user)
    if not cart["items"]:
        raise HTTPException(422, "Your cart is empty")
    restaurant = session.get(Restaurant, cart["restaurant"]["id"])
    problem = restaurant_problem(user, restaurant)
    for item in cart["items"]:
        problem = problem or dish_problem(user, session.get(Dish, item["dish_id"]))
    if problem:
        raise HTTPException(422, problem)
    return cart


def preview_order(session: Session, user: User) -> dict:
    cart = check_cart(session, user)
    quote = Quote(
        user_id=user.id,
        items=cart["items"],
        total=cart["total"],
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=QUOTE_MINUTES),
    )
    session.add(quote)
    session.commit()
    return {
        "confirmation_id": quote.id,
        "expires_at": quote.expires_at,
        **cart,
        "address": user.address,
        "over_budget": user.budget is not None and cart["total"] > user.budget,
        "needs_big_order_confirmation": cart["total"] > BIG_ORDER,
    }


def place_order(
    session: Session, user: User, confirmation_id: str, confirm_big_order: bool = False
) -> dict:
    # with_for_update locks the row, so two requests can't use one quote
    quote = session.exec(
        select(Quote)
        .where(Quote.id == confirmation_id, Quote.user_id == user.id)
        .with_for_update()
    ).first()
    if quote is None:
        raise HTTPException(404, "Invalid confirmation id. Preview the order first")
    if quote.used:
        raise HTTPException(409, "This confirmation id was already used")
    if quote.expires_at < datetime.now(timezone.utc):
        raise HTTPException(409, "This confirmation id has expired. Preview again")
    cart = check_cart(session, user)
    if cart["items"] != quote.items:
        raise HTTPException(409, "Your cart changed after the preview. Preview again")
    if quote.total > BIG_ORDER and not confirm_big_order:
        raise HTTPException(
            409, f"The total is ₹{quote.total}, above ₹{BIG_ORDER}. Ask the user to confirm again"
        )

    order = Order(
        user_id=user.id,
        restaurant_id=cart["restaurant"]["id"],
        quote_id=quote.id,
        address=user.address,
        total=quote.total,
        eta_minutes=cart["eta_minutes"],
    )
    session.add(order)
    session.flush()  # saves the order first, because its items point to it
    for item in quote.items:
        session.add(OrderItem(
            order_id=order.id,
            dish_id=item["dish_id"],
            name=item["name"],
            price=item["price"],
            quantity=item["quantity"],
        ))
    quote.used = True
    session.add(quote)
    for cart_item, _ in cart_rows(session, get_cart(session, user)):
        session.delete(cart_item)
    session.commit()  # everything above is saved together, or not at all
    return track_order(session, user, order.id)


def order_status(order: Order) -> str:
    if order.cancelled_at:
        return "CANCELLED"
    seconds = (datetime.now(timezone.utc) - order.placed_at).total_seconds()
    progress = seconds * DEMO_SPEED / (order.eta_minutes * 60)
    return next((name for start, name in STAGES if progress >= start), "PLACED")


def find_order(session: Session, user: User, order_id: str) -> Order:
    order = session.exec(
        select(Order).where(Order.id == order_id, Order.user_id == user.id)
    ).first()
    if order is None:
        raise HTTPException(404, "Order not found")
    return order


def track_order(session: Session, user: User, order_id: str) -> dict:
    order = find_order(session, user, order_id)
    items = session.exec(select(OrderItem).where(OrderItem.order_id == order.id)).all()
    return {
        "order_id": order.id,
        "status": order_status(order),
        "restaurant": session.get(Restaurant, order.restaurant_id).name,
        "items": [i.model_dump(include={"dish_id", "name", "price", "quantity"}) for i in items],
        "total": order.total,
        "address": order.address,
        "eta_minutes": order.eta_minutes,
        "placed_at": order.placed_at,
    }


def cancel_order(session: Session, user: User, order_id: str) -> dict:
    order = find_order(session, user, order_id)
    status = order_status(order)
    if status not in ("PLACED", "ACCEPTED", "PREPARING"):
        raise HTTPException(409, f"Can't cancel, the order is {status}")
    order.cancelled_at = datetime.now(timezone.utc)
    session.add(order)
    session.commit()
    return track_order(session, user, order_id)


def past_orders(session: Session, user: User) -> list[dict]:
    """The user's 5 most ordered dishes, checked against today's rules."""
    rows = session.exec(
        select(OrderItem, Order)
        .join(Order, Order.id == OrderItem.order_id)
        .where(Order.user_id == user.id, Order.cancelled_at.is_(None))
        .order_by(Order.placed_at.desc())
    ).all()
    usual: dict[str, dict] = {}
    for item, order in rows:  # newest first, so the first time we see a dish is its latest order
        entry = usual.setdefault(item.dish_id, {
            "dish_id": item.dish_id, "times_ordered": 0, "last_ordered": order.placed_at,
        })
        entry["times_ordered"] += 1
    top = sorted(usual.values(), key=lambda e: -e["times_ordered"])[:5]
    for entry in top:
        dish = session.get(Dish, entry["dish_id"])
        restaurant = session.get(Restaurant, dish.restaurant_id)
        # The profile or restaurant may have changed since the last order
        problem = restaurant_problem(user, restaurant) or dish_problem(user, dish)
        entry.update(
            name=dish.name, restaurant=restaurant.name, price=dish.price,
            can_order=problem is None, reason=problem,
        )
    return top
