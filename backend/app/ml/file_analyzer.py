
"""Static file signature verification for VERITAS AI.

This module identifies known file formats using their binary signatures.
It does not execute files or claim to detect malware.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class FileSignatureResult:
    detected_type: str
    signature_valid: bool
    extension_matches: bool | None
    analysis_status: str
    explanation: str


# Known binary file signatures.
SIGNATURES: dict[str, tuple[str, ...]] = {
    ".png": ("89504e470d0a1a0a",),
    ".jpg": ("ffd8ff",),
    ".jpeg": ("ffd8ff",),
    ".gif": ("474946383761", "474946383961"),
    ".webp": ("52494646",),  # Additional WEBP marker checked below.
    ".pdf": ("255044462d",),
    ".mp3": ("494433",),
    ".wav": ("52494646",),  # Additional WAVE marker checked below.
    ".mp4": ("000000",),
    ".mov": ("000000",),
    ".webm": ("1a45dfa3",),
}


def detect_file_type(header: bytes) -> str:
    """Identify a file format from its initial binary bytes."""

    if header.startswith(bytes.fromhex("89504e470d0a1a0a")):
        return "png"

    if header.startswith(bytes.fromhex("ffd8ff")):
        return "jpeg"

    if header.startswith((b"GIF87a", b"GIF89a")):
        return "gif"

    if header.startswith(b"RIFF") and header[8:12] == b"WEBP":
        return "webp"

    if header.startswith(b"RIFF") and header[8:12] == b"WAVE":
        return "wav"

    if header.startswith(b"ID3"):
        return "mp3"

    if len(header) >= 2 and header[0] == 0xFF and (header[1] & 0xE0) == 0xE0:
        return "mp3"

    if header.startswith(b"\x1a\x45\xdf\xa3"):
        return "webm"

    if len(header) >= 8 and header[4:8] == b"ftyp":
        return "mp4/mov"

    if header.startswith(b"%PDF-"):
        return "pdf"

    return "unknown"


def analyze_file_signature(
    filename: str,
    header: bytes,
) -> FileSignatureResult:
    """Compare a filename extension with the detected binary signature."""

    extension = Path(filename).suffix.lower()
    detected_type = detect_file_type(header)

    if detected_type == "unknown":
        return FileSignatureResult(
            detected_type="unknown",
            signature_valid=False,
            extension_matches=None,
            analysis_status="unverified",
            explanation=(
                "No recognized binary signature was detected. "
                "This does not establish that the file is malicious."
            ),
        )

    expected_types = {
        ".jpg": "jpeg",
        ".jpeg": "jpeg",
        ".mp4": "mp4/mov",
        ".mov": "mp4/mov",
    }

    expected_type = expected_types.get(extension, extension.lstrip("."))

    matches = expected_type == detected_type

    return FileSignatureResult(
        detected_type=detected_type,
        signature_valid=True,
        extension_matches=matches,
        analysis_status="verified" if matches else "mismatch",
        explanation=(
            "The detected file signature matches its extension."
            if matches
            else (
                f"The file extension '{extension}' does not match "
                f"the detected format '{detected_type}'."
            )
        ),
    )
