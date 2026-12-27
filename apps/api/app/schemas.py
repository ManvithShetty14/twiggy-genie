from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, EmailStr, Field

Diet = Literal["veg", "jain", "eggetarian", "nonveg"]
Allergen = Literal["dairy", "egg", "gluten", "peanut", "shellfish", "soy", "tree_nut"]
City = Literal["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"]


def fits_bcrypt(password: str) -> str:
    if len(password.encode()) > 72:
        raise ValueError("Password is too long")
    return password


Password = Annotated[str, Field(min_length=8), AfterValidator(fits_bcrypt)]


class Profile(BaseModel):
    diet: Diet = "nonveg"
    allergens: list[Allergen] = []
    budget: int | None = Field(default=None, gt=0)
    city: City


class LoginIn(BaseModel):
    email: EmailStr
    password: Password


class SignupIn(LoginIn, Profile):
    pass


class ProfileUpdate(BaseModel):
    diet: Diet | None = None
    allergens: list[Allergen] | None = None
    budget: int | None = Field(default=None, gt=0)
    city: City | None = None
    address: str | None = Field(default=None, min_length=5)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)


class UserOut(Profile):
    id: str
    email: str
    address: str
    lat: float
    lng: float


class TokenOut(BaseModel):
    token: str