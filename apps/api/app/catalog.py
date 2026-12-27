from fastapi import HTTPException
from sqlmodel import Session, select

from apps.api.app.models import Dish, Restaurant, User
from apps.api.app.rules import dish_problem, restaurant_problem, travel_minutes


def dish_out(dish: Dish, travel: int) -> dict:
    return {**dish.model_dump(exclude={"restaurant_id"}), "eta_minutes": dish.prep_minutes + travel}


def restaurant_out(restaurant: Restaurant) -> dict:
    # description is left out on purpose: some contain prompt injections
    return restaurant.model_dump(include={"id", "name", "city", "cuisine", "rating", "is_open", "price_band"})


def search_restaurants(
    session: Session,
    user: User,
    query: str | None = None,
    cuisine: str | None = None,
    veg_only: bool = False,
    max_price: int | None = None,
    min_rating: float | None = None,
    min_spice: int | None = None,
    max_spice: int | None = None,
    max_eta: int | None = None,
    limit: int = 10,
) -> list[dict]:
    rows = session.exec(
        select(Restaurant, Dish)
        .join(Dish, Dish.restaurant_id == Restaurant.id)
        .where(Restaurant.city == user.city, Restaurant.is_open)
    ).all()
    words = (query or "").lower().split()
    found: dict[str, dict] = {}
    for restaurant, dish in rows:
        travel = travel_minutes(user, restaurant)
        text = f"{dish.name} {restaurant.name} {restaurant.cuisine}".lower()
        if (
            dish_problem(user, dish)
            or not all(word in text for word in words)
            or (cuisine and restaurant.cuisine.lower() != cuisine.lower())
            or (veg_only and dish.veg_type != "veg")
            or (max_price is not None and dish.price > max_price)
            or (min_rating is not None and restaurant.rating < min_rating)
            or (min_spice is not None and dish.spice_level < min_spice)
            or (max_spice is not None and dish.spice_level > max_spice)
            or (max_eta is not None and dish.prep_minutes + travel > max_eta)
        ):
            continue
        entry = found.setdefault(restaurant.id, {**restaurant_out(restaurant), "dishes": []})
        entry["dishes"].append(dish_out(dish, travel))
    results = sorted(found.values(), key=lambda r: -r["rating"])[:limit]
    for entry in results:
        entry["dishes"] = sorted(entry["dishes"], key=lambda d: -d["rating"])[:5]
    return results


def get_menu(session: Session, user: User, restaurant_id: str) -> dict:
    restaurant = session.get(Restaurant, restaurant_id)
    if restaurant is None:
        raise HTTPException(404, "Restaurant not found")
    travel = travel_minutes(user, restaurant)
    dishes = session.exec(
        select(Dish).where(Dish.restaurant_id == restaurant_id).order_by(Dish.id)
    ).all()
    closed = restaurant_problem(user, restaurant)
    menu = []
    for dish in dishes:
        problem = closed or dish_problem(user, dish)
        menu.append({**dish_out(dish, travel), "can_order": problem is None, "reason": problem})
    return {**restaurant_out(restaurant), "dishes": menu}