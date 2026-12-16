from __future__ import annotations

import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent


def _env_bool(name: str, default: bool = False) -> bool:
    val = os.getenv(name)
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "on"}


class Settings:
    APP_NAME = "TRANSITIQ API"
    VERSION = "1.0.0"
    DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{(BACKEND_DIR / 'transitiq.db').as_posix()}")
    JWT_SECRET = os.getenv("JWT_SECRET", "dev-only-change-me-in-production")
    JWT_ALGORITHM = "HS256"
    JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", str(60 * 24 * 7)))
    CORS_ORIGINS = [o.strip() for o in os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173"
    ).split(",") if o.strip()]
    ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@transitiq.in")
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "Admin@123")
    DEMO_USER_EMAIL = os.getenv("DEMO_USER_EMAIL", "demo@transitiq.in")
    DEMO_USER_PASSWORD = os.getenv("DEMO_USER_PASSWORD", "Demo@123")
    NOMINATIM_URL = os.getenv("NOMINATIM_URL", "https://nominatim.openstreetmap.org")
    NOMINATIM_USER_AGENT = os.getenv("NOMINATIM_USER_AGENT", "TRANSITIQ-Hackathon/1.0 (student project)")
    GEOCODING_ONLINE = _env_bool("GEOCODING_ONLINE", True)
    UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", str(BACKEND_DIR / "uploads")))
    MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(2 * 1024 * 1024)))
    # Optional LLM (OpenAI-compatible chat completions endpoint). Stored on backend only.
    LLM_API_KEY = os.getenv("LLM_API_KEY", "")
    LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
    LLM_TIMEOUT_SECONDS = float(os.getenv("LLM_TIMEOUT_SECONDS", "20"))
    SEED_DEMO_DATA = _env_bool("SEED_DEMO_DATA", True)


settings = Settings()
