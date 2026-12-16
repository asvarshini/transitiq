from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import TransportAlert
from ..serializers import iso

router = APIRouter(prefix="/api/alerts", tags=["alerts"])

SOURCE_LABELS = {
    "demo_sample": "Demo sample alert (not real-time)",
    "community_verified": "Community report verified by moderator",
    "live": "Live feed alert",
}


@router.get("")
def list_alerts(db: Session = Depends(get_db)):
    rows = db.query(TransportAlert).filter(TransportAlert.active == True).order_by(TransportAlert.id.desc()).limit(50).all()  # noqa: E712
    items = []
    for a in rows:
        try:
            stop_name = None
            stop_lat = None
            stop_lon = None
            if a.stop_id:
                from ..models import Stop
                s = db.query(Stop).filter(Stop.id == a.stop_id).first()
                stop_name = s.name if s else a.stop_id
                if s:
                    stop_lat, stop_lon = s.lat, s.lon
            items.append({
                "id": a.id, "title": a.title, "description": a.description, "mode": a.mode,
                "route_id": a.route_id, "stop_id": a.stop_id, "stop_name": stop_name,
                "stop_lat": stop_lat, "stop_lon": stop_lon,
                "severity": a.severity, "source_type": a.source_type,
                "source_label": SOURCE_LABELS.get(a.source_type, "Unverified alert"),
                "updated_at": iso(a.updated_at),
                "is_demo": a.source_type == "demo_sample",
            })
        except Exception:
            continue
    return {"items": items}
