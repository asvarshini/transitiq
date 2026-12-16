from __future__ import annotations

import asyncio
import json
import logging
import time
from datetime import datetime, timezone

import httpx
from sqlalchemy.orm import Session

from ..config import settings
from ..models import GeocodeCache, Stop

logger = logging.getLogger("transitiq.geocoding")

_last_nominatim = {"t": 0.0}
CACHE_TTL_DAYS = 14


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _aware(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


def local_search(db: Session, q: str, limit: int = 8) -> list[dict]:
    ql = q.strip().lower()
    if not ql:
        return []
    scored = []
    seen_stops = set()
    for s in db.query(Stop).all():
        try:
            aliases = json.loads(s.aliases or "[]")
        except ValueError:
            aliases = []
        names = [s.name, s.city] + aliases
        best = None
        for n in names:
            nl = str(n).lower().strip()
            if not nl:
                continue
            if nl == ql:
                rank = 0
            elif nl.startswith(ql):
                rank = 1
            elif ql in nl:
                rank = 2
            elif len(ql) >= 3 and all(tok in nl for tok in ql.split()):
                rank = 3
            else:
                continue
            if best is None or rank < best:
                best = rank
        if best is None:
            continue
        key = (s.name.lower(), round(s.lat, 2), round(s.lon, 2))
        if key in seen_stops:
            continue
        seen_stops.add(key)
        scored.append((best, len(s.name), s))
    scored.sort(key=lambda x: (x[0], x[1]))
    out = []
    for _, _, s in scored[:limit]:
        out.append({
            "name": s.name,
            "display_name": f"{s.name}, {s.district} district, Karnataka",
            "city": s.city,
            "district": s.district,
            "lat": s.lat,
            "lon": s.lon,
            "source": "local_dataset",
        })
    return out


async def _nominatim_search(q: str, limit: int) -> tuple[list[dict], bool]:
    """Call Nominatim within its usage policy (throttle, UA, cache). Returns (results, ok)."""
    wait = 1.05 - (time.monotonic() - _last_nominatim["t"])
    if wait > 0:
        await asyncio.sleep(wait)
    _last_nominatim["t"] = time.monotonic()
    params = {
        "q": q,
        "format": "jsonv2",
        "addressdetails": 1,
        "limit": limit,
        "countrycodes": "in",
        # Bounding box around Karnataka
        "viewbox": "73.8,11.4,78.8,18.6",
        "bounded": 1,
        "accept-language": "en,kn,hi",
    }
    headers = {"User-Agent": settings.NOMINATIM_USER_AGENT}
    async with httpx.AsyncClient(timeout=4.5) as client:
        resp = await client.get(settings.NOMINATIM_URL.rstrip("/") + "/search", params=params, headers=headers)
        resp.raise_for_status()
        data = resp.json()
    results = []
    for item in data or []:
        display = item.get("display_name", "")
        addr = item.get("address", {}) or {}
        state = str(addr.get("state", ""))
        if "karnataka" not in state.lower() and "karnataka" not in display.lower():
            continue
        name = item.get("name") or display.split(",")[0]
        district = addr.get("state_district") or addr.get("county") or state
        city = addr.get("city") or addr.get("town") or addr.get("village") or addr.get("municipality") or name
        try:
            lat, lon = float(item["lat"]), float(item["lon"])
        except (KeyError, TypeError, ValueError):
            continue
        results.append({
            "name": name,
            "display_name": display,
            "city": city,
            "district": district,
            "lat": lat,
            "lon": lon,
            "source": "nominatim",
        })
    return results, True


async def search_locations(db: Session, q: str, limit: int = 8) -> dict:
    q = (q or "").strip()
    limit = max(1, min(limit, 15))
    local = local_search(db, q, limit)
    if not q or len(q) < 2:
        return {"results": local, "online": settings.GEOCODING_ONLINE, "cached": False, "query": q}

    online_ok = settings.GEOCODING_ONLINE
    cached = False
    remote: list[dict] = []
    if settings.GEOCODING_ONLINE:
        key = f"nom:{q.lower()}:{limit}"
        row = db.query(GeocodeCache).filter(GeocodeCache.query_key == key).first()
        if row and (_now() - _aware(row.created_at)).days < CACHE_TTL_DAYS:
            try:
                remote = json.loads(row.results_json)
                cached = True
            except ValueError:
                remote = []
        if not cached:
            try:
                remote, _ = await _nominatim_search(q, limit)
                db.merge(GeocodeCache(query_key=key, results_json=json.dumps(remote, ensure_ascii=False), created_at=_now()))
                db.commit()
            except Exception as exc:  # network errors must not break search
                logger.warning("Nominatim search failed: %s", exc)
                online_ok = False
                remote = []

    merged = []
    seen_names = set()
    for item in local + remote:
        key = (item["name"].lower().strip(), round(item["lat"], 2), round(item["lon"], 2))
        if key in seen_names:
            continue
        seen_names.add(key)
        merged.append(item)

    ql = q.lower()
    merged.sort(key=lambda r: (0 if r["name"].lower().startswith(ql) else 1 if ql in r["name"].lower() else 2))
    return {"results": merged[:limit], "online": online_ok, "cached": cached, "query": q}


async def reverse_location(db: Session, lat: float, lon: float) -> dict:
    from ..data.karnataka import haversine_km
    nearest = None
    for s in db.query(Stop).all():
        d = haversine_km(lat, lon, s.lat, s.lon)
        if d <= 30 and (nearest is None or d < nearest[0]):
            nearest = (d, s)
    if nearest:
        s = nearest[1]
        return {
            "name": s.name,
            "display_name": f"Near {s.name}, {s.district} district, Karnataka ({nearest[0]:.1f} km away)",
            "city": s.city, "district": s.district, "lat": lat, "lon": lon,
            "source": "local_dataset",
        }
    if settings.GEOCODING_ONLINE:
        try:
            wait = 1.05 - (time.monotonic() - _last_nominatim["t"])
            if wait > 0:
                await asyncio.sleep(wait)
            _last_nominatim["t"] = time.monotonic()
            headers = {"User-Agent": settings.NOMINATIM_USER_AGENT}
            async with httpx.AsyncClient(timeout=4.5) as client:
                resp = await client.get(
                    settings.NOMINATIM_URL.rstrip("/") + "/reverse",
                    params={"lat": lat, "lon": lon, "format": "jsonv2", "zoom": 14, "addressdetails": 1},
                    headers=headers,
                )
                resp.raise_for_status()
                data = resp.json()
            addr = data.get("address", {}) or {}
            name = data.get("name") or (data.get("display_name", "Current location").split(",")[0])
            return {
                "name": name,
                "display_name": data.get("display_name", name),
                "city": addr.get("city") or addr.get("town") or addr.get("village") or name,
                "district": addr.get("state_district") or addr.get("county") or "",
                "lat": lat, "lon": lon, "source": "nominatim",
            }
        except Exception as exc:
            logger.warning("Nominatim reverse failed: %s", exc)
    return {
        "name": "Current location", "display_name": f"Current location ({lat:.4f}, {lon:.4f})",
        "city": "", "district": "", "lat": lat, "lon": lon, "source": "device",
    }
