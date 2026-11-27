"""Streaming SSE endpoint for voice assistant - ultra-low latency responses.

Optimizations for near-instant response:
- HTTP connection pooling with persistent session
- Reduced connect timeout (2s vs 5s)
- Pre-warmed connection on module load
- Streaming response with immediate chunk delivery
"""

from flask import Blueprint, request, Response
from ..utils import get_openrouter_api_key
import os
import json
import logging
from typing import Generator
import requests
import threading

voice_stream_bp = Blueprint("voice_stream", __name__)
logger = logging.getLogger(__name__)

# Use different models for text-only vs vision requests
# Text-only: Fast, reliable model
DEFAULT_TEXT_MODEL = (
    os.getenv("OPENROUTER_VOICE_CHAT_MODEL")
    or os.getenv("OPENROUTER_VOICE_MODEL")
    or "x-ai/grok-4.1-fast"  # Fast, reliable for text
)

# Vision: Model with image support
DEFAULT_VISION_MODEL = (
    os.getenv("OPENROUTER_VISION_MODEL")
    or "x-ai/grok-4.1-fast"  # Vision-capable default (override via OPENROUTER_VISION_MODEL)
)

# ============ CONNECTION POOLING FOR LOW LATENCY ============
# Persistent session with connection pooling - reuses TCP connections
_http_session: requests.Session | None = None
_session_lock = threading.Lock()


def _get_session() -> requests.Session:
    """Get or create a persistent HTTP session with connection pooling."""
    global _http_session
    if _http_session is None:
        with _session_lock:
            if _http_session is None:
                _http_session = requests.Session()
                # Mount adapter with connection pooling
                adapter = requests.adapters.HTTPAdapter(
                    pool_connections=4,
                    pool_maxsize=10,
                    max_retries=0,  # No retries for speed
                )
                _http_session.mount("https://", adapter)
                _http_session.mount("http://", adapter)
    return _http_session


def _prewarm_connection():
    """Pre-warm the connection to OpenRouter on module load."""
    try:
        api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
        if api_key:
            session = _get_session()
            # Simple HEAD request to establish connection pool
            session.head("https://openrouter.ai", timeout=2)
            logger.info("Pre-warmed OpenRouter connection")
    except Exception as e:
        logger.debug(f"Connection pre-warm failed (non-critical): {e}")


# Pre-warm on module load (non-blocking)
threading.Thread(target=_prewarm_connection, daemon=True).start()


def _get_Rika_system_prompt(language: str = "en") -> str:
    """Rika's system prompt optimized for streaming voice responses."""
    base = """I'm Rika! I give ULTRA-BRIEF voice answers.

MANDATORY RULES:
- Maximum 5 sentences per response - NEVER exceed this
- Start with the direct answer immediately
- NO LaTeX notation - say "x squared" never "$x^2$" or dollar signs
- NO technical symbols - convert ALL math to spoken words
- Be extremely concise

MATH SPEECH RULES:
- $x^2$ → "x squared" (or "x の二乗" in Japanese)
- $\\frac{1}{2}$ → "one half" (or "二分の一" in Japanese)
- $\\sqrt{x}$ → "square root of x" (or "x の平方根" in Japanese)
- $\\int$ → "integral of" (or "積分" in Japanese)
- Always use plain spoken words for ALL mathematical expressions

Keep it SHORT and CLEAR!"""
    if language and str(language).strip().lower() in ("ja", "japanese", "jp"):
        return base + "\n\nCRITICAL: Respond ONLY in Japanese. Use natural Japanese (日本語). End sentences with 。！？ Use 、 for commas. No English in your response."
    return base


def _clean_text_for_speech(text: str) -> str:
    """Remove LaTeX, limit sentences, and make text TTS-friendly."""
    import re
    
    # Strip all LaTeX notation (anything between $ signs)
    text = re.sub(r'\$[^$]+\$', '', text)
    text = re.sub(r'\$', '', text)  # Remove stray dollar signs
    
    # Replace common LaTeX-like patterns with spoken equivalents
    replacements = {
        r'\^2': ' squared',
        r'\^3': ' cubed',
        r'\\frac\{([^}]+)\}\{([^}]+)\}': r'\1 over \2',
        r'\\sqrt\{([^}]+)\}': r'square root of \1',
        r'\\int': 'integral of',
        r'\\sum': 'sum of',
    }
    
    for pattern, replacement in replacements.items():
        text = re.sub(pattern, replacement, text)
    
    # Limit to 5 sentences max
    sentences = re.split(r'([.!?])\s+', text)
    result_parts = []
    sentence_count = 0
    
    for i in range(0, len(sentences), 2):
        if sentence_count >= 5:
            break
        if i < len(sentences):
            sentence = sentences[i]
            punct = sentences[i + 1] if i + 1 < len(sentences) else ''
            if sentence.strip():
                result_parts.append(sentence.strip() + punct)
                sentence_count += 1
    
    return ' '.join(result_parts).strip()


