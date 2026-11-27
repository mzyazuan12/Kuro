from flask import Blueprint, request
from ..utils import get_openrouter_api_key
import os
import json
import requests
from ..utils import create_error_response, create_success_response
try:
    from backend.language_utils import language_display_name, normalize_lang_input
except Exception:
    from language_utils import language_display_name, normalize_lang_input  # type: ignore


translate_bp = Blueprint("translate", __name__)


@translate_bp.post("/translate")
def translate():
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    target = (data.get("target_lang") or "ja").strip()
    target_norm = normalize_lang_input(target)
    target_disp = language_display_name(target_norm)
    if not text:
        return create_error_response("text is required", 400)

    # Prefer OpenRouter; fallback to Gemini; final fallback: echo
    try:
        api_key = get_openrouter_api_key() or ""
        model = os.getenv("OPENROUTER_TRANSLATE_MODEL", "xiaomi/mimo-v2-flash")
        if api_key:
            system_prompt = (
                "You are a professional translator. Translate the user's text into natural "
                f"{target_disp}."
            )
            # Minimal style: no explanation, no brackets
            user_prompt = f"Translate into {target_disp}:\n\n{text}"
            payload = {
                "model": model,
                "messages": [
                    {"role": "system", "content": system_prompt + " Only output the translation."},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": 0.2,
            }
            headers = {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            }
            r = requests.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, data=json.dumps(payload), timeout=60)
            if r.ok:
                dj = r.json()
                translated = (
                    (dj.get("choices") or [{}])[0]
                    .get("message", {})
                    .get("content", "")
                    .strip()
                )
                if translated:
                    return create_success_response({"translated": translated}, "ok")
        # Gemini fallback
        GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
        if GEMINI_API_KEY:
            url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key=" + GEMINI_API_KEY
            prompt = f"Translate into {target_disp}. Only output the translation.\n\n{text}"
            payload = {"contents": [{"parts": [{"text": prompt}]}]}
            headers = {"Content-Type": "application/json"}
            r = requests.post(url, headers=headers, data=json.dumps(payload), timeout=30)
            if r.ok:
                dj = r.json()
                translated = (
                    dj.get("candidates", [{}])[0]
                    .get("content", {})
                    .get("parts", [{}])[0]
                    .get("text")
                )
                if translated:
                    return create_success_response({"translated": translated}, "ok")
    except Exception as e:
        # fall through to echo fallback
        pass

    # Fallback: echo original when translation unavailable
    return create_success_response({"translated": text}, "fallback")


