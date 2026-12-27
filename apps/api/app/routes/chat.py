import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, Field

from apps.api.app.agent import chats, run_turn
from apps.api.app.models import User
from apps.api.app.security import bearer, get_current_user

router = APIRouter()


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=1000)


@router.post("/chat")
async def chat(
    body: ChatIn,
    user: User = Depends(get_current_user),
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
):
    async def stream():
        # Server-sent events: each one is a "data: ..." line and a blank line
        async for event in run_turn(user, credentials.credentials, body.message):
            yield f"data: {json.dumps(event)}\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream")


@router.delete("/chat", status_code=204)
async def new_chat(user: User = Depends(get_current_user)):
    chats.pop(user.id, None)
