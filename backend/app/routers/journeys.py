from __future__ import annotations

import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import client_key, get_current_user, get_optional_user, rate_limiter
from ..models import JourneySearch, SavedJourney, User
from ..schemas import JourneyPlanRequest, JourneyRecoverRequest, SavedJourneyCreate
from ..serializers import iso, notify
from ..services.network import get_network
from ..services.routing import plan_journey, route_disruptions

router = APIRouter(prefix="/api/journeys", tags=["journeys"])
saved_router = APIRouter(prefix="/api/saved-journeys", tags=["saved journeys"])
history_router = APIRouter(prefix="/api/history", tags=["history"])


@router.post("/plan")
def plan_journey_endpoint(
    payload: JourneyPlanRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    if not rate_limiter.check(client_key(request, "plan"), 120, 60):
        raise HTTPException(status_code=429, detail="Too many journey searches. Please wait a moment.")
    net = get_network(db)
    prefs = dict(payload.preferences or {})
    if payload.arrive_by:
        prefs["arrive_by"] = payload.arrive_by
    result = plan_journey(net, payload.source.model_dump(), payload.destination.model_dump(), payload.depart_at, prefs)

    search = JourneySearch(
        user_id=user.id if user else None,
        source_name=payload.source.name, source_lat=payload.source.lat, source_lon=payload.source.lon,
        dest_name=payload.destination.name, dest_lat=payload.destination.lat, dest_lon=payload.destination.lon,
        depart_at=payload.depart_at,
        preferences_json=json.dumps(result["query"]["preferences"]),
        result_count=len(result.get("routes", [])),
    )
    db.add(search)
    db.commit()
    db.refresh(search)
    result["search_id"] = search.id
    return result


@router.post("/recover")
def recover_journey(
    payload: JourneyRecoverRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    route = payload.route or {}
    src = route.get("source") or {}
    dst = route.get("destination") or {}
    if not all(isinstance(p, dict) and "lat" in p and "lon" in p for p in (src, dst)):
        raise HTTPException(status_code=400, detail="Route must include source and destination coordinates")
    disruptions = route_disruptions(db, route)
    net = get_network(db)
    result = plan_journey(net, src, dst, payload.depart_at, payload.preferences)
    alternatives = result.get("routes", [])
    same = [r for r in alternatives if r.get("signature") == route.get("signature")]
    others = [r for r in alternatives if r.get("signature") != route.get("signature")]
    ordered = others[:5] if others else same[:5]
    return {
        "disruptions": disruptions,
        "alternatives": ordered,
        "message": result.get("message"),
        "verified_live": False,
        "note": (
            "No live disruption feed is connected. Alerts shown here come from demo sample data "
            "or community reports verified by a moderator. Recalculated routes use the same demo dataset."
        ),
    }


@router.get("/{search_id}")
def get_search(search_id: int, user: Optional[User] = Depends(get_optional_user), db: Session = Depends(get_db)):
    q = db.query(JourneySearch).filter(JourneySearch.id == search_id).first()
    if not q or (q.user_id is not None and (not user or q.user_id != user.id)):
        raise HTTPException(status_code=404, detail="Search not found")
    return {
        "id": q.id, "source_name": q.source_name, "dest_name": q.dest_name,
        "depart_at": q.depart_at, "result_count": q.result_count, "created_at": iso(q.created_at),
    }


@history_router.get("")
def get_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(JourneySearch).filter(JourneySearch.user_id == user.id).order_by(JourneySearch.id.desc()).limit(25).all()
    return {"items": [{
        "id": r.id,
        "source": {"name": r.source_name, "lat": r.source_lat, "lon": r.source_lon},
        "destination": {"name": r.dest_name, "lat": r.dest_lat, "lon": r.dest_lon},
        "depart_at": r.depart_at, "result_count": r.result_count, "created_at": iso(r.created_at),
    } for r in rows]}


@history_router.delete("")
def clear_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(JourneySearch).filter(JourneySearch.user_id == user.id).delete()
    db.commit()
    return {"ok": True}


@saved_router.get("")
def list_saved(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(SavedJourney).filter(SavedJourney.user_id == user.id).order_by(SavedJourney.id.desc()).all()
    items = []
    for r in rows:
        try:
            route = json.loads(r.route_json or "{}")
        except ValueError:
            route = {}
        items.append({
            "id": r.id, "name": r.name,
            "source": {"name": r.source_name, "lat": r.source_lat, "lon": r.source_lon},
            "destination": {"name": r.dest_name, "lat": r.dest_lat, "lon": r.dest_lon},
            "route": route, "created_at": iso(r.created_at),
        })
    return {"items": items}


@saved_router.post("", status_code=201)
def save_journey(payload: SavedJourneyCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    count = db.query(SavedJourney).filter(SavedJourney.user_id == user.id).count()
    if count >= 100:
        raise HTTPException(status_code=400, detail="Saved journey limit reached (100)")
    name = (payload.name or f"{payload.source.name} → {payload.destination.name}").strip()[:200]
    row = SavedJourney(
        user_id=user.id, name=name,
        source_name=payload.source.name, source_lat=payload.source.lat, source_lon=payload.source.lon,
        dest_name=payload.destination.name, dest_lat=payload.destination.lat, dest_lon=payload.destination.lon,
        route_json=json.dumps(payload.route),
    )
    db.add(row)
    notify(db, user.id, "Journey saved", f"{name} was saved to your journeys.")
    db.commit()
    db.refresh(row)
    return {
        "id": row.id, "name": row.name,
        "source": payload.source.model_dump(), "destination": payload.destination.model_dump(),
        "route": payload.route, "created_at": iso(row.created_at),
    }


@saved_router.delete("/{saved_id}")
def delete_saved(saved_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.query(SavedJourney).filter(SavedJourney.id == saved_id, SavedJourney.user_id == user.id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Saved journey not found")
    db.delete(row)
    db.commit()
    return {"ok": True}
