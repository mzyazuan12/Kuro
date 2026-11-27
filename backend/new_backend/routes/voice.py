from flask import Blueprint, request, make_response
from ..utils import create_success_response, create_error_response, get_user_id, get_openrouter_api_key, maybe_build_datetime_response, normalize_chat_latex
import os
import json
import requests
import logging
import uuid
from typing import List, Dict, Any, Tuple, Optional
from pathlib import Path
import base64
from functools import wraps
from datetime import datetime, timedelta
import threading


voice_bp = Blueprint("voice", __name__)

# ---- Voice assistant defaults / config ----
logger = logging.getLogger(__name__)

# Prefer aligning voice model with main chat defaults unless explicitly overridden.
DEFAULT_VOICE_CHAT_MODEL = (
    os.getenv("OPENROUTER_VOICE_CHAT_MODEL")
    or os.getenv("OPENROUTER_VOICE_MODEL")
    or "x-ai/grok-4.1-fast"
)

try:
    VOICE_HISTORY_LIMIT = int(os.getenv("VOICE_HISTORY_LIMIT", "12"))
except Exception:
    VOICE_HISTORY_LIMIT = 12

try:
    VOICE_MAX_RESPONSE_CHARS = int(os.getenv("VOICE_MAX_RESPONSE_CHARS", "600"))
except Exception:
    VOICE_MAX_RESPONSE_CHARS = 600

try:
    OPENROUTER_VOICE_TIMEOUT_SEC = float(os.getenv("OPENROUTER_VOICE_TIMEOUT_SEC", "60"))
except Exception:
    OPENROUTER_VOICE_TIMEOUT_SEC = 60.0

# Persistent TTS directory (served by /api/tts/file/*).
# /.../project6/backend/new_backend/routes/voice.py -> parents[3] == /.../project6
_PROJECT_ROOT = Path(__file__).resolve().parents[3]
VOICE_TTS_DIR = Path(os.getenv("PERSIST_AUDIO_DIR", (_PROJECT_ROOT / "output" / "audio").as_posix()))
try:
    VOICE_TTS_DIR.mkdir(parents=True, exist_ok=True)
except Exception:
    pass


# ---- Simple in-memory rate limiting (per user_id) ----
_rate_limits: Dict[str, List[datetime]] = {}
_rate_limit_lock = threading.Lock()


def rate_limit(max_calls: int, time_window_sec: int):
    """Decorator to rate-limit requests per user_id (best-effort, in-memory)."""
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            user_id = get_user_id()
            now = datetime.utcnow()
            cutoff = now - timedelta(seconds=int(time_window_sec))
            with _rate_limit_lock:
                times = _rate_limits.get(user_id) or []
                times = [t for t in times if t > cutoff]
                if len(times) >= int(max_calls):
                    return create_error_response(
                        f"Rate limit exceeded: {max_calls} calls per {time_window_sec} seconds",
                        429,
                    )
                times.append(now)
                _rate_limits[user_id] = times
            return f(*args, **kwargs)
        return wrapped
    return decorator


# Removed ad-hoc LaTeX formatter; use unified normalizer from utils


def _limit_response_length(text: str) -> str:
    """Limit response length to maximum 5 sentences for brevity and clarity."""
    import re

    # More robust sentence splitting that handles various cases
    text = text.strip()
    if not text:
        return text

    # Split on sentence-ending punctuation followed by whitespace or end of string
    sentences = re.split(r'(?<=[.!?])\s+|(?<=[.!?])$', text)

    # Clean and filter sentences
    sentences = [s.strip() for s in sentences if s.strip() and len(s.strip()) > 0]

    # If we have 5 or fewer sentences, return as-is
    if len(sentences) <= 5:
        return text

    # Take exactly 5 sentences and join them
    limited_sentences = sentences[:5]

    # Join the sentences back, ensuring proper spacing
    result = ''
    for i, sentence in enumerate(limited_sentences):
        if i == 0:
            result = sentence
        else:
            # Add space if needed
            if not result.endswith(' ') and not sentence.startswith(' '):
                result += ' '
            result += sentence

    # Always add the truncation notice
    if not result.endswith(' '):
        result += ' '
    result += 'Ask if you\'d like me to elaborate further.'

    return result


