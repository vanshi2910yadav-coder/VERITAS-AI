import cv2
import numpy as np
import pytest

from app.ml.media_analyzer import analyze_image_bytes


def test_image_screening_returns_inconclusive_verdict():
    image = np.zeros((128, 128, 3), dtype=np.uint8)
    success, encoded = cv2.imencode(".png", image)

    assert success
    result = analyze_image_bytes(encoded.tobytes())

    assert result["media_type"] == "image"
    assert result["status"] == "screened"
    assert result["verdict"] == "inconclusive"
    assert result["deepfake_model_available"] is False
    assert result["frames_analyzed"] == 1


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
