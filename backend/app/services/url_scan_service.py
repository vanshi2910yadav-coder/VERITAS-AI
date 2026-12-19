"""URL phishing scan orchestration combining Stage 1 intake and Stage 2 ML inference."""

from __future__ import annotations

import json
import uuid
from dataclasses import asdict
from datetime import datetime, timezone

from fastapi import HTTPException, status

from app.config import Settings
from app.database.repository import insert_url_scan_result, list_recent_url_scans
from app.ml.url_detector import ModelArtifactNotFoundError, predict_url_risk
from app.schemas import (
    ModelTestMetrics,
    RecentURLScanItem,
    URLRiskSignalSchema,
    URLScanResponse,
)
from app.services.intake_service import process_url_intake


def scan_url_with_ml(url: str, settings: Settings) -> URLScanResponse:
    """Validate/log URL intake, run trained phishing ML model, and persist result."""
    intake = process_url_intake(url, settings)

    try:
        prediction = predict_url_risk(intake.parsed.canonical_url)
    except ModelArtifactNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    scan_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc).isoformat()
    signals_dicts = [asdict(sig) for sig in prediction.signals]

    insert_url_scan_result(
        settings.database_path,
        scan_id=scan_id,
        intake_id=intake.id,
        canonical_url=intake.parsed.canonical_url,
        hostname=intake.parsed.hostname,
        predicted_label=prediction.predicted_label,
        verdict=prediction.verdict,
        phishing_probability=prediction.phishing_probability,
        model_confidence=prediction.model_confidence,
        risk_score=prediction.risk_score,
        model_version=prediction.model_version,
        signals_json=json.dumps(signals_dicts),
        created_at=created_at,
    )

    return URLScanResponse(
        scan_id=scan_id,
        intake_id=intake.id,
        parsed=intake.parsed,
        predicted_label=prediction.predicted_label,  # type: ignore[arg-type]
        verdict=prediction.verdict,  # type: ignore[arg-type]
        phishing_probability=prediction.phishing_probability,
        legitimate_probability=prediction.legitimate_probability,
        model_confidence=prediction.model_confidence,
        risk_score=prediction.risk_score,
        model_version=prediction.model_version,
        model_test_metrics=ModelTestMetrics(**prediction.test_metrics),
        signals=[URLRiskSignalSchema(**item) for item in signals_dicts],
        safety_disclaimer=prediction.safety_disclaimer,
        created_at=created_at,
    )


def fetch_recent_url_scans(settings: Settings, limit: int = 8) -> list[RecentURLScanItem]:
    """Return recent persisted ML URL scans."""
    rows = list_recent_url_scans(settings.database_path, limit=limit)
    return [RecentURLScanItem(**row) for row in rows]
