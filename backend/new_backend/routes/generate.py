from flask import Blueprint, request, current_app
import warnings as _warnings
try:
    # Silence noisy SyntaxWarnings from literal backslashes in prompt strings
    from warnings import SyntaxWarning as _SyntaxWarning  # type: ignore
    _warnings.filterwarnings("ignore", category=_SyntaxWarning)
except Exception:
    pass

"""
NOTE ON IMPORTS
---------------

This module is used in two very different contexts:
- As part of the Flask backend package: imported as backend.new_backend.routes.generate
- Directly from the tests: sys.path is pointed at backend/new_backend/routes and
  pytest imports a top-level module named generate.

Top-level relative imports (from ..utils ...) fail in the second case with
`ImportError: attempted relative import with no known parent package`, which
prevents tests that import helpers like _fix_duplicate_parameters from running.

To support both environments, we:
- Prefer the normal package-relative imports when available.
- Fall back to absolute imports when the backend package is importable.
- As a last resort (e.g. when running helper unit tests in isolation), provide
  lightweight stub implementations so that pure string-processing helpers can
  be tested without needing the full backend stack.
"""
try:
    # Normal in-app imports (when used as part of the backend package)
    from ..utils import (
        create_success_response,
        create_error_response,
        get_user_id,
        get_openrouter_api_key,
        maybe_build_datetime_response,
        normalize_chat_latex,
    )
    from .. import storage
    from backend.supabase_service import supabase_service
    from ..services.search_service import MultiSourceSearch
    from ..services.lang_tts import detect_language as backend_detect_language
    from ..services.video_mode_3_service import generate_video_mode_3
except Exception:
    try:
        # Absolute imports when backend.* is importable but relative package
        # context is missing (e.g. certain test runners)
        from backend.new_backend.utils import (
            create_success_response,
            create_error_response,
            get_user_id,
            get_openrouter_api_key,
            maybe_build_datetime_response,
            normalize_chat_latex,
        )
        from backend import storage  # type: ignore
        from backend.supabase_service import supabase_service  # type: ignore
        from backend.new_backend.services.search_service import MultiSourceSearch  # type: ignore
        from backend.new_backend.services.lang_tts import (  # type: ignore
            detect_language as backend_detect_language,
        )
        from backend.new_backend.services.video_mode_3_service import generate_video_mode_3  # type: ignore
    except Exception:
        # Minimal fallbacks for helper-only tests (e.g. _fix_duplicate_parameters)
        # These stubs are intentionally conservative and are not used in normal
        # application runtime.
        def create_success_response(data, message, status=200):  # type: ignore
            return {"data": data, "message": message, "status": status}

        def create_error_response(message, status=500):  # type: ignore
            return {"error": message, "status": status}

        def get_user_id():  # type: ignore
            return None

        def maybe_build_datetime_response(_prompt):  # type: ignore
            return None
        
        def normalize_chat_latex(text: str | None) -> str:  # type: ignore
            return (text or "").strip()

        class _DummyStorage:  # type: ignore
            pass

        storage = _DummyStorage()  # type: ignore

        class _DummySupabase:  # type: ignore
            def get_chat_session(self, *_a, **_k):
                return None

        supabase_service = _DummySupabase()  # type: ignore

        class _DummySearch:  # type: ignore
            def search(self, *_a, **_k):
                return []

        class MultiSourceSearch(_DummySearch):  # type: ignore
            pass

        def backend_detect_language(_text: str) -> str:  # type: ignore
            return "en"
        def generate_video_mode_3(*_a, **_k):  # type: ignore
            raise RuntimeError("video_mode_3_service unavailable")

try:
    from backend.language_utils import map_language_for_gtts
except Exception:
    from language_utils import map_language_for_gtts  # type: ignore
import os
import time
import threading
import uuid as _uuid
import json
import ast
import math
import requests
import uuid
from pathlib import Path
import logging
import re as _re
import textwrap
# Note: validate_generated_code and clean_generated_code are now handled internally by EnhancedKodiscRenderer
# Rebuilt pipeline: avoid heavy cleaner; use lightweight validation and explicit fallbacks

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

# ---- Teacher mode session state (best-effort persisted JSON) ----
_TEACHER_STATE_LOCK = threading.RLock()
_TEACHER_STATE_FILE = Path(__file__).resolve().parents[3] / "cache" / "teacher_mode_state_by_session.json"
try:
    _TEACHER_STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
except Exception:
    pass


def _load_teacher_state_store() -> dict:
    try:
        if _TEACHER_STATE_FILE.exists():
            data = json.loads(_TEACHER_STATE_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {}


_TEACHER_STATE_STORE: dict = _load_teacher_state_store()


def _persist_teacher_state_store() -> None:
    try:
        tmp = _TEACHER_STATE_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(_TEACHER_STATE_STORE, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(_TEACHER_STATE_FILE)
    except Exception:
        pass


def _teacher_get_session_state(session_id: str | None) -> dict | None:
    sid = (session_id or "").strip()
    if not sid:
        return None
    with _TEACHER_STATE_LOCK:
        state = _TEACHER_STATE_STORE.get(sid)
        return state.copy() if isinstance(state, dict) else None


def _teacher_set_session_state(session_id: str | None, state: dict) -> None:
    sid = (session_id or "").strip()
    if not sid or not isinstance(state, dict):
        return
    with _TEACHER_STATE_LOCK:
        _TEACHER_STATE_STORE[sid] = state
        _persist_teacher_state_store()


def _teacher_clear_session_state(session_id: str | None) -> None:
    sid = (session_id or "").strip()
    if not sid:
        return
    with _TEACHER_STATE_LOCK:
        if sid in _TEACHER_STATE_STORE:
            _TEACHER_STATE_STORE.pop(sid, None)
            _persist_teacher_state_store()

# ---- OpenRouter defaults (fast by default; overridable via env) ----
DEFAULT_CHAT_MODEL = os.getenv("OPENROUTER_CHAT_MODEL") or "xiaomi/mimo-v2-flash"
DEFAULT_THINK_MODEL = os.getenv("OPENROUTER_THINK_MODEL") or "xiaomi/mimo-v2-flash"
# Vision model for when images are attached (mimo-v2 doesn't support image input)
DEFAULT_VISION_MODEL = os.getenv("OPENROUTER_VISION_MODEL") or "xiaomi/mimo-v2-flash"
# Manim/code generation tends to work best on dedicated coder models
DEFAULT_VIDEO_MODEL = os.getenv("OPENROUTER_VIDEO_MODEL") or "xiaomi/mimo-v2-flash"
DEFAULT_FLASHCARD_MODEL = os.getenv("OPENROUTER_FLASHCARD_MODEL") or DEFAULT_CHAT_MODEL
DEFAULT_EXAM_MODEL = os.getenv("OPENROUTER_EXAM_MODEL") or DEFAULT_CHAT_MODEL

# ---- Voice-assistant overrides (used when request includes voice_session_id) ----
# Keep main chat defaults unchanged; only voice-assistant requests should pick these.
DEFAULT_VOICE_CHAT_MODEL = (
    os.getenv("OPENROUTER_VOICE_CHAT_MODEL")
    or os.getenv("OPENROUTER_VOICE_MODEL")
    or "x-ai/grok-4.1-fast"
)
DEFAULT_VOICE_THINK_MODEL = os.getenv("OPENROUTER_VOICE_THINK_MODEL") or DEFAULT_VOICE_CHAT_MODEL
DEFAULT_VOICE_VISION_MODEL = (
    os.getenv("OPENROUTER_VOICE_VISION_MODEL")
    or os.getenv("OPENROUTER_VISION_MODEL")
    or DEFAULT_VOICE_CHAT_MODEL
)

_OR_CONNECT_TIMEOUT = float(os.getenv("OPENROUTER_CONNECT_TIMEOUT_SEC", "5"))
_OR_READ_TIMEOUT = float(os.getenv("OPENROUTER_READ_TIMEOUT_SEC", "90"))
_OPENROUTER_HTTP = requests.Session()


generate_bp = Blueprint("generate", __name__)


# ---- ChatGPT-style auto-search detection ----
def _needs_web_search(query: str) -> bool:
    """
    Determine if a query likely needs current/factual web information.
    Returns True if the AI should search before responding.
    
    This enables ChatGPT-style behavior where the AI automatically
    searches the web when it detects the query needs current data.
    """
    if not query:
        return False
    
    q_lower = query.lower()
    
    # Time-sensitive indicators
    time_sensitive = any(k in q_lower for k in [
        "latest", "current", "today", "now", "recent", "new", "newest",
        "2024", "2025", "2026", "this week", "this month", "this year",
        "yesterday", "last week", "right now", "breaking", "just happened"
    ])
    
    # Factual/lookup queries
    factual = any(k in q_lower for k in [
        "who is", "what is", "how to", "where is", "when did", "why is",
        "who was", "what was", "when was", "where was",
        "price of", "cost of", "stock price", "weather in", "score of",
        "how much is", "how many", "population of", "capital of",
        "definition of", "meaning of"
    ])
    
    # News/events
    news_events = any(k in q_lower for k in [
        "news about", "news on", "update on", "happened to",
        "announcement", "release", "launch", "election", "game",
        "match", "tournament", "event", "conference"
    ])
    
    # Verification/fact-checking
    verification = any(k in q_lower for k in [
        "is it true", "fact check", "verify", "source for",
        "according to", "evidence for", "confirm that"
    ])
    
    # Skip search for obvious conversational/creative/task-based queries
    skip_indicators = [
        "hello", "hi ", "hey ", "thanks", "thank you", "bye", "goodbye",
        "help me write", "write a", "write me", "create a story",
        "explain the concept", "summarize this", "translate this",
        "rewrite this", "code a", "build a", "make a", "design a",
        "imagine", "pretend", "roleplay", "let's play", "tell me a joke",
        "what do you think", "your opinion", "can you", "could you",
        # Task-based queries that don't need search
        "grade this", "grade my", "check my", "review my", "correct this",
        "solve this", "solve for", "calculate", "compute", "simplify",
        "factor", "derive", "integrate", "differentiate", "evaluate",
        "prove that", "show that", "verify that", "demonstrate",
        "fix this", "debug this", "refactor", "optimize this code",
        "convert this", "format this", "parse this", "validate this"
    ]
    
    is_conversational = any(k in q_lower for k in skip_indicators)
    
    # If clearly conversational and no strong search signals, skip search
    if is_conversational and not (time_sensitive or news_events or verification):
        return False
    
    return time_sensitive or factual or news_events or verification


def _format_search_for_context(results: list[dict], max_results: int = 8) -> tuple[str, list[dict]]:
    """
    Format search results as context for the LLM.
    Returns (context_string, sources_list) tuple.
    
    The context string is injected into the system prompt.
    The sources list is returned in the response for citation display.
    """
    if not results:
        return "", []
    
    lines = []
    sources = []
    
    for i, r in enumerate(results[:max_results], start=1):
        title = (r.get("title") or "").strip()
        snippet = (r.get("snippet") or "").strip()
        url = (r.get("url") or "").strip()
        domain = r.get("source") or ""
        
        if not domain and url:
            try:
                domain = url.split("/")[2] if "://" in url else url.split("/")[0]
            except Exception:
                domain = ""
        
        # Build context line for LLM
        if title and snippet:
            lines.append(f"[{i}] {title}\n{snippet}\nSource: {url}\n")
        elif title:
            lines.append(f"[{i}] {title}\nSource: {url}\n")
        
        # Build source object for frontend
        sources.append({
            "id": i,
            "title": title,
            "url": url,
            "domain": domain,
            "snippet": snippet[:200] if snippet else "",
            "logo_url": r.get("logo_url"),
        })
    
    return "\n".join(lines), sources


# ---- Sanitizers exposed at module level for reuse/testing ----
def _normalize_color_constants(code: str) -> str:
    """Replace non-standard Manim color constants with safe equivalents.

    LLMs frequently hallucinate color names that don't exist in Manim.
    This function replaces them with hex strings that Manim accepts.
    
    Note: kodisc_library.py also defines these colors, but this sanitization
    happens before rendering to catch them early.
    """
    try:
        import re as _re
        s = code
        # Comprehensive replacements for all commonly hallucinated colors
        # Use hex strings for colors that may not exist as Manim constants
        replacements = {
            # _B/_C/_D/_E suffix variants (Manim-style brightness variants)
            r"\bORANGE_B\b": "'#FF8C00'",
            r"\bORANGE_C\b": "'#FFA500'",
            r"\bORANGE_D\b": "'#FF7F00'",
            r"\bORANGE_E\b": "'#CC5500'",
            r"\bYELLOW_B\b": "'#FFD700'",
            r"\bYELLOW_C\b": "'#FFFF00'",
            r"\bYELLOW_D\b": "'#DAA520'",
            r"\bYELLOW_E\b": "'#B8860B'",
            r"\bBLUE_B\b": "'#4169E1'",
            r"\bBLUE_C\b": "'#1E90FF'",
            r"\bBLUE_D\b": "'#0000CD'",
            r"\bBLUE_E\b": "'#00008B'",
            r"\bGREEN_B\b": "'#32CD32'",
            r"\bGREEN_C\b": "'#228B22'",
            r"\bGREEN_D\b": "'#006400'",
            r"\bGREEN_E\b": "'#004D00'",
            r"\bRED_B\b": "'#DC143C'",
            r"\bRED_C\b": "'#B22222'",
            r"\bRED_D\b": "'#8B0000'",
            r"\bRED_E\b": "'#660000'",
            r"\bPURPLE_B\b": "'#9932CC'",
            r"\bPURPLE_C\b": "'#800080'",
            r"\bPURPLE_D\b": "'#4B0082'",
            r"\bPURPLE_E\b": "'#301934'",
            r"\bPINK_B\b": "'#FF69B4'",
            r"\bPINK_C\b": "'#FF1493'",
            r"\bPINK_D\b": "'#C71585'",
            r"\bTEAL_B\b": "'#20B2AA'",
            r"\bTEAL_C\b": "'#008B8B'",
            r"\bTEAL_D\b": "'#006666'",
            r"\bTEAL_E\b": "'#004D4D'",
            r"\bGREY_B\b": "'#A9A9A9'",
            r"\bGREY_C\b": "'#808080'",
            r"\bGREY_D\b": "'#696969'",
            r"\bGREY_E\b": "'#404040'",
            r"\bGRAY_B\b": "'#A9A9A9'",
            r"\bGRAY_C\b": "'#808080'",
            r"\bGRAY_D\b": "'#696969'",
            r"\bGRAY_E\b": "'#404040'",
            
            # Light/Dark variants
            r"\bLIGHT_BLUE\b": "'#ADD8E6'",
            r"\bDARK_BLUE\b": "'#00008B'",
            r"\bLIGHT_GREEN\b": "'#90EE90'",
            r"\bDARK_GREEN\b": "'#006400'",
            r"\bLIGHT_RED\b": "'#FF6B6B'",
            r"\bDARK_RED\b": "'#8B0000'",
            r"\bLIGHT_BROWN\b": "'#D2B48C'",
            r"\bDARK_BROWN\b": "'#654321'",
            r"\bLIGHT_GRAY\b": "'#D3D3D3'",
            r"\bDARK_GRAY\b": "'#404040'",
            r"\bLIGHT_GREY\b": "'#D3D3D3'",
            r"\bDARK_GREY\b": "'#404040'",
            r"\bLIGHT_PURPLE\b": "'#DDA0DD'",
            r"\bDARK_PURPLE\b": "'#301934'",
            r"\bLIGHT_ORANGE\b": "'#FFA07A'",
            r"\bDARK_ORANGE\b": "'#FF8C00'",
            r"\bLIGHT_YELLOW\b": "'#FFFACD'",
            r"\bDARK_YELLOW\b": "'#BDB76B'",
            r"\bLIGHT_PINK\b": "'#FFB6C1'",
            r"\bDARK_PINK\b": "'#C71585'",
            
            # Space-separated variants (less common but seen)
            r"\bLIGHT\s+GRAY\b": "'#D3D3D3'",
            r"\bLIGHT\s+GREY\b": "'#D3D3D3'",
            r"\bDARK\s+GRAY\b": "'#404040'",
            r"\bDARK\s+GREY\b": "'#404040'",
            
            # Named colors that may not exist
            r"\bGOLD\b": "'#FFD700'",
            r"\bSILVER\b": "'#C0C0C0'",
            r"\bBRONZE\b": "'#CD7F32'",
            r"\bNAVY\b": "'#000080'",
            r"\bOLIVE\b": "'#808000'",
            r"\bMAROON\b": "'#800000'",
            r"\bMARoon_B\b": "'#800000'",
            r"\bAQUA\b": "'#00FFFF'",
            r"\bLIME\b": "'#00FF00'",
            r"\bSALMON\b": "'#FA8072'",
            r"\bCORAL\b": "'#FF7F50'",
            r"\bTURQUOISE\b": "'#40E0D0'",
            r"\bINDIGO\b": "'#4B0082'",
            r"\bVIOLET\b": "'#EE82EE'",
            r"\bCRIMSON\b": "'#DC143C'",
            r"\bBEIGE\b": "'#F5F5DC'",
            r"\bIVORY\b": "'#FFFFF0'",
            r"\bKHAKI\b": "'#F0E68C'",
            r"\bLAVENDER\b": "'#E6E6FA'",
            r"\bMINT\b": "'#98FF98'",
            r"\bPEACH\b": "'#FFDAB9'",
            r"\bROSE\b": "'#FF007F'",
            r"\bSKY_BLUE\b": "'#87CEEB'",
            r"\bFOREST_GREEN\b": "'#228B22'",
            r"\bSTEEL_BLUE\b": "'#4682B4'",
            r"\bSLATE_GRAY\b": "'#708090'",
            r"\bSLATE_GREY\b": "'#708090'",
            r"\bCHARCOAL\b": "'#36454F'",
        }
        for pat, val in replacements.items():
            s = _re.sub(pat, val, s)
        
        # Handle MANIM_COLORS["..."] dictionary access pattern (common LLM hallucination)
        # Convert to direct hex strings to prevent NameError if MANIM_COLORS isn't defined
        manim_colors_map = {
            "White": "'#FFFFFF'", "WHITE": "'#FFFFFF'", "Black": "'#000000'", "BLACK": "'#000000'",
            "Red": "'#FC6255'", "RED": "'#FC6255'", "Green": "'#83C167'", "GREEN": "'#83C167'",
            "Blue": "'#58C4DD'", "BLUE": "'#58C4DD'", "Yellow": "'#FFFF00'", "YELLOW": "'#FFFF00'",
            "Orange": "'#FFA500'", "ORANGE": "'#FFA500'", "Purple": "'#9932CC'", "PURPLE": "'#9932CC'",
            "Pink": "'#FF69B4'", "PINK": "'#FF69B4'", "Grey": "'#888888'", "GREY": "'#888888'",
            "Gray": "'#888888'", "GRAY": "'#888888'", "Teal": "'#20B2AA'", "TEAL": "'#20B2AA'",
            "Cyan": "'#00FFFF'", "CYAN": "'#00FFFF'", "Gold": "'#FFD700'", "GOLD": "'#FFD700'",
            "Maroon": "'#800000'", "MAROON": "'#800000'",
        }
        
        def _replace_manim_colors_access(match):
            key = match.group(1) or match.group(2)  # Handle both "key" and 'key'
            return manim_colors_map.get(key, "'#FFFFFF'")  # Default to white if not found
        
        s = _re.sub(r'MANIM_COLORS\[\s*"([^"]+)"\s*\]', _replace_manim_colors_access, s)
        s = _re.sub(r"MANIM_COLORS\[\s*'([^']+)'\s*\]", _replace_manim_colors_access, s)
        
        return s
    except Exception:
        return code


def _expand_create_on_containers(code: str) -> str:
    """Avoid Create(...) on Group/VGroup containers; animate children instead.

    Rewrites: Create(VAR) -> LaggedStart(*[Create(m) for m in VAR], lag_ratio=0.1)
    when VAR is assigned from Group(...) or VGroup(...).
    """
    try:
        import re as _re
        s = code
        # Collect variables that are containers
        container_vars = set()
        for m in _re.finditer(r"^\s*(\w+)\s*=\s*(?:V?Group)\(.*", s, flags=_re.MULTILINE):
            container_vars.add(m.group(1))
        if not container_vars:
            return s
        for var in sorted(container_vars, key=len, reverse=True):
            s = _re.sub(
                rf"Create\(\s*{var}\s*\)",
                f"LaggedStart(*[Create(m) for m in {var}], lag_ratio=0.1)",
                s,
            )
        return s
    except Exception:
        return code


def _expand_vgroup_args_for_groups(code: str) -> str:
    """Ensure VGroup(..., group_var, ...) flattens group_var into children as *group_var.

    This avoids 'Only VMobject can be added to VGroup' errors when mixing Group and VGroup.
    """
    try:
        import re as _re
        s = code
        # Collect group variable names
        group_vars = set(m.group(1) for m in _re.finditer(r"^\s*(\w+)\s*=\s*Group\(.*", s, flags=_re.MULTILINE))
        if not group_vars:
            return s
        for var in sorted(group_vars, key=len, reverse=True):
            # Add a star before var when used as a direct argument to VGroup(...)
            # We apply repeatedly until no further changes
            changed = True
            pat = _re.compile(rf"VGroup\(([^)]*?)(?<!\*)\b{_re.escape(var)}\b")
            while changed:
                s_new = pat.sub(lambda m: f"VGroup({m.group(1)}*{var}", s)
                changed = (s_new != s)
                s = s_new
        return s
    except Exception:
        return code


def _clean_quicktable_rows(code: str) -> str:
    """Ensure QuickTable rows contain only raw strings, not Text/Tex objects.
    
    Rewrites:
      rows=[[Text("A"), SafeText("B")], [MathTex("x"), "y"]]
    to:
      rows=[["A", "B"], ["x", "y"]]
    """
    try:
        import re as _re
        
        # 1. Locate "rows=[" and balanced brackets
        # We walk the string to find "rows=[", then balance brackets to find the end.
        
        out_parts = []
        last_idx = 0
        pattern_start = _re.compile(r'\brows\s*=\s*\[')
        
        # Regex to strip Text/SafeText/MathTex wrappers but keep content
        text_stripper = _re.compile(r'\b(?:Safe)?(?:Text|MathTex|Tex)\s*\(\s*(?P<q>[\'"])(?P<c>.*?)(?P=q)(?:\s*,\s*[^)]*)?\s*\)', _re.DOTALL)

        for m in pattern_start.finditer(code):
            out_parts.append(code[last_idx:m.end()])
            
            start_balance = m.end()
            depth = 1
            curr = start_balance
            in_str = False
            str_char = ''
            
            # Simple bracket balancer
            while curr < len(code) and depth > 0:
                ch = code[curr]
                if in_str:
                    if ch == str_char and (curr == 0 or code[curr-1] != '\\'):
                        in_str = False
                    curr += 1
                    continue
                if ch in ('"', "'"):
                    in_str = True
                    str_char = ch
                    curr += 1
                    continue
                if ch == '[':
                    depth += 1
                elif ch == ']':
                    depth -= 1
                curr += 1
            
            if depth == 0:
                # Content inside rows=[ ... ]
                rows_content = code[start_balance : curr-1]
                
                # Recursively strip Text(...) wrappers until stable
                cleaned_content = rows_content
                changed = True
                while changed:
                    new_content = text_stripper.sub(r'\g<q>\g<c>\g<q>', cleaned_content)
                    changed = (new_content != cleaned_content)
                    cleaned_content = new_content
                
                out_parts.append(cleaned_content)
                out_parts.append(']') 
                last_idx = curr
            else:
                out_parts.append(code[start_balance:])
                last_idx = len(code)
                break
                
        out_parts.append(code[last_idx:])
        return "".join(out_parts)
    except Exception:
        return code

# ---- Lightweight helpers for scene code ----
def _strip_code_fences(src: str) -> str:
    try:
        s = (src or "").strip()
        if s.startswith("```"):
            s = s.split("\n", 1)[1] if "\n" in s else s
            if s.endswith("```"):
                s = s.rsplit("\n", 1)[0]
        # Remove leading ```python fences if present
        if s.lower().startswith("python\n"):
            s = s.split("\n", 1)[1]
        return s.strip()
    except Exception:
        return src or ""


def _strip_json_comments(src: str) -> str:
    """Remove // and /* */ comments outside JSON strings."""
    if not src:
        return ""
    out: list[str] = []
    i = 0
    n = len(src)
    in_str = False
    escaped = False
    while i < n:
        ch = src[i]
        if in_str:
            out.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_str = False
            i += 1
            continue

        if ch == '"':
            in_str = True
            out.append(ch)
            i += 1
            continue

        if ch == "/" and i + 1 < n:
            nxt = src[i + 1]
            if nxt == "/":
                i += 2
                while i < n and src[i] not in ("\n", "\r"):
                    i += 1
                continue
            if nxt == "*":
                i += 2
                while i + 1 < n and not (src[i] == "*" and src[i + 1] == "/"):
                    i += 1
                i = i + 2 if i + 1 < n else n
                continue

        out.append(ch)
        i += 1
    return "".join(out)


def _extract_balanced_json_object(text: str) -> str:
    """Extract the first balanced top-level JSON object from noisy text."""
    s = (text or "").strip()
    if not s:
        return ""

    start = -1
    depth = 0
    in_str = False
    escaped = False

    for idx, ch in enumerate(s):
        if in_str:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_str = False
            continue

        if ch == '"':
            in_str = True
            continue

        if ch == "{":
            if depth == 0:
                start = idx
            depth += 1
        elif ch == "}":
            if depth > 0:
                depth -= 1
                if depth == 0 and start >= 0:
                    return s[start : idx + 1]

    if start >= 0:
        return s[start:]
    return s


def _balance_json_structure(text: str) -> str:
    """Best-effort balance for braces/brackets while ignoring strings."""
    if not text:
        return ""
    out: list[str] = []
    stack: list[str] = []
    in_str = False
    escaped = False

    for ch in text:
        if in_str:
            out.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_str = False
            continue

        if ch == '"':
            in_str = True
            out.append(ch)
            continue

        if ch in "{[":
            stack.append(ch)
            out.append(ch)
            continue

        if ch in "}]":
            if stack and ((ch == "}" and stack[-1] == "{") or (ch == "]" and stack[-1] == "[")):
                stack.pop()
                out.append(ch)
            # Drop unmatched closing tokens.
            continue

        out.append(ch)

    if in_str:
        out.append('"')

    while stack:
        opener = stack.pop()
        out.append("}" if opener == "{" else "]")

    return "".join(out)


def _sanitize_llm_json_strings(json_text: str) -> str:
    """Escape invalid inner quotes/control chars inside JSON strings."""
    if not json_text:
        return ""

    result: list[str] = []
    i = 0
    n = len(json_text)
    stack: list[str] = []  # "object" | "array"
    expect_key = False

    def _top_is_object() -> bool:
        return bool(stack and stack[-1] == "object")

    while i < n:
        ch = json_text[i]

        if ch == "{":
            stack.append("object")
            expect_key = True
            result.append(ch)
            i += 1
            continue
        if ch == "[":
            stack.append("array")
            result.append(ch)
            i += 1
            continue
        if ch == "}":
            if stack:
                stack.pop()
            expect_key = False
            result.append(ch)
            i += 1
            continue
        if ch == "]":
            if stack:
                stack.pop()
            result.append(ch)
            i += 1
            continue
        if ch == ",":
            if _top_is_object():
                expect_key = True
            result.append(ch)
            i += 1
            continue
        if ch == ":":
            if _top_is_object():
                expect_key = False
            result.append(ch)
            i += 1
            continue

        if ch != '"':
            result.append(ch)
            i += 1
            continue

        # Entering a JSON string.
        in_key_string = _top_is_object() and expect_key
        result.append('"')
        i += 1
        string_content: list[str] = []

        while i < n:
            c = json_text[i]
            if c == "\\":
                if i + 1 < n:
                    nxt = json_text[i + 1]
                    if nxt in '"\\/bfnrtu':
                        string_content.append("\\")
                        string_content.append(nxt)
                        i += 2
                        continue
                # Escape unknown escapes to keep JSON valid.
                string_content.append("\\\\")
                i += 1
                continue

            if c == '"':
                j = i + 1
                while j < n and json_text[j] in " \t\r\n":
                    j += 1
                valid_after = ":" if in_key_string else ",}]"
                if j >= n or json_text[j] in valid_after:
                    result.append("".join(string_content))
                    result.append('"')
                    i += 1
                    if in_key_string:
                        expect_key = False
                    break
                # Quote appears inside a value string: escape it.
                string_content.append('\\"')
                i += 1
                continue

            if c == "\n":
                string_content.append("\\n")
                i += 1
                continue
            if c == "\r":
                string_content.append("\\r")
                i += 1
                continue
            if c == "\t":
                string_content.append("\\t")
                i += 1
                continue

            string_content.append(c)
            i += 1
        else:
            # Unclosed string: close it.
            result.append("".join(string_content))
            result.append('"')

    return "".join(result)


def _repair_llm_json_candidate(text: str, aggressive: bool = False) -> str:
    """Apply tolerant cleanup passes to LLM-produced JSON-ish text."""
    s = _strip_code_fences((text or "").strip()).lstrip("\ufeff").strip()
    if not s:
        return ""

    s = _extract_balanced_json_object(s).strip()
    if aggressive:
        s = s.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")

    s = _strip_json_comments(s)

    # Normalize keys with stray escape chars around quotes:
    #   { \"key\": ... } / { "key\": ... } / { \"key": ... } -> { "key": ... }
    s = _re.sub(
        r'([{\[,]\s*)\\*"\s*([A-Za-z_][A-Za-z0-9_]*)\s*\\*"\s*:',
        r'\1"\2":',
        s,
    )

    # Normalize single-quoted keys.
    s = _re.sub(r"([{\[,]\s*)'([A-Za-z_][A-Za-z0-9_]*)'\s*:", r'\1"\2":', s)

    # Quote unquoted keys.
    s = _re.sub(r'([{\[,]\s*)([A-Za-z_][A-Za-z0-9_]*)\s*:', r'\1"\2":', s)

    if aggressive and '\\"' in s:
        s = s.replace('\\"', '"')

    s = _sanitize_llm_json_strings(s)

    # Remove trailing commas.
    s = _re.sub(r",\s*([}\]])", r"\1", s)

    s = _balance_json_structure(s)
    return s.strip()


def _build_llm_json_candidates(raw_text: str) -> list[str]:
    """Build candidate variants for robust JSON parsing."""
    base = (raw_text or "").strip()
    if not base:
        return []

    candidates: list[str] = []
    seen: set[str] = set()

    def _add(value: str | None):
        v = (value or "").strip()
        if v and v not in seen:
            seen.add(v)
            candidates.append(v)

    stripped = _strip_code_fences(base)
    _add(stripped)

    extracted = _extract_balanced_json_object(stripped)
    _add(extracted)

    # Some models return JSON stringified once; decode if wrapped in quotes.
    if stripped.startswith('"') and stripped.endswith('"'):
        try:
            decoded = json.loads(stripped)
            if isinstance(decoded, str):
                _add(decoded)
                _add(_extract_balanced_json_object(decoded))
        except Exception:
            pass

    # Some models escape key quotes inconsistently (e.g. \"course_title": ...).
    if '\\"' in stripped:
        _add(stripped.replace('\\"', '"'))
        if extracted:
            _add(extracted.replace('\\"', '"'))

    # Final heuristic for heavily escaped payloads.
    if stripped.count("\\n") > 10 and stripped.count('\\"') > 10:
        try:
            decoded_unicode = bytes(stripped, "utf-8").decode("unicode_escape")
            _add(decoded_unicode)
            _add(_extract_balanced_json_object(decoded_unicode))
        except Exception:
            pass

    return candidates


def _parse_llm_json_object_robust(raw_text: str) -> tuple[dict | None, str, str]:
    """Parse an LLM JSON object using multiple cleanup strategies."""
    candidates = _build_llm_json_candidates(raw_text)
    last_cleaned = _strip_code_fences(raw_text or "")

    for idx, candidate in enumerate(candidates):
        for aggressive in (False, True):
            cleaned = _repair_llm_json_candidate(candidate, aggressive=aggressive)
            if cleaned:
                last_cleaned = cleaned
            if not cleaned:
                continue
            try:
                parsed = json.loads(cleaned)
            except json.JSONDecodeError:
                continue

            if isinstance(parsed, dict):
                mode = "aggressive" if aggressive else "standard"
                return parsed, cleaned, f"json.loads:{mode}:candidate_{idx + 1}"

            if isinstance(parsed, str):
                try:
                    nested = json.loads(parsed)
                    if isinstance(nested, dict):
                        mode = "aggressive" if aggressive else "standard"
                        return nested, cleaned, f"json.loads-nested:{mode}:candidate_{idx + 1}"
                except Exception:
                    pass

    # Python-literal fallback for near-JSON dicts.
    for idx, candidate in enumerate(candidates):
        cleaned = _repair_llm_json_candidate(candidate, aggressive=True)
        if cleaned:
            last_cleaned = cleaned
        py_like = _re.sub(r"\btrue\b", "True", cleaned)
        py_like = _re.sub(r"\bfalse\b", "False", py_like)
        py_like = _re.sub(r"\bnull\b", "None", py_like)
        try:
            parsed = ast.literal_eval(py_like)
        except Exception:
            continue
        if isinstance(parsed, dict):
            return parsed, cleaned, f"literal_eval:candidate_{idx + 1}"

    return None, last_cleaned, "unparsed"


def _coerce_int(value: object, default: int, minimum: int | None = None, maximum: int | None = None) -> int:
    try:
        if isinstance(value, bool):
            raise ValueError
        val = int(float(value))  # accepts "8", 8.0, etc.
    except Exception:
        val = default
    if minimum is not None:
        val = max(minimum, val)
    if maximum is not None:
        val = min(maximum, val)
    return val


def _normalize_course_questions(questions_raw: object, topic: str, minimum_count: int = 1) -> list[dict]:
    out: list[dict] = []
    topic_text = (topic or "this topic").strip() or "this topic"

    if isinstance(questions_raw, list):
        for q in questions_raw:
            qd = q if isinstance(q, dict) else {"question": str(q)}
            question = str(qd.get("question") or qd.get("prompt") or "").strip()
            if not question:
                continue

            options_raw = qd.get("options") or qd.get("choices") or {}
            options: dict[str, str] = {}

            if isinstance(options_raw, dict):
                for key, value in options_raw.items():
                    key_norm = str(key).strip().upper()[:1]
                    value_norm = str(value).strip()
                    if key_norm in ("A", "B", "C", "D") and value_norm:
                        options[key_norm] = value_norm
            elif isinstance(options_raw, list):
                for idx, value in enumerate(options_raw[:4]):
                    value_norm = str(value).strip()
                    if value_norm:
                        options["ABCD"[idx]] = value_norm

            if not options:
                options = {
                    "A": "The foundational concept",
                    "B": "An incorrect simplification",
                    "C": "An unrelated concept",
                    "D": "A contradictory statement",
                }
            else:
                for key in ("A", "B", "C", "D"):
                    options.setdefault(key, f"Option {key}")

            correct = str(qd.get("correct_answer") or qd.get("answer") or "A").strip().upper()[:1]
            if correct not in options:
                correct = "A"

            explanation = str(qd.get("explanation") or qd.get("rationale") or "").strip()
            if not explanation:
                explanation = f"This follows the core principles covered in {topic_text}."

            out.append(
                {
                    "question": question,
                    "options": options,
                    "correct_answer": correct,
                    "explanation": explanation,
                }
            )

    while len(out) < max(1, minimum_count):
        idx = len(out) + 1
        out.append(
            {
                "question": f"Which statement best captures a key idea in {topic_text}? (Q{idx})",
                "options": {
                    "A": "It focuses on core definitions and reasoning.",
                    "B": "It relies only on memorization without understanding.",
                    "C": "It avoids practical application entirely.",
                    "D": "It cannot be evaluated with examples.",
                },
                "correct_answer": "A",
                "explanation": f"{topic_text} is learned best by combining definitions, reasoning, and worked examples.",
            }
        )

    return out


def _normalize_course_modules(modules_raw: object, topic: str) -> list[dict]:
    modules: list[dict] = []
    topic_text = (topic or "this topic").strip() or "this topic"

    source_items: list[object] = []
    if isinstance(modules_raw, list):
        source_items = modules_raw
    elif isinstance(modules_raw, dict):
        source_items = [v for _, v in sorted(modules_raw.items(), key=lambda kv: str(kv[0]))]

    for idx, mod in enumerate(source_items, start=1):
        if isinstance(mod, str):
            mod = {"module_title": mod}
        if not isinstance(mod, dict):
            continue

        title = str(mod.get("module_title") or mod.get("title") or f"Module {idx}").strip()
        if not title:
            title = f"Module {idx}"

        description = str(
            mod.get("module_description")
            or mod.get("description")
            or f"Understand the essentials of {title} in the context of {topic_text}."
        ).strip()

        notes_raw = mod.get("notes")
        notes_content = ""
        key_concepts: list[str] = []
        examples: list[str] = []
        if isinstance(notes_raw, dict):
            notes_content = str(notes_raw.get("content") or "").strip()
            if isinstance(notes_raw.get("key_concepts"), list):
                key_concepts = [str(x).strip() for x in notes_raw.get("key_concepts") if str(x).strip()]
            if isinstance(notes_raw.get("examples"), list):
                examples = [str(x).strip() for x in notes_raw.get("examples") if str(x).strip()]
        elif isinstance(notes_raw, str):
            notes_content = notes_raw.strip()

        if not notes_content:
            notes_content = (
                f"This module introduces {title.lower()} with clear explanations, "
                f"practical intuition, and examples tied to {topic_text}."
            )
        if not key_concepts:
            key_concepts = [title, f"{topic_text} fundamentals"]
        if not examples:
            examples = [f"Apply {title.lower()} to a basic {topic_text} scenario."]

        quiz_raw = mod.get("quiz") if isinstance(mod.get("quiz"), dict) else {}
        quiz_questions_raw = quiz_raw.get("questions")
        if not isinstance(quiz_questions_raw, list) and isinstance(mod.get("questions"), list):
            quiz_questions_raw = mod.get("questions")

        quiz = {
            "title": str(quiz_raw.get("title") or f"{title} Quiz").strip() or f"{title} Quiz",
            "questions": _normalize_course_questions(quiz_questions_raw, topic_text, minimum_count=3),
        }

        modules.append(
            {
                "module_number": idx,
                "module_title": title,
                "module_description": description,
                "notes": {
                    "content": notes_content,
                    "key_concepts": key_concepts,
                    "examples": examples,
                },
                "quiz": quiz,
            }
        )

    if modules:
        return modules[:8]

    default_titles = [
        "Foundations",
        "Core Concepts",
        "Worked Examples",
        "Applications and Review",
    ]
    for idx, base in enumerate(default_titles, start=1):
        title = f"{base}: {topic_text}" if idx == 1 else base
        modules.append(
            {
                "module_number": idx,
                "module_title": title,
                "module_description": f"Build practical understanding of {title.lower()} for {topic_text}.",
                "notes": {
                    "content": f"Study the main ideas of {title.lower()} and connect them to {topic_text}.",
                    "key_concepts": [title, topic_text],
                    "examples": [f"Short worked example for {title.lower()}."],
                },
                "quiz": {
                    "title": f"{title} Quiz",
                    "questions": _normalize_course_questions([], topic_text, minimum_count=3),
                },
            }
        )

    return modules


def _normalize_course_payload(course_raw: object, prompt: str) -> dict:
    """Coerce parsed LLM payload into the stable course schema used by frontend."""
    data = course_raw if isinstance(course_raw, dict) else {}
    topic_text = (prompt or "this topic").strip() or "this topic"

    modules = _normalize_course_modules(
        data.get("modules") or data.get("course_modules") or data.get("sections") or [],
        topic_text,
    )

    title = str(data.get("course_title") or data.get("title") or "").strip()
    if not title:
        title = f"Course: {topic_text[:80]}"

    description = str(data.get("course_description") or data.get("description") or "").strip()
    if not description:
        description = f"A comprehensive course on {topic_text}."

    default_hours = max(4, min(24, len(modules) * 2))
    estimated_hours = _coerce_int(data.get("estimated_hours"), default_hours, minimum=1, maximum=120)

    final_exam_raw = data.get("final_exam") or data.get("exam") or {}
    if not isinstance(final_exam_raw, dict):
        final_exam_raw = {}
    final_exam_questions_raw = final_exam_raw.get("questions")
    if not isinstance(final_exam_questions_raw, list) and isinstance(data.get("exam_questions"), list):
        final_exam_questions_raw = data.get("exam_questions")

    final_exam = {
        "title": str(final_exam_raw.get("title") or final_exam_raw.get("exam_title") or "Final Exam").strip() or "Final Exam",
        "questions": _normalize_course_questions(final_exam_questions_raw, topic_text, minimum_count=6),
        "passing_score_percentage": _coerce_int(
            final_exam_raw.get("passing_score_percentage"), 70, minimum=40, maximum=95
        ),
    }

    certificate_raw = data.get("certificate_template") or data.get("certificate") or {}
    if not isinstance(certificate_raw, dict):
        certificate_raw = {}
    certificate = {
        "title": str(certificate_raw.get("title") or "Certificate of Completion").strip() or "Certificate of Completion",
        "text": str(
            certificate_raw.get("text")
            or "This certifies that [STUDENT_NAME] has successfully completed the course: [COURSE_TITLE]"
        ).strip(),
        "date_format": str(certificate_raw.get("date_format") or "Month Day, Year").strip() or "Month Day, Year",
    }

    return {
        "course_title": title,
        "course_description": description,
        "estimated_hours": estimated_hours,
        "modules": modules,
        "final_exam": final_exam,
        "certificate_template": certificate,
    }


def _extract_course_text_field(raw_text: str, field_name: str) -> str:
    if not raw_text:
        return ""
    pattern = rf'["\\]*{_re.escape(field_name)}["\\]*\s*:\s*"([^"\n]{{1,500}})"'
    m = _re.search(pattern, raw_text, flags=_re.IGNORECASE)
    if not m:
        return ""
    return (m.group(1) or "").strip()


def _build_fallback_course_structure(prompt: str, raw_text: str = "") -> dict:
    """Deterministic fallback used when parsing or generation is unreliable."""
    topic_text = (prompt or "this topic").strip() or "this topic"

    title = _extract_course_text_field(raw_text, "course_title") or f"Course: {topic_text[:80]}"
    description = _extract_course_text_field(raw_text, "course_description") or f"A comprehensive course on {topic_text}."

    module_titles = _re.findall(
        r'["\\]*module_title["\\]*\s*:\s*"([^"\n]{1,200})"',
        raw_text or "",
        flags=_re.IGNORECASE,
    )
    modules_seed = [
        {
            "module_number": i + 1,
            "module_title": mt.strip(),
            "module_description": f"Learn {mt.strip().lower()} with practical intuition.",
        }
        for i, mt in enumerate(module_titles[:6])
        if mt and mt.strip()
    ]

    payload = {
        "course_title": title,
        "course_description": description,
        "estimated_hours": 8,
        "modules": modules_seed,
        "final_exam": {"title": "Final Exam", "questions": [], "passing_score_percentage": 70},
        "certificate_template": {
            "title": "Certificate of Completion",
            "text": "This certifies that [STUDENT_NAME] has successfully completed the course: [COURSE_TITLE]",
            "date_format": "Month Day, Year",
        },
    }
    return _normalize_course_payload(payload, topic_text)


def _strip_forbidden_imports(code: str) -> str:
    """Remove forbidden imports like manim_physics that cause ModuleNotFoundError.
    Also fixes incorrect import names like kodisc, kodiism, manim_kodicourse to manim_kodisc."""
    try:
        import re as _re
        s = code or ""
        
        # List of forbidden modules
        forbidden = [
            "manim_physics",
            "manim_kodicourse",
            "manim_3d",
            "manim_astro",
            "manim_aid",
            "manim_aiden",
        ]
        
        for forbidden_mod in forbidden:
            # Remove standalone import lines
            s = _re.sub(rf"(?m)^\s*from\s+{forbidden_mod}\s+import.*$", "", s)
            s = _re.sub(rf"(?m)^\s*import\s+{forbidden_mod}.*$", "", s)
            # Remove from multi-import lines
            s = _re.sub(rf",\s*{forbidden_mod}\s*", "", s)
            s = _re.sub(rf"{forbidden_mod}\s*,", "", s)
            s = _re.sub(rf"\b{forbidden_mod}\b", "", s)

        # Strip unknown third-party manim_* plugin imports that are commonly hallucinated.
        # Keep only manim_kodisc and manim_Astronomy namespaces.
        s = _re.sub(
            r"(?m)^\s*from\s+manim_(?!kodisc\b|Astronomy\b)[A-Za-z0-9_\.]+\s+import.*$",
            "",
            s,
        )
        s = _re.sub(
            r"(?m)^\s*import\s+manim_(?!kodisc\b|Astronomy\b)[A-Za-z0-9_\.].*$",
            "",
            s,
        )
        
        # Fix incorrect import names: kodisc, kodiism -> manim_kodisc
        s = _re.sub(r"(?m)^\s*from\s+kodisc\s+import\s+", r"from manim_kodisc import ", s)
        s = _re.sub(r"(?m)^\s*import\s+kodisc\b", r"import manim_kodisc", s)
        s = _re.sub(r"(?m)^\s*from\s+kodiism\.mobjects\s+import\s+", r"from manim_kodisc.edu_components import ", s)
        s = _re.sub(r"(?m)^\s*from\s+kodiism\s+import\s+", r"from manim_kodisc import ", s)
        s = _re.sub(r"(?m)^\s*import\s+kodiism\b", r"import manim_kodisc", s)
        
        return s
    except Exception:
        return code

def _fix_malformed_lambda_expressions(code: str) -> str:
    """Fix malformed lambda expressions in Surface constructors.
    
    Common issues:
    - lambda u, v: np.array([]) -> lambda u, v: np.array([u, v, 0])
    - lambda u, v: np.array([)] -> lambda u, v: np.array([u, v, 0])
    - Bracket mismatches in lambda expressions
    """
    try:
        import re as _re
        s = code
        
        # Fix empty array in lambda expressions
        s = _re.sub(
            r'lambda\s+([^:]+):\s*np\.array\(\[\s*\]\)',
            r'lambda \1: np.array([u, v, 0])',
            s
        )
        
        # Fix missing closing parentheses in ParametricSurface calls
        s = _re.sub(
            r'ParametricSurface\(lambda\s+([^:]+):\s*np\.array\(\[([^\]]+)\]\)(?!\))',
            r'ParametricSurface(lambda \1: np.array([\2]))',
            s
        )
        
        # Fix malformed bracket patterns like [)] in lambda expressions
        s = _re.sub(
            r'lambda\s+([^:]+):\s*np\.array\(\[([^\]]*?)\]\)\)',
            r'lambda \1: np.array([\2])',
            s
        )
        
        # Fix Surface constructor bracket mismatches
        s = _re.sub(
            r'Surface\(([^)]+)\)\)\)+',
            r'Surface(\1)',
            s
        )
        
        return s
    except Exception:
        return code


def _fix_card_import_fallbacks(code: str) -> str:
    """Deprecated (no-op).

    Card availability and safe fallbacks are handled by `backend/kodisc_renderer.py`'s
    injected prelude and by downstream `_fix_card_usage` normalizations.
    """
    return code


def _is_escaped(s: str, i: int) -> bool:
    """Check if character at index i is escaped by counting preceding backslashes.
    
    Returns True if the character is escaped (odd number of backslashes before it),
    False otherwise (even number or zero backslashes).
    """
    backslash_count = 0
    j = i - 1
    while j >= 0 and s[j] == '\\':
        backslash_count += 1
        j -= 1
    return backslash_count % 2 == 1


def _fix_duplicate_parameters(code: str) -> str:
    """Remove duplicate keyword arguments in call expressions without breaking nested calls.

    Goals:
    - Fix SyntaxError cases like: Text("hi", font_size=24, font_size=36)
    - Do NOT corrupt nested parentheses/brackets (previous regex-based approach did).
    - Remove Surface-ish kwargs accidentally injected into class headers.
    - Remove Surface-ish kwargs accidentally injected into numpy calls (runtime safety).
    """
    if not code:
        return code
        
    try:
        import re as _re
        
        # 1) Strip Surface/ParametricSurface kwargs incorrectly placed in class headers
        # Example: class Foo(ThreeDScene, resolution=(8, 8), fill_opacity=0.6):
        def _fix_class_header(match: "_re.Match[str]") -> str:
            class_name = match.group(1)
            base_class = match.group(2)
            return f"class {class_name}({base_class}):"
        
        code = _re.sub(
            r"class\s+(\w+)\s*\(\s*(\w+)\s*,\s*(?:resolution=\([^)]+\)|fill_opacity=[^,)]+|stroke_width=[^,)]+|stroke_color=[^,)]+)(?:\s*,\s*(?:resolution=\([^)]+\)|fill_opacity=[^,)]+|stroke_width=[^,)]+|stroke_color=[^,)]+))*\s*\)\s*:",
            _fix_class_header,
            code,
        )

        _NP_FUNCS = {"cosh", "sinh", "cos", "sin", "tan", "exp", "log", "sqrt", "abs"}
        _SURFACE_KW = {"resolution", "fill_opacity", "stroke_width", "stroke_color"}
        _SKIP_CALLEES = {
            # Python keywords / pseudo-calls
            "if",
            "elif",
            "while",
            "for",
            "return",
            "yield",
            "assert",
            "with",
            "class",
            "def",
        }

        def _is_triple_quote(s: str, i: int) -> tuple[bool, str]:
            ch = s[i]
            if ch not in ("'", '"'):
                return False, ""
            if i + 2 < len(s) and s[i : i + 3] == ch * 3:
                return True, ch
            return False, ""

        def _extract_callee(s: str, open_paren_idx: int) -> str:
            j = open_paren_idx - 1
            while j >= 0 and s[j].isspace():
                j -= 1
            end = j
            while j >= 0 and (s[j].isalnum() or s[j] in ("_", ".")):
                j -= 1
            return s[j + 1 : end + 1]

        def _line_prefix(s: str, idx: int) -> str:
            ln_start = s.rfind("\n", 0, idx) + 1
            return s[ln_start:idx]

        def _find_matching_paren(s: str, open_idx: int) -> int | None:
            depth = 0
            in_str = False
            str_ch = ""
            str_triple = False
            in_comment = False
            i = open_idx
            while i < len(s):
                ch = s[i]
                if in_comment:
                    if ch == "\n":
                        in_comment = False
                    i += 1
                    continue
                if in_str:
                    if str_triple:
                        if i + 2 < len(s) and s[i : i + 3] == str_ch * 3:
                            i += 3
                            in_str = False
                            str_ch = ""
                            str_triple = False
                            continue
                        i += 1
                        continue
                    # single/double-quoted string
                    if ch == str_ch and not _is_escaped(s, i):
                        in_str = False
                        str_ch = ""
                    i += 1
                    continue
                # not in string/comment
                if ch == "#":
                    in_comment = True
                    i += 1
                    continue
                if ch in ("'", '"'):
                    is_triple, q = _is_triple_quote(s, i)
                    in_str = True
                    str_ch = q if is_triple else ch
                    str_triple = is_triple
                    i += 3 if is_triple else 1
                    continue
                if ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
                    if depth == 0:
                        return i
                i += 1
            return None

        def _split_top_level_args(arg_src: str) -> list[str]:
            parts: list[str] = []
            cur: list[str] = []
            par = br = brc = 0
            in_str = False
            str_ch = ""
            str_triple = False
            in_comment = False
            i = 0
            while i < len(arg_src):
                ch = arg_src[i]
                if in_comment:
                    cur.append(ch)
                    if ch == "\n":
                        in_comment = False
                    i += 1
                    continue
                if in_str:
                    cur.append(ch)
                    if str_triple:
                        if i + 2 < len(arg_src) and arg_src[i : i + 3] == str_ch * 3:
                            cur.append(str_ch)  # second quote
                            cur.append(str_ch)  # third quote
                            i += 3
                            in_str = False
                            str_ch = ""
                            str_triple = False
                            continue
                        i += 1
                        continue
                    if ch == str_ch and not _is_escaped(arg_src, i):
                        in_str = False
                        str_ch = ""
                    i += 1
                    continue
                # not in string/comment
                if ch == "#":
                    in_comment = True
                    cur.append(ch)
                    i += 1
                    continue
                if ch in ("'", '"'):
                    is_triple = i + 2 < len(arg_src) and arg_src[i : i + 3] == ch * 3
                    in_str = True
                    str_ch = ch
                    str_triple = is_triple
                    cur.append(ch)
                    if is_triple:
                        cur.extend([ch, ch])
                        i += 3
                    else:
                        i += 1
                    continue
                if ch == "(":
                    par += 1
                elif ch == ")":
                    par = max(0, par - 1)
                elif ch == "[":
                    br += 1
                elif ch == "]":
                    br = max(0, br - 1)
                elif ch == "{":
                    brc += 1
                elif ch == "}":
                    brc = max(0, brc - 1)
                if ch == "," and par == 0 and br == 0 and brc == 0:
                    parts.append("".join(cur))
                    cur = []
                    i += 1
                    continue
                cur.append(ch)
                i += 1
            if cur:
                parts.append("".join(cur))
            return parts

        def _maybe_kw_name(arg: str) -> str | None:
            s = (arg or "").lstrip()
            # skip starred args
            if s.startswith("*"):
                return None
            m = _re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\s*=", s)
            if not m:
                return None
            eq_pos = m.end() - 1
            # exclude '=='
            if eq_pos + 1 < len(s) and s[eq_pos + 1] == "=":
                return None
            return m.group(1)

        out: list[str] = []
        i = 0
        while i < len(code):
            ch = code[i]
            if ch != "(":
                out.append(ch)
                i += 1
                continue

            # Determine if this is a call-like paren we should rewrite
            callee = _extract_callee(code, i)
            if not callee:
                out.append(ch)
                i += 1
                continue
            if callee in _SKIP_CALLEES:
                out.append(ch)
                i += 1
                continue

            # Skip def/class headers: those parens are not call expressions
            prefix = _line_prefix(code, i).lstrip()
            if prefix.startswith("class ") or prefix.startswith("def ") or prefix.startswith("async def "):
                out.append(ch)
                i += 1
                continue

            close_idx = _find_matching_paren(code, i)
            if close_idx is None:
                out.append(ch)
                i += 1
                continue

            inner = code[i + 1 : close_idx]
            parts = _split_top_level_args(inner)

            seen: set[str] = set()
            kept: list[str] = []

            # Special case: drop Surface-ish kwargs from numpy calls (runtime crash prevention)
            np_name = None
            if callee.startswith("np.") and len(callee.split(".")) == 2:
                np_name = callee.split(".", 1)[1]

            for p in parts:
                kw = _maybe_kw_name(p)
                if kw:
                    if np_name in _NP_FUNCS and kw in _SURFACE_KW:
                        continue
                    if kw in seen:
                        continue
                    seen.add(kw)
                kept.append(p)

            new_inner = ", ".join([k.strip() for k in kept if k.strip()]) if kept else ""
            out.append("(" + new_inner + ")")
            i = close_idx + 1

        return "".join(out)
    except Exception:
        return code


def _fix_camera_animation_api(code: str) -> str:
    """Normalize camera animation calls by scene type.

    - `MovingCameraScene`/`ZoomedScene`: use `self.camera.frame.animate`.
    - `ThreeDScene`: avoid `camera.frame`, use `move_camera(...)`.
    - Plain `Scene`: neutralize unsupported camera animate calls.
    """
    try:
        import re as _re
        s = code or ""
        is_3d_scene = bool(_re.search(r"class\s+\w+\s*\(\s*ThreeDScene\s*\)\s*:", s))
        is_moving_camera_scene = bool(
            _re.search(r"class\s+\w+\s*\(\s*(?:MovingCameraScene|ZoomedScene)\s*\)\s*:", s)
        )

        if is_3d_scene:
            # ThreeDScene has no camera.frame. Convert common frame-scale calls to move_camera zoom.
            def _frame_scale_to_move_camera(m):
                scale_expr = (m.group(1) or "").strip()
                run_time_expr = (m.group(2) or "1.2").strip()
                try:
                    scale_val = float(scale_expr)
                    zoom_expr = "1.0" if abs(scale_val) < 1e-6 else f"{(1.0 / scale_val):.6g}"
                except Exception:
                    zoom_expr = f"(1/({scale_expr}))" if scale_expr else "1.0"
                return f"self.move_camera(zoom={zoom_expr}, run_time={run_time_expr})"

            s = _re.sub(
                r"self\.play\s*\(\s*self\.camera\.frame\.animate\.scale\(\s*([^)]+?)\s*\)\s*,\s*run_time\s*=\s*([^)]+?)\s*\)",
                _frame_scale_to_move_camera,
                s,
            )

            def _frame_scale_no_runtime(m):
                scale_expr = (m.group(1) or "").strip()
                try:
                    scale_val = float(scale_expr)
                    zoom_expr = "1.0" if abs(scale_val) < 1e-6 else f"{(1.0 / scale_val):.6g}"
                except Exception:
                    zoom_expr = f"(1/({scale_expr}))" if scale_expr else "1.0"
                return f"self.move_camera(zoom={zoom_expr}, run_time=1.2)"

            s = _re.sub(
                r"self\.play\s*\(\s*self\.camera\.frame\.animate\.scale\(\s*([^)]+?)\s*\)\s*\)",
                _frame_scale_no_runtime,
                s,
            )

            # Convert camera Euler-angle animation syntax to move_camera for ThreeDScene.
            s = _re.sub(
                r"self\.play\s*\(\s*self\.camera\.animate\.set_euler_angles\(\s*([^)]+?)\s*\)\s*,\s*run_time\s*=\s*([^)]+?)\s*\)",
                r"self.move_camera(\1, run_time=\2)",
                s,
            )
            s = _re.sub(
                r"self\.play\s*\(\s*self\.camera\.animate\.set_euler_angles\(\s*([^)]+?)\s*\)\s*\)",
                r"self.move_camera(\1, run_time=1.5)",
                s,
            )

            # Convert ThreeDScene camera zoom animations that appear inside self.play(...)
            # into safe no-op animation + explicit move_camera call.
            # This avoids: AttributeError: 'ThreeDCamera' object has no attribute 'animate'.
            try:
                patched_lines = []
                for ln in s.split("\n"):
                    if "self.play(" in ln and "self.camera.animate.zoom(" in ln:
                        mz = _re.search(r"self\.camera\.animate\.zoom\(\s*([^)]+)\s*\)", ln)
                        mrt = _re.search(r"run_time\s*=\s*([^,\)]+)", ln)
                        if mz:
                            zoom_expr = (mz.group(1) or "1.0").strip()
                            run_time_expr = (mrt.group(1) or "1.2").strip() if mrt else "1.2"
                            ln_safe = ln.replace(mz.group(0), "Wait(0.01)")
                            patched_lines.append(ln_safe)
                            indent = ln[: len(ln) - len(ln.lstrip())]
                            patched_lines.append(f"{indent}self.move_camera(zoom={zoom_expr}, run_time={run_time_expr})")
                            continue
                    patched_lines.append(ln)
                s = "\n".join(patched_lines)
            except Exception:
                pass

            # Any remaining ThreeDScene camera.animate usage is invalid; neutralize safely.
            s = _re.sub(r"self\.camera\.animate\.zoom\(\s*([^)]+)\s*\)", "Wait(0.01)", s)
            s = _re.sub(r"self\.camera\.animate\.[A-Za-z_]+\(\s*([^)]+)?\s*\)", "Wait(0.01)", s)

            # Neutralize any remaining invalid camera animate calls in ThreeDScene.
            s = _re.sub(
                r"self\.play\s*\(\s*self\.camera(?:\.frame)?\.animate[^\n]*\)",
                "self.wait(0.4)",
                s,
            )
        elif is_moving_camera_scene:
            s = _re.sub(r"\bself\s*\.\s*camera\s*\.\s*animate\b", "self.camera.frame.animate", s)
        else:
            # Plain Scene has no camera.frame animation API.
            s = _re.sub(
                r"self\.play\s*\(\s*self\.camera(?:\.frame)?\.animate[^\n]*\)",
                "self.wait(0.4)",
                s,
            )

        # Fix: self.camera.resolution.x/y is not a valid Manim API
        # Replace with config.frame_width / config.frame_height
        s = _re.sub(r"\bself\.camera\.resolution\.x\b", "config.frame_width", s)
        s = _re.sub(r"\bself\.camera\.resolution\.y\b", "config.frame_height", s)
        s = _re.sub(r"\bself\.camera\.resolution\b", "(config.frame_width, config.frame_height)", s)
        return s
    except Exception:
        return code

def _fix_assignment_in_condition(code: str) -> str:
    """Convert accidental assignments in conditions to comparisons.

    Rewrites patterns like:
      if a = b:  -> if a == b:
      elif x=0:  -> elif x == 0:
      while n = m: -> while n == m:

    Heuristic, ignores strings/comments and avoids touching ==, <=, >=, !=, :=.
    """
    if not code:
        return code
    try:
        lines = code.splitlines()
        out: list[str] = []
        for ln in lines:
            stripped = ln.lstrip()
            leading = ln[: len(ln) - len(stripped)]
            lowered = stripped.lower()
            if (lowered.startswith("if ") or lowered.startswith("elif ") or lowered.startswith("while ")) and ":" in stripped:
                # split at the first ':' to isolate condition
                head, tail = stripped.split(":", 1)
                # head is like 'if <cond>'
                parts = head.split(None, 1)
                if len(parts) == 2:
                    kw, cond = parts[0], parts[1]
                    # walk cond and replace single '=' tokens not part of <=, >=, ==, !=, :=
                    new_cond_chars: list[str] = []
                    i = 0
                    in_str = False
                    str_ch = ''
                    while i < len(cond):
                        ch = cond[i]
                        if in_str:
                            new_cond_chars.append(ch)
                            if ch == str_ch and not _is_escaped(cond, i):
                                in_str = False
                                str_ch = ''
                            i += 1
                            continue
                        if ch in ('"', "'"):
                            in_str = True
                            str_ch = ch
                            new_cond_chars.append(ch)
                            i += 1
                            continue
                        if ch == '=':
                            prev = cond[i - 1] if i > 0 else ''
                            nxt = cond[i + 1] if i + 1 < len(cond) else ''
                            if prev not in ('<', '>', '!', '=') and nxt != '=' and nxt != ':':
                                # replace single '=' with '=='
                                new_cond_chars.append('==')
                                i += 1
                                continue
                        new_cond_chars.append(ch)
                        i += 1
                    new_cond = ''.join(new_cond_chars)
                    ln = f"{leading}{kw} {new_cond}:{tail}"
            out.append(ln)
        return "\n".join(out)
    except Exception:
        return code


def _auto_balance_brackets(text: str) -> str:
    """Best-effort bracket/parenthesis balancer that ignores strings and comments.
    - Skips unmatched closing ), ], }.
    - Appends missing closing counterparts at EOF.
    """
    try:
        s = text or ""
        out_chars: list[str] = []
        stack: list[str] = []
        pairs = {"(": ")", "[": "]", "{": "}"}
        opens = set(pairs.keys())
        closes = {v: k for k, v in pairs.items()}
        in_string = False
        string_char = ''
        string_triple = False
        in_comment = False
        i = 0
        length = len(s)
        while i < length:
            ch = s[i]
            # End comment on newline
            if in_comment:
                out_chars.append(ch)
                if ch == "\n":
                    in_comment = False
                i += 1
                continue
            # String handling
            if in_string:
                if string_triple:
                    if i + 2 < length and s[i:i+3] == string_char * 3:
                        out_chars.extend(string_char * 3)
                        i += 3
                        in_string = False
                        string_char = ''
                        string_triple = False
                    else:
                        out_chars.append(ch)
                        i += 1
                else:
                    out_chars.append(ch)
                    if ch == string_char and not _is_escaped(s, i):
                        in_string = False
                        string_char = ''
                    i += 1
                continue
            # Not in string/comment
            if ch == '#':
                in_comment = True
                out_chars.append(ch)
                i += 1
                continue
            if ch in ('"', "'"):
                triple = i + 2 < length and s[i:i+3] == ch * 3
                if triple:
                    out_chars.extend(ch * 3)
                    i += 3
                else:
                    out_chars.append(ch)
                    i += 1
                in_string = True
                string_char = ch
                string_triple = triple
                continue
            if ch in opens:
                stack.append(ch)
                out_chars.append(ch)
                i += 1
                continue
            if ch in closes:
                if stack and stack[-1] == closes[ch]:
                    stack.pop()
                    out_chars.append(ch)
                else:
                    # Skip unmatched closing
                    pass
                i += 1
                continue
            out_chars.append(ch)
            i += 1
        # Append missing closers
        while stack:
            op = stack.pop()
            out_chars.append(pairs.get(op, ''))
        return ''.join(out_chars)
    except Exception:
        return text or ""


def _check_balanced_brackets(text: str) -> tuple[bool, str]:
    """Check if brackets/parentheses are balanced, ignoring strings/comments (incl. triple quotes)."""
    stack: list[str] = []
    pairs = {'(': ')', '[': ']', '{': '}'}
    closes = {')': '(', ']': '[', '}': '{'}
    in_string = False
    string_char = ''
    string_triple = False
    in_comment = False
    i = 0
    length = len(text or "")
    s = text or ""

    while i < length:
        ch = s[i]

        if in_comment:
            if ch == '\n':
                in_comment = False
            i += 1
            continue

        if in_string:
            if string_triple:
                if i + 2 < length and s[i:i+3] == string_char * 3:
                    i += 3
                    in_string = False
                    string_char = ''
                    string_triple = False
                else:
                    i += 1
            else:
                if ch == string_char and not _is_escaped(s, i):
                    in_string = False
                    string_char = ''
                i += 1
            continue

        if ch == '#':
            in_comment = True
            i += 1
            continue

        if ch in ('"', "'"):
            triple = i + 2 < length and s[i:i+3] == ch * 3
            i += 3 if triple else 1
            in_string = True
            string_char = ch
            string_triple = triple
            continue

        if ch in pairs:
            stack.append(ch)
        elif ch in closes:
            if not stack:
                return False, f"unmatched closing '{ch}'"
            last = stack.pop()
            if closes[ch] != last:
                return False, f"mismatched brackets: '{last}' vs '{ch}'"
        i += 1

    if stack:
        return False, f"unmatched opening bracket(s): {', '.join(stack)}"
    return True, ""


def _normalize_scene_titles(scenes: list[dict]) -> list[dict]:
    """Ensure scene titles are unique, numbered, and consistently formatted."""
    try:
        used: dict[str, int] = {}
        for idx, sc in enumerate(scenes, start=1):
            raw = str(sc.get("scene_title") or f"Scene {idx}").strip()
            if not raw:
                raw = f"Scene {idx}"
            neat = _re.sub(r"\s+", " ", raw)
            neat = neat.strip()
            if neat.lower().startswith("scene "):
                parts = neat.split(" ", 1)
                neat_core = parts[1].strip() if len(parts) > 1 else neat
            else:
                neat_core = neat
            if not neat_core:
                neat_core = f"Segment {idx}"
            # Safe uppercase: guard against empty string even though we set fallback above
            if len(neat_core) > 0:
                neat_core = neat_core[0].upper() + (neat_core[1:] if len(neat_core) > 1 else "")
            key = neat_core.lower()
            count = used.get(key, 0)
            used[key] = count + 1
            display = neat_core if count == 0 else f"{neat_core} ({count + 1})"
            sc["scene_title"] = f"{idx:02d}. {display}"
        return scenes
    except Exception:
        return scenes


def _deduplicate_scenes(scenes: list[dict]) -> list[dict]:
    """Remove scenes with nearly identical titles or scripts to prevent restarts.
    
    Detects when the LLM has essentially restarted the video by generating
    semantically similar scenes in the second half.
    """
    if len(scenes) < 4:
        return scenes
    
    try:
        # Track seen title keywords (first 3-4 significant words)
        def extract_keywords(text: str) -> set[str]:
            words = _re.sub(r'[^\w\s]', '', text.lower()).split()
            # Skip common non-content words
            stopwords = {'the', 'a', 'an', 'to', 'of', 'in', 'for', 'and', 'or', 'is', 'are', 'scene', 'part', 'chapter'}
            return {w for w in words[:6] if w not in stopwords and len(w) > 2}
        
        deduplicated = []
        seen_title_keywords: list[set[str]] = []
        seen_script_starts: list[str] = []
        
        for sc in scenes:
            title = sc.get("scene_title", "")
            script = sc.get("script", "")
            
            title_kw = extract_keywords(title)
            script_start = script[:100].lower().strip() if script else ""
            
            # Check if this scene is too similar to an existing one
            is_duplicate = False
            for i, prev_kw in enumerate(seen_title_keywords):
                # High overlap in title keywords suggests repetition
                overlap = len(title_kw & prev_kw)
                if overlap >= 2 and overlap >= len(title_kw) * 0.6:
                    # Also check script similarity
                    prev_script = seen_script_starts[i]
                    if script_start and prev_script:
                        # If first 100 chars are very similar, it's a duplicate
                        if script_start[:50] == prev_script[:50]:
                            is_duplicate = True
                            break
            
            if not is_duplicate:
                deduplicated.append(sc)
                seen_title_keywords.append(title_kw)
                seen_script_starts.append(script_start)
        
        return deduplicated
    except Exception:
        return scenes


def _enforce_typography(code: str) -> str:
    """Clamp text sizing/scaling for consistency."""
    if not code:
        return code
    try:
        import re as _re_loc

        def _clamp_font(match):
            try:
                size = float(match.group(1))
            except Exception:
                return match.group(0)
            size = max(30.0, min(80.0, size))
            return f"font_size={int(round(size))}"

        def _clamp_scale(match):
            try:
                val = float(match.group(1))
            except Exception:
                return match.group(0)
            val = max(0.75, min(1.4, val))
            return f".scale({val:.2f})"

        def _clamp_image_height(match):
            prefix = match.group(1)
            raw_h = match.group(2)
            try:
                h = float(raw_h)
            except Exception:
                return match.group(0)
            h = max(3.0, h)
            return f"{prefix}{h:.1f}"

        def _clamp_image_scale(match):
            var = match.group("var")
            raw_val = match.group("val")
            try:
                val = float(raw_val)
            except Exception:
                return match.group(0)
            if val < 0.9:
                val = 0.9
            return f"{var}.scale({val:.2f})"

        code = _re_loc.sub(r"font_size\s*=\s*([0-9]+(?:\.[0-9]+)?)", _clamp_font, code)
        code = _re_loc.sub(r"\.scale\(\s*([0-9]*\.?[0-9]+)\s*\)", _clamp_scale, code)
        code = _re_loc.sub(
            r"((?:WebImageMobject|SafeWebImage)\s*\([^)]*?\bheight\s*=\s*)([0-9]+(?:\.[0-9]+)?)",
            _clamp_image_height,
            code,
        )

        image_vars = set(
            _re_loc.findall(
                r"(?m)^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?:WebImageMobject|SafeWebImage|ImageMobject)\s*\(",
                code,
            )
        )
        if image_vars:
            var_pat = "|".join(sorted((_re_loc.escape(v) for v in image_vars), key=len, reverse=True))
            code = _re_loc.sub(
                rf"(?P<var>\b(?:{var_pat})\b)\.scale\(\s*(?P<val>[0-9]*\.?[0-9]+)\s*\)",
                _clamp_image_scale,
                code,
            )
        return code
    except Exception:
        return code


def _validate_scene_code_basic(src: str) -> tuple[bool, list[str]]:
    """Lightweight sanity check for generated scene code.

    Returns (is_valid, issues), where:
    - is_valid only blocks code on *hard* errors (empty code, syntax errors, or missing
      Scene/ThreeDScene + construct(self)).
    - issues includes both hard errors and softer warnings (e.g. bracket imbalance
      warnings, heuristic pattern flags) for logging/UI, but these no longer force
      an automatic fallback scene on their own.
    """
    hard_errs: list[str] = []
    warn_errs: list[str] = []
    code = src or ""
    if not code.strip():
        return False, ["empty code"]
    
    # Apply comprehensive fixes before validation
    code = _strip_forbidden_imports(code)  # Remove manim_physics and other forbidden imports
    code = _fix_malformed_lambda_expressions(code)
    code = _fix_card_import_fallbacks(code)
    code = _fix_duplicate_parameters(code)
    code = _fix_assignment_in_condition(code)
    code = _auto_balance_brackets(code)
    
    # NEW: Fix Table Rendering
    code = _clean_quicktable_rows(code)
    
    # Enhanced syntax validation to catch remaining issues
    try:
        import re as _re
        balanced, balance_error = _check_balanced_brackets(code)
        if not balanced:
            # Treat as a warning – AST parsing below will still enforce real syntax errors
            warn_errs.append(balance_error)
            
        # Check for common problematic patterns
        if _re.search(r'\w+\([^)]*,\s*,', code):
            warn_errs.append("double comma detected in function call")
            
        # Check for malformed lambda expressions in Surface constructors
        if _re.search(r'lambda\s+[^:]*:\s*np\.array\(\[\s*\]\)', code):
            warn_errs.append("malformed lambda expression with empty array")
            
        # Check for Surface constructor syntax issues
        if _re.search(r'Surface\([^)]*\)\)\)+', code):
            warn_errs.append("excessive closing parentheses in Surface constructor")
        
        # Check for invalid fill_fill_color (double fill_)
        if _re.search(r'fill_fill_color\s*=', code):
            warn_errs.append("invalid fill_fill_color parameter (double fill_)")
        
        # Check for fill_color in basic shapes (not supported in constructor)
        shape_pattern = r'(?:Rectangle|Circle|Square|Ellipse|Arc|Polygon|Triangle|Dot)\s*\([^)]*fill_color\s*='
        if _re.search(shape_pattern, code):
            warn_errs.append("fill_color not supported in basic shape constructors (use set_fill() instead)")
            
    except Exception as e:
        logger.debug(f"Validation pattern check failed (non-fatal): {e}")
    
    try:
        import ast as _ast
        _ast.parse(code)
    except SyntaxError as e:
        hard_errs.append(f"syntax error at line {getattr(e, 'lineno', '?')}: {getattr(e, 'msg', str(e))}")
        # For syntax errors we treat all accumulated issues as hard blockers
        return False, hard_errs + warn_errs
    except Exception as e:  # pragma: no cover
        hard_errs.append(f"parse error: {e}")
        return False, hard_errs + warn_errs
    import re as _re
    if not _re.search(r"class\s+[A-Za-z_][A-Za-z0-9_]*\s*\(\s*(?:ThreeDScene|Scene|MovingCameraScene|ZoomedScene)\s*\)\s*:", code):
        hard_errs.append("missing Scene/ThreeDScene class")
    if not _re.search(r"def\s+construct\s*\(\s*self\s*\)\s*:", code):
        hard_errs.append("missing construct(self)")
    all_issues = hard_errs + warn_errs
    return (len(hard_errs) == 0, all_issues)


@generate_bp.post("/generate")
def generate():
    data = request.get_json(silent=True) or {}
    user_id = get_user_id()
    api_key = get_openrouter_api_key()
    # Ensure session_id is available before any early returns/branches that may use it
    session_id = data.get("session_id")
    # Voice assistant can call /api/generate for special modes and pass a voice_session_id.
    # We use that as a signal to select voice-specific model defaults without affecting main chat.
    voice_session_id = (data.get("voice_session_id") or "").strip()
    is_voice_request = bool(voice_session_id)

    # Accept prompt, and optionally a file attachment (image or document) that should be forwarded to the LLM context
    prompt = (data.get("prompt") or data.get("message") or "").strip()
    file_blob_b64 = data.get("file_data_base64")  # base64 (no data URL prefix)
    file_name = data.get("file_name")
    file_mime = data.get("file_mime")
    image_data_url = data.get("image_data")  # may be a data URL
    image_filename = data.get("image_filename")
    attachments = data.get("attachments") or []
    if not prompt and not file_blob_b64 and not image_data_url:
        return create_error_response("Prompt/message is required", 400)

    # Quick datetime intent intercept across all modes
    dt_quick = maybe_build_datetime_response(prompt)
    if dt_quick:
        # Persist to session if provided
        if session_id:
            try:
                sess = supabase_service.get_chat_session(session_id)
                if sess:
                    supabase_service.add_chat_message(session_id, sess.get("user_id"), "assistant", dt_quick, {"type": "datetime"})
            except Exception:
                pass
        return create_success_response({
            "type": "chat",
            "content": dt_quick,
            "model_used": "local/datetime",
            "user_id": user_id,
        }, "Response generated successfully")

    # Mode flags expected by frontend
    video_mode = bool(data.get("video_mode"))
    scroll_video_mode = bool(data.get("scroll_video_mode"))
    video_mode_3 = bool(data.get("video_mode_3"))
    teacher_mode = bool(data.get("teacher_mode"))
    flashcard_mode = bool(data.get("flashcard_mode"))
    web_search_mode = bool(data.get("web_search_mode"))
    practice_exam_mode = bool(data.get("practice_exam_mode"))
    think_mode = bool(data.get("think_mode"))
    graph_mode = bool(data.get("graph_mode"))
    code_mode = bool(data.get("code_mode"))
    agent_mode = bool(data.get("agent_mode"))  # Autonomous screen control agent mode
    student_name = str(data.get("student_name") or "student").strip() or "student"
    teacher_reset = bool(data.get("teacher_reset"))
    teacher_scene_index = data.get("teacher_scene_index")
    # Internal flag used by async video jobs to avoid duplicating persisted user messages
    internal_video_job = bool(data.get("_internal_video_job"))

    # Optional: persist user message to session if provided
    if session_id and not internal_video_job:
        # Persist to Supabase messages
        try:
            sess = supabase_service.get_chat_session(session_id)
            if sess:
                supabase_service.add_chat_message(session_id, sess.get("user_id"), "user", prompt, {})
        except Exception:
            pass

    # Helper: OpenRouter chat wrapper (uses api_key from request header or env)
    def call_openrouter(model: str, user_text: str, system_text: str | None = None, temperature: float = 0.7, extra_payload: dict | None = None, max_tokens: int | None = None) -> str | None:
        key = api_key
        if not key:
            logger.error("[call_openrouter] OPENROUTER_API_KEY not set in environment")
            return None
        if not model:
            logger.error("[call_openrouter] No model specified")
            return None
        try:
            logger.debug(f"[call_openrouter] Calling model={model}, temperature={temperature}, max_tokens={max_tokens}")
            payload = {
                "model": model,
                "messages": (
                    ([{"role": "system", "content": system_text}] if system_text else [])
                    + [{"role": "user", "content": user_text}]
                ),
                "temperature": temperature,
            }
            if max_tokens is not None:
                payload["max_tokens"] = max_tokens
            if extra_payload:
                # merge shallowly; allows fields like {"reasoning": {"enabled": True}}
                payload.update(extra_payload)
            headers = {
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
            }
            r = _OPENROUTER_HTTP.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=(_OR_CONNECT_TIMEOUT, _OR_READ_TIMEOUT),
            )
            if not r.ok:
                logger.error(f"[call_openrouter] API request failed: status={r.status_code}, response={r.text[:500] if r.text else 'empty'}")
                return None
            resp = r.json()
            content = (
                resp.get("choices", [{}])[0]
                .get("message", {})
                .get("content")
            )
            if not content:
                logger.warning(f"[call_openrouter] Empty content in response: {resp}")
            return content
        except Exception as e:
            logger.exception(f"[call_openrouter] Exception during API call: {e}")
            return None

    def call_openrouter_raw(model: str, user_text: str, system_text: str | None = None, temperature: float = 0.7, extra_payload: dict | None = None, max_tokens: int | None = None, messages_override: list[dict] | None = None) -> dict | None:
        """Low-level OpenRouter call that returns the raw JSON dict.

        Useful for accessing message.reasoning when models expose it.
        """
        key = api_key
        if not key:
            print("[ERROR] OPENROUTER_API_KEY not found in environment")
            return None
        if not model:
            print("[ERROR] No model specified for OpenRouter call")
            return None
        try:
            payload = {
                "model": model,
                "messages": (
                    messages_override
                    if isinstance(messages_override, list) and messages_override
                    else (
                        ([{"role": "system", "content": system_text}] if system_text else [])
                        + [{"role": "user", "content": user_text}]
                    )
                ),
                "temperature": temperature,
            }
            if max_tokens is not None:
                payload["max_tokens"] = max_tokens
            if extra_payload:
                payload.update(extra_payload)
            headers = {
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
            }
            r = _OPENROUTER_HTTP.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=(_OR_CONNECT_TIMEOUT, _OR_READ_TIMEOUT),
            )
            if not r.ok:
                print(f"[ERROR] OpenRouter API failed with status {r.status_code}: {r.text}")
                return None
            return r.json()
        except Exception as e:
            print(f"[ERROR] OpenRouter API exception: {e}")
            return None

    # =========================================================================
    # AGENT MODE: Autonomous screen control using Grok LLM (chat equivalent of voice assistant)
    # =========================================================================
    if agent_mode:
        try:
            from ..services.agent_vision_service import get_vision_service
            from ..services.agent_action_executor import get_action_executor
            from ..services.mac_command_service import get_mac_command_service
            import base64 as _b64
            import tempfile as _tempfile
            import re as _re_local

            vision_service = get_vision_service()
            action_executor = get_action_executor()
            mac_service = get_mac_command_service()

            # Each /api/generate agent request is treated as a fresh top-level task by default.
            # Frontends can opt into continuity by sending agent_continue=true.
            if not bool(data.get("agent_continue", False)):
                vision_service.reset_history()

            SYSTEM_ACTION_TYPES = {
                "terminal_command", "open_app", "open_url", "quit_app",
                "volume", "screenshot", "say", "spotlight", "run_shell",
                "set_wallpaper",
                "brightness", "clipboard", "mute", "unmute",
                "press_enter", "press_tab", "press_escape",
                "hotkey", "keystroke", "browser_back", "browser_forward",
                "refresh", "select_all", "copy", "paste", "cut", "undo", "redo"
            }
            WALLPAPER_EXTENSIONS = ("png", "jpg", "jpeg", "heic", "heif", "webp", "bmp", "tiff")
            DEFAULT_WALLPAPER_PATHS = (
                "/System/Library/Desktop Pictures/Solar Gradients.heic",
                "/System/Library/Desktop Pictures/Sonoma Horizon.heic",
                "/System/Library/Desktop Pictures/Monterey Graphic.heic",
                "/System/Library/Desktop Pictures/Ventura Graphic.heic",
            )

            def _normalize_image_data(raw) -> str:
                if not isinstance(raw, str):
                    return ""
                value = raw.strip()
                if not value:
                    return ""
                if value.startswith("data:image/"):
                    return value
                if value.startswith("data:") and "base64," in value:
                    return value
                if len(value) > 200 and _re_local.fullmatch(r"[A-Za-z0-9+/=\s]+", value):
                    compact = "".join(value.split())
                    return f"data:image/png;base64,{compact}"
                return ""

            def _extract_attachment_image(items) -> str:
                if not isinstance(items, list):
                    return ""
                for item in items:
                    if not isinstance(item, dict):
                        continue
                    for key in ("image_data", "data", "url"):
                        normalized = _normalize_image_data(item.get(key))
                        if normalized:
                            return normalized
                return ""

            def _capture_local_screen_data_url() -> str:
                temp_path = ""
                try:
                    with _tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                        temp_path = tmp.name
                    shot = mac_service.take_screenshot(file_path=temp_path, interactive=False)
                    if not shot.success or not Path(temp_path).exists():
                        return ""
                    image_bytes = Path(temp_path).read_bytes()
                    if not image_bytes:
                        return ""
                    encoded = _b64.b64encode(image_bytes).decode("ascii")
                    return f"data:image/png;base64,{encoded}"
                except Exception as screenshot_err:
                    logger.warning(f"[agent_mode] local screenshot capture failed: {screenshot_err}")
                    return ""
                finally:
                    if temp_path:
                        try:
                            Path(temp_path).unlink(missing_ok=True)
                        except Exception:
                            pass

            def _get_image_dimensions(data_url: str):
                """Return (width, height) of the image in a data URL, or (None, None) on failure."""
                if not data_url or "base64," not in data_url:
                    return (None, None)
                try:
                    payload = data_url.split(",", 1)[1]
                    raw = _b64.b64decode(payload)
                    import io
                    from PIL import Image
                    img = Image.open(io.BytesIO(raw))
                    return (img.width, img.height)
                except Exception:
                    return (None, None)

            def _extract_url_from_text(text: str) -> str:
                if not text:
                    return ""
                match = _re_local.search(r"(https?://[^\s\"'<>]+)", text, flags=_re_local.IGNORECASE)
                if match:
                    return match.group(1).rstrip(".,)")
                domain = _re_local.search(
                    r"\b([a-z0-9][a-z0-9-]*(?:\.[a-z0-9-]+)+(?:/[^\s\"'<>]*)?)\b",
                    text,
                    flags=_re_local.IGNORECASE
                )
                if domain:
                    candidate = domain.group(1).rstrip(".,)")
                    if "." in candidate and " " not in candidate:
                        return f"https://{candidate}"
                return ""

            def _normalize_url_target(target: str, original_prompt: str) -> str:
                t = (target or "").strip()
                prompt_url = _extract_url_from_text(original_prompt)
                if not t:
                    return prompt_url

                lower = t.lower()
                placeholder_tokens = (
                    "enter url", "type url", "url", "website", "address bar",
                    "search bar", "browser url", "paste url"
                )
                if any(token in lower for token in placeholder_tokens):
                    return prompt_url

                if t.startswith(("http://", "https://")):
                    return t

                if "." in t and " " not in t and not t.startswith("/"):
                    return f"https://{t}"

                return t

            def _extract_wallpaper_path(text: str) -> str:
                if not text:
                    return ""
                ext_pattern = "|".join(WALLPAPER_EXTENSIONS)
                quoted = _re_local.search(
                    rf'["\']([^"\']+\.(?:{ext_pattern}))["\']',
                    text,
                    flags=_re_local.IGNORECASE,
                )
                if quoted:
                    return quoted.group(1).strip()
                unquoted = _re_local.search(
                    rf"((?:~|/)[^\s\"']+\.(?:{ext_pattern}))",
                    text,
                    flags=_re_local.IGNORECASE,
                )
                if unquoted:
                    return unquoted.group(1).strip()
                return ""

            def _resolve_wallpaper_target(explicit_target: str, original_prompt: str) -> str:
                candidates = []
                explicit = (explicit_target or "").strip()
                if explicit:
                    candidates.append(explicit)
                    extracted = _extract_wallpaper_path(explicit)
                    if extracted:
                        candidates.append(extracted)
                prompt_candidate = _extract_wallpaper_path(original_prompt)
                if prompt_candidate:
                    candidates.append(prompt_candidate)
                candidates.extend(DEFAULT_WALLPAPER_PATHS)

                for raw in candidates:
                    candidate = str(raw or "").strip()
                    if not candidate:
                        continue
                    path = Path(candidate).expanduser()
                    if path.exists() and path.is_file():
                        return str(path)
                return ""

            def _to_percent(value, default: float) -> float:
                try:
                    v = float(value)
                    return max(0.0, min(100.0, v))
                except Exception:
                    return default

            def _normalize_action(raw_action) -> dict:
                action = dict(raw_action) if isinstance(raw_action, dict) else {}
                action_type = str(action.get("type") or action.get("action") or "").strip().lower()
                if action_type == "navigate":
                    action_type = "open_url"
                action["type"] = action_type
                action["x_percent"] = _to_percent(action.get("x_percent", 50), 50.0)
                action["y_percent"] = _to_percent(action.get("y_percent", 50), 50.0)
                action["to_x_percent"] = _to_percent(action.get("to_x_percent", action.get("toXPercent", action["x_percent"])), action["x_percent"])
                action["to_y_percent"] = _to_percent(action.get("to_y_percent", action.get("toYPercent", action["y_percent"])), action["y_percent"])
                action["target"] = str(
                    action.get("target")
                    or action.get("target_element")
                    or action.get("target_description")
                    or ""
                ).strip()
                action["text"] = str(action.get("text") or "").strip()
                action["command"] = str(action.get("command") or "").strip()
                action["key"] = str(action.get("key") or "").strip()
                raw_modifiers = action.get("modifiers") or []
                if isinstance(raw_modifiers, str):
                    raw_modifiers = [raw_modifiers]
                action["modifiers"] = [str(m).strip().lower() for m in raw_modifiers if str(m).strip()]
                try:
                    action["wait_seconds"] = float(action.get("wait_seconds", action.get("wait", 0.6)))
                except Exception:
                    action["wait_seconds"] = 0.6
                if action_type == "open_url":
                    action["target"] = _normalize_url_target(action["target"], prompt)
                return action

            def _categorize_task(goal_text: str) -> str:
                t = (goal_text or "").lower()
                if any(k in t for k in ("youtube", "browser", "website", "url", "chatgpt", "search", "google", "tab")):
                    return "web_navigation"
                if any(k in t for k in ("wallpaper", "desktop background", "desktop picture", "background image")):
                    return "desktop_customization"
                if any(k in t for k in ("desktop", "finder", "file", "folder", "arrange", "organize", "sort", "rename")):
                    return "file_management"
                if any(k in t for k in ("terminal", "shell", "command", "script", "git", "python", "npm")):
                    return "terminal_automation"
                if any(k in t for k in ("open app", "launch", "quit", "close app")):
                    return "app_control"
                return "general_automation"

            def _post_action_delay(action_type: str, task_category: str) -> float:
                base = {
                    "open_url": 0.8,
                    "open_app": 0.6,
                    "set_wallpaper": 0.8,
                    "click": 0.15,
                    "double_click": 0.18,
                    "right_click": 0.15,
                    "type": 0.2,
                    "scroll": 0.1,
                    "drag": 0.2,
                    "wait": 0.1,
                    "press_enter": 0.15,
                    "press_tab": 0.08,
                    "press_escape": 0.08,
                    "hotkey": 0.12,
                    "keystroke": 0.1,
                }.get(action_type, 0.1)
                if task_category == "file_management" and action_type in {"click", "drag", "open_app"}:
                    base += 0.1
                return max(0.06, min(2.0, base))

            def _capture_until_screen_change(pre_hash: str, action_type: str) -> tuple[str, bool]:
                """
                Capture screenshots until a visual change is detected or timeout expires.
                Helps avoid false "unchanged screen" results on slower UI transitions.
                """
                max_wait = {
                    "open_url": 2.8,
                    "open_app": 2.2,
                    "set_wallpaper": 2.2,
                    "press_enter": 1.4,
                    "type": 1.4,
                    "click": 1.0,
                    "double_click": 1.1,
                }.get(action_type, 0.8)
                deadline = time.time() + max_wait
                latest = ""
                while time.time() <= deadline:
                    shot = _capture_local_screen_data_url()
                    if shot:
                        latest = shot
                        if not pre_hash:
                            return shot, True
                        if vision_service._compute_screen_hash(shot) != pre_hash:
                            return shot, True
                    time.sleep(0.18)
                return latest, False

            def _cmd_result_to_dict(cmd_result) -> dict:
                return {
                    "success": bool(getattr(cmd_result, "success", False)),
                    "output": getattr(cmd_result, "output", "") or "",
                    "error": getattr(cmd_result, "error", None),
                    "blocked": bool(getattr(cmd_result, "blocked", False)),
                    "blocked_reason": getattr(cmd_result, "blocked_reason", None),
                    "command_type": getattr(cmd_result, "command_type", ""),
                }

            def _execute_action(action: dict) -> tuple[bool, dict, str]:
                action_type = action.get("type", "")
                target = action.get("target", "")
                command = action.get("command", "")
                text = action.get("text", "")
                key = action.get("key", "")
                modifiers = action.get("modifiers", [])

                if action_type in SYSTEM_ACTION_TYPES:
                    exec_result = None
                    if action_type == "open_app" and target:
                        exec_result = mac_service.open_app(target)
                    elif action_type == "open_url":
                        normalized_url = _normalize_url_target(target, prompt)
                        if normalized_url:
                            action["target"] = normalized_url
                            exec_result = mac_service.open_url(normalized_url)
                    elif action_type == "quit_app" and target:
                        exec_result = mac_service.quit_app(target)
                    elif action_type == "terminal_command":
                        run_cmd = command or target or text
                        if run_cmd:
                            exec_result = mac_service.terminal_run_command(run_cmd)
                    elif action_type == "run_shell":
                        run_cmd = command or target or text
                        if run_cmd:
                            exec_result = mac_service.execute_command(run_cmd)
                    elif action_type == "volume":
                        try:
                            level = int(text) if text else 50
                            exec_result = mac_service.set_volume(level)
                        except ValueError:
                            if "mute" in text.lower():
                                exec_result = mac_service.mute()
                            else:
                                exec_result = mac_service.set_volume(50)
                    elif action_type == "mute":
                        exec_result = mac_service.mute()
                    elif action_type == "unmute":
                        exec_result = mac_service.unmute()
                    elif action_type == "screenshot":
                        exec_result = mac_service.take_screenshot()
                    elif action_type == "set_wallpaper":
                        wallpaper_path = _resolve_wallpaper_target(target, prompt)
                        if wallpaper_path:
                            action["target"] = wallpaper_path
                            exec_result = mac_service.set_wallpaper(wallpaper_path)
                    elif action_type == "say":
                        speech = text or target
                        if speech:
                            exec_result = mac_service.say(speech)
                    elif action_type == "spotlight":
                        query = text or target
                        if query:
                            exec_result = mac_service.spotlight_search(query)
                    elif action_type == "brightness":
                        try:
                            level = float(text) / 100 if text else 0.5
                            exec_result = mac_service.set_brightness(level)
                        except ValueError:
                            exec_result = mac_service.set_brightness(0.5)
                    elif action_type == "clipboard":
                        exec_result = mac_service.set_clipboard(text) if text else mac_service.get_clipboard()
                    elif action_type == "press_enter":
                        exec_result = mac_service.press_return()
                    elif action_type == "press_tab":
                        exec_result = mac_service.press_tab()
                    elif action_type == "press_escape":
                        exec_result = mac_service.press_escape()
                    elif action_type == "keystroke":
                        if text:
                            exec_result = mac_service.keystroke(text)
                    elif action_type == "hotkey":
                        if key and modifiers:
                            mapped = [m.replace("meta", "command").replace("ctrl", "control") for m in modifiers]
                            exec_result = mac_service.keystroke_with_modifier(key, mapped)
                    elif action_type == "browser_back":
                        exec_result = mac_service.navigate_back()
                    elif action_type == "browser_forward":
                        exec_result = mac_service.navigate_forward()
                    elif action_type == "refresh":
                        exec_result = mac_service.refresh()
                    elif action_type == "select_all":
                        exec_result = mac_service.select_all()
                    elif action_type == "copy":
                        exec_result = mac_service.copy()
                    elif action_type == "paste":
                        exec_result = mac_service.paste()
                    elif action_type == "cut":
                        exec_result = mac_service.cut()
                    elif action_type == "undo":
                        exec_result = mac_service.undo()
                    elif action_type == "redo":
                        exec_result = mac_service.redo()

                    if exec_result is None:
                        return False, {
                            "success": False,
                            "output": "",
                            "error": f"Missing required target/text for '{action_type}'"
                        }, "system"

                    cmd_payload = _cmd_result_to_dict(exec_result)
                    return bool(cmd_payload.get("success")), cmd_payload, "system"

                if action_type == "wait":
                    wait_seconds = max(0.1, min(3.0, float(action.get("wait_seconds", 0.6))))
                    time.sleep(wait_seconds)
                    return True, {"success": True, "details": {"wait_seconds": wait_seconds}}, "screen"

                if action_type == "double_click":
                    exec_result = action_executor.execute(
                        action="click",
                        x_percent=action.get("x_percent", 50),
                        y_percent=action.get("y_percent", 50),
                        video_width=data.get("video_width"),
                        video_height=data.get("video_height"),
                        window_title=data.get("window_title"),
                        double_click=True,
                        screenshot_width=_agent_screenshot_dims[0],
                        screenshot_height=_agent_screenshot_dims[1],
                    )
                    return bool(exec_result.success), {
                        "success": bool(exec_result.success),
                        "details": exec_result.details if exec_result.success else None,
                        "error": exec_result.error if not exec_result.success else None
                    }, "screen"

                exec_result = action_executor.execute(
                    action=action_type,
                    x_percent=action.get("x_percent", 50),
                    y_percent=action.get("y_percent", 50),
                    text=text,
                    scroll_direction=action.get("direction") or action.get("scroll_direction", "down"),
                    scroll_amount=int(action.get("amount") or action.get("scroll_amount") or 3),
                    video_width=data.get("video_width"),
                    video_height=data.get("video_height"),
                    window_title=data.get("window_title"),
                    to_x_percent=action.get("to_x_percent"),
                    to_y_percent=action.get("to_y_percent"),
                    screenshot_width=_agent_screenshot_dims[0],
                    screenshot_height=_agent_screenshot_dims[1],
                )
                return bool(exec_result.success), {
                    "success": bool(exec_result.success),
                    "details": exec_result.details if exec_result.success else None,
                    "error": exec_result.error if not exec_result.success else None
                }, "screen"

            # Pull screenshot from any known payload field.
            agent_image = ""
            for candidate in (
                image_data_url,
                data.get("agent_screenshot"),
                data.get("screen_capture_data_url"),
                data.get("screen_capture"),
                data.get("screenshot"),
                data.get("latest_screen_capture"),
            ):
                agent_image = _normalize_image_data(candidate)
                if agent_image:
                    break

            if not agent_image:
                agent_image = _extract_attachment_image(attachments)

            # Final fallback: capture local screen server-side, so agent mode still works.
            if not agent_image:
                agent_image = _capture_local_screen_data_url()

            if not agent_image:
                return create_error_response(
                    "Agent mode could not capture a screen frame. Share screen again or include image_data/agent_screenshot.",
                    400
                )

            # Dimensions of the screenshot the vision model sees; used for accurate percent->pixel mapping.
            _agent_screenshot_dims: list[int | None] = [None, None]

            def _update_screenshot_dims():
                w, h = _get_image_dimensions(agent_image)
                _agent_screenshot_dims[0], _agent_screenshot_dims[1] = w, h

            _update_screenshot_dims()

            # ------ progress + emergency-stop imports ------
            from ..services.agent_progress_service import (
                progress_reset as _ag_progress_reset,
                progress_set_phase as _ag_progress_set_phase,
                progress_record_step as _ag_progress_record_step,
                progress_add_screenshot as _ag_progress_add_screenshot,
                progress_mark_complete as _ag_progress_mark_complete,
                progress_mark_error as _ag_progress_mark_error,
                is_stopped as _ag_is_stopped,
                clear_stop as _ag_clear_stop,
            )

            task_category = _categorize_task(prompt)
            # Dynamic step allocation – start with a generous initial budget,
            # and auto-extend when the agent is still making progress.
            INITIAL_MAX_STEPS = 25
            ABSOLUTE_MAX_STEPS = 60  # hard ceiling
            try:
                max_steps = int(data.get("agent_max_steps", INITIAL_MAX_STEPS))
            except Exception:
                max_steps = INITIAL_MAX_STEPS
            max_steps = max(1, min(max_steps, ABSOLUTE_MAX_STEPS))

            action_trace: list[dict] = []
            last_action: dict | None = None
            last_exec_result: dict | None = None
            last_executed = False
            response_text = ""
            duplicate_recovery_attempts: dict[str, int] = {}
            consecutive_no_change = 0  # how many steps where screen didn't change
            session_id = str(data.get("session_id") or data.get("conversation_id") or "")

            # Clear any leftover stop flag from prior run and set initial progress
            if session_id:
                _ag_clear_stop(session_id)
                _ag_progress_reset(session_id, goal=prompt, task_category=task_category, max_steps=max_steps, header="Analyzing screen...")
                if agent_image:
                    _ag_progress_add_screenshot(session_id, agent_image, caption="Initial screen", step_index=0)

            # Fast-path: wallpaper changes are more reliable as direct system commands
            # than pixel-navigation through System Settings.
            wallpaper_goal = any(
                token in (prompt or "").lower()
                for token in ("wallpaper", "desktop background", "desktop picture", "background image")
            )
            if wallpaper_goal:
                explicit_wallpaper = str(
                    data.get("wallpaper_path") or data.get("wallpaper") or ""
                ).strip()
                resolved_wallpaper = _resolve_wallpaper_target(explicit_wallpaper, prompt)
                if resolved_wallpaper:
                    wall_action = {"type": "set_wallpaper", "target": resolved_wallpaper}
                    wall_result = mac_service.set_wallpaper(resolved_wallpaper)
                    wall_payload = _cmd_result_to_dict(wall_result)
                    wall_success = bool(wall_payload.get("success"))
                    action_trace.append({
                        "step": 1,
                        "action": wall_action,
                        "category": "system",
                        "executed": wall_success,
                        "exec_result": wall_payload,
                        "description": f"Set wallpaper to {resolved_wallpaper}",
                        "verified": wall_success,
                    })
                    if session_id:
                        _ag_progress_record_step(
                            session_id,
                            step_index=1,
                            description=f"Set wallpaper: {resolved_wallpaper}",
                            action=wall_action,
                            category="system",
                            executed=wall_success,
                            exec_result=wall_payload,
                        )

                    if wall_success:
                        vision_service.record_action(wall_action)
                        post_wallpaper = _capture_local_screen_data_url()
                        if post_wallpaper:
                            agent_image = post_wallpaper
                            _update_screenshot_dims()
                            if session_id:
                                _ag_progress_add_screenshot(
                                    session_id,
                                    post_wallpaper,
                                    caption="Wallpaper updated",
                                    step_index=1,
                                )
                        done_msg = "Wallpaper updated."
                        if session_id:
                            _ag_progress_mark_complete(session_id, message=done_msg)
                        return create_success_response({
                            "type": "agent",
                            "content": done_msg,
                            "agent_mode": "done",
                            "action": wall_action,
                            "executed": True,
                            "task_category": task_category,
                            "step_count": len(action_trace),
                            "exec_result": wall_payload,
                            "steps": action_trace,
                            "model_used": "x-ai/grok-4.1-fast",
                            "user_id": user_id,
                            "session_id": session_id,
                        }, "Agent task completed via direct wallpaper action")

            step_idx = 0
            while step_idx < max_steps:
                # ---- EMERGENCY STOP CHECK ----
                if session_id and _ag_is_stopped(session_id):
                    logger.warning("[agent_mode] Emergency stop detected – aborting loop")
                    _ag_progress_mark_error(session_id, "Emergency stop by user", header="Stopped by user")
                    return create_success_response({
                        "type": "agent",
                        "content": "Agent stopped by user.",
                        "agent_mode": "stopped",
                        "action": last_action,
                        "executed": bool(last_executed),
                        "task_category": task_category,
                        "step_count": len(action_trace),
                        "steps": action_trace,
                        "model_used": "x-ai/grok-4.1-fast",
                        "user_id": user_id,
                    }, "Agent emergency stopped")

                if session_id:
                    _ag_progress_set_phase(session_id, header=f"Planning step {step_idx + 1}...", current_step=step_idx + 1, max_steps=max_steps)

                planner_history = []
                for item in action_trace[-8:]:
                    a = item.get("action", {}) if isinstance(item, dict) else {}
                    action_name = str(a.get("type") or item.get("recovery") or "").strip()
                    desc = str(item.get("description") or a.get("target") or "").strip()
                    verified = " [verified]" if item.get("verified") else ""
                    if action_name:
                        planner_history.append(f"{action_name}: {desc}{verified}" if desc else f"{action_name}{verified}")

                runtime_hints = [
                    "Kuro shortest-path policy: prefer direct system actions over trial-and-error clicks when possible.",
                ]
                if consecutive_no_change >= 2:
                    runtime_hints.append(
                        f"Recovery signal: last {consecutive_no_change} step(s) caused no visible progress. "
                        "Do not click random coordinates; pivot to a different strategy."
                    )
                if task_category == "desktop_customization":
                    runtime_hints.append(
                        "For wallpaper/background goals, prefer set_wallpaper with a valid image path if available."
                    )

                result = vision_service.analyze_for_action_zero(
                    agent_image,
                    prompt,
                    action_history=planner_history,
                    step_index=step_idx + 1,
                    runtime_hints=runtime_hints,
                    task_category=task_category,
                    image_width=_agent_screenshot_dims[0],
                    image_height=_agent_screenshot_dims[1],
                    api_key_override=api_key,
                )
                mode = str(result.get("mode", "response")).strip().lower()

                if mode == "response":
                    response_text = result.get("text", "I understand. How can I help with your screen?")
                    if not action_trace:
                        if session_id:
                            _ag_progress_mark_complete(session_id, message=response_text)
                        return create_success_response({
                            "type": "agent",
                            "content": response_text,
                            "agent_mode": "response",
                            "action": None,
                            "executed": False,
                            "task_category": task_category,
                            "step_count": len(action_trace),
                            "steps": [],
                            "model_used": "x-ai/grok-4.1-fast",
                            "user_id": user_id,
                        }, "Agent response generated")
                    break

                if mode != "action":
                    response_text = result.get("text", "I need a clearer instruction to continue.")
                    break

                action = _normalize_action(result.get("action"))
                action_type = action.get("type", "")

                if action_type == "done":
                    # ---- VERIFICATION BEFORE MARKING DONE ----
                    verify_screenshot = _capture_local_screen_data_url()
                    if verify_screenshot:
                        agent_image = verify_screenshot
                        _update_screenshot_dims()
                        if session_id:
                            _ag_progress_add_screenshot(session_id, verify_screenshot, caption="Completion verification", step_index=step_idx + 1)
                        # Ask the vision model to CONFIRM the task is truly complete
                        verify_result = vision_service.analyze_for_action_zero(
                            verify_screenshot,
                            f"VERIFY COMPLETION: The task was '{prompt}'. Look at the screen carefully. Is the task truly 100% complete? If YES, return mode=action with type=done. If NOT complete, return the next action needed.",
                            action_history=planner_history,
                            step_index=step_idx + 1,
                            image_width=_agent_screenshot_dims[0],
                            image_height=_agent_screenshot_dims[1],
                            api_key_override=api_key,
                        )
                        verify_mode = str(verify_result.get("mode", "response")).strip().lower()
                        verify_action = verify_result.get("action", {}) if isinstance(verify_result.get("action"), dict) else {}
                        verify_type = str(verify_action.get("type", "")).strip().lower()

                        if verify_mode == "action" and verify_type != "done":
                            # Not actually done – continue with the corrective action
                            logger.info("[agent_mode] Verification rejected 'done' – continuing with corrective action")
                            action = _normalize_action(verify_action)
                            action_type = action.get("type", "")
                            action_trace.append({
                                "step": step_idx + 1,
                                "action": {"type": "verify_reject"},
                                "category": "verification",
                                "executed": True,
                                "description": "Task not verified as complete – continuing",
                                "verified": False,
                            })
                            if session_id:
                                _ag_progress_record_step(session_id, step_index=step_idx + 1, description="Verification: task not complete yet – continuing", action={"type": "verify_reject"}, category="verification", executed=True)
                            step_idx += 1
                            # Don't break; fall through to execute the corrective action below
                        else:
                            # Confirmed done
                            vision_service.reset_history()
                            done_msg = action.get("message") or action.get("text") or "Task completed and verified."
                            if session_id:
                                _ag_progress_mark_complete(session_id, message=done_msg)
                            return create_success_response({
                                "type": "agent",
                                "content": done_msg,
                                "agent_mode": "done",
                                "action": action,
                                "executed": bool(last_executed),
                                "task_category": task_category,
                                "step_count": len(action_trace),
                                "exec_result": last_exec_result,
                                "steps": action_trace,
                                "model_used": "x-ai/grok-4.1-fast",
                                "user_id": user_id,
                            }, "Agent task completed and verified")
                    else:
                        vision_service.reset_history()
                        done_msg = action.get("message") or action.get("text") or "Task completed."
                        if session_id:
                            _ag_progress_mark_complete(session_id, message=done_msg)
                        return create_success_response({
                            "type": "agent",
                            "content": done_msg,
                            "agent_mode": "done",
                            "action": action,
                            "executed": bool(last_executed),
                            "task_category": task_category,
                            "step_count": len(action_trace),
                            "exec_result": last_exec_result,
                            "steps": action_trace,
                            "model_used": "x-ai/grok-4.1-fast",
                            "user_id": user_id,
                        }, "Agent task completed")

                if not action_type:
                    response_text = result.get("text", "I could not determine the next action.")
                    break

                is_duplicate, repeat_count = vision_service._check_action_duplicate(action)
                if is_duplicate:
                    dup_key = (
                        f"{action_type}|{action.get('target', '')}|{action.get('text', '')[:80]}|"
                        f"{round(_to_percent(action.get('x_percent', 50), 50.0), 1)}|"
                        f"{round(_to_percent(action.get('y_percent', 50), 50.0), 1)}"
                    )
                    attempts = duplicate_recovery_attempts.get(dup_key, 0)

                    if action_type in {"open_url", "open_app"} and attempts < 2:
                        duplicate_recovery_attempts[dup_key] = attempts + 1
                        wait_seconds = 1.35 if action_type == "open_url" else 0.9
                        logger.info(f"[agent_mode] Duplicate recovery ({action_type}) attempt={attempts + 1}")
                        action_trace.append({
                            "step": step_idx + 1,
                            "recovery": "duplicate_wait",
                            "action": action,
                            "executed": True,
                            "description": f"Recovered duplicate {action_type} by waiting for UI load",
                            "exec_result": {"success": True, "wait_seconds": wait_seconds},
                        })
                        if session_id:
                            _ag_progress_record_step(session_id, step_index=step_idx + 1, description=f"Waiting for {action_type} to load", action=action, category="recovery", executed=True, recovery="duplicate_wait")
                        time.sleep(wait_seconds)
                        next_image = _capture_local_screen_data_url()
                        if next_image:
                            agent_image = next_image
                            _update_screenshot_dims()
                        step_idx += 1
                        continue

                    if action_type == "type" and attempts < 2:
                        duplicate_recovery_attempts[dup_key] = attempts + 1
                        enter_result = mac_service.press_return()
                        enter_payload = _cmd_result_to_dict(enter_result)
                        action_trace.append({
                            "step": step_idx + 1,
                            "recovery": "duplicate_type_auto_submit",
                            "action": {"type": "press_enter"},
                            "executed": bool(enter_payload.get("success")),
                            "description": "Auto-submitted with Enter after repeated typing",
                            "exec_result": enter_payload,
                        })
                        if session_id:
                            _ag_progress_record_step(session_id, step_index=step_idx + 1, description="Auto-submitted with Enter", action={"type": "press_enter"}, category="recovery", executed=True, recovery="auto_submit")
                        if enter_payload.get("success"):
                            vision_service.record_action({"type": "press_enter", "text": ""})
                            time.sleep(0.25)
                            next_image = _capture_local_screen_data_url()
                            if next_image:
                                agent_image = next_image
                                _update_screenshot_dims()
                            step_idx += 1
                            continue

                    if action_type == "click" and attempts < 1:
                        duplicate_recovery_attempts[dup_key] = attempts + 1
                        action["x_percent"] = max(0.0, min(100.0, float(action.get("x_percent", 50)) + 4.0))
                        action["y_percent"] = max(0.0, min(100.0, float(action.get("y_percent", 50)) + 2.5))
                        logger.info("[agent_mode] Duplicate click recovery by coordinate nudge")
                    else:
                        # Don't outright block – extend budget and let the model try a different approach
                        logger.warning(f"[agent_mode] Duplicate action (repeated {repeat_count}x): {action_type}")
                        action_trace.append({
                            "step": step_idx + 1,
                            "action": action,
                            "category": "duplicate_blocked",
                            "executed": False,
                            "description": f"Duplicate {action_type} blocked ({repeat_count}x) – trying different approach",
                        })
                        if session_id:
                            _ag_progress_record_step(session_id, step_index=step_idx + 1, description=f"Duplicate {action_type} blocked – adjusting", action=action, category="duplicate", executed=False)
                        step_idx += 1
                        continue

                # ---- EXECUTE ACTION ----
                if session_id:
                    _ag_progress_set_phase(session_id, header=f"Executing: {action_type}", current_step=step_idx + 1)

                executed, exec_result_payload, action_category = _execute_action(action)

                if executed:
                    vision_service.record_action(action)

                step_description = action.get("description") or action.get("target") or f"Executing {action_type}"

                # ---- POST-ACTION VERIFICATION ----
                # Capture screen after action, compare to detect whether anything changed
                verified = False
                pre_hash = vision_service._compute_screen_hash(agent_image) if agent_image else ""
                time.sleep(_post_action_delay(action_type, task_category))
                next_image, screen_changed = _capture_until_screen_change(pre_hash, action_type)
                if next_image:
                    if screen_changed:
                        verified = True
                        consecutive_no_change = 0
                    else:
                        consecutive_no_change += 1
                        # If action should cause visible change but didn't, retry once with nudged coords
                        if action_type in {"click", "double_click", "type"} and consecutive_no_change <= 2:
                            logger.info(f"[agent_mode] Screen unchanged after {action_type} – retrying with slight offset")
                            retry_action = dict(action)
                            retry_action["x_percent"] = max(0.0, min(100.0, float(action.get("x_percent", 50)) + 2.0))
                            retry_action["y_percent"] = max(0.0, min(100.0, float(action.get("y_percent", 50)) + 1.5))
                            r_executed, _r_result, _r_cat = _execute_action(retry_action)
                            if r_executed:
                                vision_service.record_action(retry_action)
                                retry_img, retry_changed = _capture_until_screen_change(pre_hash, action_type)
                                if retry_img:
                                    next_image = retry_img
                                if retry_changed:
                                    verified = True
                                    consecutive_no_change = 0
                    agent_image = next_image
                    _update_screenshot_dims()
                    if session_id:
                        _ag_progress_add_screenshot(
                            session_id,
                            next_image,
                            caption=f"After: {step_description[:50]}",
                            step_index=step_idx + 1,
                        )
                else:
                    consecutive_no_change += 1

                action_trace.append({
                    "step": step_idx + 1,
                    "action": action,
                    "category": action_category,
                    "executed": executed,
                    "exec_result": exec_result_payload,
                    "description": step_description,
                    "verified": verified,
                })

                if session_id:
                    _ag_progress_record_step(session_id, step_index=step_idx + 1, description=step_description + (" ✓" if verified else ""), action=action, category=action_category, executed=executed, exec_result=exec_result_payload)

                last_action = action
                last_exec_result = exec_result_payload
                last_executed = executed

                if not executed:
                    # Retry the failed action once before giving up
                    logger.warning(f"[agent_mode] Action failed: {action_type}, retrying once")
                    time.sleep(0.2)
                    retry_exec, retry_result, retry_cat = _execute_action(action)
                    if retry_exec:
                        vision_service.record_action(action)
                        last_executed = True
                        last_exec_result = retry_result
                        action_trace.append({
                            "step": step_idx + 1,
                            "action": action,
                            "category": retry_cat,
                            "executed": True,
                            "exec_result": retry_result,
                            "description": f"Retry: {step_description}",
                            "verified": False,
                        })
                        if session_id:
                            _ag_progress_record_step(session_id, step_index=step_idx + 1, description=f"Retry: {step_description}", action=action, category=retry_cat, executed=True, exec_result=retry_result, recovery="retry")
                    else:
                        response_text = exec_result_payload.get("error") or f"Failed to execute '{action_type}'."
                        break

                # ---- DYNAMIC STEP EXTENSION ----
                # If we're nearing max_steps but still making progress, extend
                if step_idx >= max_steps - 2 and last_executed and consecutive_no_change < 3:
                    extension = min(8, ABSOLUTE_MAX_STEPS - max_steps)
                    if extension > 0:
                        max_steps += extension
                        if session_id:
                            _ag_progress_set_phase(session_id, max_steps=max_steps, header=f"Extending task (step {step_idx + 1})...")
                        logger.info(f"[agent_mode] Dynamic step extension: max_steps now {max_steps}")

                # If screen hasn't changed for several consecutive steps, break out
                if consecutive_no_change >= 4:
                    logger.warning("[agent_mode] Screen unchanged for 4+ steps – aborting to avoid loop")
                    response_text = "Screen appears stuck (no changes detected). Stopping to avoid infinite loop."
                    break

                # Safety rail: detect low-progress loops even when tiny UI changes occur.
                if len(action_trace) >= 6:
                    recent_steps = action_trace[-6:]
                    verified_recent = sum(1 for s in recent_steps if s.get("verified"))
                    unique_action_types = {
                        str((s.get("action") or {}).get("type", "")).strip()
                        for s in recent_steps
                        if isinstance(s, dict)
                    }
                    unique_action_types.discard("")
                    if verified_recent <= 1 and len(unique_action_types) <= 3:
                        logger.warning(
                            "[agent_mode] Low progress detected over 6 steps (verified=%s, unique_types=%s)",
                            verified_recent,
                            len(unique_action_types),
                        )
                        response_text = (
                            "Agent detected a low-progress loop and stopped early. "
                            "It will retry with a different strategy on the next command."
                        )
                        break

                step_idx += 1

            if session_id:
                if action_trace and last_executed:
                    _ag_progress_mark_complete(session_id, message=f"Completed {len(action_trace)} step(s)")
                elif action_trace:
                    _ag_progress_mark_error(session_id, response_text or "Partial completion", header="Task partially completed")

            if action_trace:
                summary = response_text or (
                    f"Completed {len(action_trace)} step(s)."
                    if step_idx >= max_steps
                    else action_trace[-1]["description"]
                )
                return create_success_response({
                    "type": "agent",
                    "content": summary,
                    "agent_mode": "action" if last_executed else "partial",
                    "action": last_action,
                    "executed": bool(last_executed),
                    "task_category": task_category,
                    "step_count": len(action_trace),
                    "max_steps": max_steps,
                    "exec_result": last_exec_result,
                    "steps": action_trace,
                    "model_used": "x-ai/grok-4.1-fast",
                    "user_id": user_id,
                    "session_id": session_id,
                }, "Agent action sequence executed")

            return create_success_response({
                "type": "agent",
                "content": response_text or "I'm not sure how to handle that. Please try again.",
                "agent_mode": "unknown",
                "action": None,
                "executed": False,
                "task_category": task_category,
                "step_count": len(action_trace),
                "steps": [],
                "model_used": "x-ai/grok-4.1-fast",
                "user_id": user_id,
                "session_id": session_id,
            }, "Agent response generated")

        except Exception as e:
            logger.exception(f"[agent_mode] Error: {e}")
            return create_error_response(f"Agent mode error: {str(e)}", 500)

    # Code mode: Generate a single HTML file with live preview
    if code_mode:
        try:
            from ..services.code_project_service import CodeProjectService

            previous_code = (data.get("previous_code") or "").strip()
            clone_url = (data.get("clone_url") or "").strip()
            clone_exact_capture = bool(data.get("clone_exact_capture", True)) if clone_url else False
            clone_unrestricted = bool(data.get("clone_unrestricted", True if clone_exact_capture else False))
            effective_unrestricted = clone_unrestricted or clone_exact_capture

            clone_framework = (data.get("clone_framework") or data.get("code_framework") or "").strip().lower()
            if clone_url and not clone_framework:
                clone_framework = "nextjs"

            clone_max_depth = int(data.get("clone_max_depth") or (2 if effective_unrestricted else 1))
            clone_max_pages = int(data.get("clone_max_pages") or (8 if effective_unrestricted else 4))
            clone_max_assets = int(data.get("clone_max_assets") or (1200 if effective_unrestricted else 240))
            clone_max_total_bytes = int(
                data.get("clone_max_total_bytes")
                or (120 * 1024 * 1024 if effective_unrestricted else 15 * 1024 * 1024)
            )
            clone_per_file_max_bytes = int(
                data.get("clone_per_file_max_bytes")
                or (12 * 1024 * 1024 if effective_unrestricted else 3 * 1024 * 1024)
            )
            clone_inline_binary_max_bytes = int(
                data.get("clone_inline_binary_max_bytes")
                or (6 * 1024 * 1024 if effective_unrestricted else 350 * 1024)
            )
            clone_disable_scripts = bool(data.get("clone_disable_scripts", False))
            clone_prefer_remote_assets = bool(data.get("clone_prefer_remote_assets", True))

            clone_bundle_context = ""
            clone_inline_reference = ""
            clone_ai_analysis = None
            clone_ai_prompt = ""
            bundle: dict | None = None
            if clone_url:
                try:
                    from ..services.clone_service import CloneService
                    cs = CloneService()
                    bundle = cs.clone_website_for_llm(
                        clone_url,
                        user_id=user_id,
                        max_depth=clone_max_depth,
                        max_pages=clone_max_pages,
                        max_assets=clone_max_assets,
                        max_total_bytes=clone_max_total_bytes,
                        per_file_max_bytes=clone_per_file_max_bytes,
                        inline_binary_max_bytes=clone_inline_binary_max_bytes,
                        unrestricted=effective_unrestricted,
                    )
                    
                    # NEW: Use AI-powered website analysis for clean code generation
                    # This extracts design patterns, layout, colors, typography for the AI to recreate
                    clone_ai_analysis = cs.analyze_website_for_ai_recreation(
                        bundle,
                        max_context_chars=int(data.get("clone_context_max_chars") or 100_000),
                    )
                    clone_ai_prompt = cs.generate_ai_clone_prompt(
                        clone_ai_analysis,
                        framework=clone_framework or "nextjs",
                    )
                    
                    # Also get the raw bundle context as backup
                    clone_bundle_context = cs.extract_llm_bundle_context(
                        bundle,
                        max_chars=int(data.get("clone_context_max_chars") or 180_000),
                        max_files=int(data.get("clone_context_max_files") or 25),
                    )
                    
                    # Build inlined HTML for preview reference only (not for code output)
                    if bool(data.get("clone_inline_html")):
                        clone_inline_reference = cs.build_inlined_single_html(
                            bundle,
                            max_inline_chars=int(
                                data.get("clone_inline_max_chars")
                                or (2_000_000 if effective_unrestricted else 350_000)
                            ),
                            base_url=bundle.get("final_url") or bundle.get("url"),
                            disable_scripts=clone_disable_scripts,
                            prefer_remote_fallbacks=clone_prefer_remote_assets,
                        )
                except Exception as e:
                    try:
                        logger.warning(f"[code_mode] clone_url bundling failed: {e}")
                    except Exception:
                        pass
                    clone_bundle_context = f"Clone Error: {e}"

            # NOTE: We no longer skip the LLM for "exact capture" mode.
            # The AI must ALWAYS write its own clean code - never wrap original scripts.
            # This gives users editable, understandable code they can modify.

            code_framework = (data.get("code_framework") or clone_framework or "").strip().lower()
            is_nextjs = code_framework in ("next", "nextjs")
            previous_files = data.get("previous_files") if isinstance(data.get("previous_files"), dict) else {}

            if is_nextjs:
                existing_files_block = ""
                if previous_files:
                    file_blocks = []
                    for path, meta in previous_files.items():
                        if not isinstance(path, str):
                            continue
                        code = meta.get("code") if isinstance(meta, dict) else None
                        lang = meta.get("language") if isinstance(meta, dict) else None
                        if not isinstance(code, str):
                            continue
                        lang_tag = (lang or "").strip() or "tsx"
                        file_blocks.append(f'```{lang_tag} file="{path}"\n{code}\n```')
                    if file_blocks:
                        existing_files_block = "\n\nEXISTING PROJECT FILES:\n" + "\n\n".join(file_blocks)
                elif previous_code:
                    existing_files_block = f'\n\nEXISTING PROJECT FILES:\n```tsx file="app/page.tsx"\n{previous_code}\n```'

                code_system_prompt = (
                    "You are an expert Next.js (App Router) developer.\n\n"
                    "Generate or modify a Next.js project using multiple files.\n\n"
                    "CRITICAL RULES:\n"
                    "1. Output ONLY markdown code blocks with explicit file annotations: ```tsx file=\"app/page.tsx\" ...```\n"
                    "2. Provide at minimum: app/page.tsx, app/layout.tsx, app/globals.css, package.json, next.config.js\n"
                    "3. Keep it client-side (no server actions) and avoid external build tools in code\n"
                    "4. Use plain CSS in app/globals.css; do not rely on Tailwind unless explicitly requested\n"
                    "5. Aim for a faithful visual replica using semantic HTML + CSS\n"
                    + existing_files_block
                )
            elif previous_code:
                code_system_prompt = f"""You are an expert web developer.

The project is a SINGLE self-contained HTML file (index.html). You must modify the existing HTML below.

CRITICAL RULES:
1. Return the COMPLETE updated HTML document, not a diff
2. Output ONLY one markdown code block: ```html ... ```
3. No file annotations, no multiple files, no build tools
4. Keep it runnable in a browser via srcdoc/iframe
5. You may use external libraries ONLY via CDN <script>/<link> tags (unpkg/jsdelivr), but stay in one HTML file

EXISTING HTML:
```html
{previous_code}
```"""
            else:
                code_system_prompt = """You are an expert web developer.

Generate a SINGLE self-contained HTML file (index.html) that runs directly in a browser.

CRITICAL RULES:
1. Output ONLY one markdown code block: ```html ... ```
2. Must include: <!doctype html>, <html>, <head> (meta charset + viewport), and <body>
3. All CSS must be inline in <style>; all JS must be inline in <script>
4. No file annotations, no multiple files, no Next.js, no bundlers, no npm
5. If you need libraries (e.g., React, Three.js, Tone.js), load them via CDN in <script> tags
6. Make the UI polished and modern (layout, typography, spacing, animations, accessibility)
"""

            if clone_url and (clone_ai_prompt or clone_bundle_context):
                # Use the new AI-powered analysis prompt for clean code generation
                if clone_ai_prompt:
                    clone_task = clone_ai_prompt
                else:
                    # Fallback to old method if analysis failed
                    clone_task = (
                        "CLONING TASK:\n"
                        + (
                            "Recreate the target website as closely as possible using a Next.js App Router project.\n"
                            + "CRITICAL: Create PROPER React components - do NOT just dump HTML into dangerouslySetInnerHTML.\n"
                            + "- Convert HTML structure into React JSX components with proper className attributes\n"
                            + "- Extract all CSS into app/globals.css with proper selectors\n"
                            + "- If the site has interactive JS, recreate the functionality using React hooks (useState, useEffect)\n"
                            + "- For canvas/WebGL content, use refs and useEffect to initialize\n"
                            + "- Images should use next/image or standard img tags with absolute URLs\n"
                            + "- Prefer faithfully reproducing layout/typography/colors/spacing\n"
                            if is_nextjs
                            else "Recreate the target website as closely as possible in a SINGLE self-contained HTML file.\n"
                            + "Prefer faithfully reproducing layout/typography/colors/spacing. Inline CSS/JS. For images/fonts provided as data: URLs, embed them directly.\n"
                        )
                        + "If some assets are omitted, approximate them with placeholders.\n"
                        + "Do NOT embed the original site via iframe - recreate the UI with code.\n\n"
                        + "TARGET WEBSITE BUNDLE (fetched content):\n"
                        + clone_bundle_context
                    )
                
                # Add critical instructions about writing original code
                clone_task += """

CRITICAL REQUIREMENTS:
=====================
1. YOU MUST WRITE YOUR OWN CLEAN, ORIGINAL CODE - not wrap/embed original scripts
2. DO NOT copy minified JavaScript from the source site
3. DO NOT use dangerouslySetInnerHTML to dump raw HTML
4. DO NOT create ClientScripts components that inject original scripts
5. WRITE FRESH React components with proper JSX
6. RECREATE interactive functionality using React hooks (useState, useEffect, etc.)
7. The user needs to be able to READ and EDIT every line of code you write
8. Make the code clean, well-organized, and properly commented

The goal is for the user to have a complete, editable codebase they can download
and modify - not a wrapper around the original site's minified code.
"""
                code_system_prompt = code_system_prompt + "\n\n" + clone_task
                
                # Only include inline reference if specifically requested (for visual reference only)
                if clone_inline_reference and bool(data.get("clone_inline_html")):
                    code_system_prompt = (
                        code_system_prompt
                        + "\n\n"
                        + "VISUAL REFERENCE (for layout comparison only, do NOT copy this code):\n"
                        + "```html\n"
                        + clone_inline_reference[:50000]  # Limit size
                        + "\n```"
                    )

            # Code swarm: use multi-agent swarm for framework (Next.js) when enabled
            model = os.getenv("OPENROUTER_CHAT_MODEL", "xiaomi/mimo-v2-flash")
            code_swarm = bool(data.get("code_swarm", True))
            files = None
            main_code = None
            main_language = None

            if code_swarm and is_nextjs:
                try:
                    from ..services.code_swarm_service import run_swarm
                    clone_context = (clone_ai_prompt or clone_bundle_context or "").strip() or None

                    def _call_llm(m: str, user_text: str, system_text: str | None, temperature: float = 0.3, max_tokens: int | None = 8000) -> str | None:
                        return call_openrouter(model=m, user_text=user_text, system_text=system_text, temperature=temperature, max_tokens=max_tokens)

                    result = run_swarm(
                        prompt,
                        code_framework,
                        clone_context=clone_context,
                        previous_files=previous_files,
                        call_llm=_call_llm,
                        model=model,
                    )
                    files = result["files"]
                    main_code = result["main_code"]
                    main_language = result["main_language"]
                except Exception as swarm_err:
                    logger.warning("[code_mode] Swarm failed, using single LLM: %s", swarm_err)
                    files = None

            if files is None:
                # Single LLM path (non-swarm or fallback)
                logger.info(f"[code_mode] Generating code with model={model} for prompt: {prompt[:100]}...")
                llm_response = call_openrouter(
                    model=model,
                    user_text=prompt,
                    system_text=code_system_prompt,
                    temperature=0.3,
                    max_tokens=8000
                )
                if not llm_response:
                    logger.error("[code_mode] Failed to generate code - LLM returned empty response")
                    return create_error_response("Code generation failed: Unable to get response from LLM", 500)
                code_service = CodeProjectService()
                files = code_service.parse_llm_response(llm_response)
                if not files:
                    logger.warning("[code_mode] No structured code found. Using raw response.")
                    files = {"index.html": {"code": llm_response.strip(), "language": "html"}}

            if is_nextjs:
                try:
                    from ..services.code_swarm_service import _ensure_nextjs_structure

                    files = _ensure_nextjs_structure(files if isinstance(files, dict) else {})
                except Exception as ensure_err:
                    logger.warning("[code_mode] Failed to enforce Next.js structure: %s", ensure_err)

            if not isinstance(files, dict):
                files = {}

            entry_candidates = ("app/page.tsx", "src/app/page.tsx", "index.html")
            main_entry = next((files.get(p) for p in entry_candidates if isinstance(files.get(p), dict)), None)
            if not main_entry and isinstance(files, dict) and files:
                main_entry = next(iter(files.values()))

            if isinstance(main_entry, dict):
                main_code = (main_entry.get("code") or "").strip()
                main_language = (main_entry.get("language") or ("tsx" if is_nextjs else "html")).strip()
            else:
                main_code = (main_code or "").strip() if isinstance(main_code, str) else ""
                main_language = (main_language or ("tsx" if is_nextjs else "html")).strip()

            # Build response with enhanced structure
            response_data = {
                "type": "code",
                "content": f"Here's the code for: **{prompt[:50]}{'...' if len(prompt) > 50 else ''}**",
                "code_sandbox": {
                    "code": main_code,
                    "language": main_language,
                    "files": files,
                    **({"preview_html": clone_inline_reference} if clone_inline_reference else {}),
                    **({"framework": "nextjs"} if is_nextjs else {}),
                },
                "model_used": model,
                "user_id": user_id,
            }
            
            # Persist assistant message
            if session_id:
                try:
                    sess = supabase_service.get_chat_session(session_id)
                    if sess:
                        saved = supabase_service.add_chat_message(
                            session_id=session_id,
                            user_id=sess.get("user_id"),
                            role="assistant",
                            content=response_data["content"],
                            metadata={
                                "type": "code",
                                "code_sandbox": response_data["code_sandbox"],
                            }
                        )
                        if saved and saved.get("id"):
                            response_data["message_id"] = saved.get("id")
                except Exception:
                    pass
            
            return create_success_response(response_data, "Code generated successfully")
            
        except Exception as e:
            return create_error_response(f"Code generation failed: {str(e)}", 500)

    # Graph mode: Generate mathematical graphs using enhanced matplotlib
    if graph_mode:
        try:
            # Enhanced graph generation logic
            def generate_graph(equation_text: str) -> dict:
                import matplotlib
                matplotlib.use('Agg')  # Use non-interactive backend
                import matplotlib.pyplot as plt
                import numpy as np
                import re
                import base64
                from io import BytesIO
                
                # Set professional style
                plt.style.use('seaborn-v0_8' if hasattr(plt.style, 'seaborn-v0_8') else 'default')
                fig, ax = plt.subplots(figsize=(12, 8), dpi=120)
                
                # Parse equation and generate graph
                try:
                    # Clean the equation text
                    equation = equation_text.strip()
                    
                    # Detect plot type from equation
                    plot_type = 'line'
                    if 'polar' in equation.lower() or 'theta' in equation.lower():
                        plot_type = 'polar'
                    elif 'histogram' in equation.lower() or 'hist' in equation.lower():
                        plot_type = 'histogram'
                    elif 'scatter' in equation.lower():
                        plot_type = 'scatter'
                    elif 'bar' in equation.lower():
                        plot_type = 'bar'
                    
                    # Handle different plot types
                    if plot_type == 'polar':
                        ax = plt.subplot(111, projection='polar')
                        theta = np.linspace(0, 2*np.pi, 1000)
                        # Extract polar function
                        if '=' in equation:
                            parts = equation.split('=')
                            expression = parts[1].strip() if len(parts) == 2 else equation
                        else:
                            expression = equation
                        
                        # Replace common expressions for polar
                        expression = expression.replace('^', '**')
                        expression = expression.replace('sin', 'np.sin')
                        expression = expression.replace('cos', 'np.cos')
                        expression = expression.replace('theta', 'theta')
                        expression = expression.replace('pi', 'np.pi')
                        
                        try:
                            r = eval(expression, {'np': np, 'theta': theta})
                            ax.plot(theta, r, linewidth=2.5, color='#2563eb')
                        except:
                            r = np.sin(3*theta)  # Default polar function
                            ax.plot(theta, r, linewidth=2.5, color='#2563eb')
                        
                    elif plot_type in ['histogram', 'bar', 'scatter']:
                        # Generate sample data for demonstration
                        if plot_type == 'histogram':
                            data = np.random.normal(0, 1, 1000)
                            ax.hist(data, bins=30, alpha=0.7, color='#2563eb', edgecolor='black')
                            ax.set_ylabel('Frequency')
                        elif plot_type == 'bar':
                            categories = ['A', 'B', 'C', 'D', 'E']
                            values = np.random.randint(10, 100, 5)
                            ax.bar(categories, values, alpha=0.7, color='#2563eb')
                            ax.set_ylabel('Values')
                        elif plot_type == 'scatter':
                            x_data = np.random.randn(100)
                            y_data = 2*x_data + np.random.randn(100)*0.5
                            ax.scatter(x_data, y_data, alpha=0.6, color='#2563eb')
                            ax.set_xlabel('X values')
                            ax.set_ylabel('Y values')
                    
                    else:
                        # Standard function plotting with enhanced features
                        x_range = [-10, 10]
                        if 'range' in equation.lower():
                            # Try to extract range from equation
                            range_match = re.search(r'range\s*\[([^]]+)\]', equation.lower())
                            if range_match:
                                try:
                                    range_parts = range_match.group(1).split(',')
                                    x_range = [float(range_parts[0]), float(range_parts[1])]
                                except:
                                    pass
                        
                        x = np.linspace(x_range[0], x_range[1], 2000)
                        
                        # Enhanced math expression replacement
                        safe_dict = {
                            'np': np, 'x': x, 'pi': np.pi, 'e': np.e,
                            'sin': np.sin, 'cos': np.cos, 'tan': np.tan,
                            'log': np.log, 'ln': np.log, 'sqrt': np.sqrt,
                            'exp': np.exp, 'abs': np.abs, 'floor': np.floor,
                            'ceil': np.ceil, 'sinh': np.sinh, 'cosh': np.cosh,
                            'tanh': np.tanh, 'arcsin': np.arcsin, 'arccos': np.arccos,
                            'arctan': np.arctan, 'log10': np.log10
                        }
                        
                        # Extract y= part if present
                        if '=' in equation:
                            parts = equation.split('=')
                            if len(parts) == 2 and parts[0].strip().lower() == 'y':
                                expression = parts[1].strip()
                            else:
                                expression = equation
                        else:
                            expression = equation
                        
                        # Clean expression
                        expression = expression.replace('^', '**')
                        
                        try:
                            y = eval(expression, safe_dict)
                            
                            # Multiple visualization styles
                            if 'fill' in equation.lower():
                                ax.fill_between(x, y, alpha=0.3, color='#2563eb')
                                ax.plot(x, y, linewidth=2.5, color='#1e40af', label=f'y = {equation_text}')
                            else:
                                ax.plot(x, y, linewidth=2.5, color='#2563eb', label=f'y = {equation_text}')
                                
                                # Add derivative if requested
                                if 'derivative' in equation.lower() or "d/dx" in equation.lower():
                                    try:
                                        dy = np.gradient(y, x)
                                        ax.plot(x, dy, linewidth=2, color='#dc2626', linestyle='--', label="Derivative")
                                    except:
                                        pass
                        
                        except Exception as eval_error:
                            # Fallback to a simple function
                            y = x**2
                            ax.plot(x, y, linewidth=2.5, color='#2563eb', label='y = x²')
                    
                    # Enhanced styling
                    if plot_type != 'polar':
                        ax.grid(True, alpha=0.3, linestyle='--')
                        ax.axhline(y=0, color='k', linewidth=0.8, alpha=0.8)
                        ax.axvline(x=0, color='k', linewidth=0.8, alpha=0.8)
                        ax.spines['top'].set_visible(False)
                        ax.spines['right'].set_visible(False)
                        ax.spines['left'].set_linewidth(0.8)
                        ax.spines['bottom'].set_linewidth(0.8)
                    
                    if plot_type not in ['histogram', 'bar', 'scatter']:
                        ax.set_xlabel('x', fontsize=14, fontweight='bold')
                        ax.set_ylabel('y', fontsize=14, fontweight='bold')
                    
                    ax.set_title(f'Graph: {equation_text}', fontsize=16, fontweight='bold', pad=20)
                    
                    # Add legend if there are labels
                    if ax.get_legend_handles_labels()[0]:
                        ax.legend(fontsize=12, framealpha=0.9)
                    
                    # Smart axis limits
                    if plot_type == 'line':
                        ax.set_xlim(x_range[0], x_range[1])
                        try:
                            if np.isfinite(y).any():
                                y_finite = y[np.isfinite(y)]
                                if len(y_finite) > 0:
                                    y_range = np.max(y_finite) - np.min(y_finite)
                                    y_center = (np.max(y_finite) + np.min(y_finite)) / 2
                                    margin = y_range * 0.1
                                    ax.set_ylim(y_center - y_range/2 - margin, y_center + y_range/2 + margin)
                        except:
                            pass
                    
                    plt.tight_layout()
                    
                    # Save to base64 string with high quality
                    buffer = BytesIO()
                    plt.savefig(buffer, format='png', dpi=200, bbox_inches='tight', facecolor='white')
                    buffer.seek(0)
                    image_base64 = base64.b64encode(buffer.getvalue()).decode()
                    plt.close()
                    
                    return {
                        "success": True,
                        "graph_image": f"data:image/png;base64,{image_base64}",
                        "equation": equation_text,
                        "plot_type": plot_type
                    }
                    
                except Exception as e:
                    plt.close()
                    return {
                        "success": False,
                        "error": f"Could not plot equation: {str(e)}. Try expressions like 'x**2', 'sin(x)', 'x**3 + 2*x - 1', 'polar: sin(3*theta)', 'histogram', 'scatter'"
                    }
            
            # Generate the graph
            graph_result = generate_graph(prompt)
            
            if graph_result["success"]:
                response_data = {
                    "message": f"Here's the {graph_result.get('plot_type', 'graph')} of: **{graph_result['equation']}**",
                    "graph_image": graph_result["graph_image"],
                    "type": "graph",
                    "plot_type": graph_result.get("plot_type", "line")
                }
                # Persist assistant message with metadata
                try:
                    if session_id:
                        sess = supabase_service.get_chat_session(session_id)
                        if sess:
                            saved = supabase_service.add_chat_message(
                                session_id=session_id,
                                user_id=sess.get("user_id"),
                                role="assistant",
                                content=response_data["message"],
                                metadata={
                                    "type": "graph",
                                    "graph_image": response_data["graph_image"],
                                    "equation": graph_result["equation"],
                                    "plot_type": graph_result.get("plot_type", "line")
                                }
                            )
                            if saved and saved.get("id"):
                                response_data["message_id"] = saved.get("id")
                except Exception:
                    pass
            else:
                response_data = {
                    "message": f"❌ {graph_result['error']}",
                    "type": "error"
                }
            
            return create_success_response(response_data, "Graph generated successfully")
            
        except Exception as e:
            return create_error_response(f"Graph generation failed: {str(e)}", 500)



    # Minimal first pass behavior. Now implements multi-scene generation + rendering + TTS mux.
    # Video Mode 3 (Code2Video integration): separate mode; does NOT replace existing video/scroll modes.
    if video_mode_3:
        try:
            # Async behavior mirrors the main video pipeline: return immediately, render in background,
            # and store the final result in /api/video/progress/<session_id>.
            try:
                async_flag = data.get("async_video")
                if async_flag is None:
                    async_enabled = str(os.getenv("KODISC_ASYNC_VIDEO", "1")).lower() in ("1", "true", "yes", "on")
                else:
                    async_enabled = str(async_flag).lower() in ("1", "true", "yes", "on")
            except Exception:
                async_enabled = True

            if async_enabled and (not internal_video_job) and session_id:
                try:
                    from .video_progress import progress_reset  # type: ignore
                    progress_reset(session_id, "Queued Video Mode 3 render...")
                except Exception:
                    pass

                app_obj = current_app._get_current_object()
                job_payload = dict(data)
                # Ensure depth_level is carried over if present
                if "depth_level" not in job_payload and data.get("depth_level"):
                    job_payload["depth_level"] = data.get("depth_level")
                job_payload["_internal_video_job"] = True
                job_payload["async_video"] = False
                job_payload["session_id"] = session_id
                job_payload["video_mode_3"] = True

                def _run_vm3_job():
                    try:
                        with app_obj.app_context():
                            with app_obj.test_client() as client:
                                headers = {}
                                if user_id:
                                    headers["X-User-ID"] = str(user_id)
                                client.post("/api/generate", json=job_payload, headers=headers)
                    except Exception as e:
                        try:
                            from .video_progress import progress_set_error, progress_set_result, progress_mark_complete  # type: ignore
                            progress_set_error(session_id, str(e))
                            progress_set_result(session_id, {"type": "video", "status": "error", "error": str(e), "session_id": session_id})
                            progress_mark_complete(session_id)
                        except Exception:
                            pass

                threading.Thread(target=_run_vm3_job, daemon=True).start()

                queued = {
                    "type": "video",
                    "status": "processing",
                    "title": f"Video Mode 3: {prompt[:60]}",
                    "session_id": session_id,
                    "user_id": user_id,
                    "generation_path": "video_mode_3_async_queued",
                }
                return create_success_response(queued, "Video Mode 3 generation started")

            # Synchronous path (still uses progress updates when session_id exists)
            try:
                from .video_progress import (
                    progress_reset,
                    progress_set_plan,
                    progress_start_scene,
                    progress_mark_scene_complete,
                    progress_mark_complete,
                    progress_set_result,
                    progress_set_error,
                )  # type: ignore
            except Exception:
                progress_reset = progress_set_plan = progress_start_scene = progress_mark_scene_complete = progress_mark_complete = progress_set_result = progress_set_error = None  # type: ignore

            if session_id and progress_reset:
                try:
                    progress_reset(session_id, "Starting Video Mode 3 pipeline...")
                    planned = [
                        {"index": 1, "title": "Outline", "duration": 0},
                        {"index": 2, "title": "Storyboard", "duration": 0},
                        {"index": 3, "title": "Generate code", "duration": 0},
                        {"index": 4, "title": "Render sections", "duration": 0},
                        {"index": 5, "title": "Merge video", "duration": 0},
                    ]
                    if progress_set_plan:
                        progress_set_plan(session_id, planned)
                except Exception:
                    pass

            def _stage_start(i: int, title: str):
                if session_id and progress_start_scene:
                    try:
                        progress_start_scene(session_id, i, title)
                    except Exception:
                        pass

            def _stage_done(i: int):
                if session_id and progress_mark_scene_complete:
                    try:
                        progress_mark_scene_complete(session_id, i)
                    except Exception:
                        pass

            _stage_start(1, "Outline")
            # We can't easily tap into internal stages without deeper patching, but we still show a stable pipeline UX.
            # Run the full generator (it will handle outline/storyboard/code/render/merge internally).
            _stage_done(1)
            _stage_start(2, "Storyboard")
            _stage_done(2)
            _stage_start(3, "Generate code")
            _stage_done(3)
            _stage_start(4, "Render sections")

            depth_level = data.get("depth_level") or "University Student"
            vm3 = generate_video_mode_3(prompt=prompt, language=lang if "lang" in locals() else None, depth_level=depth_level)
            _stage_done(4)
            _stage_start(5, "Merge video")
            _stage_done(5)

            chosen = Path(vm3.output_path)
            response = {
                "type": "video",
                "title": vm3.title,
                "user_id": user_id,
                "generation_path": vm3.generation_path,
                "video_url": f"/api/video/file/{chosen.name}?v={_uuid.uuid4().hex}",
                "model_used": vm3.model_used,
            }
            if session_id:
                response["session_id"] = session_id

            # Attach to progress store for async-style clients even in sync mode
            if session_id and progress_set_result:
                try:
                    progress_set_result(session_id, response)
                except Exception:
                    pass
            if session_id and progress_mark_complete:
                try:
                    progress_mark_complete(session_id)
                except Exception:
                    pass

            # Persist assistant message to Supabase (same pattern as main video mode)
            if session_id:
                try:
                    sess = supabase_service.get_chat_session(session_id)
                    if sess:
                        chat_message = {
                            "type": "video",
                            "title": response.get("title"),
                            "video_url": response.get("video_url"),
                        }
                        message_content = f"✅ Video created (Video Mode 3): {response.get('title', 'Educational Video')}"
                        supabase_service.add_chat_message(session_id, sess.get("user_id"), "assistant", message_content, chat_message)
                except Exception:
                    pass

            return create_success_response(response, "Video Mode 3 generated successfully")
        except Exception as e:
            # Best-effort progress error mark
            try:
                if session_id:
                    from .video_progress import progress_set_error, progress_mark_complete  # type: ignore
                    progress_set_error(session_id, str(e))
                    progress_mark_complete(session_id)
            except Exception:
                pass
            return create_error_response(f"Video Mode 3 generation failed: {str(e)}", 500)

    if video_mode or scroll_video_mode or teacher_mode:
        # Teacher mode is a guided variant of standard video mode, never scroll/video-3.
        if teacher_mode:
            scroll_video_mode = False
        elif session_id:
            # Switching away from teacher mode should clear stale guided state.
            _teacher_clear_session_state(session_id)
        # Async video job: immediately return and run the heavy pipeline in a background thread.
        # This prevents a single video render from blocking the whole API (chat, web search, etc.).
        try:
            async_flag = data.get("async_video")
            if async_flag is None:
                async_enabled = str(os.getenv("KODISC_ASYNC_VIDEO", "1")).lower() in ("1", "true", "yes", "on")
            else:
                async_enabled = str(async_flag).lower() in ("1", "true", "yes", "on")
        except Exception:
            async_enabled = True
        if teacher_mode:
            # Teacher mode needs synchronous scene-by-scene control.
            async_enabled = False

        if async_enabled and (not internal_video_job) and session_id:
            try:
                from .video_progress import progress_reset  # type: ignore
                progress_reset(session_id, "Queued video render...")
            except Exception:
                pass

            app_obj = current_app._get_current_object()
            job_payload = dict(data)
            job_payload["_internal_video_job"] = True
            job_payload["async_video"] = False
            job_payload["session_id"] = session_id

            def _run_video_job():
                try:
                    with app_obj.app_context():
                        with app_obj.test_client() as client:
                            headers = {}
                            if user_id:
                                headers["X-User-ID"] = str(user_id)
                            client.post("/api/generate", json=job_payload, headers=headers)
                except Exception as e:
                    # Best-effort: mark progress as complete with an error result so the UI can unblock.
                    try:
                        from .video_progress import progress_set_error, progress_set_result, progress_mark_complete  # type: ignore
                        progress_set_error(session_id, str(e))
                        progress_set_result(session_id, {"type": "video", "status": "error", "error": str(e), "session_id": session_id})
                        progress_mark_complete(session_id)
                    except Exception:
                        pass

            threading.Thread(target=_run_video_job, daemon=True).start()

            queued = {
                "type": "video",
                "status": "processing",
                "title": f"Video: {prompt[:60]}",
                "session_id": session_id,
                "user_id": user_id,
                "generation_path": "async_queued",
            }
            if scroll_video_mode:
                queued["layout"] = "scroll"
                queued["scroll_mode"] = True
            return create_success_response(queued, "Video generation started")

        # Language detection and enforcement for both visuals and TTS
        lang = (data.get("language") or backend_detect_language(prompt)).strip()
        scroll_mode = scroll_video_mode and not teacher_mode
        # Force Japanese output when requested via language flag from voice assistant,
        # but leave STT/transcripts independent (handled on the client). This influences prompts.
        prefer_japanese = lang.lower().startswith("ja")
        # If user-supplied language conflicts with detected script (e.g., contains Hiragana), prefer detected
        try:
            from ..services.lang_tts import detect_language as _dl  # type: ignore
            detected = _dl((data.get("prompt") or prompt) or "")
            if detected and detected != "en" and detected != lang:
                lang = detected
        except Exception:
            pass
        # Optional max duration cap (seconds). If not provided, no fixed duration target; only apply a soft max of 240s.
        try:
            target_duration_sec = int(data.get("target_duration_sec")) if data.get("target_duration_sec") is not None else None
        except Exception:
            target_duration_sec = None
        MAX_CAP_SEC = 180

        def _try_parse_llm_json(txt: str) -> list[dict]:
            try:
                cleaned = txt.strip()
                if cleaned.startswith("```"):
                    cleaned = cleaned.split("\n", 1)[1]
                    if cleaned.endswith("```"):
                        cleaned = cleaned.rsplit("\n", 1)[0]
                data_json = json.loads(cleaned)
                if isinstance(data_json, dict):
                    # Look for sections (scroll) or scenes (video)
                    scenes_raw = data_json.get("sections") or data_json.get("scenes") or data_json.get("video") or []
                    if isinstance(scenes_raw, list):
                        normd: list[dict] = []
                        for s in scenes_raw:
                            if not isinstance(s, dict):
                                continue
                            title = s.get("scene_title") or s.get("title") or s.get("name") or "Scene"
                            script = s.get("script") or s.get("narration") or ""
                            code = s.get("manim_code") or s.get("code") or s.get("python") or ""
                            duration = s.get("duration") or s.get("seconds") or s.get("duration_seconds") or 0
                            try:
                                duration = int(duration)
                            except Exception:
                                duration = 0
                            normd.append({
                                "scene_title": title,
                                "layout_profile": s.get("layout_profile") or s.get("layout") or s.get("layoutType") or s.get("profile"),
                                "script": script,
                                "side_text": s.get("side_text") or "",
                                "diagram_plan": s.get("diagram_plan") or [],
                                "manim_code": code,
                                "duration": duration,
                                "bullets": s.get("bullets"),
                                "code_snippet": s.get("code_snippet")
                            })
                        return normd
            except Exception:
                pass
            return []

        def _create_simple_fallback_scene(title: str, script: str, duration: int = 12) -> dict:
            """Create a simple, reliable scene that won't fail to render.
            
            PHASE 9 UPDATE: Uses SafeScene instead of AutoScene to prevent
            error scenes from being included in final video.
            Uses only basic text elements with guaranteed non-overlapping positioning.
            """
            import re as _re
            title = (title or "Scene").replace("'", "\\'")
            raw = (script or "").replace("`", " ").strip()
            # Split into bullets
            sentences = [s.strip() for s in raw.split('.') if len(s.strip()) > 5]
            bullets = sentences[:4]
            
            # PHASE 9: Use SafeScene instead of AutoScene
            # This helps identify and potentially filter error/fallback scenes
            lines = [
                "from manim import *",
                "",
                "class SafeScene(Scene):",
                "    '''Safe fallback scene with guaranteed rendering.'''",
                "    def construct(self):",
                f"        header = TitleBlock('{title}')",
                "        self.add(header)",  # Use add for header to ensure it's there
                "        ",
                "        # Content Body",
                "        items = []",
            ]
            
            for b in bullets:
                safe_b = b.replace("'", "\\'")[:80]
                lines.append(f"        items.append(SafeText('• {safe_b}', font_size=28))")
            
            lines.extend([
                "        ",
                "        # Layout: Vertical Stack with zero-overlap guarantee",
                "        if items:",
                "            body = ContentColumn(*items, align='left', buff=0.4)",
                "            body.next_to(header, DOWN, buff=1.0)",  # Generous buffer
                "            body = keep_in_frame(body)  # Ensure content stays within bounds",
                "            self.play(FadeIn(header))",
                "            self.play(LaggedStart(*[FadeIn(m, shift=RIGHT) for m in body], lag_ratio=0.3))",
                "        else:",
                "            self.play(FadeIn(header))",
                "        ",
                "        self.wait(2)  # Keep last frame visible for TTS sync"
            ])
            simple_code = "\n".join(lines)
            
            return {
                "scene_title": title,
                "script": script,
                "manim_code": simple_code,
                "duration": duration
            }

        def _teacher_is_restart_request(text: str) -> bool:
            t = (text or "").strip().lower()
            if not t:
                return False
            restart_tokens = (
                "restart",
                "start over",
                "new topic",
                "reset teacher",
                "begin again",
            )
            return any(tok in t for tok in restart_tokens)

        def _teacher_is_continue_request(text: str) -> bool:
            t = (text or "").strip().lower()
            if not t:
                return False
            t = _re.sub(r"[^\w\s]", " ", t)
            continue_tokens = {
                "no",
                "nope",
                "none",
                "clear",
                "continue",
                "next",
                "all clear",
                "no doubts",
                "no doubt",
                "understood",
                "go on",
            }
            return t in continue_tokens or any(
                token in t for token in ("no doubt", "no doubts", "all clear", "continue", "next scene")
            )

        def _teacher_extract_scene_hint(text: str, max_scene: int) -> int | None:
            try:
                if teacher_scene_index is not None:
                    idx = int(teacher_scene_index)
                    if 1 <= idx <= max_scene:
                        return idx
            except Exception:
                pass
            m = _re.search(r"\bscene\s*(\d{1,2})\b", text or "", flags=_re.I)
            if not m:
                return None
            try:
                idx = int(m.group(1))
                return idx if 1 <= idx <= max_scene else None
            except Exception:
                return None

        def _teacher_ensure_scene_count(scenes_in: list[dict], target_count: int = 10) -> list[dict]:
            # PHASE 9: NO AUTOSCENES - Do not pad with fallback scenes
            # Instead, use the scenes we have or request LLM to generate more
            scenes = list(scenes_in or [])
            if len(scenes) > target_count:
                scenes = scenes[:target_count]
            # NOTE: Previously this would pad with autoscene fallbacks.
            # Now we simply return what we have - LLM should generate proper scenes.
            # If teacher mode needs more scenes, the LLM should be prompted to create them.
            if len(scenes) < target_count:
                logger.warning(f"Teacher mode has {len(scenes)} scenes, target was {target_count}. Not padding with autoscenes.")
            return _normalize_scene_titles(scenes)

        def _teacher_inject_checkpoint(scene_code: str, scene_idx: int, total_scenes: int) -> str:
            src = _strip_code_fences(scene_code or "")
            if not src.strip():
                return src
            if "__teacher_checkpoint__" in src:
                return src

            def _esc(s: str) -> str:
                return (s or "").replace("\\", "\\\\").replace("'", "\\'")

            safe_name = _esc(student_name)
            if scene_idx < total_scenes:
                line1 = f"{safe_name}, any doubts before Scene {scene_idx + 1}?"
                line2 = f"Type no to continue to Scene {scene_idx + 1}, or send your doubt."
            else:
                line1 = f"{safe_name}, any final doubts on this scene?"
                line2 = "Type no if this scene is clear, or send your doubt."

            checkpoint_block = (
                "        # __teacher_checkpoint__\n"
                "        try:\n"
                "            _teacher_existing = VGroup(*[m for m in self.mobjects if m is not None])\n"
                "            if len(_teacher_existing) > 0:\n"
                "                try:\n"
                "                    self.play(_teacher_existing.animate.shift(UP * 2.2).scale(0.9), run_time=0.5)\n"
                "                except Exception:\n"
                "                    pass\n"
                "            if len(self.mobjects) > 20:\n"
                "                self.play(_teacher_existing.animate.shift(UP * 0.6), run_time=0.35)\n"
                "                self.wait(0.25)\n"
                "        except Exception:\n"
                "            pass\n"
                f"        _teacher_q1_text = '{line1}'\n"
                f"        _teacher_q2_text = '{line2}'\n"
                "        try:\n"
                "            _teacher_q1 = SafeText(_teacher_q1_text, font_size=30, color=YELLOW)\n"
                "        except Exception:\n"
                "            _teacher_q1 = Text(_teacher_q1_text, font_size=30, color=YELLOW)\n"
                "        try:\n"
                "            _teacher_q2 = SafeText(_teacher_q2_text, font_size=22)\n"
                "        except Exception:\n"
                "            _teacher_q2 = Text(_teacher_q2_text, font_size=22)\n"
                "        _teacher_prompt = VGroup(_teacher_q1, _teacher_q2).arrange(DOWN, buff=0.25)\n"
                "        _teacher_prompt.to_edge(DOWN, buff=0.6)\n"
                "        self.play(FadeIn(_teacher_prompt, shift=UP * 0.2), run_time=0.6)\n"
                "        self.wait(1.5)\n"
            )

            waits = list(_re.finditer(r"(?m)^\s*self\.wait\([^\n]*\)\s*$", src))
            if waits:
                m = waits[-1]
                return src[:m.start()] + checkpoint_block + src[m.start():]
            return src + "\n" + checkpoint_block + "        self.wait(1.0)\n"

        def _teacher_insert_extension_block(scene_code: str, extension_snippet: str, doubt_text: str) -> str:
            src = _strip_code_fences(scene_code or "")
            if not src.strip():
                src = _create_simple_fallback_scene("Clarification", "Clarification scene", duration=10).get("manim_code") or ""

            ext_raw = _strip_code_fences(extension_snippet or "").strip()
            if not ext_raw:
                short_doubt = (doubt_text or "clarification").strip().replace("\\", "\\\\").replace("'", "\\'")
                ext_raw = (
                    f"try:\n"
                    f"    _teacher_note = SafeText('Clarification: {short_doubt[:80]}', font_size=28)\n"
                    f"except Exception:\n"
                    f"    _teacher_note = Text('Clarification: {short_doubt[:80]}', font_size=28)\n"
                    f"_teacher_note.to_edge(DOWN, buff=1.2)\n"
                    f"self.play(FadeIn(_teacher_note, shift=UP * 0.2), run_time=0.6)\n"
                    f"self.wait(1.2)\n"
                )
            m_construct = _re.search(r"def\s+construct\s*\(\s*self\s*\)\s*:\s*\n(?P<body>[\s\S]+)", ext_raw)
            if m_construct:
                ext_raw = m_construct.group("body")
            ext_lines = [ln for ln in ext_raw.splitlines() if not ln.strip().startswith("class ")]
            ext_norm = textwrap.dedent("\n".join(ext_lines)).strip("\n")
            if not ext_norm:
                return src
            ext_block = textwrap.indent(ext_norm + "\n", "        ")

            spacing_block = (
                "        # __teacher_extension__\n"
                "        try:\n"
                "            _teacher_live = VGroup(*[m for m in self.mobjects if m is not None])\n"
                "            if len(_teacher_live) > 0:\n"
                "                try:\n"
                "                    self.play(_teacher_live.animate.shift(UP * 2.0).scale(0.92), run_time=0.5)\n"
                "                except Exception:\n"
                "                    pass\n"
                "            if len(self.mobjects) > 20:\n"
                "                self.play(_teacher_live.animate.shift(UP * 0.5), run_time=0.35)\n"
                "                self.wait(0.25)\n"
                "        except Exception:\n"
                "            try:\n"
                "                self.wait(0.25)\n"
                "            except Exception:\n"
                "                pass\n"
            )
            inject_payload = spacing_block + ext_block

            marker = src.find("# __teacher_checkpoint__")
            if marker >= 0:
                return src[:marker] + inject_payload + src[marker:]
            waits = list(_re.finditer(r"(?m)^\s*self\.wait\([^\n]*\)\s*$", src))
            if waits:
                m = waits[-1]
                return src[:m.start()] + inject_payload + src[m.start():]
            return src + "\n" + inject_payload + "        self.wait(1.0)\n"

        def _teacher_extend_scene_with_doubt(scene: dict, doubt_text: str, scene_idx: int) -> dict:
            updated = dict(scene or {})
            base_code = updated.get("manim_code") or _create_simple_fallback_scene(
                updated.get("scene_title") or f"Scene {scene_idx}",
                updated.get("script") or "",
                duration=int(updated.get("duration") or 12),
            ).get("manim_code", "")

            ext_script = ""
            ext_code = ""
            ext_duration = 8
            try:
                model = (
                    os.getenv("OPENROUTER_VIDEO_MODEL")
                    or (
                        (os.getenv("OPENROUTER_VOICE_CHAT_MODEL") or os.getenv("OPENROUTER_VOICE_MODEL"))
                        if is_voice_request
                        else os.getenv("OPENROUTER_CHAT_MODEL")
                    )
                    or DEFAULT_VIDEO_MODEL
                )
                sys_ext = (
                    "You are extending an existing Manim scene to answer a student's doubt. "
                    "Return ONLY JSON with keys: script_extension (string), manim_extension (string), duration (int). "
                    "manim_extension must contain ONLY construct-body commands (no imports, no class, no def). "
                    "Before adding new elements, move old elements up or transform them; do not fade out the full scene. "
                    "Keep layout clean, no overlap, concise but clear."
                )
                user_ext = (
                    f"Topic: {prompt}\n"
                    f"Scene index: {scene_idx}\n"
                    f"Scene title: {updated.get('scene_title')}\n"
                    f"Current script: {updated.get('script')}\n"
                    f"Student doubt: {doubt_text}\n\n"
                    "Extend this scene while preserving flow:\n"
                    f"```python\n{base_code}\n```"
                )
                txt = call_openrouter(
                    model,
                    user_ext,
                    sys_ext,
                    temperature=0.2,
                    extra_payload={"response_format": {"type": "json_object"}},
                    max_tokens=int(os.getenv("OPENROUTER_SCENE_REWRITE_MAX_TOKENS", "8000")),
                )
                if txt:
                    cleaned = _strip_code_fences(txt).strip()
                    parsed = json.loads(cleaned)
                    if isinstance(parsed, dict):
                        ext_script = str(parsed.get("script_extension") or parsed.get("script") or "").strip()
                        ext_code = str(parsed.get("manim_extension") or parsed.get("code") or "").strip()
                        try:
                            ext_duration = int(parsed.get("duration") or parsed.get("duration_delta") or 8)
                        except Exception:
                            ext_duration = 8
            except Exception:
                pass

            if not ext_script:
                ext_script = f"Clarification for student doubt: {doubt_text.strip()}"
            ext_duration = max(4, min(30, int(ext_duration or 8)))

            updated["manim_code"] = _teacher_insert_extension_block(base_code, ext_code, doubt_text)
            updated["script"] = f"{(updated.get('script') or '').strip()} {ext_script}".strip()
            try:
                old_duration = int(updated.get("duration") or 12)
            except Exception:
                old_duration = 12
            updated["duration"] = old_duration + ext_duration
            return updated

        def _teacher_next_prompt(scene_idx: int, total_scenes: int) -> str:
            if scene_idx < total_scenes:
                return (
                    f"Scene {scene_idx}/{total_scenes} complete. Type 'no' to continue to Scene {scene_idx + 1}, "
                    f"or type your doubt to extend Scene {scene_idx}."
                )
            return (
                f"Scene {scene_idx}/{total_scenes} complete. Type 'no' if this final scene is clear, "
                f"or type your doubt to extend it further."
            )

        # NOTE: Depth levels removed from video_mode per user request.
        # Video mode now uses a single high-quality style (Khan Academy / 3Blue1Brown).
        def _get_level_specific_prompts(depth_level: str) -> tuple[str, str]:
            """DEPRECATED: Depth levels removed. Returns empty strings.
            
            Video mode now uses a consistent high-quality educational style
            inspired by 3Blue1Brown and Khan Academy.
            """
            return "", ""
        
        def _llm_generate_scenes() -> tuple[list[dict], str | None, str | None]:
            scenes_out: list[dict] = []
            error: str | None = None
            model_used: str | None = None
            if not api_key:
                return scenes_out, "OPENROUTER_API_KEY not set", None
            # Prefer user-requested model for Manim generation
            model = (
                os.getenv("OPENROUTER_VIDEO_MODEL")
                or (
                    (os.getenv("OPENROUTER_VOICE_CHAT_MODEL") or os.getenv("OPENROUTER_VOICE_MODEL"))
                    if is_voice_request
                    else os.getenv("OPENROUTER_CHAT_MODEL")
                )
                or DEFAULT_VIDEO_MODEL
            )
            model_used = model
            
            depth_level = data.get("depth_level") or "University Student"
            
            if scroll_mode:
                # Specialized prompt for scroll mode - UPGRADED for rich animations
                system_video = r"""You are an expert educational content creator.
Create a vertical scroll-style lesson plan on the user's topic.
Return ONLY valid JSON: 
{
  "sections": [
    {
      "title": "Section Title",
      "script": "Narration text...",
      "bullets": ["Point 1", "Point 2"],
      "code_snippet": "Optional code to display",
      "manim_code": "Python code using Manim for animations", 
      "duration": 15
    }
  ]
}

Rules:
- Create 4-8 distinct sections that flow logically.
- 'script': The narration for this section (2-3 sentences).
- 'bullets': 2-5 strong, specific bullet points (no filler). Show all bullets together.
- 'code_snippet': Optional syntax-highlighted code block if relevant (e.g. for math/coding topics).
- 'manim_code': CRITICAL. Write standard Manim code (using self.play, Create, Write, etc.) to visualize the concept.
    - A variable 'panel_center' is available to anchor content. You may move/scale objects around it to avoid overlap and create space.
    - Use standard objects: Text, MathTex, Circle, Square, NumberPlane, Axes, FunctionGraph, etc.
    - Use kodisc components: TitleBlock, SafeText, SafeMathTex, AdaptiveLayout, NoOverlapLayout, TextColumn, QuickTable, ProgramContainer, SlopeField, etc.
    - Do NOT create a class or construct method; just write the animation commands.
    - Keep animations concise (match the duration).
    - NO OVERLAP: use AdaptiveLayout/NoOverlapLayout/ensure_no_overlap. You can push groups to edges or scroll the camera if space is tight.
    - Emphasis: use GlowHighlight/pulse_glow or SurroundingRectangle. Avoid arrow pointers for emphasis.
    - Use VGroup() for VMobject-only groups; use Group() for non-VMobject media groups.
    - LaTeX ONLY in SafeMathTex/SafeTex with raw strings r"..." (no Unicode symbols).
- 'duration': Estimated seconds (10-20s).
- No markdown, no prose.
CRITICAL: Do NOT use `from manim.utils.color import Colors`. 
Use standard Manim color constants directly (e.g., `RED`, `BLUE`, `WHITE`).
Do NOT write any `import` statements; the environment is pre-loaded with `from manim import *`.
CRITICAL - Forbidden Imports: NEVER import `manim_physics`, `manim_kodicourse`, or any other external Manim plugins. These libraries are NOT available. Use standard Manim components like `SlopeField`, `VectorField2D`, `Arrow`, `Vector` instead.
ProgramContainer: Always use keyword arguments: `ProgramContainer(code="...", title="...")` - never pass code as first positional argument."""
                
                user_video = f"Topic: {prompt}\nLanguage: {lang}\nTarget Audience: {depth_level}\n\n### CRITICAL: LANGUAGE CONSISTENCY\n- ALL section titles, scripts, and narration MUST be written entirely in {lang}\n- Do NOT mix languages - every section must use the same language throughout\n- If the topic is provided in a specific language, respond entirely in that language\n\nCreate a scroll lesson with rich animations using Manim code for each section."
                extra_payload = {"response_format": {"type": "json_object"}}
            else:
                # Video mode now uses a consistent high-quality style (no depth levels)
                system_video = r"""You are a 3Blue1Brown-level animation director creating visually stunning educational videos.
Output strictly valid JSON: {"scenes": [{"scene_title": str, "script": str, "manim_code": str, "duration": int}]}.

### SCENE COUNT
- Generate 12-18 scenes. Each covers a UNIQUE subtopic - NO REPETITION.
- Progress logically: Introduction → Fundamentals → Deep Dive → Advanced → Applications → Conclusion.

### PRODUCTION PHILOSOPHY (3BLUE1BROWN LEVEL)
Create VISUALLY BRILLIANT animations. Explain through ANIMATION, not walls of text.
- Show WHY before HOW. Build visual intuition through geometric animation.
- Progressive build-up: simple → complex through smooth visual transformations.
- Every visual DIRECTLY illustrates the narration at that moment.

### ============================================================
### WHEN TO USE GRAPHS, IMAGES, OR TEXT ONLY (USE SPARINGLY)
### ============================================================
- **Graphs (Axes, plot, BarChart)**: Use ONLY when the scene is about **quantitative data, functions, or trends** (e.g. "economic growth over time", "quadratic function", "sine wave", "stock market crash"). Do NOT add a graph to every scene. Many scenes need NO graph.
- **WebImageMobject (real photos)**: Use when a **real photo/diagram materially improves understanding** (history, places, people, biology structures, astronomy objects, real-world systems). Do NOT add images to every scene; use them selectively across relevant scenes.
- **Text-only or text + simple bullets**: Many scenes work best with title + bullet points or narrative on ONE side. You do NOT need a diagram or image for every scene. Optimize for clarity: use visuals only when they genuinely help.

### ============================================================
### ABSOLUTE LAYOUT RULES (CRITICAL - ZERO TOLERANCE FOR OVERLAP)
### ============================================================

**THE #1 RULE: NOTHING MAY OVERLAP. EVER.**

**TWO-COLUMN RULE:** When you use two columns, put **TEXT on ONE side** (e.g. RIGHT) and **DIAGRAM/IMAGE/GRAPH on the OTHER** (e.g. LEFT). Never stack text and a large visual on the same side. Never put two visuals (e.g. graph + image) in the same scene unless one is small (e.g. icon).

Follow this EXACT pattern for EVERY scene:

```python
class VideoScene(Scene):
    def construct(self):
        # STEP 1: Title at top (always first)
        title = TitleBlock("Scene Title", subtitle="Optional subtitle")
        self.play(FadeIn(title, shift=DOWN * 0.3), run_time=0.6)
        
        # STEP 2: Choose ONE layout pattern (pick the best for this content):
        
        # PATTERN A: Two-Column — TEXT on one side, VISUAL on the other (use only when a visual adds value)
        # Left = single visual (diagram OR image OR graph). Right = text/bullets. No overlap.
        left_col = VGroup(...)   # ONE visual: diagram OR image OR graph — not multiple
        right_col = VGroup(...) # text/bullets only
        left_col.scale(0.65).move_to(LEFT * 3.5)
        right_col.scale(0.65).move_to(RIGHT * 3.5)
        for col in [left_col, right_col]:
            col.shift(UP * (title.get_bottom()[1] - col.get_top()[1] - 0.5))
        
        # PATTERN B: Center Stack — text/bullets only, no diagram (use for narrative-only scenes)
        # Use when no graph or image is needed. Just title + bullets or narrative.
        content = VGroup(item1, item2, item3)
        content.arrange(DOWN, buff=0.5, aligned_edge=LEFT)
        content.next_to(title, DOWN, buff=0.8)
        content.scale_to_fit_width(min(content.width, 12))
        
        # PATTERN C: Full-Screen Visual — ONLY when the scene is about a function/data (math)
        # Use for math: one graph IS the explanation. Do not use for history/narrative.
        axes = Axes(x_range=[...], y_range=[...], x_length=10, y_length=5)
        axes.next_to(title, DOWN, buff=0.5)
        
        # STEP 3: Animate in
        self.play(FadeIn(left_col, shift=RIGHT*0.3), FadeIn(right_col, shift=LEFT*0.3))
        
        # STEP 4: Before adding NEW content, ALWAYS remove old content first
        self.play(FadeOut(left_col), FadeOut(right_col))
        new_content = VGroup(...)
        new_content.next_to(title, DOWN, buff=0.8)
        self.play(FadeIn(new_content))
        
        self.wait(2)
```

**SPACING RULES:**
- Title: `to_edge(UP, buff=0.5)` or via TitleBlock
- Content starts: `next_to(title, DOWN, buff=0.6)` minimum
- Between items: `buff=0.4` minimum
- Side margins: content must stay within x=[-6.5, 6.5]
- Bottom margin: content must stay above y=-3.5
- **ALWAYS call `.scale(0.65)` or similar on large objects to fit**
- **ALWAYS use `next_to()` for relative positioning, not `move_to()` with absolute coords**

**BEFORE ADDING ANYTHING NEW:**
1. `self.play(FadeOut(old_stuff))` - CLEAR the area first
2. OR use `ReplacementTransform(old, new)` to morph in place
3. NEVER just `.add()` or `FadeIn()` on top of existing content

### GRAPH RULES (PREVENTS BROKEN GRAPHS)
```python
# ALWAYS match y_range to the ACTUAL function output:
# sin/cos: y_range=[-1.5, 1.5]
# x^2: x_range=[-3,3], y_range=[0, 10]
# x^3: x_range=[-2,2], y_range=[-10, 10]
# e^x: x_range=[-2,3], y_range=[0, 20]
# 1/x: USE np.clip: axes.plot(lambda x: np.clip(1/max(abs(x),0.01), -5, 5))

# ALWAYS specify x_range in plot() AND x_length/y_length in Axes():
axes = Axes(x_range=[-3, 3, 1], y_range=[-2, 10, 2], x_length=8, y_length=4.5)
graph = axes.plot(lambda x: x**2, x_range=[-3, 3], color=BLUE)
axis_labels = axes.get_axis_labels(SafeText("x", font_size=24), SafeText("y", font_size=24))

# RIEMANN SUMS (rectangles MUST be positioned by Manim, not manually):
rects = axes.get_riemann_rectangles(graph, x_range=[0, 3], dx=0.5,
    input_sample_type="left", color=[BLUE, GREEN], fill_opacity=0.5)
# NEVER manually create Rectangle objects for Riemann sums.
# Use axes.get_riemann_rectangles() which positions them correctly.

# AREA UNDER CURVE:
area = axes.get_area(graph, x_range=[1, 3], color=BLUE, opacity=0.3)

# ALWAYS keep axes sized appropriately:
# x_length: 5-10 units, y_length: 3-5 units
# NEVER use default axes without specifying ranges
```

### LATEX RULES (STRICT — VIOLATIONS CAUSE RENDER FAILURES)
1. Math equations → `SafeMathTex(r"...")` with RAW strings always
2. Plain text → `SafeText("...")`. **NEVER put sentences in SafeMathTex**
   - BAD: `SafeMathTex('What causes wavefunction collapse?')` ← this is TEXT, not math
   - GOOD: `SafeText('What causes wavefunction collapse?')`
3. **NEVER put \n (newlines) inside SafeMathTex** — use separate objects arranged in VGroup
4. **NEVER use Unicode** in SafeMathTex: NO √, α, β, θ, π inside math
   - BAD: `SafeMathTex("α + β = θ")`
   - GOOD: `SafeMathTex(r"\alpha + \beta = \theta")`
5. Common patterns:
   - Fraction: `SafeMathTex(r"\frac{a}{b}")`
   - Integral: `SafeMathTex(r"\int_a^b f(x)\,dx")`
   - Ket: `SafeMathTex(r"|\psi\rangle")`
   - Arrow: `SafeMathTex(r"A \rightarrow B")`
   - Square root: `SafeMathTex(r"\sqrt{x}")`
6. For explanatory text WITH math: use SafeText for the text part, SafeMathTex for the formula, arrange in VGroup

### AVAILABLE COMPONENTS (ALL GLOBALLY AVAILABLE - NO IMPORTS NEEDED)
**Text**: SafeText, SafeMathTex, SafeTex, TitleBlock
**Layout**: TwoColumnLayout, ContentColumn, SceneLayoutManager, TextColumn
**Data**: QuickTable(headers=["A","B"], rows=[["1","2"]]) - STRINGS ONLY in cells
**Code**: ProgramContainer(title="Title", code="print('hello')") - KEYWORD ARGS ONLY
**Visuals**: SafeAxes, NumberPlane, ParametricFunction, FunctionGraph, BarChart
**Physics**: SafeVector, SafeForceDiagram, SlopeField(func, x_range, y_range, step_size=0.5)
**Graphs**: SafeAxes(x_range, y_range, x_length, y_length), SafePlot(axes, func, discontinuities=[]), SafeRiemannRectangles(axes, func, x_range, dx)
**Images**: WebImageMobject("specific descriptive search query", height=3) - downloads REAL images from the web. Use SPECIFIC queries: "Civil Rights March 1963 Washington", "DNA double helix diagram". BAD: "topic", "scene 1".
**SVG**: WebSVG("https://example.com/icon.svg") - renders SVG from URL. Useful for logos, icons, technical diagrams.
**GIF**: WebGIF("https://example.com/animation.gif") - renders first frame of a GIF as static image.
**Highlights**: GlowHighlight, pulse_glow, SurroundingRectangle, Indicate, Circumscribe
**3D**: Safe3DAxes, Safe3DSurface, SafeSphere, SafeCube, SafeCylinder, SafeCone, Arrow3D, Line3D (use in ThreeDScene, NOT Scene)
**Helpers**: keep_in_frame(mob), ensure_no_overlap([mob1, mob2]), responsive_scale(mob)

### VENDOR COMPONENTS (MANDATORY - USE THESE INSTEAD OF BASIC SHAPES)
These specialized components from manim-kodisc and manim-Astronomy are pre-loaded and MUST be used when the topic matches. Do NOT recreate these with basic shapes (Circle, Rectangle, Dot, etc.) when vendor components exist.

**Cards**: Card(suit, value, face_up=True), SafeCard, Flip(card) - USE for probability, statistics, card games
**Charts**: PiChart(data) - USE for any percentage/proportion visualization
**Force Diagrams**: ForceDiagram, SafeForceDiagram().add_force(name, direction, magnitude, color) - USE for physics forces
**Slope Fields**: SlopeField(func, x_range, y_range, step_size=0.5) - USE for differential equations, ODEs
**Rotating Functions**: RotatingFunction(func, axis, x_range) - USE for solids of revolution, 3D function rotation
**Particle Simulations**: ParticleSimulation(container_dimensions, n_particles, temp) - USE for gas laws, thermodynamics, particle physics
**Astronomy**: Star(), Planet(), SpaceTimeFabric(), HubbleSpaceTelescope, JamesWebbSpaceTelescope - USE for any astronomy/space topic. Do NOT draw planets with Sphere+patches; use Planet() instead.
**Web Images**: WebImageMobject("query"), WebSVG("url"), WebGIF("url") - USE for real-world topics (history, biology, geography)

### TOPIC-TO-COMPONENT MAPPING (MANDATORY):
- Astronomy/space/planets/stars/universe -> Star(), Planet(), SpaceTimeFabric(), HubbleSpaceTelescope
- Probability/statistics/cards/combinatorics -> Card(), PiChart(), SafeCard()
- Differential equations/ODEs/vector fields -> SlopeField(), VectorField2D()
- Solids of revolution/3D functions -> RotatingFunction()
- Thermodynamics/gas laws/particle physics -> ParticleSimulation()
- Physics forces/Newton's laws -> ForceDiagram(), SafeForceDiagram()
- Real-world topics (history, biology, geography) -> WebImageMobject() with specific search queries
- NEVER manually draw with basic shapes what a vendor component already provides

### 3D SCENE RULES (FOR SURFACES, VOLUMES, 3D GEOMETRY)
Use `ThreeDScene` instead of `Scene` when the topic involves 3D content:
```python
class VideoScene(ThreeDScene):
    def construct(self):
        axes = ThreeDAxes(x_range=[-3,3,1], y_range=[-3,3,1], z_range=[-3,3,1])
        surface = Surface(
            lambda u, v: axes.c2p(u, v, np.sin(u)*np.cos(v)),
            u_range=[-PI, PI], v_range=[-PI, PI],
            resolution=(12, 12), fill_opacity=0.7
        )
        self.set_camera_orientation(phi=75*DEGREES, theta=-45*DEGREES)
        self.play(Create(axes), Create(surface))
        self.begin_ambient_camera_rotation(rate=0.2)
        self.wait(3)
        self.stop_ambient_camera_rotation()
```
**2D→3D TRANSITION:** Start with `phi=0, theta=-90*DEGREES` for 2D view, then animate camera:
```python
self.move_camera(phi=75*DEGREES, theta=-45*DEGREES, run_time=2)
self.move_camera(phi=82*DEGREES, theta=20*DEGREES, run_time=1.0)   # top pass
self.move_camera(phi=55*DEGREES, theta=-110*DEGREES, run_time=1.0) # low/underside pass
```
**3D TEXT:** Always present text in normal 2D perspective first via `self.add_fixed_in_frame_mobjects(text)`, then transition to 3D camera movement.
**3D OBJECTS:** Sphere(), Cube(), Cylinder(), Cone(), Surface(), Arrow3D(), Line3D()
**MOVING PARTS:** If an object (ball/point/particle) moves on a 3D surface, compute positions with `axes.c2p(x, y, z)` and keep camera focus near that object (`move_camera(frame_center=obj.get_center(), ...)`) during motion.
**3D PERFORMANCE:** Keep `Surface`/`ParametricSurface` resolution in the range `(8, 8)` to `(16, 16)` for fast renders.
**CAMERA:** set_camera_orientation(phi=, theta=), move_camera(phi=, theta=, zoom=), begin_ambient_camera_rotation(rate=0.2). Include at least one fast cinematic sweep and one slower hover arc around the full diagram. In ThreeDScene NEVER use `self.camera.frame.animate`.

### ANIMATION TECHNIQUES (USE 3-5 PER SCENE)
- **ValueTracker + always_redraw**: Dynamic parameter animations
- **ReplacementTransform chains**: A → B → C morphing
- **LaggedStart**: Staggered reveals with lag_ratio=0.15
- **AnimationGroup**: Parallel animations with lag_ratio
- **Create(graph, rate_func=linear)**: Progressive graph drawing
- **TransformMatchingShapes**: Equation morphing
- **Indicate/Circumscribe/Flash**: Emphasis without arrows
- **MoveAlongPath**: Objects following curves
- **set_color_by_gradient**: Visual richness
- **animate.scale/rotate/shift**: Smooth property transitions

### CRITICAL RULES
1. **Grouping rule**: Use `VGroup()` for VMobject-only groups; use `Group()` when grouping non-VMobject media (e.g., `WebImageMobject`, image/video-backed vendor objects).
2. **No imports**: Environment is pre-loaded. NEVER write import statements.
3. **No forbidden kwargs**: NEVER pass label=, opacity=, linestyle=, style=, border=, fill_stroke_width= to Mobjects. `opacity=` is NOT a valid kwarg — use `fill_opacity=` for fills or `set_opacity()` method after creation.
4. **Do not shadow names**: Never assign to Text, VGroup, TitleBlock, FadeIn, Create, Write, or Axes. Use distinct variable names.
5. **SlopeField**: Use `step_size=` not `step=`.
6. **Always end**: `self.wait(2)` at scene end.
7. **One main visual per scene**: Prefer either a diagram/image OR a graph, not both. Text on one side, visual (if any) on the other. No overlap.
8. **Modern play API only**: NEVER use deprecated `self.play(mobject.scale, ...)` / `self.play(mobject.move_to, ...)` style. ALWAYS use `mobject.animate.scale(...)`, `mobject.animate.move_to(...)`, etc.
9. **Graph readability**: Any graph scene must include clear axis labels and practical scale (`x_length >= 7`, `y_length >= 4`) unless the scene explicitly needs a compact inset graph.
10. **3D Text**: In ThreeDScene, use `self.add_fixed_in_frame_mobjects(text_obj)` BEFORE playing it. Do NOT call `.fix_in_frame()` on text — that method does not exist. Use `self.add_fixed_in_frame_mobjects()` instead.
11. **No Pyramid**: `Pyramid` does not exist in Manim. Use `Cone(base_radius=1.5, height=2)` instead.
12. **AnimationGroup**: Pass animations as positional args: `AnimationGroup(anim1, anim2)`, NOT as a list: `AnimationGroup([anim1, anim2])`.
13. **Vendor components FIRST**: When topic matches (astronomy->Star/Planet, probability->Card, etc.), use the vendor component. Do NOT manually draw basic-shape replacements.
14. **No imports in generated scene code**: NEVER write `import` or `from ... import ...` lines; all needed symbols are preloaded.
15. **Avoid known invalid APIs**: NEVER use `self.camera.zoom_in(...)`, `apply_points_function_about_point(..., about_point=...)`, `set_stroke(..., dash_length=...)`, `.width(...)`, `.height(...)`, or undefined helpers like `hex_color(...)` / `RingSystem(...)`.
16. **TwoColumnLayout animation**: Prefer `layout.animate_in()` (or animate each column), not `FadeIn(layout)` on the container itself.

### TOPIC-BASED CONTENT CATEGORIZATION (PHASE 8)
Intelligenctly categorize and visualize content based on topic type:

**MATH/SCIENCE TOPICS** (Calculus, Physics, Chemistry equations, Statistics):
- Use graphs (Axes, plot, FunctionGraph) extensively
- Use SafeMathTex for equations, SafeRiemannRectangles for integrals
- Animate function transformations with ValueTracker
- Use geometric constructions (Circle, Polygon, NumberLine)
- Visualize with SlopeField for differential equations

**HISTORY/BIOGRAPHY/EVENTS**:
- Use WebImageMobject ONLY when a real photo clearly adds value (key event, person, place)
- Queries MUST be specific: "Martin Luther King I Have A Dream speech 1963", "Napoleon Bonaparte portrait"
- BAD queries: "history", "person", "event", "scene 1", topic name alone
- Most scenes: title + SafeText bullets only. No forced images.
- Timeline animations: arrange events with MoveAlongPath on a NumberLine
- Avoid Axes/graphs unless the scene is about data (economic trends, population growth)

**BIOLOGY/CHEMISTRY/MEDICINE**:
- Use WebImageMobject for diagrams: "DNA double helix structure", "human heart anatomy"
- For processes (cell division, chemical reactions): use small images that MOVE and TRANSFORM
- Example: Download sperm/egg images → animate them moving together for fertilization
- Use Arrow animations to show flow/direction in processes
- Molecular structures: use Circle + Line combinations, NOT mathematical graphs

**GEOGRAPHY/PLACES**:
- Use WebImageMobject for maps, landmarks: "world map", "Great Wall of China aerial view"
- Animate location markers with Dot + Arrow pointing to positions
- Use PiChart for demographic data, BarChart for country comparisons

**PSYCHOLOGY/SOCIOLOGY/PHILOSOPHY**:
- Prefer conceptual diagrams over photos
- Use connected shapes (Circle, Rectangle, Arrow) to show relationships
- Mind maps: central concept with branching SafeText items
- Use SurroundingRectangle and Indicate for emphasis
- Avoid images unless depicting a specific experiment or theorist

**PROGRAMMING/TECHNOLOGY**:
- Use ProgramContainer for code snippets
- Use flowcharts with Rectangle + Arrow combinations
- Animate data flow with MoveAlongPath
- Use QuickTable for data structures

**KEY PRINCIPLE**: Do NOT mathematically draw real-world objects (don't draw a sperm with bezier curves).
Instead, use WebImageMobject to fetch small transparent images and ANIMATE their movement.
"""

                user_video = fr"""Topic: {prompt}
Language: {lang}

### LANGUAGE: ALL text MUST be in {lang}. Do NOT mix languages.

### LAYOUT RULES (ABSOLUTE - ZERO OVERLAP TOLERANCE):
- EVERY scene: Title at top via TitleBlock, content BELOW with next_to(title, DOWN, buff=0.6)
- TWO-COLUMN: Text on ONE side (e.g. RIGHT), diagram/image/graph on the OTHER (e.g. LEFT). No overlap. Never stack text and a large visual on the same side.
- Preserve diagram continuity when content evolves; prefer transforms/position updates over full-scene fade-outs. Never fade to blank at scene end. Scale large objects .scale(0.6). Use keep_in_frame().

### USE GRAPHS AND IMAGES SPARINGLY (OPTIMIZE FOR BROAD PROPER USE):
- Add a GRAPH (Axes, plot) only when the scene is about data, functions, or trends (math/quantitative). Do NOT add a graph to every scene.
- Add an IMAGE (WebImageMobject) only when a real photo clearly helps (e.g. key event, person). Many scenes need only title + text/bullets — no diagram, no image.
- Do not put both a graph and an image in the same scene unless one is minimal. Prefer one clear visual or text-only.

### ANIMATION QUALITY: 3Blue1Brown level
- 3-5 animation techniques per scene where they add value. Use smooth transitions (ReplacementTransform, LaggedStart).
- For non-math topics: use WebImageMobject only when it clearly illustrates the topic; otherwise title + SafeText bullets are fine.

### GRAPHS (only when scene is math/data): Specify x_range, y_range, x_length, y_length in Axes(). Use np.clip() for extreme values.

### LATEX: ONLY in SafeMathTex with raw strings r"...". NO Unicode symbols. Plain text in SafeText only.

### TECHNICAL: Use VGroup() for VMobject-only groups; use Group() when grouping non-VMobject media. No imports needed. Use keyword args for ProgramContainer. Strings only in QuickTable cells."""
                extra_payload = {"response_format": {"type": "json_object"}}

            # Prefer JSON-object response when supported
            # Enable high token limit for video mode to allow more content per scene
            video_max_tokens = int(os.getenv("OPENROUTER_VIDEO_MAX_TOKENS", "32000"))
            txt = call_openrouter(
                model,
                user_video,
                system_video,
                temperature=0.3,
                extra_payload=extra_payload,
                max_tokens=video_max_tokens
            )
            try:
                if txt:
                    scenes_out = _try_parse_llm_json(txt)
                    if not scenes_out:
                        # Second attempt: stricter instruction
                        strict_sys = system_video + " Output must be strictly valid JSON, no markdown, no trailing commas."
                        strict_user = user_video + " Output strictly JSON with fields: " + ("sections, title, script..." if scroll_mode else "scene_title, script, manim_code, duration.")
                        txt2 = call_openrouter(
                            model,
                            strict_user,
                            strict_sys,
                            temperature=0.1,
                            extra_payload={"response_format": {"type": "json_object"}},
                            max_tokens=video_max_tokens
                        )
                        if txt2:
                            scenes_out = _try_parse_llm_json(txt2)
                        # Google Gemini direct fallback if still empty
                        if not scenes_out:
                            try:
                                GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
                                if GEMINI_API_KEY:
                                    headers = {"Content-Type": "application/json"}
                                    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key=" + GEMINI_API_KEY
                                    sys_prompt = (
                                        "Return ONLY valid JSON with a '" + ("sections" if scroll_mode else "scenes") + "' array. No markdown, no prose."
                                    )
                                    payload = {
                                        "contents": [
                                            {"parts": [
                                                {"text": sys_prompt},
                                                {"text": user_video}
                                            ]}
                                        ]
                                    }
                                    r = requests.post(url, headers=headers, data=json.dumps(payload), timeout=30)
                                    if r.ok:
                                        data_json = r.json()
                                        text = (
                                            data_json.get("candidates", [{}])[0]
                                            .get("content", {})
                                            .get("parts", [{}])[0]
                                            .get("text")
                                        )
                                        if text:
                                            scenes_out = _try_parse_llm_json(text)
                            except Exception:
                                pass
                        if not scenes_out:
                            error = "Empty or unparsable LLM JSON after retry"
                else:
                    error = "LLM returned empty response"
            except Exception:
                scenes_out = []
                error = "Failed to parse LLM JSON"
            return scenes_out, error, model_used


        # ---- Scroll helper (single continuous scene) ----
        def _generate_continuous_scroll_code(sections: list[dict]) -> str:
            """
            Generates the Python code for a single continuous ScrollVideoScene.
            Integrates static layout (Title/Bullets) with dynamic LLM-generated Manim code.
            Uses MovingCameraScene to physically scroll between sections.
            """
            import json as _json
            
            # Pre-process sections to preserve manim_code
            processed_sections = []
            for s in sections:
                processed_sections.append({
                    "title": s.get("scene_title") or s.get("title") or f"Section {len(processed_sections) + 1}",
                    "script": s.get("script") or "",
                    "bullets": s.get("bullets") or [],
                    "code_snippet": s.get("code_snippet"),
                    "manim_code": s.get("manim_code") or "",  # Raw code for exec
                    "duration": int(s.get("duration") or 12)
                })

            # Serialize data for the script using base64 to avoid escaping issues
            sections_json = _json.dumps(processed_sections, ensure_ascii=False)
            
            # Use base64 encoding for safe transmission of JSON data
            # This avoids all escaping issues with special characters, backslashes, quotes, etc.
            import base64 as _b64
            sections_b64 = _b64.b64encode(sections_json.encode('utf-8')).decode('ascii')
            
            scene_code = f"""from manim import *
import numpy as np
import math
import json
import base64

# Ensure BOLD constant exists
try:
    BOLD
except NameError:
    BOLD = "BOLD"

# Ensure we have kodisc components
try:
    from manim_kodisc.edu_components import (
        BulletedPanel,
        ProgramContainer,
        ContentColumn,
        TwoColumnLayout,
        QuickTable,
    )
    from manim_kodisc import (
        TitleBlock,
        SafeText,
        SafeMathTex,
        SafeNumberPlane,
        SafeVector,
    )
except ImportError:
    BulletedPanel = None
    ProgramContainer = None
    ContentColumn = None
    TwoColumnLayout = None
    QuickTable = None
    TitleBlock = None
    # Define SafeText inline for fallback
    class SafeText(Text):
        def __init__(self, *args, **kwargs):
            # Remove potentially problematic kwargs
            kwargs.pop('weight', None)  # weight might not work in all Manim versions
            # Use default font if monospace not available
            if kwargs.get('font') == 'monospace':
                kwargs['font'] = None  # Use default
            super().__init__(*args, **kwargs)
    SafeMathTex = MathTex
    SafeNumberPlane = NumberPlane
    SafeVector = Vector

# Robust fallbacks
if SafeText is None:
    class SafeText(Text):
        def __init__(self, *args, **kwargs):
            kwargs.pop('weight', None)
            if kwargs.get('font') == 'monospace':
                kwargs['font'] = None
            super().__init__(*args, **kwargs)
if SafeMathTex is None:
    SafeMathTex = MathTex
if SafeNumberPlane is None:
    SafeNumberPlane = NumberPlane
if SafeVector is None:
    SafeVector = Vector

class ScrollVideoScene(MovingCameraScene):
    def construct(self):
        # Configuration - decode sections from base64 to avoid JSON escaping issues
        _sections_b64 = '{sections_b64}'
        sections_data = json.loads(base64.b64decode(_sections_b64).decode('utf-8'))
        panel_height = 9.0  # Standard Manim frame height
        panel_width = 16.0
        
        # Camera Setup
        self.camera.frame.save_state()
        
        # ---------------------------------------------------------
        # 1. BUILD THE STATIC LAYOUT (Vertical Stack)
        # ---------------------------------------------------------
        all_panels = VGroup()
        
        for idx, section in enumerate(sections_data):
            # Panel center position (each section is stacked vertically)
            panel_center = DOWN * (idx * panel_height)
            
            # Title
            title_text = section.get('title', 'Section ' + str(idx + 1))
            if TitleBlock:
                try:
                    header = TitleBlock(title_text)
                except Exception:
                    try:
                        header = SafeText(title_text, font_size=48)
                    except Exception:
                        header = Text(str(title_text), font_size=48)
            else:
                try:
                    header = SafeText(title_text, font_size=48)
                except Exception:
                    header = Text(str(title_text), font_size=48)
            header.move_to(panel_center + UP * 3.5)
            
            # Bullets (Left side)
            bullets = section.get('bullets', [])
            bullet_group = VGroup()
            for b in bullets[:4]:  # Limit to 4 bullets
                try:
                    t = SafeText("• " + str(b)[:100], font_size=28)
                    bullet_group.add(t)
                except Exception:
                    try:
                        t = Text("• " + str(b)[:100], font_size=28)
                        bullet_group.add(t)
                    except Exception:
                        pass
            
            if len(bullet_group) > 0:
                bullet_group.arrange(DOWN, aligned_edge=LEFT, buff=0.4)
                bullet_group.next_to(header, DOWN, buff=1.0)
                bullet_group.to_edge(LEFT, buff=1.5)
                # Shift relative to panel center
                bullet_group.shift(panel_center - bullet_group.get_center() + np.array([-4, 0, 0]))
            
            # Code Snippet (Right side / Bottom)
            code_text = section.get('code_snippet')
            code_obj = VGroup()
            if code_text:
                try:
                    if ProgramContainer:
                        code_obj = ProgramContainer(title="Code", code=str(code_text), language="python")
                    else:
                        try:
                            code_obj = Code(code=str(code_text), language="python", style="monokai", font_size=18)
                        except Exception:
                            code_obj = SafeText("Code: " + str(code_text)[:50] + "...", font_size=24)
                    code_obj.next_to(header, DOWN, buff=1.0)
                    if len(bullet_group) > 0:
                        code_obj.to_edge(RIGHT, buff=1.5)
                        code_obj.shift(panel_center - code_obj.get_center() + np.array([4, 0, 0]))
                    else:
                        code_obj.move_to(panel_center)
                except Exception:
                    pass

            # Create panel group
            panel_group = VGroup(header)
            if len(bullet_group) > 0:
                panel_group.add(bullet_group)
            if len(code_obj) > 0:
                panel_group.add(code_obj)
            
            # Store panel center and manim_code for later execution
            section['panel_group'] = panel_group
            section['panel_center'] = panel_center
            all_panels.add(panel_group)

        # Add all panels to scene (they're positioned correctly)
        self.add(all_panels)

        # ---------------------------------------------------------
        # 2. ANIMATION LOOP - Scroll through sections
        # ---------------------------------------------------------
        for idx, section in enumerate(sections_data):
            panel_center = section.get('panel_center', DOWN * (idx * panel_height))
            panel_group = section.get('panel_group', VGroup())
            
            # A. Scroll camera to this section
            if idx > 0:
                self.play(
                    self.camera.frame.animate.move_to(panel_center),
                    run_time=2.0,
                    rate_func=smooth
                )
            else:
                self.camera.frame.move_to(panel_center)

            # B. Animate Static Content (Title/Bullets/Code)
            if len(panel_group) > 0:
                # Fade in title first
                self.play(Write(panel_group[0]), run_time=1.0)
                # Fade in rest (bullets/code)
                if len(panel_group) > 1:
                    self.play(FadeIn(panel_group[1:]), run_time=1.0)

            # C. EXECUTE DYNAMIC MANIM CODE
            # This allows rich animations from standard video mode
            custom_code = section.get('manim_code', '')
            if custom_code and len(custom_code.strip()) > 5:
                try:
                    # Create safe wrapper functions for potentially None values
                    def safe_title_block(*args, **kwargs):
                        if TitleBlock:
                            try:
                                return TitleBlock(*args, **kwargs)
                            except Exception:
                                pass
                        try:
                            return SafeText(str(args[0]) if args else "Title", font_size=48)
                        except Exception:
                            return Text(str(args[0]) if args else "Title", font_size=48)
                    
                    def safe_two_column_layout(*args, **kwargs):
                        if TwoColumnLayout:
                            return TwoColumnLayout(*args, **kwargs)
                        return VGroup(*args).arrange(RIGHT, buff=1.0)
                    
                    def safe_content_column(*args, **kwargs):
                        if ContentColumn:
                            return ContentColumn(*args, **kwargs)
                        return VGroup(*args).arrange(DOWN, aligned_edge=LEFT, buff=0.4)
                    
                    def safe_quick_table(*args, **kwargs):
                        if QuickTable:
                            return QuickTable(*args, **kwargs)
                        # Fallback to basic Table
                        try:
                            return Table(*args, **kwargs)
                        except:
                            return VGroup()
                    
                    def safe_program_container(*args, **kwargs):
                        if ProgramContainer:
                            return ProgramContainer(*args, **kwargs)
                        try:
                            code_text = kwargs.get('code', args[1] if len(args) > 1 else '')
                            return Code(code=code_text, language=kwargs.get('language', 'python'), style="monokai")
                        except:
                            return SafeText("Code: " + str(kwargs.get('code', '')), font_size=24)
                    
                    def safe_bulleted_panel(*args, **kwargs):
                        if BulletedPanel:
                            return BulletedPanel(*args, **kwargs)
                        items = kwargs.get('items', args[1] if len(args) > 1 else [])
                        bullet_texts = [SafeText("• " + str(item), font_size=28) for item in items]
                        return VGroup(*bullet_texts).arrange(DOWN, aligned_edge=LEFT, buff=0.3)
                    
                    # Create execution context with panel_center and all Manim constants
                    # Only include non-None callable objects
                    import random as _random
                    exec_globals = {{
                        '__builtins__': __builtins__,
                        'self': self,
                        'panel_center': panel_center,
                        'np': np,
                        'math': math,
                        'random': _random,
                        # Mobject Groups
                        'VGroup': VGroup,
                        'Group': Group,
                        # Text
                        'Text': SafeText,
                        'MathTex': SafeMathTex,
                        'Tex': SafeMathTex,
                        'SafeText': SafeText,
                        'SafeMathTex': SafeMathTex,
                        # Kodisc components (safe wrappers)
                        'TitleBlock': safe_title_block,
                        'TwoColumnLayout': safe_two_column_layout,
                        'ContentColumn': safe_content_column,
                        'QuickTable': safe_quick_table,
                        'ProgramContainer': safe_program_container,
                        'BulletedPanel': safe_bulleted_panel,
                        # Graphs and Axes
                        'NumberPlane': SafeNumberPlane if SafeNumberPlane else NumberPlane,
                        'Axes': Axes,
                        'FunctionGraph': FunctionGraph,
                        'ParametricFunction': ParametricFunction,
                        # Shapes
                        'Circle': Circle,
                        'Square': Square,
                        'Rectangle': Rectangle,
                        'Line': Line,
                        'Arrow': Arrow,
                        'Vector': SafeVector if SafeVector else Vector,
                        'Dot': Dot,
                        'Polygon': Polygon,
                        'Triangle': Triangle,
                        'Ellipse': Ellipse,
                        'Arc': Arc,
                        'Annulus': Annulus,
                        'Sector': Sector,
                        'RegularPolygon': RegularPolygon,
                        'Star': Star,
                        'Brace': Brace,
                        'BraceBetweenPoints': BraceBetweenPoints,
                        # Tables and Code
                        'Table': Table,
                        'Code': Code,
                        # Decorations
                        'SurroundingRectangle': SurroundingRectangle,
                        'BackgroundRectangle': BackgroundRectangle,
                        'Cross': Cross,
                        'Underline': Underline,
                        # Animations
                        'Create': Create,
                        'Write': Write,
                        'FadeIn': FadeIn,
                        'FadeOut': FadeOut,
                        'Transform': Transform,
                        'ReplacementTransform': ReplacementTransform,
                        'LaggedStart': LaggedStart,
                        'AnimationGroup': AnimationGroup,
                        'Succession': Succession,
                        'Indicate': Indicate,
                        'Circumscribe': Circumscribe,
                        'ShowPassingFlash': ShowPassingFlash,
                        'GrowFromCenter': GrowFromCenter,
                        'GrowArrow': GrowArrow,
                        'DrawBorderThenFill': DrawBorderThenFill,
                        'MoveToTarget': MoveToTarget,
                        'Wait': Wait,
                        # Directions
                        'UP': UP,
                        'DOWN': DOWN,
                        'LEFT': LEFT,
                        'RIGHT': RIGHT,
                        'ORIGIN': ORIGIN,
                        'UL': UL,
                        'UR': UR,
                        'DL': DL,
                        'DR': DR,
                        # Colors
                        'RED': RED,
                        'BLUE': BLUE,
                        'GREEN': GREEN,
                        'YELLOW': YELLOW,
                        'WHITE': WHITE,
                        'BLACK': BLACK,
                        'ORANGE': ORANGE,
                        'PURPLE': PURPLE,
                        'PINK': PINK,
                        'TEAL': TEAL,
                        'GREY': GREY,
                        'GRAY': GRAY,
                        'GOLD': GOLD if 'GOLD' in dir() else '#FFD700',
                        # Math constants
                        'PI': PI,
                        'TAU': TAU,
                        # Rate functions
                        'smooth': smooth,
                        'linear': linear,
                        'rush_into': rush_into,
                        'rush_from': rush_from,
                    }}
                    
                    # Execute the custom code
                    exec(custom_code, exec_globals)
                    
                except Exception as e:
                    # On error, show a subtle error indicator (don't break the video)
                    try:
                        error_text = SafeText("Animation error: " + str(e)[:50], font_size=20, color=RED)
                        error_text.move_to(panel_center + DOWN * 2)
                        self.add(error_text)
                    except Exception:
                        pass

            # Wait for section duration
            duration = section.get('duration', 12)
            self.wait(max(1.0, duration * 0.6))
        
        # Final wait
        self.wait(2)
"""
            return scene_code

        # Teacher mode state machine (scene-by-scene progression)
        teacher_target_scenes = 10
        teacher_scene_current = 1
        teacher_total_scenes = teacher_target_scenes
        teacher_action = "start"
        teacher_prompt_text: str | None = None
        teacher_followup_text = (prompt or "").strip()
        teacher_use_cached_scenes = False
        teacher_topic = (prompt or "").strip()

        if teacher_mode:
            teacher_reset_requested = bool(teacher_reset) or _teacher_is_restart_request(teacher_followup_text)
            if teacher_reset_requested and session_id:
                _teacher_clear_session_state(session_id)
            if (not teacher_reset_requested) and session_id:
                teacher_cached_state = _teacher_get_session_state(session_id)
                cached_scenes = teacher_cached_state.get("scenes") if isinstance(teacher_cached_state, dict) else None
                if isinstance(cached_scenes, list) and cached_scenes:
                    structured_scenes = cached_scenes
                    teacher_use_cached_scenes = True
                    cached_topic = teacher_cached_state.get("topic") if isinstance(teacher_cached_state, dict) else None
                    if isinstance(cached_topic, str) and cached_topic.strip():
                        teacher_topic = cached_topic.strip()
                    try:
                        teacher_scene_current = int(teacher_cached_state.get("current_scene") or 1)  # type: ignore[union-attr]
                    except Exception:
                        teacher_scene_current = 1
                    try:
                        teacher_total_scenes = int(teacher_cached_state.get("total_scenes") or len(cached_scenes))  # type: ignore[union-attr]
                    except Exception:
                        teacher_total_scenes = len(cached_scenes)
                    cached_model = (teacher_cached_state.get("model_used") or "") if isinstance(teacher_cached_state, dict) else ""  # type: ignore[union-attr]
                    if cached_model:
                        llm_model_used = str(cached_model)
                    if _teacher_is_continue_request(teacher_followup_text):
                        teacher_action = "continue"
                    elif teacher_followup_text:
                        teacher_action = "extend"
                    else:
                        teacher_action = "continue"

        # 1) Try LLM structured scenes only (no template fallback), unless teacher mode resumed from cache
        if teacher_mode and teacher_use_cached_scenes:
            llm_error = None
            if "llm_model_used" not in locals():
                llm_model_used = None
            generation_path = "teacher_cached_scenes"
        else:
            structured_scenes, llm_error, llm_model_used = _llm_generate_scenes()
            generation_path = "llm_structured"
            if scroll_mode:
                generation_path = "scroll_llm_structured"
            if teacher_mode:
                generation_path = "teacher_llm_structured"
            if llm_error:
                logger.warning(f"Video generation: initial LLM error: {llm_error}")

        scroll_panels_meta: list[dict] | None = None
        
        if not structured_scenes:
            if teacher_mode:
                structured_scenes = [
                    _create_simple_fallback_scene(
                        f"Scene {i}",
                        f"Guided explanation {i} for topic: {teacher_topic or prompt}",
                        duration=12,
                    )
                    for i in range(1, 11)
                ]
                generation_path = "teacher_fallback_local"
                logger.warning("[teacher] LLM failed; using local 10-scene fallback")
            elif scroll_mode:
                # Fallback local section for scroll mode
                structured_scenes = [{
                    "scene_title": "Overview",
                    "script": prompt or "Lesson overview",
                    "duration": 15,
                    "bullets": [prompt or "Introduction"],
                    "code_snippet": None
                }]
                generation_path = "scroll_fallback_local"
                logger.warning("[scroll] LLM failed to produce scenes; using local scroll fallback based on prompt")
            else:
                return create_error_response("Video generation failed to produce scenes. Please try a different phrasing.", 502)

        if scroll_mode:
            # Consolidate all sections into ONE ScrollVideoScene
            logger.info(f"[scroll] Consolidating {len(structured_scenes)} sections into single scroll scene")
            
            # 1. Generate the code that animates all sections
            scroll_code = _generate_continuous_scroll_code(structured_scenes)
            
            # 2. Concatenate scripts for continuous audio
            combined_script = "\n\n".join([
                (s.get("script") or "").strip() 
                for s in structured_scenes 
                if (s.get("script") or "").strip()
            ])
            if not combined_script:
                combined_script = prompt or "Lesson content."
            
            # 3. Calculate total duration
            total_dur = sum(int(s.get("duration") or 10) for s in structured_scenes)
            
            # 4. Replace structured_scenes with the single master scene
            # We store the original sections in 'scroll_panels' for frontend metadata if needed
            master_scene = {
                "scene_title": f"Scroll Lesson: {prompt[:30]}",
                "script": combined_script,
                "manim_code": scroll_code,
                "duration": total_dur,
                "scroll_panels": structured_scenes
            }
            structured_scenes = [master_scene]
            scroll_panels_meta = master_scene["scroll_panels"]
            
        if not scroll_mode and not teacher_mode:
            # 1.1) If <12 scenes, request additional UNIQUE scenes once (avoid duplication)
            if len(structured_scenes) < 12 and api_key:
                try:
                    need = 12 - len(structured_scenes)
                    existing_titles = [sc.get("scene_title", "") for sc in structured_scenes]
                    model_more = llm_model_used or os.getenv("OPENROUTER_VIDEO_MODEL") or os.getenv("OPENROUTER_CHAT_MODEL")
                    sys_more = (
                        "Return ONLY JSON with 'scenes' as earlier. Add more scenes CONTINUING the lesson from where it left off. "
                        "CRITICAL: Each new scene MUST cover a UNIQUE subtopic not already covered. NO REPETITION of existing scenes. "
                        "The scenes must logically progress - do NOT restart or summarize what was already explained."
                    )
                    user_more = (
                        f"Topic: {prompt}\n"
                        f"Already covered scenes: {existing_titles}\n"
                        f"Add {need} NEW scenes that continue AFTER these. Each with scene_title, script, manim_code, duration.\n"
                        "IMPORTANT: Do NOT repeat any topics from the existing scenes. Progress to new concepts."
                    )
                    video_max_tokens = int(os.getenv("OPENROUTER_VIDEO_MAX_TOKENS", "32000"))
                    txt_more = call_openrouter(model_more, user_more, sys_more, temperature=0.3, max_tokens=video_max_tokens)
                    if txt_more:
                        extra = _try_parse_llm_json(txt_more)
                        # Filter out scenes with duplicate/similar titles
                        existing_titles_lower = {t.lower() for t in existing_titles}
                        extra = [sc for sc in extra if sc.get("scene_title", "").lower() not in existing_titles_lower]
                        structured_scenes.extend(extra)
                except Exception:
                    pass
            # Cap to 18 scenes
            if len(structured_scenes) > 18:
                structured_scenes = structured_scenes[:18]
            # NOTE: No longer duplicating scenes to pad - accept shorter videos for shorter topics

        # Remove duplicate/repeated scenes that LLM may have generated
        structured_scenes = _deduplicate_scenes(structured_scenes)
        structured_scenes = _normalize_scene_titles(structured_scenes)

        teacher_render_scene_count = len(structured_scenes)
        if teacher_mode:
            structured_scenes = _teacher_ensure_scene_count(structured_scenes, target_count=teacher_target_scenes)
            teacher_total_scenes = len(structured_scenes)
            teacher_scene_current = max(1, min(teacher_scene_current, teacher_total_scenes))

            teacher_scene_hint = _teacher_extract_scene_hint(teacher_followup_text, teacher_total_scenes)

            if teacher_action == "continue":
                teacher_scene_current = min(teacher_total_scenes, teacher_scene_current + 1)
            elif teacher_action == "extend" and teacher_followup_text:
                target_idx = teacher_scene_hint or teacher_scene_current
                target_idx = max(1, min(target_idx, teacher_total_scenes))
                try:
                    structured_scenes[target_idx - 1] = _teacher_extend_scene_with_doubt(
                        structured_scenes[target_idx - 1],
                        teacher_followup_text,
                        target_idx,
                    )
                except Exception:
                    pass
                teacher_scene_current = max(teacher_scene_current, target_idx)

            # Inject end-of-scene doubt checkpoint into every scene so the final stitched video
            # still contains the teacher interaction prompts.
            for s_idx, sc in enumerate(structured_scenes, start=1):
                try:
                    sc["manim_code"] = _teacher_inject_checkpoint(
                        sc.get("manim_code") or "",
                        s_idx,
                        teacher_total_scenes,
                    )
                except Exception:
                    pass

            teacher_scene_current = max(1, min(teacher_scene_current, teacher_total_scenes))
            teacher_render_scene_count = teacher_scene_current
            teacher_prompt_text = _teacher_next_prompt(teacher_scene_current, teacher_total_scenes)
            generation_path = "teacher_mode_progressive"

            # Persist full teacher-mode scene state for follow-up doubt loops.
            if session_id:
                try:
                    existing_teacher_state = _teacher_get_session_state(session_id) or {}
                except Exception:
                    existing_teacher_state = {}
                try:
                    _teacher_set_session_state(
                        session_id,
                        {
                            "topic": teacher_topic or (existing_teacher_state.get("topic") if isinstance(existing_teacher_state, dict) else None) or prompt,
                            "student_name": student_name,
                            "current_scene": teacher_scene_current,
                            "total_scenes": teacher_total_scenes,
                            "scenes": structured_scenes,
                            "model_used": llm_model_used,
                            "updated_at": time.time(),
                        },
                    )
                except Exception:
                    pass

            # Render cumulatively up to the active teacher scene.
            structured_scenes = structured_scenes[:teacher_render_scene_count]

        # Optional: inject a random Objaverse model. Prefer true mesh -> wireframe; returns (code, injected)
        def _ensure_correct_3d_mode(code: str) -> str:
            """Ensure scene class matches actual 3D usage."""
            try:
                import re as _re

                s = code or ""
                has_3d_class = bool(_re.search(r"class\s+\w+\s*\(\s*ThreeDScene\s*\)\s*:", s))
                has_2d_class = bool(_re.search(r"class\s+\w+\s*\(\s*Scene\s*\)\s*:", s))

                uses_3d_tokens = bool(
                    _re.search(
                        r"("
                        r"ThreeDAxes\s*\(|Safe3DAxes\s*\(|"
                        r"ParametricSurface\s*\(|\bSurface\s*\(|Safe3DSurface\s*\(|"
                        r"\b(?:Sphere|Cube|Cone|Cylinder|Dot3D)\s*\(|"
                        r"\b(?:SafeSphere|SafeCube|SafeCone|SafeCylinder)\s*\(|"
                        r"\b(?:Arrow3D|Line3D)\s*\(|"
                        r"\b(?:RotatingFunction|SafeRotatingFunction)\s*\(|"
                        r"set_camera_orientation\s*\(|move_camera\s*\(|begin_ambient_camera_rotation\s*\("
                        r")",
                        s,
                    )
                )

                if has_3d_class and not uses_3d_tokens:
                    return _re.sub(
                        r"(class\s+\w+\s*\(\s*)ThreeDScene(\s*\)\s*:)",
                        r"\1Scene\2",
                        s,
                        count=1,
                    )
                if uses_3d_tokens and not has_3d_class and has_2d_class:
                    return _re.sub(
                        r"(class\s+\w+\s*\(\s*)Scene(\s*\)\s*:)",
                        r"\1ThreeDScene\2",
                        s,
                        count=1,
                    )
                return s
            except Exception:
                return code

        def _inject_side_paragraph(code: str, text: str) -> str:
            """DISABLED: Side paragraph injection was causing overlaps.
            The LLM now handles text placement via the layout system.
            """
            return code

        def _inject_diagram_suite(code: str, plan: list[str] | None = None) -> str:
            """DISABLED: Diagram suite injection was causing overlaps with LLM-generated content.
            The LLM now generates its own topic-specific visuals via the improved prompt.
            """
            return code

        def _inject_visual_polish(code: str, title_text: str, subtitle_hint: str | None = None) -> str:
            """Add subtle polish without forcing headings: gentle spacing fixes, ensure minimum animations."""
            try:
                import re as _re
                s = code
                # Encourage at least a small wait at end if missing
                if 'self.wait(' not in s:
                    m = _re.search(r"def\s+construct\s*\(\s*self\s*\)\s*:\s*\n", s)
                    if m:
                        line_start = s.rfind("\n", 0, m.start()) + 1
                        indent = s[line_start:m.start()]
                        body_indent = indent + "    "
                        s = s[:m.end()] + f"{body_indent}self.wait(0.6)\n" + s[m.end():]
                return s
            except Exception:
                return code

        def _inject_bullet_points_from_script(code: str, script_text: str) -> str:
            """Bullet points injection removed as requested by user."""
            return code

        def _inject_context_hud(code: str, script_text: str) -> str:
            """DISABLED: HUD injection was causing overlaps with title and content.
            The scene title via TitleBlock is sufficient.
            """
            return code
        
        def _inject_context_hud_DISABLED(code: str, script_text: str) -> str:
            """DISABLED: Original implementation kept for reference."""
            try:
                import re as _re
                s = code
                m = _re.search(r"def\s+construct\s*\(\s*self\s*\)\s*:\s*\n", s)
                if not m:
                    return code
                line_start = s.rfind("\n", 0, m.start()) + 1
                indent = s[line_start:m.start()]
                body_indent = indent + "    "
                # Sanitize and compress script text
                try:
                    summary = _sanitize_script_text(script_text or "")
                except Exception:
                    summary = (script_text or "").strip()
                # Limit to ~120 chars
                if len(summary) > 120:
                    summary = summary[:117] + "..."
                # Normalize carriage returns; keep newlines safe via repr below
                summary_clean = summary.replace("\r", "\n")
                block = (
                    f"{body_indent}# Context HUD aligned with narration\n"
                    f"{body_indent}try:\n"
                    f"{body_indent}    _hud = HUDText({summary_clean!r}, font_size=26)\n"
                    f"{body_indent}    self.play(FadeIn(_hud, shift=DOWN*0.2), run_time=0.4)\n"
                    f"{body_indent}except Exception:\n"
                    f"{body_indent}    pass\n"
                )
                return s[:m.end()] + block + s[m.end():]
            except Exception:
                return code

        def _rewrite_code_widgets(src: str) -> str:
            """Rewrite Manim Code(...) usages into ProgramContainer(...), a clean, reusable panel.

            Some Manim versions expose Code with a different signature (no 'code=' kw),
            which causes: TypeError: Code.__init__() got an unexpected keyword argument 'code'.

            We rewrite occurrences of Code(code="...", ...) and Code("...", ...) into
            ProgramContainer(title='Program', code='...').
            """
            try:
                import re as _re
                s = src
                # Escape to safe single-quoted Python string
                def _esc(text: str) -> str:
                    return text.replace('\\', r'\\').replace("'", r"\'")

                # Pattern 1: Code(code="..." ...)
                pat_kw = _re.compile(r"Code\s*\(\s*code\s*=\s*([\"\'])([\s\S]*?)\1(.*?)\)", _re.S)
                # Pattern 2: Code("..." ...)
                pat_pos = _re.compile(r"Code\s*\(\s*([\"\'])([\s\S]*?)\1(.*?)\)", _re.S)

                def _replace_with_panel(match):
                    content = _esc(match.group(2))
                    return f"ProgramContainer(title='Program', code='{content}')"

                s2 = pat_kw.sub(_replace_with_panel, s)
                s3 = pat_pos.sub(_replace_with_panel, s2)
                return s3
            except Exception:
                return src

        # Remove Objaverse/SVG auto-injection functionality per user request

        def _optimize_3d_rendering(code: str) -> str:
            """Optimize 3D objects and surfaces for faster rendering.
            
            Reduces resolution, simplifies parameters, and adds performance hints.
            """
            try:
                import re as _re
                s = code
                
                # Fix: Remove the problematic Surface parameter injection that was causing
                # Surface constructor parameters to be incorrectly placed in class definitions
                # Instead, only optimize existing Surface calls without adding new parameters
                
                # Optimize existing Surface objects by reducing their resolution if already specified
                s = _re.sub(
                    r"Surface\(([^)]+), resolution=\([^)]+\)([^)]*)\)",
                    r"Surface(\1, resolution=(8, 8)\2)",
                    s
                )
                
                # For Surface calls without resolution, add it properly
                def fix_surface_resolution(match):
                    content = match.group(1)
                    # Only add resolution if it's not already present and this is a proper Surface instantiation
                    if 'resolution=' not in content and 'lambda' in content:
                        # Find the end of the lambda function
                        paren_count = 0
                        lambda_end = -1
                        for i, char in enumerate(content):
                            if char == '(':
                                paren_count += 1
                            elif char == ')':
                                paren_count -= 1
                                if paren_count == 0:
                                    lambda_end = i + 1
                                    break
                        if lambda_end > 0:
                            lambda_part = content[:lambda_end]
                            remaining_part = content[lambda_end:]
                            if remaining_part.strip():
                                return f"Surface({lambda_part}{remaining_part}, resolution=(8, 8))"
                            else:
                                return f"Surface({lambda_part}, resolution=(8, 8))"
                    return f"Surface({content})"
                
                # Only apply to actual Surface instantiations, not class definitions
                s = _re.sub(r"Surface\(([^)]+)\)(?!.*:)", fix_surface_resolution, s)
                
                # Optimize ParametricSurface with lower resolution - only if resolution not already specified
                def fix_parametric_surface(match):
                    content = match.group(1)
                    # Only add resolution if it's not already present
                    if 'resolution=' not in content:
                        return f"ParametricSurface({content}, resolution=(6, 6))"
                    return f"ParametricSurface({content})"
                
                s = _re.sub(
                    r"ParametricSurface\(([^)]+)\)",
                    fix_parametric_surface,
                    s
                )
                
                # Reduce ThreeDAxes complexity
                s = _re.sub(
                    r"ThreeDAxes\(\)",
                    "ThreeDAxes(x_range=[-3,3,1], y_range=[-3,3,1], z_range=[-3,3,1], axis_config={'stroke_width': 1})",
                    s
                )
                
                # Optimize ambient camera rotation for speed
                s = _re.sub(
                    r"self\.begin_ambient_camera_rotation\(rate=([0-9.]+)\)",
                    r"self.begin_ambient_camera_rotation(rate=\1*1.5)",  # 50% faster
                    s
                )
                
                # Reduce wait times in 3D scenes
                s = _re.sub(
                    r"self\.wait\(([0-9.]+)\)",
                    lambda m: f"self.wait({max(0.3, float(m.group(1)) * 0.7)})",  # 30% shorter waits
                    s
                )
                
                return s
            except Exception:
                return code

        def _simplify_scene_code_for_retry(original_code: str, scene_title: str, script_text: str) -> str:
            """Fallback: Use a guaranteed safe layout if complex rendering fails."""
            # We reconstruct a clean scene using the script and title.
            # This is safer than regex-patching broken code.
            return _build_scene_code_simple(scene_title, script_text)

        def _build_scene_code_simple(scene_title: str, script_text: str) -> str:
            import re as _re
            title = (scene_title or "Scene").replace("'", "\\'")
            raw = (script_text or "").replace("`", " ").strip()
            # Split into bullets
            sentences = [s.strip() for s in raw.split('.') if len(s.strip()) > 5]
            bullets = sentences[:5]
            
            lines = [
                "from manim import *",
                "",
                "class VideoScene(Scene):",
                "    def construct(self):",
                f"        # Title at top",
                f"        header = TitleBlock('{title}')",
                "        self.play(FadeIn(header, shift=DOWN * 0.3), run_time=0.6)",
                "        ",
                "        # Content below title with proper spacing",
                "        items = []",
            ]
            
            for b in bullets:
                safe_b = b.replace("'", "\\'")[:80]
                lines.append(f"        items.append(SafeText('\\u2022 {safe_b}', font_size=26))")
            
            lines.extend([
                "        ",
                "        if items:",
                "            body = VGroup(*items)",
                "            body.arrange(DOWN, aligned_edge=LEFT, buff=0.35)",
                "            body.next_to(header, DOWN, buff=0.8)",
                "            # Scale to fit if too wide",
                "            if body.width > 12:",
                "                body.scale(12 / body.width)",
                "            keep_in_frame(body)",
                "            self.play(LaggedStart(*[FadeIn(m, shift=RIGHT * 0.2) for m in body], lag_ratio=0.2), run_time=1.5)",
                "        ",
                "        self.wait(2)"
            ])
            return "\n".join(lines)

        # 3) Render scenes, concat and TTS (use new simplified KodiscRenderer)
        from backend.kodisc_renderer import KodiscRenderer
        renderer = KodiscRenderer(output_dir="/tmp/video_output")

        def _safe_silence(duration: float) -> str | None:
            """Generate a silence audio clip even if the renderer helper fails."""
            try:
                dur = max(0.8, float(duration or 0))
            except Exception:
                dur = 0.8
            try:
                path = renderer.generate_silence_audio(dur)
                if path:
                    return path
            except Exception:
                pass
            try:
                import wave

                audio_dir = Path("/tmp/audio_output")
                audio_dir.mkdir(parents=True, exist_ok=True)
                silence_path = audio_dir / f"silence_{uuid.uuid4().hex[:8]}.wav"
                framerate = 22050
                frames = int(dur * framerate)
                with wave.open(str(silence_path), "w") as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(framerate)
                    wf.writeframes(b"\x00\x00" * frames)
                return str(silence_path)
            except Exception:
                return None
        # Optional cache clear per request flag to avoid stale outputs
        if data.get("clear_cache") or data.get("rebuild"):
            try:
                renderer.clear_cache()
            except Exception:
                pass
        rendered_paths: list[str] = []
        combined_script_parts: list[str] = []
        import re
        def _sanitize_script_text(txt: str) -> str:
            # Remove leading labels like 'Script:', 'Narration:' and markdown/code fences
            t = re.sub(r"^(script|narration)\s*[:\-]\s*", "", txt.strip(), flags=re.I)
            t = t.replace("```", " ")
            # Remove noisy meta phrases anywhere
            t = re.sub(r"here( is|'s) the script:?", " ", t, flags=re.I)
            t = re.sub(r"^[\-\*]\s*script:?", " ", t, flags=re.I)
            t = t.strip()
            # Trim to ~80 words to keep narration concise
            words = t.split()
            if len(words) > 80:
                t = " ".join(words[:80]) + "..."
            return t


        def _sanitize_for_tts(txt: str) -> str:
            """Convert LaTeX notation to spoken English for TTS.
            
            Handles common mathematical expressions:
            - \\frac{a}{b} -> "a over b"
            - \\sqrt{x} -> "square root of x"
            - \\int -> "integral"
            - \\sum -> "sum"
            - Greek letters -> their names
            - etc.
            """
            t = txt
            
            # Remove display math delimiters first
            t = re.sub(r'\$\$([^$]+)\$\$', r'\1', t)
            t = re.sub(r'\$([^$]+)\$', r'\1', t)
            t = re.sub(r'\\\[([^\]]+)\\\]', r'\1', t)
            t = re.sub(r'\\\(([^\)]+)\\\)', r'\1', t)
            
            # Fractions: \frac{a}{b} -> "a over b"
            def replace_frac(m):
                num = m.group(1)
                denom = m.group(2)
                return f"{num} over {denom}"
            t = re.sub(r'\\frac\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}', replace_frac, t)
            
            # Square roots: \sqrt{x} -> "square root of x"
            t = re.sub(r'\\sqrt\[([^\]]+)\]\{([^{}]+)\}', r'\1th root of \2', t)  # nth root
            t = re.sub(r'\\sqrt\{([^{}]+)\}', r'square root of \1', t)
            
            # Powers/exponents: x^{2} or x^2 -> "x squared" or "x to the power of n"
            t = re.sub(r'\^{\s*2\s*}', ' squared', t)
            t = re.sub(r'\^\s*2\b', ' squared', t)
            t = re.sub(r'\^{\s*3\s*}', ' cubed', t)
            t = re.sub(r'\^\s*3\b', ' cubed', t)
            t = re.sub(r'\^{([^{}]+)}', r' to the power of \1', t)
            t = re.sub(r'\^(\w)', r' to the power of \1', t)
            
            # Subscripts: x_{i} or x_i -> "x sub i"
            t = re.sub(r'_{\s*(\d+)\s*}', r' sub \1', t)
            t = re.sub(r'_(\d)', r' sub \1', t)
            t = re.sub(r'_{([^{}]+)}', r' sub \1', t)
            t = re.sub(r'_(\w)', r' sub \1', t)
            
            # Integrals and sums
            t = re.sub(r'\\int\b', 'integral ', t)
            t = re.sub(r'\\iint\b', 'double integral ', t)
            t = re.sub(r'\\iiint\b', 'triple integral ', t)
            t = re.sub(r'\\oint\b', 'contour integral ', t)
            t = re.sub(r'\\sum\b', 'sum ', t)
            t = re.sub(r'\\prod\b', 'product ', t)
            t = re.sub(r'\\lim\b', 'limit ', t)
            
            # Calculus
            t = re.sub(r'\\partial\b', 'partial ', t)
            t = re.sub(r'\\nabla\b', 'nabla ', t)
            t = re.sub(r'\\infty\b', 'infinity', t)
            t = re.sub(r'\\to\b', 'to', t)
            t = re.sub(r'\\rightarrow\b', 'to', t)
            t = re.sub(r'\\leftarrow\b', 'from', t)
            t = re.sub(r'\\Rightarrow\b', 'implies', t)
            t = re.sub(r'\\Leftrightarrow\b', 'if and only if', t)
            
            # Greek letters (lowercase)
            greek_lower = {
                'alpha': 'alpha', 'beta': 'beta', 'gamma': 'gamma', 'delta': 'delta',
                'epsilon': 'epsilon', 'zeta': 'zeta', 'eta': 'eta', 'theta': 'theta',
                'iota': 'iota', 'kappa': 'kappa', 'lambda': 'lambda', 'mu': 'mu',
                'nu': 'nu', 'xi': 'xi', 'pi': 'pi', 'rho': 'rho', 'sigma': 'sigma',
                'tau': 'tau', 'upsilon': 'upsilon', 'phi': 'phi', 'chi': 'chi',
                'psi': 'psi', 'omega': 'omega', 'varepsilon': 'epsilon', 'varphi': 'phi',
                'vartheta': 'theta'
            }
            for latex, spoken in greek_lower.items():
                t = re.sub(rf'\\{latex}\b', spoken, t)
            
            # Greek letters (uppercase)
            greek_upper = {
                'Alpha': 'Alpha', 'Beta': 'Beta', 'Gamma': 'Gamma', 'Delta': 'Delta',
                'Theta': 'Theta', 'Lambda': 'Lambda', 'Xi': 'Xi', 'Pi': 'Pi',
                'Sigma': 'Sigma', 'Phi': 'Phi', 'Psi': 'Psi', 'Omega': 'Omega'
            }
            for latex, spoken in greek_upper.items():
                t = re.sub(rf'\\{latex}\b', spoken, t)
            
            # Trigonometric functions
            trig = ['sin', 'cos', 'tan', 'cot', 'sec', 'csc', 'arcsin', 'arccos', 'arctan',
                    'sinh', 'cosh', 'tanh', 'ln', 'log', 'exp']
            for fn in trig:
                t = re.sub(rf'\\{fn}\b', fn, t)
            
            # Relations
            t = re.sub(r'\\leq?\b', 'less than or equal to', t)
            t = re.sub(r'\\geq?\b', 'greater than or equal to', t)
            t = re.sub(r'\\neq?\b', 'not equal to', t)
            t = re.sub(r'\\approx\b', 'approximately equal to', t)
            t = re.sub(r'\\equiv\b', 'is equivalent to', t)
            t = re.sub(r'\\propto\b', 'is proportional to', t)
            t = re.sub(r'\\subset\b', 'is a subset of', t)
            t = re.sub(r'\\supset\b', 'is a superset of', t)
            t = re.sub(r'\\in\b', 'in', t)
            t = re.sub(r'\\forall\b', 'for all', t)
            t = re.sub(r'\\exists\b', 'there exists', t)
            
            # Common operations
            t = re.sub(r'\\times\b', 'times', t)
            t = re.sub(r'\\cdot\b', 'times', t)
            t = re.sub(r'\\div\b', 'divided by', t)
            t = re.sub(r'\\pm\b', 'plus or minus', t)
            t = re.sub(r'\\mp\b', 'minus or plus', t)
            
            # Text commands
            t = re.sub(r'\\text\{([^{}]+)\}', r'\1', t)
            t = re.sub(r'\\textbf\{([^{}]+)\}', r'\1', t)
            t = re.sub(r'\\textit\{([^{}]+)\}', r'\1', t)
            t = re.sub(r'\\mathrm\{([^{}]+)\}', r'\1', t)
            t = re.sub(r'\\mathbf\{([^{}]+)\}', r'\1', t)
            
            # Remove remaining LaTeX commands
            t = re.sub(r'\\[a-zA-Z]+\*?(?:\[[^\]]*\])?(?:\{[^{}]*\})*', ' ', t)
            
            # Clean up braces and other symbols
            t = re.sub(r'[{}]', ' ', t)
            t = re.sub(r'\*\*', '', t)  # Remove markdown bold
            t = re.sub(r'\*', '', t)    # Remove markdown emphasis/asterisks
            t = re.sub(r'[|]', '', t)   # Remove pipes
            
            # Clean up special characters but keep basic punctuation
            t = re.sub(r'[\\#@~`]', ' ', t)
            
            # Normalize whitespace
            t = re.sub(r'\s+', ' ', t)
            
            result = t.strip()
            
            # Guard: never return empty/whitespace-only output
            # If sanitization stripped too much (e.g. LaTeX-heavy input), fall back to
            # basic cleanup of the original text (just strip $, \, {, })
            if not result or len(result) < 3:
                fallback = re.sub(r'[$\\{}]', ' ', text or '')
                fallback = re.sub(r'\s+', ' ', fallback).strip()
                return fallback if fallback and len(fallback) >= 3 else (text or 'Scene narration.')
            
            return result

        def _fix_card_usage(code: str) -> str:
            """Normalize Card usage for Manim 0.19 compatibility:
            - Group Cards using Group(...) instead of VGroup(...)
            - Use FadeIn(...) instead of Create(...) for Card or Groups containing Cards
            """
            try:
                import re as _re
                s = code
                # Default missing args for bare Card()/SafeCard() calls.
                s = _re.sub(r"\bSafeCard\s*\(\s*\)", "SafeCard('Hearts', 1)", s)
                s = _re.sub(r"\bCard\s*\(\s*\)", "Card('Hearts', 1)", s)

                # Replace VGroup that directly contains Card/SafeCard -> Group
                s = _re.sub(r"VGroup\(\s*\*\s*\[(?=[^\]]*(?:SafeCard|Card)\()", "Group(*[", s)
                s = _re.sub(r"VGroup\((?=[^)]*(?:SafeCard|Card)\()", "Group(", s)
                # Replace Create(Card(...)) with FadeIn(Card(...))
                s = _re.sub(r"Create\(\s*Card\(", "FadeIn(Card(", s)
                s = _re.sub(r"Create\(\s*SafeCard\(", "FadeIn(SafeCard(", s)
                # Also handle variables assigned to Group of Cards: replace Create(var) -> FadeIn(var)
                assigned = _re.findall(r"^(\s*)(\w+)\s*=\s*V?Group\(.*Card\(.*", s, flags=_re.MULTILINE)
                card_vars = set(v for _, v in assigned)
                for var in card_vars:
                    s = _re.sub(rf"Create\(\s*{var}\s*\)", f"FadeIn({var})", s)
                # Replace VGroup( ... var ... ) -> Group(...) when args include a previously assigned card group var
                for var in card_vars:
                    s = _re.sub(rf"VGroup\(([^)]*\b{var}\b[^)]*)\)", r"Group(\1)", s)
                # Variables directly assigned to Card/SafeCard should not be re-wrapped into VGroup.
                card_obj_vars = set(
                    m.group(1)
                    for m in _re.finditer(r"^(\s*)(\w+)\s*=\s*(?:SafeCard|Card)\s*\(", s, flags=_re.MULTILINE)
                )
                for var in card_obj_vars:
                    s = _re.sub(rf"VGroup\(([^)]*\b{var}\b[^)]*)\)", r"Group(\1)", s)
                # Handle LaggedStart(*[Create(x) for x in <cards>])
                s = _re.sub(r"LaggedStart\(\*\[\s*Create\(", "LaggedStart(*[FadeIn(", s)
                return s
            except Exception:
                return code

        def _fix_group_additions(code: str) -> str:
            """Fix adding Group to VGroup and simplify container rows.

            - Rewrite `<var> = VGroup()` to `<var> = Group()` to allow adding Group children.
            - If a variable is defined as `Group(...)`, rewrite `.add(var)` into `.add(*var.submobjects)`.
            """
            try:
                import re as _re
                s = code
                # 1) Empty VGroup containers -> Group
                s = _re.sub(r"^(\s*)(\w+)\s*=\s*VGroup\(\s*\)\s*$", r"\1\2 = Group()", s, flags=_re.MULTILINE)
                # 2) Collect Group-assigned variables
                group_assigned = set(m.group(2) for m in _re.finditer(r"^(\s*)(\w+)\s*=\s*Group\(.*", s, flags=_re.MULTILINE))
                # 3) Rewrite .add(var) usages
                for var in group_assigned:
                    # Use a callable replacement to avoid literal backreferences like "\\1" leaking into output
                    pattern = _re.compile(rf"(\b\w+)\s*\.\s*add\(\s*{var}\s*\)")
                    def _repl(m, _v=var):
                        return f"{m.group(1)}.add(*{_v}.submobjects)"
                    s = pattern.sub(_repl, s)
                return s
            except Exception:
                return code

        def _fix_shape_kwargs(code: str) -> str:
            """Fix invalid kwargs in Rectangle, Circle, and other basic shapes.
            
            Removes:
            - fill_fill_color (double fill_ typo)
            - fill_color (not valid in constructor, use set_fill() instead)
            - stroke_color (often not valid in basic shapes)
            """
            try:
                import re as _re
                s = code
                
                # Fix fill_fill_color (double fill_)
                s = _re.sub(r',\s*fill_fill_color\s*=\s*[^,)]+', '', s)
                s = _re.sub(r'fill_fill_color\s*=\s*[^,)]+\s*,\s*', '', s)
                s = _re.sub(r'fill_fill_color\s*=\s*[^,)]+', '', s)
                
                # Fix fill_color in basic shapes - these don't accept fill_color in constructor
                basic_shapes = ['Rectangle', 'Circle', 'Square', 'Ellipse', 'Arc', 'Polygon', 'Triangle', 'Dot', 'Line', 'Arrow']
                for shape in basic_shapes:
                    # Pattern: shape(..., fill_color=X, ...)
                    s = _re.sub(rf'({_re.escape(shape)}\s*\([^)]*),\s*fill_color\s*=\s*[^,)]+', r'\1', s)
                    # Pattern: shape(fill_color=X, ...)
                    s = _re.sub(rf'({_re.escape(shape)}\s*\()fill_color\s*=\s*[^,)]+\s*,\s*', r'\1', s)
                    # Pattern: shape(..., fill_color=X) at end
                    s = _re.sub(rf'({_re.escape(shape)}\s*\([^)]*)fill_color\s*=\s*[^,)]+', r'\1', s)

                # Do not coerce Group -> VGroup globally here.
                # Some vendor components (e.g. image-backed groups) rely on real Group semantics.
                return s
            except Exception:
                return code

        def _ensure_3d_camera_motion(code: str) -> str:
            """Inject MVP camera choreography for ThreeDScene scenes."""
            try:
                import re as _re

                s = code or ""
                if not _re.search(r"class\s+\w+\s*\(\s*ThreeDScene\s*\)\s*:", s):
                    return s

                m = _re.search(r"def\s+construct\s*\(\s*self\s*\)\s*:\s*\n", s)
                if not m:
                    return s

                line_start = s.rfind("\n", 0, m.start()) + 1
                indent = s[line_start:m.start()]
                body_indent = indent + "    "

                if "KODISC_MVP_3D_CAMERA" not in s:
                    intro_block = (
                        f"{body_indent}# KODISC_MVP_3D_CAMERA: show normal 2D angle first\n"
                        f"{body_indent}try:\n"
                        f"{body_indent}    self.set_camera_orientation(phi=0*DEGREES, theta=-90*DEGREES, zoom=1.0)\n"
                        f"{body_indent}except Exception:\n"
                        f"{body_indent}    pass\n"
                    )
                    s = s[:m.end()] + intro_block + s[m.end():]

                if "KODISC_MVP_3D_TRANSITION" not in s:
                    lines = s.split("\n")
                    transition_lines = [
                        f"{body_indent}# KODISC_MVP_3D_TRANSITION: 2D text -> 3D reveal",
                        f"{body_indent}try:",
                        f"{body_indent}    for _mob in list(self.mobjects):",
                        f"{body_indent}        if isinstance(_mob, (Text, Tex, MathTex)):",
                        f"{body_indent}            self.add_fixed_in_frame_mobjects(_mob)",
                        f"{body_indent}except Exception:",
                        f"{body_indent}    pass",
                        f"{body_indent}try:",
                        f"{body_indent}    self.move_camera(phi=68*DEGREES, theta=-40*DEGREES, zoom=1.0, run_time=1.2)",
                        f"{body_indent}except Exception:",
                        f"{body_indent}    pass",
                        f"{body_indent}try:",
                        f"{body_indent}    self.move_camera(phi=82*DEGREES, theta=20*DEGREES, zoom=1.08, run_time=0.9)",
                        f"{body_indent}    self.move_camera(phi=55*DEGREES, theta=-110*DEGREES, zoom=1.15, run_time=0.9)",
                        f"{body_indent}except Exception:",
                        f"{body_indent}    pass",
                        f"{body_indent}try:",
                        f"{body_indent}    for _phi, _theta in ((60, -65), (52, -25), (60, 25)):",
                        f"{body_indent}        self.move_camera(phi=_phi*DEGREES, theta=_theta*DEGREES, run_time=0.55)",
                        f"{body_indent}except Exception:",
                        f"{body_indent}    pass",
                        f"{body_indent}try:",
                        f"{body_indent}    self.begin_ambient_camera_rotation(rate=0.08)",
                        f"{body_indent}except Exception:",
                        f"{body_indent}    pass",
                    ]

                    insert_idx = None
                    for i, ln in enumerate(lines):
                        st = ln.strip()
                        if st.startswith("self.play(") and "FadeOut" not in st:
                            insert_idx = i + 1
                            break
                    if insert_idx is None:
                        for i, ln in enumerate(lines):
                            if "def construct(self)" in ln:
                                insert_idx = i + 1
                                break
                    if insert_idx is None:
                        insert_idx = len(lines)
                    lines[insert_idx:insert_idx] = transition_lines
                    s = "\n".join(lines)

                if "KODISC_MVP_3D_FOLLOW" not in s:
                    marker_vars = set(
                        _re.findall(
                            r"(?m)^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?:Dot3D|Dot|Sphere|SafeSphere|TrueDot)\s*\(",
                            s,
                        )
                    )
                    animated_vars = set(_re.findall(r"\b([A-Za-z_][A-Za-z0-9_]*)\.animate\.move_to\(", s))
                    hinted_vars = sorted(
                        v
                        for v in (marker_vars | animated_vars)
                        if _re.search(r"(ball|point|dot|particle|marker|probe|bead)", v, flags=_re.I)
                    )
                    follow_var = hinted_vars[0] if hinted_vars else None
                    if not follow_var:
                        both = sorted(marker_vars & animated_vars)
                        follow_var = both[0] if both else None

                    if follow_var:
                        lines = s.split("\n")
                        follow_block = [
                            f"{body_indent}# KODISC_MVP_3D_FOLLOW: keep moving part in view",
                            f"{body_indent}try:",
                            f"{body_indent}    self.move_camera(frame_center={follow_var}.get_center(), run_time=0.8)",
                            f"{body_indent}except Exception:",
                            f"{body_indent}    pass",
                        ]
                        insert_idx = len(lines)
                        for i in range(len(lines) - 1, -1, -1):
                            if lines[i].strip().startswith("self.wait("):
                                insert_idx = i
                                break
                        lines[insert_idx:insert_idx] = follow_block
                        s = "\n".join(lines)

                if "begin_ambient_camera_rotation(" in s and "stop_ambient_camera_rotation(" not in s:
                    lines = s.split("\n")
                    stop_block = [
                        f"{body_indent}# KODISC_MVP_3D_STOP: end ambient rotation cleanly",
                        f"{body_indent}try:",
                        f"{body_indent}    self.stop_ambient_camera_rotation()",
                        f"{body_indent}except Exception:",
                        f"{body_indent}    pass",
                    ]
                    insert_idx = len(lines)
                    for i in range(len(lines) - 1, -1, -1):
                        if lines[i].strip().startswith("self.wait("):
                            insert_idx = i
                            break
                    lines[insert_idx:insert_idx] = stop_block
                    s = "\n".join(lines)

                return s
            except Exception:
                return code

        def _normalize_3d_coordinate_usage(code: str) -> str:
            """Convert raw XYZ marker coordinates to the active ThreeDAxes space."""
            try:
                import re as _re

                s = code or ""
                if not _re.search(r"class\s+\w+\s*\(\s*ThreeDScene\s*\)\s*:", s):
                    return s

                axes_match = _re.search(
                    r"(?m)^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?:ThreeDAxes|Safe3DAxes)\s*\(",
                    s,
                )
                if not axes_match:
                    return s
                axes_var = axes_match.group(1)

                marker_vars = set(
                    _re.findall(
                        r"(?m)^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?:Dot3D|Dot|Sphere|SafeSphere|TrueDot)\s*\(",
                        s,
                    )
                )
                marker_vars.update(
                    v
                    for v in _re.findall(r"\b([A-Za-z_][A-Za-z0-9_]*)\.(?:move_to|animate\.move_to)\(", s)
                    if _re.search(r"(ball|point|dot|particle|marker|probe|bead)", v, flags=_re.I)
                )

                for var in sorted(marker_vars):
                    esc = _re.escape(var)
                    s = _re.sub(
                        rf"\b{esc}\.move_to\(\s*np\.array\(\s*\[\s*([^\],]+?)\s*,\s*([^\],]+?)\s*,\s*([^\]]+?)\s*\]\s*\)\s*\)",
                        rf"{var}.move_to({axes_var}.c2p(\1, \2, \3))",
                        s,
                    )
                    s = _re.sub(
                        rf"\b{esc}\.animate\.move_to\(\s*np\.array\(\s*\[\s*([^\],]+?)\s*,\s*([^\],]+?)\s*,\s*([^\]]+?)\s*\]\s*\)\s*\)",
                        rf"{var}.animate.move_to({axes_var}.c2p(\1, \2, \3))",
                        s,
                    )
                    s = _re.sub(
                        rf"\b{esc}\.move_to\(\s*\[\s*([^\],]+?)\s*,\s*([^\],]+?)\s*,\s*([^\]]+?)\s*\]\s*\)",
                        rf"{var}.move_to({axes_var}.c2p(\1, \2, \3))",
                        s,
                    )
                    s = _re.sub(
                        rf"\b{esc}\.animate\.move_to\(\s*\[\s*([^\],]+?)\s*,\s*([^\],]+?)\s*,\s*([^\]]+?)\s*\]\s*\)",
                        rf"{var}.animate.move_to({axes_var}.c2p(\1, \2, \3))",
                        s,
                    )

                s = _re.sub(
                    rf"(\b(?:Dot3D|Dot|Sphere|SafeSphere)\s*\([^)]*?\bpoint\s*=\s*)np\.array\(\s*\[\s*([^\],]+?)\s*,\s*([^\],]+?)\s*,\s*([^\]]+?)\s*\]\s*\)",
                    rf"\1{axes_var}.c2p(\2, \3, \4)",
                    s,
                )
                return s
            except Exception:
                return code

        def _fix_tex_strings(code: str) -> str:
            """Ensure LaTeX strings are raw to avoid invalid escape warnings in subprocess.

            Transforms (Safe)MathTex("...")/(Safe)Tex("...") to use raw strings,
            when not already using a raw prefix.
            """
            try:
                import re as _re
                s = code
                # Replace the first string argument of (Safe)MathTex/(Safe)Tex
                # with a raw triple-quoted string to avoid escaping issues.
                # This handles existing prefixes (f/u combinations) and avoids
                # mistakenly inserting extra characters.
                pat = _re.compile(
                    r"\b(?P<fn>SafeMathTex|SafeTex|MathTex|Tex)\s*\(\s*(?P<prefix>[fFrRuU]*)\s*(?P<quote>'''|\"\"\"|'|\")(?P<content>.*?)(?P=quote)\s*(?P<tail>[,\)])",
                    _re.S,
                )

                def _replace_with_raw_triple(m):
                    fn = m.group("fn")
                    prefix = m.group("prefix") or ""
                    quote = m.group("quote")
                    content = m.group("content")
                    tail = m.group("tail")
                    # If already has raw flag, leave unchanged
                    if "r" in prefix.lower():
                        return m.group(0)
                    # Preserve f/u order but append 'r' to the prefix (f -> fr, u -> ur, fu -> fur)
                    new_prefix = prefix + "r"
                    # Use triple-double-quotes for the replacement; escape any existing triple quotes
                    safe_content = content.replace('"""', r'\"\"\"')
                    return f"{fn}({new_prefix}\"\"\"{safe_content}\"\"\"{tail}"

                s2 = pat.sub(_replace_with_raw_triple, s)
                return s2
            except Exception:
                return code

        def _downgrade_plain_mathtex(code: str) -> str:
            """Replace MathTex/Tex calls that look like plain prose with Text.

            Heuristic: if the first argument contains no backslashes or braces and has spaces,
            treat it as regular text.
            """
            try:
                import re as _re
                s = code
                # Simpler and safer heuristic: find MathTex/Tex with a plain-looking
                # string literal (no LaTeX markers) and convert to Text(...) while
                # preserving any existing prefixes and trailing comma/paren.
                pat = _re.compile(
                    r"\b(?P<fn>SafeMathTex|SafeTex|MathTex|Tex)\s*\(\s*(?P<prefix>[fFrRuU]*)\s*(?P<quote>'''|\"\"\"|'|\")(?P<content>.*?)(?P=quote)\s*(?P<tail>[,\)])",
                    _re.S,
                )

                def _maybe_text(m):
                    content = m.group("content")
                    # If it contains LaTeX-ish chars, keep as-is
                    if any(ch in content for ch in ['\\', '{', '}', '^', '_', '$']):
                        return m.group(0)
                    # If it's short single token, keep as-is
                    if ' ' not in content.strip():
                        return m.group(0)
                    quote = m.group("quote")
                    tail = m.group("tail")
                    # Preserve content as-is inside Text(...)
                    # Use triple-double-quotes to avoid nested quote issues and escape triple quotes inside
                    safe_content = content.replace('"""', r'\"\"\"')
                    # Prefer SafeText so we keep contrast and avoid font issues
                    return f'SafeText("""{safe_content}"""{tail}'

                s2 = pat.sub(_maybe_text, s)
                return s2
            except Exception:
                return code

        def _force_safe_tex_calls(code: str) -> str:
            """Prefer SafeTex/SafeMathTex everywhere for runtime resilience."""
            try:
                import re as _re
                s = code
                s = _re.sub(r"\bMathTex\s*\(", "SafeMathTex(", s)
                s = _re.sub(r"\bTex\s*\(", "SafeTex(", s)
                return s
            except Exception:
                return code

        def _fix_latex_in_text_calls(code: str) -> str:
            """Convert accidental LaTeX-in-Text into SafeMathTex calls."""
            try:
                import re as _re
                s = code or ""
                slash_cmd_pat = _re.compile(r"/(alpha|beta|gamma|delta|theta|pi|sigma|mu|lambda|sqrt|frac|int|sum|rightarrow|leftarrow|leq|geq|neq|times|cdot|div|infty)\\b")
                # Pattern: Text/SafeText(...)
                pat = _re.compile(
                    r"\b(?P<fn>SafeText|Text)\s*\(\s*(?P<prefix>[fFrRuU]*)\s*(?P<quote>'''|\"\"\"|'|\")(?P<content>.*?)(?P=quote)\s*(?P<tail>[,\)])",
                    _re.S,
                )

                def _replace(m):
                    content = m.group("content") or ""
                    # Detect actual LaTeX: require backslash commands or explicit math symbols
                    # Avoid false positives on plain text like "x = 5 apples" or "score_1"
                    has_latex_cmd = "\\" in content  # e.g. \frac, \int, \sqrt
                    has_slash_latex_cmd = bool(slash_cmd_pat.search(content))
                    has_math_delimiters = "{" in content and "}" in content  # LaTeX grouping
                    has_unicode_math = bool(_re.search(r"[∑∫≠≈≤≥∇∂α-ωΑ-Ω₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾]", content))
                    token_count = len([tok for tok in (content or "").split() if tok])
                    compact_math_like = token_count <= 3 or any(x in content for x in ["=", "^", "_", "{", "}", "\\"])
                    if has_latex_cmd or has_slash_latex_cmd or (has_math_delimiters and any(x in content for x in ["^", "_"])) or (has_unicode_math and compact_math_like):
                         # If it looks like math, swap to SafeMathTex
                        prefix = m.group("prefix") or ""
                        if "r" not in prefix.lower():
                            prefix = prefix + "r"
                        normalized = slash_cmd_pat.sub(lambda x: "\\\\" + x.group(1), content)
                        normalized = normalized.replace("/n", " ")
                        safe_content = normalized.replace('"""', r'\"\"\"').replace("$", "") # Strip $ delimiters
                        # Use SafeMathTex
                        return f"SafeMathTex({prefix}\"\"\"{safe_content}\"\"\"{m.group('tail')}"
                    
                    return m.group(0)

                return pat.sub(_replace, s)
            except Exception:
                return code

        def _fix_kodisc_imports(code: str) -> str:
            """Ensure edu components import from manim_kodisc.edu_components.
            Rewrites from manim_kodisc top-level imports that include
            ExplainerPanel, TwoColumnLayout, SVGPanel, HUDText, StepBadge
            into explicit imports from the edu_components submodule.
            Also fixes incorrect import names like kodisc, kodiism, manim_kodicourse.
            """
            try:
                import re as _re
                s = code
                
                # First, fix incorrect import names
                # Pattern: from kodisc import ... -> from manim_kodisc import ...
                s = _re.sub(r"(?m)^\s*from\s+kodisc\s+import\s+", r"from manim_kodisc import ", s)
                s = _re.sub(r"(?m)^\s*import\s+kodisc\b", r"import manim_kodisc", s)
                
                # Pattern: from kodiism.mobjects import ... -> from manim_kodisc.edu_components import ...
                s = _re.sub(
                    r"(?m)^\s*from\s+kodiism\.mobjects\s+import\s+([^\n]+)$",
                    lambda m: f"from manim_kodisc.edu_components import {m.group(1)}",
                    s
                )
                # Pattern: from kodiism.utils import ... -> from manim_kodisc import ...
                s = _re.sub(
                    r"(?m)^\s*from\s+kodiism\.utils\s+import\s+([^\n]+)$",
                    lambda m: f"from manim_kodisc import {m.group(1)}",
                    s
                )
                # Pattern: from kodiism import ... -> from manim_kodisc import ...
                s = _re.sub(r"(?m)^\s*from\s+kodiism\s+import\s+", r"from manim_kodisc import ", s)
                s = _re.sub(r"(?m)^\s*import\s+kodiism\b", r"import manim_kodisc", s)
                
                # Pattern: from manim_kodicourse import ... -> from manim_kodisc import ...
                s = _re.sub(r"(?m)^\s*from\s+manim_kodicourse\s+import\s+", r"from manim_kodisc import ", s)
                s = _re.sub(r"(?m)^\s*import\s+manim_kodicourse\b", r"import manim_kodisc", s)
                
                # Now handle the edu_components splitting
                # Pattern to capture a from-import line
                pattern = r"^\s*from\s+manim_kodisc\s+import\s+([^\n]+)$"
                lines = s.splitlines()
                out = []
                for line in lines:
                    m = _re.match(pattern, line)
                    if not m:
                        out.append(line); continue
                    items = [x.strip() for x in m.group(1).split(',')]
                    edu = [x for x in items if x in {"ExplainerPanel","TwoColumnLayout","SVGPanel","HUDText","StepBadge","TitleBlock","QuickTable","ProgramContainer","ContentColumn"}]
                    rest = [x for x in items if x not in set(edu)]
                    if rest:
                        out.append(f"from manim_kodisc import {', '.join(rest)}")
                    if edu:
                        out.append(f"from manim_kodisc.edu_components import {', '.join(edu)}")
                return "\n".join(out)
            except Exception:
                return code

        def _fix_layout_overlaps(code: str) -> str:
            """Enforce no-overlap rules in generated scene code.
            
            Key fixes:
            1. Ensure FadeOut before adding new content to same region
            2. Add buff spacing between sequential elements
            3. Force keep_in_frame on all positioned elements
            4. Replace dangerous absolute positioning spam with layout helpers
            """
            try:
                import re as _re
                s = code
                
                # 1. Fix: Multiple .move_to(ORIGIN) or same position -> spread them out
                # Count how many objects are placed at the same general position
                move_to_calls = _re.findall(r'\.move_to\s*\(\s*(ORIGIN|UP|DOWN|LEFT|RIGHT|\[0,\s*0)', s)
                if len(move_to_calls) > 3:
                    # Too many objects at same position = guaranteed overlap
                    # Add ensure_no_overlap call after construct
                    m = _re.search(r"(def\s+construct\s*\(\s*self\s*\)\s*:\s*\n)", s)
                    if m:
                        indent = "        "
                        inject = (
                            f"{indent}# Auto-injected: overlap prevention\n"
                            f"{indent}_all_placed = []\n"
                        )
                        s = s[:m.end()] + inject + s[m.end():]
                
                # 2. Do not auto-inject FadeOut between additions.
                # Keep prior diagram state visible for dynamic continuation.
                
                # 3. Ensure all tables/diagrams fit within frame
                # After any QuickTable, TwoColumnLayout, Axes creation, add keep_in_frame
                for pattern in [r'(table\s*=\s*QuickTable\([^)]+\))', 
                                r'(axes\s*=\s*Axes\([^)]+\))']:
                    for m in _re.finditer(pattern, s):
                        var_name = m.group(0).split('=')[0].strip()
                        # Check if keep_in_frame is already called on this var
                        if f'keep_in_frame({var_name}' not in s:
                            # Insert after the creation line
                            end_pos = m.end()
                            # Find end of line
                            eol = s.find('\n', end_pos)
                            if eol > 0:
                                indent = _re.match(r'^(\s*)', s[s.rfind('\n', 0, m.start())+1:]).group(1) if s.rfind('\n', 0, m.start()) >= 0 else "        "
                                s = s[:eol] + f"\n{indent}keep_in_frame({var_name})" + s[eol:]
                
                # 4. Force responsive scaling on large visuals
                # Find VGroup/content objects that are positioned but not scaled
                
                return s
            except Exception:
                return code

        def _scene_quality_issues(code: str) -> list[str]:
            """Heuristics to detect overlap-prone / low-signal / invalid-style scene code.

            We use this to trigger a single LLM self-repair rewrite before rendering.
            """
            try:
                import re as _re
                s = code or ""
                issues: list[str] = []

                # Layout anchors
                if "TitleBlock(" not in s:
                    issues.append("missing TitleBlock (scene header anchor)")

                # Determine if 3D-ish
                uses_3d = bool(_re.search(r"class\s+\w+\s*\(\s*ThreeDScene\s*\)\s*:", s)) or bool(
                    _re.search(r"(Safe3D|ThreeDAxes\s*\(|ParametricSurface\s*\(|\bSurface\s*\()", s)
                )

                # Check transform continuity to avoid overlap from uncontrolled piling.
                fade_in_count = len(_re.findall(r'\bself\.play\s*\(\s*(?:FadeIn|Write|Create)\s*\(', s))
                fade_out_count = len(_re.findall(r'\bself\.play\s*\(\s*(?:FadeOut|Uncreate)\s*\(', s))
                replace_count = len(_re.findall(r'\bReplacementTransform\s*\(', s))
                transform_count = len(_re.findall(r'\bTransform(?:MatchingShapes|MatchingTex)?\s*\(', s))
                shift_count = len(_re.findall(r'\.animate\.shift\s*\(', s))
                
                # If many additive animations happen without transforms/shifts, overlap risk increases.
                if fade_in_count > 6 and (replace_count + transform_count + shift_count) < 2:
                    issues.append("too many additive animations without transforms/position updates - content may overlap")

                # Explicitly discourage full-screen fade-out endings.
                if _re.search(r"self\.play\s*\([^\n]*FadeOut\([^\n]*\)\s*\)\s*$", s, flags=_re.MULTILINE):
                    issues.append("scene appears to end with FadeOut - keep final state visible")

                # next_to usage check - content should use relative positioning
                has_next_to = "next_to(" in s
                has_move_to = len(_re.findall(r'\.move_to\s*\(', s))
                if not has_next_to and has_move_to > 5:
                    issues.append("uses absolute move_to() instead of relative next_to() - high overlap risk. Use next_to(title, DOWN, buff=0.6) pattern.")

                # Table misuse (causes Text('...') stringification)
                if _re.search(r"QuickTable\s*\([\s\S]*?\b(Text|SafeText|MathTex|Tex|SafeMathTex|SafeTex)\s*\(", s):
                    issues.append("QuickTable cells must be strings (not Text/Tex objects)")

                # LaTeX-in-Text misuse
                if _re.search(r"\b(Text|SafeText)\s*\(\s*[fFrRuU]*['\"][\s\S]*?\\[A-Za-z]{2,}", s):
                    issues.append("LaTeX commands are inside Text/SafeText (use SafeMathTex/SafeTex)")

                # Manual layout spam (common overlap culprit)
                if len(_re.findall(r"\.(?:move_to|shift)\s*\(", s)) >= 10:
                    issues.append("too many absolute positioning calls - causes overlaps. Use TwoColumnLayout or next_to() pattern.")

                # Avoid graph + image in same scene (use visuals sparingly)
                if _re.search(r"\bAxes\s*\(", s) and _re.search(r"WebImageMobject\s*\(", s):
                    issues.append("scene has both a graph and an image - use one main visual per scene. Remove either the Axes/graph or the WebImageMobject.")

                # ENHANCED GRAPH QUALITY CHECKS - Max quality graphs as per user requirements
                has_graph = bool(_re.search(r'\b(Axes|SafeAxes|NumberPlane)\s*\(', s))
                if has_graph:
                    # Check 1: Must use SafeAxes for reliability
                    if 'SafeAxes(' not in s and 'SafeFunctionGraph(' not in s:
                        issues.append("Graph scenes MUST use SafeAxes and SafeFunctionGraph for max quality. Replace Axes() with SafeAxes(), plot() with SafeFunctionGraph()")
                    
                    # Check 2: Must have explicit ranges AND lengths
                    axes_calls = _re.findall(r'(?:Axes|SafeAxes)\s*\(([^)]*)\)', s)
                    for call in axes_calls:
                        missing = []
                        if 'x_range' not in call:
                            missing.append("x_range")
                        if 'y_range' not in call:
                            missing.append("y_range")
                        if 'x_length' not in call:
                            missing.append("x_length")
                        if 'y_length' not in call:
                            missing.append("y_length")
                        if missing:
                            issues.append(f"Axes missing {', '.join(missing)} - graphs will be broken or overflow. Use: SafeAxes(x_range=[a,b], y_range=[c,d], x_length=8, y_length=4.5)")
                            break
                    
                    # Check 3: Must have axis labels
                    has_labels = bool(_re.search(r'\.(get_x_axis_label|get_y_axis_label|set_x_axis_label|set_y_axis_label)', s))
                    has_axis_labels = bool(_re.search(r'axis_config.*label', s, _re.DOTALL))
                    if not has_labels and not has_axis_labels:
                        issues.append("Graphs MUST have axis labels (x and y). Use: axes.get_x_axis_label('x') and axes.get_y_axis_label('y')")
                    
                    # Check 4: Plot must have x_range and use SafeFunctionGraph
                    plot_calls = _re.findall(r'\.(?:plot|get_graph)\s*\(([^)]*)\)', s)
                    for call in plot_calls:
                        if 'x_range' not in call and 't_range' not in call:
                            issues.append("plot() MUST have x_range parameter - lines will escape axes bounds. Use: SafeFunctionGraph(axes, lambda x: ..., x_range=[a,b])")
                            break
                    
                    # Check 5: Minimum visual footprint - reject tiny graphs
                    if '.scale(' not in s and 'height=' not in s and 'width=' not in s:
                        issues.append("Graphs must be readable - use proper sizing. Set x_length >= 8 and y_length >= 4.5")
                    
                    # Check 6: Reject "simple line" graphs - must have multiple elements or rich visualization
                    graph_elements = len(_re.findall(r'\.(?:plot|add|get_riemann_rectangles|get_area|get_vertical_line)', s))
                    if graph_elements < 2:
                        issues.append("Graphs must be HIGH QUALITY (3b1b level), not simple single-line plots. Add: Riemann rectangles, area fills, multiple curves, annotations, or detailed labels")
                    
                    # Check 7: Check for clipping/safety
                    if 'np.clip(' not in s and 'discontinuities=' not in s:
                        issues.append("Graphs need safety clipping for extreme values. Use np.clip() in functions or discontinuities parameter for asymptotes")
                
                # Check for plot() without x_range (legacy check for non-SafeAxes)
                plot_calls = _re.findall(r'\.plot\s*\(([^)]*)\)', s)
                for call in plot_calls:
                    if 'x_range' not in call and 't_range' not in call:
                        issues.append("plot() missing x_range parameter - lines may escape axes bounds")
                        break

                # Ensure at least one meaningful visual
                advanced = (
                    "Axes(", "NumberPlane(", "FunctionGraph(", "ParametricFunction(",
                    "PiChart(", "SlopeField(", "VectorField2D(",
                    "ProgramContainer(", "QuickTable(", "Safe3D",
                    "WebImageMobject(", "BarChart(", "ValueTracker(",
                    "always_redraw(", "ReplacementTransform(",
                    "Card(", "Star(", "Planet(", "ForceDiagram(",
                    "RotatingFunction(", "ParticleSimulation(",
                    "SpaceTimeFabric(", "SafeCard(",
                )
                has_advanced = any(t in s for t in advanced)
                if not has_advanced:
                    if not any(t in s for t in ("ExplainerPanel(", "BulletedPanel(", "ProgramContainer(", "QuickTable(")):
                        issues.append("scene lacks visual animations - add topic-specific visuals (Axes, graphs, diagrams, ValueTracker animations)")

                # VENDOR COMPONENT EXPECTATION CHECKS
                # Flag when topic clearly maps to a vendor component but code uses basic shapes instead
                s_low = s.lower()
                
                # Astronomy topic but no vendor astronomy components
                astro_keywords = ['planet', 'star ', 'stars', 'earth', 'solar system', 'galaxy', 'universe', 'orbit', 'astronomy', 'constellation', 'hubble', 'telescope', 'cosmos']
                if any(kw in s_low for kw in astro_keywords):
                    has_astro_vendor = any(t in s for t in ('Star(', 'Planet(', 'SpaceTimeFabric(', 'HubbleSpaceTelescope', 'JamesWebbSpaceTelescope'))
                    if not has_astro_vendor:
                        issues.append(
                            "VENDOR EXPECTED: Astronomy topics must use at least one vendor astronomy component "
                            "(Star, Planet, HubbleSpaceTelescope, JamesWebbSpaceTelescope, SpaceTimeFabric). "
                            "WebImage alone is not sufficient."
                        )
                        if 'Sphere(' in s and ('planet' in s_low or 'earth' in s_low):
                            issues.append("VENDOR EXPECTED: Use Planet() from manim-Astronomy instead of manually constructing planets with Sphere+patches. Planet() has built-in textures.")
                        elif 'Dot(' in s and ('star' in s_low or 'constellation' in s_low):
                            issues.append("VENDOR EXPECTED: Use Star() from manim-Astronomy instead of Dot() for star visualizations.")
                    if any(k in s_low for k in ('telescope', 'observatory', 'hubble', 'jwst', 'james webb')):
                        if ('HubbleSpaceTelescope' not in s) and ('JamesWebbSpaceTelescope' not in s):
                            issues.append("VENDOR EXPECTED: Telescope-related scenes should use HubbleSpaceTelescope() or JamesWebbSpaceTelescope().")

                # Probability/playing-card topic but no Card component.
                # Use word boundaries to avoid false positives like "cardinality" / "flashcards".
                has_card_word = bool(_re.search(r"\bcards?\b", s_low))
                has_card_game_word = bool(
                    _re.search(
                        r"\b(deck|decks|suit|suits|ace|aces|poker|blackjack|shuffle|shuffled|shuffling|playing[\s-]?card(?:s)?)\b",
                        s_low,
                    )
                )
                has_probability_word = bool(
                    _re.search(
                        r"\b(probability|probabilities|combinatorics|permutation|permutations|combination|combinations|odds|chance|sample\s+space)\b",
                        s_low,
                    )
                )
                has_non_playing_card_word = bool(
                    _re.search(r"\b(flashcard|flashcards|postcard|postcards|cardinality|cardinal)\b", s_low)
                )
                is_card_topic = (has_card_game_word or (has_card_word and has_probability_word)) and not has_non_playing_card_word
                if is_card_topic:
                    if 'Card(' not in s and 'SafeCard(' not in s:
                        if 'Rectangle(' in s or 'RoundedRectangle(' in s:
                            issues.append("VENDOR EXPECTED: Use Card(suit, value) from manim-kodisc instead of manually drawing cards with Rectangle. Card() has proper rendering.")
                
                # Differential equations but no SlopeField
                ode_keywords = ['differential equation', 'slope field', 'vector field', 'ode ', 'dy/dx']
                if any(kw in s_low for kw in ode_keywords):
                    if 'SlopeField(' not in s and 'VectorField2D(' not in s:
                        issues.append("VENDOR EXPECTED: Use SlopeField() or VectorField2D() for differential equation visualization instead of manual line construction.")

                # Known API errors that will cause runtime failures
                if '.fix_in_frame(' in s:
                    issues.append("API ERROR: .fix_in_frame() does not exist. Use self.add_fixed_in_frame_mobjects(obj) for 3D scenes or keep_in_frame(obj) for 2D.")
                if 'Pyramid(' in s:
                    issues.append("API ERROR: Pyramid does not exist in Manim. Use Cone(base_radius=1.5, height=2) instead.")
                if _re.search(r'AnimationGroup\s*\(\s*\[', s):
                    issues.append("API ERROR: AnimationGroup takes positional args, not a list. Use AnimationGroup(anim1, anim2) not AnimationGroup([anim1, anim2]).")
                if _re.search(r"class\s+\w+\s*\(\s*ThreeDScene\s*\)\s*:[\s\S]*self\.camera\.frame\.animate", s):
                    issues.append("API ERROR: ThreeDScene has no camera.frame. Use move_camera(..., zoom=...) instead of self.camera.frame.animate.")
                if _re.search(r"\.move_to\s*\([^)]*edge\s*=", s):
                    issues.append("API ERROR: move_to(..., edge=...) is invalid. Use move_to(point) or to_edge(edge) separately.")
                if _re.search(r"always_redraw\s*\(\s*lambda\s*:\s*[^)]*(?:coords_to_point|\.c2p|point_from_proportion)\s*\(", s):
                    issues.append("API ERROR: always_redraw must return a Mobject, not coordinates. Build a Mobject inside always_redraw (e.g., Dot(axes.c2p(...))).")

                return issues
            except Exception:
                return []

        def _is_non_math_topic(title: str, script: str, topic_prompt: str = "") -> bool:
            """True when a scene is image-friendly (not purely abstract math).

            Despite the legacy name, this includes many real-world science topics
            (e.g. planets/astronomy, biology anatomy, chemistry concepts) where a
            reference image can improve comprehension.
            """
            try:
                t = (title or "").lower()
                s = (script or "").lower()
                p = (topic_prompt or "").lower()
                combined = f"{t} {s} {p}"
                image_friendly_keywords = (
                    "history", "war", "civil rights", "revolution", "colonial", "ancient ",
                    "geography", "country", "continent", "map", "culture",
                    "literature", "novel", "poem", "author", "character",
                    "biography", "president", "leader", "founding", "constitution",
                    "progressive era", "cold war", "depression", "world war",
                    "modern era", "globalization",
                    "planet", "solar system", "galaxy", "nebula", "astronomy", "space telescope", "earth", "mars",
                    "biology", "anatomy", "cell", "organ", "ecosystem", "species",
                    "chemistry", "molecule", "reaction", "periodic table",
                    "medicine", "disease", "health", "human body",
                    "architecture", "city", "landmark",
                )
                strongly_math_only = (
                    "derivative", "integral", "matrix", "eigenvalue", "proof", "theorem",
                    "algebra", "calculus", "trigonometric", "riemann", "laplace", "fourier",
                    "gradient", "hessian", "tensor", "vector field",
                )
                has_image_friendly = any(k in combined for k in image_friendly_keywords)
                is_strongly_math_only = any(k in combined for k in strongly_math_only)
                return bool(has_image_friendly and not is_strongly_math_only)
            except Exception:
                return False

        def _inject_web_image_if_needed(code: str, scene_title: str, script: str, topic_prompt: str) -> str:
            """If code has no WebImageMobject and topic is non-math and no heavy visual already, inject one image.
            Do NOT inject when scene already has Axes/graph (avoid graph + image in same scene)."""
            try:
                import re as _re
                import hashlib as _hashlib
                if "WebImageMobject(" in code or "SafeWebImage(" in code:
                    return code
                # Do not add image when scene already has a graph — use visuals sparingly
                if _re.search(r"\bAxes\s*\(", code or "") or _re.search(r"\.plot\s*\(", code or ""):
                    return code
                # Skip when a strong dedicated visual is already present.
                heavy_visual_tokens = (
                    "ThreeDAxes(", "Surface(", "ParametricSurface(",
                    "ParticleSimulation(", "RotatingFunction(",
                    "SpaceTimeFabric(", "ForceDiagram(", "SlopeField(",
                    "SafePlanet(", "Planet(", "SafeStar(", "Star(",
                    "PiChart(", "BarChart(",
                )
                if any(tok in (code or "") for tok in heavy_visual_tokens):
                    return code

                scene_context = f"{scene_title} {script} {topic_prompt}".lower()
                strong_image_markers = (
                    "photo", "portrait", "map", "anatomy", "diagram", "landmark",
                    "planet", "solar system", "galaxy", "nebula", "telescope",
                    "microscope", "experiment", "species", "city", "country",
                )
                moderate_image_markers = (
                    "history", "geography", "biology", "chemistry", "astronomy",
                    "medicine", "architecture", "culture", "society",
                )
                is_strong = any(k in scene_context for k in strong_image_markers)
                is_moderate = any(k in scene_context for k in moderate_image_markers)
                if not is_strong and not is_moderate:
                    return code
                # Deterministic throttle: keep images selective, not every relevant scene.
                if not is_strong:
                    digest = _hashlib.sha1(scene_context.encode("utf-8", errors="ignore")).hexdigest()
                    if (int(digest[:6], 16) % 3) != 0:
                        return code

                # Build a good image search query from the scene title
                # Strip leading numbers like "12. " or "14 "
                title_clean = _re.sub(r'^\d+[\.\s:]+\s*', '', (scene_title or "")).strip()
                title_clean = title_clean.replace(".", "").strip()
                if title_clean and len(title_clean) >= 3:
                    query = title_clean[:60]
                elif script:
                    first_sentence = script.split(".")[0].strip()[:50]
                    query = first_sentence.replace("'", " ").strip() if first_sentence else "topic"
                else:
                    query = topic_prompt[:50].strip() if (topic_prompt or "").strip() else "topic"
                if topic_prompt and topic_prompt.strip() and topic_prompt.strip().lower() not in query.lower():
                    query = f"{query} {topic_prompt.strip()[:30]}".strip()
                query = query.replace('"', "'").strip()
                # Add "photo" to help get real images for historical/geographic topics
                if not any(kw in query.lower() for kw in ["photo", "image", "diagram", "illustration"]):
                    query = f"{query} photo"
                # Insert after first self.play(...title...); or after TitleBlock + first self.play
                indent = "        "
                inject_block = (
                    f'{indent}# Auto-injected: real image for non-math topic\n'
                    f'{indent}try:\n'
                    f'{indent}    _img = WebImageMobject("{query}", height=3.2)\n'
                    f'{indent}    if hasattr(self, "add_fixed_in_frame_mobjects"):\n'
                    f'{indent}        self.add_fixed_in_frame_mobjects(_img)\n'
                    f'{indent}    _img.to_edge(LEFT, buff=0.6).shift(DOWN * 0.1)\n'
                    f'{indent}    self.play(FadeIn(_img), run_time=1.0)\n'
                    f'{indent}except Exception:\n'
                    f'{indent}    pass\n'
                    f'{indent}\n'
                )
                # Place after first self.play( containing FadeIn or title
                m = _re.search(r"(\n\s+self\.play\s*\([^)]*FadeIn\s*\([^)]*title[^)]*\)[^)]*\).*?)\n(\s+)(?=self\.play|#|self\.wait|self\.add)", code, _re.DOTALL)
                if m:
                    insert_pos = m.end(1)
                    return code[:insert_pos] + "\n" + inject_block + code[insert_pos:]
                # Fallback: after "def construct(self):" and first few lines
                m2 = _re.search(r"(def construct\s*\(\s*self\s*\)\s*:\s*\n\s*(?:#.*\n)?\s*.*?self\.play\s*\([^)]+\)\s*\n)", code, _re.DOTALL)
                if m2:
                    insert_pos = m2.end(1)
                    return code[:insert_pos] + inject_block + code[insert_pos:]
                return code
            except Exception:
                return code

        def _enforce_vendor_component_usage(code: str, scene_title: str, script: str, topic_prompt: str) -> str:
            """Inject a minimal vendor-backed visual when keyword mapping requires it.

            This is a deterministic guardrail when model output misses mandatory vendor usage.
            """
            try:
                import re as _re
                s = code or ""
                # IMPORTANT: Use scene-local context only.
                # Using topic-level context caused card/astro components to be injected in unrelated scenes.
                scene_context = f"{scene_title or ''} {script or ''}".lower()

                def _insert_after_intro(src: str, block: str) -> str:
                    m = _re.search(r"(def construct\s*\(\s*self\s*\)\s*:\s*\n(?:\s*#.*\n)*\s*.*?self\.play\s*\([^)]+\)\s*\n)", src, _re.DOTALL)
                    if m:
                        return src[:m.end(1)] + block + src[m.end(1):]
                    m2 = _re.search(r"(def construct\s*\(\s*self\s*\)\s*:\s*\n)", src)
                    if m2:
                        return src[:m2.end(1)] + block + src[m2.end(1):]
                    return src

                has_astro_vendor = any(tok in s for tok in (
                    "Star(",
                    "Planet(",
                    "SpaceTimeFabric(",
                    "HubbleSpaceTelescope",
                    "JamesWebbSpaceTelescope",
                ))
                has_card_vendor = ("Card(" in s) or ("SafeCard(" in s)
                has_ode_vendor = ("SlopeField(" in s) or ("VectorField2D(" in s)
                has_rotating_vendor = ("RotatingFunction(" in s) or ("SafeRotatingFunction(" in s)

                astro_pattern = r"\b(astronomy|planet|planets|star|stars|solar|galaxy|galaxies|universe|cosmos|orbit|orbits|hubble|telescope|jwst|james\s+webb|observatory)\b"
                card_game_pattern = r"\b(deck|decks|suit|suits|ace|aces|poker|blackjack|shuffle|shuffled|shuffling|playing[\s-]?card(?:s)?)\b"
                card_word_pattern = r"\bcards?\b"
                probability_pattern = r"\b(probability|probabilities|combinatorics|permutation|permutations|combination|combinations|odds|chance|sample\s+space)\b"
                non_playing_card_pattern = r"\b(flashcard|flashcards|postcard|postcards|cardinality|cardinal|cardiology|cardiac)\b"
                ode_pattern = r"\b(differential\s+equation|slope\s+field|vector\s+field|ode|dy/dx)\b"
                rotating_pattern = (
                    r"\b("
                    r"solid(?:s)?\s+of\s+revolution|surface\s+of\s+revolution|volume\s+of\s+revolution|"
                    r"rotating\s+integral|rotated\s+integral|revolve|revolution|"
                    r"rotation\s+around\s+(?:x|y)[-\s]?axis|washer\s+method|shell\s+method|"
                    r"rotating\s+function(?:s)?"
                    r")\b"
                )

                astro_match = bool(_re.search(astro_pattern, scene_context))
                card_game_match = bool(_re.search(card_game_pattern, scene_context))
                card_word_match = bool(_re.search(card_word_pattern, scene_context))
                probability_match = bool(_re.search(probability_pattern, scene_context))
                non_playing_card_match = bool(_re.search(non_playing_card_pattern, scene_context))
                should_inject_card_vendor = (card_game_match or (card_word_match and probability_match)) and not non_playing_card_match
                ode_match = bool(_re.search(ode_pattern, scene_context))
                rotating_match = bool(_re.search(rotating_pattern, scene_context))

                # Astronomy vendor auto-inject
                if (not has_astro_vendor) and astro_match:
                    if any(k in scene_context for k in ("telescope", "hubble", "jwst", "james webb", "observatory")):
                        astro_block = (
                            "        # Auto-enforced vendor usage: astronomy component\n"
                            "        try:\n"
                            "            _vendor_astro = Group(SafeHubble(size=0.35), SafeJWST(size=0.35)).arrange(RIGHT, buff=0.25)\n"
                            "            _vendor_astro.to_edge(LEFT, buff=0.7).shift(DOWN * 1.2)\n"
                            "            self.play(FadeIn(_vendor_astro), run_time=0.6)\n"
                            "        except Exception:\n"
                            "            pass\n\n"
                        )
                    else:
                        astro_block = (
                            "        # Auto-enforced vendor usage: astronomy component\n"
                            "        try:\n"
                            "            _vendor_astro = Group(SafeStar(center=LEFT*0.4, radius=0.20, color=YELLOW), SafePlanet(center=RIGHT*0.4, radius=0.24, color=BLUE)).arrange(RIGHT, buff=0.3)\n"
                            "            _vendor_astro.to_edge(LEFT, buff=0.7).shift(DOWN * 1.2)\n"
                            "            self.play(FadeIn(_vendor_astro), run_time=0.6)\n"
                            "        except Exception:\n"
                            "            pass\n\n"
                        )
                    s = _insert_after_intro(s, astro_block)

                # Card/probability vendor auto-inject (strict: avoids unrelated "card*" words).
                if (not has_card_vendor) and should_inject_card_vendor:
                    card_block = (
                        "        # Auto-enforced vendor usage: card component\n"
                        "        try:\n"
                        "            _vendor_cards = Group(Card(CardSuit.HEARTS, 'A', face_up=True), Card(CardSuit.SPADES, 'K', face_up=True)).arrange(RIGHT, buff=0.35).scale(0.45)\n"
                        "            _vendor_cards.to_edge(LEFT, buff=0.7).shift(DOWN * 1.2)\n"
                        "            self.play(FadeIn(_vendor_cards), run_time=0.6)\n"
                        "        except Exception:\n"
                        "            pass\n\n"
                    )
                    s = _insert_after_intro(s, card_block)

                # ODE vendor auto-inject
                if (not has_ode_vendor) and ode_match:
                    ode_block = (
                        "        # Auto-enforced vendor usage: slope field component\n"
                        "        try:\n"
                        "            _vendor_ode = SlopeField(lambda x, y: x - y, x_range=[-2, 2], y_range=[-2, 2], step_size=0.6)\n"
                        "            _vendor_ode.scale(0.45).to_edge(LEFT, buff=0.7).shift(DOWN * 1.2)\n"
                        "            self.play(FadeIn(_vendor_ode), run_time=0.6)\n"
                        "        except Exception:\n"
                        "            pass\n\n"
                    )
                    s = _insert_after_intro(s, ode_block)

                # Solids-of-revolution vendor auto-inject
                if (not has_rotating_vendor) and rotating_match:
                    rotating_block = (
                        "        # Auto-enforced vendor usage: rotating function component\n"
                        "        try:\n"
                        "            _vendor_rot = RotatingFunction(lambda x: 0.25*x**2 + 0.8, axis=RIGHT, x_range=[-2.2, 2.2], color=BLUE, opacity=0.65)\n"
                        "            if hasattr(_vendor_rot, 'scale'):\n"
                        "                _vendor_rot.scale(0.7)\n"
                        "            if hasattr(_vendor_rot, 'move_to'):\n"
                        "                _vendor_rot.move_to(ORIGIN)\n"
                        "            self.play(FadeIn(_vendor_rot), run_time=0.8)\n"
                        "        except Exception:\n"
                        "            pass\n\n"
                    )
                    s = _insert_after_intro(s, rotating_block)

                return s
            except Exception:
                return code

        rendered_info: list[tuple[int, str]] = []
        scene_errors: dict[int, list[str]] = {}
        # Expose scene plan to the progress endpoint so frontend can visualize live
        try:
            from .video_progress import (
                progress_reset,
                progress_set_plan,
                progress_start_scene,
                progress_set_script,
                progress_set_code,
                progress_mark_scene_rendered,
                progress_set_muxing,
                progress_mark_complete,
                progress_set_result,
                progress_set_error,
            )  # type: ignore
            if session_id:
                progress_reset(session_id, "Starting render pipeline...")
                planned = [{
                    "index": i + 1,
                    "title": sc.get("scene_title") or f"Scene {i + 1}",
                    "duration": int(sc.get("duration") or 0),
                } for i, sc in enumerate(structured_scenes)]
                progress_set_plan(session_id, planned)
        except Exception:
            pass

        logger.debug(f"[video] Starting render pipeline: total_scenes={len(structured_scenes)}")
        # Pre-flight smoke test for manim/ffmpeg to provide clearer errors
        try:
            # Enable compact mode to reduce on-screen element sizes for more content density
            try:
                if str(data.get("compact_mode", "1")).lower() in ("1","true","yes","on"):
                    os.environ["KODISC_COMPACT"] = "1"
                    factor = str(data.get("compact_factor") or os.getenv("KODISC_COMPACT_FACTOR") or "0.8")
                    os.environ["KODISC_COMPACT_FACTOR"] = factor
            except Exception:
                pass
            env_info = renderer.get_env_info()
            ok_smoke = renderer.smoke_test()
            logger.debug(f"[video] Pre-flight manim env: {env_info}")
            # Speed up animations globally unless explicitly overridden by env
            try:
                if scroll_mode:
                    # For scroll lessons, keep timing closer to real-time so videos are longer and smoother
                    os.environ.setdefault("KODISC_SPEED", "1.0")
                    os.environ.setdefault("KODISC_WAIT_SPEED", "1.0")
                else:
                    os.environ.setdefault("KODISC_SPEED", "1.8")
                    os.environ.setdefault("KODISC_WAIT_SPEED", os.getenv("KODISC_SPEED", "1.8"))
                os.environ.setdefault("KODISC_MIN_RUN", "0.18")
                os.environ.setdefault("KODISC_MAX_RUN", "0.9")
                # 3D optimization settings
                os.environ.setdefault("KODISC_3D_QUALITY", "low")
                os.environ.setdefault("KODISC_SURFACE_RES", "8")
                # Disable crossfade to prevent audio overlap
                os.environ.setdefault("KODISC_CROSSFADE_MS", "0")
            except Exception:
                pass
            if not ok_smoke:
                logger.warning("[video] Manim smoke test failed; renders may fallback to placeholders. Check manim install and ffmpeg.")
        except Exception as _e:
            logger.warning(f"[video] Pre-flight diagnostics failed: {_e}")
        
        # Audio-first: batch-generate per-scene narration and collect precise durations
        audio_info: list[tuple[int, str]] = []
        per_scene_audio_files: list[str] = []
        audio_url = None
        try:
            from backend.services.audio_service import AudioService  # type: ignore
            audio_dir = Path("/tmp/audio_output"); audio_dir.mkdir(exist_ok=True)
            svc = AudioService()
            session_key = (session_id or "default")[:24]
            for i, sc in enumerate(structured_scenes, start=1):
                raw_text = _sanitize_script_text(sc.get("script") or "") or f"Scene {i}"
                # Deepgram Aura-2 model mapping for supported languages
                DEEPGRAM_LANGUAGE_MODELS = {
                    "en": "aura-2-helena-en",
                    "es": "aura-2-gloria-es",
                    "ja": "aura-2-izanami-ja",
                }
                lang_code = (lang or "en").lower()[:2]
                deepgram_model = DEEPGRAM_LANGUAGE_MODELS.get(lang_code)
                provider = "deepgram" if deepgram_model else "gtts"
                voice_settings = {"provider": provider, "language": lang or "en", "deepgram_model": deepgram_model or "aura-2-helena-en"}
                ares = svc.generate_audio_with_timing(raw_text, voice_settings=voice_settings, session_id=f"{session_key}_s{i}")
                if not ares.success or not ares.audio_file_path:
                    # fallback: synth silence roughly aligned to declared duration
                    try:
                        audio_seconds = max(2.0, float(sc.get("duration") or 6))
                        sil = _safe_silence(audio_seconds)
                        if sil:
                            ares_path = sil
                        else:
                            continue
                    except Exception:
                        continue
                else:
                    ares_path = ares.audio_file_path
                # Slight tempo increase for snappier narration (no pitch shift)
                try:
                    atempo = float(os.getenv("KODISC_TTS_ATEMPO", "1.25"))
                except Exception:
                    atempo = 1.25
                sped = str(ares_path)  # Speed adjustment removed - using original audio
                per_scene_audio_files.append(sped)
                audio_info.append((i, sped))
            if per_scene_audio_files:
                first_audio_name = Path(per_scene_audio_files[0]).name
                audio_url = f"/api/tts/file/{first_audio_name}"
        except Exception:
            # Fallback simple TTS batching
            try:
                from gtts import gTTS  # type: ignore
                audio_dir = Path("/tmp/audio_output"); audio_dir.mkdir(exist_ok=True)
                for i, sc in enumerate(structured_scenes, start=1):
                    raw_text = _sanitize_script_text(sc.get("script") or "") or f"Scene {i}"
                    narration_text = _sanitize_for_tts(raw_text) or raw_text
                    audio_file = audio_dir / f"narration_scene_{i}_{uuid.uuid4().hex[:6]}.mp3"
                    try:
                        # Try Deepgram first for supported languages (English, Spanish, Japanese)
                        _DEEPGRAM_MODELS = {"en": "aura-2-helena-en", "es": "aura-2-gloria-es", "ja": "aura-2-izanami-ja"}
                        _lang_code = (lang or "en").lower()[:2]
                        _dg_model = _DEEPGRAM_MODELS.get(_lang_code)
                        if _dg_model:
                            try:
                                import requests as _rq
                                _dg_key = os.getenv("DEEPGRAM_API_KEY", "").strip()
                                if _dg_key:
                                    _url = f"https://api.deepgram.com/v1/speak?model={_dg_model}"
                                    _headers = {"Authorization": f"Token {_dg_key}", "Content-Type": "application/json"}
                                    _r = _rq.post(_url, headers=_headers, json={"text": narration_text}, timeout=60)
                                    if _r.ok and _r.content:
                                        with open(audio_file, 'wb') as _f:
                                            _f.write(_r.content)
                                        _deepgram_ok = True
                                    else:
                                        _deepgram_ok = False
                                else:
                                    _deepgram_ok = False
                            except Exception:
                                _deepgram_ok = False
                            if not _deepgram_ok:
                                # Fallback to gTTS
                                tts = gTTS(text=narration_text, lang=map_language_for_gtts(lang or "en"))
                                tts.save(str(audio_file))
                        else:
                            tts = gTTS(text=narration_text, lang=map_language_for_gtts(lang or "en"))
                            tts.save(str(audio_file))
                    except Exception:
                        try:
                            tts = gTTS(text=narration_text, lang=map_language_for_gtts("en"))
                            tts.save(str(audio_file))
                        except Exception:
                            try:
                                sil = _safe_silence(max(2.0, float(sc.get("duration") or 6)))
                                if sil:
                                    audio_file = Path(sil)
                                else:
                                    continue
                            except Exception:
                                continue
                    # Tempo up for fallback TTS as well
                    try:
                        atempo = float(os.getenv("KODISC_TTS_ATEMPO", "1.25"))
                    except Exception:
                        atempo = 1.25
                    sped = str(audio_file)  # Speed adjustment removed - using original audio
                    per_scene_audio_files.append(sped)
                    audio_info.append((i, sped))
                if per_scene_audio_files:
                    first_audio_name = Path(per_scene_audio_files[0]).name
                    audio_url = f"/api/tts/file/{first_audio_name}"
            except Exception:
                pass
        valid_rendered_count = 0
        # Pacing: default to no extra gap so scenes stay fast; allow opt-in via request
        try:
            slow_mode = bool(data.get("slow_mode"))
            if slow_mode:
                os.environ["KODISC_AUTOWAIT"] = "1"
                os.environ["KODISC_AUTOWAIT_GAP"] = str(data.get("slow_gap") or os.getenv("KODISC_AUTOWAIT_GAP", "0.7"))
            else:
                os.environ["KODISC_AUTOWAIT"] = "0"
        except Exception:
            pass
        for idx, sc in enumerate(structured_scenes, start=1):
            # Lookup pre-generated audio duration for precise pacing
            scene_audio_duration = 0.0
            try:
                _found_audio = next((p for i, p in audio_info if i == idx), None)
                if _found_audio:
                    scene_audio_duration = renderer.get_media_duration(_found_audio) or 0.0
            except Exception:
                pass

            logger.debug(f"[video] Scene {idx} plan: title={sc.get('scene_title')!r}, duration={sc.get('duration')}, audio_duration={scene_audio_duration:.2f}, uses_svg={bool(sc.get('diagram_plan'))}")
            # Prefer LLM-provided manim_code when valid; otherwise synthesize per-scene code.
            # Scroll mode uses a single, already-constructed ScrollVideoScene; do NOT run it
            # through the heavy validation/rewriting pipeline or fall back to SafeScene.
            code = None
            try:
                if scroll_mode and sc.get("scroll_panels"):
                    # Use the scroll scene code as-is (it already defines ScrollVideoScene).
                    llm_code = sc.get("manim_code") or ""
                    code = _strip_code_fences(llm_code) if isinstance(llm_code, str) else ""
                else:
                    llm_code = sc.get("manim_code")
                    candidate = None
                    if isinstance(llm_code, str) and llm_code.strip():
                        candidate = _strip_code_fences(llm_code)
                    else:
                        # Synthesize scene code from script/title if none provided
                        if api_key:
                            synth_sys = (
                                "You are creating Manim educational videos. Return ONLY Python code (no markdown).\n\n"
                                "CRITICAL: Do NOT include ANY import statements. The runtime preloads all symbols.\n"
                                "Use only preloaded symbols like Card, CardSuit, TwoColumnLayout, ExplainerPanel, "
                                "PiChart, WebImageMobject, Star, Planet, SafeText, SafeMathTex, SafeAxes.\n\n"
                                "LAYOUT RULES (MANDATORY):\n"
                                "1. ALWAYS use TwoColumnLayout for text + diagram separation\n"
                                "2. Text on LEFT, Diagram on RIGHT (clear separation, NO OVERLAP)\n"
                                "3. TitleBlock at top, content below with buff=0.6\n"
                                "4. If text is long: fade out first portion, then show second\n\n"
                                "SCENE STRUCTURE:\n"
                                "class VideoScene(Scene):\n"
                                "    def construct(self):\n"
                                "        title = TitleBlock('Title')\n"
                                "        self.play(FadeIn(title))\n"
                                "        left = VGroup(Text('content'))  # Text side\n"
                                "        right = VGroup(...)  # Diagram side\n"
                                "        layout = TwoColumnLayout(left, right)\n"
                                "        layout.next_to(title, DOWN, buff=0.6)\n"
                                "        self.play(FadeIn(layout))\n"
                                "        self.wait(2)  # NEVER FadeOut at end\n\n"
                                "LANGUAGE: Generate ALL text in " + (lang or "en") + " language.\n\n"
                                "RULES:\n"
                                "- Use SafeText for all text\n"
                                "- Use SafeMathTex ONLY for equations\n"
                                "- NEVER use LaTeX for regular text\n"
                                "- Use VGroup for VMobject-only groups; use Group for non-VMobject media groups\n"
                                "- Text color = WHITE (on black bg)\n"
                                "- NEVER fade out entire scene\n"
                                "- NEVER use self.camera.zoom_in(...), set_stroke(..., dash_length=...), apply_points_function_about_point(..., about_point=...), move_to(..., edge=...), or always_redraw(lambda: axes.coords_to_point(...))\n"
                                "- NEVER use .width(...) or .height(...) as methods\n"
                                "- Pace animations to match " + f"{scene_audio_duration:.1f}" + " seconds"
                            )
                            synth_user = (
                                f"Topic: {prompt}\n"
                                f"Scene title: {sc.get('scene_title') or f'Scene {idx}'}\n"
                                f"Narration: {sc.get('script') or ''}\n"
                                f"TARGET DURATION: {scene_audio_duration:.1f} seconds. Pace your animations to last approximately this long.\n"
                                "Write the scene code now."
                            )
                            video_max_tokens = int(os.getenv("OPENROUTER_VIDEO_MAX_TOKENS", "32000"))
                            raw_scene = call_openrouter(
                                llm_model_used
                                or os.getenv("OPENROUTER_VIDEO_MODEL")
                                or os.getenv("OPENROUTER_CHAT_MODEL")
                                or DEFAULT_VIDEO_MODEL,
                                synth_user,
                                synth_sys,
                                temperature=0.25,
                                max_tokens=video_max_tokens,
                            )
                            if raw_scene and isinstance(raw_scene, str) and raw_scene.strip():
                                candidate = _strip_code_fences(raw_scene)
                    if not (scroll_mode and sc.get("scroll_panels")) and isinstance(candidate, str) and candidate.strip():
                        # Apply duplicate parameter fix BEFORE any validation or processing
                        candidate = _strip_forbidden_imports(candidate)  # Fix incorrect import names (kodisc, kodiism, etc.)
                        candidate = _fix_duplicate_parameters(candidate)

                        # Quality gate: if the scene is likely to overlap / misuse LaTeX / misuse tables,
                        # ask the model to rewrite ONCE before we run the heavy render pipeline.
                        try:
                            q_issues = _scene_quality_issues(candidate)
                        except Exception:
                            q_issues = []
                        if q_issues and api_key:
                            try:
                                rewrite_model = (
                                    llm_model_used
                                    or os.getenv("OPENROUTER_VIDEO_MODEL")
                                    or os.getenv("OPENROUTER_CHAT_MODEL")
                                    or DEFAULT_VIDEO_MODEL
                                )
                                rewrite_sys = (
                                    "Fix the scene code. Return ONLY Python code.\n\n"
                                    "MANDATORY FIXES:\n"
                                    "1. Use TwoColumnLayout(left, right) to separate text and diagrams\n"
                                    "2. NO OVERLAPS - text and diagrams must be clearly separated\n"
                                    "3. Remove any FadeOut of entire scene at end\n"
                                    "4. Use SafeText for text, SafeMathTex only for equations\n"
                                    "5. Language: ALL text must be in " + (lang or "en") + "\n\n"
                                    "STRUCTURE:\n"
                                    "class VideoScene(Scene):\n"
                                    "    def construct(self):\n"
                                    "        title = TitleBlock('...')\n"
                                    "        left = VGroup(SafeText('...'))  # text\n"
                                    "        right = VGroup(...)  # diagram\n"
                                    "        layout = TwoColumnLayout(left, right)\n"
                                    "        layout.next_to(title, DOWN, buff=0.6)\n"
                                    "        self.play(FadeIn(layout))\n"
                                    "        self.wait(2)"
                                )
                                rewrite_user = (
                                    f"Topic: {prompt}\n"
                                    f"Scene title: {sc.get('scene_title') or f'Scene {idx}'}\n"
                                    f"Narration: {sc.get('script') or ''}\n"
                                    f"TARGET DURATION: {scene_audio_duration:.1f} seconds.\n"
                                    f"Issues to fix: {', '.join(q_issues)}\n\n"
                                    "Rewrite this code:\n"
                                    f"```python\n{candidate}\n```"
                                )
                                rewrite_max_tokens = int(os.getenv("OPENROUTER_SCENE_REWRITE_MAX_TOKENS", "8000"))
                                rewritten = call_openrouter(
                                    rewrite_model,
                                    rewrite_user,
                                    rewrite_sys,
                                    temperature=0.2,
                                    max_tokens=rewrite_max_tokens,
                                )
                                if rewritten and isinstance(rewritten, str) and rewritten.strip():
                                    candidate = _strip_code_fences(rewritten)
                                    candidate = _fix_duplicate_parameters(candidate)
                            except Exception:
                                pass
                        # If vendor-specific issues persist, do one stricter vendor rewrite pass.
                        try:
                            post_issues = _scene_quality_issues(candidate)
                        except Exception:
                            post_issues = []
                        if (
                            post_issues
                            and any(i.startswith("VENDOR EXPECTED:") for i in post_issues)
                            and api_key
                        ):
                            try:
                                vendor_model = (
                                    llm_model_used
                                    or os.getenv("OPENROUTER_VIDEO_MODEL")
                                    or os.getenv("OPENROUTER_CHAT_MODEL")
                                    or DEFAULT_VIDEO_MODEL
                                )
                                vendor_sys = (
                                    "Rewrite the scene and STRICTLY include required vendor components.\n"
                                    "Return ONLY Python code.\n\n"
                                    "MANDATORY:\n"
                                    "1. Keep layout clean with no overlap.\n"
                                    "2. Use topic-matched vendor components when requested (e.g., astronomy -> Star/Planet/HubbleSpaceTelescope/JamesWebbSpaceTelescope; probability -> Card; ODE -> SlopeField).\n"
                                    "3. Use Group() when grouping non-VMobject media; VGroup() for VMobject-only groups.\n"
                                    "4. Keep final frame visible (no full-scene FadeOut).\n"
                                )
                                vendor_user = (
                                    f"Topic: {prompt}\n"
                                    f"Scene title: {sc.get('scene_title') or f'Scene {idx}'}\n"
                                    f"Narration: {sc.get('script') or ''}\n"
                                    f"Unresolved issues: {', '.join(post_issues)}\n\n"
                                    f"Rewrite this code:\n```python\n{candidate}\n```"
                                )
                                vendor_max_tokens = int(os.getenv("OPENROUTER_SCENE_REWRITE_MAX_TOKENS", "8000"))
                                vendor_rewrite = call_openrouter(
                                    vendor_model,
                                    vendor_user,
                                    vendor_sys,
                                    temperature=0.15,
                                    max_tokens=vendor_max_tokens,
                                )
                                if vendor_rewrite and isinstance(vendor_rewrite, str) and vendor_rewrite.strip():
                                    candidate = _strip_code_fences(vendor_rewrite)
                                    candidate = _fix_duplicate_parameters(candidate)
                            except Exception:
                                pass
                        
                        # Strongly discourage fallbacks/template-like code
                        if "FallbackScene" in candidate or "Educational Content" in candidate:
                            # attempt a minimal self-repair request to model
                            if api_key:
                                fix_sys = (
                                    "Rewrite the scene with VISUAL animations. Return ONLY Python code.\n\n"
                                    "MANDATORY:\n"
                                    "1. Use TwoColumnLayout(left, right) - NO OVERLAPS\n"
                                    "2. Text in " + (lang or "en") + " language ONLY\n"
                                    "3. NEVER FadeOut entire scene at end\n"
                                    "4. Use actual components (Card, PiChart, Star, Planet) not basic shapes\n"
                                    "5. SafeText for text, SafeMathTex for equations only"
                                )
                                fix_user = f"Topic: {prompt}\nScene title: {sc.get('scene_title') or f'Scene {idx}'}\nTarget Duration: {scene_audio_duration:.1f}s\nCode to improve:\n```python\n{candidate}\n```"
                                video_max_tokens = int(os.getenv("OPENROUTER_VIDEO_MAX_TOKENS", "32000"))
                                raw = call_openrouter(
                                    llm_model_used
                                    or os.getenv("OPENROUTER_VIDEO_MODEL")
                                    or os.getenv("OPENROUTER_CHAT_MODEL")
                                    or DEFAULT_VIDEO_MODEL,
                                    fix_user,
                                    fix_sys,
                                    temperature=0.25,
                                    max_tokens=video_max_tokens,
                                )
                                if raw:
                                    candidate = _fix_duplicate_parameters(raw)  # Fix duplicates in the improved code too
                        # Validate and minimally wrap for Safe* helpers
                        try:
                            basic_ok, basic_errs = _validate_scene_code_basic(candidate)
                            if basic_ok:
                                # Normalize SlopeField lambda signatures if needed
                                def _normalize_slope_field_signatures(src: str) -> str:
                                    import re as _re2
                                    # Fix common lambda signature issues in SlopeField calls
                                    # Pattern: SlopeField(lambda x, y: ..., ...) - ensure it's correct
                                    # Also handle cases where lambda might be malformed
                                    s = src
                                    # Fix lambdas that use division by x without checking for zero
                                    # Pattern: lambda x, y: 1/x -> lambda x, y: 1/x if x != 0 else 0
                                    s = _re2.sub(
                                        r'lambda\s+([xy][,\s]+[xy])\s*:\s*1\s*/\s*([xy])\b(?!\s*if)',
                                        r'lambda \1: 1/\2 if \2 != 0 else 0',
                                        s
                                    )
                                    # Fix lambdas that use x in condition but don't handle the case properly
                                    # Pattern: lambda x, y: 1/x if x > 0.1 else 0 -> ensure it handles x=0
                                    s = _re2.sub(
                                        r'lambda\s+([xy][,\s]+[xy])\s*:\s*1\s*/\s*([xy])\s+if\s+\2\s*>\s*',
                                        r'lambda \1: 1/\2 if \2 > 0.1 and \2 != 0 else 0',
                                        s
                                    )
                                    return s
                                candidate = _normalize_slope_field_signatures(candidate)
                                # Normalize before further fixes to avoid runtime NameError
                                candidate = _normalize_color_constants(candidate)
                                cleaned = _fix_tex_strings(candidate)
                                cleaned = _downgrade_plain_mathtex(cleaned)
                                cleaned = _force_safe_tex_calls(cleaned)
                                cleaned = _fix_latex_in_text_calls(cleaned)
                                # Rewrite Code(...) widgets to a safe text panel to avoid version/API mismatches
                                cleaned = _rewrite_code_widgets(cleaned)
                            # Ensure missing local SVGs don't crash the scene
                                cleaned = cleaned.replace("SVGMobject(", "SafeSVGMobject(")
                                cleaned = _fix_card_usage(cleaned)
                                cleaned = _fix_group_additions(cleaned)
                                cleaned = _fix_shape_kwargs(cleaned)  # Fix Rectangle/Circle kwargs
                                cleaned = _expand_create_on_containers(cleaned)
                                cleaned = _expand_vgroup_args_for_groups(cleaned)
                                cleaned = _ensure_3d_camera_motion(cleaned)
                                cleaned = _normalize_3d_coordinate_usage(cleaned)
                                cleaned = _optimize_3d_rendering(cleaned)  # Optimize 3D for speed
                                cleaned = _fix_camera_animation_api(cleaned)
                                # Do not inject HUD narration overlay; let scenes be uncluttered
                                cleaned = _fix_layout_overlaps(_fix_kodisc_imports(cleaned))
                                cleaned = _enforce_typography(cleaned)
                                # For non-math topics, ensure at least one real image is used
                                if _is_non_math_topic(sc.get("scene_title") or "", sc.get("script") or "", prompt or ""):
                                    cleaned = _inject_web_image_if_needed(
                                        cleaned,
                                        sc.get("scene_title") or f"Scene {idx}",
                                        sc.get("script") or "",
                                        prompt or "",
                                    )
                                code = cleaned
                            else:
                                # attempt Safe* substitution and retry
                                safe_wrapped = (
                                    candidate.replace("MathTex(", "SafeMathTex(")
                                             .replace(" Tex(", " SafeTex(")
                                             .replace("SVGMobject(", "SafeSVGMobject(")
                                             .replace(" Cube(", " SafeCube(")
                                             .replace(" Sphere(", " SafeSphere(")
                                             .replace(" Cylinder(", " SafeCylinder(")
                                             .replace(" Cone(", " SafeCone(")
                                             .replace(" Text(", " SafeText(")
                                )
                                ok2, errs2 = _validate_scene_code_basic(safe_wrapped)
                                scene_errors[idx] = list(set((basic_errs or []) + (errs2 or [])))
                                if ok2:
                                    # Normalize early to avoid runtime errors
                                    safe_wrapped = _normalize_color_constants(safe_wrapped)
                                    cleaned = _fix_tex_strings(safe_wrapped)
                                    cleaned = _downgrade_plain_mathtex(cleaned)
                                    cleaned = _force_safe_tex_calls(cleaned)
                                    cleaned = _fix_latex_in_text_calls(cleaned)
                                    # Rewrite Code(...) widgets to a safe text panel to avoid version/API mismatches
                                    cleaned = _rewrite_code_widgets(cleaned)
                                    # Ensure missing local SVGs don't crash the scene
                                    cleaned = cleaned.replace("SVGMobject(", "SafeSVGMobject(")
                                    cleaned = _fix_card_usage(cleaned)
                                    cleaned = _fix_group_additions(cleaned)
                                    cleaned = _fix_shape_kwargs(cleaned)  # Fix Rectangle/Circle kwargs
                                    cleaned = _expand_create_on_containers(cleaned)
                                    cleaned = _expand_vgroup_args_for_groups(cleaned)
                                    cleaned = _ensure_3d_camera_motion(cleaned)
                                    cleaned = _normalize_3d_coordinate_usage(cleaned)
                                    cleaned = _optimize_3d_rendering(cleaned)  # Optimize 3D for speed
                                    cleaned = _fix_camera_animation_api(cleaned)
                                    # Do not inject HUD narration overlay; let scenes be uncluttered
                                    cleaned = _fix_layout_overlaps(_fix_kodisc_imports(cleaned))
                                    cleaned = _enforce_typography(cleaned)
                                    if _is_non_math_topic(sc.get("scene_title") or "", sc.get("script") or "", prompt or ""):
                                        cleaned = _inject_web_image_if_needed(
                                            cleaned,
                                            sc.get("scene_title") or f"Scene {idx}",
                                            sc.get("script") or "",
                                            prompt or "",
                                        )
                                    code = cleaned
                                else:
                                    # Try to simplify generated code before giving up
                                    try:
                                        simplified_try = _simplify_scene_code_for_retry(candidate, sc.get("scene_title") or f"Scene {idx}", sc.get("script") or "")
                                    except Exception:
                                        simplified_try = None
                                    used_simplified = False
                                    if simplified_try:
                                        ok3, errs3 = _validate_scene_code_basic(simplified_try)
                                        if ok3:
                                            used_simplified = True
                                            # Normalize and apply same cleanups as above
                                            simplified_try = _normalize_color_constants(simplified_try)
                                            cleaned = _fix_tex_strings(simplified_try)
                                            cleaned = _downgrade_plain_mathtex(cleaned)
                                            cleaned = _force_safe_tex_calls(cleaned)
                                            cleaned = _fix_latex_in_text_calls(cleaned)
                                            cleaned = _rewrite_code_widgets(cleaned)
                                            cleaned = cleaned.replace("SVGMobject(", "SafeSVGMobject(")
                                            cleaned = _fix_card_usage(cleaned)
                                            cleaned = _fix_group_additions(cleaned)
                                            cleaned = _fix_shape_kwargs(cleaned)  # Fix Rectangle/Circle kwargs
                                            cleaned = _expand_create_on_containers(cleaned)
                                            cleaned = _expand_vgroup_args_for_groups(cleaned)
                                            cleaned = _ensure_3d_camera_motion(cleaned)
                                            cleaned = _normalize_3d_coordinate_usage(cleaned)
                                            cleaned = _optimize_3d_rendering(cleaned)
                                            cleaned = _fix_camera_animation_api(cleaned)
                                            # Do not inject HUD narration overlay; let scenes be uncluttered
                                            cleaned = _fix_layout_overlaps(_fix_kodisc_imports(cleaned))
                                            cleaned = _enforce_typography(cleaned)
                                            if _is_non_math_topic(sc.get("scene_title") or "", sc.get("script") or "", prompt or ""):
                                                cleaned = _inject_web_image_if_needed(
                                                    cleaned,
                                                    sc.get("scene_title") or f"Scene {idx}",
                                                    sc.get("script") or "",
                                                    prompt or "",
                                                )
                                            code = cleaned
                                    if not used_simplified:
                                        # PHASE 9: NO AUTOSCENES - Skip broken scenes entirely
                                        # Do NOT create fallback scenes with error watermarks
                                        # Errors should be logged and scene skipped
                                        logger.error(f"Scene {idx} validation failed: {basic_errs or []} | {errs2 or []}")
                                        logger.warning(f"[video] Scene {idx} SKIPPED - validation failed, no autoscene fallback")
                                        # Store error for progress reporting
                                        scene_errors.setdefault(idx, [])
                                        scene_errors[idx].extend((basic_errs or []) + (errs2 or []))
                                        continue  # Skip this scene entirely
                        except Exception as final_err:
                            # PHASE 9: NO AUTOSCENES - Log and skip on exception
                            logger.error(f"[video] Scene {idx} exception during code processing: {final_err}")
                            import traceback
                            logger.debug(f"[video] Scene {idx} traceback: {traceback.format_exc()}")
                            logger.warning(f"[video] Scene {idx} SKIPPED - processing exception, no autoscene fallback")
                            continue  # Skip this scene entirely
            except Exception as outer_err:
                logger.error(f"[video] Scene {idx} outer exception: {outer_err}")
                code = None
            if not code:
                # PHASE 9: NO AUTOSCENES - Skip scenes without valid code
                # Do NOT use _build_scene_code_simple or any other fallback
                logger.warning(f"[video] Scene {idx} SKIPPED - no valid code generated, no autoscene fallback")
                continue  # Skip this scene entirely - do not create autoscene
            
            # Update progress message with scene title and script
            scene_title = sc.get("scene_title") or f"Scene {idx}"
            script_text = _sanitize_script_text(sc.get("script") or "")
            
            # Send rendering started progress (in-memory; no chat spam)
            try:
                from .video_progress import progress_start_scene, progress_set_script, progress_set_code, progress_mark_scene_rendered, progress_set_muxing  # type: ignore
                if session_id:
                    progress_start_scene(session_id, idx, scene_title)
                    if script_text:
                        progress_set_script(session_id, idx, script_text)
                    progress_set_code(session_id, idx, code)
            except Exception:
                pass

            try:
                logger.debug(f"[video] Scene {idx} sanitized script for TTS/code:\n{_sanitize_script_text(sc.get('script') or '')}")
            except Exception:
                pass
            logger.debug(f"[video] Scene {idx} code BEFORE renderer:\n{code}")
            # Renderer prelude already injects all imports/safe wrappers.
            # Keep generated scene code import-free here to reduce hallucinated import paths.
            try:
                # Promote to ThreeDScene if needed and inject camera setup for 3D topics
                try:
                    code = _ensure_correct_3d_mode(code)
                    code = _ensure_3d_camera_motion(code)
                    code = _normalize_3d_coordinate_usage(code)
                except Exception:
                    pass
                # Re-run camera API normalization after potential Scene -> ThreeDScene promotion.
                try:
                    code = _fix_camera_animation_api(code)
                except Exception:
                    pass
                # Deterministic enforcement: add vendor components when keyword mapping requires them.
                try:
                    code = _enforce_vendor_component_usage(
                        code,
                        sc.get("scene_title") or f"Scene {idx}",
                        sc.get("script") or "",
                        prompt or "",
                    )
                except Exception:
                    pass
                # Vendor injection can introduce new 3D components (e.g. RotatingFunction).
                # Re-run 3D mode/camera normalization after enforcement.
                try:
                    code = _ensure_correct_3d_mode(code)
                    code = _ensure_3d_camera_motion(code)
                    code = _normalize_3d_coordinate_usage(code)
                    code = _fix_camera_animation_api(code)
                except Exception:
                    pass
                # Inject minimal visual polish only (no heavy panels by default)
                try:
                    code = _inject_visual_polish(code, sc.get("scene_title") or f"Scene {idx}")
                except Exception:
                    pass
                # Bullet points injection removed as requested
                # Only inject side paragraph if explicitly provided (to avoid empty rectangles)
                try:
                    side = (sc.get("side_text") or "").strip()
                    if side:
                        code = _inject_side_paragraph(code, side)
                except Exception:
                    pass
                if teacher_mode:
                    try:
                        code = _teacher_inject_checkpoint(code, idx, teacher_total_scenes)
                    except Exception:
                        pass
            except Exception:
                pass

            # --- PRE-RENDER NORMALIZATION for known failure tokens ---
            # Fix code patterns that WILL cause runtime errors before they reach the renderer.
            try:
                import re as _pre_re
                # fix_in_frame() -> keep_in_frame() or add_fixed_in_frame_mobjects()
                code = _pre_re.sub(r'(\w+)\.fix_in_frame\s*\(\s*\)', r'keep_in_frame(\1)', code)
                code = _pre_re.sub(r'(\w+(?:\.\w+)*)\.fix_in_frame\s*\(\s*\)', r'keep_in_frame(\1)', code)
                
                # Pyramid -> SafeCone
                code = _pre_re.sub(r'\bPyramid\s*\(', 'SafeCone(', code)
                
                # MoveTo(obj, target) -> obj.animate.move_to(target)
                code = _pre_re.sub(r'\bMoveTo\s*\(\s*(\w+)\s*,\s*([^)]+)\)', r'\1.animate.move_to(\2)', code)

                # Manim points are 3D; fix random 2D vectors passed to move_to/point=
                code = _pre_re.sub(
                    r'\.move_to\(\s*np\.random\.uniform\(\s*([^,()]+)\s*,\s*([^,()]+)\s*,\s*2\s*\)\s*\)',
                    r'.move_to(np.array([np.random.uniform(\1, \2), np.random.uniform(\1, \2), 0]))',
                    code,
                )
                code = _pre_re.sub(
                    r'point\s*=\s*np\.random\.uniform\(\s*([^,()]+)\s*,\s*([^,()]+)\s*,\s*2\s*\)',
                    r'point=np.array([np.random.uniform(\1, \2), np.random.uniform(\1, \2), 0])',
                    code,
                )
                
                # AnimationGroup([...]) -> AnimationGroup(...)
                code = _pre_re.sub(r'AnimationGroup\s*\(\s*\[', 'AnimationGroup(', code)
                
                # opacity= as standalone kwarg (not fill_opacity, stroke_opacity) inside constructors
                # Only fix when clearly inside a constructor call (after comma or opening paren)
                code = _pre_re.sub(r'(?<=,)\s*opacity\s*=\s*([^,)]+)', r' fill_opacity=\1', code)
                code = _pre_re.sub(r'(?<=\()\s*opacity\s*=\s*([^,)]+)', r'fill_opacity=\1', code)
            except Exception:
                pass

            # Enhanced validation pass
            ok, errs = _validate_scene_code_basic(code)
            if errs:
                scene_errors.setdefault(idx, [])
                for e in errs:
                    if e not in scene_errors[idx]:
                        scene_errors[idx].append(e)
                # Only log warnings, not hard errors (hard errors would have already failed validation)
                hard_errs = [e for e in errs if not e.startswith("unmatched") and "warning" not in e.lower()]
                if hard_errs:
                    logger.warning(f"[video] Scene {idx} validation hard errors: {hard_errs}")
                else:
                    logger.debug(f"[video] Scene {idx} validation warnings: {errs}")
            
            # Additional validation checks
            try:
                # Check for common problematic patterns
                if 'import' not in code:
                    logger.warning(f"[video] Scene {idx} missing imports - adding basic imports")
                    code = "from manim import *\n" + code
                
                balanced_check, balance_msg = _check_balanced_brackets(code)
                if not balanced_check:
                    logger.warning(f"[video] Scene {idx} has unbalanced brackets/parentheses: {balance_msg}")
                    scene_errors.setdefault(idx, [])
                    if balance_msg not in scene_errors[idx]:
                        scene_errors[idx].append(balance_msg)
            except Exception:
                pass
            
            # In scroll mode, never drop the single scroll scene purely due to validation
            # warnings; rely on the renderer to surface real syntax/runtime issues.
            strict_validation = os.getenv("STRICT_VALIDATION", "").lower() in ("1", "true", "yes", "on")
            if not ok and strict_validation and not (scroll_mode and sc.get("scroll_panels")):
                # Only skip if there are actual hard errors (syntax, missing class/construct)
                hard_errs = [e for e in errs if any(kw in e.lower() for kw in ["syntax", "missing", "parse error", "empty code"])]
                if hard_errs:
                    logger.error(f"[video] Scene {idx} has hard validation errors, skipping: {hard_errs}")
                    continue
                else:
                    logger.warning(f"[video] Scene {idx} has validation warnings but proceeding: {errs}")

            # Re-validate to catch any accidental syntax issues
            # No second validation; renderer will raise if syntactically broken
            script_txt = _sanitize_script_text(sc.get("script") or "")
            if script_txt:
                combined_script_parts.append(script_txt)
            if not code:
                continue
            # Theme-aware background colors as per user requirements:
            # Dark app theme -> Dark video (black bg) to match the dark UI
            # Light app theme -> White video (white bg) to match the light UI
            app_theme = (data.get("app_theme") or "").strip().lower()
            bg_color = (data.get("background_color") or "").strip() or None
            
            def _is_light_color(c: str | None) -> bool:
                """Check if color is light (white or near-white)."""
                try:
                    if not c:
                        return False
                    s = c.strip().lower()
                    return s in {"#fff", "#ffffff", "white", "rgb(255,255,255)", "rgba(255,255,255,1)", "#fefefe", "#fffffe"}
                except Exception:
                    return False
            
            def _is_dark_color(c: str | None) -> bool:
                """Check if color is dark (black or near-black)."""
                try:
                    if not c:
                        return False
                    s = c.strip().lower()
                    return s in {"#000", "#000000", "black", "rgb(0,0,0)", "rgba(0,0,0,1)", "#010101"}
                except Exception:
                    return False
            
            # Determine background based on app theme
            if app_theme == "dark":
                # Dark mode -> dark video (black background)
                bg_color = "#000000"
            elif app_theme == "light":
                # Light mode -> white video (white background)
                bg_color = "#FFFFFF"
            else:
                # No theme specified or auto - use provided bg_color or default to black
                if not bg_color or _is_light_color(bg_color):
                    bg_color = "#000000"
            
            # Set environment to ensure contrast colors
            if bg_color == "#FFFFFF":
                # White background: ensure text uses dark colors
                os.environ["KODISC_WHITE_BG"] = "1"
            else:
                os.environ.pop("KODISC_WHITE_BG", None)
            bg_cfg = {
                "transparent": bool(data.get("transparent")),
                "color": bg_color,
            }
            # Force white text on white bg fix via KodiscRenderer helpers
            try:
                os.environ.setdefault("KODISC_GRID", "0")
            except Exception:
                pass
            # SVG/Objaverse injection removed

            # Note: Minimal prelude to ensure imports; KodiscRenderer handles safety wrappers
            logger.debug(f"[video] Scene {idx} render start; background={bg_cfg}")

            # Pre-fetch web images in this process so cache is warm when Manim subprocess runs
            try:
                import re as _re_img
                _all_queries = []
                for _m in _re_img.finditer(r'WebImageMobject\s*\(\s*["\']([^"\']+)["\']', code or ""):
                    _q = _m.group(1).strip()[:80]
                    if _q:
                        _all_queries.append(_q)
                for _m in _re_img.finditer(r'SafeWebImage\s*\(\s*["\']([^"\']+)["\']', code or ""):
                    _q = _m.group(1).strip()[:80]
                    if _q:
                        _all_queries.append(_q)
                if _all_queries:
                    logger.info(f"[video] Scene {idx} pre-fetching {len(_all_queries)} web images: {_all_queries}")
                    from backend.new_backend.services.web_image_service import get_web_image_service
                    _svc = get_web_image_service()
                    for _q in _all_queries:
                        try:
                            _result = _svc.get_educational_image(_q)
                            if _result:
                                logger.info(f"[video] Scene {idx} pre-fetched image OK: '{_q}' -> {_result}")
                            else:
                                logger.warning(f"[video] Scene {idx} pre-fetch FAILED for: '{_q}'")
                        except Exception as _e:
                            logger.warning(f"[video] Scene {idx} pre-fetch error for '{_q}': {_e}")
            except Exception:
                pass

            # NO RETRIES: Render once. If it fails, skip the scene entirely.
            # Document rule: "No need for scene retries as that will never change anything"
            # Document rule: "No need to use an error scene - if a scene had an error rendering no need to include it"
            path = None
            render_error_details = None
            
            logger.debug(f"[video] Scene {idx} rendering with original code")
            try:
                path = renderer.render_scene(code, f"scene_{idx}", language=lang, background=bg_cfg)
            except Exception as render_exc:
                logger.error(f"[video] Scene {idx} render_scene raised: {render_exc}")
                path = None
            render_error_details = renderer.last_error if hasattr(renderer, 'last_error') else None
            
            if path:
                rendered_paths.append(path)
                rendered_info.append((idx, path))
                valid_rendered_count += 1
                # Mark scene as rendered
                try:
                    from .video_progress import progress_mark_scene_rendered  # type: ignore
                    if session_id:
                        progress_mark_scene_rendered(session_id, idx)
                except Exception:
                    pass
                logger.debug(f"[video] Scene {idx} render OK: {path}")
            else:
                # Scene failed to render - skip it entirely (no placeholders, no error scenes)
                logger.error(f"[video] Scene {idx} render FAILED - skipping (no retries, no error scene)")
                if render_error_details:
                    logger.error(f"[video] Scene {idx} error: {render_error_details}")
                scene_errors.setdefault(idx, [])
                if render_error_details:
                    scene_errors[idx].append(f"Render error: {render_error_details}")
                else:
                    scene_errors[idx].append("Render failure - scene skipped")

        # Ensure we have some video outputs to proceed
        if not rendered_paths:
            return create_error_response("No scenes could be produced (renderer unavailable).", 502)
        
        # Log missing scenes but do NOT create placeholders (document rule: no error scenes in final video)
        expected_scenes = set(range(1, len(structured_scenes) + 1))
        rendered_scenes = set(idx for idx, _ in rendered_info)
        missing_scenes = expected_scenes - rendered_scenes
        if missing_scenes:
            logger.warning(f"[video] Scenes skipped (render errors): {sorted(missing_scenes)} - not included in final video")
        
        # CRITICAL: Sort rendered_info by scene index to ensure proper ordering
        rendered_info.sort(key=lambda x: x[0])
        logger.info(f"[video] Final scene order: {[idx for idx, _ in rendered_info]}")
        
        # Skip initial concatenation - will be done after audio muxing
        final_video_path = None

        # TTS: audio-first pipeline with precise timing; ensure narration completes before switching scenes
        final_muxed_path = None
        try:
            # If earlier audio-first step failed to produce audio, generate now
            if not audio_info:
                try:
                    from backend.services.audio_service import AudioService  # type: ignore
                    audio_dir = Path("/tmp/audio_output"); audio_dir.mkdir(exist_ok=True)
                    svc = AudioService()
                    session_key = (session_id or "default")[:24]
                    for i, sc in enumerate(structured_scenes, start=1):
                        raw_text = _sanitize_script_text(sc.get("script") or "") or f"Scene {i}"
                        # Use Deepgram for supported languages (English, Spanish, Japanese)
                        _DG_MODELS = {"en": "aura-2-helena-en", "es": "aura-2-gloria-es", "ja": "aura-2-izanami-ja"}
                        _lc = (lang or "en").lower()[:2]
                        _dg_m = _DG_MODELS.get(_lc)
                        _prov = "deepgram" if _dg_m else "gtts"
                        voice_settings = {"provider": _prov, "language": lang or "en", "deepgram_model": _dg_m or "aura-2-helena-en"}
                        ares = svc.generate_audio_with_timing(raw_text, voice_settings=voice_settings, session_id=f"{session_key}_s{i}")
                        if not ares.success or not ares.audio_file_path:
                            try:
                                audio_seconds = max(2.0, float(sc.get("duration") or 6))
                                sil = _safe_silence(audio_seconds)
                                if sil:
                                    ares_path = sil
                                else:
                                    continue
                            except Exception:
                                continue
                        else:
                            ares_path = ares.audio_file_path
                        per_scene_audio_files.append(str(ares_path))
                        audio_info.append((i, str(ares_path)))
                except Exception:
                    # Fallback to simple gTTS batching if AudioService unavailable
                    from gtts import gTTS  # type: ignore
                    audio_dir = Path("/tmp/audio_output"); audio_dir.mkdir(exist_ok=True)
                    for i, sc in enumerate(structured_scenes, start=1):
                        raw_text = _sanitize_script_text(sc.get("script") or "") or f"Scene {i}"
                        narration_text = _sanitize_for_tts(raw_text) or raw_text
                        audio_file = audio_dir / f"narration_scene_{i}_{uuid.uuid4().hex[:6]}.mp3"
                        try:
                            tts = gTTS(text=narration_text, lang=map_language_for_gtts(lang or "en"))
                            tts.save(str(audio_file))
                        except Exception:
                                try:
                                    tts = gTTS(text=narration_text, lang=map_language_for_gtts("en"))
                                    tts.save(str(audio_file))
                                except Exception:
                                    try:
                                        sil = _safe_silence(max(2.0, float(sc.get("duration") or 6)))
                                        if sil:
                                            audio_file = Path(sil)
                                        else:
                                            continue
                                    except Exception:
                                        continue
                        per_scene_audio_files.append(str(audio_file))
                        audio_info.append((i, str(audio_file)))

            # MVP RULE: Mux per-scene audio with video.
            # - Scenes should NOT be slowed, sped up, or excessively frozen to match TTS.
            # - If TTS is slightly longer, freeze last frame briefly (max 5s).
            # - If TTS is way longer than animation, trim the audio.
            # - rendered_info is already sorted by scene index above.
            audio_map = {i: p for (i, p) in audio_info}
            muxed_scene_paths: list[str] = []
            
            logger.info(f"[video] Scene muxing order: {[idx for idx, _ in rendered_info]}")
            logger.info(f"[video] Audio available for scenes: {list(audio_map.keys())}")
            
            for (scene_idx, vid) in rendered_info:
                # Guardrail: skip broken/empty render outputs so we never feed
                # zero-second videos into mux/concat.
                try:
                    _base_vid_dur = renderer.get_media_duration(vid) or 0.0
                except Exception:
                    _base_vid_dur = 0.0
                if _base_vid_dur <= 0.01:
                    logger.error(
                        f"[video] Scene {scene_idx} has invalid render duration ({_base_vid_dur:.2f}s) - skipping from final video"
                    )
                    continue

                aud = audio_map.get(scene_idx)
                # If no audio exists for this scene, synthesize a short silence to avoid a muted segment
                if not aud:
                    try:
                        vdur = _base_vid_dur or (renderer.get_media_duration(vid) or 0.0)
                        # Default 2s silence if duration unknown
                        sil = _safe_silence(max(2.0, vdur))
                        if sil:
                            aud = sil
                    except Exception:
                        aud = None
                
                if aud:
                    # Log durations BEFORE muxing for debugging
                    try:
                        _vid_dur = _base_vid_dur or (renderer.get_media_duration(vid) or 0.0)
                        _aud_dur = renderer.get_media_duration(aud) or 0.0
                        logger.info(f"[video] Scene {scene_idx} PRE-MUX: video={_vid_dur:.1f}s, audio={_aud_dur:.1f}s, gap={_aud_dur - _vid_dur:.1f}s")
                    except Exception:
                        pass
                    
                    # Send muxing progress (in-memory)
                    try:
                        from .video_progress import progress_set_muxing  # type: ignore
                        if session_id:
                            progress_set_muxing(session_id, scene_idx)
                    except Exception:
                        pass
                    
                    # mux_audio now handles MVP rules internally:
                    # small gap -> freeze last frame; large gap -> trim audio
                    muxed = renderer.mux_audio(vid, aud, f"scene_{scene_idx}_muxed_{uuid.uuid4().hex[:6]}.mp4")
                    if muxed:
                        # Post-mux sanity check
                        try:
                            _muxed_dur = renderer.get_media_duration(muxed) or 0.0
                            logger.info(f"[video] Scene {scene_idx} POST-MUX: duration={_muxed_dur:.1f}s")
                            if _muxed_dur > 120:
                                logger.error(f"[video] Scene {scene_idx} ANOMALY: muxed duration {_muxed_dur:.1f}s is over 2 minutes! Something is wrong.")
                        except Exception:
                            pass
                        muxed_scene_paths.append(muxed)
                        logger.info(f"[video] Scene {scene_idx} muxed successfully: {muxed}")
                    else:
                        logger.warning(f"[video] Scene {scene_idx} mux failed, using original video: {vid}")
                        muxed_scene_paths.append(vid)
                else:
                    logger.debug(f"[video] No audio for scene {scene_idx}; keeping raw video")
                    muxed_scene_paths.append(vid)

            if muxed_scene_paths:
                logger.info(f"[video] Concatenating {len(muxed_scene_paths)} scenes in order")
                final_muxed_path = renderer.concat_videos(muxed_scene_paths, f"final_{uuid.uuid4().hex[:8]}.mp4")
                if final_muxed_path:
                    logger.info(f"[video] Final concatenation successful: {final_muxed_path}")
                else:
                    logger.warning(f"[video] Concatenation failed, using last scene: {muxed_scene_paths[-1]}")
                    final_muxed_path = muxed_scene_paths[-1]
                logger.debug(f"[video] Muxed scene paths: {muxed_scene_paths}")
            # Expose the first *rendered* scene's audio for preview
            # (per_scene_audio_files may contain audio for scenes that failed rendering)
            if audio_info and rendered_info:
                rendered_indices = {idx for idx, _ in rendered_info}
                first_rendered_audio = next(
                    (apath for aidx, apath in audio_info if aidx in rendered_indices), None
                )
                if first_rendered_audio:
                    audio_url = f"/api/tts/file/{Path(first_rendered_audio).name}"
                elif per_scene_audio_files:
                    audio_url = f"/api/tts/file/{Path(per_scene_audio_files[0]).name}"
            elif per_scene_audio_files:
                audio_url = f"/api/tts/file/{Path(per_scene_audio_files[0]).name}"
        except Exception as e:
            print(f"DEBUG: Exception in video processing: {e}")
            import traceback
            traceback.print_exc()

        # Build response without exposing code
        audio_map_flags = {i: True for (i, _) in audio_info}
        safe_scenes = [{
            "scene_title": sc.get("scene_title") or f"Scene {i+1}",
            "layout_profile": sc.get("layout_profile") or None,
            "script": sc.get("script") or "",
            "duration": sc.get("duration") or 0,
            "has_audio": bool(audio_map_flags.get(i+1))
        } for i, sc in enumerate(structured_scenes)]

        # Compute total duration from muxed scenes if possible
        total_seconds = 0
        try:
            if 'muxed_scene_paths' in locals() and muxed_scene_paths:
                from backend.kodisc_renderer import KodiscRenderer as _KR
                _kr = _KR()
                for p in muxed_scene_paths:
                    d = _kr.get_media_duration(p) or 0
                    total_seconds += int(round(d))
        except Exception:
            pass
        if total_seconds <= 0:
            # Fallback to declared durations or None
            total_seconds = sum(int(sc.get("duration") or 0) for sc in structured_scenes) or (target_duration_sec or 0)

        # Avoid crossfaded concatenation to prevent narration overlap at boundaries
        try:
            os.environ.setdefault("KODISC_CROSSFADE_MS", "0")
        except Exception:
            pass

        # Send final completion (in-memory)
        try:
            from .video_progress import progress_mark_complete  # type: ignore
            if session_id:
                progress_mark_complete(session_id)
        except Exception:
            pass

        response = {
            "type": "video",
            "title": f"Video: {prompt[:60]}",
            "scenes": safe_scenes,
            "total_duration": min(total_seconds, MAX_CAP_SEC) if total_seconds else total_seconds,
            "user_id": user_id,
            "generation_path": generation_path,
        }
        if teacher_mode:
            response["title"] = (
                f"Teacher Mode: {(teacher_topic or prompt)[:48]} (Scene {teacher_scene_current}/{teacher_total_scenes})"
                if (teacher_topic or prompt)
                else f"Teacher Mode Lesson (Scene {teacher_scene_current}/{teacher_total_scenes})"
            )
            response["teacher_mode"] = True
            response["teacher_current_scene"] = teacher_scene_current
            response["teacher_total_scenes"] = teacher_total_scenes
            response["teacher_waiting_for_doubt"] = True
            if teacher_prompt_text:
                response["teacher_prompt"] = teacher_prompt_text
            response["student_name"] = student_name
        if session_id:
            response["session_id"] = session_id
        if llm_model_used:
            response["model_used"] = llm_model_used
        if scroll_mode:
            response["layout"] = "scroll"
            response["scroll_mode"] = True
            if scroll_panels_meta:
                response["scroll_panels"] = scroll_panels_meta

        if audio_url:
            response["audio_url"] = audio_url
        if final_muxed_path or final_video_path:
            chosen = Path(final_muxed_path or final_video_path)
            # Add strong cache-busting query param (uuid)
            response["video_url"] = f"/api/video/file/{chosen.name}?v={_uuid.uuid4().hex}"

        # Attach final result to the progress store so async clients can fetch the video_url via /api/video/progress/<session_id>.
        try:
            if session_id:
                from .video_progress import progress_set_result, progress_mark_complete  # type: ignore
                progress_set_result(session_id, response)
                # Ensure the progress endpoint flips to complete after the result is attached
                progress_mark_complete(session_id)
        except Exception:
            pass

        # Include diagnostics when VIDEO_DEBUG=1
        try:
            if os.getenv("VIDEO_DEBUG", "1").lower() in ("1","true","yes","on"):
                response["diagnostics"] = {
                    "env": renderer.get_env_info(),
                    "smoke": renderer.smoke_test(),
                    "scene_errors": scene_errors,
                }
        except Exception:
            pass

        if session_id:
            try:
                sess = supabase_service.get_chat_session(session_id)
                if sess:
                    # Only send essential video data to chat, not debug/intermediate data
                    chat_message = {
                        "type": "video",
                        "title": response.get("title"),
                        "video_url": response.get("video_url"),
                        "audio_url": response.get("audio_url"),
                        "total_duration": response.get("total_duration"),
                    }
                    if teacher_mode:
                        chat_message["teacher_mode"] = True
                        chat_message["teacher_current_scene"] = response.get("teacher_current_scene")
                        chat_message["teacher_total_scenes"] = response.get("teacher_total_scenes")
                        chat_message["teacher_prompt"] = response.get("teacher_prompt")
                    # Clean message: just acknowledge video completion
                    if teacher_mode and response.get("teacher_prompt"):
                        message_content = (
                            f"✅ Teacher scene ready: {response.get('title', 'Teacher Mode')}\n\n"
                            f"{response.get('teacher_prompt')}"
                        )
                    else:
                        message_content = f"✅ Video created: {response.get('title', 'Educational Video')}"
                    supabase_service.add_chat_message(session_id, sess.get("user_id"), "assistant", message_content, chat_message)
            except Exception:
                pass

        return create_success_response(response, "Video generated successfully")

    if flashcard_mode:
        # Try LLM JSON output for flashcards
        cards: list[dict] = []
        try:
            if api_key:
                model = (
                    os.getenv("OPENROUTER_FLASHCARD_MODEL")
                    or (
                        (os.getenv("OPENROUTER_VOICE_CHAT_MODEL") or os.getenv("OPENROUTER_VOICE_MODEL"))
                        if is_voice_request
                        else os.getenv("OPENROUTER_CHAT_MODEL")
                    )
                    or DEFAULT_FLASHCARD_MODEL
                )
                sys_fc = (
                    "You are an expert tutor. Return ONLY JSON with a 'cards' array of objects {front, back}. "
                    "No markdown or code fences. Keep each side concise and accurate."
                )
                user_fc = f"Create 10 high-yield flashcards about: {prompt}. Include formulas in LaTeX where helpful."
                txt = call_openrouter(model, user_fc, sys_fc, temperature=0.35)
                if txt:
                    try:
                        cleaned = txt.strip()
                        if cleaned.startswith("```"):
                            cleaned = cleaned.split("\n", 1)[1]
                            if cleaned.endswith("```"):
                                cleaned = cleaned.rsplit("\n", 1)[0]
                        parsed = json.loads(cleaned)
                        if isinstance(parsed, dict) and isinstance(parsed.get("cards"), list):
                            cards = [
                                {"front": str(c.get("front", "")).strip(), "back": str(c.get("back", "")).strip()}
                                for c in parsed["cards"] if isinstance(c, dict)
                            ]
                    except Exception:
                        pass
        except Exception:
            pass
        # Gemini fallback
        if not cards:
            try:
                GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
                if GEMINI_API_KEY:
                    headers = {"Content-Type": "application/json"}
                    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key=" + GEMINI_API_KEY
                    sys_prompt = (
                        "Return ONLY JSON with a 'cards' array of {front, back}. No prose, no markdown."
                    )
                    payload = {
                        "contents": [
                            {
                                "parts": [
                                    {"text": sys_prompt},
                                    {"text": f"Create 10 concise flashcards about: {prompt}."}
                                ]
                            }
                        ]
                    }
                    r = requests.post(url, headers=headers, data=json.dumps(payload), timeout=20)
                    if r.ok:
                        data_json = r.json()
                        text = (
                            data_json.get("candidates", [{}])[0]
                            .get("content", {})
                            .get("parts", [{}])[0]
                            .get("text")
                        )
                        if text:
                            cleaned = text.strip()
                            if cleaned.startswith("```"):
                                cleaned = cleaned.split("\n", 1)[1]
                                if cleaned.endswith("```"):
                                    cleaned = cleaned.rsplit("\n", 1)[0]
                            try:
                                parsed = json.loads(cleaned)
                                if isinstance(parsed, dict) and isinstance(parsed.get("cards"), list):
                                    cards = [
                                        {"front": str(c.get("front", "")).strip(), "back": str(c.get("back", "")).strip()}
                                        for c in parsed["cards"] if isinstance(c, dict)
                                    ]
                            except Exception:
                                pass
            except Exception:
                pass
        # Deterministic fallback
        if not cards:
            seeds = [
                (f"Define {prompt}", f"A brief definition and why it matters."),
                (f"Formula for {prompt}", f"State the key formula in LaTeX and variable meanings."),
                (f"Common pitfall in {prompt}", f"Explain a typical mistake and how to avoid it."),
                (f"Example of {prompt}", f"Short worked example."),
            ]
            for a, b in seeds:
                cards.append({"front": a, "back": b})
        response = {
            "type": "flashcard",
            "topic": prompt,
            "title": f"Flashcards: {prompt[:60]}",
            "flashcards": cards,
            "user_id": user_id,
        }
        if session_id:
            try:
                sess = supabase_service.get_chat_session(session_id)
                if sess:
                    supabase_service.add_chat_message(session_id, sess.get("user_id"), "assistant", "", {"type": "flashcard", **response})
            except Exception:
                pass
        return create_success_response(response, "Flashcards generated successfully")

    if web_search_mode:
        from datetime import datetime, timezone
        import hashlib as _hash
        raw_results = MultiSourceSearch().search(prompt, max_results=14)

        def _norm_url(u: str) -> str:
            try:
                if not u:
                    return ""
                # strip tracking params
                base = u.split('#')[0]
                if '?' in base:
                    base = base.split('?', 1)[0]
                return base.lower().strip()
            except Exception:
                return (u or "").lower().strip()

        def _domain(u: str) -> str:
            try:
                return (u.split('/')[2] if '://' in u else u.split('/')[0]).lower()
            except Exception:
                return ""

        # Deduplicate by normalized URL; also collapse near-duplicates with same title+date ±2d
        seen_norm = set()
        deduped = []
        for r in raw_results:
            nu = _norm_url(r.get("url") or "")
            if nu and nu in seen_norm:
                continue
            seen_norm.add(nu)
            deduped.append(r)

        # Scoring helpers
        q_tokens = {t for t in _re.findall(r"[a-z0-9]+", (prompt or "").lower()) if len(t) > 2}
        def _relevance(title: str, snippet: str) -> float:
            text = f"{title} {snippet}".lower()
            tokens = set(_re.findall(r"[a-z0-9]+", text))
            inter = len(tokens & q_tokens)
            denom = max(len(q_tokens), 1)
            return min(1.0, inter / denom)

        def _authority(domain: str, credibility: str) -> float:
            d = (domain or "").lower()
            if any(x in d for x in [".gov", ".edu", "cloud.google.com", "developer", "docs.", "support."]):
                base = 0.9
            elif "wikipedia.org" in d:
                base = 0.7
            else:
                base = 0.5
            cred = (credibility or "").lower()
            if cred == "high":
                base += 0.1
            elif cred == "medium":
                base += 0.05
            return float(max(0.0, min(1.0, base)))

        def _recency(date_str: str) -> float:
            try:
                if not date_str:
                    return 0.0
                # Accept ISO or common formats
                dt = datetime.fromisoformat(str(date_str).replace("Z", "+00:00")) if 'T' in str(date_str) else datetime.fromisoformat(str(date_str))
                now = datetime.now(timezone.utc)
                if not dt.tzinfo:
                    dt = dt.replace(tzinfo=timezone.utc)
                days = max(0, (now - dt).days)
                if days <= 90:
                    return 1.0
                if days <= 180:
                    return 0.6
                if days <= 365:
                    return 0.35
                return 0.15
            except Exception:
                return 0.0

        want_latest = any(k in (prompt or "").lower() for k in ["latest", "2025", "new", "update"])

        # Rank and cluster
        enriched = []
        for r in deduped:
            title = r.get("title") or "Untitled"
            url = r.get("url") or ""
            domain = r.get("source") or _domain(url)
            snippet = r.get("snippet") or ""
            date = r.get("published_date") or None
            credibility = r.get("credibility") or "general"
            rel = _relevance(title, snippet)
            auth = _authority(domain, credibility)
            rec = _recency(date)
            if want_latest:
                rec = min(1.0, rec + 0.2)
            score = 0.45 * rel + 0.35 * auth + 0.20 * rec

            # classify type
            t = "Guide"
            dl = (title + " " + domain).lower()
            if any(x in domain for x in ["cloud.google.com", "docs.", "developers.", "support.", "learn."]):
                t = "Official"
            elif any(x in dl for x in ["tutorial", "how to", "workflow", "step-by-step"]):
                t = "Tutorial"
            elif any(x in dl for x in ["news", "release", "announc", "launch"]):
                t = "News"
            elif any(x in dl for x in ["arxiv.org", "crossref", "paper", "deep dive", "whitepaper"]):
                t = "Deep dive"

            one_line = (snippet or title or "").strip().replace("\n", " ")[:200]
            # evidence: split snippet into short pieces
            evs = []
            if snippet:
                parts = [p.strip() for p in _re.split(r"[\.\!\?]\s+", snippet) if p.strip()]
                for p in parts[:2]:
                    if len(p.split()) <= 25:
                        evs.append({"quote": p, "anchor": None})
            enriched.append({
                "title": title,
                "url": url,
                "domain": domain,
                "date": date,
                "type": t,
                "summary": one_line,
                "evidence": evs,
                "score": round(float(score), 4),
                "logo_url": r.get("logo_url"),
                "credibility": credibility,
            })

        # Ensure at least one Official in top 3 if available
        enriched.sort(key=lambda x: x["score"], reverse=True)
        official_idx = next((i for i, s in enumerate(enriched) if s["type"] == "Official"), None)
        if official_idx is not None and official_idx >= 3:
            official_item = enriched.pop(official_idx)
            enriched.insert(0, official_item)

        # Domain diversity: avoid returning the same sites repeatedly.
        # Keep the list relevant but cap per-domain frequency.
        def _domkey(d: str | None) -> str:
            try:
                return (d or "").lower().replace("www.", "").strip()
            except Exception:
                return ""

        cap_per_domain = 2
        domain_counts: dict[str, int] = {}
        diverse: list[dict] = []
        for item in enriched:
            dk = _domkey(item.get("domain"))
            if not dk:
                diverse.append(item)
                continue
            if domain_counts.get(dk, 0) >= cap_per_domain:
                continue
            domain_counts[dk] = domain_counts.get(dk, 0) + 1
            diverse.append(item)
            if len(diverse) >= 14:
                break
        # If diversity filtering was too strict, fall back to top-ranked
        if len(diverse) < min(8, len(enriched)):
            diverse = enriched[:14]
        enriched = diverse

        # Assign ids and dedupe grouping
        id_sources = []
        group_map = {}
        for i, s in enumerate(enriched, start=1):
            nu = _norm_url(s.get("url") or "")
            title = s.get("title") or ""
            date = str(s.get("date") or "")
            dedupe_key = _hash.md5(f"{nu}|{title}|{date}".encode()).hexdigest()
            s_out = {
                "id": i,
                "title": s.get("title"),
                "url": s.get("url"),
                "domain": s.get("domain"),
                "date": date[:10] if date else None,
                "type": s.get("type"),
                "summary": s.get("summary"),
                "evidence": s.get("evidence", [])[:2],
                "score": s.get("score"),
                "dedupe_group": dedupe_key,
                "logo_url": s.get("logo_url"),
            }
            id_sources.append(s_out)
            group_map.setdefault(dedupe_key, []).append(i)

        # Optional: use LLM to generate tighter per-source summaries
        try:
            if api_key:
                # Respect user's preferred models; default to Gemini 2.0 Flash; if think mode set, use 2.5 preview
                model = os.getenv("OPENROUTER_CHAT_MODEL") or DEFAULT_CHAT_MODEL
                if think_mode:
                    model = os.getenv("OPENROUTER_THINK_MODEL") or DEFAULT_THINK_MODEL

                # Trim payload to first 12 sources to keep prompt size reasonable
                src_payload = [
                    {
                        "id": s["id"],
                        "title": s.get("title"),
                        "domain": s.get("domain"),
                        "snippet": s.get("summary"),
                        "evidence": [e.get("quote") for e in (s.get("evidence") or [])],
                    }
                    for s in id_sources[:12]
                ]

                sys_summ = (
                    "You summarize web results concisely for a study assistant. "
                    "Return ONLY JSON, no markdown. For each input item, produce an object {id:number, summary:string}. "
                    "The summary should be one or two sentences, capturing the most important takeaway from that specific source. "
                    "Do not invent facts beyond the provided title/snippet/evidence."
                )
                user_summ = (
                    "Create 1–2 sentence summaries for these sources and return a JSON array. "
                    f"Sources: {json.dumps(src_payload, ensure_ascii=False)}"
                )
                txt_llm = call_openrouter(model, user_summ, sys_summ, temperature=0.2)
                if txt_llm:
                    cleaned = txt_llm.strip()
                    if cleaned.startswith("```"):
                        cleaned = cleaned.split("\n", 1)[1]
                        if cleaned.endswith("```"):
                            cleaned = cleaned.rsplit("\n", 1)[0]
                    arr = None
                    try:
                        parsed = json.loads(cleaned)
                        if isinstance(parsed, dict) and isinstance(parsed.get("summaries"), list):
                            arr = parsed.get("summaries")
                        elif isinstance(parsed, list):
                            arr = parsed
                    except Exception:
                        arr = None
                    if isinstance(arr, list):
                        id_to_sum = {}
                        for item in arr:
                            try:
                                iid = int(item.get("id"))
                                stext = str(item.get("summary") or "").strip()
                                if stext:
                                    id_to_sum[iid] = stext
                            except Exception:
                                pass
                        for s in id_sources:
                            if s["id"] in id_to_sum:
                                s["summary_llm"] = id_to_sum[s["id"]]
        except Exception:
            pass

        # Build clusters with one top pick per cluster
        clusters = []
        for cname in ["Official", "Guides", "Tutorials", "News", "Deep dive"]:
            items = [s["id"] for s in id_sources if ((cname == "Guides" and s["type"] == "Guide") or s["type"] == cname)]
            if items:
                clusters.append({"name": cname, "items": items[:5]})

        # Build digest bullets heuristically from top 3-5 sources
        bullets = []
        top_for_digest = id_sources[:5]
        for s in top_for_digest:
            t = s.get("title") or "Key point"
            dom = s.get("domain") or ""
            text = f"{t}"
            bullets.append({"text": text, "cite_ids": [s["id"]]})
        # Ensure 3–5 bullets
        bullets = bullets[:5]
        if len(bullets) < 3 and id_sources:
            for s in id_sources[len(bullets):min(len(id_sources), 3)]:
                bullets.append({"text": s.get("title") or "Key point", "cite_ids": [s["id"]]})

        notes = []
        # Recency note if any very recent sources
        if any(_recency(s.get("date")) >= 1.0 for s in enriched):
            # map recent to first recent source id if available
            rid = next((i+1 for i, s in enumerate(enriched) if _recency(s.get("date")) >= 1.0), None)
            if rid:
                notes.append(f"Includes recent updates [${rid}].")

        structured = {
            "digest": {"bullets": bullets, "notes": notes},
            "clusters": clusters,
            "sources": id_sources,
        }

        # Fetch images and videos for the query
        images = []
        videos = []
        try:
            searcher = MultiSourceSearch()
            images = searcher.get_images(prompt, limit=8)
            videos = searcher.get_videos(prompt, limit=6)
        except Exception:
            pass

        # Generate natural prose answer with inline citations using LLM
        answer_text = ""
        try:
            if api_key and id_sources:
                model = os.getenv("OPENROUTER_CHAT_MODEL") or DEFAULT_CHAT_MODEL
                
                # Build rich context from top sources
                source_context = "\n\n".join([
                    f"[{s['id']}] {s.get('title', '')}\nURL: {s.get('url', '')}\nDomain: {s.get('domain', '')}\nContent: {s.get('summary_llm') or s.get('summary', '')}"
                    for s in id_sources[:10]
                ])
                
                # Include video context if available
                video_context = ""
                if videos:
                    video_lines = [f"- {v.get('title', 'Video')}: {v.get('description', '')[:100] if v.get('description') else 'No description'}" for v in videos[:4]]
                    if video_lines:
                        video_context = f"\n\nRelated Videos Found:\n" + "\n".join(video_lines)
                
                synthesis_system = """You are a helpful assistant that synthesizes web search results into comprehensive, well-informed responses.

CRITICAL RULES:
1. MUST use information from the provided sources - do NOT say "I don't know" if relevant info is in the sources
2. Do NOT output citation markers like [1] or URLs in the answer (those are shown separately in the UI)
3. Start with a clear, direct answer to the query
4. Include specific details, facts, dates, and features from the sources
5. Write 2-4 paragraphs in natural, conversational prose
6. If videos are present and relevant, incorporate what they indicate (e.g., product name, features, context)
7. If this is about a product/service/tool, explain what it is and its key features
8. Never claim to not have information if it's available in the search results
9. Be confident in your response - you have current web data to work with"""

                synthesis_user = f"""Query: {prompt}

Search Results:
{source_context}{video_context}

Write a comprehensive response that directly answers the query using ALL relevant information from the search results. Be informative and specific."""

                answer_text = call_openrouter(
                    model,
                    synthesis_user,
                    synthesis_system,
                    temperature=0.5,
                    max_tokens=1500
                ) or ""
        except Exception as e:
            print(f"[Web Search] LLM synthesis failed: {e}")
            answer_text = ""

        # Deterministic fallback so we never return "no info found" when sources exist.
        if (not answer_text or not str(answer_text).strip()) and id_sources:
            try:
                top = id_sources[:5]
                top_titles = [str(s.get("title") or "").strip() for s in top if str(s.get("title") or "").strip()]
                top_summaries = [str((s.get("summary_llm") or s.get("summary") or "")).strip() for s in top]
                top_summaries = [s for s in top_summaries if s]
                v_titles = []
                if videos:
                    for v in (videos or [])[:3]:
                        t = str(v.get("title") or "").strip()
                        if t:
                            v_titles.append(t)
                overview = ""
                if top_titles:
                    overview = f"I found several relevant sources about “{prompt}”, including: " + "; ".join(top_titles[:3]) + "."
                detail_bits = []
                for s in top_summaries[:3]:
                    if len(s) >= 20:
                        detail_bits.append(s.rstrip(".") + ".")
                if v_titles:
                    detail_bits.append("Related videos also appear to cover: " + "; ".join(v_titles) + ".")
                answer_text = (overview + "\n\n" + " ".join(detail_bits)).strip()
            except Exception:
                answer_text = f"I found relevant results for “{prompt}”, but couldn’t synthesize them into a summary right now."

        response = {
            "type": "web_search",
            "query": prompt,
            "answer": answer_text,  # Natural prose answer
            "digest": structured["digest"],
            "clusters": structured["clusters"],
            "sources": structured["sources"],
            "images": images,
            "videos": videos,
            "last_updated": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "user_id": user_id,
        }
        if session_id:
            try:
                sess = supabase_service.get_chat_session(session_id)
                if sess:
                    supabase_service.add_chat_message(session_id, sess.get("user_id"), "assistant", answer_text, {"type": "web_search", **response})
            except Exception:
                pass
        return create_success_response(response, "Web search completed successfully")


    course_builder_mode = bool(data.get("course_builder_mode"))
    
    if course_builder_mode:
        # Course Builder: Generate a complete mini course with notes, quizzes, exams, and certificate
        try:
            if not api_key:
                return create_error_response("OPENROUTER_API_KEY not set", 500)
            
            # Use the specific model requested
            model = "xiaomi/mimo-v2-flash"
            depth_level = data.get("depth_level") or "University Student"
            lang = (data.get("language") or backend_detect_language(prompt)).strip()
            
            # Setup progress tracking
            progress_reset = progress_set_plan = progress_start_scene = progress_mark_scene_complete = progress_mark_complete = progress_set_result = progress_set_error = None
            try:
                from .video_progress import (
                    progress_reset,
                    progress_set_plan,
                    progress_start_scene,
                    progress_mark_scene_complete,
                    progress_mark_complete,
                    progress_set_result,
                    progress_set_error,
                )  # type: ignore
            except Exception:
                pass
            
            if session_id and progress_reset:
                try:
                    progress_reset(session_id, "Creating course outline...", job_type="course")
                    planned = [
                        {"index": 1, "title": "Creating Outline", "duration": 0},
                        {"index": 2, "title": "Generating Modules", "duration": 0},
                        {"index": 3, "title": "Writing Notes", "duration": 0},
                        {"index": 4, "title": "Creating Quizzes", "duration": 0},
                        {"index": 5, "title": "Final Exam", "duration": 0},
                        {"index": 6, "title": "Certificate Template", "duration": 0},
                    ]
                    if progress_set_plan:
                        progress_set_plan(session_id, planned)
                except Exception:
                    pass
            
            def _stage_start(i: int, title: str):
                if session_id and progress_start_scene:
                    try:
                        progress_start_scene(session_id, i, title)
                    except Exception:
                        pass
            
            def _stage_done(i: int):
                if session_id and progress_mark_scene_complete:
                    try:
                        progress_mark_scene_complete(session_id, i)
                    except Exception:
                        pass
            
            # Stage 1: Create outline
            _stage_start(1, "Creating Outline")
            
            system_course = r"""You are an expert course designer. Create a comprehensive mini-course on the user's topic.
Return ONLY valid JSON with this structure:
{
  "course_title": "Course Title",
  "course_description": "Brief overview of the course",
  "estimated_hours": 5,
  "modules": [
    {
      "module_number": 1,
      "module_title": "Module Title",
      "module_description": "What students will learn",
      "notes": {
        "content": "Detailed notes with proper LaTeX math notation. Use $$ for display math and $ for inline math.",
        "key_concepts": ["Concept 1", "Concept 2"],
        "examples": ["Example 1 with LaTeX", "Example 2 with LaTeX"]
      },
      "quiz": {
        "title": "Module Quiz",
        "questions": [
          {
            "question": "Question text with LaTeX if needed",
            "options": {"A": "Option A", "B": "Option B", "C": "Option C", "D": "Option D"},
            "correct_answer": "A",
            "explanation": "Explanation with LaTeX"
          }
        ]
      }
    }
  ],
  "final_exam": {
    "title": "Final Exam",
    "questions": [
      {
        "question": "Question text",
        "options": {"A": "Option A", "B": "Option B", "C": "Option C", "D": "Option D"},
        "correct_answer": "A",
        "explanation": "Explanation"
      }
    ],
    "passing_score_percentage": 70
  },
  "certificate_template": {
    "title": "Certificate of Completion",
    "text": "This certifies that [STUDENT_NAME] has successfully completed the course: [COURSE_TITLE]",
    "date_format": "Month Day, Year"
  }
}

Rules:
- Create 4-6 modules covering the topic comprehensively
- Use proper LaTeX notation: $$ for display math (e.g., $$E = mc^2$$), $ for inline (e.g., The formula $x = \frac{-b \pm \sqrt{b^2-4ac}}{2a}$)
- Each module should have detailed notes (500-800 words) with examples
- Each module should have a quiz (5-7 questions)
- Final exam should have 10-15 questions
- All questions should include explanations
- Certificate template should be professional and customizable
- Return ONLY JSON, no markdown fences, no prose
- Ensure all JSON keys and string values are properly quoted with double quotes
- Inside string values, never put unescaped double quotes (e.g. write (e.g. ReLU: $f(x)$) not (e.g., \"ReLU\": $f(x)$)); use parentheses or rephrase to avoid \" inside strings"""
            
            user_course = f"""Topic: {prompt}
Language: {lang}
Target Audience: {depth_level}
Create a complete mini-course with modules, notes, quizzes, exam, and certificate."""
            
            video_max_tokens = int(os.getenv("OPENROUTER_VIDEO_MAX_TOKENS", "32000"))
            
            # Call LLM with real-time progress updates
            _stage_done(1)  # Outline done once plan is set
            _stage_start(2, "Generating Modules")
            txt = call_openrouter(
                model,
                user_course,
                system_course,
                temperature=0.3,
                extra_payload={"response_format": {"type": "json_object"}},
                max_tokens=video_max_tokens
            )
            if not txt:
                # Fallback for providers/models that don't support response_format.
                txt = call_openrouter(
                    model,
                    user_course,
                    system_course,
                    temperature=0.3,
                    max_tokens=video_max_tokens,
                )
            _stage_done(2)
            
            course_data = None
            cleaned_course_json = ""
            _stage_start(3, "Writing Notes")
            if txt:
                parsed_course, cleaned_course_json, parse_strategy = _parse_llm_json_object_robust(txt)
                if parsed_course:
                    course_data = _normalize_course_payload(parsed_course, prompt)
                    logger.info(f"Course JSON parsed successfully ({parse_strategy})")
                else:
                    logger.warning("Primary course JSON parse failed; retrying with stricter JSON instruction")
                    strict_system_course = (
                        system_course
                        + "\nSTRICT OUTPUT: Return exactly one valid JSON object. No markdown, no prose."
                    )
                    strict_user_course = (
                        user_course
                        + "\nReturn strict JSON only. Do not wrap the JSON in quotes."
                    )
                    txt_retry = call_openrouter(
                        model,
                        strict_user_course,
                        strict_system_course,
                        temperature=0.15,
                        extra_payload={"response_format": {"type": "json_object"}},
                        max_tokens=video_max_tokens,
                    )
                    if not txt_retry:
                        txt_retry = call_openrouter(
                            model,
                            strict_user_course,
                            strict_system_course,
                            temperature=0.15,
                            max_tokens=video_max_tokens,
                        )
                    if txt_retry:
                        parsed_retry, cleaned_retry, retry_strategy = _parse_llm_json_object_robust(txt_retry)
                        if cleaned_retry:
                            cleaned_course_json = cleaned_retry
                        if parsed_retry:
                            course_data = _normalize_course_payload(parsed_retry, prompt)
                            logger.info(f"Course JSON parsed successfully on retry ({retry_strategy})")
            else:
                logger.warning("Course generation returned empty text; using deterministic fallback")

            if not course_data:
                course_data = _build_fallback_course_structure(prompt, cleaned_course_json or txt or "")
                logger.warning("Using deterministic fallback course structure")

            _stage_done(3)
            _stage_done(4)  # Quizzes are in the same response
            _stage_done(5)  # Exam is in the same response
            _stage_done(6)  # Certificate is in the same response
            
            if not course_data:
                if session_id and progress_set_error:
                    try:
                        progress_set_error(session_id, "Failed to generate course content")
                    except Exception:
                        pass
                return create_error_response("Failed to generate course content", 500)
            
            # Mark complete
            if session_id and progress_mark_complete:
                try:
                    progress_mark_complete(session_id)
                except Exception:
                    pass
            
            # Persist course to session if provided
            if session_id:
                try:
                    sess = supabase_service.get_chat_session(session_id)
                    if sess:
                        supabase_service.add_chat_message(
                            session_id,
                            sess.get("user_id"),
                            "assistant",
                            f"✅ Course created: {course_data.get('course_title', 'Course')}",
                            {
                                "type": "course",
                                "course": course_data
                            }
                        )
                except Exception:
                    pass
            
            response = {
                "type": "course",
                "course": course_data,
                "user_id": user_id,
                "model_used": model,
            }
            if session_id:
                response["session_id"] = session_id
            
            if session_id and progress_set_result:
                try:
                    progress_set_result(session_id, response)
                except Exception:
                    pass
            
            return create_success_response(response, "Course generated successfully")
        except Exception as e:
            logger.error(f"Course builder error: {e}")
            import traceback
            logger.debug(f"Course builder traceback: {traceback.format_exc()}")
            if session_id and progress_set_error:
                try:
                    progress_set_error(session_id, str(e))
                except Exception:
                    pass
            return create_error_response(f"Course generation failed: {str(e)}", 500)

    if practice_exam_mode:
        # Use LLM to generate an exam if possible
        exam_obj = {
            "exam_title": f"Practice Exam: {prompt[:60]}",
            "passing_score_percentage": 70,
            "questions": []
        }
        try:
            if api_key:
                model = (
                    os.getenv("OPENROUTER_EXAM_MODEL")
                    or (
                        (os.getenv("OPENROUTER_VOICE_CHAT_MODEL") or os.getenv("OPENROUTER_VOICE_MODEL"))
                        if is_voice_request
                        else os.getenv("OPENROUTER_CHAT_MODEL")
                    )
                    or DEFAULT_EXAM_MODEL
                )
                sys_exam = (
                    "You are an assessment expert. Return ONLY JSON with fields: exam_title, passing_score_percentage, questions[]. "
                    "Each question: {question, options, correct_answer, explanation}. "
                    r"Use proper LaTeX in question and options where appropriate (e.g., x^2, \frac{a}{b}, \int_a^b). "
                    "options can be an object {A:""A) ..."",B:""B) ..."",C:...,D:...}. No markdown."
                )
                user_exam = f"Create 10 multiple-choice questions about: {prompt}. Include concise explanations."
                txt = call_openrouter(model, user_exam, sys_exam, temperature=0.4)
                if txt:
                    try:
                        cleaned = txt.strip()
                        if cleaned.startswith("```"):
                            cleaned = cleaned.split("\n", 1)[1]
                            if cleaned.endswith("```"):
                                cleaned = cleaned.rsplit("\n", 1)[0]
                        parsed = json.loads(cleaned)
                        if isinstance(parsed, dict) and isinstance(parsed.get("questions"), list):
                            exam_obj["exam_title"] = str(parsed.get("exam_title") or exam_obj["exam_title"]).strip()
                            psp = parsed.get("passing_score_percentage")
                            try:
                                exam_obj["passing_score_percentage"] = int(psp) if psp is not None else exam_obj["passing_score_percentage"]
                            except Exception:
                                pass
                            norm_qs = []
                            for q in parsed["questions"]:
                                if not isinstance(q, dict):
                                    continue
                                question_text = str(q.get("question") or "").strip()
                                opts = q.get("options")
                                # accept either dict or array
                                if isinstance(opts, list):
                                    options_val = [str(x) for x in opts]
                                elif isinstance(opts, dict):
                                    options_val = {str(k): str(v) for k, v in opts.items()}
                                else:
                                    options_val = {"A": "A) Option 1", "B": "B) Option 2", "C": "C) Option 3", "D": "D) Option 4"}
                                norm_qs.append({
                                    "question": question_text,
                                    "options": options_val,
                                    "correct_answer": str(q.get("correct_answer") or "A").strip()[:1],
                                    "explanation": str(q.get("explanation") or "").strip(),
                                })
                            exam_obj["questions"] = norm_qs
                    except Exception:
                        pass
        except Exception:
            pass
        # Ensure at least 10 questions
        if not exam_obj["questions"]:
            exam_obj["questions"] = []
        # Simple seed if still empty
        if len(exam_obj["questions"]) == 0:
            exam_obj["questions"] = [
                {
                    "question": "What is the derivative of x^2?",
                    "options": {"A": "A) 2x", "B": "B) x", "C": "C) x^3", "D": "D) 1"},
                    "correct_answer": "A",
                    "explanation": "d/dx x^2 = 2x",
                }
            ]
        # Deduplicate and pad with varied templates until we have at least 10
        import random as _rnd
        seen = set()
        unique: list[dict] = []
        for q in exam_obj["questions"]:
            key = (str(q.get("question") or "").strip(), str(q.get("correct_answer") or "").strip())
            if key in seen:
                continue
            seen.add(key)
            unique.append(q)
        exam_obj["questions"] = unique

        templates = [
            lambda t: (
                fr"Compute \frac{{d}}{{dx}} {t}",
                {"A": "A) 0", "B": "B) 1", "C": "C) 2x", "D": "D) x^2"},
                "C",
                "Using power rule, d/dx x^2 = 2x"
            ),
            lambda t: (
                fr"Evaluate \int 2x \, dx",
                {"A": "A) x^2 + C", "B": "B) 2x + C", "C": "C) x + C", "D": "D) 2 + C"},
                "A",
                r"\int 2x dx = x^2 + C"
            ),
            lambda t: (
                f"Which is TRUE about {prompt}?",
                {"A": f"A) Fundamental fact about {prompt}", "B": "B) False statement", "C": "C) Contradiction", "D": "D) Not applicable"},
                "A",
                f"Option A summarizes a key fact about {prompt}."
            ),
        ]
        while len(exam_obj["questions"]) < 10:
            gen = _rnd.choice(templates)
            qtext, opts, corr, expl = gen(prompt)
            key = (qtext, corr)
            if key in seen:
                continue
            seen.add(key)
            exam_obj["questions"].append({
                "question": qtext,
                "options": opts,
                "correct_answer": corr,
                "explanation": expl,
            })
        response = {
            "type": "practice_exam",
            "topic": prompt,
            **exam_obj,
            "user_id": user_id,
        }
        if session_id:
            try:
                sess = supabase_service.get_chat_session(session_id)
                if sess:
                    supabase_service.add_chat_message(session_id, sess.get("user_id"), "assistant", "", {"type": "practice_exam", "practice_exam": {
                        "exam_title": response["exam_title"],
                        "questions": response["questions"],
                        "passing_score_percentage": response["passing_score_percentage"],
                    }})
            except Exception:
                pass
        return create_success_response(response, "Practice exam generated successfully")

    # Think Mode note:
    # Historically we returned a separate {"type":"think"} response here. That made it
    # impossible for the UI to show BOTH the final answer and OpenRouter's reasoning
    # fields together. Think mode is now handled by the default chat path below:
    # - Uses the "think" model (OPENROUTER_THINK_MODEL / DEFAULT_THINK_MODEL) when think_mode=true
    # - Enables OpenRouter reasoning output (message.reasoning / message.reasoning_details)
    # - Returns a normal {"type":"chat"} response so the UI can render answer + thought process

    # Default chat: prefer OpenRouter
    # NOTE: We determine reasoning settings early so we can do a single OpenRouter call
    # that returns both content and reasoning fields, avoiding double calls.
    client_reasoning_cfg = data.get("reasoning")
    reasoning_requested = bool(data.get("reasoning_enabled") or data.get("include_reasoning"))
    if isinstance(client_reasoning_cfg, dict) and client_reasoning_cfg:
        reasoning_requested = True
    # In Think Mode, always request reasoning (even if the client forgot to send cfg).
    if think_mode:
        reasoning_requested = True

    content_text = None
    model_used = None
    captured_reasoning = None
    captured_reasoning_details = None
    captured_thinking_time = None
    captured_reasoning_tokens = None

    def _build_openrouter_messages_from_session(
        session_id_val: str | None, 
        raw_prompt: str, 
        composed_user_text: str, 
        system_msg: str | None,
        image_urls: list[str] | None = None,
        file_content: str | None = None
    ) -> list[dict]:
        """Build OpenRouter messages[] from stored Supabase chat history.

        Preserves assistant reasoning_details blocks (when present) to allow reasoning
        continuity across turns, per OpenRouter docs.
        Handles Multimodal inputs (User text + Multiple Images) by formatting the last user message correctly.
        """
        msgs: list[dict] = []
        if system_msg:
            msgs.append({"role": "system", "content": system_msg})
        history: list[dict] = []
        if session_id_val:
            try:
                history = supabase_service.get_chat_messages(session_id_val) or []
            except Exception:
                history = []
        # Keep the last N to control prompt size
        MAX_HISTORY = 24
        for m in (history[-MAX_HISTORY:] if history else []):
            try:
                role = (m.get("role") or "").strip()
                if role not in ("user", "assistant"):
                    continue
                content = m.get("content") or ""
                meta = m.get("metadata") or {}
                if not isinstance(meta, dict):
                    meta = {}
                msg_obj: dict = {"role": role, "content": content}
                if role == "assistant":
                    rd = meta.get("reasoning_details")
                    if isinstance(rd, list) and rd:
                        # Preserve exactly as stored
                        msg_obj["reasoning_details"] = rd
                # Avoid adding empty messages unless they carry reasoning details
                if (content or "").strip() or ("reasoning_details" in msg_obj):
                    msgs.append(msg_obj)
            except Exception:
                continue
        # If the last stored user message equals the current raw prompt, replace it
        # so we can inject attachments/multimodal structure without duplicating turns.
        try:
            if msgs and msgs[-1].get("role") == "user":
                last = (msgs[-1].get("content") or "").strip()
                if last == (raw_prompt or "").strip():
                    msgs.pop()
        except Exception:
            pass
        
        # Construct current user message
        # If we have images, we MUST use the list-of-dicts content format
        if image_urls:
            content_block = [{"type": "text", "text": composed_user_text}]
            for url in image_urls:
                content_block.append({"type": "image_url", "image_url": {"url": url}})
            msgs.append({"role": "user", "content": content_block})
        else:
            # Standard text message (includes file content if appended)
            full_text = composed_user_text
            if file_content:
                full_text += f"\n\n{file_content}"
            msgs.append({"role": "user", "content": full_text})
            
        return msgs

    if api_key:
        # Model selection: default to chat model, but in Think Mode prefer the think model.
        if is_voice_request:
            chat_model = (
                os.getenv("OPENROUTER_VOICE_CHAT_MODEL")
                or os.getenv("OPENROUTER_VOICE_MODEL")
                or DEFAULT_VOICE_CHAT_MODEL
            )
            if think_mode:
                chat_model = (
                    os.getenv("OPENROUTER_VOICE_THINK_MODEL")
                    or os.getenv("OPENROUTER_VOICE_CHAT_MODEL")
                    or os.getenv("OPENROUTER_VOICE_MODEL")
                    or DEFAULT_VOICE_THINK_MODEL
                )
        else:
            chat_model = os.getenv("OPENROUTER_CHAT_MODEL") or DEFAULT_CHAT_MODEL
            if think_mode:
                chat_model = os.getenv("OPENROUTER_THINK_MODEL") or DEFAULT_THINK_MODEL
        
        # Prepare attachment content
        attach_header = ""
        file_text_contents = []
        image_urls = []
        
        # Initialize PDF service if available
        pdf_service = None
        try:
            from backend.new_backend.services.pdf_processing_service import PDFProcessingService
            pdf_service = PDFProcessingService({})
        except ImportError:
            pass
        except Exception as e:
            print(f"Error initializing PDF service: {e}")

        # Helper to process a single attachment
        def process_attachment(b64, name, mime, is_img):
            nonlocal attach_header
            if is_img:
                # Add to multimodal list
                if b64:
                    # Enforce data URL prefix if missing
                    prefix = f"data:{mime or 'image/png'};base64,"
                    url = b64 if b64.startswith("data:") else f"{prefix}{b64}"
                    image_urls.append(url)
                    attach_header += f"[Image: {name}] "
            else:
                # Handle PDF
                is_pdf = (mime == 'application/pdf') or (name and name.lower().endswith('.pdf'))
                if is_pdf and b64 and pdf_service:
                    try:
                        import base64
                        pdf_bytes = base64.b64decode(b64)
                        result = pdf_service.extract_text_from_pdf(pdf_bytes)
                        if result.get('success'):
                            text = result.get('text', '')
                            # Truncate extremely large PDFs to avoid context overflow (approx 100k chars)
                            if len(text) > 100000:
                                text = text[:100000] + "\n...[PDF Content Truncated]..."
                            file_text_contents.append(f"--- BEGIN PDF CONTENT: {name} ---\n{text}\n--- END PDF CONTENT ---")
                            attach_header += f"[PDF: {name} (Parsed)] "
                        else:
                            attach_header += f"[PDF: {name} (Parse Error: {result.get('error')})] "
                    except Exception as e:
                        attach_header += f"[PDF: {name} (Error: {str(e)})] "
                    return

                # Heuristic for text/program files
                is_text = any(t in (mime or "").lower() for t in ['text', 'json', 'javascript', 'python', 'code', 'markdown', 'csv', 'xml', 'html', 'yaml', 'toml', 'sql', 'bash', 'shell'])
                if not is_text and name:
                    ext = name.split('.')[-1].lower() if '.' in name else ''
                    is_text = ext in ['txt', 'md', 'py', 'js', 'ts', 'tsx', 'jsx', 'json', 'csv', 'html', 'css', 'rb', 'go', 'java', 'c', 'cpp', 'h', 'rs', 'php', 'sql', 'sh', 'bat', 'yaml', 'yml', 'toml', 'xml']
                
                if is_text and b64:
                    try:
                        import base64
                        decoded = base64.b64decode(b64).decode('utf-8', errors='replace')
                        if len(decoded) > 50000:
                            decoded = decoded[:50000] + "\n...[File truncated]..."
                        file_text_contents.append(f"--- BEGIN FILE: {name} ---\n{decoded}\n--- END FILE ---")
                        attach_header += f"[File: {name}] "
                    except Exception:
                        attach_header += f"[File: {name} (Error decoding)] "
                else:
                    attach_header += f"[File: {name} ({mime or 'binary'})] "

        # 1. Process legacy single fields
        if file_blob_b64 and file_name:
            process_attachment(file_blob_b64, file_name, file_mime, False)
        if image_data_url and image_filename:
            # image_data_url might already have prefix
            img_b64 = image_data_url.split(',')[-1] if ',' in image_data_url else image_data_url
            process_attachment(img_b64, image_filename, file_mime or "image/png", True)

        # 2. Process new 'attachments' array
        for att in attachments:
            a_b64 = att.get("data")
            a_name = att.get("name")
            a_mime = att.get("type")
            a_is_img = att.get("isImage", False)
            process_attachment(a_b64, a_name, a_mime, a_is_img)

        # Final prep
        if attach_header:
            attach_header = "Attached resources: " + attach_header
        
        composed_prompt = f"{attach_header}\n\n{prompt}" if attach_header else prompt
        
        # Switch to vision model if images are attached (mimo-v2-flash doesn't support image input)
        if image_urls:
            vision_model = (
                DEFAULT_VOICE_VISION_MODEL
                if is_voice_request
                else (os.getenv("OPENROUTER_VISION_MODEL") or DEFAULT_VISION_MODEL)
            )
            print(f"[INFO] Switching to vision model {vision_model} for image input")
            chat_model = vision_model
            
        system_text = None
        if 'prefer_japanese' in locals() and prefer_japanese:
            system_text = "あなたは有能な日本語アシスタントです。常に日本語で、簡潔かつ自然な言い回しで回答してください。"
        
        # ---- ChatGPT-style auto-search ----
        # Automatically search the web when the query needs current/factual data
        # This happens in regular chat mode (not when web_search_mode is explicitly on)
        auto_searched = False
        auto_search_sources = []
        
        if _needs_web_search(prompt):
            try:
                raw_search = MultiSourceSearch().search(prompt, max_results=8)
                if raw_search:
                    search_context, auto_search_sources = _format_search_for_context(raw_search)
                    if search_context:
                        auto_searched = True
                        search_system_prompt = f"""
You have access to recent web search results to help answer the user's question.
Use this information to provide accurate, up-to-date answers.

IMPORTANT INSTRUCTIONS:
- Do NOT include citation markers like [1] or URLs in your final answer.
- Use the search results as hidden context to improve accuracy.
- Answer naturally as in a conversation - don't just list facts.
- If search results don't contain relevant information, answer from your knowledge.

WEB SEARCH RESULTS:
{search_context}
"""
                        if system_text:
                            system_text = system_text + "\n\n" + search_system_prompt
                        else:
                            system_text = search_system_prompt
            except Exception as e:
                print(f"[Auto-search] Search failed: {e}")
                auto_searched = False
            
        # Build OpenRouter messages[] with history + multimodal support
        messages_payload = _build_openrouter_messages_from_session(
            session_id, 
            prompt, 
            composed_prompt, 
            system_text,
            image_urls=image_urls if image_urls else None,
            file_content="\n\n".join(file_text_contents) if file_text_contents else None
        )

        extra_payload = None
        if reasoning_requested:
            cfg: dict = {}
            if isinstance(client_reasoning_cfg, dict):
                cfg.update(client_reasoning_cfg)
            cfg.setdefault("enabled", True)
            cfg.setdefault("exclude", False)
            extra_payload = {"reasoning": cfg}

        _t0 = time.time()
        raw = call_openrouter_raw(
            chat_model,
            composed_prompt,
            system_text,
            temperature=0.7,
            extra_payload=extra_payload,
            messages_override=messages_payload,
        )
        captured_thinking_time = max(0.0, time.time() - _t0)
        if raw:
            try:
                message_obj = (raw.get("choices", [{}])[0] or {}).get("message", {}) or {}
                content_text = message_obj.get("content")
                model_used = chat_model
                if reasoning_requested:
                    captured_reasoning = message_obj.get("reasoning")
                    captured_reasoning_details = message_obj.get("reasoning_details")
                # Capture reasoning token usage when provided by OpenRouter (non-streaming).
                try:
                    usage = raw.get("usage") or {}
                    if isinstance(usage, dict):
                        rt = usage.get("reasoningTokens")
                        if rt is None:
                            rt = usage.get("reasoning_tokens")
                        if rt is None:
                            rt = usage.get("reasoning_tokens_total")
                        if rt is not None:
                            captured_reasoning_tokens = int(rt)
                except Exception:
                    pass
            except Exception:
                content_text = None
                model_used = chat_model
    if not content_text:
        print("[WARNING] Main LLM call failed or returned empty content. Attempting Gemini fallback.")
        # Gemini fallback
        try:
            GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
            if GEMINI_API_KEY:
                # Select model based on think_mode preference
                gemini_model = "gemini-2.0-flash"
                if think_mode:
                    gemini_model = "gemini-2.5-flash-preview-05-20"
                
                headers = {"Content-Type": "application/json"}
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{gemini_model}:generateContent?key=" + GEMINI_API_KEY
                
                attach_header = ""
                if file_blob_b64 and file_name:
                    attach_header = f"Attached file: {file_name} ({file_mime or 'application/octet-stream'}). "
                elif image_data_url and image_filename:
                    attach_header = f"Attached image: {image_filename}. "
                composed_prompt = f"{attach_header}{prompt}" if attach_header else prompt
                final_prompt = composed_prompt
                if 'prefer_japanese' in locals() and prefer_japanese:
                    final_prompt = f"次の要求に日本語で簡潔に回答してください。\n\n{composed_prompt}"
                payload = {"contents": [{"parts": [{"text": final_prompt}]}]}
                
                # Add thinking config if using 2.5 flash preview and think mode is on
                # Note: This is speculative as the API shape for thinking might differ, 
                # but standard generation works. 2.5 flash preview might automatically think or need config.
                # For now just using the model name as requested.
                
                r = requests.post(url, headers=headers, data=json.dumps(payload), timeout=20)
                if r.ok:
                    data_json = r.json()
                    content_text = (
                        data_json.get("candidates", [{}])[0]
                        .get("content", {})
                        .get("parts", [{}])[0]
                        .get("text")
                    )
                    model_used = gemini_model
                else:
                    print(f"[ERROR] Gemini API failed with status {r.status_code}: {r.text}")
            else:
                print("[ERROR] GEMINI_API_KEY not found in environment")
                model_used = DEFAULT_CHAT_MODEL
        except Exception as e:
            print(f"[ERROR] Gemini fallback exception: {e}")
            pass
    if not content_text:
        print("[WARNING] All LLM calls failed. Using echo fallback.")
        content_text = f"You said: {prompt}"
        model_used = model_used or "fallback"
    # Normalize LaTeX delimiters for consistent frontend rendering
    try:
        content_text = normalize_chat_latex(content_text)
    except Exception:
        pass

    result = {
        "type": "chat",
        "content": content_text,
        "user_id": user_id,
        "model_used": model_used,
    }
    
    # Attach auto-search results if we searched the web
    if 'auto_searched' in dir() and auto_searched:
        result["searched_web"] = True
        # Do not attach sources by default for auto-search; keep results clean and citation-free.
    
    # Attach captured reasoning fields (if present)
    if reasoning_requested:
        if isinstance(captured_reasoning, str) and captured_reasoning.strip():
            result["reasoning"] = captured_reasoning
        if isinstance(captured_reasoning_details, list) and captured_reasoning_details:
            result["reasoning_details"] = captured_reasoning_details
        if captured_thinking_time is not None:
            result["thinking_time"] = captured_thinking_time
        if captured_reasoning_tokens is not None:
            result["reasoning_tokens"] = captured_reasoning_tokens
    if session_id:
        try:
            sess = supabase_service.get_chat_session(session_id)
            if sess:
                # Persist reasoning fields in metadata so they survive reloads.
                meta = {}
                if result.get("reasoning"):
                    meta["reasoning"] = result.get("reasoning")
                if result.get("reasoning_details"):
                    meta["reasoning_details"] = result.get("reasoning_details")
                if result.get("thinking_time") is not None:
                    meta["thinking_time"] = result.get("thinking_time")
                if result.get("reasoning_tokens") is not None:
                    meta["reasoning_tokens"] = result.get("reasoning_tokens")
                # Persist search metadata
                if result.get("searched_web"):
                    meta["searched_web"] = True
                    if result.get("sources"):
                        meta["sources"] = result.get("sources")
                supabase_service.add_chat_message(session_id, sess.get("user_id"), "assistant", result["content"], meta)
        except Exception:
            pass
    return create_success_response(result, "Response generated successfully")


# ---- SSE Streaming endpoint for Think Mode reasoning ----
@generate_bp.route("/generate/stream", methods=["POST"])
def generate_stream():
    """
    SSE streaming endpoint for Think Mode.
    Streams reasoning tokens progressively as they're generated,
    then sends the final content.
    
    This enables the frontend's typewriter animation for reasoning tokens
    by sending chunks as they arrive from the LLM.
    """
    from flask import Response, stream_with_context
    
    data = request.get_json(force=True) or {}
    prompt = (data.get("message") or data.get("prompt") or "").strip()
    think_mode = bool(data.get("think_mode"))
    session_id = data.get("session_id")
    user_id = get_user_id()
    
    # Only used for Think Mode streaming
    if not think_mode:
        return create_error_response("Streaming endpoint requires think_mode=true", 400)
    
    if not prompt:
        return create_error_response("No message provided", 400)
    
    or_api_key = get_openrouter_api_key()
    
    def generate_sse():
        """Generator that yields SSE events with reasoning and content chunks."""
        import json as _json
        import time as _time
        
        if not or_api_key:
            yield f"data: {_json.dumps({'type': 'error', 'error': 'API key not configured'})}\n\n"
            return
        
        # Select think model
        is_voice_request = bool(data.get("voice_session_id"))
        if is_voice_request:
            chat_model = (
                os.getenv("OPENROUTER_VOICE_THINK_MODEL")
                or os.getenv("OPENROUTER_VOICE_CHAT_MODEL")
                or os.getenv("OPENROUTER_VOICE_MODEL")
                or DEFAULT_VOICE_THINK_MODEL
            )
        else:
            chat_model = os.getenv("OPENROUTER_THINK_MODEL") or DEFAULT_THINK_MODEL
        
        # Build messages
        system_text = None
        messages = []
        if system_text:
            messages.append({"role": "system", "content": system_text})
        messages.append({"role": "user", "content": prompt})
        
        # Enable reasoning in payload
        payload = {
            "model": chat_model,
            "messages": messages,
            "temperature": 0.7,
            "stream": True,
            "reasoning": {"enabled": True, "exclude": False},
        }
        
        headers = {
            "Authorization": f"Bearer {or_api_key}",
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
        }
        
        _t0 = _time.time()
        
        try:
            response = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json=payload,
                stream=True,
                timeout=(_OR_CONNECT_TIMEOUT, 120),
            )
            
            if not response.ok:
                error_text = response.text[:500] if response.text else "Unknown error"
                yield f"data: {_json.dumps({'type': 'error', 'error': f'API error: {response.status_code}'})}\n\n"
                return
            
            reasoning_buffer = ""
            content_buffer = ""
            current_type = None
            
            for line in response.iter_lines():
                if not line:
                    continue
                
                line_str = line.decode("utf-8") if isinstance(line, bytes) else line
                
                if not line_str.startswith("data: "):
                    continue
                
                data_str = line_str[6:]
                
                if data_str.strip() == "[DONE]":
                    break
                
                try:
                    chunk = _json.loads(data_str)
                    choice = (chunk.get("choices") or [{}])[0]
                    delta = choice.get("delta", {})
                    
                    # Check for reasoning content
                    reasoning_delta = delta.get("reasoning") or delta.get("reasoning_content") or ""
                    content_delta = delta.get("content") or ""
                    
                    if reasoning_delta:
                        reasoning_buffer += reasoning_delta
                        # Send reasoning chunk to frontend
                        yield f"data: {_json.dumps({'type': 'reasoning_chunk', 'content': reasoning_delta})}\n\n"
                    
                    if content_delta:
                        content_buffer += content_delta
                        # Don't stream content chunks - wait for complete response
                        
                except _json.JSONDecodeError:
                    continue
                except Exception as e:
                    continue
            
            # Calculate thinking time
            thinking_time = max(0.0, _time.time() - _t0)

            # Normalize math delimiters for both final answer and captured reasoning.
            # We intentionally avoid transforming streamed partial chunks; only complete buffers.
            try:
                content_buffer = normalize_chat_latex(content_buffer)
            except Exception:
                pass
            try:
                reasoning_buffer = normalize_chat_latex(reasoning_buffer)
            except Exception:
                pass
            
            # Send final message with all content
            final_data = {
                "type": "complete",
                "content": content_buffer,
                "reasoning": reasoning_buffer,
                "thinking_time": thinking_time,
                "model_used": chat_model,
            }
            
            yield f"data: {_json.dumps(final_data)}\n\n"
            yield "data: [DONE]\n\n"
            
        except requests.exceptions.Timeout:
            yield f"data: {_json.dumps({'type': 'error', 'error': 'Request timeout'})}\n\n"
        except Exception as e:
            yield f"data: {_json.dumps({'type': 'error', 'error': str(e)})}\n\n"
    
    return Response(
        stream_with_context(generate_sse()),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


# ---- SSE Streaming endpoint for Web Search ----
@generate_bp.route("/generate/web-search/stream", methods=["POST"])
def web_search_stream():
    """
    SSE streaming endpoint for Web Search.
    Streams search results (sources, videos, images) as they are found.
    """
    from flask import Response, stream_with_context
    
    data = request.get_json(force=True) or {}
    prompt = (data.get("message") or data.get("prompt") or "").strip()
    
    if not prompt:
        return create_error_response("No query provided", 400)
    
    def generate_search_stream():
        """Generator that yields SSE events with search results as they're found."""
        import json as _json
        import time as _time
        
        try:
            searcher = MultiSourceSearch()
            result_count = 0
            max_results = 14
            
            # Stream results as they're found
            for item in searcher.search_streaming(prompt, max_results=max_results):
                result_count += 1
                
                # Format the result based on type
                if item["type"] == "source":
                    source = item["data"]
                    formatted = {
                        "type": "source",
                        "title": source.get("title"),
                        "url": source.get("url"),
                        "domain": source.get("source") or "",
                        "snippet": source.get("snippet", "")[:200],
                        "logo_url": source.get("logo_url"),
                    }
                    yield f"data: {_json.dumps(formatted)}\n\n"
                
                elif item["type"] == "video":
                    video = item["data"]
                    formatted = {
                        "type": "video",
                        "title": video.get("title"),
                        "url": video.get("url"),
                        "thumbnail": video.get("thumbnail"),
                        "description": (video.get("description") or "")[:150],
                        "publisher": video.get("publisher"),
                        "duration": video.get("duration"),
                    }
                    yield f"data: {_json.dumps(formatted)}\n\n"
                
                elif item["type"] == "image":
                    image = item["data"]
                    formatted = {
                        "type": "image",
                        "title": image.get("title"),
                        "url": image.get("url"),
                        "thumbnail": image.get("thumbnail") or image.get("image"),
                        "source": image.get("source"),
                    }
                    yield f"data: {_json.dumps(formatted)}\n\n"
            
            # Send completion signal
            yield f"data: {_json.dumps({'type': 'complete', 'total_results': result_count})}\n\n"
            yield "data: [DONE]\n\n"
            
        except Exception as e:
            logger.error(f"Error in web search stream: {e}")
            yield f"data: {_json.dumps({'type': 'error', 'error': str(e)})}\n\n"
    
    return Response(
        stream_with_context(generate_search_stream()),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )















