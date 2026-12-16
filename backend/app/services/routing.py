"""Graph-based multimodal journey planner for TRANSITIQ.

Stops are graph nodes and route segments, transfers and walking links are edges.
A multi-criteria Dijkstra search runs once per preference profile; results are
combined into route alternatives and ranked with configurable weights.

All routes come from the database (seeded demo data or imported GTFS data).
The engine never invents schedules or fares beyond its labelled data sources.
"""
from __future__ import annotations

import hashlib
import heapq
import itertools
from datetime import datetime, timedelta

from ..data.karnataka import haversine_km
from .network import WALK_SPEED_KMH, Network
from .predictions import estimate_journey

SOURCE_LABELS = {
    "demo_sample": "Demo sample data (not real-time)",
    "gtfs": "Imported GTFS static schedule",
    "live": "Live feed",
    "community": "Community reported",
}

ACCESS_LABELS = {
    "verified_accessible": "Verified accessible (demo data)",
    "verified_inaccessible": "Not accessible (demo data)",
    "user_reported": "User reported (not verified)",
    "unknown": "Accessibility not verified",
}

DEFAULT_MODES = ["bus", "city_bus", "metro", "train"]
ALL_MODES = ["bus", "city_bus", "metro", "train"]
ACCESS_RANK = {"verified_accessible": 3, "unknown": 1, "user_reported": 1, "verified_inaccessible": 0}

PROFILES = {
    "fastest": {"time": 1.0, "fare": 0.02, "walk": 0.4, "transfer": 1.0, "unknown": 0.2, "reported": 0.5},
    "cheapest": {"time": 0.10, "fare": 1.0, "walk": 0.25, "transfer": 0.4, "unknown": 0.1, "reported": 0.3},
    "least_walking": {"time": 0.25, "fare": 0.03, "walk": 3.0, "transfer": 0.4, "unknown": 0.1, "reported": 0.3},
    "fewest_transfers": {"time": 0.35, "fare": 0.03, "walk": 0.3, "transfer": 12.0, "unknown": 0.1, "reported": 0.3},
    "most_accessible": {"time": 0.6, "fare": 0.05, "walk": 0.8, "transfer": 1.0, "unknown": 8.0, "reported": 5.0},
    "best_overall": {"time": 1.0, "fare": 0.18, "walk": 0.7, "transfer": 3.0, "unknown": 2.0, "reported": 2.5},
}


def normalize_prefs(prefs: dict | None) -> dict:
    prefs = dict(prefs or {})
    modes = prefs.get("modes")
    if not isinstance(modes, list) or not modes:
        modes = list(DEFAULT_MODES)
    modes = [m for m in modes if m in ALL_MODES]
    if not modes:
        modes = list(DEFAULT_MODES)

    def _int(value, default, lo, hi):
        try:
            v = int(value)
        except (TypeError, ValueError):
            return default
        return max(lo, min(hi, v))

    budget = prefs.get("budget")
    if budget in ("", None):
        budget = None
    else:
        try:
            budget = max(0.0, float(budget))
        except (TypeError, ValueError):
            budget = None

    return {
        "modes": modes,
        "budget": budget,
        "max_walking_m": _int(prefs.get("max_walking_m"), 3000, 100, 15000),
        "max_transfers": _int(prefs.get("max_transfers"), 3, 0, 5),
        "wheelchair": bool(prefs.get("wheelchair", False)),
        "step_free": bool(prefs.get("step_free", False)),
        "avoid_stairs": bool(prefs.get("avoid_stairs", False)),
        "require_verified_accessible": bool(prefs.get("require_verified_accessible", False)),
        "arrive_by": prefs.get("arrive_by") or None,
    }


def stop_brief(stop: dict) -> dict:
    return {
        "id": stop["id"], "name": stop["name"], "city": stop["city"],
        "district": stop["district"], "lat": stop["lat"], "lon": stop["lon"],
        "accessibility": stop["accessibility"], "facilities": stop.get("facilities", []),
        "source_type": stop.get("source_type", "demo_sample"),
    }


def place_brief(lat: float, lon: float, name: str, city: str | None = None) -> dict:
    return {"id": None, "name": name, "city": city or name, "lat": lat, "lon": lon}


