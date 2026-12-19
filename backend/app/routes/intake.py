"""Stage 1 URL and file intake routes with validation and SQLite persistence."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, UploadFile, status

from app.config import Settings, get_settings
from app.schemas import FileIntakeResponse, URLIntakeRequest, URLIntakeResponse
from app.services.intake_service import process_file_intake, process_url_intake

router = APIRouter(prefix="/api/intake", tags=["intake"])


@router.post(
    "/url",
    response_model=URLIntakeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Validate and log a URL for Stage 1 intake",
)
def submit_url_intake(
    payload: URLIntakeRequest,
    settings: Settings = Depends(get_settings),
) -> URLIntakeResponse:
    return process_url_intake(payload.url, settings)


@router.post(
    "/file",
    response_model=FileIntakeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Validate, hash (SHA-256), and log a file for Stage 1 intake",
)
async def submit_file_intake(
    file: UploadFile = File(...),
    settings: Settings = Depends(get_settings),
) -> FileIntakeResponse:
    return await process_file_intake(file, settings)
