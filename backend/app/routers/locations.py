from __future__ import annotations

from collections import Counter

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import client_key, rate_limiter
from ..models import JourneySearch, Stop
from ..services.geocoding import reverse_location, search_locations

router = APIRouter(prefix="/api/locations", tags=["locations"])

DEFAULT_POPULAR = ["Bengaluru", "Mysuru", "Mangaluru", "Hubballi", "Belagavi", "Shivamogga", "Tumakuru", "Udupi"]


@router.get("/search")
async def location_search(
    request: Request,
    q: str = Query(min_length=1, max_length=100),
    limit: int = Query(8, ge=1, le=15),
    db: Session = Depends(get_db),
):
    if not rate_limiter.check(client_key(request, "location-search"), 60, 60):
        raise HTTPException(status_code=429, detail="Too many location searches. Please wait a moment.")
    return await search_locations(db, q, limit)


@router.get("/reverse")
async def location_reverse(
    request: Request,
    lat: float = Query(ge=6.0, le=38.0),
    lon: float = Query(ge=68.0, le=98.0),
    db: Session = Depends(get_db),
):
    if not rate_limiter.check(client_key(request, "location-reverse"), 20, 60):
        raise HTTPException(status_code=429, detail="Too many location requests. Please wait a moment.")
    return await reverse_location(db, lat, lon)


@router.get("/popular")
def popular_locations(db: Session = Depends(get_db)):
    rows = db.query(JourneySearch).order_by(JourneySearch.id.desc()).limit(3000).all()
    counter = Counter()
    sample = {}
    for r in rows:
        for name, lat, lon in ((r.source_name, r.source_lat, r.source_lon), (r.dest_name, r.dest_lat, r.dest_lon)):
            key = name.strip()
            if not key:
                continue
            counter[key] += 1
            sample.setdefault(key, {"name": key, "lat": lat, "lon": lon})
    popular = [sample[k] for k, _ in counter.most_common(8)]
    if len(popular) < 4:
        for name in DEFAULT_POPULAR:
            if len(popular) >= 8:
                break
            if any(p["name"].lower() == name.lower() for p in popular):
                continue
            s = db.query(Stop).filter(Stop.id == "town-" + name.lower()).first()
            if s:
                popular.append({"name": s.name, "lat": s.lat, "lon": s.lon})
    return {"items": popular}
