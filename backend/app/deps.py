from __future__ import annotations

from typing import Optional

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from .database import get_db
from .models import User
from .security import decode_access_token


def _extract_user(request: Request, db: Session) -> Optional[User]:
    auth = request.headers.get("Authorization", "")
    token = None
    if auth.lower().startswith("bearer "):
        token = auth[7:].strip()
    if not token:
        return None
    payload = decode_access_token(token)
    if not payload or not payload.get("sub"):
        return None
    try:
        uid = int(payload["sub"])
    except (TypeError, ValueError):
        return None
    return db.query(User).filter(User.id == uid).first()


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    user = _extract_user(request, db)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    return user


def get_optional_user(request: Request, db: Session = Depends(get_db)) -> Optional[User]:
    return _extract_user(request, db)


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user


class RateLimiter:
    """Small in-memory rate limiter (per process) for sensitive endpoints."""

    def __init__(self):
        self._hits: dict[str, list[float]] = {}

    def check(self, key: str, limit: int, window_seconds: int) -> bool:
        import time
        now = time.time()
        cutoff = now - window_seconds
        arr = [t for t in self._hits.get(key, []) if t > cutoff]
        if len(arr) >= limit:
            self._hits[key] = arr
            return False
        arr.append(now)
        self._hits[key] = arr
        return True


rate_limiter = RateLimiter()


def client_key(request: Request, scope: str) -> str:
    ip = request.client.host if request.client else "unknown"
    return f"{scope}:{ip}"
