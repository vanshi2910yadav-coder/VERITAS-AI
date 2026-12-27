"""Lazy-loaded EfficientNet-B2 face deepfake classifier."""

from pathlib import Path
from threading import Lock

MODEL_PATH = Path(__file__).resolve().parent / "artifacts" / "deepfake_efficientnet_b2.bin"
CONFIDENCE_THRESHOLD = 0.80
FACE_THRESHOLD = 0.90
MIN_FACE_SIZE = 50
FACE_PADDING = 20

_RUNTIME = None
_RUNTIME_LOCK = Lock()


def _load_runtime():
    global _RUNTIME

    if _RUNTIME is not None:
        return _RUNTIME

    with _RUNTIME_LOCK:
        if _RUNTIME is not None:
            return _RUNTIME

        if not MODEL_PATH.is_file():
            raise FileNotFoundError("Deepfake model weights are missing.")

        import torch
        from torch import nn
        from torchvision import models, transforms
        from PIL import Image
        from retinaface import RetinaFace

        model = models.efficientnet_b2(weights=None)
        model.classifier = nn.Sequential(
            nn.Dropout(0.3),
            nn.Linear(1408, 2),
        )

        checkpoint = torch.load(
            MODEL_PATH,
            map_location="cpu",
            weights_only=True,
        )
        model.load_state_dict(checkpoint["model_state_dict"], strict=True)
        model.eval()

        transform = transforms.Compose([
            transforms.Resize(
                (260, 260),
                interpolation=transforms.InterpolationMode.BICUBIC,
            ),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225],
            ),
        ])

        _RUNTIME = {
            "torch": torch,
            "model": model,
            "transform": transform,
            "image_class": Image,
            "face_detector": RetinaFace,
        }

    return _RUNTIME


def classify_image(image_bgr):
    """Classify a qualifying face in an OpenCV BGR image."""
    import os

    if os.getenv("VERITAS_ENABLE_DEEPFAKE_MODEL", "").strip().lower() not in {"1", "true", "yes"}:
        return {
            "model_available": False,
            "face_detected": False,
            "verdict": "inconclusive",
            "analysis_method": "opencv_forensic_screening",
            "summary": (
                "Trained deepfake inference is temporarily disabled for service stability. "
                "OpenCV forensic screening remains active; no deepfake conclusion was made."
            ),
        }

    try:
        runtime = _load_runtime()
        detections = runtime["face_detector"].detect_faces(
            image_bgr,
            threshold=FACE_THRESHOLD,
        )

        if not isinstance(detections, dict) or not detections:
            return {
                "model_available": True,
                "face_detected": False,
                "verdict": "inconclusive",
                "analysis_method": "efficientnet_b2_face_classifier",
                "summary": (
                    "No qualifying face was detected. No deepfake "
                    "classification was made."
                ),
            }

        candidates = []
        for detection in detections.values():
            score = float(detection.get("score", 0.0))
            area = detection.get("facial_area")

            if not area or score < FACE_THRESHOLD:
                continue

            x1, y1, x2, y2 = [int(value) for value in area]
            if x2 - x1 >= MIN_FACE_SIZE and y2 - y1 >= MIN_FACE_SIZE:
                candidates.append((score, x1, y1, x2, y2))

        if not candidates:
            return {
                "model_available": True,
                "face_detected": False,
                "verdict": "inconclusive",
                "analysis_method": "efficientnet_b2_face_classifier",
                "summary": (
                    "No face met the minimum size and detection-confidence "
                    "requirements. No classification was made."
                ),
            }

        face_score, x1, y1, x2, y2 = max(
            candidates,
            key=lambda item: item[0],
        )

        height, width = image_bgr.shape[:2]
        x1, y1 = max(0, x1 - FACE_PADDING), max(0, y1 - FACE_PADDING)
        x2, y2 = min(width, x2 + FACE_PADDING), min(height, y2 + FACE_PADDING)

        import cv2

        face_rgb = cv2.cvtColor(
            image_bgr[y1:y2, x1:x2],
            cv2.COLOR_BGR2RGB,
        )
        pil_image = runtime["image_class"].fromarray(face_rgb)
        tensor = runtime["transform"](pil_image).unsqueeze(0)

        with runtime["torch"].inference_mode():
            probabilities = runtime["torch"].softmax(
                runtime["model"](tensor),
                dim=1,
            )[0]

        fake_confidence = float(probabilities[0].item())
        real_confidence = float(probabilities[1].item())
        top_confidence = max(fake_confidence, real_confidence)

        if top_confidence < CONFIDENCE_THRESHOLD:
            verdict = "inconclusive"
            summary = (
                "Classifier confidence was below the 80% reporting "
                "threshold. Treat this result as inconclusive."
            )
        elif fake_confidence > real_confidence:
            verdict = "likely_fake"
            summary = (
                "The classifier found patterns more consistent with its "
                "FAKE training class. This is an estimate, not proof."
            )
        else:
            verdict = "likely_real"
            summary = (
                "The classifier found patterns more consistent with its "
                "REAL training class. This does not prove authenticity."
            )

        return {
            "model_available": True,
            "face_detected": True,
            "face_confidence": round(face_score * 100, 2),
            "fake_confidence": round(fake_confidence * 100, 2),
            "real_confidence": round(real_confidence * 100, 2),
            "verdict": verdict,
            "analysis_method": "efficientnet_b2_face_classifier",
            "summary": summary,
        }

    except Exception:
        return {
            "model_available": False,
            "face_detected": False,
            "verdict": "inconclusive",
            "analysis_method": "opencv_forensic_screening",
            "summary": (
                "The trained classifier could not run. OpenCV forensic "
                "screening was retained; no deepfake conclusion was made."
            ),
        }
