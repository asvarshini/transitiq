"""GTFS static import (admin only).

Imports stops.txt, routes.txt, trips.txt and stop_times.txt from a GTFS zip
into the local database as static routes. calendar.txt / calendar_dates.txt are
read and counted, but date-specific timetable filtering is not applied yet.
GTFS-Realtime is not implemented.
"""
from __future__ import annotations

import csv
import io
import zipfile
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_admin
from ..models import GTFSImport, Stop, TransportRoute
from ..serializers import iso
from ..services.network import invalidate_network_cache

router = APIRouter(prefix="/api/admin/gtfs", tags=["gtfs"], dependencies=[Depends(require_admin)])

MAX_ZIP_BYTES = 25 * 1024 * 1024
MAX_STOPS = 3000
MAX_ROUTES = 300
MAX_STOP_TIMES = 300000

ROUTE_TYPE_MAP = {
    "0": "train", "1": "metro", "2": "train", "3": "bus", "4": "metro", "5": "metro",
    "6": "metro", "7": "metro", "11": "bus", "12": "metro",
}
SPEEDS = {"bus": 38.0, "train": 55.0, "metro": 32.0}


def _member(zf: zipfile.ZipFile, filename: str):
    for name in zf.namelist():
        if name == filename or name.endswith("/" + filename):
            return name
    return None


def _rows(zf: zipfile.ZipFile, filename: str):
    member = _member(zf, filename)
    if not member:
        return None
    with zf.open(member) as fh:
        text = io.TextIOWrapper(fh, encoding="utf-8-sig", errors="replace")
        return list(csv.DictReader(text))


