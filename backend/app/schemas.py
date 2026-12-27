
"""Pydantic request and response schemas with strict validation."""

from __future__ import annotations

from typing import Literal
from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator


class DatabaseHealth(BaseModel):
    engine: Literal["sqlite", "postgresql"] = "sqlite"
    connected: bool
    latency_ms: float | None = None
    intake_records: int | None = None
    error: str | None = None


class URLModelStatus(BaseModel):
    model_version: str | None = None
    test_accuracy: float | None = None
    test_f1_score: float | None = None
    test_roc_auc: float | None = None


class MLModuleStatus(BaseModel):
    stage: str
    pipeline_ready: bool
    libraries: dict[str, bool]
    url_model: URLModelStatus | None = None
    note: str


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    service: str
    version: str
    environment: str
    stage: str
    timestamp: str
    uptime_seconds: float
    database: DatabaseHealth
    modules: dict[str, bool]
    ml: MLModuleStatus


class URLIntakeRequest(BaseModel):
    url: str = Field(..., min_length=4, max_length=2048)

    @field_validator("url")
    @classmethod
    def validate_http_url(cls, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("URL cannot be empty.")
        if any(ch.isspace() for ch in trimmed):
            raise ValueError("URL must not contain whitespace.")

        parsed = urlparse(trimmed)
        if parsed.scheme.lower() not in {"http", "https"}:
            raise ValueError("URL must start with http:// or https://.")
        if not parsed.netloc or not parsed.hostname:
            raise ValueError("URL must contain a valid hostname.")
        if "." not in parsed.hostname and parsed.hostname != "localhost":
            raise ValueError("Hostname must include a valid domain suffix.")
        return trimmed


class ParsedURLMetadata(BaseModel):
    canonical_url: str
    scheme: str
    hostname: str
    port: int | None
    path: str
    query_param_count: int
    url_sha256: str


class URLIntakeResponse(BaseModel):
    id: str
    intake_type: Literal["url"] = "url"
    status: Literal["validated_stage1_intake"] = "validated_stage1_intake"
    ml_analysis_available: bool = False
    message: str
    parsed: ParsedURLMetadata
    created_at: str


class URLRiskSignalSchema(BaseModel):
    code: str
    label: str
    detail: str
    severity: Literal["low", "medium", "high"]


class ModelTestMetrics(BaseModel):
    accuracy: float | None = None
    precision: float | None = None
    recall: float | None = None
    f1_score: float | None = None
    roc_auc: float | None = None
    samples: int | None = None


class URLScanResponse(BaseModel):
    scan_id: str
    intake_id: str
    parsed: ParsedURLMetadata
    predicted_label: Literal["phishing", "legitimate"]
    verdict: Literal["high_phishing_risk", "suspicious", "low_predicted_risk"]
    phishing_probability: float
    legitimate_probability: float
    model_confidence: float
    risk_score: float
    model_version: str
    model_test_metrics: ModelTestMetrics
    signals: list[URLRiskSignalSchema]
    safety_disclaimer: str
    created_at: str


class RecentURLScanItem(BaseModel):
    scan_id: str
    intake_id: str
    canonical_url: str
    hostname: str
    predicted_label: Literal["phishing", "legitimate"]
    verdict: Literal["high_phishing_risk", "suspicious", "low_predicted_risk"]
    phishing_probability: float
    model_confidence: float
    risk_score: float
    model_version: str
    created_at: str


class FileMetadata(BaseModel):
    filename: str
    content_type: str
    extension: str
    byte_size: int
    sha256: str
    header_hex: str


class FileSignatureAnalysis(BaseModel):
    detected_type: str
    signature_valid: bool
    extension_matches: bool | None = None
    analysis_status: Literal["verified", "mismatch", "unverified"]
    explanation: str


class FileThreatIndicatorSchema(BaseModel):
    code: str
    label: str
    detail: str
    severity: Literal["low", "medium", "high"]
    points: int


class FileThreatAnalysis(BaseModel):
    risk_score: int = Field(..., ge=0, le=100)
    risk_level: Literal["low", "medium", "high"]
    indicators: list[FileThreatIndicatorSchema]
    summary: str
    analysis_method: Literal["static_heuristics"]


class FileIntakeResponse(BaseModel):
    id: str
    intake_type: Literal["file"] = "file"
    status: Literal["validated_stage1_intake"] = "validated_stage1_intake"
    ml_analysis_available: bool = False
    message: str
    metadata: FileMetadata
    signature_analysis: FileSignatureAnalysis
    threat_analysis: FileThreatAnalysis
    created_at: str


class ErrorResponse(BaseModel):
    detail: str
    code: str


class EmailThreatIndicatorSchema(BaseModel):
    code: str
    label: str
    detail: str
    severity: Literal["low", "medium", "high"]
    points: int


class EmailURLPredictionSchema(BaseModel):
    url: str
    predicted_label: Literal["phishing", "legitimate"] | None = None
    verdict: Literal[
        "high_phishing_risk",
        "suspicious",
        "low_predicted_risk",
    ] | None = None
    phishing_probability: float | None = None
    legitimate_probability: float | None = None
    model_confidence: float | None = None
    risk_score: float | None = None
    model_version: str | None = None
    error: str | None = None


class EmailScanResponse(BaseModel):
    scan_id: str
    filename: str
    sender: str
    reply_to: str | None = None
    subject: str
    body_text: str
    extracted_urls: list[str]
    risk_score: int = Field(..., ge=0, le=100)
    risk_level: Literal["low", "medium", "high"]
    indicators: list[EmailThreatIndicatorSchema]
    summary: str
    analysis_method: Literal["static_heuristics"]
    url_ml_available: bool
    url_predictions: list[EmailURLPredictionSchema]
    safety_disclaimer: str
    created_at: str


class RecentScanHistoryItem(BaseModel):
    scan_id: str
    scan_type: Literal["url", "file", "email"]
    target_label: str
    risk_score: float = Field(..., ge=0, le=100)
    risk_level: Literal["low", "medium", "high"]
    created_at: str
    verdict: Literal[
        "high_phishing_risk",
        "suspicious",
        "low_predicted_risk",
    ] | None = None
    sender: str | None = None

class MediaFrameMetrics(BaseModel):
    width: int = Field(..., ge=1)
    height: int = Field(..., ge=1)
    sharpness: float
    brightness: float = Field(..., ge=0, le=255)


class MediaScanResponse(BaseModel):
    media_type: Literal["image", "video"]
    status: Literal["screened"]
    verdict: Literal["likely_fake", "likely_real", "inconclusive"]
    deepfake_model_available: bool
    analysis_method: Literal[
        "opencv_forensic_screening",
        "efficientnet_b2_face_classifier",
        "sightengine_deepfake",
    ]
    frames_analyzed: int = Field(..., ge=1)
    metrics: list[MediaFrameMetrics]
    summary: str
    filename: str
    byte_size: int = Field(..., ge=1)
    content_type: str
    fps: float | None = None
    duration_seconds: float | None = None
    face_detected: bool | None = None
    face_confidence: float | None = Field(default=None, ge=0, le=100)
    fake_confidence: float | None = Field(default=None, ge=0, le=100)
    real_confidence: float | None = Field(default=None, ge=0, le=100)
    ai_image_model_available: bool | None = None
    ai_image_verdict: Literal[
        "likely_ai_generated", "likely_real", "inconclusive"
    ] | None = None
    ai_probability: float | None = Field(default=None, ge=0, le=100)
    real_image_probability: float | None = Field(default=None, ge=0, le=100)
    ai_image_analysis_method: Literal["imager_1_tiny_resnet50", "opencv_forensic_screening", "sightengine_genai"] | None = None
    ai_image_summary: str | None = None

