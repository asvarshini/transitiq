from __future__ import annotations

import json
from datetime import datetime, timezone

from .models import Notification, User, UserPreference


def iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


def serialize_user(user: User) -> dict:
    return {
        "id": user.id, "name": user.name, "email": user.email,
        "role": user.role, "created_at": iso(user.created_at),
    }


def serialize_prefs(p: UserPreference) -> dict:
    try:
        modes = json.loads(p.preferred_modes or "[]")
    except ValueError:
        modes = []
    return {
        "language": p.language, "theme": p.theme, "senior_mode": p.senior_mode,
        "high_contrast": p.high_contrast, "text_scale": p.text_scale,
        "reduced_motion": p.reduced_motion, "wheelchair": p.wheelchair,
        "step_free": p.step_free, "avoid_stairs": p.avoid_stairs,
        "require_verified_accessible": p.require_verified_accessible,
        "max_walking_m": p.max_walking_m, "max_transfers": p.max_transfers,
        "preferred_modes": modes, "voice_output": p.voice_output,
        "notify_departure": p.notify_departure, "notify_disruption": p.notify_disruption,
        "notify_accessibility": p.notify_accessibility,
    }


def serialize_notification(n: Notification) -> dict:
    return {
        "id": n.id, "title": n.title, "body": n.body, "kind": n.kind,
        "read": n.read, "created_at": iso(n.created_at),
    }


def notify(db, user_id: int, title: str, body: str, kind: str = "info") -> Notification:
    n = Notification(user_id=user_id, title=title, body=body, kind=kind, read=False)
    db.add(n)
    return n
