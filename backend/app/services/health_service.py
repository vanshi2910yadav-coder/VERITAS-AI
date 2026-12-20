
"""Health diagnostic service checking SQLite, PostgreSQL, and backend modules."""

from __future__ import annotations

import time
from datetime import datetime, timezone

from app.config import Settings
from app.database.repository import ping_database
from app.ml.registry import get_ml_status
from app.schemas import DatabaseHealth, HealthResponse, MLModuleStatus

_PROCESS_STARTED_AT = time.monotonic()


def build_health_report(settings: Settings) -> HealthResponse:
    """Gather operational health data from the configured database and modules."""
    uptime_seconds = round(time.monotonic() - _PROCESS_STARTED_AT, 2)
    timestamp = datetime.now(timezone.utc).isoformat()

    database_url = str(settings.database_path)
    database_engine = (
        "postgresql"
        if database_url.startswith(("postgres://", "postgresql://"))
        else "sqlite"
    )

    try:
        latency_ms, intake_records = ping_database(settings.database_path)

        db_health = DatabaseHealth(
            engine=database_engine,
            connected=True,
            latency_ms=latency_ms,
            intake_records=intake_records,
        )
        overall_status = "ok"

    except Exception:
        db_health = DatabaseHealth(
            engine=database_engine,
            connected=False,
            error="Database connection or health check failed.",
        )
        overall_status = "degraded"

    ml_info = get_ml_status()
    ml_ready = bool(ml_info.get("pipeline_ready", False))

    return HealthResponse(
        status=overall_status,
        service="veritas-ai-backend",
        version=settings.app_version,
        environment=settings.environment,
        stage=str(ml_info.get("stage", "stage_1_foundation")),
        timestamp=timestamp,
        uptime_seconds=uptime_seconds,
        database=db_health,
        modules={
            "routes": True,
            "services": True,
            "database": db_health.connected,
            "ml": ml_ready,
        },
        ml=MLModuleStatus(**ml_info),
    )
