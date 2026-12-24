from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import JSON, DateTime, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import ARRAY
from sqlmodel import Field, SQLModel


def now() -> datetime:
    return datetime.now(timezone.utc)


def new_id() -> str:
    return str(uuid4())


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: str = Field(default_factory=new_id, primary_key=True)
    email: str = Field(unique=True, index=True)
    password_hash: str
    diet: str = "nonveg"  # veg, jain, eggetarian or nonveg
    allergens: list[str] = Field(default_factory=list, sa_type=ARRAY(String))
    budget: int | None = None
    city: str
    address: str
    lat: float
    lng: float


class Restaurant(SQLModel, table=True):
    __tablename__ = "restaurants"

    id: str = Field(primary_key=True)  # R001
    name: str
    city: str = Field(index=True)
    cuisine: str = Field(index=True)
    description: str
    lat: float
    lng: float
    rating: float
    open_hours: str
    is_open: bool
    price_band: int


class Dish(SQLModel, table=True):
    __tablename__ = "dishes"

    id: str = Field(primary_key=True)  # D0001
    restaurant_id: str = Field(foreign_key="restaurants.id", index=True)
    name: str
    veg_type: str  # veg, egg or nonveg
    jain_friendly: bool
    spice_level: int
    allergens: list[str] = Field(default_factory=list, sa_type=ARRAY(String))
    price: int
    prep_minutes: int
    rating: float


class Cart(SQLModel, table=True):
    __tablename__ = "carts"

    id: str = Field(default_factory=new_id, primary_key=True)
    user_id: str = Field(foreign_key="users.id", unique=True)


class CartItem(SQLModel, table=True):
    __tablename__ = "cart_items"
    __table_args__ = (UniqueConstraint("cart_id", "dish_id"),)

    id: str = Field(default_factory=new_id, primary_key=True)
    cart_id: str = Field(foreign_key="carts.id", index=True)
    dish_id: str = Field(foreign_key="dishes.id")
    quantity: int


class Quote(SQLModel, table=True):
    __tablename__ = "quotes"

    id: str = Field(default_factory=new_id, primary_key=True)
    user_id: str = Field(foreign_key="users.id", index=True)
    items: list[dict] = Field(sa_type=JSON)  # copy of the cart
    total: int
    expires_at: datetime = Field(sa_type=DateTime(timezone=True))
    used: bool = False


class Order(SQLModel, table=True):
    __tablename__ = "orders"

    id: str = Field(default_factory=new_id, primary_key=True)
    user_id: str = Field(foreign_key="users.id", index=True)
    restaurant_id: str = Field(foreign_key="restaurants.id")
    quote_id: str = Field(foreign_key="quotes.id", unique=True)
    address: str
    total: int
    eta_minutes: int
    placed_at: datetime = Field(default_factory=now, sa_type=DateTime(timezone=True))
    cancelled_at: datetime | None = Field(default=None, sa_type=DateTime(timezone=True))


class OrderItem(SQLModel, table=True):
    __tablename__ = "order_items"

    id: str = Field(default_factory=new_id, primary_key=True)
    order_id: str = Field(foreign_key="orders.id", index=True)
    dish_id: str = Field(foreign_key="dishes.id")
    name: str
    price: int  # price when ordered
    quantity: int