def nearby_access_stops(net: Network, lat: float, lon: float, max_m: int, limit: int = 6):
    out = []
    for sid, s in net.stops.items():
        d_m = haversine_km(lat, lon, s["lat"], s["lon"]) * 1000
        if d_m <= max_m:
            out.append((d_m, sid))
    out.sort()
    return out[:limit]


def nearest_stops(net: Network, lat: float, lon: float, limit: int = 3):
    out = []
    for sid, s in net.stops.items():
        d_km = haversine_km(lat, lon, s["lat"], s["lon"])
        out.append((d_km, sid))
    out.sort()
    return out[:limit]


def _iso(dt: datetime) -> str:
    return dt.isoformat(timespec="minutes")


def _parse_dt(value) -> datetime:
    if isinstance(value, datetime):
        return value.replace(tzinfo=None)
    if isinstance(value, str) and value.strip():
        text = value.strip().replace("Z", "+00:00")
        try:
            dt = datetime.fromisoformat(text)
            return dt.replace(tzinfo=None)
        except ValueError:
            pass
    now = datetime.now()
    return (now + timedelta(minutes=15 - now.minute % 15)).replace(second=0, microsecond=0)


def _search(net: Network, profile: dict, src_access, dst_access, prefs: dict, bucket_m: int):
    max_walk = prefs["max_walking_m"]
    max_legs = prefs["max_transfers"] + 1
    allowed = set(prefs["modes"])
    strict = prefs["require_verified_accessible"]
    avoid_inacc = prefs["step_free"] or prefs["avoid_stairs"] or prefs["wheelchair"] or strict
    budget = prefs["budget"]
    fare_bucket = 50.0 if budget is not None else 0.0

    def edge_allowed(e: dict) -> bool:
        if e["type"] == "walk":
            return True
        if e["mode"] not in allowed:
            return False
        acc = e["accessibility"]
        if avoid_inacc and acc == "verified_inaccessible":
            return False
        if strict and acc != "verified_accessible":
            return False
        return True

    def acc_pen(e: dict) -> float:
        acc = e["accessibility"]
        if acc == "verified_accessible":
            return 0.0
        if acc == "unknown":
            return profile["unknown"]
        return profile["reported"]

    dist: dict = {}
    fares: dict = {}
    prev: dict = {}
    starts: dict = {}
    pq: list = []
    tie = itertools.count()

    for d_m, sid in src_access:
        walk_min = d_m / 1000.0 / WALK_SPEED_KMH * 60.0
        bucket = int(d_m // bucket_m)
        state = (sid, None, 0, bucket, 0)
        cost = profile["time"] * walk_min + profile["walk"] * walk_min
        if state not in dist or cost < dist[state] - 1e-9:
            dist[state] = cost
            fares[state] = 0.0
            prev[state] = None
            starts[state] = {"walk_m": d_m, "walk_min": walk_min, "stop_id": sid}
            heapq.heappush(pq, (cost, next(tie), state))

    dst_map = {sid: (d_m, d_m / 1000.0 / WALK_SPEED_KMH * 60.0) for d_m, sid in dst_access}
    best_goal = None
    goal_state = None
    goal_egress = None

    while pq:
        cost, _, state = heapq.heappop(pq)
        if cost > dist.get(state, float("inf")) + 1e-9:
            continue
        sid, last_route, legs, wb, fb = state
        fare_so_far = fares.get(state, 0.0)
        if best_goal is not None and cost >= best_goal:
            break
        if sid in dst_map:
            d_m, walk_min = dst_map[sid]
            if wb * bucket_m + d_m <= max_walk:
                total = cost + profile["time"] * walk_min + profile["walk"] * walk_min
                if best_goal is None or total < best_goal:
                    best_goal = total
                    goal_state = state
                    goal_egress = {"walk_m": d_m, "walk_min": walk_min}

        # Ride edges
        for e in net.adj.get(sid, []):
            if not edge_allowed(e):
                continue
            is_transfer = e["route_id"] != last_route
            if is_transfer:
                new_legs = legs + 1
                if new_legs > max_legs:
                    continue
                wait = e["board_wait_min"]
                new_last = e["route_id"]
                extra = profile["time"] * wait + (profile["transfer"] if legs >= 1 else 0.0)
            else:
                new_legs = legs
                wait = 0.0
                new_last = last_route
                extra = 0.0
            new_fare = fare_so_far + e["fare"]
            if budget is not None and new_fare > budget:
                continue
            new_cost = (cost + profile["time"] * e["duration_min"] + profile["fare"] * e["fare"]
                        + extra + acc_pen(e))
            nfb = int(new_fare // fare_bucket) if fare_bucket else 0
            nstate = (e["to"], new_last, new_legs, wb, nfb)
            old = dist.get(nstate)
            if old is None or new_cost < old - 1e-9:
                dist[nstate] = new_cost
                fares[nstate] = new_fare
                prev[nstate] = (state, {**e, "wait_before": wait}, wait)
                heapq.heappush(pq, (new_cost, next(tie), nstate))

        # Walking edges between stops
        if wb * bucket_m < max_walk:
            for we in net.walk_adj.get(sid, []):
                wm = we["distance_km"] * 1000.0
                total_walk_lb = wb * bucket_m + wm
                nb = int(total_walk_lb // bucket_m)
                if nb * bucket_m > max_walk:
                    continue
                nstate = (we["to"], None, legs, nb, fb)
                new_cost = cost + profile["time"] * we["duration_min"] + profile["walk"] * we["duration_min"]
                old = dist.get(nstate)
                if old is None or new_cost < old - 1e-9:
                    dist[nstate] = new_cost
                    fares[nstate] = fare_so_far
                    prev[nstate] = (state, {**we, "wait_before": 0.0}, 0.0)
                    heapq.heappush(pq, (new_cost, next(tie), nstate))

    if goal_state is None:
        return None

    edges = []
    st = goal_state
    while prev.get(st) is not None:
        p_state, edge, wait = prev[st]
        edges.append(edge)
        st = p_state
    edges.reverse()
    start_info = starts[st]
    return {"cost": best_goal, "edges": edges, "start": start_info, "egress": goal_egress}


def _build_route(net: Network, profile_name: str, found: dict, source: dict, destination: dict,
                 depart_dt: datetime, prefs: dict) -> dict:
    start = found["start"]
    edges = found["edges"]
    egress = found["egress"]
    start_stop = net.stops[start["stop_id"]]

    # Group edges into raw legs
    raw_legs: list[dict] = []
    first_stop = start_stop
    access_walk_m = start["walk_m"]
    if access_walk_m >= 10:
        raw_legs.append({
            "type": "walk", "mode": "walking",
            "from": place_brief(source["lat"], source["lon"], source["name"]),
            "to": stop_brief(first_stop),
            "distance_m": int(round(access_walk_m)),
            "duration_min": access_walk_m / 1000.0 / WALK_SPEED_KMH * 60.0,
            "wait_before": 0.0,
            "path": [[source["lat"], source["lon"]], [first_stop["lat"], first_stop["lon"]]],
        })

    i = 0
    while i < len(edges):
        e = edges[i]
        if e["type"] == "walk":
            raw_legs.append({
                "type": "walk", "mode": "walking",
                "from": stop_brief(net.stops[e["from"]]),
                "to": stop_brief(net.stops[e["to"]]),
                "distance_m": int(round(e["distance_km"] * 1000)),
                "duration_min": e["duration_min"],
                "wait_before": 0.0,
                "path": [[net.stops[e["from"]]["lat"], net.stops[e["from"]]["lon"]],
                         [net.stops[e["to"]]["lat"], net.stops[e["to"]]["lon"]]],
            })
            i += 1
            continue
        # Ride leg: merge consecutive edges on the same route
        group = [e]
        j = i + 1
        while j < len(edges) and edges[j]["type"] == "ride" and edges[j]["route_id"] == e["route_id"]:
            group.append(edges[j])
            j += 1
        route_id = e["route_id"]
        route_meta = net.routes.get(route_id, {})
        from_stop = net.stops[group[0]["from"]]
        to_stop = net.stops[group[-1]["to"]]
        stop_ids = net.route_stop_ids.get(route_id, [])
        headsign = to_stop["name"]
        if from_stop["id"] in stop_ids and to_stop["id"] in stop_ids:
            fi, ti = stop_ids.index(from_stop["id"]), stop_ids.index(to_stop["id"])
            if ti > fi and stop_ids[-1] != to_stop["id"]:
                headsign = net.stops[stop_ids[-1]]["name"]
            elif ti < fi and stop_ids[0] != to_stop["id"]:
                headsign = net.stops[stop_ids[0]]["name"]
        accs = [g["accessibility"] for g in group]
        if "verified_inaccessible" in accs:
            leg_acc = "verified_inaccessible"
        elif all(a == "verified_accessible" for a in accs):
            leg_acc = "verified_accessible"
        elif any(a == "user_reported" for a in accs):
            leg_acc = "user_reported"
        else:
            leg_acc = "unknown"
        via_names = [net.stops[g["to"]]["name"] for g in group[:-1]]
        updated_vals = [g["updated_at"] for g in group if g.get("updated_at")]
        raw_legs.append({
            "type": "ride", "mode": e["mode"], "route_id": route_id,
            "route_name": e["route_name"], "operator": e["operator"],
            "headsign": headsign,
            "from_stop": stop_brief(from_stop), "to_stop": stop_brief(to_stop),
            "via_stops": via_names, "stops_count": len(group),
            "path": [[from_stop["lat"], from_stop["lon"]]] + [
                [net.stops[g["to"]]["lat"], net.stops[g["to"]]["lon"]] for g in group
            ],
            "distance_km": round(sum(g["distance_km"] for g in group), 1),
            "duration_min": sum(g["duration_min"] for g in group),
            "fare": int(sum(g["fare"] for g in group)),
            "wait_before": group[0].get("wait_before", 0.0),
            "accessibility": leg_acc,
            "facilities": sorted({f for g in group for f in net.stops[g["from"]].get("facilities", [])
                                  } | set(to_stop.get("facilities", []))),
            "source_type": e["source_type"], "source_label": SOURCE_LABELS.get(e["source_type"], e["source_type"]),
            "last_updated": max(updated_vals) if updated_vals else None,
        })
        i = j

    egress_walk_m = egress["walk_m"]
    if egress_walk_m >= 10:
        raw_legs.append({
            "type": "walk", "mode": "walking",
            "from": stop_brief(net.stops[edges[-1]["to"]] if edges else start_stop),
            "to": place_brief(destination["lat"], destination["lon"], destination["name"]),
            "distance_m": int(round(egress_walk_m)),
            "duration_min": egress["walk_min"],
            "wait_before": 0.0,
            "path": [[net.stops[edges[-1]["to"]]["lat"], net.stops[edges[-1]["to"]]["lon"]] if edges else [start_stop["lat"], start_stop["lon"]],
                     [destination["lat"], destination["lon"]]],
        })

    # Assign times
    cursor = depart_dt
    waiting_total = 0.0
    for leg in raw_legs:
        wait = leg.pop("wait_before", 0.0)
        if leg["type"] == "walk":
            leg["wait_min"] = 0.0
            leg["depart"] = _iso(cursor)
            cursor += timedelta(minutes=leg["duration_min"])
            leg["arrive"] = _iso(cursor)
        else:
            waiting_total += wait
            cursor += timedelta(minutes=wait)
            leg["wait_min"] = round(wait, 1)
            leg["depart"] = _iso(cursor)
            cursor += timedelta(minutes=leg["duration_min"])
            leg["arrive"] = _iso(cursor)
        leg["duration_min"] = round(leg["duration_min"], 1)

    arrival = cursor
    total_min = (arrival - depart_dt).total_seconds() / 60.0
    ride_legs = [l for l in raw_legs if l["type"] == "ride"]
    interstop_walk_legs = [l for l in raw_legs if l["type"] == "walk" and l["from"].get("id") and l["to"].get("id")]
    interstop_walk_m = sum(l["distance_m"] for l in interstop_walk_legs)
    walking_m = int(round(access_walk_m + egress_walk_m + interstop_walk_m))
    fare = int(sum(l["fare"] for l in ride_legs))
    transfers = max(0, len(ride_legs) - 1)
    walk_time_total = (access_walk_m / 1000.0 / WALK_SPEED_KMH * 60.0 + egress["walk_min"]
                       + sum(l["duration_min"] for l in interstop_walk_legs))

    modes = []
    for l in ride_legs:
        if l["mode"] not in modes:
            modes.append(l["mode"])
    if not modes:
        modes = ["walking"]

    statuses = [l["accessibility"] for l in ride_legs]
    if not statuses:
        acc_status = "unknown"
    elif "verified_inaccessible" in statuses:
        acc_status = "verified_inaccessible"
    elif all(s == "verified_accessible" for s in statuses):
        acc_status = "verified_accessible"
    elif any(s == "user_reported" for s in statuses):
        acc_status = "user_reported"
    else:
        acc_status = "unknown"
    facilities = sorted({f for l in ride_legs for f in l.get("facilities", [])})
    accessibility = {
        "status": acc_status,
        "label": ACCESS_LABELS[acc_status],
        "verified_legs": sum(1 for s in statuses if s == "verified_accessible"),
        "unknown_legs": sum(1 for s in statuses if s == "unknown"),
        "inaccessible_legs": sum(1 for s in statuses if s == "verified_inaccessible"),
        "facilities": facilities,
        "note": "Accessibility is shown only from labelled demo data and is not verified with transport operators.",
    }

    source_types = []
    for l in ride_legs:
        if l["source_type"] not in source_types:
            source_types.append(l["source_type"])
    if not source_types:
        source_types = ["walking"]
    source_labels = [SOURCE_LABELS.get(st, st) for st in source_types if st in SOURCE_LABELS]
    if not source_labels:
        source_labels = ["Walking estimate"]
    updated_vals = [l["last_updated"] for l in ride_legs if l.get("last_updated")]
    last_updated = max(updated_vals) if updated_vals else None

    # Steps
    steps = []
    for idx, leg in enumerate(raw_legs):
        if leg["type"] == "walk":
            t = leg["depart"][11:16] if len(leg.get("depart", "")) >= 16 else ""
            steps.append({
                "type": "walk", "leg_index": idx, "at": t,
                "text": f"Walk about {leg['distance_m']} m to {leg['to']['name']} (about {round(leg['duration_min'])} min).",
            })
        else:
            dep = leg["depart"][11:16]
            arr = leg["arrive"][11:16]
            steps.append({
                "type": "board", "leg_index": idx, "at": dep,
                "text": f"Wait about {round(leg['wait_min'])} min at {leg['from_stop']['name']}. Board {leg['route_name']} towards {leg['headsign']} at {dep}.",
            })
            steps.append({
                "type": "ride", "leg_index": idx, "at": arr,
                "text": f"Ride {leg['stops_count']} stop(s) and get off at {leg['to_stop']['name']}. Arrive at {arr}.",
            })
    steps.append({
        "type": "arrive", "leg_index": len(raw_legs) - 1, "at": _iso(arrival)[11:16],
        "text": f"Arrive at {destination['name']} around {_iso(arrival)[11:16]}.",
    })

    signature = "|".join(f"{l['route_id']}:{l['from_stop']['id']}>{l['to_stop']['id']}" for l in ride_legs)
    if not signature:
        signature = "walk_only"
    rid = hashlib.sha1(f"{profile_name}|{signature}|{_iso(depart_dt)}".encode()).hexdigest()[:10]
    total_rounded = int(round(total_min))
    estimate = estimate_journey(signature, modes, depart_dt, total_min)

    return {
        "id": rid,
        "profile": profile_name,
        "signature": signature + "|" + ",".join(sorted({l["from_stop"]["id"] for l in ride_legs} | {l["to_stop"]["id"] for l in ride_legs} | {start_stop["id"]} | {edges[-1]["to"] if edges else start_stop["id"]})),
        "metrics": {
            "duration_min": total_rounded,
            "fare": fare,
            "walking_m": walking_m,
            "walking_min": int(round(walk_time_total)),
            "waiting_min": int(round(waiting_total)),
            "transfers": transfers,
            "depart": _iso(depart_dt),
            "arrive": _iso(arrival),
            "ride_legs": len(ride_legs),
        },
        "legs": raw_legs,
        "steps": steps,
        "modes": modes,
        "accessibility": accessibility,
        "data_source": "; ".join(source_labels),
        "data_type": source_types[0] if len(source_types) == 1 else "mixed",
        "last_updated": last_updated,
        "estimate": estimate,
        "source": place_brief(source["lat"], source["lon"], source["name"]),
        "destination": place_brief(destination["lat"], destination["lon"], destination["name"]),
        "badges": [],
        "why": [],
        "why_codes": [],
    }


def _walk_only_route(source: dict, destination: dict, km: float, depart_dt: datetime) -> dict:
    duration = km / WALK_SPEED_KMH * 60.0
    arrival = depart_dt + timedelta(minutes=duration)
    rid = hashlib.sha1(f"walk|{source['lat']:.4f},{source['lon']:.4f}|{destination['lat']:.4f},{destination['lon']:.4f}".encode()).hexdigest()[:10]
    leg = {
        "type": "walk", "mode": "walking",
        "from": place_brief(source["lat"], source["lon"], source["name"]),
        "to": place_brief(destination["lat"], destination["lon"], destination["name"]),
        "distance_m": int(round(km * 1000)), "duration_min": round(duration, 1),
        "wait_min": 0.0, "depart": _iso(depart_dt), "arrive": _iso(arrival),
        "path": [[source["lat"], source["lon"]], [destination["lat"], destination["lon"]]],
    }
    steps = [
        {"type": "walk", "leg_index": 0, "at": _iso(depart_dt)[11:16],
         "text": f"Walk about {int(round(km * 1000))} m to {destination['name']} (about {round(duration)} min)."},
        {"type": "arrive", "leg_index": 0, "at": _iso(arrival)[11:16],
         "text": f"Arrive at {destination['name']} around {_iso(arrival)[11:16]}."},
    ]
    return {
        "id": rid, "profile": "walk", "signature": "walk_only",
        "metrics": {
            "duration_min": int(round(duration)), "fare": 0,
            "walking_m": int(round(km * 1000)), "walking_min": int(round(duration)),
            "waiting_min": 0, "transfers": 0,
            "depart": _iso(depart_dt), "arrive": _iso(arrival), "ride_legs": 0,
        },
        "legs": [leg], "steps": steps, "modes": ["walking"],
        "accessibility": {
            "status": "unknown", "label": "Footpath accessibility not verified",
            "verified_legs": 0, "unknown_legs": 0, "inaccessible_legs": 0,
            "facilities": [],
            "note": "Walking route. Footpath and crossing accessibility is not verified.",
        },
        "data_source": "Straight-line walking estimate (demo, not a real footpath route)",
        "data_type": "estimated", "last_updated": None,
        "estimate": estimate_journey("walk_only", ["walking"], depart_dt, duration),
        "source": place_brief(source["lat"], source["lon"], source["name"]),
        "destination": place_brief(destination["lat"], destination["lon"], destination["name"]),
        "badges": [], "why": [], "why_codes": [],
    }


def plan_journey(net: Network, source: dict, destination: dict, depart_at, prefs: dict | None) -> dict:
    prefs = normalize_prefs(prefs)
    depart_dt = _parse_dt(depart_at)
    src = {"name": source.get("name") or "Source", "lat": float(source["lat"]), "lon": float(source["lon"])}
    dst = {"name": destination.get("name") or "Destination", "lat": float(destination["lat"]), "lon": float(destination["lon"])}
    max_walk = prefs["max_walking_m"]

    result = {
        "routes": [], "message": None,
        "query": {"source": src, "destination": dst, "depart_at": _iso(depart_dt),
                  "arrive_by": prefs.get("arrive_by"), "preferences": prefs},
        "data_availability": {
            "network_stops": len(net.stops), "network_routes": len(net.routes),
            "data_type": "demo_sample" if all(r["source_type"] == "demo_sample" for r in net.routes.values()) else "mixed",
            "note": "Routes come from the local transport dataset. Demo sample data is not real-time.",
        },
    }

    straight_km = haversine_km(src["lat"], src["lon"], dst["lat"], dst["lon"])
    if straight_km * 1000 < 30:
        result["message"] = "Source and destination are the same place."
        result["message_code"] = "same_place"
        return result

    src_access = nearby_access_stops(net, src["lat"], src["lon"], max_walk)
    dst_access = nearby_access_stops(net, dst["lat"], dst["lon"], max_walk)

    missing = []
    if not src_access:
        near = nearest_stops(net, src["lat"], src["lon"], 1)
        if near:
            missing.append(("source", src["name"], near[0][0], net.stops[near[0][1]]["name"]))
        else:
            missing.append(("source", src["name"], None, None))
    if not dst_access:
        near = nearest_stops(net, dst["lat"], dst["lon"], 1)
        if near:
            missing.append(("destination", dst["name"], near[0][0], net.stops[near[0][1]]["name"]))
        else:
            missing.append(("destination", dst["name"], None, None))
    if missing:
        parts = []
        for which, name, km, stop_name in missing:
            if km is not None:
                parts.append(
                    f"There is no transport stop in the demo dataset within your maximum walking distance "
                    f"({max_walk} m) of {name} ({which}). The nearest stop is {stop_name}, about {km:.1f} km away."
                )
            else:
                parts.append(f"There is no transport stop in the demo dataset near {name} ({which}).")
        result["message"] = " ".join(parts) + " Increase the maximum walking distance or choose a nearby town."
        result["message_code"] = "no_nearby_stop"
        result["missing"] = missing
        return result

    candidates: dict[str, dict] = {}
    for pname, profile in PROFILES.items():
        found = _search(net, profile, src_access, dst_access, prefs, bucket_m=500)
        if not found:
            continue
        route = _build_route(net, pname, found, src, dst, depart_dt, prefs)
        candidates.setdefault(route["signature"], route)

    # Direct walking option for short trips
    if straight_km * 1000 <= max_walk:
        walk_route = _walk_only_route(src, dst, straight_km, depart_dt)
        candidates.setdefault(walk_route["signature"], walk_route)

    routes = list(candidates.values())
    for r in routes:
        if r["metrics"]["walking_m"] > max_walk:
            r["_reject"] = "walk"
        if prefs["budget"] is not None and r["metrics"]["fare"] > prefs["budget"]:
            r["_reject"] = "budget"
    routes = [r for r in routes if "_reject" not in r]

    if prefs.get("arrive_by"):
        try:
            arrive_by_dt = _parse_dt(prefs["arrive_by"])
            routes = [r for r in routes if datetime.fromisoformat(r["metrics"]["arrive"]) <= arrive_by_dt]
        except ValueError:
            pass

    if not routes:
        result["message"] = (
            "No route in the demo dataset matches your current constraints "
            "(modes, budget, walking limit, transfers, arrival time or accessibility). "
            "Try widening your filters."
        )
        result["message_code"] = "no_route"
        return result

    # Rank and assign badges
    def min_key(metric):
        return min(r["metrics"][metric] for r in routes)

    fastest_val = min_key("duration_min")
    cheapest_val = min_key("fare")
    walk_val = min_key("walking_m")
    transfers_val = min_key("transfers")

    def acc_key(r):
        a = r["accessibility"]
        return (-ACCESS_RANK.get(a["status"], 0), a["unknown_legs"] + a["inaccessible_legs"], r["metrics"]["duration_min"])

    most_acc_route = min(routes, key=acc_key)

    # Balanced score (normalised 0..1, lower is better)
    def rng(metric):
        vals = [r["metrics"][metric] for r in routes]
        lo, hi = min(vals), max(vals)
        return lo, (hi if hi > lo else lo + 1)

    ranges = {m: rng(m) for m in ("duration_min", "fare", "walking_m", "transfers")}
    weights = {"duration_min": 0.40, "fare": 0.15, "walking_m": 0.20, "transfers": 0.15}
    for r in routes:
        score = 0.0
        for m, w in weights.items():
            lo, hi = ranges[m]
            score += w * (r["metrics"][m] - lo) / (hi - lo)
        score += 0.10 * (1 - ACCESS_RANK.get(r["accessibility"]["status"], 0) / 3.0)
        r["scores"] = {"balanced": round(score, 4)}
        r["balanced"] = score
    best_overall = min(routes, key=lambda r: (r["balanced"], r["metrics"]["duration_min"]))

    for r in routes:
        badges, codes, why = [], [], []
        m = r["metrics"]
        if r is best_overall:
            badges.append("best_overall")
            why.append(f"Best overall balance of time, fare, walking and transfers ({m['duration_min']} min, ₹{m['fare']}).")
            codes.append({"code": "best_overall", "duration_min": m["duration_min"], "fare": m["fare"]})
        if m["duration_min"] == fastest_val:
            badges.append("fastest")
            why.append(f"Fastest option: {m['duration_min']} min in total.")
            codes.append({"code": "fastest", "value": m["duration_min"]})
        if m["fare"] == cheapest_val and len(routes) > 1:
            badges.append("cheapest")
            why.append(f"Lowest estimated fare: ₹{m['fare']}.")
            codes.append({"code": "cheapest", "value": m["fare"]})
        if m["walking_m"] == walk_val and len(routes) > 1:
            badges.append("least_walking")
            why.append(f"Least walking: {m['walking_m']} m in total.")
            codes.append({"code": "least_walking", "value": m["walking_m"]})
        if m["transfers"] == transfers_val and len(routes) > 1:
            badges.append("fewest_transfers")
            why.append(f"Fewest transfers: {m['transfers']}.")
            codes.append({"code": "fewest_transfers", "value": m["transfers"]})
        if r is most_acc_route and len(routes) > 1:
            badges.append("most_accessible")
            if r["accessibility"]["status"] == "verified_accessible":
                why.append("Most accessible option: all vehicle legs use stops marked verified accessible in the demo data.")
            else:
                why.append("Most accessible among the alternatives, but some stops are not verified accessible.")
            codes.append({"code": "most_accessible", "value": r["accessibility"]["status"]})
        r["badges"] = badges
        r["why"] = why
        r["why_codes"] = codes
        r.pop("balanced", None)
        r.pop("profile", None)
        # Short id stays stable; remove internal signature from response
        r["signature"] = r["signature"]

    routes.sort(key=lambda r: r["scores"]["balanced"])
    result["routes"] = routes

    any_accessible_verified = any(r["accessibility"]["status"] == "verified_accessible" for r in routes)
    result["accessibility_notice"] = (
        "No alternative has accessibility verified for every vehicle leg. "
        "Unverified stops are marked as 'Accessibility not verified'."
        if not any_accessible_verified else None
    )
    if prefs["step_free"] or prefs["wheelchair"] or prefs["avoid_stairs"] or prefs["require_verified_accessible"]:
        result["data_availability"]["note"] += (
            " Accessibility restrictions were applied using labels in the dataset only."
        )
    return result


def route_disruptions(db, route: dict) -> list[dict]:
    """Return active alerts that match the legs of a route."""
    from ..models import TransportAlert

    alerts = db.query(TransportAlert).filter(TransportAlert.active == True).all()  # noqa: E712
    if not alerts:
        return []
    leg_ids = set()
    stop_ids = set()
    for leg in route.get("legs", []):
        if leg.get("type") == "ride":
            leg_ids.add(leg["route_id"])
            stop_ids.add(leg["from_stop"]["id"])
            stop_ids.add(leg["to_stop"]["id"])
    matched = []
    for a in alerts:
        hit = False
        if a.route_id and a.route_id in leg_ids:
            hit = True
        if a.stop_id and a.stop_id in stop_ids:
            hit = True
        if hit:
            matched.append({
                "id": a.id, "title": a.title, "description": a.description,
                "severity": a.severity, "mode": a.mode, "route_id": a.route_id,
                "stop_id": a.stop_id, "source_type": a.source_type,
                "label": SOURCE_LABELS.get(a.source_type, "Demo/community alert"),
                "updated_at": _iso(a.updated_at) if a.updated_at else None,
            })
    return matched
