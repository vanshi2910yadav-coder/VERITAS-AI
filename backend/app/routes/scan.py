
"""Stage 2 ML URL phishing detection and unified scan history routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status

from app.config import Settings, get_settings
from app.database.repository import list_recent_scan_history
from app.schemas import (
    RecentScanHistoryItem,
    RecentURLScanItem,
    URLIntakeRequest,
    URLScanResponse,
)
from app.services.url_scan_service import fetch_recent_url_scans, scan_url_with_ml

router = APIRouter(prefix="/api", tags=["scan"])


@router.post(
    "/scan/url",
    response_model=URLScanResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Analyze a URL with the trained Scikit-learn phishing detector",
)
def scan_url(
    payload: URLIntakeRequest,
    settings: Settings = Depends(get_settings),
) -> URLScanResponse:
    return scan_url_with_ml(payload.url, settings)


@router.get(
    "/scans/recent",
    response_model=list[RecentURLScanItem],
    summary="List recent ML URL scan results stored in SQLite",
)
def recent_scans(
    limit: int = Query(default=8, ge=1, le=50),
    settings: Settings = Depends(get_settings),
) -> list[RecentURLScanItem]:
    return fetch_recent_url_scans(settings, limit=limit)


@router.get(
    "/scans/history",
    response_model=list[RecentScanHistoryItem],
    summary="List recent URL, file, and email scans together",
)
def recent_scan_history(
    limit: int = Query(default=10, ge=1, le=50),
    settings: Settings = Depends(get_settings),
) -> list[RecentScanHistoryItem]:
    history = list_recent_scan_history(settings.database_path, limit=limit)
    return [
        RecentScanHistoryItem(**item)
        for item in history
    ]
