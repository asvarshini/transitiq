"""Transparent rule-based transport estimates (clearly labelled as estimates).

No live data is used. When real historical or live datasets are added later,
they can replace this module behind the same function.
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timedelta

ROAD_MODES = {"bus", "city_bus"}


def estimate_journey(route_signature: str, modes: list[str], depart_dt: datetime, duration_min: float) -> dict:
    hour = depart_dt.hour + depart_dt.minute / 60.0
    weekday = depart_dt.weekday() < 5
    peak = weekday and (7.0 <= hour < 10.5 or 16.5 <= hour < 20.0)
    moderate = (10.5 <= hour < 16.5) or (20.0 <= hour < 22.0)
    traffic = "heavy" if peak else ("moderate" if moderate else "light")

    has_road = any(m in ROAD_MODES for m in modes)
    base = 0
    if "city_bus" in modes:
        base = max(base, 4)
    if "bus" in modes:
        base = max(base, 5)
    if "metro" in modes and not has_road:
        base = 1
    if "train" in modes and not has_road:
        base = 2
    if has_road and peak:
        base += 6
    elif has_road and moderate:
        base += 2
    seed = f"{route_signature}|{depart_dt.strftime('%Y-%m-%d')}|{depart_dt.hour // 2}"
    variation = int(hashlib.sha256(seed.encode()).hexdigest()[:8], 16) % 4
    delay = int(base + (variation if base > 0 else 0))
    predicted_arrival = depart_dt + timedelta(minutes=duration_min + delay)
    return {
        "data_type": "estimated",
        "basis": "rule_based_estimate",
        "label": "Rule-based estimate (demo, not live data)",
        "delay_minutes": delay,
        "traffic_level": traffic,
        "confidence": "low",
        "predicted_arrival": predicted_arrival.isoformat(timespec="minutes"),
    }
