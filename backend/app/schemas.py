from __future__ import annotations

import re
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field, field_validator

LANGUAGES = ["en", "kn", "hi", "ta", "te", "ml", "mr", "bn", "ur", "gu", "pa", "or", "as"]
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str = Field(min_length=5, max_length=200)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def check_email(cls, v: str) -> str:
        v = v.strip().lower()
        if not EMAIL_RE.match(v):
            raise ValueError("Enter a valid email address")
        return v

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        v = " ".join(v.split())
        if len(v) < 2:
            raise ValueError("Name is too short")
        return v


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=200)
    password: str = Field(min_length=1, max_length=128)


class UpdateProfileRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)


class PreferencesUpdate(BaseModel):
    language: Optional[Literal["en", "kn", "hi", "ta", "te", "ml", "mr", "bn", "ur", "gu", "pa", "or", "as"]] = None
    theme: Optional[Literal["light", "dark"]] = None
    senior_mode: Optional[bool] = None
    high_contrast: Optional[bool] = None
    text_scale: Optional[float] = Field(default=None, ge=0.9, le=1.6)
    reduced_motion: Optional[bool] = None
    wheelchair: Optional[bool] = None
    step_free: Optional[bool] = None
    avoid_stairs: Optional[bool] = None
    require_verified_accessible: Optional[bool] = None
    max_walking_m: Optional[int] = Field(default=None, ge=100, le=15000)
    max_transfers: Optional[int] = Field(default=None, ge=0, le=5)
    preferred_modes: Optional[list[Literal["bus", "city_bus", "metro", "train"]]] = None
    voice_output: Optional[bool] = None
    notify_departure: Optional[bool] = None
    notify_disruption: Optional[bool] = None
    notify_accessibility: Optional[bool] = None


class PlaceIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    lat: float = Field(ge=6.0, le=38.0)
    lon: float = Field(ge=68.0, le=98.0)


class JourneyPlanRequest(BaseModel):
    source: PlaceIn
    destination: PlaceIn
    depart_at: Optional[str] = None
    arrive_by: Optional[str] = None
    preferences: dict[str, Any] = Field(default_factory=dict)


class JourneyRecoverRequest(BaseModel):
    route: dict[str, Any]
    preferences: dict[str, Any] = Field(default_factory=dict)
    depart_at: Optional[str] = None


class SavedJourneyCreate(BaseModel):
    name: Optional[str] = Field(default=None, max_length=200)
    source: PlaceIn
    destination: PlaceIn
    route: dict[str, Any] = Field(default_factory=dict)


class FavouriteCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    lat: float = Field(ge=6.0, le=38.0)
    lon: float = Field(ge=68.0, le=98.0)


class AssistantRequest(BaseModel):
    message: str = Field(max_length=1000)
    language: str = Field(default="en", max_length=8)
    context: dict[str, Any] = Field(default_factory=dict)


class VoteRequest(BaseModel):
    vote: Literal["confirm", "disagree"]


class ReportStatusRequest(BaseModel):
    status: Literal["pending", "under_review", "verified", "resolved", "rejected"]
