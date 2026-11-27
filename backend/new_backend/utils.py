import os
import re
import uuid
from datetime import datetime, timezone
from flask import request, jsonify


# Unified LaTeX normalization for chat text.
# Rules:
#  - Preserve fenced code blocks and inline code exactly
#  - Convert \(...\) -> $...$ and \[...\] / $$...$$ / environments -> display blocks
#  - Ensure display math isolated with surrounding blank lines
#  - Pair up inline $ if possible; escape a trailing unmatched $
#  - Escape currency-like dollars (e.g., $123) when unmatched
#  - Collapse excessive blank lines
_INLINE_LATEX = re.compile(r"\\\((.+?)\\\)", re.DOTALL)
_DISPLAY_LATEX = re.compile(r"\\\[(.+?)\\\]", re.DOTALL)
_ENV_BEGIN = re.compile(r"\\begin\{(align\*?|equation\*?|gather\*?|pmatrix|bmatrix|cases)\}([\s\S]*?)\\end\{\1\}", re.IGNORECASE)


def normalize_chat_latex(text: str | None) -> str:
    r"""Normalize LaTeX in chat text for consistent rendering across languages."""
    if not text:
        return ""

    source = str(text).replace("\r\n", "\n").replace("\r", "\n")

    # Split into segments: fenced code, inline code, and normal text
    parts: list[tuple[str, str]] = []  # (kind, content)
    i = 0
    while i < len(source):
        # Fenced code block ```
        if source.startswith("```", i):
            j = source.find("\n```", i + 3)
            end = j + 4 if j != -1 else len(source)
            parts.append(("code_block", source[i:end]))
            i = end
            continue
        # Inline code `...`
        if source[i] == '`':
            j = source.find('`', i + 1)
            end = (j + 1) if j != -1 else (i + 1)
            parts.append(("code_inline", source[i:end]))
            i = end
            continue
        # Normal text chunk until next special marker
        next_markers = [m for m in [source.find("```", i), source.find('`', i)] if m != -1]
        end = min(next_markers) if next_markers else len(source)
        parts.append(("text", source[i:end]))
        i = end

    def _normalize_text_block(value: str) -> str:
        # Convert \[...\] and \(...\)
        def _wrap_block(m: re.Match[str]) -> str:
            inner = m.group(1).strip()
            return f"\n\n$$\n{inner}\n$$\n\n"

        def _wrap_inline(m: re.Match[str]) -> str:
            inner = m.group(1).strip()
            return f"${inner}$"

        v = _DISPLAY_LATEX.sub(_wrap_block, value)
        v = _INLINE_LATEX.sub(_wrap_inline, v)

        # Convert environments to display blocks
        v = _ENV_BEGIN.sub(lambda m: f"\n\n$$\n{m.group(0)}\n$$\n\n", v)

        # Normalize existing $$ blocks to have padding lines
        v = re.sub(r"\$\$\s*([\s\S]*?)\s*\$\$", lambda m: f"\n\n$$\n{m.group(1).strip()}\n$$\n\n", v)

        # Balance inline dollars and escape stray currency-like dollars
        out: list[str] = []
        open_inline = False
        k = 0
        while k < len(v):
            ch = v[k]
            if ch == '$':
                if k + 1 < len(v) and v[k + 1] == '$':
                    out.append('$$'); k += 2; continue
                if k > 0 and v[k - 1] == '\\':
                    out.append('$'); k += 1; continue
                # Currency like $123 with no closing later: keep literal unless paired later
                open_inline = not open_inline
                out.append('$'); k += 1; continue
            out.append(ch); k += 1
        if open_inline:
            tmp = ''.join(out)
            v = re.sub(r"\$(?!.*\$)", r"\\$", tmp)
        else:
            v = ''.join(out)

        # Collapse extra blank lines
        v = re.sub(r"\n{3,}", "\n\n", v)
        return v

    normalized_segments: list[str] = []
    for kind, content in parts:
        if kind == "text":
            normalized_segments.append(_normalize_text_block(content))
        else:
            normalized_segments.append(content)
    result = ''.join(normalized_segments).strip()
    return result


def create_success_response(data, message="Success"):
    return jsonify({
        "success": True,
        "message": message,
        "data": data,
        "timestamp": datetime.now(timezone.utc).isoformat()
    })


def create_error_response(message, status_code=400):
    return jsonify({
        "success": False,
        "error": message,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }), status_code


