
"""Stage 5 email phishing scanning API route."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, UploadFile, status

from app.config import Settings, get_settings
from app.schemas import EmailScanResponse
from app.services.email_scan_service import scan_email_file

router = APIRouter(prefix="/api/scan", tags=["email scanning"])


@router.post(
    "/email",
    response_model=EmailScanResponse,
    status_code=status.HTTP_200_OK,
    summary="Analyze an uploaded email for phishing indicators",
)
async def scan_email(
    file: UploadFile = File(...),
    settings: Settings = Depends(get_settings),
) -> EmailScanResponse:
    """Analyze an uploaded .eml file and its extracted URLs."""
    return await scan_email_file(file, settings)
