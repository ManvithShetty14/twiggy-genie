from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from apps.api.app.db import get_session
from apps.api.app.models import User
from apps.api.app.schemas import LoginIn, Profile, ProfileUpdate, SignupIn, TokenOut, UserOut
from apps.api.app.security import check_password, create_token, get_current_user, hash_password

router = APIRouter()

# Used until the user saves a real address
CITY_CENTRES = {
    "Bengaluru": (12.9716, 77.5946),
    "Mumbai": (19.0760, 72.8777),
    "Delhi": (28.6139, 77.2090),
    "Hyderabad": (17.3850, 78.4867),
    "Chennai": (13.0827, 80.2707),
    "Pune": (18.5204, 73.8567),
}


def default_location(city: str) -> dict:
    lat, lng = CITY_CENTRES[city]
    return {"address": f"City Centre, {city}", "lat": lat, "lng": lng}


def create_user(session: Session, email: str, password: str, profile: Profile) -> User:
    user = User(
        email=email,
        password_hash=hash_password(password),
        diet=profile.diet,
        allergens=profile.allergens,
        budget=profile.budget,
        city=profile.city,
        **default_location(profile.city),
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@router.post("/auth/signup", response_model=TokenOut, status_code=201)
def signup(body: SignupIn, session: Session = Depends(get_session)):
    email = body.email.lower()
    if session.exec(select(User).where(User.email == email)).first():
        raise HTTPException(409, "Email is already registered")
    user = create_user(session, email, body.password, body)
    return {"token": create_token(user.id)}


@router.post("/auth/login", response_model=TokenOut)
def login(body: LoginIn, session: Session = Depends(get_session)):
    user = session.exec(select(User).where(User.email == body.email.lower())).first()
    if user is None or not check_password(body.password, user.password_hash):
        raise HTTPException(401, "Wrong email or password")
    return {"token": create_token(user.id)}


@router.get("/me", response_model=UserOut)
def read_me(user: User = Depends(get_current_user)):
    return user


@router.patch("/me", response_model=UserOut)
def update_me(
    body: ProfileUpdate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    changes = body.model_dump(exclude_none=True)
    if "city" in changes and changes["city"] != user.city:
        # The old address is in another city, so start from the new city's default
        changes = {**default_location(changes["city"]), **changes}
    user.sqlmodel_update(changes)
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@router.post("/api/eval/token", response_model=TokenOut)
def eval_token(body: Profile, session: Session = Depends(get_session)):
    """Creates a fresh test user for the graders."""
    user = create_user(session, f"eval-{uuid4()}@example.com", str(uuid4()), body)
    return {"token": create_token(user.id)}