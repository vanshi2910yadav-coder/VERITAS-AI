
"""Stage 5 email scanning service for VERITAS AI."""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from app.config import Settings
from app.database.repository import insert_email_scan_result
from app.ml.email_analyzer import analyze_email
from app.ml.url_detector import (
    ModelArtifactNotFoundError,
    SAFETY_DISCLAIMER,
    is_url_model_ready,
    predict_url_risk,
)
from app.schemas import (
    EmailScanResponse,
    EmailThreatIndicatorSchema,
    EmailURLPredictionSchema,
)


async def scan_email_file(
    file: UploadFile,
    settings: Settings,
) -> EmailScanResponse:
    """Validate, analyze, and persist an uploaded .eml file."""

    filename = Path(file.filename or "").name

    if not filename or Path(filename).suffix.lower() != ".eml":
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only .eml email files are supported.",
        )

    raw_email = await file.read(settings.max_upload_bytes + 1)

    if len(raw_email) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=(
                f"Email file exceeds the maximum upload size of "
                f"{settings.max_upload_bytes // (1024 * 1024)} MB."
            ),
        )

    if not raw_email.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Email file cannot be empty.",
        )

    try:
        analysis = analyze_email(raw_email)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    url_predictions: list[EmailURLPredictionSchema] = []
    url_ml_available = is_url_model_ready()

    for url in analysis.extracted_urls:
        try:
            prediction = predict_url_risk(url)

            url_predictions.append(
                EmailURLPredictionSchema(
                    url=url,
                    predicted_label=prediction.predicted_label,
                    verdict=prediction.verdict,
                    phishing_probability=prediction.phishing_probability,
                    legitimate_probability=prediction.legitimate_probability,
                    model_confidence=prediction.model_confidence,
                    risk_score=prediction.risk_score,
                    model_version=prediction.model_version,
                )
            )

        except ModelArtifactNotFoundError:
            url_ml_available = False
            url_predictions.append(
                EmailURLPredictionSchema(
                    url=url,
                    error="URL phishing model artifact is unavailable.",
                )
            )

        except Exception:
            url_predictions.append(
                EmailURLPredictionSchema(
                    url=url,
                    error="URL prediction could not be completed.",
                )
            )

    if not url_ml_available:
        for item in url_predictions:
            if item.predicted_label is None and item.error is None:
                item.error = "URL phishing model is unavailable."

    response = EmailScanResponse(
        scan_id=str(uuid.uuid4()),
        filename=filename,
        sender=analysis.sender,
        reply_to=analysis.reply_to,
        subject=analysis.subject,
        body_text=analysis.body_text,
        extracted_urls=analysis.extracted_urls,
        risk_score=analysis.risk_score,
        risk_level=analysis.risk_level,
        indicators=[
            EmailThreatIndicatorSchema(
                code=item.code,
                label=item.label,
                detail=item.detail,
                severity=item.severity,
                points=item.points,
            )
            for item in analysis.indicators
        ],
        summary=analysis.summary,
        analysis_method="static_heuristics",
        url_ml_available=url_ml_available,
        url_predictions=url_predictions,
        safety_disclaimer=SAFETY_DISCLAIMER,
        created_at=datetime.now(timezone.utc).isoformat(),
    )

    try:
        insert_email_scan_result(
            settings.database_path,
            scan_id=response.scan_id,
            filename=response.filename,
            sender=response.sender,
            reply_to=response.reply_to,
            subject=response.subject,
            risk_score=response.risk_score,
            risk_level=response.risk_level,
            analysis_json=json.dumps(
                response.model_dump(mode="json"),
                ensure_ascii=False,
            ),
            created_at=response.created_at,
        )
    except sqlite3.Error as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Email analysis completed, but the result could not be saved.",
        ) from exc

    return response
