from __future__ import annotations

import os
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import client_key, get_current_user, get_optional_user, rate_limiter
from ..models import CommunityReport, ReportFlag, ReportVote, User
from ..schemas import VoteRequest
from ..serializers import iso

router = APIRouter(prefix="/api/reports", tags=["community reports"])

CATEGORIES = {
    "broken_lift", "broken_ramp", "blocked_footpath", "inaccessible_bus_stop",
    "inaccessible_station", "stairs", "crowding", "delays", "obstacles", "other",
}
STATUSES = {"pending", "under_review", "verified", "resolved", "rejected"}
ACCESSIBILITY_CATEGORIES = {
    "broken_lift", "broken_ramp", "blocked_footpath", "inaccessible_bus_stop",
    "inaccessible_station", "stairs", "obstacles",
}
IMAGE_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}


def vote_counts(db: Session, report_ids: list[int]) -> dict[int, dict]:
    counts = {rid: {"confirm": 0, "disagree": 0} for rid in report_ids}
    if not report_ids:
        return counts
    rows = db.query(ReportVote.report_id, ReportVote.vote, func.count(ReportVote.id)).filter(
        ReportVote.report_id.in_(report_ids)
    ).group_by(ReportVote.report_id, ReportVote.vote).all()
    for rid, vote, cnt in rows:
        if rid in counts and vote in ("confirm", "disagree"):
            counts[rid][vote] = cnt
    return counts


def serialize_report(r: CommunityReport, counts: dict, my_vote: Optional[str] = None) -> dict:
    verified = r.status == "verified"
    is_demo = r.user_id is None and r.description.startswith("[Demo sample")
    return {
        "id": r.id, "category": r.category, "description": r.description,
        "location_name": r.location_name, "lat": r.lat, "lon": r.lon,
        "status": r.status, "image_url": f"/uploads/{r.image_path}" if r.image_path else None,
        "confirm_count": counts.get("confirm", 0), "disagree_count": counts.get("disagree", 0),
        "flag_count": r.flag_count, "my_vote": my_vote,
        "created_at": iso(r.created_at), "updated_at": iso(r.updated_at),
        "verified": verified,
        "verification_label": "Verified by moderator" if verified else "User reported (not verified)",
        "is_demo": is_demo,
    }


@router.get("")
def list_reports(
    status: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    q = db.query(CommunityReport)
    if status:
        if status not in STATUSES:
            raise HTTPException(status_code=400, detail="Invalid status filter")
        q = q.filter(CommunityReport.status == status)
    if category:
        if category not in CATEGORIES:
            raise HTTPException(status_code=400, detail="Invalid category filter")
        q = q.filter(CommunityReport.category == category)
    total = q.count()
    rows = q.order_by(CommunityReport.id.desc()).offset(offset).limit(limit).all()
    ids = [r.id for r in rows]
    counts = vote_counts(db, ids)
    my_votes = {}
    if user and ids:
        for v in db.query(ReportVote).filter(ReportVote.user_id == user.id, ReportVote.report_id.in_(ids)).all():
            my_votes[v.report_id] = v.vote
    return {
        "items": [serialize_report(r, counts.get(r.id, {}), my_votes.get(r.id)) for r in rows],
        "total": total, "limit": limit, "offset": offset,
    }


@router.post("", status_code=201)
async def create_report(
    request: Request,
    category: str = Form(...),
    description: str = Form(...),
    location_name: str = Form(...),
    lat: Optional[float] = Form(None),
    lon: Optional[float] = Form(None),
    image: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    if not rate_limiter.check(client_key(request, "report-create"), 5, 600):
        raise HTTPException(status_code=429, detail="Too many reports submitted. Please wait before trying again.")
    if category not in CATEGORIES:
        raise HTTPException(status_code=400, detail="Invalid report category")
    description = description.strip()
    location_name = location_name.strip()
    if len(location_name) < 2 or len(location_name) > 200:
        raise HTTPException(status_code=400, detail="Location name must be 2 to 200 characters")
    if len(description) < 5 or len(description) > 1000:
        raise HTTPException(status_code=400, detail="Description must be 5 to 1000 characters")
    if (lat is None) != (lon is None):
        raise HTTPException(status_code=400, detail="Provide both latitude and longitude, or neither")
    if lat is not None and not (6.0 <= lat <= 38.0 and 68.0 <= lon <= 98.0):
        raise HTTPException(status_code=400, detail="Coordinates are outside India")

    image_path = None
    if image is not None and image.filename:
        ext = IMAGE_TYPES.get((image.content_type or "").lower())
        if not ext:
            raise HTTPException(status_code=400, detail="Image must be JPEG, PNG or WebP")
        data = await image.read(settings.MAX_UPLOAD_BYTES + 1)
        if len(data) > settings.MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=400, detail="Image is larger than 2 MB")
        if len(data) == 0:
            raise HTTPException(status_code=400, detail="Image file is empty")
        settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        filename = f"{uuid.uuid4().hex}{ext}"
        with open(os.path.join(settings.UPLOAD_DIR, filename), "wb") as fh:
            fh.write(data)
        image_path = filename

    report = CommunityReport(
        user_id=user.id if user else None, category=category, description=description,
        location_name=location_name, lat=lat, lon=lon, status="pending", image_path=image_path,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return serialize_report(report, {})


@router.post("/{report_id}/vote")
def vote_report(
    report_id: int,
    payload: VoteRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not rate_limiter.check(client_key(request, "report-vote"), 60, 60):
        raise HTTPException(status_code=429, detail="Too many votes. Please slow down.")
    report = db.query(CommunityReport).filter(CommunityReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    if report.user_id == user.id:
        raise HTTPException(status_code=400, detail="You cannot vote on your own report")
    existing = db.query(ReportVote).filter(ReportVote.report_id == report_id, ReportVote.user_id == user.id).first()
    my_vote = None
    if existing:
        if existing.vote == payload.vote:
            db.delete(existing)
        else:
            existing.vote = payload.vote
            my_vote = payload.vote
    else:
        db.add(ReportVote(report_id=report_id, user_id=user.id, vote=payload.vote))
        my_vote = payload.vote
    db.commit()
    counts = vote_counts(db, [report_id]).get(report_id, {})
    return {"confirm_count": counts.get("confirm", 0), "disagree_count": counts.get("disagree", 0), "my_vote": my_vote}


@router.post("/{report_id}/flag")
def flag_report(report_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    report = db.query(CommunityReport).filter(CommunityReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    existing = db.query(ReportFlag).filter(ReportFlag.report_id == report_id, ReportFlag.user_id == user.id).first()
    if not existing:
        db.add(ReportFlag(report_id=report_id, user_id=user.id))
        report.flag_count += 1
        if report.flag_count >= 5 and report.status == "pending":
            report.status = "under_review"
        db.commit()
    return {"ok": True, "flag_count": report.flag_count}
