import cv2
import numpy as np
import pytest

from unittest.mock import patch

from app.ml.media_analyzer import analyze_image_bytes


def test_image_screening_returns_classifier_result():
    image = np.zeros((128, 128, 3), dtype=np.uint8)
    success, encoded = cv2.imencode(".png", image)
    assert success

    prediction = {
        "model_available": True,
        "face_detected": True,
        "face_confidence": 98.5,
        "fake_confidence": 96.2,
        "real_confidence": 3.8,
        "verdict": "likely_fake",
        "analysis_method": "efficientnet_b2_face_classifier",
        "summary": "Test classifier result.",
    }

    ai_prediction = {
        "model_available": True,
        "verdict": "likely_ai_generated",
        "ai_probability": 91.0,
        "real_probability": 9.0,
        "analysis_method": "imager_1_tiny_resnet50",
        "summary": "Test AI-image result.",
    }

    with (
        patch("app.ml.media_analyzer.classify_image", return_value=prediction),
        patch("app.ml.media_analyzer.classify_ai_image", return_value=ai_prediction),
    ):
        result = analyze_image_bytes(encoded.tobytes())

    assert result["media_type"] == "image"
    assert result["status"] == "screened"
    assert result["verdict"] == "likely_fake"
    assert result["deepfake_model_available"] is True
    assert result["fake_confidence"] == 96.2
    assert result["real_confidence"] == 3.8
    assert result["frames_analyzed"] == 1
    assert result["ai_image_model_available"] is True
    assert result["ai_image_verdict"] == "likely_ai_generated"
    assert result["ai_probability"] == 91.0
    assert result["real_image_probability"] == 9.0


def test_image_without_face_remains_inconclusive():
    image = np.zeros((128, 128, 3), dtype=np.uint8)
    success, encoded = cv2.imencode(".png", image)
    assert success

    prediction = {
        "model_available": True,
        "face_detected": False,
        "verdict": "inconclusive",
        "analysis_method": "efficientnet_b2_face_classifier",
        "summary": "No qualifying face was detected.",
    }

    ai_prediction = {
        "model_available": True,
        "verdict": "inconclusive",
        "ai_probability": 50.0,
        "real_probability": 50.0,
        "analysis_method": "imager_1_tiny_resnet50",
        "summary": "Uncertain image result.",
    }

    with (
        patch("app.ml.media_analyzer.classify_image", return_value=prediction),
        patch("app.ml.media_analyzer.classify_ai_image", return_value=ai_prediction),
    ):
        result = analyze_image_bytes(encoded.tobytes())

    assert result["verdict"] == "inconclusive"
    assert result["deepfake_model_available"] is True
    assert result["face_detected"] is False
    assert result["ai_image_model_available"] is True
    assert result["ai_image_verdict"] == "inconclusive"


def test_image_classifier_unavailable_falls_back_safely():
    image = np.zeros((128, 128, 3), dtype=np.uint8)
    success, encoded = cv2.imencode(".png", image)
    assert success

    prediction = {
        "model_available": False,
        "face_detected": False,
        "verdict": "inconclusive",
        "analysis_method": "opencv_forensic_screening",
        "summary": "Classifier unavailable.",
    }

    ai_prediction = {
        "model_available": False,
        "verdict": "inconclusive",
        "ai_probability": None,
        "real_probability": None,
        "analysis_method": "imager_1_tiny_resnet50",
        "summary": "AI image model unavailable.",
    }

    with (
        patch("app.ml.media_analyzer.classify_image", return_value=prediction),
        patch("app.ml.media_analyzer.classify_ai_image", return_value=ai_prediction),
    ):
        result = analyze_image_bytes(encoded.tobytes())

    assert result["verdict"] == "inconclusive"
    assert result["deepfake_model_available"] is False
    assert result["analysis_method"] == "opencv_forensic_screening"
    assert result["ai_image_model_available"] is False
    assert result["ai_image_verdict"] == "inconclusive"
    assert result["ai_probability"] is None


def test_empty_image_is_rejected():
    with pytest.raises(ValueError, match="Image is empty"):
        analyze_image_bytes(b"")


def test_invalid_image_is_rejected():
    with pytest.raises(ValueError, match="could not be decoded"):
        analyze_image_bytes(b"not-an-image")

def test_video_screening_reads_frames(tmp_path):
    from app.ml.media_analyzer import analyze_video_bytes

    video_path = tmp_path / "sample.mp4"
    writer = cv2.VideoWriter(
        str(video_path),
        cv2.VideoWriter_fourcc(*"mp4v"),
        5.0,
        (64, 64),
    )

    if not writer.isOpened():
        pytest.skip("MP4 video encoder unavailable.")

    for value in (0, 80, 160, 240):
        frame = np.full((64, 64, 3), value, dtype=np.uint8)
        writer.write(frame)

    writer.release()

    result = analyze_video_bytes(video_path.read_bytes(), ".mp4")

    assert result["media_type"] == "video"
    assert result["verdict"] == "inconclusive"
    assert result["frames_analyzed"] >= 1
    assert result["deepfake_model_available"] is False


def test_video_rejects_unsupported_extension():
    from app.ml.media_analyzer import analyze_video_bytes

    with pytest.raises(ValueError, match="Unsupported video format"):
        analyze_video_bytes(b"sample", ".avi")
