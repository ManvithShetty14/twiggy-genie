from math import asin, cos, radians, sin, sqrt

from apps.api.app.models import Dish, Restaurant, User

ROAD_FACTOR = 1.3
SPEED_KMPH = 20


def travel_minutes(user: User, restaurant: Restaurant) -> int:
    lat1, lng1, lat2, lng2 = map(
        radians, (user.lat, user.lng, restaurant.lat, restaurant.lng)
    )
    a = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lng2 - lng1) / 2) ** 2
    km = 2 * 6371 * asin(sqrt(a)) * ROAD_FACTOR
    return round(km / SPEED_KMPH * 60)


def dish_problem(user: User, dish: Dish) -> str | None:
    """Why this user can't have this dish, or None if it's safe."""
    unsafe = set(user.allergens) & set(dish.allergens)
    if "egg" in user.allergens and dish.veg_type == "egg":
        unsafe.add("egg")
    if unsafe:
        return f"{dish.name} contains {', '.join(sorted(unsafe))}, which you are allergic to"
    allowed = {
        "veg": dish.veg_type == "veg",
        "jain": dish.veg_type == "veg" and dish.jain_friendly,
        "eggetarian": dish.veg_type in ("veg", "egg"),
        "nonveg": True,
    }
    if not allowed.get(user.diet, False):
        return f"{dish.name} does not fit your {user.diet} diet"
    return None


def restaurant_problem(user: User, restaurant: Restaurant) -> str | None:
    if not restaurant.is_open:
        return f"{restaurant.name} is closed"
    if restaurant.city != user.city:
        return f"{restaurant.name} does not deliver to {user.city}"
    return None