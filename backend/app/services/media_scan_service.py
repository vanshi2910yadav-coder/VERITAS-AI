"""Secure upload handling for image and video forensic screening."""

from __future__ import annotations

from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from app.config import Settings
from app.ml.media_analyzer import analyze_image_bytes, analyze_video_bytes


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".webm"}


async def scan_media_file(upload: UploadFile, settings: Settings) -> dict:
    filename = Path(upload.filename or "").name
    extension = Path(filename).suffix.lower()

    if not filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded media must include a filename.",
        )

    if extension not in IMAGE_EXTENSIONS | VIDEO_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only JPG, JPEG, PNG, WEBP, GIF, MP4, MOV, and WEBM are supported.",
        )

    content_type = (upload.content_type or "").lower()
    expected_prefix = "image/" if extension in IMAGE_EXTENSIONS else "video/"

    if content_type not in {"", "application/octet-stream"} and not content_type.startswith(expected_prefix):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Uploaded content type does not match the file extension.",
        )

    try:
        content = await upload.read(settings.max_upload_bytes + 1)
    finally:
        await upload.close()

    if len(content) > settings.max_upload_bytes:
        max_mb = settings.max_upload_bytes // (1024 * 1024)
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Media exceeds the {max_mb} MB upload limit.",
        )

    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded media is empty.",
        )

    try:
        if extension in IMAGE_EXTENSIONS:
            analysis = analyze_image_bytes(content)
        else:
            analysis = analyze_video_bytes(content, extension)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    analysis.update({
        "filename": filename,
        "byte_size": len(content),
        "content_type": content_type or "application/octet-stream",
    })

    return analysis
