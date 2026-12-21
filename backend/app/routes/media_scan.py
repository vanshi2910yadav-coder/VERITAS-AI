"""Image and video forensic screening endpoint."""

from fastapi import APIRouter, Depends, File, UploadFile

from app.config import Settings, get_settings
from app.services.media_scan_service import scan_media_file
from app.schemas import MediaScanResponse

router = APIRouter(prefix="/api/scan", tags=["media scanning"])


@router.post("/media", response_model=MediaScanResponse, status_code=200)
async def scan_media(
    file: UploadFile = File(...),
    settings: Settings = Depends(get_settings),
) -> dict:
    return await scan_media_file(file, settings)