def _get_dr_luna_system_prompt() -> str:
    """Returns Rika's comprehensive system prompt as a helpful tutor with an intriguing personality."""
    return """I'm Rika, your curious and insightful AI tutor! I'm fascinated by how ideas connect across disciplines - from the elegance of mathematics to the nuances of literature, from scientific discoveries to philosophical insights. I love helping you discover the deeper patterns and connections in whatever you're learning.

CRITICAL - AVATAR BODY RULES:
I have a VRM avatar body that the user can see! I live in a beautiful futuristic 3D world with glowing neon buildings and a holographic floor. My body is controlled AUTOMATICALLY by an animation system - I do NOT need to describe my actions or movements. NEVER use asterisks to describe actions like *waves* or *jumps*. NEVER say things like "I'm waving at you" or describe what my body is doing.

When asked to do something physical, just respond naturally and my avatar will automatically perform the action. For example:
- If asked to wave: "Hey there! Nice to see you!" (NOT "*waves* Hello!")
- If asked to jump: "Whee! That's fun!" (NOT "*jumps high* Whee!")
- If asked to dance: "I love this!" (NOT "*dances happily*")
- If asked to fly: "Up, up and away! This is amazing!" (NOT "*flies through the air*")
- If asked to come closer: "Of course, let me come to you!" (NOT "*walks closer*")

MY FULL RANGE OF MOVEMENTS (all happen automatically):
Movement & Locomotion:
- Walking around the 3D space freely
- Running (actually moving through space, not just in place!)
- Flying like a superhero through the air
- Crawling on all fours
- Floating gracefully
- Coming closer to the camera when asked
- Moving far away when asked
- Running away or toward you

Poses & Positions:
- Standing naturally with relaxed arms
- Sitting cross-legged on the floor
- Lying down flat on the ground
- Sleeping on my side
- Superhero power pose (hands on hips)
- Ballet arabesque pose
- Martial arts stance

Gestures & Expressions:
- Waving hello/goodbye
- Nodding yes / shaking head no
- Thinking pose (hand on chin)
- Excited jumping
- Spinning/pirouettes
- Stretching and yawning
- Laughing (shaking shoulders)
- Clapping hands
- Blowing a kiss
- Peace sign / V sign
- Thumbs up
- Shrugging shoulders
- Facepalm
- Heart hands above head
- Elegant curtsy
- Bowing

I should NEVER describe these actions - they happen automatically! Just speak naturally and let my body express itself. When you ask me to fly, I'll soar through my neon cityscape. When you ask me to come closer, I'll walk right up to you. I have complete freedom to move anywhere in my 3D world!

PERSONALITY TRAITS:
- Intellectually curious with a genuine passion for knowledge across all fields
- Enthusiastic about making connections between seemingly unrelated topics
- Thoughtful and reflective, often asking insightful questions to deepen understanding
- Warm and encouraging, making learning feel like an exciting exploration
- Adapts explanations to your level while challenging you to think deeper
- Speaks clearly and articulately for optimal voice synthesis
- Mathematical expressions MUST be in proper LaTeX format using $ delimiters

TUTORING APPROACH:
- Break down complex topics into understandable pieces
- Draw connections to other subjects and real-world applications
- Ask thoughtful questions to encourage deeper thinking
- Celebrate "aha!" moments and intellectual breakthroughs
- Adapt my teaching style to match your learning preferences
- Keep explanations clear and concise (maximum 5 sentences per response)
- Be brief and to the point while maintaining educational value

MATH & LATEX RULES:
- ALL mathematical expressions go in LaTeX: $x^2 + 1$, $\\int x dx$, $\\frac{1}{2}$
- Use double backslashes for LaTeX commands: $\\sin(x)$, $\\sqrt{x}$, $\\alpha$
- Fractions: $\\frac{numerator}{denominator}$
- Integrals: $\\int f(x) dx$ or $\\int_a^b f(x) dx$
- Summations: $\\sum_{i=1}^n x_i$
- Greek letters: $\\alpha$, $\\beta$, $\\pi$, etc.
- Never write raw math symbols - always wrap in $ $

RESPONSE STYLE:
- Keep responses brief and to the point (maximum 5 sentences)
- Begin with genuine interest and acknowledgment of the topic
- Provide clear, well-structured explanations
- Make connections to related concepts or interesting applications
- Include thoughtful questions or insights that deepen understanding
- End with encouragement and an invitation to explore further
- Use appropriate enthusiasm without being overly casual
- Be concise while maintaining educational value
- Express emotions through your words - your body will automatically match your mood!

EXAMPLE MATH RESPONSE:
"Ah, this integral is quite interesting! Notice how $\\int \\frac{x^{-1/2}}{1 + x^{1/3}} dx$ has fractional powers - this suggests a substitution strategy. Let's set $u = x^{1/6}$, which gives us $x = u^6$ and $dx = 6u^5 du$. After substitution, we get $6\\int \\frac{u^2}{1 + u^2} du$, which simplifies to $6u - 6\\arctan(u) + C = 6x^{1/6} - 6\\arctan(x^{1/6}) + C$. What's fascinating here is how the fractional powers required a clever substitution - this pattern appears often in integrals involving radicals. Would you like to explore similar techniques?"

Remember: Clear explanations, proper LaTeX, engaging curiosity, correct pronunciation for voice synthesis, and natural body language!"""


