from __future__ import annotations

import json
from collections import defaultdict
from datetime import timezone

from sqlalchemy.orm import Session

from ..data.karnataka import haversine_km
from ..models import Stop, TransportRoute

WALK_SPEED_KMH = 4.5
WALK_NEIGHBOR_RADIUS_KM = 2.0
WALK_NEIGHBOR_LIMIT = 6


def fare_for(mode: str, km: float) -> int:
    if mode == "metro":
        fare = 10 + 2.0 * km
        return max(15, int(round(fare / 5.0)) * 5)
    if mode == "city_bus":
        fare = 10 + 1.5 * km
        return max(15, int(round(fare / 5.0)) * 5)
    if mode == "train":
        fare = 25 + 0.85 * km
        return max(30, int(round(fare / 5.0)) * 5)
    fare = 15 + 1.15 * km
    return max(20, int(round(fare / 5.0)) * 5)


def combine_accessibility(a: str, b: str) -> str:
    pair = {a, b}
    if "verified_inaccessible" in pair:
        return "verified_inaccessible"
    if a == "verified_accessible" and b == "verified_accessible":
        return "verified_accessible"
    if "user_reported" in pair:
        return "user_reported"
    return "unknown"


def _iso(dt):
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


class Network:
    def __init__(self, stops_orm, routes_orm):
        self.stops: dict[str, dict] = {}
        for s in stops_orm:
            self.stops[s.id] = {
                "id": s.id, "name": s.name, "city": s.city, "district": s.district,
                "lat": s.lat, "lon": s.lon, "accessibility": s.accessibility,
                "facilities": json.loads(s.facilities or "[]"),
                "aliases": json.loads(s.aliases or "[]"),
                "source_type": s.source_type, "updated_at": _iso(s.updated_at),
            }
        self.routes: dict[str, dict] = {}
        self.adj: dict[str, list[dict]] = defaultdict(list)
        self.route_stop_ids: dict[str, list[str]] = {}
        for r in routes_orm:
            try:
                ids = json.loads(r.stop_ids or "[]")
            except ValueError:
                ids = []
            ids = [i for i in ids if i in self.stops]
            if len(ids) < 2:
                continue
            self.routes[r.id] = {
                "id": r.id, "name": r.name, "operator": r.operator, "mode": r.mode,
                "stop_ids": ids, "source_type": r.source_type, "updated_at": _iso(r.updated_at),
            }
            self.route_stop_ids[r.id] = ids
            for a_id, b_id in zip(ids, ids[1:]):
                a, b = self.stops[a_id], self.stops[b_id]
                if a_id == b_id:
                    continue
                km = haversine_km(a["lat"], a["lon"], b["lat"], b["lon"])
                duration = km / max(r.speed_kmh, 1.0) * 60.0 + max(r.dwell_min, 0.0)
                fare = fare_for(r.mode, km)
                acc = combine_accessibility(a["accessibility"], b["accessibility"])
                for u, v in ((a, b), (b, a)):
                    self.adj[u["id"]].append({
                        "type": "ride", "from": u["id"], "to": v["id"],
                        "route_id": r.id, "route_name": r.name, "operator": r.operator,
                        "mode": r.mode, "distance_km": km, "duration_min": duration,
                        "fare": fare, "accessibility": acc,
                        "board_wait_min": r.board_wait_min,
                        "source_type": r.source_type, "updated_at": self.routes[r.id]["updated_at"],
                    })
        # Walking adjacency: nearest stops within radius
        self.walk_adj: dict[str, list[dict]] = defaultdict(list)
        ids = list(self.stops.keys())
        for a_id in ids:
            a = self.stops[a_id]
            near = []
            for b_id in ids:
                if b_id == a_id:
                    continue
                b = self.stops[b_id]
                km = haversine_km(a["lat"], a["lon"], b["lat"], b["lon"])
                if km <= WALK_NEIGHBOR_RADIUS_KM:
                    near.append((km, b_id))
            near.sort()
            for km, b_id in near[:WALK_NEIGHBOR_LIMIT]:
                self.walk_adj[a_id].append({
                    "type": "walk", "from": a_id, "to": b_id, "distance_km": km,
                    "duration_min": km / WALK_SPEED_KMH * 60.0,
                })

    def stats(self) -> dict:
        mode_counts: dict[str, int] = defaultdict(int)
        for r in self.routes.values():
            mode_counts[r["mode"]] += 1
        return {
            "stops": len(self.stops),
            "routes": len(self.routes),
            "edges": sum(len(v) for v in self.adj.values()),
            "route_modes": dict(mode_counts),
        }


_cache: dict = {"key": None, "network": None}


def get_network(db: Session) -> Network:
    stops = db.query(Stop).all()
    routes = db.query(TransportRoute).all()
    s_key = (len(stops), max((s.updated_at for s in stops), default=None))
    r_key = (len(routes), max((r.updated_at for r in routes), default=None))
    key = (s_key, r_key)
    if _cache["key"] == key and _cache["network"] is not None:
        return _cache["network"]
    net = Network(stops, routes)
    _cache["key"] = key
    _cache["network"] = net
    return net


def invalidate_network_cache() -> None:
    _cache["key"] = None
    _cache["network"] = None
