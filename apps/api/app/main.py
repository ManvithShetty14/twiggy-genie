from fastapi import Depends, FastAPI
from sqlmodel import Session, text

from apps.api.app.db import get_session
from apps.api.app.routes import auth

app = FastAPI(title="Twiggy Commerce API")

app.include_router(auth.router)

@app.get("/health")
def health(session: Session = Depends(get_session)):
    session.exec(text("SELECT 1"))
    return {"status": "ok"}