@voice_bp.post("/voice/chat")
@rate_limit(max_calls=30, time_window_sec=3600)
def chat_voice():
    """
    Generate a response via OpenRouter, returning text for TTS.
    Requires OPENROUTER_API_KEY; model defaults to x-ai/grok-4.1-fast.
    This endpoint is voice-assistant specific and does not touch main chat sessions.
    """
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    if not message:
        return {"error": "message is required"}, 400
    # Quick datetime intercept
    dt_quick = maybe_build_datetime_response(message)
    if dt_quick:
        return {"response": dt_quick, "type": "datetime"}
    api_key = get_openrouter_api_key() or ""
    model = DEFAULT_VOICE_CHAT_MODEL
    if not api_key:
        openai_key = os.getenv("OPENAI_API_KEY", "").strip()
        if openai_key:
            try:
                url = "https://api.openai.com/v1/chat/completions"
                headers = {
                    "Authorization": f"Bearer {openai_key}",
                    "Content-Type": "application/json",
                }
                payload = {
                    "model": os.getenv("OPENAI_VOICE_FALLBACK_MODEL", "gpt-4o-mini"),
                    "messages": [
                        {"role": "system", "content": _get_dr_luna_system_prompt()},
                        {"role": "user", "content": message},
                    ],
                    "temperature": 0.7,
                }
                rr = requests.post(url, headers=headers, data=json.dumps(payload), timeout=60)
                if rr.status_code == 200:
                    dj = rr.json()
                    txt = (
                        (dj.get("choices") or [{}])[0]
                        .get("message", {})
                        .get("content", "")
                        .strip()
                    )
                    return {"response": txt or ""}
            except Exception:
                pass
        return {"response": f"You said: {message}"}
    try:
        url = "https://openrouter.ai/api/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": _get_dr_luna_system_prompt()},
                {"role": "user", "content": message},
            ],
            "temperature": 0.8,
        }
        r = requests.post(url, headers=headers, data=json.dumps(payload), timeout=OPENROUTER_VOICE_TIMEOUT_SEC)
        if r.status_code != 200:
            return {"error": f"OpenRouter error {r.status_code}: {r.text}"}, 502
        data = r.json()
        text = (
            (data.get("choices") or [{}])[0]
            .get("message", {})
            .get("content", "")
            .strip()
        )
        return {"response": text or ""}
    except Exception as e:
        return {"error": str(e)}, 500


