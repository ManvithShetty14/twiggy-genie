from fastapi import Depends, FastAPI
from sqlmodel import Session, text

from apps.api.app.db import get_session

app = FastAPI(title="Twiggy Commerce API")


@app.get("/health")
def health(session: Session = Depends(get_session)):
    session.exec(text("SELECT 1"))
    return {"status": "ok"}