"""Safety rules, tested without a database or an AI. Run: python -m pytest apps/api/tests"""
import os

# Dummy settings, so the tests never touch the real database or Gemini
os.environ["DATABASE_URL"] = "postgresql://test:test@localhost/test"
os.environ["GEMINI_API_KEY"] = "test"
os.environ["JWT_SECRET"] = "test-secret-that-is-at-least-32-characters"

import pytest

from apps.api.app.agent import Chat, place_order_problem
from apps.api.app.models import Dish, Restaurant, User
from apps.api.app.rules import dish_problem, restaurant_problem, travel_minutes
from apps.api.app.security import create_token, read_token


def user(diet="nonveg", allergens=()):
    return User(diet=diet, allergens=list(allergens), city="Pune", lat=18.52, lng=73.85)


def dish(veg_type="veg", jain=False, allergens=()):
    return Dish(name="Test dish", veg_type=veg_type, jain_friendly=jain, allergens=list(allergens))


def restaurant(is_open=True, city="Pune", lat=18.52):
    return Restaurant(name="Test place", is_open=is_open, city=city, lat=lat, lng=73.85)


@pytest.mark.parametrize("diet, item, allowed", [
    ("veg", dish("veg"), True),
    ("veg", dish("egg"), False),
    ("veg", dish("nonveg"), False),
    ("jain", dish("veg", jain=True), True),
    ("jain", dish("veg", jain=False), False),
    ("eggetarian", dish("egg"), True),
    ("eggetarian", dish("nonveg"), False),
    ("nonveg", dish("nonveg"), True),
])
def test_diet(diet, item, allowed):
    assert (dish_problem(user(diet), item) is None) == allowed


def test_allergens_are_blocked():
    assert "peanut" in dish_problem(user(allergens=["peanut"]), dish(allergens=["peanut", "soy"]))
    assert dish_problem(user(allergens=["dairy"]), dish(allergens=["peanut"])) is None


def test_egg_dish_is_blocked_even_if_the_allergen_list_is_missing_egg():
    assert dish_problem(user(allergens=["egg"]), dish("egg")) is not None


def test_closed_or_faraway_restaurants_are_blocked():
    assert restaurant_problem(user(), restaurant()) is None
    assert "closed" in restaurant_problem(user(), restaurant(is_open=False))
    assert restaurant_problem(user(), restaurant(city="Delhi")) is not None


def test_travel_time_grows_with_distance():
    assert travel_minutes(user(), restaurant()) == 0
    assert travel_minutes(user(), restaurant(lat=18.56)) > travel_minutes(user(), restaurant(lat=18.54))


def test_order_needs_a_reply_after_the_preview():
    chat = Chat(turn=1, previewed={"abc": 1})
    assert place_order_problem(chat, {"confirmation_id": "abc"}) is not None  # same message
    chat.turn = 2
    assert place_order_problem(chat, {"confirmation_id": "abc"}) is None
    assert place_order_problem(chat, {"confirmation_id": "made-up"}) is not None


def test_big_order_needs_two_replies():
    chat = Chat(turn=2, previewed={"abc": 1})
    args = {"confirmation_id": "abc", "confirm_big_order": True}
    assert place_order_problem(chat, args) is not None
    chat.turn = 3
    assert place_order_problem(chat, args) is None


def test_tampered_token_is_rejected():
    token = create_token("user-1")
    assert read_token(token) == "user-1"
    assert read_token(token[:-5] + "aaaaa") is None
