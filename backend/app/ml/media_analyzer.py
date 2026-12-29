"""OpenCV-based image and video forensic screening for VERITAS AI."""

from __future__ import annotations

import tempfile
from pathlib import Path

import cv2
import numpy as np

from PIL import Image

from app.ml.deepfake_detector import classify_image
from app.ml.ai_image_detector import classify_ai_image


MAX_VIDEO_SAMPLES = 12


from app.ml.hosted_ai_detector import detect_ai_image


def _frame_metrics(frame: np.ndarray) -> dict:
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    return {
        "width": int(frame.shape[1]),
        "height": int(frame.shape[0]),
        "sharpness": round(
            float(cv2.Laplacian(gray, cv2.CV_64F).var()), 2
        ),
        "brightness": round(float(np.mean(gray)), 2),
    }


def _result(media_type: str, metrics: list[dict], **extra) -> dict:
    if not metrics:
        raise ValueError("Media could not be decoded.")

    return {
        "media_type": media_type,
        "status": "screened",
        "verdict": "inconclusive",
        "deepfake_model_available": False,
        "analysis_method": "opencv_forensic_screening",
        "frames_analyzed": len(metrics),
        "metrics": metrics,
        "summary": (
            "Media was decoded and screened for basic visual characteristics. "
            "No trained deepfake classifier is currently configured; "
            "these measurements cannot establish whether media is synthetic."
        ),
        **extra,
    }


def _has_face(image) -> bool:
    """Lightweight face presence check. This is not deepfake detection."""
    scale = min(1.0, 1280 / max(image.shape[:2]))
    small = cv2.resize(image, None, fx=scale, fy=scale) if scale < 1 else image
    gray = cv2.equalizeHist(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY))

    for name in ("frontalface_default", "frontalface_alt2", "profileface"):
        cascade = cv2.CascadeClassifier(f"{cv2.data.haarcascades}haarcascade_{name}.xml")
        if len(cascade.detectMultiScale(gray, 1.1, 5, minSize=(40, 40))):
            return True
    return False


def analyze_image_bytes(content: bytes) -> dict:
    """Decode an image and report basic forensic measurements."""

    if not content:
        raise ValueError("Image is empty.")

    encoded = np.frombuffer(content, dtype=np.uint8)
    image = cv2.imdecode(encoded, cv2.IMREAD_COLOR)

    if image is None:
        raise ValueError("Image could not be decoded.")

    result = _result("image", [_frame_metrics(image)])

    # Specialist face-deepfake analysis.
    face_prediction = classify_image(image)

    # Independent whole-image AI-generation analysis.
    image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    whole_image = Image.fromarray(image_rgb)
    ai_prediction = classify_ai_image(whole_image)

    result.update({
        # Existing face-deepfake response fields.
        "verdict": face_prediction["verdict"],
        "deepfake_model_available": face_prediction["model_available"],
        "analysis_method": face_prediction["analysis_method"],
        "summary": face_prediction["summary"],
        "face_detected": face_prediction.get("face_detected"),
        "face_confidence": face_prediction.get("face_confidence"),
        "fake_confidence": face_prediction.get("fake_confidence"),
        "real_confidence": face_prediction.get("real_confidence"),

        # Separate whole-image AI-generation response fields.
        "ai_image_model_available": ai_prediction["model_available"],
        "ai_image_verdict": ai_prediction["verdict"],
        "ai_probability": ai_prediction.get("ai_probability"),
        "real_image_probability": ai_prediction.get("real_probability"),
        "ai_image_analysis_method": ai_prediction["analysis_method"],
        "ai_image_summary": ai_prediction["summary"],
    })

    if not face_prediction["model_available"]:
        result["face_detected"] = _has_face(image)

    hosted = detect_ai_image(content, bool(result["face_detected"]))
    if hosted:
        result.update(hosted)

    return result


def analyze_video_bytes(content: bytes, extension: str = ".mp4") -> dict:
    """Sample video frames and report basic forensic measurements."""

    if not content:
        raise ValueError("Video is empty.")

    if extension.lower() not in {".mp4", ".mov", ".webm"}:
        raise ValueError("Unsupported video format.")

    temp_path = None
    capture = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=extension.lower(), delete=False
        ) as temp_file:
            temp_file.write(content)
            temp_path = Path(temp_file.name)

        capture = cv2.VideoCapture(str(temp_path))

        if not capture.isOpened():
            raise ValueError("Video could not be decoded.")

        frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = float(capture.get(cv2.CAP_PROP_FPS))

        if frame_count > 0:
            indices = np.linspace(
                0,
                frame_count - 1,
                min(MAX_VIDEO_SAMPLES, frame_count),
                dtype=int,
            )
        else:
            indices = range(MAX_VIDEO_SAMPLES)

        metrics = []
        frames = []

        for index in indices:
            if frame_count > 0:
                capture.set(cv2.CAP_PROP_POS_FRAMES, int(index))

            success, frame = capture.read()

            if not success:
                if frame_count == 0:
                    break
                continue

            metrics.append(_frame_metrics(frame))
            frames.append(cv2.imencode(".jpg", frame)[1].tobytes())

        if not metrics:
            raise ValueError("No readable video frames were found.")

        duration = (
            round(frame_count / fps, 2)
            if frame_count > 0 and fps > 0
            else None
        )

        result = _result(
            "video",
            metrics,
            fps=round(fps, 2) if fps > 0 else None,
            duration_seconds=duration,
        )
        picks = sorted({0, len(frames) // 2, len(frames) - 1})
        checks = [c for c in (detect_ai_image(frames[i]) for i in picks) if c]
        scores = [c["ai_probability"] for c in checks if c["ai_probability"] is not None]
        if scores:
            score = sum(scores) / len(scores)
            result.update({
                "ai_image_model_available": True,
                "ai_image_verdict": "likely_ai_generated" if score >= 80
                    else "likely_real" if score <= 20 else "inconclusive",
                "ai_probability": round(score, 2),
                "real_image_probability": round(100 - score, 2),
                "ai_image_analysis_method": "sightengine_genai",
                "ai_image_summary": f"Experimental: average of {len(scores)} sampled frames. "
                                    "Motion and audio are not checked.",
            })
        elif checks:
            result.update(checks[0])
        return result

    finally:
        if capture is not None:
            capture.release()

        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
