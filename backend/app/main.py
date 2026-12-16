from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from .config import settings
from .database import SessionLocal, get_db
from .models import APIErrorLog
from .routers import admin, alerts, assistant, auth, gtfs, journeys, locations, notifications, preferences, reports
from .seed import init_db

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("transitiq")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description=(
        "TRANSITIQ – Intelligent, Inclusive and Personalized Public Transport Journey Planner. "
        "Transport routes, fares, schedules and accessibility labels come from a clearly labelled "
        "demo sample dataset unless real GTFS data is imported by an administrator."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


def _log_error(path: str, method: str, status_code: int, detail: str = "") -> None:
    try:
        db = SessionLocal()
        db.add(APIErrorLog(path=path[:300], method=method[:10], status_code=status_code, detail=detail[:500]))
        db.commit()
        db.close()
    except Exception:
        pass


@app.middleware("http")
async def error_logging_middleware(request: Request, call_next):
    response = await call_next(request)
    if response.status_code >= 400 and not request.url.path.startswith("/uploads"):
        _log_error(request.url.path, request.method, response.status_code)
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    _log_error(request.url.path, request.method, 500)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(settings.UPLOAD_DIR)), name="uploads")

app.include_router(auth.router)
app.include_router(locations.router)
app.include_router(preferences.router)
app.include_router(journeys.router)
app.include_router(journeys.saved_router)
app.include_router(journeys.history_router)
app.include_router(reports.router)
app.include_router(notifications.router)
app.include_router(assistant.router)
app.include_router(alerts.router)
app.include_router(admin.router)
app.include_router(gtfs.router)


@app.get("/api/health", tags=["health"])
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "version": settings.VERSION,
        "database": "ok",
        "time": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/", include_in_schema=False)
def root():
    return {
        "name": "TRANSITIQ API",
        "version": settings.VERSION,
        "docs": "/docs",
        "health": "/api/health",
        "notice": "Transport data is demo sample data unless GTFS data is imported.",
    }
