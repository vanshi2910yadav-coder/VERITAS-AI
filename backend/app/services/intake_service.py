
"""Input validation, normalization, hashing, static file analysis, and intake logging."""

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlparse, urlunparse

from fastapi import HTTPException, UploadFile, status

from app.config import Settings
from app.database.repository import (
    insert_file_scan_result,
    insert_intake_record,
)
from app.ml.file_analyzer import (
    analyze_file_signature,
    analyze_file_threat,
)
from app.schemas import (
    FileIntakeResponse,
    FileMetadata,
    FileSignatureAnalysis,
    FileThreatAnalysis,
    FileThreatIndicatorSchema,
    ParsedURLMetadata,
    URLIntakeResponse,
)

ALLOWED_FILE_EXTENSIONS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".gif",
    ".mp4",
    ".mov",
    ".webm",
    ".mp3",
    ".wav",
    ".pdf",
    ".txt",
    ".json",
    ".eml",
}

ALLOWED_CONTENT_TYPE_PREFIXES = (
    "image/",
    "video/",
    "audio/",
    "text/plain",
    "application/pdf",
    "application/json",
    "message/rfc822",
)


def process_url_intake(url: str, settings: Settings) -> URLIntakeResponse:
    """Parse, normalize, fingerprint, and persist a validated URL intake request."""
    parsed = urlparse(url)
    scheme = parsed.scheme.lower()
    hostname = (parsed.hostname or "").lower()
    canonical_netloc = hostname if parsed.port is None else f"{hostname}:{parsed.port}"
    canonical_path = parsed.path or "/"

    canonical_url = urlunparse(
        (scheme, canonical_netloc, canonical_path, "", parsed.query, "")
    )

    query_param_count = len(parse_qs(parsed.query, keep_blank_values=True))
    url_sha256 = hashlib.sha256(canonical_url.encode("utf-8")).hexdigest()

    record_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc).isoformat()

    metadata = ParsedURLMetadata(
        canonical_url=canonical_url,
        scheme=scheme,
        hostname=hostname,
        port=parsed.port,
        path=canonical_path,
        query_param_count=query_param_count,
        url_sha256=url_sha256,
    )

    insert_intake_record(
        settings.database_path,
        record_id=record_id,
        intake_type="url",
        target_label=hostname,
        fingerprint_sha256=url_sha256,
        metadata_json=json.dumps(metadata.model_dump()),
        status="validated_stage1_intake",
        created_at=created_at,
    )

    return URLIntakeResponse(
        id=record_id,
        message=(
            "URL validated, normalized, and logged in SQLite. "
            "The URL phishing analysis model is available through the scan endpoint."
        ),
        parsed=metadata,
        created_at=created_at,
    )


async def process_file_intake(
    upload: UploadFile,
    settings: Settings,
) -> FileIntakeResponse:
    """Validate, hash, analyze, and persist an uploaded file."""
    raw_name = (upload.filename or "").strip()

    if not raw_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file must include a filename.",
        )

    safe_name = Path(raw_name).name
    extension = Path(safe_name).suffix.lower()

    if extension not in ALLOWED_FILE_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_FILE_EXTENSIONS))
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=(
                f"Unsupported file extension '{extension or 'none'}'. "
                f"Allowed: {allowed}."
            ),
        )

    content_type = (
        upload.content_type or "application/octet-stream"
    ).lower()

    if (
        content_type != "application/octet-stream"
        and not content_type.startswith(ALLOWED_CONTENT_TYPE_PREFIXES)
    ):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported content type '{content_type}'.",
        )

    hasher = hashlib.sha256()
    total_bytes = 0
    header_bytes = b""
    chunk_size = 64 * 1024

    try:
        while True:
            chunk = await upload.read(chunk_size)

            if not chunk:
                break

            total_bytes += len(chunk)

            if total_bytes > settings.max_upload_bytes:
                max_mb = settings.max_upload_bytes // (1024 * 1024)

                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"File exceeds the {max_mb} MB upload limit.",
                )

            if len(header_bytes) < 16:
                needed = 16 - len(header_bytes)
                header_bytes += chunk[:needed]

            hasher.update(chunk)

    finally:
        await upload.close()

    if total_bytes == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty (0 bytes).",
        )

    sha256_hex = hasher.hexdigest()
    header_hex = header_bytes[:8].hex(" ")

    # Stage 3: Identify the file format from its binary signature.
    signature_result = analyze_file_signature(
        safe_name,
        header_bytes,
    )

    signature_analysis = FileSignatureAnalysis(
        detected_type=signature_result.detected_type,
        signature_valid=signature_result.signature_valid,
        extension_matches=signature_result.extension_matches,
        analysis_status=signature_result.analysis_status,
        explanation=signature_result.explanation,
    )

    # Stage 4: Evaluate suspicious characteristics using static heuristics.
    threat_result = analyze_file_threat(
        filename=safe_name,
        byte_size=total_bytes,
        signature_result=signature_result,
    )

    threat_analysis = FileThreatAnalysis(
        risk_score=threat_result.risk_score,
        risk_level=threat_result.risk_level,
        indicators=[
            FileThreatIndicatorSchema(
                code=indicator.code,
                label=indicator.label,
                detail=indicator.detail,
                severity=indicator.severity,
                points=indicator.points,
            )
            for indicator in threat_result.indicators
        ],
        summary=threat_result.summary,
        analysis_method=threat_result.analysis_method,
    )

    record_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc).isoformat()

    metadata = FileMetadata(
        filename=safe_name,
        content_type=content_type,
        extension=extension,
        byte_size=total_bytes,
        sha256=sha256_hex,
        header_hex=header_hex,
    )

    # Preserve the existing Stage 1 intake metadata and database record.
    insert_intake_record(
        settings.database_path,
        record_id=record_id,
        intake_type="file",
        target_label=safe_name,
        fingerprint_sha256=sha256_hex,
        metadata_json=json.dumps(metadata.model_dump()),
        status="validated_stage1_intake",
        created_at=created_at,
    )

    response = FileIntakeResponse(
        id=record_id,
        message=(
            "File validated, SHA-256 hashed, signature-checked, "
            "and analyzed for suspicious file characteristics. "
            "The threat score uses static heuristics and is not a "
            "malware detection verdict."
        ),
        metadata=metadata,
        signature_analysis=signature_analysis,
        threat_analysis=threat_analysis,
        created_at=created_at,
    )

    # Stage 6: Persist the complete Stage 3 and Stage 4 analysis.
    analysis_json = json.dumps(
        {
            "metadata": metadata.model_dump(mode="json"),
            "signature_analysis": signature_analysis.model_dump(mode="json"),
            "threat_analysis": threat_analysis.model_dump(mode="json"),
        },
        ensure_ascii=False,
    )

    insert_file_scan_result(
        settings.database_path,
        scan_id=record_id,
        intake_id=record_id,
        filename=safe_name,
        sha256=sha256_hex,
        byte_size=total_bytes,
        detected_type=signature_analysis.detected_type,
        signature_valid=signature_analysis.signature_valid,
        risk_score=threat_analysis.risk_score,
        risk_level=threat_analysis.risk_level,
        analysis_json=analysis_json,
        created_at=created_at,
    )

    return response
