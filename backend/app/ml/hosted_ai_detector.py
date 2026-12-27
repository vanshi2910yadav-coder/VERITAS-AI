"""AI-generated image check through Sightengine. Off unless keys are set."""
import json
import os
import urllib.request
import uuid
from datetime import date

_usage = {"day": None, "count": 0}


def _unavailable(summary):
    return {"ai_image_model_available": False, "ai_image_verdict": "inconclusive",
            "ai_probability": None, "real_image_probability": None,
            "ai_image_analysis_method": "sightengine_genai", "ai_image_summary": summary}


def detect_ai_image(content, has_face=False):
    user = os.getenv("SIGHTENGINE_API_USER", "").strip().strip("\"'")
    secret = os.getenv("SIGHTENGINE_API_SECRET", "").strip().strip("\"'")
    if not user or not secret:
        return None

    if _usage["day"] != date.today():
        _usage.update(day=date.today(), count=0)
    if _usage["count"] >= int(os.getenv("VERITAS_AI_DAILY_LIMIT", "6")):
        return _unavailable("Today's AI detection limit has been reached.")
    _usage["count"] += 1

    boundary = uuid.uuid4().hex
    body = b""
    for name, value in (("models", "genai,deepfake" if has_face else "genai"), ("api_user", user), ("api_secret", secret)):
        body += (f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"'
                 f'\r\n\r\n{value}\r\n').encode()
    body += (f'--{boundary}\r\nContent-Disposition: form-data; name="media"; filename="image"'
             '\r\nContent-Type: application/octet-stream\r\n\r\n').encode()
    body += content + f"\r\n--{boundary}--\r\n".encode()

    try:
        request = urllib.request.Request(
            "https://api.sightengine.com/1.0/check.json", data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        with urllib.request.urlopen(request, timeout=20) as response:
            scores = json.load(response)["type"]
            score = float(scores["ai_generated"])
    except Exception as exc:
        try:
            reason = json.loads(exc.read())["error"]["message"]
        except Exception:
            reason = type(exc).__name__
        return _unavailable(f"The AI detection service failed: {reason}")

    verdict = ("likely_ai_generated" if score >= 0.8
               else "likely_real" if score <= 0.2 else "inconclusive")
    result = {"ai_image_model_available": True, "ai_image_verdict": verdict,
            "ai_probability": round(score * 100, 2),
            "real_image_probability": round((1 - score) * 100, 2),
            "ai_image_analysis_method": "sightengine_genai",
            "ai_image_summary": "Estimate from Sightengine. It can be wrong and is not proof of origin."}

    if has_face and "deepfake" in scores:
        fake = float(scores["deepfake"])
        result.update({
            "deepfake_model_available": True,
            "verdict": "likely_fake" if fake >= 0.8 else "likely_real" if fake <= 0.2 else "inconclusive",
            "fake_confidence": round(fake * 100, 2),
            "real_confidence": round((1 - fake) * 100, 2),
            "analysis_method": "sightengine_deepfake",
            "summary": "Face manipulation estimate from Sightengine. It can be wrong and is not proof.",
        })
    return result