def get_openrouter_api_key() -> str | None:
    """
    Get OpenRouter API key for AI requests.
    Prefers X-OpenRouter-API-Key header (user-provided), falls back to OPENROUTER_API_KEY env.
    Returns None if neither is set.
    """
    key = (request.headers.get("X-OpenRouter-API-Key") or "").strip()
    if key:
        return key
    return (os.environ.get("OPENROUTER_API_KEY") or "").strip() or None


def get_user_id() -> str:
    """
    Get or create user ID with a persistence-oriented fallback chain:
    1) Cookie: persistent across requests (preferred)
    2) X-User-ID header: for clients that store the id locally
    3) user_id query param: debugging / manual override
    4) Flask session: survives within a browser session even if cookie storage is blocked
    5) Last resort: generate a UUID (should be rare if (1) or (2) works)
    """
    user_id = (request.cookies.get("user_id") or "").strip()
    if not user_id:
        user_id = (request.headers.get("X-User-ID") or "").strip()
    if not user_id:
        user_id = (request.args.get("user_id") or "").strip()

    if not user_id or user_id == "anonymous":
        try:
            from flask import session  # type: ignore

            sess_id = str(session.get("user_id") or "").strip()
            if sess_id and sess_id != "anonymous":
                user_id = sess_id
            else:
                user_id = str(uuid.uuid4())
                session["user_id"] = user_id
        except Exception:
            user_id = str(uuid.uuid4())

    return user_id


# ---- Date/Time helpers ----
_DATE_PATTERNS = [
    r"\bwhat(?:'s| is) the date\b",
    r"\btoday(?:'s)? date\b",
    r"\bcurrent date\b",
]
_TIME_PATTERNS = [
    r"\bwhat(?:'s| is) the time\b",
    r"\bcurrent time\b",
    r"\btime now\b",
    r"\btime right now\b",
]
_DAY_PATTERNS = [
    r"\bwhat day is it\b",
    r"\bwhich day is it\b",
    r"\bday of week\b",
    r"\bweekday\b",
]


def _classify_datetime_intent(text: str) -> dict | None:
    try:
        t = (text or "").strip().lower()
        if not t:
            return None
        # Quick filters to avoid false positives on generic words
        has_date = any(re.search(p, t) for p in _DATE_PATTERNS) or ("date" in t and ("today" in t or "now" in t or "current" in t))
        has_time = any(re.search(p, t) for p in _TIME_PATTERNS) or ("time" in t and ("now" in t or "current" in t))
        has_day = any(re.search(p, t) for p in _DAY_PATTERNS)
        # Single-word queries like "date?" or "time?"
        if not (has_date or has_time or has_day):
            naked = t.replace("?", "").strip()
            if naked in {"date", "time", "today", "now", "day"}:
                has_date = has_date or (naked in {"date", "today"})
                has_time = has_time or (naked in {"time", "now"})
                has_day = has_day or (naked == "day")
        if has_date or has_time or has_day:
            return {"want_date": bool(has_date), "want_time": bool(has_time), "want_day": bool(has_day)}
        return None
    except Exception:
        return None


def _format_datetime_message(intent: dict | None = None) -> str:
    try:
        # Local time (server) and UTC for reference
        now_local = datetime.now()
        now_utc = datetime.now(timezone.utc)
        weekday = now_local.strftime("%A")
        date_str = now_local.strftime("%B %d, %Y")
        time_24 = now_local.strftime("%H:%M")
        time_utc = now_utc.strftime("%H:%M")
        if not intent:
            intent = {"want_date": True, "want_time": True, "want_day": True}
        parts: list[str] = []
        if intent.get("want_day") and intent.get("want_date"):
            parts.append(f"Today is {weekday}, {date_str}.")
        elif intent.get("want_day"):
            parts.append(f"Today is {weekday}.")
        elif intent.get("want_date"):
            parts.append(f"Today's date is {date_str}.")
        if intent.get("want_time"):
            parts.append(f"Current time: {time_24} (local), {time_utc} UTC.")
        return " ".join(parts) if parts else f"Today is {weekday}, {date_str}. Current time: {time_24} (local), {time_utc} UTC."
    except Exception:
        # Fallback minimal
        return datetime.now().strftime("%Y-%m-%d %H:%M")


def maybe_build_datetime_response(text: str) -> str | None:
    """Return a local date/time answer if the text asks for date or time; else None."""
    intent = _classify_datetime_intent(text)
    if intent:
        return _format_datetime_message(intent)
    return None