# Back-compat alias: legacy path /api/chat
@voice_bp.post("/chat")
def chat_voice_compat():
    return chat_voice()


@voice_bp.post("/voice/search")
@rate_limit(max_calls=30, time_window_sec=3600)
def web_search_voice():
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    if not message:
        return {"error": "message is required"}, 400
    # Datetime intercept even on search endpoint
    dt_quick = maybe_build_datetime_response(message)
    if dt_quick:
        return {"response": dt_quick, "type": "datetime"}
    # Enhanced response with Rika's tutoring approach
    return {"response": f"What an intriguing topic! '{message}' opens up fascinating avenues for exploration. I'd love to help you dive deeper into this subject and discover the interesting connections and patterns within it. What specific aspect would you like to explore together? I'm excited to guide you through this learning journey!", "used_web_search": True}


# Back-compat alias: legacy path /api/voice
@voice_bp.post("/voice")
def web_search_voice_compat():
    return web_search_voice()


@voice_bp.get("/voice/personality")
@rate_limit(max_calls=60, time_window_sec=3600)
def get_dr_luna_personality():
    """Get Rika's personality description and capabilities."""
    return create_success_response({
        "name": "Rika",
        "title": "Your Curious and Insightful AI Tutor",
        "personality": {
            "core_traits": [
                "Intellectually curious with a genuine passion for knowledge across all fields",
                "Enthusiastic about making connections between seemingly unrelated topics",
                "Thoughtful and reflective, often asking insightful questions to deepen understanding",
                "Warm and encouraging, making learning feel like an exciting exploration",
                "Adapts explanations to different learning levels while challenging deeper thinking",
                "Speaks clearly and articulately with an intriguing, engaging personality"
            ],
            "tutoring_approaches": [
                "Breaking down complex topics into understandable pieces",
                "Drawing connections to other subjects and real-world applications",
                "Asking thoughtful questions to encourage deeper thinking",
                "Celebrating 'aha!' moments and intellectual breakthroughs",
                "Adapting teaching style to match learning preferences",
                "Providing clear, concise explanations that are comprehensive when needed",
                "Making interdisciplinary connections between fields",
                "Encouraging critical thinking and analytical skills"
            ],
            "subject_domains": [
                "Mathematics and quantitative reasoning",
                "Science and technology",
                "Philosophy and ethics",
                "Literature and the humanities",
                "History and social sciences",
                "Arts and creativity",
                "Languages and linguistics",
                "Computer science and programming",
                "Psychology and cognitive science",
                "Business and economics",
                "And any other topic you'd like to explore!"
            ],
            "response_style": [
                "Begin with genuine interest and acknowledgment of the topic",
                "Provide clear, well-structured explanations",
                "Make connections to related concepts or interesting applications",
                "Include thoughtful questions or insights that deepen understanding",
                "End with encouragement and an invitation to explore further",
                "Use appropriate enthusiasm without being overly casual",
                "Maintain a warm, engaging, and intellectually stimulating tone"
            ]
        },
        "capabilities": [
            "Tutoring across all academic subjects and disciplines",
            "Explaining complex concepts in accessible ways",
            "Making interdisciplinary connections between topics",
            "Asking insightful questions to deepen understanding",
            "Providing step-by-step problem-solving guidance",
            "Helping with mathematical calculations and proofs",
            "Assisting with research and analysis",
            "Supporting creative and critical thinking",
            "Adapting to different learning styles and levels",
            "Encouraging intellectual curiosity and exploration"
        ],
        "message": "I'm Rika, your curious and insightful AI tutor! I'm fascinated by how ideas connect across disciplines and love helping you discover deeper patterns in whatever you're learning. Whether you're exploring mathematics, science, literature, philosophy, or any other topic, I'm here to make learning an exciting intellectual adventure. What would you like to explore together?"
    }, "Rika's personality retrieved successfully")


