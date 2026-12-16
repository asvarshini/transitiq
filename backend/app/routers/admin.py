from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..config import settings
from ..data.karnataka import haversine_km
from ..database import get_db
from ..deps import require_admin
from ..models import (
    APIErrorLog, CommunityReport, JourneySearch, ReportVote, SavedJourney, Stop, TransportAlert, TransportRoute, User,
)
from ..schemas import ReportStatusRequest
from ..serializers import iso, notify
from ..services.network import get_network
from .reports import ACCESSIBILITY_CATEGORIES, CATEGORIES, STATUSES, serialize_report, vote_counts

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_admin)])

CATEGORY_LABELS = {
    "broken_lift": "Broken lift", "broken_ramp": "Broken ramp", "blocked_footpath": "Blocked footpath",
    "inaccessible_bus_stop": "Inaccessible bus stop", "inaccessible_station": "Inaccessible station",
    "stairs": "Stairs", "crowding": "Crowding", "delays": "Delays", "obstacles": "Obstacles",
    "other": "Other accessibility issue",
}


def _aware(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


@router.get("/stats")
def admin_stats(db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    cutoff7 = now - timedelta(days=7)

    users = db.query(User).all()
    users_recent = sum(1 for u in users if _aware(u.created_at) >= cutoff7)

    searches = db.query(JourneySearch).order_by(JourneySearch.id.desc()).limit(5000).all()
    searches_total = db.query(JourneySearch).count()
    searches_recent = sum(1 for s in searches if s.created_at and _aware(s.created_at) >= cutoff7)
    src_counter = Counter(s.source_name for s in searches)
    dst_counter = Counter(s.dest_name for s in searches)
    pair_counter = Counter(f"{s.source_name} → {s.dest_name}" for s in searches)
    avg_results = round(sum(s.result_count for s in searches) / len(searches), 2) if searches else 0.0

    reports = db.query(CommunityReport).all()
    status_counter = Counter(r.status for r in reports)
    category_counter = Counter(r.category for r in reports)
    vote_total = db.query(ReportVote).count()

    stops = db.query(Stop).all()
    stop_access = Counter(s.accessibility for s in stops)
    stop_sources = Counter(s.source_type for s in stops)
    routes = db.query(TransportRoute).all()
    route_sources = Counter(r.source_type for r in routes)
    route_modes = Counter(r.mode for r in routes)
    stop_facilities = Counter()
    for s in stops:
        import json
        try:
            for f in json.loads(s.facilities or "[]"):
                stop_facilities[f] += 1
        except ValueError:
            pass

    last_updates = [r.updated_at for r in routes if r.updated_at] + [s.updated_at for s in stops if s.updated_at]
    latest_update = max(last_updates, key=_aware) if last_updates else None
    freshness_days = round((now - _aware(latest_update)).total_seconds() / 86400, 1) if latest_update else None

    net = get_network(db)
    error_total = db.query(APIErrorLog).count()
    recent_errors = db.query(APIErrorLog).order_by(APIErrorLog.id.desc()).limit(10).all()

    return {
        "users": {"total": len(users), "admins": sum(1 for u in users if u.role == "admin"), "new_last_7_days": users_recent},
        "journeys": {
            "searches_total": searches_total, "searches_last_7_days": searches_recent,
            "average_routes_returned": avg_results,
            "saved_journeys_total": db.query(SavedJourney).count(),
            "top_sources": [{"name": k, "count": v} for k, v in src_counter.most_common(5)],
            "top_destinations": [{"name": k, "count": v} for k, v in dst_counter.most_common(5)],
            "popular_routes": [{"route": k, "count": v} for k, v in pair_counter.most_common(5)],
        },
        "reports": {
            "total": len(reports),
            "by_status": {s: status_counter.get(s, 0) for s in ["pending", "under_review", "verified", "resolved", "rejected"]},
            "pending": status_counter.get("pending", 0),
            "verified": status_counter.get("verified", 0),
            "flagged": sum(1 for r in reports if r.flag_count > 0),
            "votes_total": vote_total,
            "by_category": [{"category": k, "label": CATEGORY_LABELS.get(k, k), "count": v} for k, v in category_counter.most_common()],
        },
        "accessibility_quality": {
            "stops_total": len(stops),
            "stops_by_status": {
                "verified_accessible": stop_access.get("verified_accessible", 0),
                "verified_inaccessible": stop_access.get("verified_inaccessible", 0),
                "user_reported": stop_access.get("user_reported", 0),
                "unknown": stop_access.get("unknown", 0),
            },
            "facilities": dict(stop_facilities),
            "note": "Accessibility values belong to the labelled dataset (demo sample or imported GTFS). They are not verified with operators.",
        },
        "transport_feeds": {
            "network": net.stats(),
            "route_modes": dict(route_modes),
            "route_sources": dict(route_sources),
            "stop_sources": dict(stop_sources),
            "active_alerts": db.query(TransportAlert).filter(TransportAlert.active == True).count(),  # noqa: E712
            "demo_alerts": db.query(TransportAlert).filter(TransportAlert.active == True, TransportAlert.source_type == "demo_sample").count(),  # noqa: E712
            "last_updated": iso(latest_update),
            "freshness_days": freshness_days,
            "realtime_connected": False,
            "label": "Demo sample dataset (not real-time)" if route_sources.get("demo_sample", 0) else "Imported static GTFS data",
        },
        "api_errors": {
            "total_logged": error_total,
            "recent": [{
                "path": e.path, "method": e.method, "status_code": e.status_code, "created_at": iso(e.created_at),
            } for e in recent_errors],
        },
        "system_health": {
            "status": "ok", "database": "connected", "server_time": iso(now),
            "assistant_provider": "llm_configured" if settings.LLM_API_KEY else "rule_based_fallback",
            "geocoding_provider": "nominatim_with_local_fallback" if settings.GEOCODING_ONLINE else "local_dataset_only",
            "llm_configured": bool(settings.LLM_API_KEY),
        },
        "demo_data_notice": (
            "Transport routes, schedules, fares and accessibility labels in the seed data are DEMO SAMPLE DATA. "
            "User, search and report statistics come from this application's database."
        ),
    }


@router.get("/reports")
def admin_reports(
    status: str | None = Query(default=None),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    q = db.query(CommunityReport)
    if status:
        if status not in STATUSES:
            raise HTTPException(status_code=400, detail="Invalid status filter")
        q = q.filter(CommunityReport.status == status)
    total = q.count()
    rows = q.order_by(CommunityReport.id.desc()).offset(offset).limit(limit).all()
    ids = [r.id for r in rows]
    counts = vote_counts(db, ids)
    users = {u.id: u for u in db.query(User).filter(User.id.in_([r.user_id for r in rows if r.user_id])).all()} if rows else {}
    items = []
    for r in rows:
        item = serialize_report(r, counts.get(r.id, {}))
        reporter = users.get(r.user_id)
        item["reporter"] = {"name": reporter.name, "email": reporter.email} if reporter else None
        item["category_label"] = CATEGORY_LABELS.get(r.category, r.category)
        items.append(item)
    return {"items": items, "total": total}


@router.patch("/reports/{report_id}/status")
def update_report_status(report_id: int, payload: ReportStatusRequest, db: Session = Depends(get_db)):
    report = db.query(CommunityReport).filter(CommunityReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    report.status = payload.status
    alert_created = None
    if payload.status == "verified" and report.category in ACCESSIBILITY_CATEGORIES:
        stop_id = None
        if report.lat is not None and report.lon is not None:
            best = None
            for s in db.query(Stop).all():
                d = haversine_km(report.lat, report.lon, s.lat, s.lon)
                if d <= 5 and (best is None or d < best[0]):
                    best = (d, s.id)
            if best:
                stop_id = best[1]
        alert = TransportAlert(
            title=f"Community verified: {CATEGORY_LABELS.get(report.category, report.category)} at {report.location_name}",
            description=report.description[:500],
            stop_id=stop_id, severity="warning", source_type="community_verified", active=True,
        )
        db.add(alert)
        db.flush()
        alert_created = alert.id
    if report.user_id:
        msg = f"Your report at {report.location_name} is now marked '{payload.status.replace('_', ' ')}'."
        notify(db, report.user_id, "Community report update", msg, kind="report")
    db.commit()
    db.refresh(report)
    counts = vote_counts(db, [report.id]).get(report.id, {})
    out = serialize_report(report, counts)
    out["alert_created"] = alert_created
    return out


@router.get("/users")
def admin_users(limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    total = db.query(User).count()
    rows = db.query(User).order_by(User.id.desc()).offset(offset).limit(limit).all()
    return {
        "items": [{
            "id": u.id, "name": u.name, "email": u.email, "role": u.role, "created_at": iso(u.created_at),
        } for u in rows],
        "total": total,
    }


@router.get("/errors")
def admin_errors(limit: int = Query(50, ge=1, le=200), db: Session = Depends(get_db)):
    rows = db.query(APIErrorLog).order_by(APIErrorLog.id.desc()).limit(limit).all()
    return {"items": [{
        "id": e.id, "path": e.path, "method": e.method, "status_code": e.status_code,
        "created_at": iso(e.created_at),
    } for e in rows], "total": db.query(APIErrorLog).count()}
