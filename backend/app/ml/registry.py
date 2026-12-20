
"""Runtime inspection of ML dependencies and trained model readiness."""

from __future__ import annotations

import importlib.util
import json

from app.ml.url_detector import DEFAULT_META_PATH, is_url_model_ready


def _module_available(module_name: str) -> bool:
    return importlib.util.find_spec(module_name) is not None


def get_ml_status() -> dict[str, object]:
    """Report real ML dependency and trained model availability."""
    libraries = {
        "scikit_learn": _module_available("sklearn"),
        "opencv": _module_available("cv2"),
    }
    url_model_ready = is_url_model_ready()

    model_info: dict[str, object] | None = None
    if url_model_ready and DEFAULT_META_PATH.exists():
        meta = json.loads(DEFAULT_META_PATH.read_text(encoding="utf-8"))
        test_metrics = meta.get("test_metrics", {})
        model_info = {
            "model_version": meta.get("model_version"),
            "test_accuracy": test_metrics.get("accuracy"),
            "test_f1_score": test_metrics.get("f1_score"),
            "test_roc_auc": test_metrics.get("roc_auc"),
        }

    if url_model_ready:
        note = (
            "The phishing URL Scikit-learn model is loaded and active "
            "(/api/scan/url). OpenCV is installed, but no media deepfake "
            "detection pipeline is currently registered."
        )
        stage = "stage_2_url_ml_active"
    else:
        note = (
            "URL ML model artifact not found. Run 'python -m app.ml.train_url_model' "
            "inside backend/ to generate the trained model."
        )
        stage = "stage_1_foundation"

    return {
        "stage": stage,
        "pipeline_ready": url_model_ready,
        "libraries": libraries,
        "url_model": model_info,
        "note": note,
    }