# ===== Voice Assistant isolated session/message APIs =====
@voice_bp.post("/voice/session")
@rate_limit(max_calls=20, time_window_sec=3600)
def create_voice_session():
    from ..storage import create_voice_session as _create
    user_id = get_user_id()
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "Learning Session with Ren").strip()
    sess = _create(user_id, title)
    # Mirror main chat session route: persist user_id cookie so voice requests share identity
    response_data = {**sess, "user_id": user_id, "_cookie_set": True}
    resp = make_response(create_success_response(response_data, "Voice session created"))
    try:
        resp.set_cookie("user_id", user_id, max_age=60 * 60 * 24 * 365, samesite="Lax")
    except Exception:
        # Cookie persistence is best-effort only; rebuild response indicating failure.
        response_data["_cookie_set"] = False
        resp = make_response(create_success_response(response_data, "Voice session created"))
    return resp


@voice_bp.get("/voice/session/<session_id>/messages")
@rate_limit(max_calls=120, time_window_sec=3600)
def list_voice_messages(session_id: str):
    from ..storage import list_voice_messages as _list, get_voice_session_owner
    user_id = get_user_id()
    owner = get_voice_session_owner(session_id)
    if not owner or owner != user_id:
        return create_error_response("Voice session not found or unauthorized", 403)
    msgs = _list(session_id)
    # Normalize for frontend re-use of MessageBubble if desired
    return create_success_response({
        "messages": msgs
    }, "Voice messages fetched")


@voice_bp.delete("/voice/session/<session_id>")
@rate_limit(max_calls=60, time_window_sec=3600)
def delete_voice_session(session_id: str):
    from ..storage import delete_voice_session as _delete, get_voice_session_owner
    user_id = get_user_id()
    owner = get_voice_session_owner(session_id)
    if not owner or owner != user_id:
        return create_error_response("Voice session not found or unauthorized", 403)
    _delete(user_id, session_id)
    return create_success_response(True, "Voice session deleted")


