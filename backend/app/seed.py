from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

from .config import settings
from .data.karnataka import build_dataset
from .database import Base, SessionLocal, engine
from .models import CommunityReport, Stop, TransportAlert, TransportRoute, User, UserPreference
from .security import hash_password

logger = logging.getLogger("transitiq.seed")

DEMO_REPORTS = [
    {
        "category": "broken_lift",
        "description": "[Demo sample report] Example of a user-reported broken lift at a metro station. Not a real report.",
        "location_name": "Majestic Metro Station, Bengaluru",
        "lat": 12.9775, "lon": 77.5715, "status": "verified",
    },
    {
        "category": "blocked_footpath",
        "description": "[Demo sample report] Example of a blocked footpath near a bus stop. Not a real report.",
        "location_name": "Mysuru City Bus Stand",
        "lat": 12.3070, "lon": 76.6520, "status": "under_review",
    },
    {
        "category": "crowding",
        "description": "[Demo sample report] Example of crowding reported at a bus stop. Not a real report.",
        "location_name": "Hubballi Old Bus Stand",
        "lat": 15.3600, "lon": 75.1250, "status": "pending",
    },
]


def seed_transport_data(db) -> None:
    if db.query(Stop).count() > 0:
        return
    dataset = build_dataset()
    for s in dataset["stops"]:
        db.add(Stop(
            id=s["id"], name=s["name"], city=s["city"], district=s["district"],
            lat=s["lat"], lon=s["lon"], accessibility=s["accessibility"],
            facilities=json.dumps(s["facilities"]), aliases=json.dumps(s["aliases"], ensure_ascii=False),
            source_type=s["source_type"], updated_at=s["updated_at"],
        ))
    for r in dataset["routes"]:
        db.add(TransportRoute(
            id=r["id"], name=r["name"], operator=r["operator"], mode=r["mode"],
            stop_ids=json.dumps(r["stop_ids"]), speed_kmh=r["speed_kmh"], dwell_min=r["dwell_min"],
            board_wait_min=r["board_wait_min"], source_type=r["source_type"], updated_at=r["updated_at"],
        ))
    db.commit()
    logger.info("Seeded %d stops and %d demo routes", len(dataset["stops"]), len(dataset["routes"]))


def seed_alerts(db) -> None:
    if db.query(TransportAlert).count() > 0:
        return
    alerts = [
        TransportAlert(
            title="Demo alert: lift maintenance at Majestic Metro Station",
            description="Sample alert for demonstration only. It is not real-time information.",
            mode="metro", stop_id="metro-majestic", severity="warning", source_type="demo_sample", active=True,
        ),
        TransportAlert(
            title="Demo alert: reported delay on Bengaluru – Mysuru corridor",
            description="Sample alert for demonstration only. It is not real-time information.",
            mode="bus", route_id="bus-corridor-1", severity="info", source_type="demo_sample", active=True,
        ),
    ]
    db.add_all(alerts)
    db.commit()


def seed_reports(db) -> None:
    if db.query(CommunityReport).count() > 0:
        return
    for item in DEMO_REPORTS:
        db.add(CommunityReport(
            user_id=None, category=item["category"], description=item["description"],
            location_name=item["location_name"], lat=item["lat"], lon=item["lon"],
            status=item["status"], created_at=datetime.now(timezone.utc),
        ))
    db.commit()


def seed_users(db) -> None:
    admin = db.query(User).filter(User.email == settings.ADMIN_EMAIL.lower()).first()
    if not admin:
        admin = User(
            email=settings.ADMIN_EMAIL.lower(), name="TRANSITIQ Admin",
            password_hash=hash_password(settings.ADMIN_PASSWORD), role="admin",
        )
        db.add(admin)
        db.flush()
        db.add(UserPreference(user_id=admin.id))
        logger.info("Created default admin account: %s", settings.ADMIN_EMAIL)
    demo = db.query(User).filter(User.email == settings.DEMO_USER_EMAIL.lower()).first()
    if not demo:
        demo = User(
            email=settings.DEMO_USER_EMAIL.lower(), name="Demo Traveller",
            password_hash=hash_password(settings.DEMO_USER_PASSWORD), role="user",
        )
        db.add(demo)
        db.flush()
        db.add(UserPreference(user_id=demo.id))
        logger.info("Created demo user account: %s", settings.DEMO_USER_EMAIL)
    db.commit()


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_users(db)
        if settings.SEED_DEMO_DATA:
            seed_transport_data(db)
            seed_alerts(db)
            seed_reports(db)
    finally:
        db.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    init_db()
    print("Database initialised.")
