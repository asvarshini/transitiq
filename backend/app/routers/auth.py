from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import client_key, get_current_user, rate_limiter
from ..models import User, UserPreference
from ..schemas import LoginRequest, RegisterRequest, UpdateProfileRequest
from ..security import create_access_token, hash_password, verify_password
from ..serializers import notify, serialize_prefs, serialize_user

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", status_code=201)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    if not rate_limiter.check(client_key(request, "register"), 10, 600):
        raise HTTPException(status_code=429, detail="Too many registration attempts. Try again later.")
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    user = User(email=payload.email, name=payload.name, password_hash=hash_password(payload.password), role="user")
    db.add(user)
    db.flush()
    prefs = UserPreference(user_id=user.id)
    db.add(prefs)
    notify(db, user.id, "Welcome to TRANSITIQ",
           "Your account is ready. Open the journey planner to plan a trip across Karnataka.")
    db.commit()
    db.refresh(user)
    return {
        "access_token": create_access_token(user.id, user.role),
        "token_type": "bearer",
        "user": {**serialize_user(user), "preferences": serialize_prefs(prefs)},
    }


@router.post("/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    if not rate_limiter.check(client_key(request, "login"), 20, 600):
        raise HTTPException(status_code=429, detail="Too many login attempts. Try again later.")
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    prefs = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
    if not prefs:
        prefs = UserPreference(user_id=user.id)
        db.add(prefs)
        db.commit()
    return {
        "access_token": create_access_token(user.id, user.role),
        "token_type": "bearer",
        "user": {**serialize_user(user), "preferences": serialize_prefs(prefs)},
    }


@router.get("/me")
def me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    prefs = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
    if not prefs:
        prefs = UserPreference(user_id=user.id)
        db.add(prefs)
        db.commit()
    return {"user": {**serialize_user(user), "preferences": serialize_prefs(prefs)}}


@router.put("/me")
def update_profile(payload: UpdateProfileRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user.name = " ".join(payload.name.split())
    db.commit()
    db.refresh(user)
    return {"user": serialize_user(user)}
