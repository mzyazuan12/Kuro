from flask import Blueprint, request
from ..utils import create_error_response
import os
import requests

asr_bp = Blueprint("asr", __name__)


@asr_bp.post("/whisper")
def whisper_transcribe():
    """
    Transcribe uploaded audio using OpenAI Whisper API if OPENAI_API_KEY is set.
    Expects multipart/form-data with field name 'audio'.
    Returns JSON: { text: "..." }
    """
    # Priority: Authorization: Bearer <key> -> X-OpenAI-Api-Key -> form field -> env var
    api_key = ""
    auth = request.headers.get("Authorization", "")
    if auth.lower().startswith("bearer "):
        api_key = auth.split(" ", 1)[1].strip()
    if not api_key:
        api_key = request.headers.get("X-OpenAI-Api-Key", "").strip()
    if not api_key:
        api_key = (request.form.get("openai_api_key") or "").strip()
    if not api_key:
        api_key = os.getenv("OPENAI_API_KEY", "").strip()
    file = request.files.get("audio")
    if not file:
        return create_error_response("audio is required", 400)
    if not api_key:
        # Soft fallback: return empty transcript with message
        return {"text": "", "error": "OPENAI_API_KEY not configured"}, 200
    try:
        files = {
            "file": (file.filename or "audio.webm", file.stream, file.mimetype or "audio/webm"),
        }
        data = {"model": "whisper-1"}
        headers = {"Authorization": f"Bearer {api_key}"}
        r = requests.post("https://api.openai.com/v1/audio/transcriptions", headers=headers, files=files, data=data, timeout=120)
        if r.status_code != 200:
            return create_error_response(f"OpenAI error {r.status_code}: {r.text}", 502)
        j = r.json()
        text = (j.get("text") or "").strip()
        return {"text": text}
    except Exception as e:
        return create_error_response(str(e), 500)