@router.post("/import")
async def import_gtfs(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename or not file.filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="Upload a GTFS .zip file")
    data = await file.read(MAX_ZIP_BYTES + 1)
    if len(data) > MAX_ZIP_BYTES:
        raise HTTPException(status_code=400, detail="GTFS zip is larger than 25 MB")
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise HTTPException(status_code=400, detail="File is not a valid zip archive")

    stops_rows = _rows(zf, "stops.txt")
    routes_rows = _rows(zf, "routes.txt")
    trips_rows = _rows(zf, "trips.txt")
    stop_times_rows = _rows(zf, "stop_times.txt")
    if stops_rows is None or routes_rows is None or trips_rows is None or stop_times_rows is None:
        raise HTTPException(status_code=400, detail="GTFS zip must contain stops.txt, routes.txt, trips.txt and stop_times.txt")
    calendar_rows = _rows(zf, "calendar.txt") or []
    calendar_date_rows = _rows(zf, "calendar_dates.txt") or []

    now = datetime.now(timezone.utc)
    stops_imported = 0
    id_map: dict[str, str] = {}
    for row in stops_rows[:MAX_STOPS]:
        gid = (row.get("stop_id") or "").strip()
        name = (row.get("stop_name") or "").strip()
        try:
            lat = float(row.get("stop_lat") or "")
            lon = float(row.get("stop_lon") or "")
        except ValueError:
            continue
        if not gid or not name:
            continue
        sid = f"gtfs-{gid}"[:120]
        id_map[gid] = sid
        existing = db.query(Stop).filter(Stop.id == sid).first()
        if existing:
            existing.name, existing.lat, existing.lon = name[:200], lat, lon
            existing.source_type = "gtfs"
            existing.updated_at = now
        else:
            db.add(Stop(
                id=sid, name=name[:200], city=name[:120], district="GTFS import",
                lat=lat, lon=lon, accessibility="unknown", facilities="[]", aliases="[]",
                source_type="gtfs", updated_at=now,
            ))
        stops_imported += 1

    route_meta = {}
    for row in routes_rows[:2000]:
        rid = (row.get("route_id") or "").strip()
        if not rid:
            continue
        name = (row.get("route_long_name") or row.get("route_short_name") or f"Route {rid}").strip()
        route_type = (row.get("route_type") or "3").strip()
        route_meta[rid] = {"name": name[:250], "mode": ROUTE_TYPE_MAP.get(route_type, "bus")}

    trips_by_route: dict[str, list[str]] = {}
    for row in trips_rows[:200000]:
        tid = (row.get("trip_id") or "").strip()
        rid = (row.get("route_id") or "").strip()
        if tid and rid:
            trips_by_route.setdefault(rid, []).append(tid)

    stop_times: dict[str, list[tuple[int, str]]] = {}
    for idx, row in enumerate(stop_times_rows[:MAX_STOP_TIMES]):
        tid = (row.get("trip_id") or "").strip()
        sid = (row.get("stop_id") or "").strip()
        if not tid or sid not in id_map:
            continue
        try:
            seq = int(float(row.get("stop_sequence") or idx))
        except ValueError:
            seq = idx
        stop_times.setdefault(tid, []).append((seq, id_map[sid]))

    routes_imported = 0
    for rid, trips in trips_by_route.items():
        if routes_imported >= MAX_ROUTES:
            break
        meta = route_meta.get(rid, {"name": f"GTFS route {rid}", "mode": "bus"})
        unique_shapes = []
        seen_sequences = set()
        for tid in trips:
            seqs = stop_times.get(tid, [])
            if len(seqs) < 2:
                continue
            ordered = [sid for _, sid in sorted(seqs)]
            key = tuple(ordered)
            if key in seen_sequences:
                continue
            seen_sequences.add(key)
            unique_shapes.append((tid, ordered))
            if len(unique_shapes) >= 2:
                break
        for n, (tid, ordered) in enumerate(unique_shapes):
            r_id = f"gtfs-{rid}-{tid}"[:120]
            r_name = f"{meta['name']}" + (f" ({n + 1})" if len(unique_shapes) > 1 else "")
            existing = db.query(TransportRoute).filter(TransportRoute.id == r_id).first()
            if existing:
                existing.name = r_name[:300]
                existing.stop_ids = __import__("json").dumps(ordered)
                existing.source_type = "gtfs"
                existing.updated_at = now
            else:
                db.add(TransportRoute(
                    id=r_id, name=r_name[:300], operator="GTFS import", mode=meta["mode"],
                    stop_ids=__import__("json").dumps(ordered), speed_kmh=SPEEDS.get(meta["mode"], 38.0),
                    dwell_min=1.0, board_wait_min=10.0, source_type="gtfs", updated_at=now,
                ))
            routes_imported += 1

    message = (
        f"Imported {stops_imported} stops and {routes_imported} route shapes from a static GTFS zip. "
        f"Calendar rows read: {len(calendar_rows)}; calendar_dates rows read: {len(calendar_date_rows)}. "
        "Date-specific timetable filtering and GTFS-Realtime are not enabled. "
        "Imported stops are marked 'Accessibility not verified'."
    )
    record = GTFSImport(
        filename=(file.filename or "gtfs.zip")[:250], status="completed",
        stops_imported=stops_imported, routes_imported=routes_imported,
        trips_seen=min(len(trips_rows), 200000), message=message,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    invalidate_network_cache()
    return {
        "id": record.id, "filename": record.filename, "status": record.status,
        "stops_imported": stops_imported, "routes_imported": routes_imported,
        "trips_seen": record.trips_seen, "calendar_rows": len(calendar_rows),
        "calendar_dates_rows": len(calendar_date_rows), "message": message,
        "created_at": iso(record.created_at),
    }


@router.get("/imports")
def list_imports(db: Session = Depends(get_db)):
    rows = db.query(GTFSImport).order_by(GTFSImport.id.desc()).limit(20).all()
    return {"items": [{
        "id": r.id, "filename": r.filename, "status": r.status,
        "stops_imported": r.stops_imported, "routes_imported": r.routes_imported,
        "trips_seen": r.trips_seen, "message": r.message, "created_at": iso(r.created_at),
    } for r in rows]}
