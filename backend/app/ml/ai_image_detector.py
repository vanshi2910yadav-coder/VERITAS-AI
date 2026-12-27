"""Imager-1-Tiny whole-image AI-generation detector."""

import os
from pathlib import Path
from threading import Lock

MODEL_PATH = (
    Path(__file__).resolve().parent
    / "artifacts"
    / "imager_1_tiny_official.pth"
)

AI_THRESHOLD = 0.80
REAL_THRESHOLD = 0.20

_RUNTIME = None
_LOCK = Lock()


def _load_runtime():
    global _RUNTIME

    if _RUNTIME is not None:
        return _RUNTIME

    with _LOCK:
        if _RUNTIME is not None:
            return _RUNTIME

        import torch
        import torch.nn as nn
        from torchvision import models, transforms

        if not MODEL_PATH.is_file():
            raise FileNotFoundError("Imager-1-Tiny weights are missing.")

        checkpoint = torch.load(
            MODEL_PATH,
            map_location="cpu",
            weights_only=True,
        )

        if checkpoint.get("architecture") != "resnet50":
            raise ValueError("Unexpected model architecture.")

        if checkpoint.get("class_mapping") != {"real": 0, "ai": 1}:
            raise ValueError("Unexpected model class mapping.")

        model = models.resnet50(weights=None)
        model.fc = nn.Sequential(
            nn.Dropout(0.3),
            nn.Linear(2048, 2),
        )
        model.load_state_dict(checkpoint["model"], strict=True)
        model.eval()

        transform = transforms.Compose([
            transforms.Resize(256),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=list(checkpoint["mean"]),
                std=list(checkpoint["std"]),
            ),
        ])

        _RUNTIME = {
            "torch": torch,
            "model": model,
            "transform": transform,
        }

    return _RUNTIME


def classify_ai_image(image_rgb):
    """Classify a complete RGB PIL image with conservative reporting."""
    if os.getenv("VERITAS_ENABLE_DEEPFAKE_MODEL", "").strip().lower() not in {"1", "true", "yes"}:
        return {
            "model_available": False,
            "verdict": "inconclusive",
            "ai_probability": None,
            "real_probability": None,
            "analysis_method": "opencv_forensic_screening",
            "summary": "Trained AI-image inference is temporarily disabled. OpenCV forensic screening remains active.",
        }

    try:
        runtime = _load_runtime()

        if image_rgb.mode != "RGB":
            image_rgb = image_rgb.convert("RGB")

        tensor = runtime["transform"](image_rgb).unsqueeze(0)

        with runtime["torch"].inference_mode():
            logits = runtime["model"](tensor)
            probabilities = runtime["torch"].softmax(logits, dim=1)[0]

        real_probability = float(probabilities[0].item())
        ai_probability = float(probabilities[1].item())

        if ai_probability >= AI_THRESHOLD:
            verdict = "likely_ai_generated"
        elif ai_probability <= REAL_THRESHOLD:
            verdict = "likely_real"
        else:
            verdict = "inconclusive"

        return {
            "model_available": True,
            "verdict": verdict,
            "ai_probability": round(ai_probability * 100, 2),
            "real_probability": round(real_probability * 100, 2),
            "analysis_method": "imager_1_tiny_resnet50",
            "summary": (
                "The whole-image classifier estimates patterns associated "
                "with AI-generated imagery. This is not proof of origin."
                if verdict == "likely_ai_generated"
                else
                "The whole-image classifier estimates patterns associated "
                "with real imagery. This does not prove authenticity."
                if verdict == "likely_real"
                else
                "The whole-image classifier result is uncertain under the "
                "current reporting thresholds."
            ),
        }

    except Exception as exc:
        return {
            "model_available": False,
            "verdict": "inconclusive",
            "ai_probability": None,
            "real_probability": None,
            "analysis_method": "imager_1_tiny_resnet50",
            "summary": "The AI-image classifier could not complete inference.",
            "error": type(exc).__name__,
        }
