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
import math
import requests
import uuid
from pathlib import Path
import logging
import re as _re
# Note: validate_generated_code and clean_generated_code are now handled internally by EnhancedKodiscRenderer
# Rebuilt pipeline: avoid heavy cleaner; use lightweight validation and explicit fallbacks

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

# ---- OpenRouter defaults (fast by default; overridable via env) ----
DEFAULT_CHAT_MODEL = os.getenv("OPENROUTER_CHAT_MODEL") or "xiaomi/mimo-v2-flash"
DEFAULT_THINK_MODEL = os.getenv("OPENROUTER_THINK_MODEL") or "xiaomi/mimo-v2-flash"
# Vision model for when images are attached (mimo-v2 doesn't support image input)
DEFAULT_VISION_MODEL = os.getenv("OPENROUTER_VISION_MODEL") or "xiaomi/mimo-v2-flash"
# Manim/code generation tends to work best on dedicated coder models
DEFAULT_VIDEO_MODEL = os.getenv("OPENROUTER_VIDEO_MODEL") or "xiaomi/mimo-v2-flash"
DEFAULT_FLASHCARD_MODEL = os.getenv("OPENROUTER_FLASHCARD_MODEL") or DEFAULT_CHAT_MODEL
DEFAULT_EXAM_MODEL = os.getenv("OPENROUTER_EXAM_MODEL") or DEFAULT_CHAT_MODEL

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
    
    # Skip search for obvious conversational/creative queries
    skip_indicators = [
        "hello", "hi ", "hey ", "thanks", "thank you", "bye", "goodbye",
        "help me write", "write a", "write me", "create a story",
        "explain the concept", "summarize this", "translate this",
        "rewrite this", "code a", "build a", "make a", "design a",
        "imagine", "pretend", "roleplay", "let's play", "tell me a joke",
        "what do you think", "your opinion", "can you", "could you"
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

def _strip_forbidden_imports(code: str) -> str:
    """Remove forbidden imports like manim_physics that cause ModuleNotFoundError.
    Also fixes incorrect import names like kodisc, kodiism, manim_kodicourse to manim_kodisc."""
    try:
        import re as _re
        s = code or ""
        
        # List of forbidden modules
        forbidden = ['manim_physics', 'manim_kodicourse']
        
        for forbidden_mod in forbidden:
            # Remove standalone import lines
            s = _re.sub(rf"(?m)^\s*from\s+{forbidden_mod}\s+import.*$", "", s)
            s = _re.sub(rf"(?m)^\s*import\s+{forbidden_mod}.*$", "", s)
            # Remove from multi-import lines
            s = _re.sub(rf",\s*{forbidden_mod}\s*", "", s)
            s = _re.sub(rf"{forbidden_mod}\s*,", "", s)
            s = _re.sub(rf"\b{forbidden_mod}\b", "", s)
        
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
    """Rewrite deprecated or invalid camera animation calls to a compatible form.

    - ManimCE exposes ``self.camera.frame.animate`` for camera animations; some code
      incorrectly uses ``self.camera.animate``. We rewrite those safely.
    """
    try:
        import re as _re
        s = code or ""
        # Replace occurrences not already using .frame
        s = _re.sub(r"\bself\s*\.\s*camera\s*\.\s*animate\b", "self.camera.frame.animate", s)
        # Also patch begin/end ambient camera rotation calls that may be missing on Scene
        # (no-op if already valid)
        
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

        code = _re_loc.sub(r"font_size\s*=\s*([0-9]+(?:\.[0-9]+)?)", _clamp_font, code)
        code = _re_loc.sub(r"\.scale\(\s*([0-9]*\.?[0-9]+)\s*\)", _clamp_scale, code)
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
    # Ensure session_id is available before any early returns/branches that may use it
    session_id = data.get("session_id")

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
    flashcard_mode = bool(data.get("flashcard_mode"))
    web_search_mode = bool(data.get("web_search_mode"))
    practice_exam_mode = bool(data.get("practice_exam_mode"))
    think_mode = bool(data.get("think_mode"))
    graph_mode = bool(data.get("graph_mode"))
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

    # Helper: OpenRouter chat wrapper
    def call_openrouter(model: str, user_text: str, system_text: str | None = None, temperature: float = 0.7, extra_payload: dict | None = None, max_tokens: int | None = None) -> str | None:
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key or not model:
            return None
        try:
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
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            }
            r = _OPENROUTER_HTTP.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=(_OR_CONNECT_TIMEOUT, _OR_READ_TIMEOUT),
            )
            if not r.ok:
                return None
            resp = r.json()
            content = (
                resp.get("choices", [{}])[0]
                .get("message", {})
                .get("content")
            )
            return content
        except Exception:
            return None

    def call_openrouter_raw(model: str, user_text: str, system_text: str | None = None, temperature: float = 0.7, extra_payload: dict | None = None, max_tokens: int | None = None, messages_override: list[dict] | None = None) -> dict | None:
        """Low-level OpenRouter call that returns the raw JSON dict.

        Useful for accessing message.reasoning when models expose it.
        """
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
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
                "Authorization": f"Bearer {api_key}",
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

    if video_mode or scroll_video_mode:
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
        scroll_mode = scroll_video_mode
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
            
            Uses only basic text elements with guaranteed non-overlapping positioning.
            """
            import re as _re
            title = (title or "Scene").replace("'", "\\'")
            raw = (script or "").replace("`", " ").strip()
            # Split into bullets
            sentences = [s.strip() for s in raw.split('.') if len(s.strip()) > 5]
            bullets = sentences[:4]
            
            lines = [
                "from manim import *",
                "",
                "class AutoScene(Scene):",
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
                "        # Layout: Vertical Stack",
                "        if items:",
                "            body = ContentColumn(*items, align='left', buff=0.4)",
                "            body.next_to(header, DOWN, buff=1.0)",  # Generous buffer
                "            self.play(FadeIn(header))",
                "            self.play(LaggedStart(*[FadeIn(m, shift=RIGHT) for m in body], lag_ratio=0.3))",
                "        else:",
                "            self.play(FadeIn(header))",
                "        ",
                "        self.wait(2)"
            ])
            simple_code = "\n".join(lines)
            
            return {
                "scene_title": title,
                "script": script,
                "manim_code": simple_code,
                "duration": duration
            }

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
            if not os.getenv("OPENROUTER_API_KEY"):
                return scenes_out, "OPENROUTER_API_KEY not set", None
            # Prefer user-requested model for Manim generation
            model = os.getenv("OPENROUTER_VIDEO_MODEL") or os.getenv("OPENROUTER_CHAT_MODEL") or DEFAULT_VIDEO_MODEL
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
- 'bullets': 2-4 short, punchy bullet points summarizing the key concepts.
- 'code_snippet': Optional syntax-highlighted code block if relevant (e.g. for math/coding topics).
- 'manim_code': CRITICAL. Write standard Manim code (using self.play, Create, Write, etc.) to visualize the concept.
    - IMPORTANT: A variable 'panel_center' is available. You MUST shift your main objects to it using .move_to(panel_center) or .shift(panel_center). Example: circle.move_to(panel_center).
    - Use standard objects: Text, MathTex, Circle, Square, NumberPlane, Axes, FunctionGraph, etc.
    - Use kodisc components: TitleBlock, SafeText, SafeMathTex, TwoColumnLayout, ContentColumn, QuickTable, ProgramContainer, SlopeField, etc.
    - Do NOT create a class or construct method; just write the animation commands.
    - Keep animations concise (match the duration).
    - Always use VGroup() for grouping, never Group().
    - LaTeX ONLY in SafeMathTex/SafeTex with raw strings r"..." (no Unicode symbols).
- 'duration': Estimated seconds (10-20s).
- No markdown, no prose.
CRITICAL: Do NOT use `from manim.utils.color import Colors`. 
Use standard Manim color constants directly (e.g., `RED`, `BLUE`, `WHITE`).
Do NOT write any `import` statements; the environment is pre-loaded with `from manim import *`.
CRITICAL - Forbidden Imports: NEVER import `manim_physics`, `manim_kodicourse`, or any other external Manim plugins. These libraries are NOT available. Use standard Manim components like `SlopeField`, `VectorField2D`, `Arrow`, `Vector` instead.
ProgramContainer: Always use keyword arguments: `ProgramContainer(code="...", title="...")` - never pass code as first positional argument."""
                
                user_video = f"Topic: {prompt}\nLanguage: {lang}\nTarget Audience: {depth_level}\nCreate a scroll lesson with rich animations using Manim code for each section."
                extra_payload = {"response_format": {"type": "json_object"}}
            else:
                # Video mode now uses a consistent high-quality style (no depth levels)
                system_video = r"""You are an elite Educational Content Architect creating Khan Academy / 3Blue1Brown style videos.
Output strictly valid JSON: {"scenes": [{"scene_title": str, "script": str, "manim_code": str, "duration": int}]}.

### PRODUCTION PHILOSOPHY (CRITICAL)
Create videos that explain concepts VISUALLY, not textually. Your goal is to make viewers *feel* the concept through animation.

1. **Visual Intuition First**: Show WHY something works before HOW. Use geometric animations to build intuition.
2. **Progressive Build-Up**: Start simple, then layer complexity. Never dump information all at once.
3. **Minimal Text**: Prefer animated visuals over walls of text. If you must use text, keep it SHORT (1-2 sentences max on screen).
4. **Smooth Transitions**: Use ReplacementTransform and MoveToTarget for fluid morphing between states.
5. **Emphasis Through Animation**: Highlight important elements with Indicate(), Circumscribe(), or Flash() instead of static highlights.
6. **Contextual Relevance**: Every visual should directly illustrate what the narration is saying at that moment.

### ARCHITECTURAL STANDARDS
- **Style**: Intuitive, visual, fluid. Use morphing (ReplacementTransform) and smooth motion.
- **Complexity**: High visual impact, low computational overhead. Use VGroups and vectorized operations; avoid loops > 50 iterations.
- **Imports**: DO NOT import `kodisc` or `manim_kodisc`. All components below are globally available.
- **Standard Manim Objects**: ALL standard Manim objects are available (BackgroundRect, SurroundingRectangle, NumberPlane, etc.). They are automatically exported.
- **Standard Library**: `math`, `numpy` (as `np`), and `random` are already imported and available. DO NOT import them again.
- **CRITICAL - Color Imports**: Do NOT use `from manim.utils.color import Colors`. Use standard Manim color constants directly (e.g., `RED`, `BLUE`, `WHITE`). Do NOT write any `import` statements; the environment is pre-loaded with `from manim import *`.
- **CRITICAL - Forbidden Imports**: NEVER import `manim_physics`, `manim_kodicourse`, or any other external Manim plugins. These libraries are NOT available. Use standard Manim components like `SlopeField`, `VectorField2D`, `Arrow`, `Vector` instead.

###############################################################################
# MANDATORY TWO-COLUMN LAYOUT (2D SCENES) - STRICTLY ENFORCED
###############################################################################

For ALL 2D scenes, you MUST use a strict two-column layout separating content:

**LEFT COLUMN (Text & Formulas ONLY):**
- All explanatory text (SafeText)
- All mathematical formulas and equations (SafeMathTex)
- Bullet points, derivations, step-by-step explanations
- NO diagrams, NO graphs, NO geometric shapes - these must be on the RIGHT

**RIGHT COLUMN (Visuals ONLY):**
- All graphs (Axes, FunctionGraph, NumberPlane)
- All geometric shapes (Circle, Square, Triangle, Polygon, etc.)
- All diagrams, vector fields, data visualizations
- NO explanatory text, NO formulas - these must be on the LEFT

**REQUIRED Implementation Pattern:**
```python
# LEFT: Text/formulas only
text_content = VGroup(
    SafeText("Explanation", font_size=28),
    SafeMathTex(r"f(x) = x^2")
).arrange(DOWN, aligned_edge=LEFT)

# RIGHT: Visuals only
visual_content = VGroup(axes, graph)

# MANDATORY: Use TwoColumnLayout
layout = TwoColumnLayout()
layout.add_left(text_content)    # Text ALWAYS left
layout.add_right(visual_content) # Visuals ALWAYS right
```

###############################################################################
# GRAPH RENDERING RULES (PREVENTS LINES ESCAPING AXES)
###############################################################################

1. **Match ranges to function behavior**:
   ```python
   # BAD: x**3 at x=5 is 125, exceeds y_range!
   axes = Axes(x_range=[-5, 5], y_range=[-5, 5])
   graph = axes.plot(lambda x: x**3)  # LINES ESCAPE!
   
   # GOOD: Appropriate ranges
   axes = Axes(x_range=[-2, 2], y_range=[-10, 10])
   graph = axes.plot(lambda x: x**3, x_range=[-2, 2])
   ```

2. **Clip extreme values** with np.clip():
   ```python
   graph = axes.plot(lambda x: np.clip(1/x, -5, 5), x_range=[-3, 3])
   ```

3. **Standard ranges** (memorize these):
   - sin/cos: y_range=[-1.5, 1.5]
   - x²: x_range=[-3,3] → y_range=[0, 10]
   - x³: x_range=[-2,2] → y_range=[-10, 10]
   - eˣ: x_range=[-2,2] → y_range=[0, 8]

4. **ALWAYS specify x_range in plot()** to match axes.


1. **Layout Engines**:
   - `header = TitleBlock("Title")` (Automatic positioning)
   - `body = TwoColumnLayout(left_mobj, right_mobj)` (Side-by-side, auto-scaling)
   - `body = ContentColumn(item1, item2, align='left')` (Vertical stack)
   - **DO NOT USE**: `BalancedColumns` (causes crashes - use `TwoColumnLayout` instead)
   - **CRITICAL - TwoColumnLayout API**: 
     - Use `.add_left(mobject)` and `.add_right(mobject)` to add content
     - Properties available: `.left`, `.right`, `.left_column`, `.right_column`, `.left_side`, `.right_side`, `.left_content`, `.right_content`
     - Methods available: `.add_left()`, `.add_right()`, `.add_to_left()`, `.add_to_right()`

2. **Typography & Math**:
   - Prose: `SafeText("Explanation")` (Auto-sized, clean)
   - Math: `SafeMathTex(r"e^{i\pi} + 1 = 0")` (Use raw strings r"", no $ wrappers)
   - **DO NOT USE**: `MathBlock` (does not exist - use `SafeMathTex` instead)
   - **CRITICAL - NO UNICODE IN LATEX**: Never use Unicode symbols (√, α, β, θ, etc.) inside `SafeMathTex` or `MathTex`. Always use LaTeX commands.
     - BAD: `SafeMathTex(r"t = √cot(x)")` 
     - GOOD: `SafeMathTex(r"t = \sqrt{\cot x}")`
   - **CRITICAL - ProgramContainer Usage**:
     - ALWAYS use keyword arguments: `ProgramContainer(title="...", code="...")`
     - NEVER pass code as first positional: `ProgramContainer(code_lines, title="...")` is WRONG
     - Correct: `ProgramContainer(title="Example", code="print('hello')")`

3. **Visual Modules**:
   - **Data**: `QuickTable(headers=["x", "y"], rows=[["1", "2"], ["3", "4"]])` (Strings only in rows!)
   - **Physics**: `SafeForceDiagram()`, `SafeVector([1, 2, 0])`
   - **Slope Fields**: `SlopeField(func, x_range, y_range, step_size=0.5)` 
     - **CRITICAL**: Use `step_size` parameter, NOT `step`. Example: `SlopeField(lambda p: p[0] + p[1], x_range=[-3,3,1], y_range=[-3,3,1], step_size=0.5)`
   - **3D**: `Safe3DSurface(...)`, `Safe3DText(...)` (Use in ThreeDScene)

### CRITICAL RULES (PREVENTS CRASHES)
1. **Grouping**: ALWAYS use `VGroup(...)` for grouping items. NEVER use `Group(...)` - `Create()` animation does not work on `Group`, causing NotImplementedError crashes.
   - GOOD: `items = VGroup(text1, text2)`
   - BAD: `items = Group(text1, text2)` (this will crash when using `Create()` or similar animations)
   - **Why**: `Create()` only works on VMobjects. `VGroup` is a VMobject, but `Group` is not.

2. **Constructor Parameters**: 
   - NEVER pass `label="string"` to Mobjects (e.g., `VGroup(..., label="Title")` is INVALID and causes TypeError)
   - NEVER use `linestyle=DASHED` or `stroke=DASHED`. Use `DashedLine(start, end)` if you need dashed lines.

3. **No Unicode in LaTeX**: Inside `SafeMathTex`, use `\sqrt{}` not `√`, `\alpha` not `α`, `\theta` not `θ`.

4. **Layouts**: Use `TwoColumnLayout`, NOT `BalancedColumns` (which causes crashes).

### ANIMATION BEST PRACTICES (Advanced Techniques)
- **Entry**: `self.play(Write(text), run_time=1)` or `self.play(FadeIn(mob, shift=UP))`
- **Progressive Graph**: `self.play(Create(graph), run_time=3, rate_func=linear)` 
- **Morphing**: `self.play(TransformMatchingShapes(eq1, eq2))` for equations
- **Highlighting**: `self.play(Indicate(term, scale_factor=1.3))` or use `SurroundingRectangle`
- **Dynamic Updates**: Use `ValueTracker` with `always_redraw()` for parameter animations
- **Layered Reveals**: `self.play(LaggedStart(*[FadeIn(e) for e in items], lag_ratio=0.3))`
- **Finalize**: Always end with `self.wait(2)`.

**ValueTracker Example (Professional Animation):**
```python
k = ValueTracker(1)
graph = always_redraw(lambda: axes.plot(lambda x: k.get_value()*np.sin(x), x_range=[-np.pi, np.pi]))
self.add(graph)
self.play(k.animate.set_value(3), run_time=2)  # Smooth parameter change
```

### LAYOUT MANAGEMENT (CRITICAL - PREVENTS OVERLAPS)
**NEVER add new content on top of existing content. Follow these rules:**

1. **Clear Before Add**: ALWAYS use `self.play(FadeOut(old_content))` BEFORE adding new content in the same area.
2. **Screen Real Estate**: The visible area is roughly `-7 to 7` horizontally and `-4 to 4` vertically. Don't exceed these bounds.
3. **Title Area**: Top 15% of screen (y > 2.5). Keep titles here.
4. **Main Content Area**: Center (y between -2 and 2.5). Most content goes here.
5. **Bottom Area**: Bottom 20% (y < -2). Use for supplementary info only.
6. **Sequential Replacement**: When explaining steps, replace old content with new:
   ```python
   # GOOD: Clear then show
   self.play(FadeOut(step1))
   self.play(FadeIn(step2))
   
   # BEST: Transform in place
   self.play(ReplacementTransform(step1, step2))
   ```
7. **Scale Appropriately**: Use `.scale(0.7)` or similar for secondary elements to prevent crowding.

### EXAMPLE 2D SCENE (SEQUENTIAL TEXT REVEAL + TWO-COLUMN LAYOUT)
```python
class QuadraticScene(Scene):
    def construct(self):
        # 1. Title at top
        title = TitleBlock("The Quadratic Formula")
        self.play(FadeIn(title))
        
        # 2. Set up two-column layout
        layout = TwoColumnLayout()
        layout.next_to(title, DOWN, buff=0.6)
        
        # 3. RIGHT COLUMN: Visual ONLY (graph) - create first
        axes = Axes(
            x_range=[-4, 4, 1], 
            y_range=[-5, 10, 2],
            x_length=5, y_length=4
        )
        parabola = axes.plot(lambda x: x**2 - 2*x - 3, x_range=[-3, 4], color=BLUE)
        roots = VGroup(
            Dot(axes.c2p(-1, 0), color=RED),
            Dot(axes.c2p(3, 0), color=RED)
        )
        visual_col = VGroup(axes, parabola, roots)
        layout.add_right(visual_col)
        
        # 4. Animate right column first (visual context)
        self.play(Create(axes), run_time=1)
        self.play(Create(parabola), run_time=2, rate_func=linear)
        
        # 5. LEFT COLUMN: Text appears ONE BY ONE synced with voiceover
        text_items = [
            SafeText("For ax² + bx + c = 0:", font_size=26),
            SafeMathTex(r"x = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a}"),
            SafeText("The discriminant:", font_size=24),
            SafeMathTex(r"\Delta = b^2 - 4ac"),
        ]
        
        # SEQUENTIAL REVEAL - each item appears as voiceover mentions it
        current_y = 1.5
        for item in text_items:
            item.scale(0.8).move_to(LEFT * 4 + UP * current_y)
            layout.add_left(item)
            self.play(FadeIn(item, shift=RIGHT * 0.2), run_time=0.6)
            self.wait(2)  # Time for voiceover to explain this point
            current_y -= 0.9
        
        # 6. Final highlight
        self.play(FadeIn(roots, scale=0.5))
        self.play(Indicate(roots, color=YELLOW))
        self.wait(2)
```

### EXAMPLE 3D SCENE (2D INTRO → CAMERA PAN → 3D VISUALIZATION)
```python
class ParaboloidScene(ThreeDScene):
    def construct(self):
        # PHASE 1: 2D Introduction (flat, camera facing default)
        intro = VGroup(
            SafeText("Let's see the paraboloid in 3D", font_size=36),
            SafeMathTex(r"z = x^2 + y^2", font_size=32)
        ).arrange(DOWN, buff=0.5)
        
        self.play(FadeIn(intro, shift=UP))
        self.wait(3)  # Voiceover explains what we'll see
        
        # PHASE 2: Camera Pan Transition
        self.play(FadeOut(intro))
        self.set_camera_orientation(phi=70*DEGREES, theta=-45*DEGREES)
        
        # PHASE 3: 3D Visualization
        axes = ThreeDAxes(x_range=[-2,2,1], y_range=[-2,2,1], z_range=[0,4,1])
        surface = Safe3DSurface(
            lambda u, v: np.array([u, v, u**2 + v**2]),
            u_range=[-1.5, 1.5], v_range=[-1.5, 1.5],
            resolution=(16, 16),
            fill_opacity=0.7
        )
        surface.set_color_by_gradient(BLUE, GREEN, YELLOW)
        
        self.play(Create(axes), run_time=1.5)
        self.play(Create(surface), run_time=3)
        self.begin_ambient_camera_rotation(rate=0.3)
        self.wait(5)
        self.stop_ambient_camera_rotation()
```
"""

                user_video = fr"""Topic: {prompt}
Language: {lang}

### CRITICAL: SCENE STRUCTURE
- Include "scene_type": "2D" or "scene_type": "3D" for EACH scene in your JSON output
- 2D scenes: Strict two-column layout (text LEFT, visuals RIGHT)
- 3D scenes: 2D text intro → camera pan → 3D visualization

### CRITICAL: SEQUENTIAL TEXT REVEAL
- Text and formulas MUST appear ONE BY ONE synced with voiceover timing
- NEVER display all text at once - each point appears individually with wait() between
- Use a for-loop pattern to reveal each text item sequentially

### STYLE REQUIREMENTS (Khan Academy / 3Blue1Brown)
- **VISUAL INTUITION**: Make concepts *visible*. Animate the idea, don't just describe it.
- **PROGRESSIVE BUILD**: Start with a simple case, then generalize. Layer complexity gradually.
- **MINIMAL TEXT**: Maximum 1-2 short sentences on screen at a time. Let animations do the talking.
- **SYNC WITH NARRATION**: Every animation should correspond precisely to what the voiceover is saying.
- **SMOOTH FLOW**: Use ReplacementTransform to morph between related objects. Avoid jarring cuts.

### TECHNICAL REQUIREMENTS
- **Visuals**: Use `Axes`, `FunctionGraph`, or `ParametricFunction` for math. Use `Safe3DSurface` for 3D concepts.
- **Graph Safety**: ALWAYS specify x_range in plot() calls. Match y_range to function behavior. Use np.clip() for asymptotes.
- **Graph Sizing**: Axes must have minimum width of 4 units and height of 3 units. Use readable axis labels.
- **Efficiency**: Optimize for rendering speed (avoid massive point clouds).
- **LaTeX**: Use standard LaTeX syntax only - no Unicode symbols in math expressions (use \sqrt, \alpha, \theta, etc.).
- **Groups**: ALWAYS use `VGroup()` for grouping, NEVER `Group()`. `Create()` animation does not work on `Group` objects.
- **Imports**: All standard Manim objects (BackgroundRect, SurroundingRectangle, etc.) are available - no need to import them. NEVER import `manim_physics` or other plugins.
- **SlopeField**: Use `step_size` parameter, not `step`.
- **TwoColumnLayout API**: Use `.add_left(mobject)` and `.add_right(mobject)`. You can also use `.left_side` and `.right_side` properties.
- **ProgramContainer**: Always use keyword arguments: `ProgramContainer(title="...", code="...")` - NEVER pass code as first positional argument."""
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

            # Serialize data for the script
            sections_json = _json.dumps(processed_sections, ensure_ascii=False)

            # Build the scene code with MovingCameraScene
            # Escape the JSON string for safe inclusion in Python code
            sections_json_escaped = sections_json.replace('\\', '\\\\').replace('"', '\\"').replace("'", "\\'")
            
            scene_code = f"""from manim import *
import numpy as np
import json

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
    SafeText = Text
    SafeMathTex = MathTex
    SafeNumberPlane = NumberPlane
    SafeVector = Vector

# Fallbacks
SafeText = SafeText or Text
SafeMathTex = SafeMathTex or MathTex
SafeNumberPlane = SafeNumberPlane or NumberPlane
SafeVector = SafeVector or Vector

class ScrollVideoScene(MovingCameraScene):
    def construct(self):
        # Configuration
        sections_data = json.loads('{sections_json_escaped}')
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
                    header = SafeText(title_text, font_size=48, weight=BOLD)
            else:
                header = SafeText(title_text, font_size=48, weight=BOLD)
            header.move_to(panel_center + UP * 3.5)
            
            # Bullets (Left side)
            bullets = section.get('bullets', [])
            bullet_group = VGroup()
            for b in bullets[:4]:  # Limit to 4 bullets
                try:
                    t = SafeText("• " + str(b), font_size=28, line_spacing=1.2)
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
                            return TitleBlock(*args, **kwargs)
                        return SafeText(str(args[0]) if args else "Title", font_size=48, weight=BOLD)
                    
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
                    exec_globals = {{
                        '__builtins__': __builtins__,
                        'self': self,
                        'panel_center': panel_center,
                        'np': np,
                        'math': math,
                        'VGroup': VGroup,
                        'Group': Group,
                        'Text': SafeText,
                        'MathTex': SafeMathTex,
                        'Tex': SafeMathTex,
                        'SafeText': SafeText,
                        'SafeMathTex': SafeMathTex,
                        'TitleBlock': safe_title_block,  # Use safe wrapper
                        'TwoColumnLayout': safe_two_column_layout,  # Use safe wrapper
                        'ContentColumn': safe_content_column,  # Use safe wrapper
                        'QuickTable': safe_quick_table,  # Use safe wrapper
                        'ProgramContainer': safe_program_container,  # Use safe wrapper
                        'BulletedPanel': safe_bulleted_panel,  # Use safe wrapper
                        'NumberPlane': SafeNumberPlane if SafeNumberPlane else NumberPlane,
                        'Axes': Axes,
                        'FunctionGraph': FunctionGraph,
                        'ParametricFunction': ParametricFunction,
                        'Circle': Circle,
                        'Square': Square,
                        'Rectangle': Rectangle,
                        'Line': Line,
                        'Arrow': Arrow,
                        'Vector': SafeVector if SafeVector else Vector,
                        'Dot': Dot,
                        'Polygon': Polygon,
                        'Table': Table,
                        'Code': Code,
                        'SurroundingRectangle': SurroundingRectangle,
                        'BackgroundRectangle': BackgroundRectangle,
                        'Create': Create,
                        'Write': Write,
                        'FadeIn': FadeIn,
                        'FadeOut': FadeOut,
                        'Transform': Transform,
                        'ReplacementTransform': ReplacementTransform,
                        'LaggedStart': LaggedStart,
                        'UP': UP,
                        'DOWN': DOWN,
                        'LEFT': LEFT,
                        'RIGHT': RIGHT,
                        'ORIGIN': ORIGIN,
                        'RED': RED,
                        'BLUE': BLUE,
                        'GREEN': GREEN,
                        'YELLOW': YELLOW,
                        'WHITE': WHITE,
                        'BLACK': BLACK,
                        'BOLD': BOLD,
                        'smooth': smooth,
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

        # 1) Try LLM structured scenes only (no template fallback)
        structured_scenes, llm_error, llm_model_used = _llm_generate_scenes()
        generation_path = "llm_structured"
        if scroll_mode:
            generation_path = "scroll_llm_structured"
        if llm_error:
            logger.warning(f"Video generation: initial LLM error: {llm_error}")

        scroll_panels_meta: list[dict] | None = None
        
        if not structured_scenes:
            if scroll_mode:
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
            
        if not scroll_mode:
            # 1.1) Ensure 12–18 scenes. If <12, request additional scenes once.
            if len(structured_scenes) < 12 and os.getenv("OPENROUTER_API_KEY"):
                try:
                    need = 12 - len(structured_scenes)
                    model_more = llm_model_used or os.getenv("OPENROUTER_VIDEO_MODEL") or os.getenv("OPENROUTER_CHAT_MODEL")
                    sys_more = "Return ONLY JSON with 'scenes' as earlier. Add more scenes continuing the lesson; avoid duplication."
                    user_more = f"Add {need} more scenes for topic: {prompt}. Each with scene_title, script, manim_code, duration."
                    video_max_tokens = int(os.getenv("OPENROUTER_VIDEO_MAX_TOKENS", "32000"))
                    txt_more = call_openrouter(model_more, user_more, sys_more, temperature=0.3, max_tokens=video_max_tokens)
                    if txt_more:
                        extra = _try_parse_llm_json(txt_more)
                        structured_scenes.extend(extra)
                except Exception:
                    pass
            # Cap to 18 scenes
            if len(structured_scenes) > 18:
                structured_scenes = structured_scenes[:18]
            # Ensure at least 12 scenes by lightly duplicating earliest scenes if still short
            while len(structured_scenes) < 12 and structured_scenes:
                base = structured_scenes[len(structured_scenes) % len(structured_scenes)].copy()
                base["scene_title"] = f"{base.get('scene_title','Scene')} (cont.)"
                structured_scenes.append(base)

        structured_scenes = _normalize_scene_titles(structured_scenes)

        # Optional: inject a random Objaverse model. Prefer true mesh -> wireframe; returns (code, injected)
        def _ensure_correct_3d_mode(code: str) -> str:
            """Ensure scenes are 2D unless 3D constructs are used; upgrade to ThreeDScene only when necessary."""
            try:
                import re as _re
                has_3d_class = bool(_re.search(r"class\s+\w+\s*\(\s*ThreeDScene\s*\)\s*:", code))
                has_2d_class = bool(_re.search(r"class\s+\w+\s*\(\s*Scene\s*\)\s*:", code))
                uses_3d_tokens = bool(_re.search(r"(ThreeDAxes\s*\(|ParametricSurface\s*\(|\bSurface\s*\(|\b(Sphere|Cube|Cone|Cylinder)\s*\(|set_camera_orientation\s*\(|begin_ambient_camera_rotation\s*\()", code))
                if has_3d_class and not uses_3d_tokens:
                    return _re.sub(r"(class\s+\w+\s*\(\s*)ThreeDScene(\s*\)\s*:)", r"\1Scene\2", code, count=1)
                if uses_3d_tokens and not has_3d_class and has_2d_class:
                    return _re.sub(r"(class\s+\w+\s*\(\s*)Scene(\s*\)\s*:)", r"\1ThreeDScene\2", code, count=1)
                return code
            except Exception:
                return code

        def _inject_side_paragraph(code: str, text: str) -> str:
            """Create a left or right side paragraph panel with wrapped Text lines.

            Uses a simple line wrap and places a semi-transparent Rectangle behind the text.
            """
            try:
                import re as _re
                new_code = code
                m = _re.search(r"def\s+construct\s*\(\s*self\s*\)\s*:\s*\n", new_code)
                if not m:
                    return code
                line_start = new_code.rfind("\n", 0, m.start()) + 1
                indent = new_code[line_start:m.start()]
                body_indent = indent + "    "
                # Wrap text to ~60 chars per line and keep 3-5 lines
                raw = (text or "").replace("`", " ").replace("\n", " ").strip()
                if len(raw) > 380:
                    raw = raw[:377] + "..."
                words = raw.split()
                lines = []
                cur = []
                for w in words:
                    cur.append(w)
                    if len(" ".join(cur)) >= 60:
                        lines.append(" ".join(cur))
                        cur = []
                if cur:
                    lines.append(" ".join(cur))
                lines = lines[:5] if lines else [raw]
                # Build using Python repr to avoid quoting issues (apostrophes, etc.)
                block = (
                    f"{body_indent}# Side paragraph panel injected\n"
                    f"{body_indent}try:\n"
                    f"{body_indent}    panel = Rectangle(width=5.2, height=3.4, color=GREY_B, fill_color=BLACK, fill_opacity=0.15)\n"
                    f"{body_indent}    para = VGroup(*[Text({lines[0]!r}, font_size=28)])\n"
                )
                for l in lines[1:]:
                    block += f"{body_indent}    para.add(Text({l!r}, font_size=28))\n"
                block += (
                    f"{body_indent}    para.arrange(DOWN, aligned_edge=LEFT, buff=0.2)\n"
                    f"{body_indent}    group = VGroup(panel, para)\n"
                    f"{body_indent}    group.scale(0.9).to_edge(LEFT).shift(DOWN*0.4)\n"
                    f"{body_indent}    try:\n"
                    f"{body_indent}        self.play(FadeIn(panel, shift=RIGHT), run_time=0.3)\n"
                    f"{body_indent}        self.play(FadeIn(para, shift=RIGHT), run_time=0.5)\n"
                    f"{body_indent}    except Exception:\n"
                    f"{body_indent}        self.add(group)\n"
                    f"{body_indent}except Exception:\n"
                    f"{body_indent}    pass\n"
                )
                new_code = new_code[:m.end()] + block + new_code[m.end():]
                return new_code
            except Exception:
                return code

        def _inject_diagram_suite(code: str, plan: list[str] | None = None) -> str:
            """Ensure a rich suite: table + bar + line + scatter; optional field; plus a small dynamic element."""
            try:
                import re as _re
                new_code = code
                m = _re.search(r"def\s+construct\s*\(\s*self\s*\)\s*:\s*\n", new_code)
                if not m:
                    return code
                line_start = new_code.rfind("\n", 0, m.start()) + 1
                indent = new_code[line_start:m.start()]
                body_indent = indent + "    "
                want = set((plan or []))
                block = (
                    f"{body_indent}# Diagram suite: table + bar + line + scatter (+ field)\n"
                    f"{body_indent}try:\n"
                    f"{body_indent}    data = [12, 7, 21, 15]\n"
                    f"{body_indent}    tbl = Table([[Text('A'),Text('B'),Text('C'),Text('D')],[Text('12'),Text('7'),Text('21'),Text('15')]], include_outer_lines=True).scale(0.7)\n"
                    f"{body_indent}    tbl.to_edge(RIGHT).shift(DOWN*0.8)\n"
                    f"{body_indent}    bars = BarChart(values=data, bar_names=['A','B','C','D']).scale(0.55)\n"
                    f"{body_indent}    bars.to_edge(DOWN).shift(RIGHT*2.8)\n"
                    f"{body_indent}    ax = Axes(x_range=[0,4,1], y_range=[0,25,5], x_length=5, y_length=3)\n"
                    f"{body_indent}    line = ax.plot(lambda x: 3*x+2, x_range=[0,4])\n"
                    f"{body_indent}    dots = VGroup(*[Dot(ax.coords_to_point(i, v)) for i,v in enumerate([12,7,21,15], start=0)])\n"
                    f"{body_indent}    ax_group = VGroup(ax, line, dots).scale(0.7).to_edge(DOWN).shift(LEFT*1.6)\n"
                    f"{body_indent}    self.play(Create(tbl), run_time=0.6)\n"
                    f"{body_indent}    self.play(FadeIn(bars), run_time=0.6)\n"
                    f"{body_indent}    self.play(Create(ax), run_time=0.4)\n"
                    f"{body_indent}    self.play(Create(line), FadeIn(dots), run_time=0.6)\n"
                    f"{body_indent}except Exception:\n"
                    f"{body_indent}    pass\n"
                    f"{body_indent}# Dynamic element with ValueTracker\n"
                    f"{body_indent}try:\n"
                    f"{body_indent}    k = ValueTracker(1.0)\n"
                    f"{body_indent}    graph = ax.plot(lambda x: k.get_value()*x**2, x_range=[0,4])\n"
                    f"{body_indent}    self.play(Create(graph), run_time=0.6)\n"
                    f"{body_indent}    self.play(k.animate.set_value(2.0), run_time=1.2)\n"
                    f"{body_indent}except Exception:\n"
                    f"{body_indent}    pass\n"
                    f"{body_indent}# Optional field visualization if requested\n"
                    f"{body_indent}try:\n"
                    f"{body_indent}    if 'slopefield' in {list(want)!r} or 'vectorfield' in {list(want)!r}:\n"
                    f"{body_indent}        try:\n"
                    f"{body_indent}            field = SlopeField(lambda p: np.array([p[1], -p[0], 0]), x_range=[-3,3,0.6], y_range=[-3,3,0.6]).scale(0.8)\n"
                    f"{body_indent}            self.play(FadeIn(field), run_time=0.6)\n"
                    f"{body_indent}        except Exception:\n"
                    f"{body_indent}            pass\n"
                    f"{body_indent}except Exception:\n"
                    f"{body_indent}    pass\n"
                )
                new_code = new_code[:m.end()] + block + new_code[m.end():]
                return new_code
            except Exception:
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
            """Inject a compact HUD at the top summarizing the scene narration.

            - Uses HUDText from the prelude (pinned, non-overlapping, subtle background).
            - Keeps text short to avoid clutter; appears once at scene start.
            """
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
            bullets = sentences[:4]
            
            lines = [
                "from manim import *",
                "",
                "class AutoScene(Scene):",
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
                "        # Layout: Vertical Stack",
                "        if items:",
                "            body = ContentColumn(*items, align='left', buff=0.4)",
                "            body.next_to(header, DOWN, buff=1.0)",  # Generous buffer
                "            self.play(FadeIn(header))",
                "            self.play(LaggedStart(*[FadeIn(m, shift=RIGHT) for m in body], lag_ratio=0.3))",
                "        else:",
                "            self.play(FadeIn(header))",
                "        ",
                "        self.wait(2)"
            ])
            return "\n".join(lines)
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
            
            return t.strip()

        def _fix_card_usage(code: str) -> str:
            """Normalize Card usage for Manim 0.19 compatibility:
            - Group Cards using Group(...) instead of VGroup(...)
            - Use FadeIn(...) instead of Create(...) for Card or Groups containing Cards
            """
            try:
                import re as _re
                s = code
                # Replace VGroup that contains Card -> Group
                s = _re.sub(r"VGroup\(\s*\*\s*\[(?=[^\]]*Card\()", "Group(*[", s)
                s = _re.sub(r"VGroup\((?=[^)]*Card\()", "Group(", s)
                # Replace Create(Card(...)) with FadeIn(Card(...))
                s = _re.sub(r"Create\(\s*Card\(", "FadeIn(Card(", s)
                # Also handle variables assigned to Group of Cards: replace Create(var) -> FadeIn(var)
                assigned = _re.findall(r"^(\s*)(\w+)\s*=\s*V?Group\(.*Card\(.*", s, flags=_re.MULTILINE)
                card_vars = set(v for _, v in assigned)
                for var in card_vars:
                    s = _re.sub(rf"Create\(\s*{var}\s*\)", f"FadeIn({var})", s)
                # Replace VGroup( ... var ... ) -> Group(...) when args include a previously assigned card group var
                for var in card_vars:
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

        def _ensure_3d_camera_motion(code: str) -> str:
            """If scene is ThreeDScene, inject optimized camera motion for faster rendering.

            Uses faster camera movements and shorter durations.
            """
            try:
                import re as _re
                # Only apply to ThreeDScene subclasses
                if not _re.search(r"class\s+\w+\s*\(\s*ThreeDScene\s*\)\s*:\s*", code):
                    return code
                m = _re.search(r"def\s+construct\s*\(\s*self\s*\)\s*:\s*\n", code)
                if not m:
                    return code
                line_start = code.rfind("\n", 0, m.start()) + 1
                indent = code[line_start:m.start()]
                body_indent = indent + "    "
                block = (
                    f"{body_indent}# Fast 3D camera motion for quick rendering\n"
                    f"{body_indent}try:\n"
                    f"{body_indent}    # Quick camera rotation for 3D visibility\n"
                    f"{body_indent}    self.begin_ambient_camera_rotation(rate=0.5)  # Faster rotation\n"
                    f"{body_indent}    self.wait(0.8)  # Shorter wait time\n"
                    f"{body_indent}    self.stop_ambient_camera_rotation()\n"
                    f"{body_indent}except Exception:\n"
                    f"{body_indent}    pass\n"
                )
                return code[:m.end()] + block + code[m.end():]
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
                    if any(ch in content for ch in ['\\', '{', '}', '^', '_', '$', '\\n']):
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
                # Pattern: Text/SafeText(...)
                pat = _re.compile(
                    r"\b(?P<fn>SafeText|Text)\s*\(\s*(?P<prefix>[fFrRuU]*)\s*(?P<quote>'''|\"\"\"|'|\")(?P<content>.*?)(?P=quote)\s*(?P<tail>[,\)])",
                    _re.S,
                )

                def _replace(m):
                    content = m.group("content") or ""
                    # Aggressive detection: Backslash, math operators, or explicit LaTeX
                    if any(x in content for x in ["\\", "^", "_", "{", "}", "=", "∑", "∫", "≠", "≈", "≤", "≥"]):
                         # If it looks like math, swap to SafeMathTex
                        prefix = m.group("prefix") or ""
                        if "r" not in prefix.lower():
                            prefix = prefix + "r"
                        safe_content = content.replace('"""', r'\"\"\"').replace("$", "") # Strip $ delimiters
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
            """Do not auto-convert titles; preserve author creativity; minimal spacing fixes only."""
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

                # For 2D scenes, require a layout helper (reduces overlap massively)
                if not uses_3d:
                    if not any(tok in s for tok in ("TwoColumnLayout(", "ContentColumn(", "ExplainerPanel(", "BulletedPanel(")):
                        issues.append("missing layout helper (TwoColumnLayout/ContentColumn/ExplainerPanel)")

                # Table misuse (causes Text('...') stringification)
                if _re.search(r"QuickTable\s*\([\s\S]*?\b(Text|SafeText|MathTex|Tex|SafeMathTex|SafeTex)\s*\(", s):
                    issues.append("QuickTable cells must be strings (not Text/Tex objects)")

                # LaTeX-in-Text misuse
                if _re.search(r"\b(Text|SafeText)\s*\(\s*[fFrRuU]*['\"][\s\S]*?\\[A-Za-z]{2,}", s):
                    issues.append("LaTeX commands are inside Text/SafeText (use SafeMathTex/SafeTex)")

                # Manual layout spam (common overlap culprit)
                if len(_re.findall(r"\.(?:move_to|shift)\s*\(", s)) >= 10:
                    issues.append("too many absolute positioning calls (move_to/shift spam)")

                # Ensure at least one meaningful (topic-specific) visual beyond plain shapes.
                advanced = (
                    "Axes(",
                    "NumberPlane(",
                    "FunctionGraph(",
                    "ParametricFunction(",
                    "WebSVG(",
                    "PiChart(",
                    "SlopeField(",
                    "VectorField2D(",
                    "ForceDiagram(",
                    "ProgramContainer(",
                    "QuickTable(",
                    "Safe3D",
                    "SafeParametricSurface(",
                    "Safe3DSurface(",
                )
                has_advanced = any(t in s for t in advanced)
                if not has_advanced:
                    # Allow purely-text scenes only if they are explicitly using high-density panels
                    if not any(t in s for t in ("ExplainerPanel(", "BulletedPanel(", "ProgramContainer(", "QuickTable(")):
                        issues.append("visuals too generic (missing topic-specific visual component)")

                return issues
            except Exception:
                return []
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
                # Prefer Deepgram Aura-2 Helena for English; fallback to gTTS
                provider = "deepgram" if (lang or "en").lower().startswith("en") else "gtts"
                voice_settings = {"provider": provider, "language": lang or "en", "deepgram_model": "aura-2-helena-en"}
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
                        # Try Deepgram first for English
                        if (lang or "en").lower().startswith("en"):
                            try:
                                import requests as _rq
                                _dg_key = os.getenv("DEEPGRAM_API_KEY", "").strip()
                                if _dg_key:
                                    _url = "https://api.deepgram.com/v1/speak?model=aura-2-helena-en"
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
                            if _deepgram_ok:
                                pass
                            else:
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
                        if os.getenv("OPENROUTER_API_KEY"):
                            synth_sys = (
                                "Return ONLY Python ManimCE code (no markdown). Exactly one class inheriting Scene or ThreeDScene with construct(self). "
                                "Prevent overlap via TitleBlock + TwoColumnLayout/ContentColumn (avoid move_to/shift spam). "
                                "Always use VGroup() for grouping, never Group(). "
                                "COMPONENT EXACT SIGNATURES:\n"
                                "- TitleBlock(text, subtitle=None) - scene header\n"
                                "- TwoColumnLayout(left_mobj=None, right_mobj=None, buff=1.0) - access .left and .right properties\n"
                                "- ContentColumn(*items, align='center', max_width=7.5, buff=0.5) - vertical list\n"
                                "- QuickTable(headers=['Col1'], rows=[['a'], ['b']]) - ALWAYS use plain strings for cells\n"
                                "- ProgramContainer(title='Title', code='x=1') - code display\n"
                                "- PiChart(data={'Label': value}, colors=[RED, BLUE]) - pie chart\n"
                                "- SlopeField(lambda x, y: ..., x_range=[-3,3], y_range=[-3,3], step_size=0.5)\n"
                                "LaTeX ONLY in SafeMathTex/SafeTex with raw strings r\"...\" (never in Text). "
                                "LAYOUT RULE: Before adding new major content, use FadeOut() on previous content to avoid overlap. "
                                "Include at least two meaningful, topic-specific visuals. "
                                "NEVER import or use manim_physics or manim_slides. "
                                "TARGET DURATION: The code MUST be paced to match the provided audio duration (approx 2s per sentence)."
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
                        if q_issues and os.getenv("OPENROUTER_API_KEY"):
                            try:
                                rewrite_model = (
                                    llm_model_used
                                    or os.getenv("OPENROUTER_VIDEO_MODEL")
                                    or os.getenv("OPENROUTER_CHAT_MODEL")
                                    or DEFAULT_VIDEO_MODEL
                                )
                                rewrite_sys = (
                                    "Return ONLY Python ManimCE code (no markdown). "
                                    "Exactly one class inheriting Scene or ThreeDScene with construct(self). "
                                    "Fix the listed issues. Prevent overlap by using TitleBlock + TwoColumnLayout/ContentColumn. "
                                    "Always use VGroup() for grouping, never Group(). Never pass label= parameter to Mobjects. "
                                    "COMPONENT EXACT SIGNATURES: "
                                    "TitleBlock(text, subtitle=None); "
                                    "TwoColumnLayout(left_mobj=None, right_mobj=None) - use .left/.right properties; "
                                    "QuickTable(headers=['Col'], rows=[['a']]) - PLAIN STRINGS ONLY; "
                                    "ProgramContainer(title='', code=''); "
                                    "PiChart(data={'Label': value}, colors=[RED, BLUE]). "
                                    "LaTeX ONLY in SafeMathTex/SafeTex with raw strings r\"...\". "
                                    "Before adding new content, use FadeOut() on previous content. "
                                    "NEVER import manim_physics. No placeholders. "
                                    "TARGET DURATION: Match pacing to the provided audio duration."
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
                        
                        # Strongly discourage fallbacks/template-like code
                        if "FallbackScene" in candidate or "Educational Content" in candidate:
                            # attempt a minimal self-repair request to model
                            if os.getenv("OPENROUTER_API_KEY"):
                                fix_sys = (
                                    "Return ONLY Python ManimCE code (no markdown). "
                                    "Rewrite this scene to be topic-specific and polished. "
                                    "COMPONENT EXACT SIGNATURES: "
                                    "TitleBlock(text, subtitle=None); "
                                    "TwoColumnLayout(left_mobj=None, right_mobj=None) - use .left/.right properties; "
                                    "QuickTable(headers=['Col'], rows=[['a']]) - PLAIN STRINGS ONLY; "
                                    "ProgramContainer(title='', code=''); "
                                    "PiChart(data={'Label': value}, colors=[RED, BLUE]). "
                                    "LaTeX ONLY in SafeMathTex/SafeTex with raw strings r\"...\". "
                                    "Before adding new content, use FadeOut() on previous content. "
                                    "Use VGroup() not Group(). NEVER import manim_physics. No placeholders. "
                                    "TARGET DURATION: Match pacing to the provided audio duration."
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
                                cleaned = _expand_create_on_containers(cleaned)
                                cleaned = _expand_vgroup_args_for_groups(cleaned)
                                cleaned = _ensure_3d_camera_motion(cleaned)
                                cleaned = _optimize_3d_rendering(cleaned)  # Optimize 3D for speed
                                cleaned = _fix_camera_animation_api(cleaned)
                                # Do not inject HUD narration overlay; let scenes be uncluttered
                                cleaned = _fix_layout_overlaps(_fix_kodisc_imports(cleaned))
                                cleaned = _enforce_typography(cleaned)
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
                                    cleaned = _expand_create_on_containers(cleaned)
                                    cleaned = _expand_vgroup_args_for_groups(cleaned)
                                    cleaned = _ensure_3d_camera_motion(cleaned)
                                    cleaned = _optimize_3d_rendering(cleaned)  # Optimize 3D for speed
                                    cleaned = _fix_camera_animation_api(cleaned)
                                    # Do not inject HUD narration overlay; let scenes be uncluttered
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
                                            cleaned = _expand_create_on_containers(cleaned)
                                            cleaned = _expand_vgroup_args_for_groups(cleaned)
                                            cleaned = _ensure_3d_camera_motion(cleaned)
                                            cleaned = _optimize_3d_rendering(cleaned)
                                            cleaned = _fix_camera_animation_api(cleaned)
                                            # Do not inject HUD narration overlay; let scenes be uncluttered
                                            cleaned = _fix_layout_overlaps(_fix_kodisc_imports(cleaned))
                                            cleaned = _enforce_typography(cleaned)
                                            code = cleaned
                                    if not used_simplified:
                                        # Provide developer-visible errors if strict
                                        if os.getenv("STRICT_VALIDATION") in ("1","true","yes","on"):
                                            logger.error(f"Scene {idx} validation failed: {basic_errs or []} | {errs2 or []}")
                                            continue
                                        # Fallback minimal scene w/ error watermark
                                        err_line = ("; ".join((basic_errs or [])[:1]) or "invalid scene")[:120]
                                        # Sanitize error message to prevent syntax errors in fallback code
                                        safe_msg = err_line.replace('\\', '\\\\').replace('"', '\\"').replace("'", "\\'").replace('\n', ' ').replace('\r', ' ')
                                        safe_msg = f"Scene {idx}: {safe_msg}"
                                        code = (
                                            "from manim import *\n\n"
                                            "class SafeScene(Scene):\n"
                                            "    def construct(self):\n"
                                            f'        self.add(Text("{safe_msg}", font_size=30))\n'
                                            "        self.wait(1)\n"
                                        )
                        except Exception as final_err:
                            # last resort: tiny placeholder
                            logger.error(f"[video] Scene {idx} exception during code processing: {final_err}")
                            import traceback
                            logger.debug(f"[video] Scene {idx} traceback: {traceback.format_exc()}")
                            code = (
                                "from manim import *\n\n"
                                "class SafeScene(Scene):\n"
                                "    def construct(self):\n"
                                f'        self.add(Text("Scene {idx}", font_size=36))\n'
                                "        self.wait(1)\n"
                            )
            except Exception:
                code = None
            if not code:
                # As a last resort, synthesize a minimal but meaningful scene (title + paragraph + optional MathTex)
                try:
                    code = _build_scene_code_simple(sc.get("scene_title") or f"Scene {idx}", sc.get("script") or "")
                    logger.debug(f"[video] Scene {idx} using synthesized simple code")
                except Exception:
                    # If even synthesis fails, drop the scene
                    logger.warning(f"[video] Scene {idx} dropped due to invalid code")
                    continue
            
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
            # Ensure imports exist so injections do not fail silently and add visual polish + side text
            try:
                has_manim = ("from manim" in code) or ("import manim" in code)
                if not has_manim:
                    prelude = (
                        "from manim import *\n"
                        "try:\n"
                        "    from manim_kodisc.web_svg import WebSVG\n"
                        "    from manim_kodisc.rotating_function import RotatingFunction\n"
                        "    from manim_kodisc.pi_chart import PiChart\n"
                        "    from manim_kodisc.particle_simulation import ParticleSimulation\n"
                        "    from manim_kodisc.slope_field import SlopeField\n"
                        "except Exception:\n"
                        "    pass\n"
                        "# Ensure WebSVG fallback exists at top-level too\n"
                        "try:\n"
                        "    from manim_kodisc import WebSVG as _WS_TOP\n"
                        "    WebSVG = _WS_TOP\n"
                        "except Exception:\n"
                        "    pass\n"
                        "# Provide SlopeField symbol at top level regardless of module path\n"
                        "try:\n"
                        "    from manim_kodisc import SlopeField as _SF_TOP\n"
                        "    SlopeField = _SF_TOP\n"
                        "except Exception:\n"
                        "    try:\n"
                        "        from manim_kodisc.slope_field import SlopeField as _SF_SUB\n"
                        "        SlopeField = _SF_SUB\n"
                        "    except Exception:\n"
                        "        pass\n"
                    )
                    code = prelude + "\n" + code
                # Promote to ThreeDScene if needed and inject camera setup for 3D topics
                try:
                    code = _ensure_correct_3d_mode(code)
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
            # Force non-white backgrounds for all Manim renders (prefer black)
            # Ignore theme mapping; never allow white backgrounds
            app_theme = (data.get("app_theme") or "").strip().lower()
            bg_color = (data.get("background_color") or "").strip() or None
            # Normalize any explicit white values to black
            def _is_white(c: str | None) -> bool:
                try:
                    if not c:
                        return False
                    s = c.strip().lower()
                    return s in {"#fff", "#ffffff", "white", "rgb(255,255,255)", "rgba(255,255,255,1)"}
                except Exception:
                    return False
            if not bg_color or _is_white(bg_color):
                bg_color = "#000000"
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
            
            # Retry mechanism for failed renders
            max_retries = 2
            path = None
            render_error_details = None
            
            for retry_attempt in range(max_retries + 1):
                if retry_attempt > 0:
                    logger.info(f"[video] Scene {idx} retry attempt {retry_attempt}/{max_retries}")
                    if render_error_details:
                        logger.info(f"[video] Scene {idx} previous error: {render_error_details[:200]}")
                    
                    # For retries, try to generate a simpler, more robust version of the scene
                    if retry_attempt == 1:
                        # First retry: use safe simple fallback to avoid syntax issues
                        logger.debug(f"[video] Scene {idx} retry 1: using safe simple fallback scene")
                        simple_code = _build_scene_code_simple(sc.get("scene_title") or f"Scene {idx}", sc.get("script") or "")
                        path = renderer.render_scene(simple_code, f"scene_{idx}_retry{retry_attempt}", language=lang, background=bg_cfg)
                        render_error_details = renderer.last_error if hasattr(renderer, 'last_error') else None
                    elif retry_attempt == 2:
                        # Second retry: use the most basic fallback scene
                        logger.debug(f"[video] Scene {idx} retry 2: using basic fallback scene")
                        fallback_code = _build_scene_code_simple(sc.get("scene_title") or f"Scene {idx}", sc.get("script") or "")
                        path = renderer.render_scene(fallback_code, f"scene_{idx}_retry{retry_attempt}", language=lang, background=bg_cfg)
                        render_error_details = renderer.last_error if hasattr(renderer, 'last_error') else None
                else:
                    # First attempt: use the original code
                    logger.debug(f"[video] Scene {idx} first attempt with original code")
                    path = renderer.render_scene(code, f"scene_{idx}", language=lang, background=bg_cfg)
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
                    if retry_attempt > 0:
                        logger.info(f"[video] Scene {idx} render SUCCESS on retry {retry_attempt}: {path}")
                    else:
                        logger.debug(f"[video] Scene {idx} render OK: {path}")
                    break
                else:
                    if retry_attempt < max_retries:
                        logger.warning(f"[video] Scene {idx} render failed on attempt {retry_attempt + 1}, retrying...")
                        # Log the last error from renderer if available
                        if render_error_details:
                            logger.warning(f"[video] Scene {idx} render error details: {render_error_details[:500]}")
                    else:
                        logger.error(f"[video] Scene {idx} render FAILED after {max_retries + 1} attempts")
                        if render_error_details:
                            logger.error(f"[video] Scene {idx} final error: {render_error_details}")
                        # Track the failure reason
                        scene_errors.setdefault(idx, [])
                        if render_error_details:
                            scene_errors[idx].append(f"Render error: {render_error_details}")
                        else:
                            scene_errors[idx].append("Unknown render failure - no error details captured")
            
            # If all retries failed, create placeholder
            if not path:
                try:
                    # Generate a 2s placeholder with on-frame text so users don't see a blank
                    from pathlib import Path as _P
                    out_dir = _P("/tmp/video_output")
                    out_dir.mkdir(exist_ok=True)
                    placeholder = out_dir / f"placeholder_scene_{idx}.mp4"
                    import subprocess as _sp
                    label = f"Scene {idx} (render failed)"
                    draw = (
                        "drawtext=fontfile=/System/Library/Fonts/Supplemental/Arial Unicode.ttf:"
                        f"text='{label}':fontcolor=white:fontsize=48:box=1:boxcolor=black@0.5:boxborderw=12:"
                        "x=(w-text_w)/2:y=(h-text_h)/2"
                    )
                    cmd = [
                        "ffmpeg", "-y",
                        "-f", "lavfi", "-i", "color=c=black:s=1280x720:r=30",
                        "-t", "2.0",
                        "-vf", draw,
                        str(placeholder)
                    ]
                    _sp.run(cmd, capture_output=True, text=True, timeout=60)
                    if placeholder.exists():
                        rendered_paths.append(str(placeholder))
                        rendered_info.append((idx, str(placeholder)))
                        logger.debug(f"[video] Placeholder created for scene {idx}: {placeholder}")
                except Exception:
                    try:
                        # Fallback to plain black if drawtext isn't available
                        import subprocess as _sp
                        _sp.run([
                            "ffmpeg","-y","-f","lavfi","-i","color=c=black:s=1280x720:r=30","-t","2.0", str(placeholder)
                        ], capture_output=True, text=True, timeout=60)
                        if placeholder.exists():
                            rendered_paths.append(str(placeholder))
                            rendered_info.append((idx, str(placeholder)))
                    except Exception:
                        pass

        # Ensure we have some video outputs (real or placeholders) to proceed
        if not rendered_paths:
            return create_error_response("No scenes could be produced (renderer unavailable).", 502)
        
        # Verify scene completeness and order - CRITICAL for proper sequencing
        expected_scenes = set(range(1, len(structured_scenes) + 1))
        rendered_scenes = set(idx for idx, _ in rendered_info)
        missing_scenes = expected_scenes - rendered_scenes
        
        if missing_scenes:
            logger.warning(f"[video] Missing scenes detected: {sorted(missing_scenes)}")
            # Create minimal placeholders for missing scenes to maintain order
            for missing_idx in sorted(missing_scenes):
                try:
                    from pathlib import Path as _P
                    out_dir = _P("/tmp/video_output")
                    placeholder = out_dir / f"missing_scene_{missing_idx}.mp4"
                    import subprocess as _sp
                    label = f"Scene {missing_idx} (missing)"
                    draw = (
                        "drawtext=fontfile=/System/Library/Fonts/Supplemental/Arial Unicode.ttf:"
                        f"text='{label}':fontcolor=white:fontsize=36:box=1:boxcolor=red@0.7:boxborderw=8:"
                        "x=(w-text_w)/2:y=(h-text_h)/2"
                    )
                    cmd = [
                        "ffmpeg", "-y",
                        "-f", "lavfi", "-i", "color=c=black:s=960x540:r=24",
                        "-t", "2.0",
                        "-vf", draw,
                        str(placeholder)
                    ]
                    _sp.run(cmd, capture_output=True, text=True, timeout=30)
                    if placeholder.exists():
                        rendered_info.append((missing_idx, str(placeholder)))
                        logger.debug(f"[video] Created placeholder for missing scene {missing_idx}")
                except Exception:
                    pass
        
        # CRITICAL: Sort rendered_info by scene index to ensure proper ordering
        rendered_info.sort(key=lambda x: x[0])
        logger.info(f"[video] Final scene order: {[idx for idx, _ in rendered_info]}")
        
        # Skip initial concatenation - will be done after audio muxing
        final_video_path = None

        # TTS: audio-first pipeline with precise timing; ensure narration completes before switching scenes
        audio_url = audio_url  # may have been set above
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
                        voice_settings = {"provider": "gtts", "language": lang or "en"}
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

            # Mux per-scene, adjusting/padding video so audio always completes before switching scenes
            # rendered_info is already sorted by scene index above
            audio_map = {i: p for (i, p) in audio_info}
            muxed_scene_paths: list[str] = []
            
            logger.info(f"[video] Scene muxing order: {[idx for idx, _ in rendered_info]}")
            
            for (scene_idx, vid) in rendered_info:
                aud = audio_map.get(scene_idx)
                # If no audio exists for this scene, synthesize a short silence to avoid a muted segment
                if not aud:
                    try:
                        vdur = renderer.get_media_duration(vid) or 0.0
                        # Default 2s silence if duration unknown
                        sil = _safe_silence(max(2.0, vdur))
                        if sil:
                            aud = sil
                    except Exception:
                        aud = None
                
                if aud:
                    # SIMPLIFIED: Just mux audio and video together, no duration adjustment
                    # The user wants scenes to display their natural length with voiceover
                    adjusted_video = vid
                    
                    logger.debug(f"[video] Muxing scene {scene_idx}: video={adjusted_video}, audio={aud}")
                    
                    # Send muxing progress (in-memory)
                    try:
                        from .video_progress import progress_set_muxing  # type: ignore
                        if session_id:
                            progress_set_muxing(session_id, scene_idx)
                    except Exception:
                        pass
                    
                    muxed = renderer.mux_audio(adjusted_video, aud, f"scene_{scene_idx}_muxed_{uuid.uuid4().hex[:6]}.mp4")
                    if muxed:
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
            # Expose the first scene audio for preview
            if per_scene_audio_files:
                first_audio_name = Path(per_scene_audio_files[0]).name
                audio_url = f"/api/tts/file/{first_audio_name}"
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
                    # Clean message: just acknowledge video completion
                    message_content = f"✅ Video created: {response.get('title', 'Educational Video')}"
                    supabase_service.add_chat_message(session_id, sess.get("user_id"), "assistant", message_content, chat_message)
            except Exception:
                pass

        return create_success_response(response, "Video generated successfully")

    if flashcard_mode:
        # Try LLM JSON output for flashcards
        cards: list[dict] = []
        try:
            if os.getenv("OPENROUTER_API_KEY"):
                model = os.getenv("OPENROUTER_FLASHCARD_MODEL") or os.getenv("OPENROUTER_CHAT_MODEL") or DEFAULT_FLASHCARD_MODEL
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
        import re as _re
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
            if os.getenv("OPENROUTER_API_KEY"):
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
            if os.getenv("OPENROUTER_API_KEY") and id_sources:
                model = os.getenv("OPENROUTER_CHAT_MODEL") or DEFAULT_CHAT_MODEL
                
                # Build context from top sources
                source_context = "\n\n".join([
                    f"[{s['id']}] {s.get('title', '')}\n{s.get('summary_llm') or s.get('summary', '')}"
                    for s in id_sources[:8]
                ])
                
                synthesis_system = """You are a helpful assistant that synthesizes web search results into natural, conversational responses.

RULES:
- Write in a natural, conversational tone as if explaining to a friend
- Use inline citations like [1], [2] when referencing specific information from sources
- Start with a brief overview, then provide details
- Include key facts, statistics, and insights from the sources
- Keep the response concise but comprehensive (2-4 paragraphs)
- Don't just list facts - create flowing prose that answers the query
- If sources mention recent dates or updates, include them"""

                synthesis_user = f"""Query: {prompt}

Search Results:
{source_context}

Write a natural, conversational response that answers the query using the search results. Include inline citations [1], [2], etc."""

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

        response = {
            "type": "web_search",
            "query": prompt,
            "answer": answer_text,  # Natural prose answer
            "digest": structured["digest"],
            "clusters": structured["clusters"],
            "sources": structured["sources"],
            "images": images,
            "videos": videos,
            "last_updated": datetime.utcnow().isoformat() + "Z",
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
            if not os.getenv("OPENROUTER_API_KEY"):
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
                    progress_reset(session_id, "Creating course outline...")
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
- Ensure all JSON keys and string values are properly quoted with double quotes"""
            
            user_course = f"""Topic: {prompt}
Language: {lang}
Target Audience: {depth_level}
Create a complete mini-course with modules, notes, quizzes, exam, and certificate."""
            
            video_max_tokens = int(os.getenv("OPENROUTER_VIDEO_MAX_TOKENS", "32000"))
            
            # Call LLM with real-time progress updates
            _stage_start(2, "Generating Modules")
            txt = call_openrouter(
                model,
                user_course,
                system_course,
                temperature=0.3,
                max_tokens=video_max_tokens
            )
            _stage_done(2)
            
            course_data = None
            if txt:
                _stage_start(3, "Writing Notes")
                try:
                    cleaned = txt.strip()
                    # Remove markdown code fences
                    if cleaned.startswith("```"):
                        # Find the first newline after ```
                        first_nl = cleaned.find("\n")
                        if first_nl > 0:
                            cleaned = cleaned[first_nl + 1:]
                        # Remove trailing ```
                        if cleaned.endswith("```"):
                            cleaned = cleaned[:-3]
                        cleaned = cleaned.strip()
                    
                    # Try to extract JSON from response
                    # Look for JSON object boundaries
                    start_idx = cleaned.find("{")
                    end_idx = cleaned.rfind("}")
                    if start_idx >= 0 and end_idx > start_idx:
                        cleaned = cleaned[start_idx:end_idx + 1]
                    
                    # Fix common JSON issues
                    import re
                    
                    # Remove // comments (common in LLM output)
                    cleaned = re.sub(r'//[^\n]*', '', cleaned)
                    
                    # Fix unescaped quotes and control characters inside JSON strings
                    # This is crucial for handling LLM "thinking" text with unescaped quotes
                    # e.g., `"explanation": "Wait,"no": this breaks JSON"`
                    def sanitize_json_strings(json_text: str) -> str:
                        """
                        State-machine based JSON string sanitizer.
                        Finds string values and escapes any unescaped quotes within them.
                        """
                        result = []
                        i = 0
                        n = len(json_text)
                        
                        while i < n:
                            ch = json_text[i]
                            
                            # Check if we're entering a JSON string
                            if ch == '"':
                                result.append(ch)
                                i += 1
                                
                                # Now we're inside a string - collect until proper end quote
                                string_content = []
                                while i < n:
                                    c = json_text[i]
                                    
                                    if c == '\\' and i + 1 < n:
                                        # Escaped character - keep as-is but validate
                                        next_c = json_text[i + 1]
                                        if next_c in '"\\bfnrtu/':
                                            # Valid escape sequence
                                            string_content.append(c)
                                            string_content.append(next_c)
                                            i += 2
                                        else:
                                            # LaTeX or other backslash - escape it
                                            string_content.append('\\\\')
                                            i += 1
                                        continue
                                    
                                    if c == '"':
                                        # Potential end of string - check what follows
                                        # Look ahead to see if this is really the end
                                        rest = json_text[i+1:i+50].lstrip()
                                        
                                        # Valid JSON after string end: , } ] or :
                                        # Also handle end of input
                                        if not rest or rest[0] in ',}]:':
                                            # This is the real end of the string
                                            result.append(''.join(string_content))
                                            result.append('"')
                                            i += 1
                                            break
                                        else:
                                            # This quote is inside the string - escape it
                                            string_content.append('\\"')
                                            i += 1
                                            continue
                                    
                                    if c in '\n\r\t':
                                        # Escape control characters
                                        if c == '\n':
                                            string_content.append('\\n')
                                        elif c == '\r':
                                            string_content.append('\\r')
                                        elif c == '\t':
                                            string_content.append('\\t')
                                        i += 1
                                        continue
                                    
                                    string_content.append(c)
                                    i += 1
                                else:
                                    # Reached end of input while in string - close it
                                    result.append(''.join(string_content))
                            else:
                                result.append(ch)
                                i += 1
                        
                        return ''.join(result)
                    
                    # Apply the sanitizer
                    cleaned = sanitize_json_strings(cleaned)
                    
                    # Remove trailing commas before closing brackets/braces (common LLM error)
                    # This is one of the most common JSON errors from LLMs
                    cleaned = re.sub(r',\s*(\]|\})', r'\1', cleaned)
                    
                    # Fix single quotes to double quotes ONLY for keys (safer than full replacement)
                    # Match pattern: 'key': value -> "key": value
                    cleaned = re.sub(r"'([a-zA-Z_][a-zA-Z0-9_]*)'\s*:", r'"\1":', cleaned)
                    
                    # Fix unquoted keys: key: value -> "key": value
                    # This regex is more conservative to avoid breaking valid JSON
                    cleaned = re.sub(r'(\{|,)\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*:', r'\1"\2":', cleaned)
                    
                    # Try to repair truncated JSON by balancing braces/brackets
                    # Count opening and closing braces/brackets
                    open_braces = cleaned.count('{')
                    close_braces = cleaned.count('}')
                    open_brackets = cleaned.count('[')
                    close_brackets = cleaned.count(']')
                    
                    # If we have more opening than closing, try to close them
                    if open_braces > close_braces or open_brackets > close_brackets:
                        logger.warning(f"Detected unbalanced JSON: {{ {open_braces}/{close_braces}, [ {open_brackets}/{close_brackets}")
                        
                        # Remove any incomplete trailing content (likely a partial key or value)
                        # Look for patterns like: "key": "value or "key":
                        cleaned = re.sub(r',\s*"[^"]*$', '', cleaned)  # Remove incomplete trailing key with comma
                        cleaned = re.sub(r'\{\s*"[^"]*$', '{', cleaned)  # Remove incomplete key at object start
                        cleaned = re.sub(r':\s*"[^"]*$', '', cleaned)  # Remove incomplete value
                        cleaned = re.sub(r':\s*\d+\.?\d*$', '', cleaned)  # Remove incomplete number
                        
                        # Recalculate after cleanup
                        open_braces = cleaned.count('{')
                        close_braces = cleaned.count('}')
                        open_brackets = cleaned.count('[')
                        close_brackets = cleaned.count(']')
                        
                        # Add missing closing brackets/braces
                        for _ in range(open_brackets - close_brackets):
                            cleaned += ']'
                        for _ in range(open_braces - close_braces):
                            cleaned += '}'
                        
                        logger.info("Attempted to repair truncated JSON")
                    
                    course_data = json.loads(cleaned)
                    _stage_done(3)
                    _stage_done(4)  # Quizzes are in the same response
                    _stage_done(5)  # Exam is in the same response
                    _stage_done(6)  # Certificate is in the same response
                except json.JSONDecodeError as e:
                    logger.error(f"Failed to parse course JSON: {e}")
                    # Show context around the error position
                    error_pos = e.pos if hasattr(e, 'pos') else 0
                    context_start = max(0, error_pos - 100)
                    context_end = min(len(cleaned), error_pos + 100)
                    logger.debug(f"JSON error at position {error_pos}, context: ...{cleaned[context_start:context_end]}...")
                    logger.debug(f"Cleaned text (first 1000 chars): {cleaned[:1000]}")
                    logger.debug(f"Cleaned text (last 500 chars): {cleaned[-500:]}")
                    logger.debug(f"Total length of cleaned JSON: {len(cleaned)} chars")
                    
                    # Try to extract partial data using regex
                    try:
                        import re
                        title_match = re.search(r'"course_title"\s*:\s*"([^"]+)"', cleaned)
                        desc_match = re.search(r'"course_description"\s*:\s*"([^"]+)"', cleaned)
                        
                        course_data = {
                            "course_title": title_match.group(1) if title_match else f"Course: {prompt[:60]}",
                            "course_description": desc_match.group(1) if desc_match else f"A comprehensive course on {prompt}",
                            "estimated_hours": 5,
                            "modules": [],
                            "final_exam": {
                                "title": "Final Exam",
                                "questions": [],
                                "passing_score_percentage": 70
                            },
                            "certificate_template": {
                                "title": "Certificate of Completion",
                                "text": f"This certifies that [STUDENT_NAME] has successfully completed the course: {prompt}",
                                "date_format": "Month Day, Year"
                            }
                        }
                        logger.warning("Using fallback course structure due to JSON parse error")
                    except Exception as fallback_error:
                        logger.error(f"Fallback extraction also failed: {fallback_error}")
                        course_data = None
            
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
            if os.getenv("OPENROUTER_API_KEY"):
                model = os.getenv("OPENROUTER_EXAM_MODEL") or os.getenv("OPENROUTER_CHAT_MODEL") or DEFAULT_EXAM_MODEL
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

    if os.getenv("OPENROUTER_API_KEY"):
        # Model selection: default to chat model, but in Think Mode prefer the think model.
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
            vision_model = os.getenv("OPENROUTER_VISION_MODEL") or DEFAULT_VISION_MODEL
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
- Cite sources using [1], [2], etc. when directly using information from search results
- Answer naturally as in a conversation - don't just list facts
- If search results don't contain relevant information, answer from your knowledge but mention this
- Be concise but comprehensive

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
        if 'auto_search_sources' in dir() and auto_search_sources:
            result["sources"] = auto_search_sources
    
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





