def _stream_openrouter_response(message: str, model: str, api_key: str, image_data: str | None = None, language: str | None = None) -> Generator[str, None, None]:
    """Stream response from OpenRouter using SSE format with connection pooling.
    
    Args:
        message: User's text message
        model: OpenRouter model to use
        api_key: OpenRouter API key
        image_data: Optional base64 image data URL (e.g., data:image/png;base64,...)
    """
    session = _get_session()
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    
    # Build system prompt - enhanced for screenshots if image present
    lang = (language or "").strip().lower()
    system_prompt = _get_Rika_system_prompt(lang)
    max_tokens = 200  # Default for text-only

    if image_data:
        logger.info(f"Screen sharing: Image data received, length={len(image_data)}")
        # Enhanced system prompt specifically for screen description
        ja_rules = " Respond ONLY in Japanese (日本語)." if lang in ("ja", "japanese", "jp") else ""
        system_prompt = f"""I'm Rika! I describe what I see on screens clearly and helpfully.

MANDATORY RULES for screen sharing:
- IMMEDIATELY describe what you see: windows, apps, text, buttons, images
- Be specific: mention exact text, button labels, and visual elements
- Keep descriptions under 5 sentences but be informative
- If the user asks a question, answer based on what you see on screen
- NO LaTeX or mathematical notation - use plain language{ja_rules}

Start your response with a brief description of what's visible on screen."""
        max_tokens = 400  # More tokens for screen descriptions
    
    # Build user content - standard OpenRouter format (OpenAI-style)
    # For vision models, use array with text and image_url objects
    if image_data and image_data.startswith("data:"):
        logger.info("Screen sharing: Sending image with standard image_url format")
        # Make the user message more explicit for vision models
        user_message = message if message.strip() else "What do you see on my screen?"
        user_content = [
            {"type": "text", "text": user_message},
            {"type": "image_url", "image_url": {"url": image_data}}
        ]
    else:
        user_content = message
    
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ],
        "temperature": 0.7,
        "stream": True,
        "max_tokens": max_tokens,
    }
    
    try:
        with session.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers=headers,
            json=payload,
            stream=True,
            timeout=(5, 60),  # Longer timeout for vision models
        ) as response:
            if not response.ok:
                error_text = ""
                try:
                    error_text = response.text[:500]
                except:
                    pass
                logger.error(f"OpenRouter API error {response.status_code}: {error_text}")
                yield f'data: {json.dumps({"type": "error", "error": f"API error: {response.status_code}"})}\n\n'
                return
            
            has_content = False
            for line in response.iter_lines():
                if not line:
                    continue
                
                line_str = line.decode("utf-8")
                
                # Skip SSE prefix
                if line_str.startswith("data: "):
                    line_str = line_str[6:]
                
                # Skip [DONE] marker
                if line_str.strip() == "[DONE]":
                    break
                
                try:
                    chunk = json.loads(line_str)
                    delta = chunk.get("choices", [{}])[0].get("delta", {})
                    content = delta.get("content", "")
                    
                    if content:
                        has_content = True
                        yield f'data: {json.dumps({"type": "chunk", "text": content})}\n\n'
                        
                except json.JSONDecodeError:
                    continue
            
            if not has_content:
                logger.warning("No content received from API")
                yield f'data: {json.dumps({"type": "error", "error": "No response from model"})}\n\n'
                return
            
            # Signal completion
            yield f'data: {json.dumps({"type": "done"})}\n\n'
            
    except requests.Timeout:
        logger.error("OpenRouter request timed out")
        yield f'data: {json.dumps({"type": "error", "error": "Request timed out"})}\n\n'
    except Exception as e:
        logger.exception("Stream request failed")
        yield f'data: {json.dumps({"type": "error", "error": str(e)})}\n\n'


@voice_stream_bp.post("/voice/stream")
def voice_stream():
    """Stream voice assistant response via SSE.
    
    Request body: {
        "message": "user question",
        "image_data": "data:image/png;base64,..."  # Optional screenshot
    }
    
    Response: SSE stream with events:
      - {"type": "chunk", "text": "..."} - partial response text
      - {"type": "done"} - stream complete
      - {"type": "error", "error": "..."} - error occurred
    """
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    image_data = data.get("image_data")  # Optional: screenshot data URL
    language = (data.get("language") or "").strip() or None  # "ja" for Japanese output

    if not message:
        return {"error": "message is required"}, 400
    
    api_key = get_openrouter_api_key() or ""
    if not api_key:
        # Fallback: return non-streaming response
        return {"error": "No API key configured"}, 500
    
    # Auto-select model: vision model if image provided, text model otherwise
    model = DEFAULT_VISION_MODEL if image_data else DEFAULT_TEXT_MODEL
    logger.info(f"Selected model: {model} (has_image={bool(image_data)})")
    
    def generate():
        yield from _stream_openrouter_response(message, model, api_key, image_data, language)
    
    return Response(
        generate(),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # Disable nginx buffering
        },
    )


@voice_stream_bp.get("/voice/stream/health")
def voice_stream_health():
    """Health check for streaming endpoint."""
    return {"status": "ok", "streaming": True}
