"""Cached model loader and inference engine for phishing URL detection."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib

from app.ml.url_features import UrlRiskSignal, extract_explainable_signals

DEFAULT_MODEL_PATH = Path(__file__).resolve().parent / "artifacts" / "phishing_url_model.joblib"
DEFAULT_META_PATH = Path(__file__).resolve().parent / "artifacts" / "phishing_url_model_meta.json"

SAFETY_DISCLAIMER = (
    "Model predictions estimate statistical pattern risk from the URL string alone. "
    "A legitimate prediction never guarantees a website is safe—always verify the domain "
    "and context independently."
)


@dataclass(frozen=True)
class UrlPredictionResult:
    predicted_label: str
    verdict: str
    phishing_probability: float
    legitimate_probability: float
    model_confidence: float
    risk_score: float
    model_version: str
    test_metrics: dict[str, Any]
    signals: list[UrlRiskSignal]
    safety_disclaimer: str


class ModelArtifactNotFoundError(RuntimeError):
    """Raised when the trained phishing URL model artifact is missing."""


@lru_cache(maxsize=1)
def load_url_model_bundle(
    model_path: Path = DEFAULT_MODEL_PATH,
    meta_path: Path = DEFAULT_META_PATH,
) -> tuple[Any, dict[str, Any]]:
    """Load the serialized Scikit-learn pipeline and its evaluation metadata."""
    if not model_path.exists():
        raise ModelArtifactNotFoundError(
            f"Trained phishing URL model not found at {model_path}. "
            "Run 'python -m app.ml.train_url_model' inside backend/ first."
        )

    pipeline = joblib.load(model_path)
    metadata: dict[str, Any] = {}
    if meta_path.exists():
        metadata = json.loads(meta_path.read_text(encoding="utf-8"))
    return pipeline, metadata


def is_url_model_ready(model_path: Path = DEFAULT_MODEL_PATH) -> bool:
    """Return True if the trained phishing URL model artifact exists on disk."""
    return model_path.exists()


def predict_url_risk(
    url: str,
    model_path: Path = DEFAULT_MODEL_PATH,
    meta_path: Path = DEFAULT_META_PATH,
) -> UrlPredictionResult:
    """Run real Scikit-learn inference on a validated URL and return calibrated scores."""
    pipeline, metadata = load_url_model_bundle(model_path=model_path, meta_path=meta_path)
    probs = pipeline.predict_proba([url])[0]
    legitimate_prob = float(probs[0])
    phishing_prob = float(probs[1])
    confidence = max(phishing_prob, legitimate_prob)

    predicted_label = "phishing" if phishing_prob >= 0.5 else "legitimate"
    if phishing_prob >= 0.75:
        verdict = "high_phishing_risk"
    elif phishing_prob >= 0.45:
        verdict = "suspicious"
    else:
        verdict = "low_predicted_risk"

    raw_test_metrics = metadata.get("test_metrics", {})
    test_metrics = {
        "accuracy": raw_test_metrics.get("accuracy"),
        "precision": raw_test_metrics.get("precision"),
        "recall": raw_test_metrics.get("recall"),
        "f1_score": raw_test_metrics.get("f1_score"),
        "roc_auc": raw_test_metrics.get("roc_auc"),
        "samples": raw_test_metrics.get("samples"),
    }

    return UrlPredictionResult(
        predicted_label=predicted_label,
        verdict=verdict,
        phishing_probability=round(phishing_prob, 4),
        legitimate_probability=round(legitimate_prob, 4),
        model_confidence=round(confidence, 4),
        risk_score=round(phishing_prob * 100.0, 1),
        model_version=str(metadata.get("model_version", "url-phishing-logreg-v1.0.0")),
        test_metrics=test_metrics,
        signals=extract_explainable_signals(url),
        safety_disclaimer=SAFETY_DISCLAIMER,
    )
