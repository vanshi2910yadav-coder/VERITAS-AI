
"""Static file signature and threat-characteristic analysis for VERITAS AI.

This module identifies known file formats and evaluates selected
metadata and filename characteristics using explainable heuristics.

It does not execute files, inspect their full contents, or claim to
detect malware.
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


@dataclass(frozen=True)
class FileThreatIndicator:
    code: str
    label: str
    detail: str
    severity: str
    points: int


@dataclass(frozen=True)
class FileThreatResult:
    risk_score: int
    risk_level: str
    indicators: tuple[FileThreatIndicator, ...]
    summary: str
    analysis_method: str = "static_heuristics"


# Known binary file signatures.
SIGNATURES: dict[str, tuple[str, ...]] = {
    ".png": ("89504e470d0a1a0a",),
    ".jpg": ("ffd8ff",),
    ".jpeg": ("ffd8ff",),
    ".gif": ("474946383761", "474946383961"),
    ".webp": ("52494646",),
    ".pdf": ("255044462d",),
    ".mp3": ("494433",),
    ".wav": ("52494646",),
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


# Extensions associated with executable or script content.
RISKY_EXTENSIONS = {
    ".exe",
    ".dll",
    ".scr",
    ".com",
    ".bat",
    ".cmd",
    ".ps1",
    ".vbs",
    ".js",
    ".jar",
    ".msi",
    ".hta",
}

# Weak filename signals. These terms alone do not establish malicious intent.
SUSPICIOUS_FILENAME_TERMS = (
    "invoice",
    "payment",
    "password",
    "verify",
    "urgent",
    "account",
    "security",
)

# Document/media suffixes that may be disguised by executable extensions.
DISGUISED_SUFFIXES = {
    ".pdf",
    ".doc",
    ".docx",
    ".jpg",
    ".jpeg",
    ".png",
    ".txt",
    ".xlsx",
    ".zip",
}


def analyze_file_threat(
    filename: str,
    byte_size: int,
    signature_result: FileSignatureResult,
) -> FileThreatResult:
    """Identify suspicious file characteristics without executing the file."""

    safe_name = Path(filename).name.lower()
    file_path = Path(safe_name)
    suffixes = [suffix.lower() for suffix in file_path.suffixes]

    indicators: list[FileThreatIndicator] = []

    final_extension = file_path.suffix.lower()

    # Detect potentially disguised executable or script extensions
    # in either order, including invoice.pdf.exe and invoice.exe.pdf.
    has_double_extension = (
        len(suffixes) >= 2
        and (
            (
                suffixes[-1] in RISKY_EXTENSIONS
                and suffixes[-2] in DISGUISED_SUFFIXES
            )
            or (
                suffixes[-1] in DISGUISED_SUFFIXES
                and suffixes[-2] in RISKY_EXTENSIONS
            )
        )
    )

    if has_double_extension:
        indicators.append(
            FileThreatIndicator(
                code="double_extension",
                label="Potentially misleading double extension",
                detail=(
                    "The filename contains both a document or media "
                    "extension and an executable or script extension."
                ),
                severity="high",
                points=35,
            )
        )

    # Avoid counting the same executable characteristic twice.
    elif final_extension in RISKY_EXTENSIONS:
        indicators.append(
            FileThreatIndicator(
                code="risky_extension",
                label="Executable or script extension",
                detail=(
                    "The filename uses an extension associated with "
                    "executable or script content."
                ),
                severity="high",
                points=30,
            )
        )

    # Detect a mismatch between the declared extension and file signature.
    if signature_result.extension_matches is False:
        indicators.append(
            FileThreatIndicator(
                code="signature_mismatch",
                label="File signature mismatch",
                detail=signature_result.explanation,
                severity="high",
                points=35,
            )
        )

    # Weak contextual filename signal.
    matching_terms = [
        term
        for term in SUSPICIOUS_FILENAME_TERMS
        if term in file_path.stem
    ]

    if matching_terms:
        indicators.append(
            FileThreatIndicator(
                code="suspicious_filename",
                label="Filename contains attention-seeking terms",
                detail=(
                    "The filename contains terms sometimes used in "
                    "deceptive messages: " + ", ".join(matching_terms)
                ),
                severity="low",
                points=10,
            )
        )

    # Large file size is only a weak review signal.
    if byte_size > 20 * 1024 * 1024:
        indicators.append(
            FileThreatIndicator(
                code="large_file",
                label="Large file size",
                detail=(
                    "The file exceeds 20 MB. Large size alone does not "
                    "indicate malicious content."
                ),
                severity="low",
                points=5,
            )
        )

    risk_score = min(100, sum(item.points for item in indicators))

    if risk_score >= 50:
        risk_level = "high"
    elif risk_score >= 25:
        risk_level = "medium"
    else:
        risk_level = "low"

    if not indicators:
        summary = (
            "No configured suspicious file characteristics were detected."
        )
    else:
        summary = (
            f"Detected {len(indicators)} file characteristic(s) "
            "that may warrant review."
        )

    return FileThreatResult(
        risk_score=risk_score,
        risk_level=risk_level,
        indicators=tuple(indicators),
        summary=summary,
    )
