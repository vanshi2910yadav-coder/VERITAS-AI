"""Health check route."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response, status

from app.config import Settings, get_settings
from app.schemas import HealthResponse
from app.services.health_service import build_health_report

router = APIRouter(prefix="/api", tags=["health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Check backend service, SQLite database, and module status",
)
def health_check(
    response: Response,
    settings: Settings = Depends(get_settings),
) -> HealthResponse:
    report = build_health_report(settings)
    if report.status != "ok":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return report
