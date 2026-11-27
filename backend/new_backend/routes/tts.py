from flask import Blueprint, request, send_file, send_from_directory
from io import BytesIO
from ..utils import create_error_response
from pathlib import Path
import os
import requests
from urllib.parse import urlencode
try:
    # Shared language normalization across backend
    from backend.language_utils import map_language_for_gtts, normalize_lang_input
except Exception:
    # Fallback project-root import
    from language_utils import map_language_for_gtts, normalize_lang_input  # type: ignore

try:
    from gtts import gTTS
except Exception:
    gTTS = None


tts_bp = Blueprint("tts", __name__)
# /.../project6/backend/new_backend/routes/tts.py -> parents[3] == /.../project6
_PROJECT_ROOT = Path(__file__).resolve().parents[3]
# Prefer persistent storage so voice TTS can be replayed after reboot.
_PERSIST_AUDIO_DIR = Path(os.getenv("PERSIST_AUDIO_DIR", (_PROJECT_ROOT / "output" / "audio").as_posix()))
_LEGACY_TMP_AUDIO_DIR = Path("/tmp/audio_output")
for _d in (_PERSIST_AUDIO_DIR, _LEGACY_TMP_AUDIO_DIR):
    try:
        _d.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass


@tts_bp.post("/tts/elevenlabs")
def tts_proxy():
    # We proxy to gTTS to avoid external dependency for now
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    # Normalize to gTTS-compatible language
    lang = map_language_for_gtts((data.get("language") or "en").strip())
    if not text:
        return create_error_response("text is required", 400)
    if not gTTS:
        # Return empty audio/mp3 for graceful frontend handling
        empty = BytesIO()
        return send_file(empty, mimetype="audio/mpeg", as_attachment=False, download_name="speech.mp3")
    try:
        tts = gTTS(text=text, lang=lang)
        buf = BytesIO()
        tts.write_to_fp(buf)
        buf.seek(0)
        return send_file(buf, mimetype="audio/mpeg", as_attachment=False, download_name="speech.mp3")
    except Exception as e:
        return create_error_response(str(e), 500)


@tts_bp.post("/tts/deepgram")
def deepgram_tts():
    """
    Proxy to Deepgram TTS using aura-2-andromeda-en.
    Requires DEEPGRAM_API_KEY in environment.
    """
    api_key = os.getenv("DEEPGRAM_API_KEY", "").strip()
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    # Optional language hint; if non-English, prefer gTTS
    user_lang = normalize_lang_input(data.get("language")) if data.get("language") else None
    
    if not text:
        return create_error_response("text is required", 400)
    try:
        # If Deepgram is available and language is English or unspecified, try Deepgram first
        if api_key and (not user_lang or user_lang == "en"):
            # Deepgram TTS REST: https://api.deepgram.com/v1/speak?model=aura-2-amalthea-en
            url = "https://api.deepgram.com/v1/speak?model=aura-2-amalthea-en"
            headers = {
                "Authorization": f"Token {api_key}",
                "Content-Type": "application/json",
            }
            payload = {"text": text}
            r = requests.post(url, headers=headers, json=payload, timeout=60)
            
            if r.status_code == 200:
                buf = BytesIO(r.content)
                buf.seek(0)
                return send_file(buf, mimetype=r.headers.get("Content-Type", "audio/mpeg"), as_attachment=False, download_name="speech.mp3")
            # If Deepgram fails, fall through to gTTS fallback
        if gTTS:
            # Use requested or detected language via gTTS mapping
            lang = map_language_for_gtts(user_lang or "en")
            tts = gTTS(text=text, lang=lang)
            buf = BytesIO()
            tts.write_to_fp(buf)
            buf.seek(0)
            return send_file(buf, mimetype="audio/mpeg", as_attachment=False, download_name="speech.mp3")
        # Final fallback: empty audio to avoid UI crashes
        empty = BytesIO()
        return send_file(empty, mimetype="audio/mpeg", as_attachment=False, download_name="speech.mp3")
    except Exception as e:
        return create_error_response(str(e), 500)


@tts_bp.post("/tts/voicevox")
def voicevox_tts():
    """
    Proxy to local VOICEVOX engine.
    Requires VOICEVOX engine running (default http://localhost:50021).
    Accepts JSON: { text: string, speaker?: int, url?: string, fast_fallback?: bool }
    Returns WAV audio. If fast_fallback=true and VOICEVOX fails/slow, falls back to gTTS for instant Japanese.
    """
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    speaker = int(data.get("speaker") or 27)  # default: 後鬼 人間ver.
    base_url = (data.get("url") or os.getenv("VOICEVOX_URL", "http://localhost:50021")).rstrip("/")
    fast_fallback = data.get("fast_fallback", True)  # Use gTTS when VOICEVOX fails/slow

    if not text:
        return create_error_response("text is required", 400)

    try:
        # Step 1: audio_query - reduced timeouts for Docker (should be instant on localhost)
        aq_params = {"text": text, "speaker": speaker}
        aq = requests.post(f"{base_url}/audio_query", params=aq_params, timeout=5)
        if aq.status_code != 200:
            if fast_fallback and gTTS:
                buf = BytesIO()
                tts = gTTS(text=text, lang="ja")
                tts.write_to_fp(buf)
                buf.seek(0)
                return send_file(buf, mimetype="audio/mpeg", as_attachment=False, download_name="speech.mp3")
            return create_error_response(f"VOICEVOX audio_query failed: {aq.status_code}", 502)
        query_json = aq.json()

        # Step 2: synthesis - reduced timeout for Docker
        synth_params = {"speaker": speaker, "enable_interrogative_upspeak": True}
        syn = requests.post(f"{base_url}/synthesis", params=synth_params, json=query_json, timeout=15)
        if syn.status_code != 200:
            if fast_fallback and gTTS:
                buf = BytesIO()
                tts = gTTS(text=text, lang="ja")
                tts.write_to_fp(buf)
                buf.seek(0)
                return send_file(buf, mimetype="audio/mpeg", as_attachment=False, download_name="speech.mp3")
            return create_error_response(f"VOICEVOX synthesis failed: {syn.status_code}", 502)

        buf = BytesIO(syn.content)
        buf.seek(0)
        return send_file(buf, mimetype="audio/wav", as_attachment=False, download_name="speech.wav")
    except requests.Timeout:
        if fast_fallback and gTTS:
            try:
                buf = BytesIO()
                tts = gTTS(text=text, lang="ja")
                tts.write_to_fp(buf)
                buf.seek(0)
                return send_file(buf, mimetype="audio/mpeg", as_attachment=False, download_name="speech.mp3")
            except Exception:
                pass
        return create_error_response("VOICEVOX request timed out", 504)
    except Exception as e:
        if fast_fallback and gTTS:
            try:
                buf = BytesIO()
                tts = gTTS(text=text, lang="ja")
                tts.write_to_fp(buf)
                buf.seek(0)
                return send_file(buf, mimetype="audio/mpeg", as_attachment=False, download_name="speech.mp3")
            except Exception:
                pass
        return create_error_response(str(e), 500)


@tts_bp.get("/tts/file/<path:filename>")
def serve_tts_file(filename: str):
    # Search persistent first, then legacy /tmp for backward compatibility.
    for base in (_PERSIST_AUDIO_DIR, _LEGACY_TMP_AUDIO_DIR):
        try:
            target = base / filename
            if target.exists() and target.is_file():
                return send_from_directory(base.as_posix(), filename, as_attachment=False)
        except Exception:
            continue
    return create_error_response("file not found", 404)

