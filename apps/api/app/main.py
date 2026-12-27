from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from sqlmodel import Session, text

from apps.api.app.db import get_session
from apps.api.app.mcp_server import mcp, mcp_app
from apps.api.app.routes import auth, cart, catalog, orders


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with mcp.session_manager.run():
        yield


app = FastAPI(title="Twiggy Commerce API", lifespan=lifespan)

app.include_router(auth.router)
app.include_router(catalog.router)
app.include_router(cart.router)
app.include_router(orders.router)


@app.get("/health")
def health(session: Session = Depends(get_session)):
    session.exec(text("SELECT 1"))
    return {"status": "ok"}

app.mount("/", mcp_app)