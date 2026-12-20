"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _parse_csv(raw: str, default: list[str]) -> list[str]:
    if not raw.strip():
        return default
    return [item.strip() for item in raw.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    app_name: str
    app_version: str
    environment: str
    database_path: Path | str
    cors_origins: list[str]
    max_upload_bytes: int


def get_settings() -> Settings:
    default_db = BASE_DIR / "data" / "veritas.db"
    database_url = (
        os.getenv("DATABASE_URL")
        or os.getenv("VERITAS_DATABASE_URL")
        or os.getenv("VERITAS_DB_PATH")
    )
    db_value: Path | str = database_url if database_url else default_db

    cors_env = os.getenv(
        "VERITAS_CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    )
    max_mb = int(os.getenv("VERITAS_MAX_UPLOAD_MB", "25"))

    return Settings(
        app_name="VERITAS AI API",
        app_version="0.1.0",
        environment=os.getenv("VERITAS_ENV", "development"),
        database_path=db_value,
        cors_origins=_parse_csv(
            cors_env,
            ["http://localhost:5173", "http://127.0.0.1:5173"],
        ),
        max_upload_bytes=max(1, max_mb) * 1024 * 1024,
    )