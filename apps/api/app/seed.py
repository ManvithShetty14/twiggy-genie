import json
from pathlib import Path

from sqlmodel import Session, func, select

from apps.api.app.db import engine
from apps.api.app.models import Dish, Restaurant

DATA = Path(__file__).resolve().parents[3] / "data" / "twiggy_genie_v1"


def load(filename: str) -> list[dict]:
    return json.loads((DATA / filename).read_text(encoding="utf-8"))


def upsert(session: Session, model, rows: list[dict]) -> None:
    existing = {row.id: row for row in session.exec(select(model)).all()}
    for data in rows:
        if data["id"] in existing:
            existing[data["id"]].sqlmodel_update(data)
        else:
            session.add(model(**data))
    session.flush()


with Session(engine) as session:
    upsert(session, Restaurant, load("restaurants.json"))
    upsert(session, Dish, load("dishes.json"))
    session.commit()
    print("restaurants:", session.exec(select(func.count()).select_from(Restaurant)).one())
    print("dishes:", session.exec(select(func.count()).select_from(Dish)).one())