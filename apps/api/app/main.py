from fastapi import Depends, FastAPI
from sqlmodel import Session, text

from apps.api.app.db import get_session
from apps.api.app.routes import auth, cart, catalog
from apps.api.app.routes import auth, cart, catalog, orders


app = FastAPI(title="Twiggy Commerce API")

app.include_router(auth.router)
app.include_router(catalog.router)
app.include_router(cart.router)
app.include_router(orders.router)

@app.get("/health")
def health(session: Session = Depends(get_session)):
    session.exec(text("SELECT 1"))
    return {"status": "ok"}