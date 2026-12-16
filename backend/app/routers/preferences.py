from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import FavouriteLocation, User, UserPreference
from ..schemas import FavouriteCreate, PreferencesUpdate
from ..serializers import serialize_prefs

router = APIRouter(prefix="/api", tags=["preferences"])


def _get_prefs(db: Session, user: User) -> UserPreference:
    prefs = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
    if not prefs:
        prefs = UserPreference(user_id=user.id)
        db.add(prefs)
        db.commit()
        db.refresh(prefs)
    return prefs


@router.get("/preferences")
def get_preferences(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return serialize_prefs(_get_prefs(db, user))


@router.put("/preferences")
def update_preferences(payload: PreferencesUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    prefs = _get_prefs(db, user)
    data = payload.model_dump(exclude_unset=True)
    if "preferred_modes" in data and data["preferred_modes"] is not None:
        modes = data.pop("preferred_modes")
        prefs.preferred_modes = json.dumps(modes)
    for key, value in data.items():
        if value is not None:
            setattr(prefs, key, value)
    db.commit()
    db.refresh(prefs)
    return serialize_prefs(prefs)


@router.get("/favourites")
def list_favourites(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(FavouriteLocation).filter(FavouriteLocation.user_id == user.id).order_by(FavouriteLocation.id.desc()).all()
    return {"items": [{"id": r.id, "name": r.name, "lat": r.lat, "lon": r.lon} for r in rows]}


@router.post("/favourites", status_code=201)
def add_favourite(payload: FavouriteCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    count = db.query(FavouriteLocation).filter(FavouriteLocation.user_id == user.id).count()
    if count >= 50:
        raise HTTPException(status_code=400, detail="Favourite location limit reached (50)")
    existing = db.query(FavouriteLocation).filter(
        FavouriteLocation.user_id == user.id,
        FavouriteLocation.name == payload.name,
    ).first()
    if existing:
        return {"id": existing.id, "name": existing.name, "lat": existing.lat, "lon": existing.lon}
    fav = FavouriteLocation(user_id=user.id, name=payload.name.strip(), lat=payload.lat, lon=payload.lon)
    db.add(fav)
    db.commit()
    db.refresh(fav)
    return {"id": fav.id, "name": fav.name, "lat": fav.lat, "lon": fav.lon}


@router.delete("/favourites/{fav_id}")
def delete_favourite(fav_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    fav = db.query(FavouriteLocation).filter(FavouriteLocation.id == fav_id, FavouriteLocation.user_id == user.id).first()
    if not fav:
        raise HTTPException(status_code=404, detail="Favourite not found")
    db.delete(fav)
    db.commit()
    return {"ok": True}