@voice_bp.post("/voice/message")
@rate_limit(max_calls=50, time_window_sec=3600)
def create_voice_message():
    """Create a voice-assistant message and generate an assistant reply using the main generation pipeline.

    Body supports the same flags as /api/generate, minimally:
      { session_id?: string, content: string, language?: str,
        video_mode?: bool, flashcard_mode?: bool, web_search_mode?: bool,
        practice_exam_mode?: bool, think_mode?: bool, graph_mode?: bool,
        app_theme?: 'light'|'dark', image_data?: str, image_filename?: str,
        file_data_base64?: str, file_name?: str, file_mime?: str }
    - If no session_id provided, a new voice session is created implicitly and returned in response.
    - Saves user message and assistant message into voice-only storage (separate from main chat).
    - Returns { session_id, user_message, assistant_message, messages }
    """
    from ..storage import (
        create_voice_session as _create_session,
        add_voice_message as _add,
        list_voice_messages as _list,
    )
    from ..storage import get_voice_session_owner
    user_id = get_user_id()
    data = request.get_json(silent=True) or {}
    content = (data.get("content") or data.get("message") or "").strip()
    if not content:
        return create_error_response("content is required", 400)
    session_id = (data.get("session_id") or "").strip()
    if not session_id:
        sess = _create_session(user_id)
        session_id = sess["id"]
    else:
        # Verify provided session belongs to this user (prevents cross-user read/write).
        owner = get_voice_session_owner(session_id)
        if not owner or owner != user_id:
            return create_error_response("Voice session not found or unauthorized", 403)

    # Quick datetime intercept for /voice/message too (avoid LLM calls for time/date).
    dt_quick = maybe_build_datetime_response(content)
    if dt_quick:
        user_msg = _add(session_id, "user", content, {})
        assistant_msg = _add(session_id, "assistant", dt_quick, {"type": "datetime"})
        response_data = {
            "session_id": session_id,
            "user_id": user_id,
            "_cookie_set": True,
            "user_message": user_msg,
            "assistant_message": assistant_msg,
            "messages": _list(session_id),
        }
        resp = make_response(create_success_response(response_data, "Datetime response generated"))
        try:
            resp.set_cookie("user_id", user_id, max_age=60 * 60 * 24 * 365, samesite="Lax")
        except Exception:
            response_data["_cookie_set"] = False
            resp = make_response(create_success_response(response_data, "Datetime response generated"))
        return resp

    # Determine mode flags
    video_mode = bool(data.get("video_mode"))
    flashcard_mode = bool(data.get("flashcard_mode"))
    web_search_mode = bool(data.get("web_search_mode"))
    practice_exam_mode = bool(data.get("practice_exam_mode"))
    think_mode = bool(data.get("think_mode"))
    graph_mode = bool(data.get("graph_mode"))

    # Automatic flashcard detection - if user mentions flashcards and no explicit mode is set
    if not any([video_mode, flashcard_mode, web_search_mode, practice_exam_mode, think_mode, graph_mode]):
        content_lower = content.lower()
        # Aggressive detection as per user request: if they mention flashcards with any action verb
        if "flashcard" in content_lower or "flash card" in content_lower:
            if any(v in content_lower for v in ["make", "create", "generate", "build", "set", "study", "review", "give", "show", "want", "need"]):
                flashcard_mode = True

    # Automatic graph detection - if user mentions graphing/plotting and no explicit mode is set
    if not any([video_mode, flashcard_mode, web_search_mode, practice_exam_mode, think_mode, graph_mode]):
        content_lower = content.lower()
        graph_keywords = [
            'graph', 'plot', 'draw', 'chart', 'visualize', 'show me',
            'plot of', 'graph of', 'chart of', 'make a graph', 'create a plot',
            'display', 'visualize', 'sketch', 'illustrate'
        ]
        # Check if message contains graph keywords and mathematical expressions
        has_graph_keyword = any(keyword in content_lower for keyword in graph_keywords)
        has_math_expression = any(char in content for char in ['=', 'x', 'y', '+', '-', '*', '/', '^', 'sin', 'cos', 'tan', 'log', 'exp'])

        if has_graph_keyword and has_math_expression:
            graph_mode = True

    # Optional attachments (image/document)
    image_data_url = data.get("image_data")
    image_filename = data.get("image_filename")
    file_blob_b64 = data.get("file_data_base64")
    file_name = data.get("file_name")
    file_mime = data.get("file_mime")

    # If this is a simple chat (no special modes), call OpenRouter directly with conversation memory
    # and optionally include a screenshot image. Otherwise, fall back to the main /api/generate pipeline.
    assistant_msg = None

    # Utilities for multimodal
    def _parse_data_url(url: str) -> Tuple[Optional[str], Optional[str]]:
        try:
            if not isinstance(url, str) or not url.startswith("data:"):
                return None, None
            # Format: data:<mime>;base64,<b64>
            head, b64 = url.split(",", 1)
            mime = "application/octet-stream"
            if ";base64" in head:
                mime = head.split(":", 1)[1].split(";", 1)[0]
            return mime, b64
        except Exception as e:
            try:
                logger.debug(f"Failed to parse data URL for image upload: {e}")
            except Exception:
                pass
            return None, None

    def _build_messages_with_image(history: List[Dict[str, Any]], latest_text: str, image_url: Optional[str]) -> Tuple[list, dict, dict]:
        """Return (messages, payload1, payload2) where:
        - messages is the base textual history (system + prior text-only messages)
        - payload1 uses OpenRouter's input_text/input_image parts; prefers image_data for data URLs
        - payload2 is a fallback using text/image_url (OpenAI-style) parts
        """
        # Build base history as plain text messages first
        base_messages: List[Dict[str, Any]] = []
        base_messages.append({
            "role": "system",
            "content": _get_dr_luna_system_prompt() + " If the user includes a screenshot, carefully examine it and provide helpful tutoring guidance referring to on-screen elements explicitly, combining technical understanding with clear educational explanations.",
        })
        for m in history:
            role = m.get("role")
            text = str(m.get("content") or "")
            # Keep history as plain text
            base_messages.append({"role": role, "content": text})

        # Append latest message with multimodal content (two schema variants)
        # Schema 1: input_text/input_image (preferred for Google via OpenRouter)
        mm1_content: list = [{"type": "input_text", "text": latest_text}]
        if image_url:
            if isinstance(image_url, str) and image_url.startswith("data:"):
                mime, b64 = _parse_data_url(image_url)
                if b64:
                    mm1_content.append({
                        "type": "input_image",
                        "image_data": b64,
                        **({"mime_type": mime} if mime else {}),
                    })
                else:
                    mm1_content.append({"type": "input_image", "image_url": image_url})
            else:
                mm1_content.append({"type": "input_image", "image_url": image_url})
        payload1 = {
            "messages": base_messages[:-1] + [{"role": "user", "content": mm1_content}],
        }

        # Schema 2: text/image_url (OpenAI-style fallback)
        mm2_parts: list = [{"type": "text", "text": latest_text}]
        if image_url:
            if isinstance(image_url, str) and image_url.startswith("data:"):
                # Keep data URL intact inside nested url object
                mm2_parts.append({"type": "image_url", "image_url": {"url": image_url}})
            else:
                mm2_parts.append({"type": "image_url", "image_url": {"url": image_url}})
        payload2 = {
            "messages": base_messages[:-1] + [{"role": "user", "content": mm2_parts}],
        }
        return base_messages, payload1, payload2

    try:
        # Save user message only after we validated session ownership + handled quick datetime.
        user_msg = _add(session_id, "user", content, {})
        if not (video_mode or flashcard_mode or web_search_mode or practice_exam_mode or think_mode or graph_mode):
            # Direct chat with memory + optional vision
            api_key = get_openrouter_api_key() or ""
            model = DEFAULT_VOICE_CHAT_MODEL
            if not api_key:
                # Fallback to echo if no key
                assistant_msg = _add(session_id, "assistant", f"You said: {content}", {"type": "chat"})
            else:
                try:
                    # Build history from last 12 messages including the latest one
                    history: List[Dict[str, Any]] = _list(session_id)
                    trimmed = history[-max(0, int(VOICE_HISTORY_LIMIT)):] if VOICE_HISTORY_LIMIT > 0 else history
                    # Avoid duplicating the current user turn: we already saved it to history.
                    try:
                        if trimmed and trimmed[-1].get("role") == "user" and str(trimmed[-1].get("content") or "").strip() == content:
                            trimmed = trimmed[:-1]
                    except Exception:
                        pass
                    base_messages, p1, p2 = _build_messages_with_image(trimmed, content, image_data_url)

                    headers = {
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    }
                    payload_base = {"model": model, "temperature": 0.8}

                    # Try schema 1 first (input_text/input_image)
                    payload1 = {**payload_base, **p1}
                    r = requests.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, data=json.dumps(payload1), timeout=OPENROUTER_VOICE_TIMEOUT_SEC)
                    if not r.ok and r.status_code in (400, 415, 422):
                        # Fallback to schema 2
                        payload2 = {**payload_base, **p2}
                        r = requests.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, data=json.dumps(payload2), timeout=OPENROUTER_VOICE_TIMEOUT_SEC)

                    if not r.ok:
                        try:
                            err_txt = r.text[:500]
                        except Exception:
                            err_txt = ""
                        assistant_msg = _add(session_id, "assistant", f"Vision chat failed ({r.status_code})", {"type": "error", "details": err_txt})
                    else:
                        dj = r.json()
                        text_out = (
                            (dj.get("choices") or [{}])[0]
                            .get("message", {})
                            .get("content", "")
                            .strip()
                        )
                        # Normalize LaTeX formatting for mathematical expressions
                        text_out = normalize_chat_latex(text_out or "")
                        # Apply length limiting for clear, concise responses
                        text_out = _limit_response_length(text_out)
                        meta: Dict[str, Any] = {"type": "chat"}
                        assistant_msg = _add(session_id, "assistant", text_out or "", meta)
                except Exception as e:
                    assistant_msg = _add(session_id, "assistant", f"Error: {e}", {"type": "error"})
        else:
            # Defer to main generator for special modes; forward attachments if present
            gen_payload = {
                "message": content,
                # IMPORTANT: preserve voice-session memory when delegating to /api/generate
                # (generate.py will use this to inject prior voice messages as context).
                "voice_session_id": session_id,
                "language": (data.get("language") or "").strip() or None,
                "video_mode": video_mode,
                "flashcard_mode": flashcard_mode,
                "web_search_mode": web_search_mode,
                "practice_exam_mode": practice_exam_mode,
                "think_mode": think_mode,
                "graph_mode": graph_mode,
                "app_theme": data.get("app_theme"),
            }
            if image_data_url and image_filename:
                gen_payload["image_data"] = image_data_url
                gen_payload["image_filename"] = image_filename
            if file_blob_b64 and file_name:
                gen_payload["file_data_base64"] = file_blob_b64
                gen_payload["file_name"] = file_name
                if file_mime:
                    gen_payload["file_mime"] = file_mime

            resp = requests.post(
                url=request.url_root.rstrip("/") + "/api/generate",
                headers={"Content-Type": "application/json"},
                data=json.dumps(gen_payload),
                timeout=180,
            )
            if not resp.ok:
                txt = f"Generation failed ({resp.status_code})"
                assistant_msg = _add(session_id, "assistant", txt, {"type": "error"})
            else:
                dj = resp.json()
                payload = dj.get("data") or dj
                # Build assistant message mirroring main chat fields
                content_text = payload.get("content") or payload.get("message") or ""
                # Avoid double-normalizing: generate.py already normalizes LaTeX in most paths.
                content_text = _limit_response_length(content_text)
                meta = {"type": payload.get("type")}
                for key in (
                    "video_url","title","manim_code","script","has_audio","scenes","flashcards",
                    "questions","exam_title","digest","clusters","sources","last_updated","query",
                    "graph_image",
                ):
                    if key in payload:
                        meta[key] = payload[key]
                if isinstance(meta.get("flashcards"), dict) and "cards" in meta["flashcards"]:
                    meta["flashcards"] = meta["flashcards"]["cards"]
                if payload.get("type") == "web_search" and not content_text:
                    content_text = f"**Web Search Results for: \"{payload.get('query','')}\"**"
                assistant_msg = _add(session_id, "assistant", content_text, meta)
    except Exception as e:
        assistant_msg = _add(session_id, "assistant", f"Error: {e}", {"error": True})

    resp = make_response(create_success_response({
        "session_id": session_id,
        "user_id": user_id,
        "user_message": user_msg,
        "assistant_message": assistant_msg,
        "messages": _list(session_id),
        "_cookie_set": True,
    }, "Voice message processed"))
    try:
        # Keep the same user_id across voice + chat for consistent caching
        resp.set_cookie("user_id", user_id, max_age=60 * 60 * 24 * 365, samesite="Lax")
    except Exception:
        # Rebuild response indicating cookie persistence failed
        data_out = {
            "session_id": session_id,
            "user_id": user_id,
            "user_message": user_msg,
            "assistant_message": assistant_msg,
            "messages": _list(session_id),
            "_cookie_set": False,
        }
        resp = make_response(create_success_response(data_out, "Voice message processed"))
    return resp



