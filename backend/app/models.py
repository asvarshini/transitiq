from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    name = Column(String(120), nullable=False)
    password_hash = Column(String(512), nullable=False)
    role = Column(String(20), nullable=False, default="user")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    preferences = relationship("UserPreference", uselist=False, back_populates="user", cascade="all, delete-orphan")
    saved_journeys = relationship("SavedJourney", back_populates="user", cascade="all, delete-orphan")
    favourites = relationship("FavouriteLocation", back_populates="user", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")


class UserPreference(Base):
    __tablename__ = "user_preferences"
    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    language = Column(String(8), default="en", nullable=False)
    theme = Column(String(10), default="light", nullable=False)
    senior_mode = Column(Boolean, default=False, nullable=False)
    high_contrast = Column(Boolean, default=False, nullable=False)
    text_scale = Column(Float, default=1.0, nullable=False)
    reduced_motion = Column(Boolean, default=False, nullable=False)
    wheelchair = Column(Boolean, default=False, nullable=False)
    step_free = Column(Boolean, default=False, nullable=False)
    avoid_stairs = Column(Boolean, default=False, nullable=False)
    require_verified_accessible = Column(Boolean, default=False, nullable=False)
    max_walking_m = Column(Integer, default=3000, nullable=False)
    max_transfers = Column(Integer, default=3, nullable=False)
    preferred_modes = Column(Text, default='["bus","city_bus","metro","train"]', nullable=False)
    voice_output = Column(Boolean, default=False, nullable=False)
    notify_departure = Column(Boolean, default=True, nullable=False)
    notify_disruption = Column(Boolean, default=True, nullable=False)
    notify_accessibility = Column(Boolean, default=True, nullable=False)

    user = relationship("User", back_populates="preferences")


class SavedJourney(Base):
    __tablename__ = "saved_journeys"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    source_name = Column(String(250), nullable=False)
    source_lat = Column(Float, nullable=False)
    source_lon = Column(Float, nullable=False)
    dest_name = Column(String(250), nullable=False)
    dest_lat = Column(Float, nullable=False)
    dest_lon = Column(Float, nullable=False)
    route_json = Column(Text, nullable=False, default="{}")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="saved_journeys")


class FavouriteLocation(Base):
    __tablename__ = "favourite_locations"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String(250), nullable=False)
    lat = Column(Float, nullable=False)
    lon = Column(Float, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="favourites")


class JourneySearch(Base):
    __tablename__ = "journey_searches"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    source_name = Column(String(250), nullable=False)
    source_lat = Column(Float, nullable=False)
    source_lon = Column(Float, nullable=False)
    dest_name = Column(String(250), nullable=False)
    dest_lat = Column(Float, nullable=False)
    dest_lon = Column(Float, nullable=False)
    depart_at = Column(String(64), nullable=True)
    preferences_json = Column(Text, nullable=False, default="{}")
    result_count = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Stop(Base):
    __tablename__ = "stops"
    id = Column(String(120), primary_key=True)
    name = Column(String(200), nullable=False, index=True)
    city = Column(String(120), nullable=False)
    district = Column(String(120), nullable=False)
    lat = Column(Float, nullable=False)
    lon = Column(Float, nullable=False)
    accessibility = Column(String(32), nullable=False, default="unknown")
    facilities = Column(Text, nullable=False, default="[]")
    aliases = Column(Text, nullable=False, default="[]")
    source_type = Column(String(32), nullable=False, default="demo_sample")
    updated_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class TransportRoute(Base):
    __tablename__ = "transport_routes"
    id = Column(String(120), primary_key=True)
    name = Column(String(300), nullable=False)
    operator = Column(String(200), nullable=False)
    mode = Column(String(32), nullable=False)
    stop_ids = Column(Text, nullable=False, default="[]")
    speed_kmh = Column(Float, nullable=False, default=40.0)
    dwell_min = Column(Float, nullable=False, default=1.0)
    board_wait_min = Column(Float, nullable=False, default=8.0)
    source_type = Column(String(32), nullable=False, default="demo_sample")
    updated_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class CommunityReport(Base):
    __tablename__ = "community_reports"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    category = Column(String(60), nullable=False)
    description = Column(Text, nullable=False)
    location_name = Column(String(250), nullable=False)
    lat = Column(Float, nullable=True)
    lon = Column(Float, nullable=True)
    status = Column(String(24), nullable=False, default="pending")
    image_path = Column(String(300), nullable=True)
    flag_count = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class ReportVote(Base):
    __tablename__ = "report_votes"
    __table_args__ = (UniqueConstraint("report_id", "user_id", name="uq_report_user_vote"),)
    id = Column(Integer, primary_key=True)
    report_id = Column(Integer, ForeignKey("community_reports.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    vote = Column(String(16), nullable=False)  # confirm | disagree
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class ReportFlag(Base):
    __tablename__ = "report_flags"
    __table_args__ = (UniqueConstraint("report_id", "user_id", name="uq_report_user_flag"),)
    id = Column(Integer, primary_key=True)
    report_id = Column(Integer, ForeignKey("community_reports.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class TransportAlert(Base):
    __tablename__ = "transport_alerts"
    id = Column(Integer, primary_key=True)
    title = Column(String(250), nullable=False)
    description = Column(Text, nullable=False, default="")
    mode = Column(String(32), nullable=True)
    route_id = Column(String(120), nullable=True)
    stop_id = Column(String(120), nullable=True)
    severity = Column(String(24), nullable=False, default="info")
    source_type = Column(String(32), nullable=False, default="demo_sample")
    active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(250), nullable=False)
    body = Column(Text, nullable=False, default="")
    kind = Column(String(32), nullable=False, default="info")
    read = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="notifications")


class GeocodeCache(Base):
    __tablename__ = "geocode_cache"
    query_key = Column(String(300), primary_key=True)
    results_json = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class GTFSImport(Base):
    __tablename__ = "gtfs_imports"
    id = Column(Integer, primary_key=True)
    filename = Column(String(250), nullable=False)
    status = Column(String(24), nullable=False, default="completed")
    stops_imported = Column(Integer, nullable=False, default=0)
    routes_imported = Column(Integer, nullable=False, default=0)
    trips_seen = Column(Integer, nullable=False, default=0)
    message = Column(Text, nullable=False, default="")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class APIErrorLog(Base):
    __tablename__ = "api_error_logs"
    id = Column(Integer, primary_key=True)
    path = Column(String(300), nullable=False)
    method = Column(String(10), nullable=False)
    status_code = Column(Integer, nullable=False)
    detail = Column(Text, nullable=False, default="")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
