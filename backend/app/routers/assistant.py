from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import client_key, rate_limiter
from ..schemas import AssistantRequest
from ..services.assistant import assistant_reply

router = APIRouter(prefix="/api/assistant", tags=["assistant"])


@router.post("/chat")
async def chat(payload: AssistantRequest, request: Request, db: Session = Depends(get_db)):
    if not rate_limiter.check(client_key(request, "assistant"), 30, 60):
        raise HTTPException(status_code=429, detail="Too many assistant messages. Please wait a moment.")
    return await assistant_reply(db, payload.message, payload.language, payload.context)
