"""
Kodisc Library - Static definition of Manim helpers and Safe* wrappers.
Previously injected as a massive string in kodisc_renderer.py.
"""
import os
import sys
import logging
import inspect
import numpy as np
import warnings

# --- VENDOR PATH INJECTION ---
# Ensure vendor libraries are importable
_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
_VENDORS_DIR = os.path.join(_PROJECT_ROOT, "archive", "vendors")

_VENDOR_PATHS = [
    os.path.join(_VENDORS_DIR, "manim-Astronomy-main"),
    os.path.join(_VENDORS_DIR, "manim-kodisc-master", "src"),
    os.path.join(_VENDORS_DIR, "animations-main"),
]

for _path in reversed(_VENDOR_PATHS):
    if os.path.exists(_path):
        try:
            if _path in sys.path:
                sys.path.remove(_path)
        except Exception:
            pass
        sys.path.insert(0, _path)


# Import Manim
from manim import *
from manim import config as _cfg
try:
    from manim.utils.color import Color as _Color
except ImportError:
    _Color = None

# Ensure missing color constants exist (e.g., BROWN on some installs)
try:
    BROWN
except NameError:
    BROWN = "#A0522D"

# --- DEFENSIVE COLOR CONSTANTS ---
# LLMs often hallucinate color names that don't exist in Manim.
# Define all commonly hallucinated colors to prevent NameError crashes.
# These use hex strings which Manim accepts as color values.

# Manim-style _B, _C, _D, _E suffixes (brightness variants)
try: ORANGE_B
except NameError: ORANGE_B = "#FF8C00"  # Dark orange
try: ORANGE_C
except NameError: ORANGE_C = "#FFA500"  # Standard orange
try: ORANGE_D
except NameError: ORANGE_D = "#FF7F00"
try: ORANGE_E
except NameError: ORANGE_E = "#CC5500"

try: YELLOW_B
except NameError: YELLOW_B = "#FFD700"  # Gold
try: YELLOW_C
except NameError: YELLOW_C = "#FFFF00"
try: YELLOW_D
except NameError: YELLOW_D = "#DAA520"  # Goldenrod
try: YELLOW_E
except NameError: YELLOW_E = "#B8860B"  # Dark goldenrod

try: BLUE_B
except NameError: BLUE_B = "#4169E1"  # Royal blue
try: BLUE_C
except NameError: BLUE_C = "#1E90FF"  # Dodger blue
try: BLUE_D
except NameError: BLUE_D = "#0000CD"  # Medium blue
try: BLUE_E
except NameError: BLUE_E = "#00008B"  # Dark blue

try: GREEN_B
except NameError: GREEN_B = "#32CD32"  # Lime green
try: GREEN_C
except NameError: GREEN_C = "#228B22"  # Forest green
try: GREEN_D
except NameError: GREEN_D = "#006400"  # Dark green
try: GREEN_E
except NameError: GREEN_E = "#004D00"

try: RED_B
except NameError: RED_B = "#DC143C"  # Crimson
try: RED_C
except NameError: RED_C = "#B22222"  # Firebrick
try: RED_D
except NameError: RED_D = "#8B0000"  # Dark red
try: RED_E
except NameError: RED_E = "#660000"

try: PURPLE_B
except NameError: PURPLE_B = "#9932CC"  # Dark orchid
try: PURPLE_C
except NameError: PURPLE_C = "#800080"  # Purple
try: PURPLE_D
except NameError: PURPLE_D = "#4B0082"  # Indigo
try: PURPLE_E
except NameError: PURPLE_E = "#301934"  # Deep purple

try: PINK_B
except NameError: PINK_B = "#FF69B4"  # Hot pink
try: PINK_C
except NameError: PINK_C = "#FF1493"  # Deep pink
try: PINK_D
except NameError: PINK_D = "#C71585"  # Medium violet red

try: TEAL_B
except NameError: TEAL_B = "#20B2AA"  # Light sea green
try: TEAL_C
except NameError: TEAL_C = "#008B8B"  # Dark cyan
try: TEAL_D
except NameError: TEAL_D = "#006666"
try: TEAL_E
except NameError: TEAL_E = "#004D4D"

try: GREY_B
except NameError: GREY_B = "#A9A9A9"  # Dark gray
try: GREY_C
except NameError: GREY_C = "#808080"  # Gray
try: GREY_D
except NameError: GREY_D = "#696969"  # Dim gray
try: GREY_E
except NameError: GREY_E = "#404040"

try: GRAY_B
except NameError: GRAY_B = GREY_B
try: GRAY_C
except NameError: GRAY_C = GREY_C
try: GRAY_D
except NameError: GRAY_D = GREY_D
try: GRAY_E
except NameError: GRAY_E = GREY_E

# Light/Dark variants commonly hallucinated
try: LIGHT_BLUE
except NameError: LIGHT_BLUE = "#ADD8E6"
try: DARK_BLUE
except NameError: DARK_BLUE = "#00008B"
try: LIGHT_GREEN
except NameError: LIGHT_GREEN = "#90EE90"
try: DARK_GREEN
except NameError: DARK_GREEN = "#006400"
try: LIGHT_RED
except NameError: LIGHT_RED = "#FF6B6B"
try: DARK_RED
except NameError: DARK_RED = "#8B0000"
try: LIGHT_BROWN
except NameError: LIGHT_BROWN = "#D2B48C"  # Tan
try: DARK_BROWN
except NameError: DARK_BROWN = "#654321"
try: LIGHT_GRAY
except NameError: LIGHT_GRAY = "#D3D3D3"
try: DARK_GRAY
except NameError: DARK_GRAY = "#404040"
try: LIGHT_GREY
except NameError: LIGHT_GREY = "#D3D3D3"
try: DARK_GREY
except NameError: DARK_GREY = "#404040"
try: LIGHT_PURPLE
except NameError: LIGHT_PURPLE = "#DDA0DD"  # Plum
try: DARK_PURPLE
except NameError: DARK_PURPLE = "#301934"
try: LIGHT_ORANGE
except NameError: LIGHT_ORANGE = "#FFA07A"  # Light salmon
try: DARK_ORANGE
except NameError: DARK_ORANGE = "#FF8C00"
try: LIGHT_YELLOW
except NameError: LIGHT_YELLOW = "#FFFACD"  # Lemon chiffon
try: DARK_YELLOW
except NameError: DARK_YELLOW = "#BDB76B"  # Dark khaki
try: LIGHT_PINK
except NameError: LIGHT_PINK = "#FFB6C1"
try: DARK_PINK
except NameError: DARK_PINK = "#C71585"

# Additional colors LLMs commonly hallucinate
try: GOLD
except NameError: GOLD = "#FFD700"
try: SILVER
except NameError: SILVER = "#C0C0C0"
try: BRONZE
except NameError: BRONZE = "#CD7F32"
try: CYAN
except NameError: CYAN = "#00FFFF"
try: MAGENTA
except NameError: MAGENTA = "#FF00FF"
try: NAVY
except NameError: NAVY = "#000080"
try: OLIVE
except NameError: OLIVE = "#808000"
try: MAROON
except NameError: MAROON = "#800000"
try: MARoon_B
except NameError: MARoon_B = MAROON
try: AQUA
except NameError: AQUA = "#00FFFF"
try: LIME
except NameError: LIME = "#00FF00"
try: SALMON
except NameError: SALMON = "#FA8072"
try: CORAL
except NameError: CORAL = "#FF7F50"
try: TURQUOISE
except NameError: TURQUOISE = "#40E0D0"
try: INDIGO
except NameError: INDIGO = "#4B0082"
try: VIOLET
except NameError: VIOLET = "#EE82EE"
try: CRIMSON
except NameError: CRIMSON = "#DC143C"
try: BEIGE
except NameError: BEIGE = "#F5F5DC"
try: IVORY
except NameError: IVORY = "#FFFFF0"
try: KHAKI
except NameError: KHAKI = "#F0E68C"
try: LAVENDER
except NameError: LAVENDER = "#E6E6FA"
try: MINT
except NameError: MINT = "#98FF98"
try: PEACH
except NameError: PEACH = "#FFDAB9"
try: ROSE
except NameError: ROSE = "#FF007F"
try: SKY_BLUE
except NameError: SKY_BLUE = "#87CEEB"
try: FOREST_GREEN
except NameError: FOREST_GREEN = "#228B22"
try: STEEL_BLUE
except NameError: STEEL_BLUE = "#4682B4"
try: SLATE_GRAY
except NameError: SLATE_GRAY = "#708090"
try: CHARCOAL
except NameError: CHARCOAL = "#36454F"

# Ensure GREY_A exists (used extensively in kodisc components)
try: GREY_A
except NameError: GREY_A = "#BEBEBE"
try: GRAY_A
except NameError: GRAY_A = GREY_A

# --- MANIM_COLORS Dictionary ---
# LLMs often hallucinate `MANIM_COLORS["Yellow"]` style access
# This dictionary provides a lookup fallback for all common color names
MANIM_COLORS = {
    # Standard Manim colors
    "White": "#FFFFFF",
    "BLACK": "#000000",
    "Black": "#000000",
    "RED": "#FC6255",
    "Red": "#FC6255",
    "GREEN": "#83C167",
    "Green": "#83C167",
    "BLUE": "#58C4DD",
    "Blue": "#58C4DD",
    "YELLOW": "#FFFF00",
    "Yellow": "#FFFF00",
    "ORANGE": "#FFA500",
    "Orange": "#FFA500",
    "PURPLE": "#9932CC",
    "Purple": "#9932CC",
    "PINK": "#FF69B4",
    "Pink": "#FF69B4",
    "GREY": "#888888",
    "Grey": "#888888",
    "GRAY": "#888888",
    "Gray": "#888888",
    "TEAL": "#20B2AA",
    "Teal": "#20B2AA",
    "CYAN": "#00FFFF",
    "Cyan": "#00FFFF",
    "GOLD": "#FFD700",
    "Gold": "#FFD700",
    "MAROON": "#800000",
    "Maroon": "#800000",
    # Variants
    "LightBlue": "#ADD8E6",
    "DarkBlue": "#00008B",
    "LightGreen": "#90EE90",
    "DarkGreen": "#006400",
    "LightRed": "#FF6B6B",
    "DarkRed": "#8B0000",
}

# Compatibility helper frequently hallucinated by LLMs:
# hex_color("#RRGGBB") / hex_color("Blue") -> safe color value
try:
    hex_color
except NameError:
    def hex_color(value, fallback="#FFFFFF"):
        try:
            if value is None:
                return fallback
            if isinstance(value, (list, tuple)) and len(value) >= 3:
                return value
            txt = str(value).strip()
            if not txt:
                return fallback
            if txt in MANIM_COLORS:
                return MANIM_COLORS[txt]
            up = txt.upper()
            if up in MANIM_COLORS:
                return MANIM_COLORS[up]
            if txt.startswith("#"):
                return txt
            if up in globals():
                return globals().get(up)
            if _Color is not None:
                try:
                    return _Color(txt)
                except Exception:
                    return fallback
            return txt
        except Exception:
            return fallback

# Import 3D surface components explicitly if available
try:
    from manim import ParametricSurface, Surface, ThreeDAxes, ThreeDScene
    from manim import Sphere, Cube, Cylinder, Cone
    _3D_AVAILABLE = True
except ImportError:
    _3D_AVAILABLE = False
    class ThreeDScene(Scene): pass
    class Surface(VGroup): pass
    class ParametricSurface(VGroup): pass
    class Sphere(VGroup): pass
    class Cube(VGroup): pass
    class Cylinder(VGroup): pass
    class Cone(VGroup): pass

# 3D helper functions (no-ops for compatibility)
def _optimize_3d_performance():
    """Placeholder for 3D performance optimization."""
    pass

def _setup_3d_scene_if_needed():
    """Placeholder for 3D scene setup. Returns False (no special setup needed)."""
    return False

# Silence SyntaxWarning inside scene subprocess for stray backslashes
warnings.filterwarnings('ignore', category=SyntaxWarning)

# Keep a reference to the real Group class for mixed mobject containers
# (e.g. ImageMobject + vector mobjects) used by vendor components.
try:
    import manim
    _RealGroup = manim.Group
except Exception:
    _RealGroup = Group

# --- Configuration Globals ---
_LANG = "en"
_DEFAULT_FONT = "Helvetica"
_SIZE_SCALE = 1.0

_FONT_STACKS = {
    'zh': ['PingFang SC', 'Noto Sans CJK SC', 'Hiragino Sans GB', 'Arial Unicode MS', 'Helvetica'],
    'ja': ['Hiragino Sans', 'Yu Gothic', 'Noto Sans CJK JP', 'Arial Unicode MS', 'Helvetica'],
    'ko': ['Apple SD Gothic Neo', 'NanumGothic', 'Noto Sans CJK KR', 'Arial Unicode MS', 'Helvetica'],
    'ar': ['Geeza Pro', 'Noto Naskh Arabic', 'Arial', 'Helvetica'],
    'he': ['Arial Hebrew', 'Noto Sans Hebrew', 'Arial', 'Helvetica'],
    'default': ['Helvetica', 'Arial', 'DejaVu Sans']
}

def _pick_font_for_lang(lang: str) -> str:
    try:
        l = (lang or '').lower()
        if l in _FONT_STACKS: return _FONT_STACKS[l][0]
        if l.startswith('zh'): return _FONT_STACKS['zh'][0]
        return _FONT_STACKS['default'][0]
    except Exception:
        return 'Helvetica'

def setup_kodisc(language=None, bg_color=None, transparent=False):
    """
    Initialize global configuration for the scene.
    Called by the generated prelude.
    """
    global _LANG, _DEFAULT_FONT, _SIZE_SCALE
    
    _LANG = (language or "").lower()
    _DEFAULT_FONT = _pick_font_for_lang(_LANG)
    
    # Compact sizing controls via env
    compact = str(os.getenv('KODISC_COMPACT','0')).lower() in ('1','true','yes','on')
    try:
        _SIZE_SCALE = float(os.getenv('KODISC_COMPACT_FACTOR','0.8')) if compact else 1.0
        if _SIZE_SCALE <= 0.1 or _SIZE_SCALE > 1.0: _SIZE_SCALE = 1.0
    except Exception:
        _SIZE_SCALE = 1.0

    # Background
    if bg_color or transparent:
        try:
            if bg_color:
                _cfg.background_color = bg_color
            if transparent:
                _cfg.transparent = True
                _cfg.background_opacity = 0.0
        except Exception:
            pass
            
    # Ensure visible text on black background
    try:
        for ctor in (Text, Tex, MathTex, MarkupText, DecimalNumber, Integer, Paragraph):
            try:
                ctor.set_default(color=WHITE)
            except Exception:
                pass
    except Exception:
        pass

# --- Robust Kwarg Filtering ---

# --- INVALID KWARGS BLACKLIST ---
# These kwargs are commonly hallucinated by LLMs but cause crashes in Manim
# They must be stripped before passing to any Mobject constructor
_INVALID_MOBJECT_KWARGS = {
    'opacity',           # Use set_opacity() or fill_opacity/stroke_opacity instead
    'linestyle',         # Use DashedLine or stroke_width
    'stroke',            # Use stroke_width and stroke_color
    'label',             # Not valid for most Mobjects
    'title',             # Not valid for base Mobjects
    'name',              # Reserved in some contexts
    'id',                # Not valid
    'class',             # Reserved Python keyword
    'style',             # Not valid for Mobjects
    'border',            # Not valid
    'padding',           # Not valid
    'margin',            # Not valid
    'background',        # Not valid for most Mobjects
    'align',             # Use aligned_edge instead
    'wrap',              # Not valid
    'font',              # Only valid for Text, not other Mobjects
    'size',              # Use scale() or font_size
    'weight',            # Not always valid
    'disable_latex_check',  # Internal only
    # Additional hallucinated kwargs (Error Category 4)
    'bracket_style',     # Not valid for any Mobject
    'tex_environment',   # Only valid for specific situations
    'element_to_mobject', # Not valid
    'halign',            # Use aligned_edge=LEFT/RIGHT
    'valign',            # Use aligned_edge=UP/DOWN
    'visible',           # Not a Manim property
    'hidden',            # Not a Manim property
    'enabled',           # Not a Manim property
    'disabled',          # Not a Manim property
    'active',            # Not a Manim property
    'selected',          # Not a Manim property
    'hover',             # Not a Manim property
    'focus',             # Not a Manim property
    'text_align',        # Not valid - use aligned_edge
    'vertical_align',    # Not valid - use aligned_edge
    'horizontal_align',  # Not valid - use aligned_edge
    'anchor',            # Not valid
    'justify',           # Not valid for Manim
    'max_lines',         # Not valid
    'overflow',          # Not valid
    'z_index',           # Use set_z_index() instead
    'layer',             # Not valid
    'format',            # Not valid for Mobjects
    'type',              # Reserved
    'value',             # Not valid for most Mobjects
    'fill_stroke_width', # Not valid; causes Mobject.__init__() unexpected keyword argument
}


def _filter_kwargs(cls_or_func, kwargs):
    """
    Filter kwargs to only include those accepted by the target callable.
    Swallows extra arguments to prevent 'unexpected keyword argument' errors.
    
    Also strips known invalid kwargs that LLMs commonly hallucinate.
    """
    if not kwargs:
        return {}
    
    # First, strip known invalid kwargs
    filtered = {k: v for k, v in kwargs.items() if k not in _INVALID_MOBJECT_KWARGS}
    
    try:
        sig = inspect.signature(cls_or_func)
        valid_keys = set(sig.parameters.keys())
        # If **kwargs is in signature, it accepts everything (but we still strip invalid ones)
        for param in sig.parameters.values():
            if param.kind == inspect.Parameter.VAR_KEYWORD:
                return filtered
        
        # Only keep keys that are in the signature
        filtered = {k: v for k, v in filtered.items() if k in valid_keys}
        return filtered
    except Exception:
        # If inspection fails, return the filtered dict (with invalid kwargs removed)
        return filtered

def _safe_call(cls_or_func, *args, **kwargs):
    """Safe invocation wrapper."""
    try:
        clean_kwargs = _filter_kwargs(cls_or_func, kwargs)
        return cls_or_func(*args, **clean_kwargs)
    except TypeError as e:
        if "unexpected keyword argument" in str(e):
            # Fallback: try to strip common problem keys aggressively
            try:
                # Retrying with empty kwargs as last resort for some args
                return cls_or_func(*args)
            except (Exception, BaseException):
                pass
        logging.warning(f"Call to {cls_or_func.__name__} failed: {e}")
        return None
    except (Exception, BaseException) as e:
        logging.warning(f"Call to {cls_or_func.__name__} failed: {e}")
        return None

# --- Helpers ---

def _ensure_visible_color_in_kwargs(kwargs):
    """Ensure text color has proper contrast against background.
    
    With KODISC_WHITE_BG=1 (white background): use BLACK text
    Otherwise (black background): use WHITE text
    """
    try:
        is_white_bg = os.environ.get('KODISC_WHITE_BG') == '1'
        current_color = kwargs.get('color')
        
        if is_white_bg:
            # White background - use BLACK text (never white or light colors)
            if current_color in (None, WHITE, '#fff', '#ffffff', GREY_A, GREY_B, LIGHT_GREY):
                kwargs['color'] = BLACK
        else:
            # Black background (default) - use WHITE text (never black)
            if current_color in (None, BLACK, '#000', '#000000'):
                kwargs['color'] = WHITE
    except Exception:
        pass
    return kwargs

def _style_text_mobject(mobj, z_index=10):
    try:
        if hasattr(mobj, 'set_z_index'):
            mobj.set_z_index(z_index)
    except Exception:
        pass
    return mobj

def _is_text_like(m):
    try:
        if bool(getattr(m, '_kodisc_hud', False)):
            return True
        nm = getattr(m, '__class__', type('X',(object,),{})).__name__
        if nm in ('Text','Title','MathTex','Tex','MarkupText','DecimalNumber','Integer','Paragraph'):
            return True
        # Recursively inspect a few levels
        def _has_text_descendant(obj, depth=0):
            if depth > 3: return False
            try: subs = list(getattr(obj, 'submobjects', []) or [])
            except Exception: subs = []
            for ch in subs:
                if bool(getattr(ch, '_kodisc_hud', False)): return True
                cn = getattr(ch, '__class__', type('X',(object,),{})).__name__
                if cn in ('Text','Title','MathTex','Tex','MarkupText','DecimalNumber','Integer','Paragraph'):
                    return True
                if _has_text_descendant(ch, depth+1): return True
            return False
        if _has_text_descendant(m): return True
    except Exception:
        pass
    return False

# --- Safe Wrappers ---

_TextOriginal = Text
_TitleOriginal = Title
_TexOriginal = Tex
_MathTexOriginal = MathTex
_MarkupTextOriginal = MarkupText
_DecimalNumberOriginal = DecimalNumber
_IntegerOriginal = Integer
_ParagraphOriginal = Paragraph
_ArrowOriginal = Arrow
_VectorOriginal = Vector
_LineOriginal = Line
_ABPOriginal = ArcBetweenPoints

def _normalize_math_unicode_for_text(text: str, ascii_greek: bool = False) -> str:
    """Normalize fragile math Unicode into font-safe text.

    This avoids missing-glyph white boxes in Text/SafeText fallbacks when LaTeX
    is unavailable and equations are rendered as plain text.
    """
    try:
        import re as _re
        t = str(text or "")

        # Remove fragile combining marks that many default fonts render poorly.
        t = (
            t.replace("̂", "^")
             .replace("̄", "")
             .replace("̇", "")
             .replace("̈", "")
        )

        sub_map = {
            "₀": "0", "₁": "1", "₂": "2", "₃": "3", "₄": "4",
            "₅": "5", "₆": "6", "₇": "7", "₈": "8", "₉": "9",
            "ₐ": "a", "ₑ": "e", "ₕ": "h", "ᵢ": "i", "ⱼ": "j",
            "ₖ": "k", "ₗ": "l", "ₘ": "m", "ₙ": "n", "ₒ": "o",
            "ₚ": "p", "ᵣ": "r", "ₛ": "s", "ₜ": "t", "ᵤ": "u",
            "ᵥ": "v", "ₓ": "x", "₊": "+", "₋": "-", "₌": "=",
            "₍": "(", "₎": ")",
        }
        sup_map = {
            "⁰": "0", "¹": "1", "²": "2", "³": "3", "⁴": "4",
            "⁵": "5", "⁶": "6", "⁷": "7", "⁸": "8", "⁹": "9",
            "ⁿ": "n", "ⁱ": "i", "⁺": "+", "⁻": "-", "⁼": "=",
            "⁽": "(", "⁾": ")",
        }

        if sub_map:
            sub_chars = "".join(_re.escape(ch) for ch in sub_map.keys())
            t = _re.sub(
                f"[{sub_chars}]+",
                lambda m: "_" + "".join(sub_map.get(ch, ch) for ch in m.group(0)),
                t,
            )
        if sup_map:
            sup_chars = "".join(_re.escape(ch) for ch in sup_map.keys())
            t = _re.sub(
                f"[{sup_chars}]+",
                lambda m: "^" + "".join(sup_map.get(ch, ch) for ch in m.group(0)),
                t,
            )

        if ascii_greek:
            greek_map = {
                "α": "alpha", "β": "beta", "γ": "gamma", "δ": "delta",
                "ε": "epsilon", "η": "eta", "θ": "theta", "λ": "lambda",
                "μ": "mu", "π": "pi", "σ": "sigma", "τ": "tau",
                "ϕ": "phi", "φ": "phi", "ω": "omega",
                "Γ": "Gamma", "Δ": "Delta", "Θ": "Theta", "Λ": "Lambda",
                "Π": "Pi", "Σ": "Sigma", "Φ": "Phi", "Ω": "Omega",
                "∇": "nabla", "∂": "partial", "ℏ": "hbar",
            }
            op_map = {
                "≤": "<=", "≥": ">=", "≠": "!=", "≈": "~",
                "→": "->", "←": "<-", "↔": "<->",
                "×": "*", "÷": "/", "±": "+/-", "∞": "inf",
                "√": "sqrt", "∫": "int", "∑": "sum",
            }
            for src, dst in greek_map.items():
                t = t.replace(src, dst)
            for src, dst in op_map.items():
                t = t.replace(src, dst)

        t = _re.sub(r"\s{2,}", " ", t).strip()
        return t
    except Exception:
        return str(text or "")

def SafeText(text, *args, **kwargs):
    try:
        kwargs.pop('disable_latex_check', None)
        if not kwargs.get('font'):
            kwargs['font'] = _DEFAULT_FONT
        kwargs = _ensure_visible_color_in_kwargs(kwargs)
        
        # Scaling logic
        try:
            fs = kwargs.get('font_size')
            if fs is None: fs_val = 44.0
            else: fs_val = float(fs)
            fs_val = max(32.0, min(80.0, fs_val))
            if isinstance(_SIZE_SCALE, (int, float)):
                fs_val = max(28.0, fs_val * float(_SIZE_SCALE))
            kwargs['font_size'] = int(fs_val)
        except Exception:
            kwargs['font_size'] = 44
            
        if 'line_spacing' not in kwargs:
            kwargs['line_spacing'] = 1.1

        raw_text = str(text)
        try:
            import re as _re
            # Use ASCII-greek fallback only for compact math-like labels.
            compact_math_like = bool(_re.search(r"[₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₕᵢⱼₖₗₘₙₒₚᵣₛₜᵤᵥₓ⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾]", raw_text))
            compact_math_like = compact_math_like or (
                bool(_re.search(r"[αβγδεηθλμπστωΓΔΘΛΠΣΦΩ∇∂]", raw_text))
                and any(tok in raw_text for tok in ("_", "^", "="))
            )
        except Exception:
            compact_math_like = False
        normalized_text = _normalize_math_unicode_for_text(raw_text, ascii_greek=compact_math_like)

        obj = _safe_call(_TextOriginal, normalized_text, *args, **kwargs)
        if obj:
            return _style_text_mobject(obj, 12)
        return VGroup()
    except Exception:
        return VGroup()

def SafeTitle(text, font_size=48, include_underline=True, **kwargs):
    title = SafeText(text, font_size=font_size, **kwargs)
    try:
        title.to_edge(UP, buff=0.7)
    except Exception: pass
    
    if include_underline:
        try:
            fw = float(getattr(_cfg, 'frame_width', 14.22))
            y = title.get_bottom()[1] - 0.15
            ln = Line([-fw/2 + 0.6, y, 0], [fw/2 - 0.6, y, 0]).set_stroke(opacity=0.2, width=3)
            try: ln.set_z_index(8)
            except Exception: pass
            grp = VGroup(title, ln)
            grp.to_edge(UP, buff=0.7)
            try: grp._kodisc_hud = True
            except Exception: pass
            try: grp.set_z_index(12)
            except Exception: pass
            return grp
        except Exception:
            return title
    try: title._kodisc_hud = True
    except Exception: pass
    return title

def _latex_fallback_to_text(s: str) -> str:
    """Convert LaTeX markup to readable Unicode text when LaTeX rendering fails.
    
    This is the fallback that displays when the system can't render proper LaTeX.
    Must handle ALL common LaTeX patterns to produce readable output.
    """
    try:
        import re as _re
        t = str(s or "")
        
        # Strip leading bullet markers that LLMs mix into math (• Δx * Δp >= ħ/2)
        t = _re.sub(r'^[•\-\*]\s*', '', t.strip())
        
        # Remove $...$ delimiters
        t = t.replace('$', '')
        
        # Handle \text{} and \mbox{} and \mathrm{} and \textbf{} etc.
        t = _re.sub(r"\\text(?:bf|it|rm|sf|tt)?\s*\{([^{}]*)\}", r"\1", t)
        t = _re.sub(r"\\mbox\s*\{([^{}]*)\}", r"\1", t)
        t = _re.sub(r"\\mathrm\s*\{([^{}]*)\}", r"\1", t)
        t = _re.sub(r"\\mathbf\s*\{([^{}]*)\}", r"\1", t)
        t = _re.sub(r"\\mathit\s*\{([^{}]*)\}", r"\1", t)
        t = _re.sub(r"\\mathcal\s*\{([^{}]*)\}", r"\1", t)
        t = _re.sub(r"\\mathbb\s*\{([^{}]*)\}", r"\1", t)
        t = _re.sub(r"\\operatorname\s*\{([^{}]*)\}", r"\1", t)
        
        # Fractions: \frac{a}{b} -> a/b, \dfrac{a}{b} -> a/b
        t = _re.sub(r"\\[d]?frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}", r"(\1)/(\2)", t)
        
        # Roots: \sqrt{x} -> √(x), \sqrt[n]{x} -> ⁿ√(x)
        t = _re.sub(r"\\sqrt\s*\[([^]]*)\]\s*\{([^{}]*)\}", r"\1√(\2)", t)
        t = _re.sub(r"\\sqrt\s*\{([^{}]*)\}", r"√(\1)", t)
        
        # Vectors and accents (ASCII-friendly for robust fallback fonts)
        t = _re.sub(r"\\vec\s*\{([^{}]*)\}", r"vec(\1)", t)
        t = _re.sub(r"\\hat\s*\{([^{}]*)\}", r"hat(\1)", t)
        t = _re.sub(r"\\bar\s*\{([^{}]*)\}", r"bar(\1)", t)
        t = _re.sub(r"\\tilde\s*\{([^{}]*)\}", r"tilde(\1)", t)
        t = _re.sub(r"\\dot\s*\{([^{}]*)\}", r"dot(\1)", t)
        t = _re.sub(r"\\ddot\s*\{([^{}]*)\}", r"ddot(\1)", t)
        t = _re.sub(r"\\overline\s*\{([^{}]*)\}", r"overline(\1)", t)
        
        # Superscripts and subscripts: x^{2} -> x², x_{n} -> x_n
        # Common superscripts with Unicode
        _sup_map = {'0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴', 
                     '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹',
                     'n': 'ⁿ', 'i': 'ⁱ', '+': '⁺', '-': '⁻', '(': '⁽', ')': '⁾'}
        _sub_map = {'0': '₀', '1': '₁', '2': '₂', '3': '₃', '4': '₄',
                     '5': '₅', '6': '₆', '7': '₇', '8': '₈', '9': '₉',
                     'n': 'ₙ', 'i': 'ᵢ', 'k': 'ₖ', 't': 'ₜ', 'x': 'ₓ',
                     '+': '₊', '-': '₋', '(': '₍', ')': '₎'}
        
        def _to_superscript(m):
            content = m.group(1)
            return ''.join(_sup_map.get(c, c) for c in content)
        
        def _to_subscript(m):
            content = m.group(1)
            return ''.join(_sub_map.get(c, c) for c in content)
        
        t = _re.sub(r"\^{([^{}]*)}", _to_superscript, t)
        t = _re.sub(r"_{([^{}]*)}", _to_subscript, t)
        # Single char: x^2 -> x²
        t = _re.sub(r"\^([0-9])", lambda m: _sup_map.get(m.group(1), '^' + m.group(1)), t)
        t = _re.sub(r"_([0-9a-z])", lambda m: _sub_map.get(m.group(1), '_' + m.group(1)), t)
        
        # Matrices
        def _matrix_body(body: str) -> str:
            try:
                b = body.replace("\\\\\n", "\n").replace("\\\\", "; ").replace("&", " ")
                return " [ " + b.strip() + " ] "
            except Exception:
                return " [ " + body + " ] "
        t = _re.sub(r"\\begin\{bmatrix\}([\s\S]*?)\\end\{bmatrix\}", lambda m: _matrix_body(m.group(1)), t)
        t = _re.sub(r"\\begin\{pmatrix\}([\s\S]*?)\\end\{pmatrix\}", lambda m: _matrix_body(m.group(1)), t)
        t = _re.sub(r"\\begin\{matrix\}([\s\S]*?)\\end\{matrix\}", lambda m: _matrix_body(m.group(1)), t)
        t = _re.sub(r"\\begin\{[^}]*\}([\s\S]*?)\\end\{[^}]*\}", lambda m: m.group(1).strip(), t)
        
        # Greek letters (comprehensive)
        _greek = {
            'alpha': 'α', 'beta': 'β', 'gamma': 'γ', 'delta': 'δ', 'epsilon': 'ε',
            'varepsilon': 'ε', 'zeta': 'ζ', 'eta': 'η', 'theta': 'θ', 'vartheta': 'ϑ',
            'iota': 'ι', 'kappa': 'κ', 'lambda': 'λ', 'mu': 'μ', 'nu': 'ν',
            'xi': 'ξ', 'pi': 'π', 'rho': 'ρ', 'sigma': 'σ', 'tau': 'τ',
            'upsilon': 'υ', 'phi': 'φ', 'varphi': 'ϕ', 'chi': 'χ', 'psi': 'ψ',
            'omega': 'ω', 'Gamma': 'Γ', 'Delta': 'Δ', 'Theta': 'Θ', 'Lambda': 'Λ',
            'Xi': 'Ξ', 'Pi': 'Π', 'Sigma': 'Σ', 'Phi': 'Φ', 'Psi': 'Ψ', 'Omega': 'Ω',
            'hbar': 'ℏ', 'ell': 'ℓ', 'nabla': '∇', 'partial': '∂',
        }
        for cmd, sym in _greek.items():
            t = _re.sub(r'\\' + cmd + r'(?=[^A-Za-z]|$)', sym, t)
        
        # Math operators and relations
        _ops = {
            r"\\cdot": "·", r"\\times": "×", r"\\div": "÷",
            r"\\leq": "≤", r"\\geq": "≥", r"\\neq": "≠", r"\\ne": "≠",
            r"\\approx": "≈", r"\\equiv": "≡", r"\\propto": "∝",
            r"\\infty": "∞", r"\\pm": "±", r"\\mp": "∓",
            r"\\int": "∫", r"\\iint": "∬", r"\\iiint": "∭",
            r"\\sum": "∑", r"\\prod": "∏",
            r"\\rightarrow": "→", r"\\Rightarrow": "⇒",
            r"\\leftarrow": "←", r"\\Leftarrow": "⇐",
            r"\\leftrightarrow": "↔", r"\\Leftrightarrow": "⇔",
            r"\\to": "→", r"\\mapsto": "↦",
            r"\\in": "∈", r"\\notin": "∉", r"\\subset": "⊂", r"\\supset": "⊃",
            r"\\cup": "∪", r"\\cap": "∩",
            r"\\forall": "∀", r"\\exists": "∃", r"\\neg": "¬",
            r"\\langle": "⟨", r"\\rangle": "⟩",
            r"\\left": "", r"\\right": "",
            r"\\,": " ", r"\\;": " ", r"\\:": " ", r"\\!": "", r"\\quad": "  ", r"\\qquad": "   ",
            r"\\ldots": "…", r"\\cdots": "⋯", r"\\vdots": "⋮", r"\\ddots": "⋱",
            r"\\prime": "′",
        }
        for k, v in _ops.items():
            t = _re.sub(k, v, t)
        
        # Function names: \sin -> sin, \cos -> cos, etc.
        for fn in ['sin', 'cos', 'tan', 'cot', 'sec', 'csc', 'log', 'ln', 'exp', 'lim', 
                    'max', 'min', 'sup', 'inf', 'det', 'dim', 'ker', 'gcd', 'lcm',
                    'arcsin', 'arccos', 'arctan', 'sinh', 'cosh', 'tanh']:
            t = _re.sub(r'\\' + fn + r'\b', fn, t)
        
        # Clean up remaining braces and backslashes
        t = t.replace("{", "").replace("}", "")
        # Remove any remaining backslash-commands
        t = _re.sub(r'\\[a-zA-Z]+', '', t)
        t = t.replace("\\", "")
        t = _normalize_math_unicode_for_text(t, ascii_greek=True)
        t = _re.sub(r"\s+", " ", t).strip()
        return t
    except Exception:
        return str(s or "")

def _validate_latex_syntax(tex_string: str) -> tuple[bool, str]:
    """Pre-validate LaTeX syntax before attempting render.
    
    Returns (is_valid, error_message). If is_valid is False, the error_message
    describes what's wrong. This prevents broken LaTeX from being displayed.
    """
    try:
        s = str(tex_string or "").strip()
        if not s:
            return True, ""  # Empty is valid (renders nothing)
        
        # Check for unbalanced braces
        brace_count = 0
        for ch in s:
            if ch == '{':
                brace_count += 1
            elif ch == '}':
                brace_count -= 1
                if brace_count < 0:
                    return False, "Unbalanced braces: too many '}'"
        if brace_count != 0:
            return False, f"Unbalanced braces: {brace_count} unclosed '{'{'}'"
        
        # Check for incomplete commands (backslash at end)
        if s.endswith('\\'):
            return False, "Incomplete LaTeX command at end"
        
        # Check for common broken patterns
        import re as _re
        broken_patterns = [
            (r'\\[a-zA-Z]+\s*$', "Command at end without content"),
            (r'\\frac\s*\{[^}]*\}\s*$', "Incomplete fraction (missing denominator)"),
            (r'\\sqrt\s*\[[^\]]*$', "Incomplete sqrt with index"),
            (r'\\begin\{[^}]+\}(?!.*\\end\{)', "Unmatched begin without end"),
            (r'\\text\s*$', "Incomplete \\text command"),
        ]
        for pattern, msg in broken_patterns:
            if _re.search(pattern, s):
                return False, msg
        
        # Check for stray backslashes that aren't commands
        # Valid: \alpha, \frac, etc. Invalid: \xyz123, \ alone
        stray_backslash = _re.findall(r'\\([^a-zA-Z{}\\\s])', s)
        if stray_backslash:
            return False, f"Invalid LaTeX escape: \\{stray_backslash[0]}"
        
        # NOTE: SafeTex/SafeMathTex already provide the rendering context.
        # Do not require explicit $...$ wrappers here, otherwise valid MathTex
        # strings (e.g. r"\\theta_{t+1}=...") get incorrectly rejected.
        
        return True, ""
    except Exception as e:
        return False, str(e)


def _sanitize_latex_input(tex_string: str) -> str:
    """Sanitize LaTeX input to fix common LLM mistakes.
    
    This function attempts to fix broken LaTeX before it's rendered,
    preventing display of raw backslashes and commands.
    """
    try:
        import re as _re
        s = str(tex_string or "")
        
        # Remove bullet points and list markers that LLMs mix in
        s = _re.sub(r'^[•\-\*\d+\.]\s*', '', s.strip())
        
        # Fix common LLM mistakes in LaTeX
        # 1. Missing braces around frac arguments
        s = _re.sub(r'\\frac\s+([a-zA-Z0-9])\s+([a-zA-Z0-9])(?![{}])', r'\\frac{\1}{\2}', s)
        
        # 2. Fix \text without braces
        s = _re.sub(r'\\text\s+([^{][a-zA-Z]+)', r'\\text{\1}', s)
        
        # 3. Fix incomplete \sqrt (add empty braces)
        s = _re.sub(r'\\sqrt(?![{\[])', r'\\sqrt{}', s)
        
        # 4. Remove problematic Unicode that breaks LaTeX
        unicode_to_latex = {
            '√': r'\sqrt', '∑': r'\sum', '∫': r'\int', '∞': r'\infty',
            'π': r'\pi', 'α': r'\alpha', 'β': r'\beta', 'γ': r'\gamma',
            'δ': r'\delta', 'θ': r'\theta', 'λ': r'\lambda', 'μ': r'\mu',
            'σ': r'\sigma', 'φ': r'\phi', 'ω': r'\omega', 'Δ': r'\Delta',
            'Σ': r'\Sigma', 'Ω': r'\Omega', '≤': r'\leq', '≥': r'\geq',
            '≠': r'\neq', '≈': r'\approx', '→': r'\rightarrow', '←': r'\leftarrow',
            '×': r'\times', '÷': r'\div', '±': r'\pm', 'ℏ': r'\hbar',
            '∂': r'\partial', '∇': r'\nabla',
        }
        for uni, latex in unicode_to_latex.items():
            s = s.replace(uni, latex)
        
        # 5. Balance braces by adding missing ones at end
        brace_count = s.count('{') - s.count('}')
        if brace_count > 0:
            s += '}' * brace_count
        elif brace_count < 0:
            s = '{' * (-brace_count) + s
        
        return s
    except Exception:
        return str(tex_string or "")


def SafeTex(*args, **kwargs):
    """Safe Tex wrapper with comprehensive LaTeX validation and fallback.
    
    NEVER displays broken LaTeX (backslashes, raw commands). Always falls back
    to readable Unicode text if LaTeX compilation fails.
    """
    kwargs = _ensure_visible_color_in_kwargs(kwargs)
    try:
        fs = kwargs.get('font_size')
        if fs is None: kwargs['font_size'] = 40
        else: kwargs['font_size'] = int(max(34, min(72, float(fs))))
    except Exception:
        kwargs['font_size'] = 40
    
    original_text = args[0] if args else ''
    
    # Fast skip if LaTeX is known to be broken
    if os.environ.get('KODISC_NO_LATEX') == '1':
        s = _latex_fallback_to_text(original_text)
        return SafeText(s, font_size=kwargs.get('font_size', 40), color=WHITE, disable_latex_check=True)
    
    # Sanitize input first
    sanitized_text = _sanitize_latex_input(original_text)
    sanitized_args = (sanitized_text,) + args[1:] if args else args
    
    # Pre-validate LaTeX syntax
    is_valid, error_msg = _validate_latex_syntax(sanitized_text)
    if not is_valid:
        # Validation failed - go straight to Unicode fallback
        logging.debug(f"SafeTex validation failed: {error_msg}")
        s = _latex_fallback_to_text(original_text)
        return SafeText(s, font_size=kwargs.get('font_size', 40), color=WHITE, disable_latex_check=True)
    
    # Try original Tex with sanitized input
    try:
        obj = _safe_call(_TexOriginal, *sanitized_args, **kwargs)
        if obj:
            return _style_text_mobject(obj, 11)
    except (Exception, BaseException) as e:
        logging.debug(f"SafeTex render failed: {e}")
    
    # Fallback to readable Unicode text - NEVER show raw LaTeX
    s = _latex_fallback_to_text(original_text)
    return SafeText(s, font_size=kwargs.get('font_size', 40), color=WHITE, disable_latex_check=True)

def SafeMathTex(*args, **kwargs):
    """Safe MathTex wrapper with comprehensive LaTeX validation and fallback.
    
    NEVER displays broken LaTeX (backslashes, raw commands). Always falls back
    to readable Unicode text if LaTeX compilation fails.
    """
    kwargs = _ensure_visible_color_in_kwargs(kwargs)
    try:
        fs = kwargs.get('font_size')
        if fs is None: kwargs['font_size'] = 46
        else: kwargs['font_size'] = int(max(36, min(80, float(fs))))
    except Exception:
        kwargs['font_size'] = 46
    
    original_text = args[0] if args else ''
    
    # Use the unified sanitization function
    sanitized_text = _sanitize_latex_input(original_text)
    sanitized_args = (sanitized_text,) + args[1:] if args else args
    
    # Fast skip if LaTeX is known to be broken
    if os.environ.get('KODISC_NO_LATEX') == '1':
        s = _latex_fallback_to_text(original_text)
        return SafeText(s, font_size=kwargs.get('font_size', 46), color=WHITE, disable_latex_check=True)
    
    # Pre-validate LaTeX syntax
    is_valid, error_msg = _validate_latex_syntax(sanitized_text)
    if not is_valid:
        # Validation failed - go straight to Unicode fallback
        logging.debug(f"SafeMathTex validation failed: {error_msg}")
        s = _latex_fallback_to_text(original_text)
        return SafeText(s, font_size=kwargs.get('font_size', 46), color=WHITE, disable_latex_check=True)
    
    # Try original MathTex with sanitized input
    try:
        obj = _safe_call(_MathTexOriginal, *tuple(sanitized_args), **kwargs)
        if obj:
            return _style_text_mobject(obj, 11)
    except (Exception, BaseException) as e:
        logging.debug(f"SafeMathTex render failed: {e}")
    
    # Fallback to readable Unicode text - NEVER show raw LaTeX
    s = _latex_fallback_to_text(original_text)
    return SafeText(s, font_size=kwargs.get('font_size', 46), color=WHITE, disable_latex_check=True)

def SafeSVGMobject(*args, **kwargs):
    try:
        return _safe_call(SVGMobject, *args, **kwargs) or VGroup()
    except Exception:
        return VGroup()

class WebGIF(ImageMobject):
    """Download a GIF from a URL and display the first frame as an ImageMobject.

    Manim doesn't natively support animated GIFs, so this extracts the first
    frame and renders it as a static image.  Falls back to a black placeholder
    on any download / decode failure.

    Usage in LLM-generated code::

        gif = WebGIF("https://example.com/animation.gif")
        self.play(FadeIn(gif))
    """

    def __init__(self, url: str, frame_index: int = 0, **kwargs):
        self.url = url
        try:
            arr = self._load_gif_frame(frame_index)
            super().__init__(arr, **kwargs)
        except Exception as exc:
            logging.warning(f"WebGIF failed to load {url}: {exc}")
            arr = np.zeros((100, 200, 3), dtype=np.uint8)
            super().__init__(arr, **kwargs)

    def _load_gif_frame(self, frame_index: int = 0):
        import requests as _requests
        from PIL import Image as _PILImage
        from io import BytesIO as _BytesIO

        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        }
        resp = _requests.get(self.url, headers=headers, timeout=15)
        resp.raise_for_status()

        img = _PILImage.open(_BytesIO(resp.content))
        # Seek to requested frame (default 0 = first frame)
        try:
            img.seek(frame_index)
        except EOFError:
            img.seek(0)
        # Convert to RGB for numpy compatibility
        rgb = img.convert("RGB")
        return np.array(rgb)


def _ensure_non_black(val):
    try:
        s = str(val).strip().lower()
        return False if s in ('#000', '#000000', 'black') else True
    except Exception:
        return True

def _coerce_non_black(kwargs, fallback=YELLOW):
    try:
        col = kwargs.get('color')
        if col is None or not _ensure_non_black(col):
            kwargs['color'] = fallback
        sc = kwargs.get('stroke_color')
        if sc is None or not _ensure_non_black(sc):
            kwargs['stroke_color'] = kwargs.get('color', fallback)
        fc = kwargs.get('fill_color')
        if fc is None or not _ensure_non_black(fc):
            kwargs['fill_color'] = kwargs.get('color', fallback)
    except Exception:
        pass
    return kwargs

def SafeArrow(*args, **kwargs):
    kwargs = _coerce_non_black(dict(kwargs))
    try:
        if 'stroke_opacity' not in kwargs: kwargs['stroke_opacity'] = 1.0
        if 'fill_opacity' not in kwargs: kwargs['fill_opacity'] = 1.0
        if 'stroke_width' not in kwargs: kwargs['stroke_width'] = 2.5
        if 'max_tip_length_to_length_ratio' not in kwargs: kwargs['max_tip_length_to_length_ratio'] = 0.25
        
        obj = _safe_call(_ArrowOriginal, *args, **kwargs)
        if obj:
            try:
                obj.set_stroke(color=kwargs.get('stroke_color', kwargs.get('color', YELLOW)), width=kwargs.get('stroke_width', 2.5), opacity=kwargs.get('stroke_opacity', 1.0))
                obj.set_fill(color=kwargs.get('fill_color', kwargs.get('color', YELLOW)), opacity=kwargs.get('fill_opacity', 1.0))
            except Exception: pass
            
            # Clamp huge arrows
            try:
                start_pt = np.array(obj.get_start())
                end_pt = np.array(obj.get_end())
                length = float(np.linalg.norm(end_pt - start_pt))
                if length > 6.0:
                    obj.scale(6.0 / max(length, 1e-6), about_point=start_pt)
            except Exception: pass
            try: obj.set_z_index(2)
            except Exception: pass
            return obj
    except Exception: pass
    return VGroup()

def SafeVector(*args, **kwargs):
    kwargs = _coerce_non_black(dict(kwargs))
    try:
        if 'stroke_opacity' not in kwargs: kwargs['stroke_opacity'] = 1.0
        if 'fill_opacity' not in kwargs: kwargs['fill_opacity'] = 1.0
        if 'stroke_width' not in kwargs: kwargs['stroke_width'] = 2.5
        
        obj = _safe_call(_VectorOriginal, *args, **kwargs)
        if obj:
            try:
                obj.set_stroke(color=kwargs.get('stroke_color', kwargs.get('color', YELLOW)), width=kwargs.get('stroke_width', 2.5), opacity=kwargs.get('stroke_opacity', 1.0))
                obj.set_fill(color=kwargs.get('fill_color', kwargs.get('color', YELLOW)), opacity=kwargs.get('fill_opacity', 1.0))
            except Exception: pass
            try: obj.set_z_index(2)
            except Exception: pass
            return obj
    except Exception: pass
    return VGroup()

def SafeLine(*args, **kwargs):
    kwargs = _coerce_non_black(dict(kwargs), fallback=GREY_B)
    try:
        obj = _safe_call(_LineOriginal, *args, **kwargs)
        if obj:
            try: obj.set_z_index(1)
            except Exception: pass
            return obj
    except Exception: pass
    return VGroup()

def SafeArcBetweenPoints(start_point, end_point, **kwargs):
    try:
        h = kwargs.pop('height', None)
        if h is not None:
            # Manually calc angle
            s = np.array(start_point, dtype=float).reshape(3,)
            e = np.array(end_point, dtype=float).reshape(3,)
            d = float(np.linalg.norm(e - s))
            if d <= 1e-8:
                return _safe_call(_ABPOriginal, s, e, angle=0.0, **kwargs)
            sign = 1.0 if float(h) >= 0 else -1.0
            h2 = abs(float(h))
            R = (h2/2.0) + (d*d)/(8.0*max(h2,1e-6))
            ang = 2.0 * np.arcsin(min(1.0, (d/2.0)/max(R,1e-6))) * sign
            return _safe_call(_ABPOriginal, s, e, angle=ang, **kwargs)
        return _safe_call(_ABPOriginal, start_point, end_point, **kwargs)
    except Exception:
        return _safe_call(_LineOriginal, start_point, end_point, **kwargs) or VGroup()

def SafeNumberPlane(*args, **kwargs):
    """Safe NumberPlane wrapper that handles invalid kwargs like opacity."""
    try:
        # Pop invalid kwargs that would crash NumberPlane
        _op = kwargs.pop('opacity', None)
        kwargs.pop('linestyle', None)
        kwargs.pop('stroke', None)
        kwargs.pop('label', None)
        kwargs.pop('style', None)
        kwargs.pop('border', None)
        
        obj = _safe_call(NumberPlane, *args, **kwargs)
        if obj and _op is not None:
            try: obj.set_stroke(opacity=float(_op))
            except Exception:
                try: obj.set_opacity(float(_op))
                except Exception: pass
        return obj or VGroup()
    except Exception:
        return VGroup()

# ----------------------------------------------------------------------
# SAFE ANIMATION WRAPPERS (Error Category 2: IndexError from empty VGroups)
# These wrappers handle the common case where LLM-generated code tries to
# animate an empty VGroup or None, which causes IndexError in Manim.
# ----------------------------------------------------------------------

def SafeWrite(mobject, **kwargs):
    """Write animation that handles empty/None mobjects gracefully.
    
    Returns Wait(0.1) for empty/None mobjects instead of crashing with IndexError.
    """
    try:
        if mobject is None:
            return Wait(0.1)
        # Check if it's an empty VGroup/collection
        if hasattr(mobject, 'submobjects') and len(mobject.submobjects) == 0:
            # Check if the mobject itself has any content
            if hasattr(mobject, 'points') and len(getattr(mobject, 'points', [])) == 0:
                return Wait(0.1)
        return Write(mobject, **kwargs)
    except Exception:
        return Wait(0.1)

def SafeFadeIn(mobject, **kwargs):
    """FadeIn animation that handles empty/None mobjects gracefully."""
    try:
        if mobject is None:
            return Wait(0.1)
        if hasattr(mobject, 'submobjects') and len(mobject.submobjects) == 0:
            if hasattr(mobject, 'points') and len(getattr(mobject, 'points', [])) == 0:
                return Wait(0.1)
        return FadeIn(mobject, **kwargs)
    except Exception:
        return Wait(0.1)

def SafeFadeOut(mobject, **kwargs):
    """FadeOut animation that handles empty/None mobjects gracefully."""
    try:
        if mobject is None:
            return Wait(0.1)
        if hasattr(mobject, 'submobjects') and len(mobject.submobjects) == 0:
            if hasattr(mobject, 'points') and len(getattr(mobject, 'points', [])) == 0:
                return Wait(0.1)
        return FadeOut(mobject, **kwargs)
    except Exception:
        return Wait(0.1)

def SafeCreate(mobject, **kwargs):
    """Create animation that handles empty/None mobjects gracefully."""
    try:
        if mobject is None:
            return Wait(0.1)
        if hasattr(mobject, 'submobjects') and len(mobject.submobjects) == 0:
            if hasattr(mobject, 'points') and len(getattr(mobject, 'points', [])) == 0:
                return Wait(0.1)
        return Create(mobject, **kwargs)
    except Exception:
        return Wait(0.1)

def SafeTransform(source, target, **kwargs):
    """Transform animation that handles empty/None mobjects gracefully."""
    try:
        if source is None or target is None:
            return Wait(0.1)
        return Transform(source, target, **kwargs)
    except Exception:
        return Wait(0.1)

def SafeFunctionGraph(axes, func, x_range=None, clip_y=True, **kwargs):
    """Create a function graph with automatic y-clipping to prevent overflow.
    
    This helper ensures that function graphs stay within their axes bounds,
    preventing the common issue of lines escaping the visible area.
    
    Args:
        axes: The Axes object to plot on
        func: The function to plot (callable taking x)
        x_range: Optional x_range, defaults to axes x_range
        clip_y: If True, clips y values to 95% of axes y_range to prevent edge overflow
        **kwargs: Additional arguments passed to axes.plot()
    
    Returns:
        The plotted graph mobject
    
    Example:
        axes = Axes(x_range=[-3, 3], y_range=[-5, 5])
        # This graph will stay within the axes even for extreme values
        graph = SafeFunctionGraph(axes, lambda x: x**3, clip_y=True, color=BLUE)
    """
    try:
        # Extract axes y_range for clipping
        y_min = axes.y_range[0] if hasattr(axes, 'y_range') else -10
        y_max = axes.y_range[1] if hasattr(axes, 'y_range') else 10
        
        # Use 95% of range to prevent edge overflow
        y_clip_min = y_min * 0.95 if y_min > 0 else y_min + 0.05 * abs(y_max - y_min)
        y_clip_max = y_max * 0.95 if y_max > 0 else y_max - 0.05 * abs(y_max - y_min)
        
        if clip_y:
            safe_func = lambda x: np.clip(func(x), y_clip_min, y_clip_max)
        else:
            safe_func = func
        
        return axes.plot(safe_func, x_range=x_range, **kwargs)
    except Exception as e:
        logging.warning(f"SafeFunctionGraph failed: {e}")
        # Fallback: try without clipping
        try:
            return axes.plot(func, x_range=x_range, **kwargs)
        except Exception:
            return VGroup()

def SafeMatrix(matrix, *args, **kwargs):
    try:
        m = matrix
        # Check iterable non-string
        is_iter = False
        try:
            iter(m)
            if not isinstance(m, (str, bytes)): is_iter = True
        except: pass
        
        if is_iter:
            m_list = list(m)
            if m_list:
                # Check inner is not iterable non-string (i.e. if it's 1D)
                is_inner_iter = False
                try:
                    iter(m_list[0])
                    if not isinstance(m_list[0], (str, bytes)): is_inner_iter = True
                except: pass
                
                if not is_inner_iter:
                    m = [[v] for v in m_list]
        return _safe_call(Matrix, m, *args, **kwargs) or VGroup()
    except Exception:
        return VGroup()


# ----------------------------------------------------------------------
# PHASE 4: SAFE GRAPH COMPONENTS - Accurate mathematical visualizations
# These ensure graphs are mathematically correct and stay within bounds.
# ----------------------------------------------------------------------

def SafeAxes(x_range=None, y_range=None, x_length=8, y_length=4.5, **kwargs):
    """Safe Axes wrapper with sensible defaults and validation.
    
    ALWAYS specify x_range and y_range to prevent graphs from escaping bounds.
    Uses safe defaults if not provided.
    
    Args:
        x_range: [min, max] or [min, max, step] - defaults to [-5, 5, 1]
        y_range: [min, max] or [min, max, step] - defaults to [-3, 3, 1]
        x_length: Width of axes in scene units - defaults to 8
        y_length: Height of axes in scene units - defaults to 4.5
        **kwargs: Additional Axes arguments
    
    Example:
        axes = SafeAxes(x_range=[-3, 3], y_range=[-5, 5])
        graph = axes.plot(lambda x: x**2, color=BLUE)
    """
    try:
        # Normalize x_range
        if x_range is None:
            x_range = [-5, 5, 1]
        elif len(x_range) == 2:
            x_range = [x_range[0], x_range[1], 1]
        
        # Normalize y_range
        if y_range is None:
            y_range = [-3, 3, 1]
        elif len(y_range) == 2:
            y_range = [y_range[0], y_range[1], 1]
        
        # Ensure ranges are valid (min < max)
        if x_range[0] >= x_range[1]:
            x_range = [-5, 5, 1]
        if y_range[0] >= y_range[1]:
            y_range = [-3, 3, 1]
        
        # Remove invalid kwargs
        kwargs.pop('opacity', None)
        kwargs.pop('tips', None)
        kwargs.pop('label', None)
        
        return Axes(
            x_range=x_range,
            y_range=y_range,
            x_length=x_length,
            y_length=y_length,
            **kwargs
        )
    except Exception as e:
        logging.warning(f"SafeAxes failed: {e}")
        # Fallback to default Axes
        return Axes(x_range=[-5, 5, 1], y_range=[-3, 3, 1], x_length=8, y_length=4.5)


def SafeRiemannRectangles(axes, func, x_range=None, dx=0.5, input_sample_type="left", 
                          stroke_width=1, stroke_color=WHITE, fill_opacity=0.5, **kwargs):
    """Safe Riemann rectangles that ALWAYS stay within axes bounds.
    
    CRITICAL: Always uses axes.get_riemann_rectangles() to ensure rectangles
    are properly clipped to the graph. NEVER manually create rectangles.
    
    Args:
        axes: The Axes object (must have been created with proper x_range/y_range)
        func: The function to integrate
        x_range: [a, b] integration bounds - defaults to axes x_range
        dx: Width of each rectangle
        input_sample_type: "left", "right", or "center"
        **kwargs: Additional styling options
    
    Example:
        axes = SafeAxes(x_range=[0, 4], y_range=[0, 5])
        graph = axes.plot(lambda x: x**2, color=BLUE)
        rects = SafeRiemannRectangles(axes, lambda x: x**2, x_range=[0, 2], dx=0.25)
    """
    try:
        # Get axes bounds if x_range not specified
        if x_range is None:
            if hasattr(axes, 'x_range'):
                x_range = [axes.x_range[0], axes.x_range[1]]
            else:
                x_range = [-3, 3]
        
        # Ensure x_range is within axes bounds
        if hasattr(axes, 'x_range'):
            x_range[0] = max(x_range[0], axes.x_range[0])
            x_range[1] = min(x_range[1], axes.x_range[1])
        
        # Ensure dx is reasonable
        dx = max(0.1, min(dx, (x_range[1] - x_range[0]) / 2))
        
        # Create the graph first (required for get_riemann_rectangles)
        graph = axes.plot(func, x_range=x_range, **{k: v for k, v in kwargs.items() 
                                                     if k in ['color', 'stroke_width']})
        
        # Use Manim's built-in method - this ensures proper clipping
        rects = axes.get_riemann_rectangles(
            graph,
            x_range=x_range,
            dx=dx,
            input_sample_type=input_sample_type,
            stroke_width=stroke_width,
            stroke_color=stroke_color,
            fill_opacity=fill_opacity,
        )
        
        return VGroup(graph, rects)
    except Exception as e:
        logging.warning(f"SafeRiemannRectangles failed: {e}")
        # Fallback: just return the graph without rectangles
        try:
            return axes.plot(func, x_range=x_range, color=kwargs.get('color', BLUE))
        except Exception:
            return VGroup()


def SafePlot(axes, func, x_range=None, clip_y=True, discontinuities=None, **kwargs):
    """Safe plot function that handles asymptotes and extreme values.
    
    Automatically clips y values to prevent graph from escaping axes bounds.
    Handles discontinuities (like 1/x at x=0) gracefully.
    
    Args:
        axes: The Axes object to plot on
        func: The function to plot
        x_range: [min, max] - defaults to axes x_range
        clip_y: If True, clips extreme y values to axes bounds
        discontinuities: List of x values where function has discontinuities
        **kwargs: Additional plot arguments
    
    Example:
        axes = SafeAxes(x_range=[-3, 3], y_range=[-5, 5])
        # This won't crash even though 1/x has discontinuity at x=0
        graph = SafePlot(axes, lambda x: 1/x, discontinuities=[0])
    """
    try:
        # Get axes bounds
        if x_range is None:
            x_range = [axes.x_range[0], axes.x_range[1]] if hasattr(axes, 'x_range') else [-3, 3]
        
        y_min = axes.y_range[0] if hasattr(axes, 'y_range') else -10
        y_max = axes.y_range[1] if hasattr(axes, 'y_range') else 10
        
        # Create safe wrapper function
        def safe_func(x):
            try:
                # Check for discontinuities
                if discontinuities:
                    for d in discontinuities:
                        if abs(x - d) < 0.01:
                            return np.nan  # Skip discontinuity
                
                y = func(x)
                
                # Handle invalid values
                if np.isnan(y) or np.isinf(y):
                    return np.nan
                
                # Clip to axes bounds if requested
                if clip_y:
                    return np.clip(y, y_min * 0.95, y_max * 0.95)
                return y
            except (ZeroDivisionError, ValueError, OverflowError):
                return np.nan
        
        return axes.plot(safe_func, x_range=x_range, **kwargs)
    except Exception as e:
        logging.warning(f"SafePlot failed: {e}")
        return VGroup()


# ----------------------------------------------------------------------
# PHASE 7: SAFE 3D COMPONENTS - Fast rendering with sensible defaults
# These prevent missing argument errors and optimize 3D performance.
# ----------------------------------------------------------------------

def Safe3DSurface(func, u_range=None, v_range=None, resolution=(8, 8), 
                  fill_opacity=0.5, checkerboard_colors=None, **kwargs):
    """Safe 3D Surface with low resolution defaults for fast rendering.
    
    Uses low resolution (8,8) by default to render quickly while still
    looking good. Handles missing argument errors gracefully.
    
    Args:
        func: Function(u, v) -> [x, y, z] or Function(u, v) -> z
        u_range: [min, max] - defaults to [-2, 2]
        v_range: [min, max] - defaults to [-2, 2]
        resolution: (u_res, v_res) - defaults to (8, 8) for speed
        **kwargs: Additional Surface arguments
    
    Example:
        surface = Safe3DSurface(
            lambda u, v: [u, v, u**2 - v**2],
            u_range=[-2, 2],
            v_range=[-2, 2]
        )
    """
    try:
        # Set defaults
        u_range = u_range or [-2, 2]
        v_range = v_range or [-2, 2]
        
        # Ensure ranges are valid
        if len(u_range) < 2:
            u_range = [-2, 2]
        if len(v_range) < 2:
            v_range = [-2, 2]
        
        # Create wrapper function that always returns [x, y, z]
        def safe_func(u, v):
            try:
                result = func(u, v)
                if isinstance(result, (list, tuple, np.ndarray)) and len(result) >= 3:
                    return np.array([float(result[0]), float(result[1]), float(result[2])])
                else:
                    # func returns just z value
                    return np.array([float(u), float(v), float(result)])
            except Exception:
                return np.array([float(u), float(v), 0.0])
        
        # Remove invalid kwargs
        kwargs.pop('opacity', None)
        kwargs.pop('color', None)  # Use checkerboard_colors instead
        
        # Default checkerboard colors for visual appeal
        if checkerboard_colors is None:
            checkerboard_colors = [BLUE_D, BLUE_E]
        
        return Surface(
            safe_func,
            u_range=u_range,
            v_range=v_range,
            resolution=resolution,
            fill_opacity=fill_opacity,
            checkerboard_colors=checkerboard_colors,
            **kwargs
        )
    except Exception as e:
        logging.warning(f"Safe3DSurface failed: {e}")
        # Fallback to simple surface
        try:
            return Surface(
                lambda u, v: np.array([u, v, 0]),
                u_range=[-1, 1],
                v_range=[-1, 1],
                resolution=(4, 4)
            )
        except Exception:
            return VGroup()


def Safe3DAxes(x_range=None, y_range=None, z_range=None, **kwargs):
    """Safe 3D Axes with sensible defaults.
    
    Args:
        x_range: [min, max, step] - defaults to [-3, 3, 1]
        y_range: [min, max, step] - defaults to [-3, 3, 1]
        z_range: [min, max, step] - defaults to [-3, 3, 1]
        **kwargs: Additional ThreeDAxes arguments
    """
    try:
        x_range = x_range or [-3, 3, 1]
        y_range = y_range or [-3, 3, 1]
        z_range = z_range or [-3, 3, 1]
        
        # Normalize to 3-element arrays
        if len(x_range) == 2: x_range = [x_range[0], x_range[1], 1]
        if len(y_range) == 2: y_range = [y_range[0], y_range[1], 1]
        if len(z_range) == 2: z_range = [z_range[0], z_range[1], 1]
        
        # Remove invalid kwargs
        kwargs.pop('tips', None)
        kwargs.pop('opacity', None)
        
        return ThreeDAxes(
            x_range=x_range,
            y_range=y_range,
            z_range=z_range,
            axis_config={'stroke_width': 2},
            **kwargs
        )
    except Exception as e:
        logging.warning(f"Safe3DAxes failed: {e}")
        return ThreeDAxes(x_range=[-3, 3, 1], y_range=[-3, 3, 1], z_range=[-3, 3, 1])


def SafeSphere(radius=1, resolution=(12, 12), **kwargs):
    """Safe Sphere with low resolution for fast rendering."""
    try:
        kwargs.pop('opacity', None)
        return Sphere(radius=radius, resolution=resolution, **kwargs)
    except Exception:
        return Sphere(radius=1)


def SafeCube(side_length=2, **kwargs):
    """Safe Cube wrapper."""
    try:
        kwargs.pop('opacity', None)
        return Cube(side_length=side_length, **kwargs)
    except Exception:
        return Cube()


def SafeCylinder(radius=1, height=2, resolution=(12, 12), **kwargs):
    """Safe Cylinder with low resolution for fast rendering."""
    try:
        kwargs.pop('opacity', None)
        return Cylinder(radius=radius, height=height, resolution=resolution, **kwargs)
    except Exception:
        return Cylinder()


def SafeCone(base_radius=1, height=2, resolution=(12, 12), **kwargs):
    """Safe Cone with low resolution for fast rendering."""
    try:
        kwargs.pop('opacity', None)
        return Cone(base_radius=base_radius, height=height, resolution=resolution, **kwargs)
    except Exception:
        return Cone()


# 3D Camera animation helpers
def cinematic_rotation(scene, mobject, angle=TAU, run_time=4, **kwargs):
    """Smooth cinematic rotation around an object."""
    try:
        scene.begin_ambient_camera_rotation(rate=angle/run_time)
        scene.wait(run_time)
        scene.stop_ambient_camera_rotation()
    except Exception:
        scene.wait(run_time)


def zoom_to_detail(scene, phi=60*DEGREES, theta=-45*DEGREES, zoom=1.5, run_time=2, **kwargs):
    """Zoom camera to detail view."""
    try:
        scene.move_camera(phi=phi, theta=theta, zoom=zoom, run_time=run_time)
    except Exception:
        scene.wait(run_time)


def hover_view(scene, run_time=3, **kwargs):
    """Parabolic hover trajectory over scene."""
    try:
        scene.begin_ambient_camera_rotation(rate=0.3)
        scene.wait(run_time)
        scene.stop_ambient_camera_rotation()
    except Exception:
        scene.wait(run_time)


def SafeTable(data, col_labels=None, row_labels=None, include_outer_lines=True, **kwargs):
    try:
        # Check Table avail
        try: Table
        except NameError: return VGroup()
        
        # Manim's Table might not like kwargs it doesn't know
        return _safe_call(Table, data, col_labels=col_labels, row_labels=row_labels, include_outer_lines=include_outer_lines, **kwargs) or VGroup()
    except Exception:
        return VGroup()

# --- Custom Panels & Helpers ---

def _kodisc_cell_text(x):
    try:
        if x is None: return ''
        if isinstance(x, str): return x
        if isinstance(x, (int, float)): return str(x)
        if isinstance(x, Mobject):
             # Try to extract text content
             if hasattr(x, 'text'): return x.text
             if hasattr(x, 'tex_string'): return x.tex_string
        return str(x)
    except Exception:
        return str(x)

class QuickTable(VGroup):
    """
    Defensive QuickTable implementation that accepts ALL common calling patterns:
    - QuickTable([[h1,h2], [r1,r2]]) - data as first positional
    - QuickTable(headers=["h1"], rows=[["r1"]]) - keywords only
    - QuickTable(data, headers=["h1"]) - mixed (uses data, ignores headers kwarg)
    - QuickTable("header; header\\nval; val") - string table format
    
    Also provides commonly hallucinated properties/methods:
    - .rows, .columns, .headers, .data (properties)
    - .get_rows(), .get_columns(), .get_entries(), .get_cell() (methods)
    """
    
    def __init__(self, data_or_headers=None, rows=None, headers=None, font_size=24, scale=0.7, 
                 include_outer_lines=True, col_widths=None, include_background=None, 
                 h_align=None, **kwargs):
        try:
            super().__init__()
        except Exception:
            VGroup.__init__(self)
        
        # --- DEFENSIVE PARAMETER HANDLING ---
        # Swallow unknown kwargs to prevent TypeError
        for unwanted in ['width', 'height', 'border', 'style', 'label', 'title', 
                         'line_spacing', 'cell_padding', 'header_style', 'row_style']:
            kwargs.pop(unwanted, None)
        
        # --- NORMALIZE CALLING PATTERNS ---
        # Priority: data_or_headers (first positional) > explicit headers/rows kwargs
        
        # Store original data for properties
        self._headers_data = []
        self._rows_data = []
        self._all_data = []
        
        try:
            # Case 1: First arg is full data [[h1,h2], [r1,r2], ...]
            if data_or_headers is not None:
                if isinstance(data_or_headers, (list, tuple)) and len(data_or_headers) > 0:
                    if isinstance(data_or_headers[0], (list, tuple)):
                        # First arg is 2D array - use as full data
                        self._all_data = [list(row) for row in data_or_headers]
                        if len(self._all_data) > 0:
                            self._headers_data = self._all_data[0]
                            self._rows_data = self._all_data[1:]
                    elif all(isinstance(x, str) for x in data_or_headers):
                        # First arg is list of strings - treat as headers
                        self._headers_data = list(data_or_headers)
                        self._rows_data = [list(r) for r in (rows or [])]
                    else:
                        # Try to interpret as headers
                        self._headers_data = list(data_or_headers)
                        self._rows_data = [list(r) for r in (rows or [])]
                elif isinstance(data_or_headers, str):
                    # String format: "h1; h2\nv1; v2"
                    lines = data_or_headers.strip().split('\n')
                    for i, line in enumerate(lines):
                        cells = [c.strip() for c in line.split(';')]
                        if i == 0:
                            self._headers_data = cells
                        else:
                            self._rows_data.append(cells)
                else:
                    # Single item or unknown - treat as header if headers kwarg not provided
                    if headers is None:
                        self._headers_data = [str(data_or_headers)]
                    else:
                        self._headers_data = list(headers or [])
                    self._rows_data = [list(r) for r in (rows or [])]
            else:
                # First arg is None - use explicit keywords
                self._headers_data = list(headers or [])
                self._rows_data = [list(r) for r in (rows or [])]
            
            # Build unified data array
            if not self._all_data:
                if self._headers_data:
                    self._all_data = [self._headers_data] + self._rows_data
                else:
                    self._all_data = self._rows_data
            
        except Exception:
            self._headers_data = []
            self._rows_data = []
            self._all_data = []
        
        # --- BUILD TABLE ---
        try:
            table_data = []
            if self._headers_data:
                table_data.append([SafeText(_kodisc_cell_text(h), font_size=font_size) for h in self._headers_data])
            for r in self._rows_data:
                table_data.append([SafeText(_kodisc_cell_text(c), font_size=max(18, int(font_size*0.85))) for c in (r or [])])
            
            # Normalize column count
            if table_data:
                ncols = max((len(rr) for rr in table_data), default=0)
                for i in range(len(table_data)):
                    if len(table_data[i]) < ncols:
                        table_data[i] += [SafeText('', font_size=max(18, int(font_size*0.85)))] * (ncols - len(table_data[i]))
            
            try:
                _MT = MobjectTable
            except NameError:
                _MT = None
            
            if table_data:
                tbl = (_MT(table_data, include_outer_lines=include_outer_lines) if _MT 
                       else Table(table_data, include_outer_lines=include_outer_lines))
            else:
                tbl = VGroup(SafeText(''))
            
            try:
                tbl.scale(scale)
            except Exception:
                pass
            
            bg = RoundedRectangle(width=max(6.0, tbl.width+0.6), height=max(2.5, tbl.height+0.6), 
                                  corner_radius=0.12, fill_opacity=0.10)
            self.add(bg, tbl)
            try:
                tbl.move_to(bg.get_center())
            except Exception:
                pass
            
            try:
                self._kodisc_hud = True
            except Exception:
                pass
            
            try:
                self.scale(_SIZE_SCALE)
            except Exception:
                pass
            
            # Store internal table reference for get_entries, get_cell, etc.
            self._internal_table = tbl if table_data else None
            
        except Exception:
            self.add(SafeText('Table'))
            self._internal_table = None
    
    # --- HALLUCINATION-FRIENDLY PROPERTIES ---
    @property
    def rows(self):
        """Return rows data (commonly hallucinated attribute)."""
        return self._rows_data
    
    @property
    def columns(self):
        """Return columns data (transposed rows)."""
        if not self._all_data:
            return []
        try:
            ncols = max((len(r) for r in self._all_data), default=0)
            return [[row[i] if i < len(row) else '' for row in self._all_data] for i in range(ncols)]
        except Exception:
            return []
    
    @property
    def headers(self):
        """Return headers data."""
        return self._headers_data
    
    @property
    def data(self):
        """Return all data (headers + rows)."""
        return self._all_data
    
    @property
    def num_rows(self):
        """Return number of rows (excluding header)."""
        return len(self._rows_data)
    
    @property
    def num_cols(self):
        """Return number of columns."""
        if not self._all_data:
            return 0
        return max((len(r) for r in self._all_data), default=0)
    
    # --- HALLUCINATION-FRIENDLY METHODS ---
    def get_rows(self):
        """Return rows as VGroup of VGroups (commonly hallucinated method)."""
        if self._internal_table is not None:
            try:
                # Try to return actual Manim table rows
                return self._internal_table.get_rows()
            except Exception:
                pass
        # Fallback: return data
        return VGroup(*[VGroup(*[SafeText(str(c)) for c in row]) for row in self._rows_data])
    
    def get_columns(self):
        """Return columns as VGroup of VGroups."""
        if self._internal_table is not None:
            try:
                return self._internal_table.get_columns()
            except Exception:
                pass
        return VGroup(*[VGroup(*[SafeText(str(c)) for c in col]) for col in self.columns])
    
    def get_entries(self, *args, **kwargs):
        """Return all entries (commonly hallucinated method)."""
        if self._internal_table is not None:
            try:
                return self._internal_table.get_entries(*args, **kwargs)
            except Exception:
                pass
        return self
    
    def get_cell(self, row, col, **kwargs):
        """Return specific cell (commonly hallucinated method)."""
        if self._internal_table is not None:
            try:
                return self._internal_table.get_cell((row, col), **kwargs)
            except Exception:
                pass
        try:
            if row <= len(self._all_data) and col <= len(self._all_data[row-1]):
                return SafeText(str(self._all_data[row-1][col-1]))
        except Exception:
            pass
        return SafeText('')
    
    def get_row_labels(self):
        """Return row labels (stub for hallucination)."""
        return VGroup()
    
    def get_col_labels(self):
        """Return column labels (stub for hallucination)."""
        return VGroup(*[SafeText(str(h)) for h in self._headers_data])
    
    def get_highlighted_cell(self, *args, **kwargs):
        """Stub for hallucinated method."""
        return self.get_cell(*args, **kwargs) if args else self



class ProgramContainer(VGroup):
    """
    Defensive ProgramContainer implementation that accepts ALL common calling patterns:
    - ProgramContainer(code, title="...") - code as first positional (common LLM pattern)
    - ProgramContainer(title="...", code="...") - keywords only
    - ProgramContainer(code="...", title="...") - keywords in any order
    - ProgramContainer("code1\\ncode2", "Title") - both positional
    - ProgramContainer(code_lines=["line1", "line2"]) - list alias
    
    Also provides commonly hallucinated properties:
    - .title, .code, .header, .body, .content, .lines
    """
    
    def __init__(self, first_arg=None, second_arg=None, *, title=None, code=None, 
                 max_width=None, max_height=None, font_size=20, wrap_chars=88, 
                 line_numbers=True, min_font_size=14, **kwargs):
        try:
            super().__init__()
        except Exception:
            VGroup.__init__(self)
        
        from textwrap import wrap as _wrap
        
        # --- DEFENSIVE PARAMETER HANDLING ---
        # Swallow ALL unexpected kwargs to prevent TypeError
        _title = title
        _code = code
        
        # Extract from kwargs before we pop them
        _title = kwargs.pop('title', _title)
        _code = kwargs.pop('code', _code)
        
        # Handle multiple aliases
        _title = kwargs.pop('title_text', None) or _title
        _title = kwargs.pop('header', None) or _title
        _title = kwargs.pop('name', None) or _title
        
        _code = kwargs.pop('content', None) or _code
        _code = kwargs.pop('text', None) or _code
        _code = kwargs.pop('source', None) or _code
        _code = kwargs.pop('source_code', None) or _code
        _code = kwargs.pop('program', None) or _code
        
        # Handle code_lines and lines aliases
        if not _code:
            code_lines = kwargs.pop('code_lines', None) or kwargs.pop('lines', None)
            if code_lines:
                if isinstance(code_lines, (list, tuple)):
                    _code = '\n'.join(str(x) for x in code_lines)
                else:
                    _code = str(code_lines)
        
        # Ignore/swallow other common hallucinated kwargs
        for ignored in ['language', 'lang', 'color_code', 'syntax', 'highlight', 
                        'theme', 'style', 'border', 'padding', 'margin', 'background',
                        'background_color', 'tab_width', 'show_line_numbers',
                        'line_number_color', 'text_color', 'font', 'font_family']:
            kwargs.pop(ignored, None)
        
        # --- NORMALIZE CALLING PATTERNS ---
        # Interpret positional arguments based on content heuristics
        
        # first_arg could be title OR code depending on how LLM called it
        if first_arg is not None and _code is None and _title is None:
            # Only first_arg provided - determine if it's code or title
            if isinstance(first_arg, (list, tuple)):
                # List = probably code lines
                _code = '\n'.join(str(x) for x in first_arg)
                _title = second_arg if isinstance(second_arg, str) else 'Program'
            elif isinstance(first_arg, str):
                # Heuristics: is it code or title?
                is_probably_code = (
                    len(first_arg) > 50 or 
                    '\n' in first_arg or 
                    first_arg.count('=') > 2 or
                    first_arg.count('(') > 2 or
                    first_arg.count('{') > 0 or
                    'def ' in first_arg or 
                    'class ' in first_arg or
                    'import ' in first_arg or
                    'print(' in first_arg or
                    'return ' in first_arg
                )
                if is_probably_code:
                    _code = first_arg
                    _title = second_arg if isinstance(second_arg, str) else 'Program'
                else:
                    # Short string without code markers = probably title
                    _title = first_arg
                    if second_arg is not None:
                        if isinstance(second_arg, (list, tuple)):
                            _code = '\n'.join(str(x) for x in second_arg)
                        else:
                            _code = str(second_arg)
            else:
                # Unknown type - stringify as code
                _code = str(first_arg)
                _title = 'Program'
        elif first_arg is not None:
            # first_arg provided along with _title or _code from kwargs
            # first_arg is likely code if title already set, or vice versa
            if _title is not None and _code is None:
                # We have title from kwargs, first_arg is code
                if isinstance(first_arg, (list, tuple)):
                    _code = '\n'.join(str(x) for x in first_arg)
                else:
                    _code = str(first_arg)
            elif _code is not None and _title is None:
                # We have code from kwargs, first_arg might be title (but probably not)
                # Still, if first_arg looks like code, replace _code
                if isinstance(first_arg, str) and len(first_arg) < 50 and '\n' not in first_arg:
                    _title = first_arg
                else:
                    # first_arg is also code - concatenate or ignore
                    pass
            else:
                # Both set from kwargs - first_arg is extra, ignore
                pass
        
        # Set defaults
        self._title_text = str(_title) if _title else 'Program'
        self._code_text = ''
        
        # Ensure _code is string
        if isinstance(_code, (list, tuple)):
            self._code_text = '\n'.join(str(x) for x in _code)
        elif _code is not None:
            self._code_text = str(_code)
        
        # --- BUILD CONTAINER ---
        try:
            fw = float(getattr(_cfg, 'frame_width', 14.22))
            fh = float(getattr(_cfg, 'frame_height', 8.0))
            max_width = max_width or (fw * 0.9)
            max_height = max_height or (fh * 0.75)
            
            self._header = SafeText(self._title_text, font_size=max(20, int(font_size*1.4)))
            
            # Process code lines
            raw_lines = self._code_text.splitlines()
            wrapped = []
            for idx, ln in enumerate(raw_lines, start=1):
                prefix = ''
                for ch in ln:
                    if ch == ' ': prefix += ' '
                    elif ch == '\t': prefix += '    '
                    else: break
                ln_num = f'{idx:>3}: ' if line_numbers else ''
                parts = _wrap(ln, width=max(10, int(wrap_chars))) or ['']
                for j, part in enumerate(parts):
                    wrapped.append((ln_num if j==0 else '    ') + prefix + part)
            
            self._body = VGroup()
            for wl in wrapped:
                self._body.add(SafeText(str(wl), font_size=font_size, font='Menlo'))
            self._body.arrange(DOWN, aligned_edge=LEFT, buff=0.08)
            
            content = VGroup(self._header, self._body)
            content.arrange(DOWN, aligned_edge=LEFT, buff=0.28)
            
            pad_x = 0.6
            pad_y = 0.6
            target_w = min(max_width, max(6.0, content.width + pad_x))
            target_h = min(max_height, max(3.5, content.height + pad_y))
            
            # Scaling
            if content.width > target_w or content.height > target_h:
                sx = target_w / max(1e-6, content.width)
                sy = target_h / max(1e-6, content.height)
                s = max(0.1, min(sx, sy) * 0.98)
                content.scale(s)
            
            bg = RoundedRectangle(width=target_w, height=target_h, corner_radius=0.12, fill_opacity=0.12)
            try:
                bg.set_z_index(3)
            except Exception:
                pass
            
            self.add(bg, content)
            content.move_to(bg.get_center()).shift(LEFT*(bg.width/2 - content.width/2 - 0.25))
            
            try:
                content.set_z_index(8)
                self.set_z_index(8)
            except Exception:
                pass
            
            try:
                self.scale(_SIZE_SCALE)
            except Exception:
                pass
            
            try:
                self._kodisc_hud = True
            except Exception:
                pass
            
        except Exception:
            self.add(SafeText(self._title_text), SafeText('code'))
            self._header = SafeText(self._title_text)
            self._body = SafeText(self._code_text)
    
    # --- HALLUCINATION-FRIENDLY PROPERTIES ---
    @property
    def title(self):
        """Return title text (commonly hallucinated)."""
        return self._title_text
    
    @property
    def code(self):
        """Return code text (commonly hallucinated)."""
        return self._code_text
    
    @property
    def header(self):
        """Return header mobject."""
        return self._header
    
    @property
    def body(self):
        """Return body mobject."""
        return self._body
    
    @property
    def content(self):
        """Return code content (alias for code)."""
        return self._code_text
    
    @property
    def lines(self):
        """Return code lines as list."""
        return self._code_text.splitlines()
    
    @property
    def source_code(self):
        """Alias for code."""
        return self._code_text
    
    # --- HALLUCINATION-FRIENDLY METHODS ---
    def get_lines(self):
        """Return code lines."""
        return self.lines
    
    def get_header(self):
        """Return header mobject."""
        return self._header
    
    def get_body(self):
        """Return body mobject."""
        return self._body
    
    def get_title(self):
        """Return title text."""
        return self._title_text
    
    def get_code(self):
        """Return code text."""
        return self._code_text



def TitleBlock(title=None, subtitle=None, *, align='left', subtitle_font_size=32, width=None, 
               title_text=None, subtitle_text=None, scale=None, color=None, **kwargs):
    try:
        # Handle hallucinated parameter names
        title = title or title_text or kwargs.pop('title_text', None) or "Title"
        subtitle = subtitle or subtitle_text or kwargs.pop('subtitle_text', None)
        
        # Handle hallucinated parameters - ignore layout, etc.
        kwargs.pop('layout', None)
        kwargs.pop('container', None)
        
        fw = float(getattr(_cfg, 'frame_width', 14.22))
        margin = 0.6
        max_w = fw - 2*margin
        if width is not None:
             try: max_w = float(width)
             except Exception: pass
        
        title_fs = kwargs.get('title_font_size', 52)
        heading = SafeText(str(title), font_size=title_fs)
        if heading.width > max_w:
            heading.scale(max_w / max(1e-6, heading.width))
            
        grp = heading
        if subtitle:
            sub = SafeText(str(subtitle), font_size=int(subtitle_font_size), color=GREY_A)
            if sub.width > max_w:
                sub.scale(max_w / max(1e-6, sub.width))
            aligned = LEFT if str(align).lower().startswith('l') else ORIGIN
            grp = VGroup(heading, sub)
            grp.arrange(DOWN, aligned_edge=aligned, buff=0.18)
            
        grp.to_edge(UP, buff=0.55)
        try: grp._kodisc_hud = True
        except Exception: pass
        try: grp.set_z_index(20)
        except Exception: pass
        try: grp.scale(_SIZE_SCALE)
        except Exception: pass
        return grp
    except Exception:
        return SafeText(str(title))

def ContentColumn(*items, align='center', max_width=7.5, buff=0.5, 
                  width=None, height=None, color=None, **kwargs):
    try:
        # Handle aliases: width -> max_width
        if width and not max_width: max_width = float(width)
        
        # Color handled implicitly via SafeText default, but explicit color ignored for container
        # height ignored for column (computed)
        # Color handled implicitly via SafeText default, but explicit color ignored for container
        # height ignored for column (computed)
        processed = []
        for item in items:
            if item is None: continue
            if isinstance(item, str): processed.append(SafeText(item, font_size=34))
            else: processed.append(item)
        if not processed: return VGroup()
        
        column = VGroup(*processed)
        aligned = LEFT if str(align).lower().startswith('l') else ORIGIN
        column.arrange(DOWN, aligned_edge=aligned, buff=buff)
        
        try:
            mw = float(max_width) if max_width is not None else None
            if mw and column.width > mw:
                column.scale(mw / max(1e-6, column.width))
        except Exception: pass
        return column
    except Exception:
        return VGroup()

class _ContextManagerColumn(Group):
    """
    VGroup wrapper that supports 'with' statement for LLM-generated code.
    Also provides defensive methods to handle common LLM hallucination patterns:
    - layout.left += group  (uses __iadd__)
    - layout.left.animate(x) (uses __call__ as defensive stub)
    - layout.left[0][1] on empty column (uses __getitem__)
    - layout.left.remove_all() (clears submobjects)
    """
    def __enter__(self):
        return self
    def __exit__(self, *args):
        pass
    
    def __iadd__(self, other):
        """Support layout.left += mobject - adds the mobject properly."""
        try:
            if other is None:
                return self
            if isinstance(other, (list, tuple)):
                for item in other:
                    if isinstance(item, Mobject):
                        self.add(item)
            elif isinstance(other, Mobject):
                self.add(other)
            else:
                # Try to convert to string and create text
                try:
                    self.add(SafeText(str(other)))
                except Exception:
                    pass
        except Exception:
            pass
        return self
    
    def __call__(self, *args, **kwargs):
        """
        Defensive stub for LLM hallucination: layout.left.animate(derivation).
        .animate is a property that returns _AnimationBuilder, not a callable.
        When LLM incorrectly writes layout.left.animate(x), Python evaluates 
        layout.left.animate first (returning _AnimationBuilder), then calls it with x.
        
        This stub catches cases where the column itself is somehow called.
        We return a no-op animation to prevent crashes.
        """
        # If called with a mobject arg, try to add it and return a fade animation
        if args and len(args) > 0:
            try:
                if isinstance(args[0], Mobject):
                    self.add(args[0])
                    return FadeIn(args[0])
            except Exception:
                pass
        return Wait(0.1)
    
    def __getitem__(self, index):
        """Safe indexing - returns empty VGroup if index out of range."""
        try:
            if len(self.submobjects) > 0:
                return self.submobjects[index]
        except (IndexError, TypeError):
            pass
        return VGroup()  # Return empty VGroup to prevent crashes
    
    def remove_all(self):
        """Clear all submobjects - common LLM hallucination pattern."""
        try:
            self.submobjects = []
        except Exception:
            pass
        return self
    
    def clear(self):
        """Alias for remove_all() - also commonly hallucinated."""
        return self.remove_all()

class TwoColumnLayout(Group):
    """
    Flexible two-column layout that supports both:
    - Direct init: TwoColumnLayout(left, right)
    - Empty init: layout = TwoColumnLayout(); layout.set_columns(l, r)
    - Method-based: layout = TwoColumnLayout(); layout.add_left(l); layout.add_right(r)
    - Context manager: with layout.right_column: ...  (LLM hallucination support)
    """
    def __init__(self, left_mobj=None, right_mobj=None, buff=1.0, aligned_edge=UP, **kwargs):
        super().__init__()
        # Handle hallucinated parameters (left_width, right_width, etc.) - ignore them
        kwargs.pop('left_width', None)
        kwargs.pop('right_width', None)
        kwargs.pop('width', None)
        kwargs.pop('layout', None)  # Sometimes passed incorrectly
        
        self.buff = buff
        self.aligned_edge = aligned_edge
        # Initialize containers with context manager support (allows 'with layout.left_column:')
        self.left = self._coerce_column(left_mobj)
        self.right = self._coerce_column(right_mobj)
        self._top_block = _ContextManagerColumn()  # Stub for hallucinated top_block
        
        # ALWAYS add columns as submobjects so FadeIn/animations work even on empty layout
        # This prevents "TwoColumnLayout of 0 submobject" FadeIn crashes
        self.add(self.left, self.right)
        
        # If args provided immediately, arrange them
        if left_mobj is not None or right_mobj is not None:
            self.arrange_columns()

    # --- FIX: Hallucination Aliases ---
    @property
    def left_column(self): return self.left
    @property
    def right_column(self): return self.right
    @property
    def content_column(self): return self.left
    @property
    def explainer_column(self): return self.right
    @property
    def left_content(self): return self.left  # Common LLM hallucination
    @property
    def right_content(self): return self.right  # Common LLM hallucination
    @property
    def left_col(self): return self.left  # Common LLM hallucination
    @property
    def right_col(self): return self.right  # Common LLM hallucination
    @property
    def top_block(self): return self._top_block  # LLM hallucination: layout.top_block
    @property
    def title_block(self): return self._top_block  # Alias
    @property
    def left_frame(self): return self.left  # Common LLM hallucination
    @property
    def right_frame(self): return self.right  # Common LLM hallucination
    @property
    def left_side(self): return self.left  # Common LLM hallucination
    @property
    def right_side(self): return self.right  # Common LLM hallucination
    @property
    def content_col(self): return self.left  # Common LLM hallucination
    @property
    def diagram_column(self): return self.right  # Common LLM hallucination
    @property
    def text_column(self): return self.left   # Common LLM hallucination
    @property
    def visual_column(self): return self.right  # Common LLM hallucination
    @property
    def math_column(self): return self.right  # Common LLM hallucination
    @property
    def explanation_column(self): return self.left  # Common LLM hallucination
    @property
    def graphic_column(self): return self.right  # Critical: Scene 10 uses this
    @property
    def graphics_column(self): return self.right  # Alias for graphic_column
    @property
    def image_column(self): return self.right  # Common LLM hallucination
    @property
    def figure_column(self): return self.right  # Common LLM hallucination
    @property
    def diagram_col(self): return self.right  # Common LLM hallucination
    @property
    def viz_column(self): return self.right  # Common LLM hallucination
    @property
    def formula_column(self): return self.right  # Common LLM hallucination
    @property
    def equation_column(self): return self.right  # Common LLM hallucination
    @property
    def border(self): return VGroup()  # Stub - LLM sometimes expects `.border`
    @property
    def background(self): return VGroup()  # Stub
    @property 
    def columns(self): return [self.left, self.right]  # Return columns as list
    @property
    def col1(self): return self.left
    @property
    def col2(self): return self.right
    @property
    def first_column(self): return self.left
    @property
    def second_column(self): return self.right
    @property
    def panel_left(self): return self.left
    @property
    def panel_right(self): return self.right
    
    # Semantic aliases for clear two-column layout intent
    @property
    def text_side(self): 
        """Left column - intended for text and formulas."""
        return self.left
    @property
    def visual_side(self): 
        """Right column - intended for diagrams and visuals."""
        return self.right
    

    def create(self):
        """Return animation for creating this layout - LLM hallucination: layout.create()"""
        return FadeIn(self)
    # ----------------------------------

    def _coerce_column(self, value):
        """Normalize arbitrary user/LLM values into a valid column container.

        Columns must accept both VMobject and non-VMobject Mobjects
        (e.g. ImageMobject/WebImageMobject) without crashing.
        """
        col = _ContextManagerColumn()
        try:
            if value is None:
                return col
            if isinstance(value, (list, tuple)):
                for item in value:
                    if isinstance(item, Mobject):
                        col.add(item)
                    elif item is not None:
                        col.add(SafeText(str(item)))
                return col
            if isinstance(value, Mobject):
                col.add(value)
            else:
                col.add(SafeText(str(value)))
            return col
        except Exception:
            try:
                col.add(SafeText(str(value)))
            except Exception:
                pass
            return col

    def add_left(self, mobject):
        """Polyfill for LLM hallucination: add object to left column."""
        if isinstance(mobject, Mobject):
            self.left.add(mobject)
        elif mobject is not None:
            # Handle non-VMobjects (rare but possible) by ignoring or converting
            try:
                self.left.add(SafeText(str(mobject)))
            except Exception:
                pass
        self.arrange_columns()
        return self

    def add_right(self, mobject):
        """Polyfill for LLM hallucination: add object to right column."""
        if isinstance(mobject, Mobject):
            self.right.add(mobject)
        elif mobject is not None:
            try:
                self.right.add(SafeText(str(mobject)))
            except Exception:
                pass
        self.arrange_columns()
        return self

    def add_to_left(self, mobject):
        """Alias for add_left() - common LLM hallucination"""
        return self.add_left(mobject)
    
    def add_to_right(self, mobject):
        """Alias for add_right() - common LLM hallucination"""
        return self.add_right(mobject)
    
    def add_to_column(self, column_index, mobject):
        """Add to column by index (1=left, 2=right) - common LLM hallucination"""
        if column_index == 1:
            return self.add_left(mobject)
        elif column_index == 2:
            return self.add_right(mobject)
        return self

    def set_columns(self, left, right):
        """Populate the layout with new content."""
        # Ensure we wrap in _ContextManagerColumn to support 'with' syntax even after setting
        self.left = self._coerce_column(left)
        self.right = self._coerce_column(right)
        self.arrange_columns()
        return self

    def arrange_columns(self):
        """Internal re-arrangement logic."""
        self.submobjects = []
        self.add(self.left, self.right)
        
        # MVP CRITICAL: Prevent overlap by ensuring minimum buffer
        # and proper scaling
        try:
            # Reset scaling to calc natural size
            self.left.scale(1.0) 
            self.right.scale(1.0)
            
            # Ensure minimum buffer to prevent overlap
            min_buff = 1.2  # Minimum space between columns
            if self.buff < min_buff:
                self.buff = min_buff
            
            # Calculate total width with buffer
            total_width = self.left.width + self.right.width + self.buff
            
            # Auto-scale if content is too wide for frame (approx 12 units usable, leaving margin)
            max_width = 12.0  # Leave margin to prevent edge overlap
            if total_width > max_width:
                scale_factor = max_width / max(total_width, 1e-6)
                # Scale both columns equally to maintain proportions
                self.left.scale(scale_factor)
                self.right.scale(scale_factor)
                
            # Ensure columns don't exceed frame height either
            max_height = 6.5  # Leave room for title and captions
            left_h = self.left.height if hasattr(self.left, 'height') else 2.0
            right_h = self.right.height if hasattr(self.right, 'height') else 2.0
            max_col_height = max(left_h, right_h)
            
            if max_col_height > max_height:
                height_scale = max_height / max(max_col_height, 1e-6)
                self.left.scale(height_scale)
                self.right.scale(height_scale)
                
        except Exception:
            pass
            
        self.arrange(RIGHT, buff=self.buff, aligned_edge=self.aligned_edge)
        
        # MVP CRITICAL: Ensure layout doesn't extend beyond frame boundaries
        try:
            # Check if layout extends beyond frame width
            frame_width = getattr(_cfg, 'frame_width', 14.22)
            if self.width > frame_width * 0.9:  # 90% of frame width max
                scale_to_fit = (frame_width * 0.85) / max(self.width, 1e-6)
                self.scale(scale_to_fit)
        except Exception:
            pass

    def animate_in(self):
        """Standard entrance animation used by generator."""
        anims = []
        try:
            if len(self.left.submobjects) > 0:
                anims.append(FadeIn(self.left, shift=RIGHT))
            if len(self.right.submobjects) > 0:
                anims.append(FadeIn(self.right, shift=LEFT))
        except Exception:
            pass
        
        if not anims:
            return Wait(0.1)
        return AnimationGroup(*anims, lag_ratio=0.2)

    def position_below(self, title_or_obj, buff=0.8):
        """Position layout below title/object with safe spacing to prevent overlap.
        
        MVP CRITICAL: Ensures layout never overlaps with title.
        """
        try:
            # Position below the object
            self.next_to(title_or_obj, DOWN, buff=buff)
            
            # Ensure we don't go below frame
            frame_height = getattr(_cfg, 'frame_height', 8.0)
            bottom_y = -frame_height / 2 + 0.5  # Leave margin at bottom
            
            if self.get_bottom()[1] < bottom_y:
                # Move up to fit within frame
                current_bottom = self.get_bottom()[1]
                adjustment = bottom_y - current_bottom
                self.shift(UP * adjustment)
                
            # Ensure we don't overlap with title from above
            title_top = title_or_obj.get_top()[1] if hasattr(title_or_obj, 'get_top') else 3.0
            layout_top = self.get_top()[1]
            
            if layout_top > title_top - 0.3:  # Too close or overlapping
                # Move down below title
                desired_y = title_top - self.height / 2 - buff
                current_y = self.get_center()[1]
                self.shift(UP * (current_y - desired_y))
                
        except Exception:
            # Fallback to simple next_to
            try:
                self.next_to(title_or_obj, DOWN, buff=buff)
            except Exception:
                pass
        return self

def BalancedColumns(left=None, right=None, gap=1.5, align=ORIGIN, **kwargs):
    try:
        left = left or VGroup()
        right = right or VGroup()
        fw = float(getattr(_cfg, 'frame_width', 14.22))
        gap = float(gap)
        avail_w = max(2.0, fw - 1.6 - gap)
        col_w = max(2.0, avail_w / 2.0)
        
        for obj in (left, right):
            if obj.width > col_w:
                obj.scale(col_w / max(1e-6, obj.width))
                
        x = (gap / 2.0) + (col_w / 2.0)
        left.move_to(LEFT * x)
        right.move_to(RIGHT * x)
        
        try:
            dy = left.get_top()[1] - right.get_top()[1]
            right.shift(UP * dy)
        except Exception: pass
        
        return VGroup(left, right)
    except Exception:
        return VGroup(left or VGroup(), right or VGroup())

def CaptionBlock(text, width=6.5, *, align='center'):
    try:
        caption = SafeText(str(text)[:100], font_size=28, color=GREY_A)
        caption.to_edge(DOWN, buff=0.6)
        return caption
    except Exception:
        return SafeText('')

def ExplainerPanel(lines=None, title='', items=None, **kwargs):
    try:
        if lines is None and items is not None: lines = list(items)
        if isinstance(lines, str): lines = [lines]
        lines = list(lines or [])
        elems = []
        if title: elems.append(SafeText(str(title), font_size=28))
        for ln in lines: elems.append(SafeText(str(ln), font_size=24))
        panel = VGroup(*elems)
        panel.arrange(DOWN, aligned_edge=LEFT, buff=0.2)
        bg = RoundedRectangle(width=max(6.0, panel.width+0.5), height=max(2.0, panel.height+0.3), corner_radius=0.1, fill_opacity=0.1)
        grp = VGroup(bg, panel)
        try: grp._kodisc_hud = True
        except Exception: pass
        try: panel.move_to(bg.get_center()).shift(LEFT*(bg.width/2 - panel.width/2 - 0.25))
        except Exception: pass
        try: grp.scale(_SIZE_SCALE)
        except Exception: pass
        return grp
    except Exception:
        return VGroup(SafeText('ExplainerPanel'))

def BulletedPanel(title='', items=None, **kwargs):
    try:
        items = items or []
        title_text = SafeText(str(title), font_size=28) if title else None
        bullets = [SafeText('• ' + str(it), font_size=24) for it in items]
        body = VGroup(*bullets)
        body.arrange(DOWN, aligned_edge=LEFT, buff=0.18)
        content = VGroup(*( [title_text] if title_text else [] ), body)
        content.arrange(DOWN, aligned_edge=LEFT, buff=0.25)
        pad_w = max(6.0, content.width + 0.6)
        pad_h = content.height + 0.6
        bg = RoundedRectangle(width=pad_w, height=pad_h, corner_radius=0.12, fill_opacity=0.12)
        grp = VGroup(bg, content)
        content.move_to(bg.get_center()).shift(LEFT*(bg.width/2 - content.width/2 - 0.25))
        try: grp._kodisc_hud = True
        except Exception: pass
        try: grp.scale(_SIZE_SCALE)
        except Exception: pass
        return grp
    except Exception:
        return SafeText('BulletedPanel')

class SafeForceDiagram(VGroup):
    def __init__(self, obj=None, **kwargs):
        try: super().__init__(**kwargs)
        except Exception: VGroup.__init__(self)
        rect = Square(side_length=1.0, color=GREY_B)
        try: rect.set_fill(opacity=0.1)
        except Exception: pass
        self.add(rect)
        self._origin = rect.get_center()
        
    def add_force(self, name, direction, magnitude=1.0, color=WHITE):
        try: length = 0.6 + 0.3*float(magnitude)
        except Exception: length = 0.8
        try: end = self._origin + length*direction
        except Exception: end = self._origin + RIGHT*length
        arr = Arrow(self._origin, end, color=color)
        lbl = SafeText(str(name), font_size=18).next_to(arr.get_end(), direction if isinstance(direction, np.ndarray) else RIGHT, buff=0.05)
        self.add(arr, lbl)
        return self

# --- Extended Visualization Components ---

def VectorField2D(func, x_range=None, y_range=None, color=BLUE, opacity=0.9, scale=0.25, **kwargs):
    try:
        x_range = x_range or [-3, 3, 0.8]
        y_range = y_range or [-2, 2, 0.8]
        xs = []
        ys = []
        x = x_range[0]
        while x <= x_range[1] + 1e-6:
            xs.append(x); x += abs(x_range[2])
        y = y_range[0]
        while y <= y_range[1] + 1e-6:
            ys.append(y); y += abs(y_range[2])
        grp = VGroup()
        for xv in xs:
            for yv in ys:
                p = np.array([xv, yv, 0.0])
                try:
                    v = func(xv, yv)
                except Exception:
                    try:
                        v = func(np.array([xv, yv]))
                    except Exception:
                        v = np.array([0.0, 0.0])
                try:
                    vx, vy = float(v[0]), float(v[1])
                except Exception:
                    vx, vy = 0.0, 0.0
                import math as _m
                norm = max(1e-6, _m.sqrt(vx*vx + vy*vy))
                u = np.array([vx/norm, vy/norm, 0.0])
                tip = p + u * scale
                arr = Arrow(p, tip, buff=0, stroke_opacity=float(opacity), color=color, max_tip_length_to_length_ratio=0.35)
                grp.add(arr)
        return grp
    except Exception:
        return VGroup()

def ForceField(func, **kwargs):
    try:
        return VectorField2D(func, **kwargs)
    except Exception:
        return VGroup()

class SlopeFieldClass(VGroup):
    """Class-based slope field implementation matching manim-kodisc-master."""
    def __init__(self, func, x_range=(-10, 10), y_range=(-10, 10), step_size=1, **kwargs):
        try:
            super().__init__(**kwargs)
            self.func = func
            self.x_range = x_range
            self.y_range = y_range
            self.step_size = step_size
            self.axes = self.get_axes()
            self.field = self.get_field()
            self.add(self.axes, self.field)
        except Exception:
            VGroup.__init__(self)

    def get_axes(self):
        try:
            axes = Axes(
                x_range=self.x_range,
                y_range=self.y_range,
                axis_config={"include_tip": False},
            )
            axes.center()
            return axes
        except Exception:
            return Axes()

    def get_field(self):
        try:
            # Try using ArrowVectorField if available
            try:
                # Robust wrapper for func to handle both lambda p: ... and lambda x, y: ...
                def safe_func(p):
                    # Try (x, y) first since LLMs commonly generate `lambda x, y: ...`
                    try:
                        return self.func(p[0], p[1])
                    except TypeError:
                        try:
                            # Try passing x (scalar) directly - original Kodisc behavior
                            return self.func(p[0])
                        except TypeError:
                            # Try passing point array
                            return self.func(p)
                    except Exception:
                        return 0  # Fallback to zero slope
                             
                f = lambda p: np.array([1, safe_func(p), 0])
                field = ArrowVectorField(
                    f,
                    x_range=[self.x_range[0], self.x_range[1], self.step_size],
                    y_range=[self.y_range[0], self.y_range[1], self.step_size]
                )
                
                field.set_opacity(0.5)
                field.set_color(WHITE)
                field.length_func = lambda norm: 0.1

                field.move_to(self.axes)
                field.fit_to_coordinate_system(self.axes)
                return field
            except (NameError, AttributeError):
                # Fallback to manual implementation
                return SlopeField(self.func, x_range=[self.x_range[0], self.x_range[1], self.step_size], 
                                y_range=[self.y_range[0], self.y_range[1], self.step_size])
        except Exception:
            return VGroup()

def SlopeField(func, x_range=None, y_range=None, color=GREY_A, opacity=0.9, length=0.35, axes_config=None, step_size=None, **kwargs):
    """
    Create a slope field visualization.
    
    Args:
        func: Function that takes (x, y) and returns slope (dy/dx) as a number.
              Can also accept a point array [x, y, z] for compatibility.
        x_range: [x_min, x_max, step] or [x_min, x_max] (step defaults to 0.5)
        y_range: [y_min, y_max, step] or [y_min, y_max] (step defaults to 0.5)
        step_size: Override step size for both x and y (if provided, ignores step in ranges)
        **kwargs: Additional styling options
    """
    try:
        x_range = x_range or [-3, 3, 0.6]
        y_range = y_range or [-2, 2, 0.6]
        
        # Handle step_size parameter (common LLM hallucination)
        if step_size is not None:
            try:
                step = float(step_size)
                # If x_range/y_range are 2-element, add step; if 3-element, replace step
                if len(x_range) == 2:
                    x_range = [x_range[0], x_range[1], step]
                elif len(x_range) == 3:
                    x_range = [x_range[0], x_range[1], step]
                if len(y_range) == 2:
                    y_range = [y_range[0], y_range[1], step]
                elif len(y_range) == 3:
                    y_range = [y_range[0], y_range[1], step]
            except Exception:
                pass
        
        # Normalize ranges to 3-element [min, max, step]
        if len(x_range) == 2:
            x_range = [x_range[0], x_range[1], 0.5]
        if len(y_range) == 2:
            y_range = [y_range[0], y_range[1], 0.5]
        
        try:
            ax_cfg = axes_config or {}
            axes = Axes(x_range=[x_range[0], x_range[1], 1], y_range=[y_range[0], y_range[1], 1], **ax_cfg)
        except Exception:
            axes = Axes()
        slope_lines = VGroup()
        xs = []
        ys = []
        x = x_range[0]
        while x <= x_range[1] + 1e-6:
            xs.append(x); x += abs(x_range[2])
        y = y_range[0]
        while y <= y_range[1] + 1e-6:
            ys.append(y); y += abs(y_range[2])
        for x0 in xs:
            for y0 in ys:
                try:
                    # Handle both func(x, y) and func([x, y, z]) signatures
                    try:
                        # Try calling as func(x, y) first (most common for LLM)
                        m = func(x0, y0)
                    except (TypeError, ValueError):
                        # Fallback: try calling as func([x, y, z])
                        try:
                            result = func(np.array([x0, y0, 0]))
                            # If result is array, extract slope
                            if isinstance(result, (list, tuple, np.ndarray)):
                                if len(result) >= 2:
                                    m = result[1] / max(1e-6, result[0]) if result[0] != 0 else 0
                                else:
                                    m = float(result[0]) if len(result) > 0 else 0
                            else:
                                m = float(result)
                        except (TypeError, ValueError):
                             # Fallback: try calling as func(x) - old Kodisc style
                             try:
                                 m = func(x0)
                             except Exception:
                                 m = 0
                        except Exception:
                            m = 0
                    
                    # Ensure m is a number
                    m = float(m) if not np.isnan(m) and np.isfinite(m) else 0
                    angle = np.arctan(m)
                    ln = Line(ORIGIN, RIGHT*length, color=color)
                    ln.rotate(angle).move_to([x0, y0, 0])
                    try: ln.set_stroke(opacity=opacity)
                    except Exception: pass
                    slope_lines.add(ln)
                except Exception:
                    pass
        return VGroup(axes, slope_lines)
    except Exception:
        return VGroup()

def Card(suit='Hearts', value=1, face_up=True, **kwargs):
    try:
        if suit is None:
            suit = 'Hearts'
        if value is None or str(value).strip() == "":
            value = 1
        # Create card body
        card_body = RoundedRectangle(width=1.2, height=1.8, corner_radius=0.1, 
                                   fill_color=WHITE, fill_opacity=0.9, 
                                   stroke_color=BLACK, stroke_width=2)
        
        if not face_up:
            # Card back - simple pattern
            back_pattern = SafeText('🂠', font_size=48, color=BLUE)
            return VGroup(card_body, back_pattern)
        
        # Suit symbols and colors
        suit_symbols = {
            'Hearts': ('♥', RED), 'HEARTS': ('♥', RED),
            'Diamonds': ('♦', RED), 'DIAMONDS': ('♦', RED),
            'Clubs': ('♣', BLACK), 'CLUBS': ('♣', BLACK),
            'Spades': ('♠', BLACK), 'SPADES': ('♠', BLACK)
        }
        
        symbol, color = suit_symbols.get(str(suit), ('?', BLACK))
        
        # Value text
        value_text = SafeText(str(value), font_size=24, color=color)
        value_text.move_to(card_body.get_corner(UL) + DOWN*0.3 + RIGHT*0.2)
        
        # Suit symbol
        suit_symbol = SafeText(symbol, font_size=20, color=color)
        suit_symbol.next_to(value_text, DOWN, buff=0.1)
        
        # Center symbol for face cards
        center_symbol = SafeText(symbol, font_size=36, color=color)
        center_symbol.move_to(card_body.get_center())
        
        # Bottom right (rotated)
        bottom_value = SafeText(str(value), font_size=16, color=color)
        bottom_suit = SafeText(symbol, font_size=14, color=color)
        bottom_group = VGroup(bottom_value, bottom_suit)
        bottom_group.arrange(UP, buff=0.05)
        bottom_group.rotate(PI)
        bottom_group.move_to(card_body.get_corner(DR) + UP*0.3 + LEFT*0.2)
        
        card = VGroup(card_body, value_text, suit_symbol, center_symbol, bottom_group)
        return card
    except Exception:
        # Fallback to simple rectangle with text
        try:
            rect = RoundedRectangle(width=1.2, height=1.8, fill_color=WHITE, 
                                 fill_opacity=0.8, stroke_color=BLACK)
            text = SafeText(f'{value}\n{suit}', font_size=16)
            return VGroup(rect, text)
        except Exception:
            return SafeText(f'{value} {suit}')

class CardSuit:
    HEARTS = 'Hearts'
    DIAMONDS = 'Diamonds'
    CLUBS = 'Clubs'
    SPADES = 'Spades'

def SafeCard(suit='Hearts', value=1, face_up=True, **kwargs):
    try:
        card = Card(suit, value, face_up=face_up, **kwargs)
        # Prefer VMobject results so cards can live inside VGroup safely.
        if isinstance(card, VMobject):
            return card
        if hasattr(card, 'submobjects'):
            vm_children = []
            try:
                vm_children = [sm for sm in (card.submobjects or []) if isinstance(sm, VMobject)]
            except Exception:
                vm_children = []
            if vm_children:
                return VGroup(*vm_children)
        # Last compatibility fallback: deterministic local VMobject card.
        return VGroup(
            RoundedRectangle(width=1.2, height=1.8, fill_color=WHITE, fill_opacity=0.8, stroke_color=BLACK),
            SafeText(f"{value} {suit}", font_size=16),
        )
    except Exception:
        try:
            # Last resort robust local fallback
            return VGroup(
                RoundedRectangle(width=1.2, height=1.8, fill_color=WHITE, fill_opacity=0.8, stroke_color=BLACK),
                SafeText(f"{value} {suit}", font_size=16),
            )
        except Exception:
            return VGroup()

def Flip(card, **kwargs):
    """Flip animation for cards matching manim-kodisc-master."""
    try:
        if hasattr(card, 'face_up'):
            card.face_up = not card.face_up
        def update(group, alpha):
            try:
                if hasattr(card, 'face_up') and card.face_up:
                    if hasattr(card, 'back'):
                        card.back.set_opacity(0)
                else:
                    if hasattr(card, 'back'):
                        card.back.set_opacity(1)
            except Exception:
                pass
        try:
            from manim import UpdateFromAlphaFunc
            return AnimationGroup([
                Rotate(card, PI, axis=np.array([0, 1, 0]), **kwargs),
                UpdateFromAlphaFunc(card, update, **kwargs)
            ], lag_ratio=0.5)
        except Exception:
            return Rotate(card, angle=PI, axis=UP, **kwargs)
    except Exception:
        return Rotate(card, angle=PI, **kwargs)

def SafeFlip(card, **kwargs):
    try:
        return Flip(card, **kwargs)
    except Exception:
        return Rotate(card, angle=PI, **kwargs)

class WebSVG(SVGMobject):
    """Load SVG from URLs or local paths."""
    def __init__(self, url: str, fallback_shape=None, **kwargs):
        try:
            self.url = url
            self.temp_file_path = None
            self.fallback_shape = fallback_shape
            
            # Download and save SVG content if URL
            if url.startswith("http://") or url.startswith("https://"):
                svg_path = self._download_svg()
                super().__init__(file_name=svg_path, **kwargs)
            else:
                # Local file path
                super().__init__(file_name=url, **kwargs)
                
        except Exception as e:
            logging.warning(f"WebSVG failed to load from {url}: {e}")
            # Fallback: create a simple shape if SVG loading fails
            if self.fallback_shape:
                # Copy properties from fallback shape
                super(SVGMobject, self).__init__(**kwargs)
                self.add(self.fallback_shape)
            else:
                # Default fallback: simple circle
                super(SVGMobject, self).__init__(**kwargs)
                fallback = Circle(radius=0.5, color=BLUE)
                self.add(fallback)
    
    def _download_svg(self) -> str:
        try:
            import tempfile
            import requests
            # Download the SVG content
            response = requests.get(self.url, timeout=30)
            response.raise_for_status()
            
            # Verify content type (optional, as some servers may not set correct MIME type)
            content_type = response.headers.get('content-type', '').lower()
            if content_type and 'svg' not in content_type and 'xml' not in content_type:
                # Check if content starts with SVG tag as fallback
                content_start = response.text.strip()[:100].lower()
                if not (content_start.startswith('<?xml') or content_start.startswith('<svg')):
                    raise ValueError(f"URL does not appear to contain SVG content. Content-Type: {content_type}")
            
            # Create a temporary file for the SVG content with a unique random name
            import random
            unique_id = random.randint(100000, 999999)
            temp_fd, temp_path = tempfile.mkstemp(suffix='.svg', prefix=f'web_svg_{unique_id}_')
            self.temp_file_path = temp_path
            
            try:
                # Write SVG content to temporary file
                with os.fdopen(temp_fd, 'w', encoding='utf-8') as temp_file:
                    temp_file.write(response.text)
                
                return temp_path
                
            except Exception as e:
                # Clean up file descriptor if writing fails
                try:
                    os.close(temp_fd)
                except:
                    pass
                raise e
                
        except requests.RequestException as e:
            raise requests.RequestException(f"Failed to download SVG from {self.url}: {str(e)}")
        except Exception as e:
            # Clean up temporary file if creation fails
            if self.temp_file_path and os.path.exists(self.temp_file_path):
                try:
                    os.unlink(self.temp_file_path)
                except:
                    pass
            raise e
    
    def __del__(self):
        """Clean up the temporary SVG file when the object is destroyed."""
        if hasattr(self, 'temp_file_path') and self.temp_file_path and os.path.exists(self.temp_file_path):
            try:
                os.unlink(self.temp_file_path)
            except:
                # Ignore errors during cleanup
                pass

def SafeWebSVG(path, **kwargs):
    try:
        return WebSVG(path, **kwargs)
    except Exception:
        return VGroup()

class PieChart(VGroup):
    def __init__(self, labels=None, values=None, colors=None, label_color=WHITE, radius=2.0, start_angle=-PI/2, stroke_color=WHITE, stroke_width=1, **kwargs):
        try:
            super().__init__(**kwargs)
        except Exception:
            VGroup.__init__(self)
        try:
            labels = list(labels or [])
            values = [float(v) for v in (values or [])]
            if not values or sum(abs(v) for v in values) <= 1e-8:
                values = [1.0]
                labels = labels[:1] if labels else ['1']
            total = sum(abs(v) for v in values) or 1.0
            if colors is None or len(colors) < len(values):
                palette = [BLUE, GREEN, RED, ORANGE, PURPLE, TEAL, PINK, YELLOW, GREY_B, GOLD]
                colors = (list(colors or []) + palette * len(values))[:len(values)]
            angle_acc = start_angle
            slices = VGroup()
            label_group = VGroup()
            try:
                TAU_CONST = TAU
            except Exception:
                TAU_CONST = 2*PI
            for i, v in enumerate(values):
                frac = abs(v) / total
                theta = frac * TAU_CONST
                if theta <= 1e-6:
                    continue
                wedge = None
                try:
                    wedge = AnnularSector(inner_radius=0.0, outer_radius=radius, angle=theta, start_angle=angle_acc, color=colors[i], fill_opacity=0.85, stroke_color=stroke_color, stroke_width=stroke_width)
                except Exception:
                    try:
                        wedge = Sector(radius=radius, angle=theta, start_angle=angle_acc, color=colors[i], fill_opacity=0.85, stroke_color=stroke_color, stroke_width=stroke_width)
                    except Exception:
                        try:
                            num_pts = max(8, int(theta/(PI/24)))
                            pts = [[0, 0, 0]]
                            for k in range(num_pts + 1):
                                a = angle_acc + theta * (k / max(1, num_pts))
                                pts.append([radius * np.cos(a), radius * np.sin(a), 0.0])
                            wedge = Polygon(*pts)
                            wedge.set_fill(color=colors[i], opacity=0.85)
                            wedge.set_stroke(color=stroke_color, width=stroke_width)
                        except Exception:
                            wedge = VGroup()
                slices.add(wedge)
                try:
                    mid = angle_acc + theta / 2.0
                    lab_text = labels[i] if i < len(labels) else f"{int(round(frac*100))}%"
                    lab = SafeText(str(lab_text), font_size=20, color=label_color)
                    lab.move_to(np.array([radius*0.6*np.cos(mid), radius*0.6*np.sin(mid), 0.0]))
                    label_group.add(lab)
                except Exception:
                    pass
                angle_acc += theta
            self.add(slices, label_group)
            self.slices = slices # Store for animation ref if needed
            self.label_group = label_group
        except Exception:
            self.add(SafeText('PieChart'))

    def get_labels(self):
        """Alias for label_group to prevent crashes."""
        return getattr(self, 'label_group', VGroup())

class PiChartClass(VGroup):
    """Class-based pie chart implementation matching manim-kodisc-master."""
    def __init__(self, data: dict, colors: list = None, show_labels=True, **kwargs):
        try:
            super().__init__(**kwargs)
            self.data = data
            self.colors = colors or [BLUE, GREEN, RED, ORANGE, PURPLE, TEAL, PINK, YELLOW]
            self.show_labels = show_labels
            self.create_pi_chart()
        except Exception:
            VGroup.__init__(self)
    
    def create_pi_chart(self):
        try:
            total = sum([value for key, value in self.data.items()])
            angle = 0
            index = 0
            for key, value in self.data.items():
                color = self.colors[index % len(self.colors)] if self.colors else BLUE
                try:
                    sector = Sector(
                        arc_center=ORIGIN,
                        start_angle=angle,
                        angle=value/total*TAU,
                        fill_color=color,
                        fill_opacity=1,
                        stroke_width=0
                    )
                except Exception:
                    # Fallback to AnnularSector if Sector not available
                    try:
                        sector = AnnularSector(
                            inner_radius=0.0,
                            outer_radius=2.0,
                            start_angle=angle,
                            angle=value/total*TAU,
                            fill_color=color,
                            fill_opacity=1,
                            stroke_width=0
                        )
                    except Exception:
                        sector = VGroup()

                if self.show_labels:
                    outward_direction = rotate_vector(RIGHT, angle + value/total*TAU/2)
                    label = SafeMathTex(f"{key} ({value})", color=color).scale(0.5)
                    label.next_to(sector.get_center() + outward_direction*0.5, outward_direction)
                    self.add(label)

                self.add(sector)
                angle += value/total*TAU
                index += 1
        except Exception:
            pass

def PiChart(data=None, labels=None, values=None, colors=None, **kwargs):
    """Function wrapper for pie chart - supports both dict and separate labels/values."""
    try:
        if data is not None and isinstance(data, dict):
            # Use class-based implementation for dict input
            return PiChartClass(data, colors=colors, **kwargs)
        elif labels is not None and values is not None:
            # Convert to dict format for class-based implementation
            data_dict = {str(labels[i]): values[i] for i in range(min(len(labels), len(values)))}
            return PiChartClass(data_dict, colors=colors, **kwargs)
        else:
            # Fallback to PieChart for other cases
            return PieChart(labels=labels, values=values, colors=colors, **kwargs)
    except Exception:
        return SafeText('PiChart')

def SafePiChart(data, **kwargs):
    try:
        return PiChart(data, **kwargs)
    except Exception:
        return SafeText('PiChart')

def SafeSlopeField(func, **kwargs):
    try:
        return SlopeField(func, **kwargs)
    except Exception:
        return SafeText('SlopeField')

def SafeExplainerPanel(lines, **kwargs):
    try:
        return ExplainerPanel(lines, **kwargs)
    except Exception:
        return SafeText('ExplainerPanel')

def Safe3DSurface(func, u_range=None, v_range=None, **kwargs):
    try:
        if u_range is None: u_range = [-2, 2]
        if v_range is None: v_range = [-2, 2]
        return Surface(func, u_range=u_range, v_range=v_range, **kwargs)
    except Exception:
        try:
            return SafeParametricSurface(func, u_range=u_range, v_range=v_range, **kwargs)
        except Exception:
            return Safe3DObject('sphere')

def Safe3DAxes(x_range=None, y_range=None, z_range=None, **kwargs):
    try:
        if x_range is None: x_range = [-3, 3, 1]
        if y_range is None: y_range = [-3, 3, 1]
        if z_range is None: z_range = [-3, 3, 1]
        return ThreeDAxes(x_range=x_range, y_range=y_range, z_range=z_range, **kwargs)
    except Exception:
        try:
            return Axes(x_range=x_range or [-3, 3, 1], y_range=y_range or [-3, 3, 1])
        except Exception:
            return VGroup()

def Safe3DObject(obj_type='cube', **kwargs):
    try:
        if obj_type == 'sphere':
            return Sphere(**kwargs)
        elif obj_type == 'cube':
            return Cube(**kwargs)
        elif obj_type == 'cylinder':
            return Cylinder(**kwargs)
        elif obj_type == 'cone':
            return Cone(**kwargs)
        else:
            return Cube(**kwargs)
    except Exception:
        try:
            return Sphere(radius=0.8)
        except Exception:
            return VGroup()

def SafeCube(**kwargs):
    try:
        cube = Cube(**kwargs)
        if not hasattr(cube, 'get_vertices'):
            def get_vertices_fallback():
                try:
                    return cube.points
                except Exception:
                    return []
            cube.get_vertices = get_vertices_fallback
        return cube
    except Exception:
        return VGroup()

def SafeSphere(**kwargs):
    try:
        if 'resolution' not in kwargs:
            try: kwargs['resolution'] = (12, 12)
            except Exception: pass
        return Sphere(**kwargs)
    except Exception:
        return VGroup()

def SafeCylinder(**kwargs):
    try:
        if 'resolution' not in kwargs:
            try: kwargs['resolution'] = 12
            except Exception: pass
        return Cylinder(**kwargs)
    except Exception:
        return VGroup()

def SafeCone(**kwargs):
    try:
        if 'resolution' not in kwargs:
            try: kwargs['resolution'] = 12
            except Exception: pass
        return Cone(**kwargs)
    except Exception:
        return VGroup()

def SafeParametricSurface(func, u_range=None, v_range=None, **kwargs):
    try:
        if not _3D_AVAILABLE:
            return Safe3DObject('sphere')
        
        if u_range is None: u_range = [-2, 2]
        if v_range is None: v_range = [-2, 2]
        
        _optimize_3d_performance()
        
        if 'resolution' not in kwargs:
            try:
                _res = int((os.getenv('KODISC_SURFACE_RES') or '12'))
            except Exception:
                _res = 12
            kwargs['resolution'] = (max(4,_res), max(4,_res))
        if 'fill_opacity' not in kwargs:
            kwargs['fill_opacity'] = 0.7
        if 'stroke_width' not in kwargs:
            kwargs['stroke_width'] = 0.5
        
        surface = ParametricSurface(func, u_range=u_range, v_range=v_range, **kwargs)
        
        if _setup_3d_scene_if_needed():
            try:
                surface.scale(0.8)
            except Exception:
                pass
        
        return surface
    except Exception:
        return Safe3DObject('sphere')

try:
    ParametricSurface
except NameError:
    ParametricSurface = SafeParametricSurface


# --- SafeParametricFunction: Fix LLM-generated 2D tuple returns ---
# LLMs frequently write: ParametricFunction(lambda t: (x_expr, y_expr), ...)
# But Manim requires: ParametricFunction(lambda t: np.array([x, y, 0]))
# This wrapper auto-corrects the return value to always be a 3D numpy array.

_ParametricFunctionOriginal = ParametricFunction

def SafeParametricFunction(func, *args, **kwargs):
    """Safe wrapper for ParametricFunction that auto-fixes 2D tuple returns to 3D numpy arrays."""
    try:
        # Wrap the function to ensure it returns a proper 3D numpy array
        def _safe_func(t):
            try:
                result = func(t)
                # If result is a tuple or list of 2 elements, add z=0
                if isinstance(result, (tuple, list)):
                    if len(result) == 2:
                        return np.array([float(result[0]), float(result[1]), 0.0])
                    elif len(result) == 3:
                        return np.array([float(result[0]), float(result[1]), float(result[2])])
                    else:
                        return np.array([float(result[0]) if len(result) > 0 else 0.0,
                                        float(result[1]) if len(result) > 1 else 0.0,
                                        0.0])
                # If result is already a numpy array
                if isinstance(result, np.ndarray):
                    if result.shape == (2,) or (len(result.shape) == 1 and result.shape[0] == 2):
                        return np.array([float(result[0]), float(result[1]), 0.0])
                    if result.shape == (3,) or (len(result.shape) == 1 and result.shape[0] == 3):
                        return result.astype(float)
                    # Flatten any weird shapes
                    flat = result.flatten()
                    if len(flat) >= 3:
                        return np.array([float(flat[0]), float(flat[1]), float(flat[2])])
                    elif len(flat) == 2:
                        return np.array([float(flat[0]), float(flat[1]), 0.0])
                # If it's a scalar, treat as y with t as x
                if isinstance(result, (int, float)):
                    return np.array([float(t), float(result), 0.0])
                return np.array([float(t), 0.0, 0.0])
            except Exception:
                return np.array([float(t), 0.0, 0.0])
        
        return _ParametricFunctionOriginal(_safe_func, *args, **kwargs)
    except Exception as e:
        logging.warning(f"SafeParametricFunction failed: {e}")
        # Fallback: simple line
        try:
            t_range = kwargs.get('t_range', args[0] if args else [0, 1])
            if isinstance(t_range, (list, tuple)) and len(t_range) >= 2:
                return Line(
                    np.array([float(t_range[0]), 0, 0]),
                    np.array([float(t_range[1]), 0, 0]),
                    color=kwargs.get('color', WHITE)
                )
        except Exception:
            pass
        return VGroup()

# Monkey-patch ParametricFunction to use the safe version
try:
    import manim as _manim_mod
    _manim_mod.ParametricFunction = SafeParametricFunction
    ParametricFunction = SafeParametricFunction
except Exception:
    pass


_SurfaceOriginal = Surface if 'Surface' in globals() else None

def SafeSurface(*args, **kwargs):
    try:
        if 'resolution' not in kwargs:
            try:
                _res = int((os.getenv('KODISC_SURFACE_RES') or '12'))
            except Exception:
                _res = 12
            kwargs['resolution'] = (max(4,_res), max(4,_res))
        if 'fill_opacity' not in kwargs:
            kwargs['fill_opacity'] = 0.7
        if 'stroke_width' not in kwargs:
            kwargs['stroke_width'] = 0.5
        if _SurfaceOriginal is not None:
            return _SurfaceOriginal(*args, **kwargs)
        try:
            return Surface(*args, **kwargs)
        except Exception:
            return Safe3DObject('sphere')
    except Exception:
        return Safe3DObject('sphere')

# Compatibility stubs for tutorial components
try:
    TexturedSurface
except NameError:
    class TexturedSurface(VGroup):
        def __init__(self, uv_surface=None, image_file=None, dark_image_file=None, **kwargs):
            try:
                super().__init__(**kwargs)
            except Exception:
                VGroup.__init__(self)
            try:
                base = uv_surface if uv_surface is not None else Sphere(radius=1.0)
                if isinstance(image_file, str) and image_file.lower() == 'grid':
                    try:
                        plane = NumberPlane()
                        plane.set_stroke(opacity=0.3)
                        self.add(plane)
                    except Exception:
                        pass
                if hasattr(base, 'set_fill'):
                    try: base.set_fill(opacity=0.9)
                    except Exception: pass
                self.add(base)
            except Exception:
                try:
                    self.add(Sphere(radius=0.8))
                except Exception:
                    self.add(VGroup())

try:
    TrueDot
except NameError:
    class TrueDot(Dot):
        def __init__(self, center=ORIGIN, radius=0.08, color=WHITE, glow_factor=1.0, **kwargs):
            try:
                super().__init__(point=center, radius=radius, color=color, **kwargs)
            except Exception:
                Dot.__init__(self, center)
            try:
                self.set_fill(color=color, opacity=0.95)
            except Exception:
                pass

def rotate_vector(vector, angle, axis=OUT):
    try:
        v = np.array(vector, dtype=float).reshape(3,)
        ax = np.array(axis, dtype=float).reshape(3,)
        n = np.linalg.norm(ax)
        if n == 0: ax = np.array([0.0, 0.0, 1.0])
        else: ax = ax / n
        a = float(angle)
        K = np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]], dtype=float)
        I = np.eye(3)
        R = I + np.sin(a)*K + (1-np.cos(a))*(K@K)
        return (R @ v).reshape(3,)
    except Exception:
        return vector

def always_rotate(mobject, angle=0.5*DEGREES, axis=OUT):
    try:
        mobject.add_updater(lambda m, dt: m.rotate(float(angle) * max(0.0, float(dt)) * 60.0, axis=axis))
    except Exception:
        pass
    return mobject

# --- Additional Components from manim-kodisc-master ---

def _normalize_rot_axis(axis):
    """Normalize common axis inputs to either x- or y-axis revolution."""
    try:
        if isinstance(axis, str):
            s = axis.strip().lower()
            if s in {"x", "x-axis", "x_axis", "horizontal", "right", "left"}:
                return np.array([1.0, 0.0]), "x"
            if s in {"y", "y-axis", "y_axis", "vertical", "up", "down"}:
                return np.array([0.0, 1.0]), "y"
            return np.array([1.0, 0.0]), "x"

        arr = np.array(axis if axis is not None else [1.0, 0.0], dtype=float).reshape(-1)
        if arr.size >= 3:
            # Prefer principal-axis interpretation for stability.
            if abs(float(arr[1])) > abs(float(arr[0])):
                return np.array([0.0, 1.0]), "y"
            return np.array([1.0, 0.0]), "x"
        if arr.size == 2:
            if np.linalg.norm(arr) < 1e-8:
                return np.array([1.0, 0.0]), "x"
            arr = arr / np.linalg.norm(arr)
            if abs(float(arr[1])) > abs(float(arr[0])):
                return np.array([0.0, 1.0]), "y"
            return np.array([1.0, 0.0]), "x"
    except Exception:
        pass
    return np.array([1.0, 0.0]), "x"


def _normalize_rot_x_range(x_range):
    try:
        if isinstance(x_range, (list, tuple, np.ndarray)) and len(x_range) >= 2:
            a = float(x_range[0])
            b = float(x_range[1])
            if abs(b - a) < 1e-9:
                b = a + 1.0
            lo, hi = (a, b) if a < b else (b, a)
            return [lo, hi]
    except Exception:
        pass
    return [-2.0, 2.0]


class RotatingFunction(VGroup):
    """Create a robust solid-of-revolution object from a 2D function."""

    def __init__(self, func, axis=[1, 0], color=BLUE, opacity=0.5, x_range=[-1, 1], **kwargs):
        try:
            super().__init__(**kwargs)
            self.func = func if callable(func) else (lambda x: 0.0)
            self.x_range = _normalize_rot_x_range(x_range)
            self.axis, self.axis_kind = _normalize_rot_axis(axis)

            x0, x1 = float(self.x_range[0]), float(self.x_range[1])

            def _safe_eval(xv):
                try:
                    yv = self.func(float(xv))
                    yv = float(np.real(yv))
                    if not np.isfinite(yv):
                        return 0.0
                    return yv
                except Exception:
                    return 0.0

            try:
                xs = np.linspace(x0, x1, 9)
                ys = [abs(_safe_eval(xx)) for xx in xs]
                y_span = max(1.0, max(ys) * 1.2) if ys else 3.0
            except Exception:
                y_span = 3.0

            x_step = max(0.5, (x1 - x0) / 4.0)
            y_step = max(0.5, y_span / 3.0)
            self.axes = ThreeDAxes(
                x_range=[x0, x1, x_step],
                y_range=[-y_span, y_span, y_step],
                z_range=[-y_span, y_span, y_step],
                axis_config={"stroke_width": 1.5},
            )

            self.graph = self.axes.plot(lambda x: _safe_eval(x), x_range=[x0, x1], color=color)
            self.angle_tracker = ValueTracker(0.0)

            if self.axis_kind == "y":
                self.surface_function = lambda u, v: np.array(
                    [u * np.cos(v), _safe_eval(u), u * np.sin(v)]
                )
            else:
                self.surface_function = lambda u, v: np.array(
                    [u, _safe_eval(u) * np.cos(v), _safe_eval(u) * np.sin(v)]
                )

            self.surface = always_redraw(
                lambda: SafeParametricSurface(
                    self.surface_function,
                    u_range=[x0, x1],
                    v_range=[0, max(0.01, float(self.angle_tracker.get_value()))],
                    resolution=(12, 24),
                    fill_opacity=float(opacity),
                    fill_color=color,
                    stroke_width=0,
                    checkerboard_colors=False,
                )
            )

            self.add(self.axes, self.graph, self.surface)
            try:
                self.scale(0.9)
            except Exception:
                pass
        except Exception as e:
            logging.warning(f"RotatingFunction initialization failed: {e}")
            VGroup.__init__(self)

    def rotate(self, angle=2 * PI):
        try:
            return self.angle_tracker.animate.set_value(float(angle))
        except Exception:
            return Wait(0.1)


def SafeRotatingFunction(func, axis=[1, 0], color=BLUE, opacity=0.5, x_range=[-1, 1], **kwargs):
    try:
        kw = dict(kwargs or {})
        axis = kw.pop("rotation_axis", kw.pop("about_axis", axis))
        if "x_range" in kw:
            x_range = kw.pop("x_range")
        if "domain" in kw:
            x_range = kw.pop("domain")
        if "u_range" in kw:
            x_range = kw.pop("u_range")
        x_min = kw.pop("x_min", None)
        x_max = kw.pop("x_max", None)
        if x_min is not None and x_max is not None:
            x_range = [x_min, x_max]
        return RotatingFunction(func, axis=axis, color=color, opacity=opacity, x_range=x_range, **kw)
    except Exception:
        return VGroup()

class WebImage(ImageMobject):
    """Load images from URLs."""
    def __init__(self, url, **kwargs):
        try:
            self.url = url
            arr = self.load_image()
            super().__init__(arr, **kwargs)
        except Exception as e:
            logging.warning(f"WebImage failed to load {url}: {e}")
            # Create a fallback text object instead
            try:
                from PIL import Image
                import requests
                from io import BytesIO
                fallback = SafeText(f"Image Load Failed\n{url[:50]}...", font_size=24, color=YELLOW)
                # Convert to numpy array for ImageMobject compatibility
                arr = np.zeros((100, 200, 3), dtype=np.uint8)  # Black placeholder
                super().__init__(arr, **kwargs)
            except Exception:
                VGroup.__init__(self)

    def load_image(self):
        try:
            import requests
            from io import BytesIO
            from PIL import Image
            # Add headers to mimic browser request
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            
            response = requests.get(self.url, headers=headers, timeout=10)
            response.raise_for_status()  # Raise exception for bad status codes
            
            # Validate content type
            content_type = response.headers.get('content-type', '')
            if not content_type.startswith('image/'):
                raise ValueError(f"Invalid content type: {content_type}")
            
            image = Image.open(BytesIO(response.content))
            
            # Convert to RGB if necessary
            if image.mode != 'RGB':
                image = image.convert('RGB')
                
            np_array = np.array(image)
            return np_array
        except Exception as e:
            logging.warning(f"WebImage.load_image failed: {e}")
            raise

def SafeWebImage(url, **kwargs):
    try:
        return WebImage(url, **kwargs)
    except Exception:
        return VGroup()

class ParticleSimulation(VGroup):
    """Particle simulation with temperature control."""
    def __init__(self, container_dimensions=(1, 1), n_particles=100, temp=273, particle_colors=[BLUE, WHITE, RED], **kwargs):
        try:
            super().__init__(**kwargs)
            self.container_dimensions = container_dimensions
            self.container = Rectangle(width=container_dimensions[0] + 0.2, height=container_dimensions[1] + 0.2, stroke_width=1)
            self.container.shift(RIGHT * 0.5 + UP * 0.5)
            self.add(self.container)

            self.particles = []
            self.temp = temp
            for i in range(n_particles):
                col = particle_colors[i % len(particle_colors)]
                particle = Dot(radius=0.05, color=col)
                pos = np.array([np.random.rand() * container_dimensions[0] * 0.5, np.random.rand() * container_dimensions[1] * 0.5, 0])
                particle.move_to(np.array([pos[0] + (self.container.get_center()[0] - (self.container_dimensions[0] / 4)), pos[1] + (self.container.get_center()[1] - (self.container_dimensions[1] / 4)), 0]))
                self.particles.append({
                    "particle": particle,
                    "pos": pos,
                    "velocity": [np.random.rand() for _ in range(2)]
                })
                self.add(particle)
        except Exception as e:
            logging.warning(f"ParticleSimulation initialization failed: {e}")
            VGroup.__init__(self)

    def update_particles(self, dt=1 / _cfg.frame_rate):
        try:
            for particle in self.particles:
                pos = particle["pos"]
                velocity = particle["velocity"]
                for i in range(2):
                    pos[i] += velocity[i] * dt * (self.temp / 273 / 2)
                    if pos[i] <= 0 or pos[i] >= self.container_dimensions[i]:
                        velocity[i] *= -1
                particle["pos"] = pos
                particle["velocity"] = velocity
                particle["particle"].move_to(np.array([pos[0] + (self.container.get_center()[0] - (self.container_dimensions[0] / 2)), pos[1] + (self.container.get_center()[1] - (self.container_dimensions[1] / 2)), 0]))
        except Exception:
            pass

    def set_temp(self, temp):
        try:
            self.temp = temp
        except Exception:
            pass

def SafeParticleSimulation(container_dimensions=(1, 1), n_particles=100, temp=273, particle_colors=[BLUE, WHITE, RED], **kwargs):
    try:
        return ParticleSimulation(container_dimensions, n_particles, temp, particle_colors, **kwargs)
    except Exception:
        return VGroup()

class ForceDiagram(VGroup):
    """Force diagram for physics visualizations."""
    def __init__(self, object, **kwargs):
        try:
            super().__init__(**kwargs)
            self.forces = []
            self.object = object
            self.force_arrows = VGroup()
            self.add(self.force_arrows)
        except Exception:
            VGroup.__init__(self)

    def add_force(self, magnitude, angle, text="", text_side=RIGHT, equal_length=False):
        try:
            group = VGroup()
            force = magnitude * np.array([np.cos(angle), np.sin(angle), 0])
            arrow = SafeArrow(
                start=self.object.get_center(),
                end=self.object.get_center() + force,
                buff=0,
            )

            if equal_length:
                midpoint = (arrow.get_start() + arrow.get_end()) / 2
                line = SafeLine(
                    start=midpoint + 0.1 * np.array([np.sin(angle), -np.cos(angle), 0]),
                    end=midpoint - 0.1 * np.array([np.sin(angle), -np.cos(angle), 0]),
                    color=WHITE
                )
                group.add(line)

            label = SafeMathTex(text).next_to(arrow, text_side)
            self.forces.append({
                "vector": force,
                "label": label
            })
            self.force_arrows.add(arrow)

            group.add(arrow, label)
            self.add(group)
            return group
        except Exception:
            return VGroup()

    def remove_force(self, index):
        try:
            self.forces.pop(index)
            self.force_arrows.remove(self.force_arrows[index])
        except Exception:
            pass

def SafeForceDiagramWrapper(obj=None, **kwargs):
    """Wrapper for ForceDiagram compatibility."""
    try:
        if obj is None:
            obj = Square(side_length=1.0, color=GREY_B)
        return ForceDiagram(obj, **kwargs)
    except Exception:
        return SafeForceDiagram(obj, **kwargs)

class SVGPanel(VGroup):
    """Safe SVG loader using WebSVG if available, falls back to SVGMobject."""
    def __init__(self, url_or_path: str, scale_factor: float = 0.9, **kwargs):
        try:
            super().__init__(**kwargs)
            svg = None
            try:
                if (url_or_path.startswith("http://") or url_or_path.startswith("https://")):
                    svg = WebSVG(url_or_path)
                else:
                    svg = SafeSVGMobject(url_or_path)
            except Exception:
                svg = VGroup()
            if svg is None:
                svg = VGroup()
            svg.scale(scale_factor)
            panel = RoundedRectangle(
                width=max(3.5, svg.width + 0.6),
                height=max(2.2, svg.height + 0.6),
                color=GREY_B,
                fill_color=BLACK,
                fill_opacity=0.12,
                stroke_width=1,
            )
            group = VGroup(panel, svg)
            try:
                group.arrange(direction=RIGHT, buff=0.0)
            except Exception:
                pass
            self.add(group)
        except Exception:
            VGroup.__init__(self)

def SafeSVGPanel(url_or_path: str, scale_factor: float = 0.9, **kwargs):
    try:
        return SVGPanel(url_or_path, scale_factor, **kwargs)
    except Exception:
        return VGroup()

class StepBadge(VGroup):
    """Small numbered badge for step-by-step flows."""
    def __init__(self, number: int, color=YELLOW, **kwargs):
        try:
            super().__init__(**kwargs)
            circ = Circle(radius=0.25, color=color, fill_color=color, fill_opacity=0.9, stroke_width=0)
            label = SafeText(str(number), font_size=24, color=BLACK)
            label.move_to(circ.get_center())
            self.add(circ, label)
        except Exception:
            VGroup.__init__(self)

def SafeStepBadge(number: int, color=YELLOW, **kwargs):
    try:
        return StepBadge(number, color, **kwargs)
    except Exception:
        return VGroup()

class HUDText(VGroup):
    """Heads-up display text near the top; good for subtitles / hints."""
    def __init__(self, text: str, font_size: int = 28, **kwargs):
        try:
            super().__init__(**kwargs)
            box = RoundedRectangle(width=6.6, height=0.9, corner_radius=0.2, color=GREY_B, fill_color=BLACK, fill_opacity=0.18)
            label = SafeText(str(text), font_size=font_size)
            label.move_to(box.get_center())
            self.add(box, label)
        except Exception:
            VGroup.__init__(self)

def SafeHUDText(text: str, font_size: int = 28, **kwargs):
    try:
        return HUDText(text, font_size, **kwargs)
    except Exception:
        return VGroup()

def layout_title_and_panel(title_text: str, lines):
    """Convenience layout: Title at top, explainer panel on left."""
    try:
        title = SafeTitle(title_text)
        panel = ExplainerPanel(lines)
        panel.to_edge(LEFT).shift(DOWN * 1.0)
        return VGroup(title, panel)
    except Exception:
        return VGroup()

class BetterPolygon(Polygon):
    """Enhanced polygon with angle and point labeling capabilities."""
    def __init__(self, *vertices, **kwargs):
        try:
            self.angles = []
            super().__init__(*vertices, **kwargs)
        except Exception:
            Polygon.__init__(self, *vertices, **kwargs)

    def get_points(self, point_labels=None, label_size: int = 24):
        try:
            self.points = []
            vertices = self.get_vertices()
            for i, vertex in enumerate(vertices):
                label = point_labels[i] if point_labels and i < len(point_labels) else None
                point = self.get_point(vertex, label, label_size)
                self.points.append(point)
            
            return VGroup(*self.points)
        except Exception:
            return VGroup()

    def get_point(self, vertex, label=None, label_size: int = 24):
        try:
            dot = Dot(point=vertex, radius=0.08, color=WHITE)
            group = VGroup(dot)
            if label:
                text = SafeMathTex(str(label), font_size=label_size, color=WHITE)
                text.next_to(dot, UP, buff=0.15)
                group.add(text)
            return group
        except Exception:
            return Dot(point=vertex)

    def get_angles(self, angle_labels=None, radius: float = 0.5, label_size: int = 24, label_as_angle=False):
        try:
            self.angles = []
            vertices = self.get_vertices()
            num_vertices = len(vertices)
            for i in range(num_vertices):
                label = angle_labels[i] if angle_labels and i < len(angle_labels) else None
                angle = self.get_angle(i, label, radius, label_size, label_as_angle)
                self.angles.append(angle)
            
            return VGroup(*self.angles)
        except Exception:
            return VGroup()
    
    def get_angle(self, index: int, label=None, radius: float = 0.5, label_size: int = 24, label_as_angle=False):
        try:
            vertices = self.get_vertices()
            num_vertices = len(vertices)
            
            p1 = vertices[(index - 1) % num_vertices]
            p2 = vertices[index]
            p3 = vertices[(index + 1) % num_vertices]

            v1 = p1 - p2
            v2 = p3 - p2
            v1_unit = v1 / max(1e-6, np.linalg.norm(v1))
            v2_unit = v2 / max(1e-6, np.linalg.norm(v2))

            angle1 = np.arctan2(v1[1], v1[0])
            angle2 = np.arctan2(v2[1], v2[0])
            
            interior_angle = (angle2 - angle1) % (2 * PI)
            
            if interior_angle > PI:
                interior_angle = 2 * PI - interior_angle
                angle1, angle2 = angle2, angle1

            is_right_angle = abs(interior_angle - PI/2) < 0.01
            
            angle_marker = VGroup()
            
            if is_right_angle:
                right_angle_size = radius * 0.7
                
                # Calculate points for the right angle marker
                point1 = p2 + right_angle_size * v1_unit
                point2 = p2 + right_angle_size * v2_unit
                corner = p2 + right_angle_size * (v1_unit + v2_unit)
                
                # Create the L-shaped marker
                line1 = SafeLine(point1, corner, color=WHITE)
                line2 = SafeLine(corner, point2, color=WHITE)
                
                angle_marker.add(line1, line2)
            else:
                arc = Arc(
                    radius=radius,
                    start_angle=angle1,
                    angle=interior_angle,
                    arc_center=p2,
                    color=WHITE
                )
                angle_marker.add(arc)
            
            if label or label_as_angle:
                mid_angle = angle1 + interior_angle / 2
                label_pos = p2 + 1.75 * radius * np.array([
                    np.cos(mid_angle),
                    np.sin(mid_angle),
                    0
                ])

                content = f"{int(np.degrees(interior_angle))}" if label_as_angle else str(label)
                text = SafeMathTex(content, color=self.get_color(), font_size=label_size)
                text.move_to(label_pos)
                angle_marker.add(text)
            
            return angle_marker
        except Exception:
            return VGroup()
    
    def get_side_labels(self, labels, label_size: int = 24):
        try:
            vertices = self.get_vertices()
            num_vertices = len(vertices)
            
            side_labels = VGroup()
            for i in range(num_vertices):
                p1 = vertices[i]
                p2 = vertices[(i + 1) % num_vertices]
                
                mid_point = (p1 + p2) / 2
                outward_normal = np.array([-(p2[1] - p1[1]), p2[0] - p1[0], 0])
                outward_normal /= max(1e-6, np.linalg.norm(outward_normal))
                mid_point -= 0.5 * outward_normal
                
                content = labels[i] if labels and i < len(labels) else f"l_{i}"
                text = SafeMathTex(content, color=self.get_color(), font_size=label_size)
                text.move_to(mid_point)
                side_labels.add(text)
            
            return side_labels
        except Exception:
            return VGroup()
    
    def get_start_angle(self, p1, p2):
        try:
            v1 = p1 - p2
            return np.arctan2(v1[1], v1[0])
        except Exception:
            return 0

def SafeBetterPolygon(*vertices, **kwargs):
    try:
        return BetterPolygon(*vertices, **kwargs)
    except Exception:
        return VGroup()

class BetterRegularPolygon(BetterPolygon):
    """Enhanced regular polygon with angle and point labeling capabilities."""
    def __init__(self, n: int, **kwargs):
        try:
            self.n = n
            regular_polygon = RegularPolygon(n=n, **kwargs).scale(2)
            super().__init__(*regular_polygon.get_vertices(), **kwargs)
        except Exception:
            BetterPolygon.__init__(self, *[np.array([1, 0, 0]), np.array([0, 1, 0]), np.array([-1, 0, 0])], **kwargs)

def SafeBetterRegularPolygon(n: int, **kwargs):
    try:
        return BetterRegularPolygon(n, **kwargs)
    except Exception:
        return VGroup()


# --- CHEMISTRY COMPONENTS ---

class Atom(VGroup):
    """
    Represents an atom with a label and color.
    """
    def __init__(self, element_symbol="C", color=GREY, radius=0.4, label_color=WHITE, **kwargs):
        super().__init__(**kwargs)
        self.element_symbol = element_symbol
        self.color = color
        self.radius = radius
        
        self.circle = Circle(radius=radius, color=color, fill_opacity=1, stroke_color=WHITE, stroke_width=2)
        self.label = Text(element_symbol, font_size=int(radius * 100), color=label_color)
        self.label.move_to(self.circle.get_center())
        
        self.add(self.circle, self.label)

class Bond(Line):
    """
    Represents a chemical bond between two atoms.
    """
    def __init__(self, atom1, atom2, color=WHITE, width=4, **kwargs):
        start = atom1.get_center()
        end = atom2.get_center()
        # Adjust start/end to be on the surface of the atoms
        v = end - start
        dist = np.linalg.norm(v)
        if dist > 0:
            u = v / dist
            start = start + u * atom1.radius
            end = end - u * atom2.radius
            
        super().__init__(start, end, color=color, stroke_width=width, **kwargs)
        self.set_z_index(-1) # Bonds behind atoms

class Molecule(VGroup):
    """
    Container for atoms and bonds.
    """
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.atoms = VGroup()
        self.bonds = VGroup()
        self.add(self.bonds, self.atoms)

    def add_atom(self, atom):
        self.atoms.add(atom)
        self.add(atom)
        return atom

    def add_bond(self, atom1, atom2, color=WHITE):
        bond = Bond(atom1, atom2, color=color)
        self.bonds.add(bond)
        self.add(bond)
        return bond

# --- ASTRONOMY COMPONENTS WRAPPERS ---
try:
    import manim_Astronomy
    # Import main modules to trigger their internal imports if needed
    import manim_Astronomy.stellar_objects
    
    from manim_Astronomy.stellar_objects import Star as _StarOrig
    from manim_Astronomy.stellar_objects import Planet as _PlanetOrig
    from manim_Astronomy.stellar_objects import HubbleSpaceTelescope as _HSTOrig
    from manim_Astronomy.stellar_objects import JamesWebbSpaceTelescope as _JWSTOrig
    from manim_Astronomy.stellar_objects import SpaceTimeFabric as _STFOrig

    def SafeStar(*args, **kwargs):
        return _safe_call(_StarOrig, *args, **kwargs) or VGroup()

    def SafePlanet(*args, **kwargs):
        return _safe_call(_PlanetOrig, *args, **kwargs) or VGroup()

    def SafeHubble(*args, **kwargs):
        return _safe_call(_HSTOrig, *args, **kwargs) or VGroup()

    def SafeJWST(*args, **kwargs):
        return _safe_call(_JWSTOrig, *args, **kwargs) or VGroup()
        
    def SafeSpaceTimeFabric(*args, **kwargs):
        return _safe_call(_STFOrig, *args, **kwargs) or VGroup()
        
except ImportError:
    # Fallback placeholders if vendors missing
    def SafeStar(*args, **kwargs): return Dot(color=YELLOW, radius=0.5)
    def SafePlanet(*args, **kwargs): return Dot(color=BLUE, radius=0.2)
    def SafeHubble(*args, **kwargs): return Square(color=GREY)
    def SafeJWST(*args, **kwargs): return Hexagon(color=GOLD)
    def SafeSpaceTimeFabric(*args, **kwargs): return NumberPlane()

# --- PHYSICS & EDU COMPONENTS WRAPPERS ---
# Preserve the robust local TwoColumnLayout implementation defined above.
_LocalTwoColumnLayout = TwoColumnLayout

try:
    import manim_kodisc
    from manim_kodisc.edu_components import ExplainerPanel, TwoColumnLayout as _VendorTwoColumnLayout, StepBadge, HUDText, layout_title_and_panel
    # Add simple aliases for LLM usage
    SafeExplainerPanel = ExplainerPanel
    VendorTwoColumnLayout = _VendorTwoColumnLayout
    # Use local safe implementation globally to avoid VMobject-only crashes with media objects.
    TwoColumnLayout = _LocalTwoColumnLayout
    SafeTwoColumnLayout = TwoColumnLayout
    SafeStepBadge = StepBadge
    SafeHUDText = HUDText
    
    # Try importing physics if available in kodisc
    try:
        from manim_kodisc.force_diagram import ForceDiagram
        SafeForceDiagram = ForceDiagram
    except ImportError:
         def SafeForceDiagram(*args, **kwargs): return VGroup()
         
    # Try importing particle simulation
    try:
        from manim_kodisc.particle_simulation import ParticleContainer, Particle
        SafeParticleContainer = ParticleContainer
        SafeParticle = Particle
    except ImportError:
         def SafeParticleContainer(*args, **kwargs): return VGroup()
         def SafeParticle(*args, **kwargs): return Dot()

except ImportError:
    # Minimal fallbacks
    class SafeExplainerPanel(VGroup):
        def __init__(self, lines, **kwargs):
            super().__init__()
            self.add(Text(lines[0] if lines else ""))
            
    class SafeTwoColumnLayout(VGroup): 
        def __init__(self, l, r, **kwargs): 
            super().__init__()
            self.add(l,r)
            
    def SafeStepBadge(*args, **kwargs): return Dot()
    def SafeHUDText(text, **kwargs): return Text(str(text))
    def SafeForceDiagram(*args, **kwargs): return VGroup()
    def layout_title_and_panel(t, l): return VGroup(Text(t))
    def SafeParticleContainer(*args, **kwargs): return VGroup()
    def SafeParticle(*args, **kwargs): return Dot()

# --- PHASE 2: ADAPTIVE LAYOUT SYSTEM ---

class LayoutProfile:
    """Layout profile constants for adaptive layouts."""
    FULL_VISUAL = "full_visual"           # Diagram/graph takes full screen, text overlays as captions
    PROGRESSIVE_REVEAL = "progressive"    # Text appears sequentially synced to narration
    SIDE_BY_SIDE_DYNAMIC = "side_by_side" # Ratio adjusts based on content (not fixed 50/50)
    FOCUS_ZOOM = "focus_zoom"             # Start zoomed on detail, pan out to show full picture
    LAYERED = "layered"                   # Content builds up in layers
    CINEMATIC = "cinematic"               # Dramatic transitions, camera movements
    TWO_COLUMN = "two_column"             # Standard two-column layout
    SPACE_PACK = "space_pack"             # Pack elements into free space (no overlaps)
    SCROLL_STACK = "scroll_stack"         # Stack elements vertically for scroll/doomscroll
    FREEFORM = "freeform"                 # Keep author positions, only resolve overlaps

class AdaptiveLayout(VGroup):
    """
    Dynamic layout engine that adapts positioning based on content type and complexity.
    
    Supports multiple layout profiles:
    - FULL_VISUAL: Diagram/graph takes full screen, text overlays as captions
    - PROGRESSIVE_REVEAL: Text appears sequentially synced to narration
    - SIDE_BY_SIDE_DYNAMIC: Ratio adjusts based on content (not fixed 50/50)
    - FOCUS_ZOOM: Start zoomed on detail, pan out to show full picture
    - LAYERED: Content builds up in layers
    - CINEMATIC: Dramatic transitions, camera movements
    - SPACE_PACK: Pack elements into open regions, no overlaps
    - SCROLL_STACK: Vertical stack for scroll-style layouts
    - FREEFORM: Keep positions, only resolve overlaps
    """
    
    def __init__(self, profile=None, **kwargs):
        try:
            super().__init__(**kwargs)
        except Exception:
            VGroup.__init__(self)
        
        self.profile = profile or LayoutProfile.TWO_COLUMN
        self._content_areas = {}
        self._title = None
        self._main_visual = None
        self._text_content = _ContextManagerColumn()
        self._visual_content = _ContextManagerColumn()
        self._captions = _ContextManagerColumn()
        self._overlays = _ContextManagerColumn()
        
        # Frame dimensions
        try:
            self._frame_width = float(getattr(_cfg, 'frame_width', 14.22))
            self._frame_height = float(getattr(_cfg, 'frame_height', 8.0))
        except Exception:
            self._frame_width = 14.22
            self._frame_height = 8.0
    
    # Property aliases for common access patterns (LLM hallucination support)
    @property
    def left(self): return self._text_content
    @property
    def right(self): return self._visual_content
    @property
    def text_area(self): return self._text_content
    @property
    def visual_area(self): return self._visual_content
    @property
    def caption_area(self): return self._captions
    @property
    def overlay_area(self): return self._overlays
    @property
    def main(self): return self._main_visual or self._visual_content
    
    def set_title(self, title_mobject):
        """Set the title for this layout."""
        self._title = title_mobject
        return self
    
    def set_main_visual(self, visual_mobject):
        """Set the main visual element."""
        self._main_visual = visual_mobject
        self._visual_content.add(visual_mobject)
        return self
    
    def add_text(self, text_mobject):
        """Add text content."""
        self._text_content.add(text_mobject)
        return self
    
    def add_visual(self, visual_mobject):
        """Add visual content."""
        self._visual_content.add(visual_mobject)
        return self
    
    def add_caption(self, caption_mobject):
        """Add a caption."""
        self._captions.add(caption_mobject)
        return self
    
    def add_overlay(self, overlay_mobject):
        """Add an overlay element."""
        self._overlays.add(overlay_mobject)
        return self
    
    def auto_detect_profile(self):
        """Auto-detect the best layout profile based on content."""
        try:
            text_count = len(self._text_content.submobjects)
            visual_count = len(self._visual_content.submobjects)
            has_3d = any(
                isinstance(m, (Surface, ParametricSurface, Sphere, Cube, Cylinder, Cone))
                for m in self._visual_content.submobjects
            ) if _3D_AVAILABLE else False
            
            if has_3d:
                return LayoutProfile.CINEMATIC
            elif visual_count > 0 and text_count == 0:
                return LayoutProfile.FULL_VISUAL
            elif text_count > 5:
                return LayoutProfile.PROGRESSIVE_REVEAL
            elif visual_count > 0 and text_count > 0:
                return LayoutProfile.SIDE_BY_SIDE_DYNAMIC
            else:
                return LayoutProfile.TWO_COLUMN
        except Exception:
            return LayoutProfile.TWO_COLUMN
    
    def arrange_content(self):
        """Arrange content according to the current profile."""
        try:
            if self.profile == LayoutProfile.FULL_VISUAL:
                return self._arrange_full_visual()
            elif self.profile == LayoutProfile.PROGRESSIVE_REVEAL:
                return self._arrange_progressive()
            elif self.profile == LayoutProfile.SIDE_BY_SIDE_DYNAMIC:
                return self._arrange_side_by_side()
            elif self.profile == LayoutProfile.FOCUS_ZOOM:
                return self._arrange_focus_zoom()
            elif self.profile == LayoutProfile.LAYERED:
                return self._arrange_layered()
            elif self.profile == LayoutProfile.CINEMATIC:
                return self._arrange_cinematic()
            elif self.profile == LayoutProfile.SPACE_PACK:
                return self._arrange_space_pack()
            elif self.profile == LayoutProfile.SCROLL_STACK:
                return self._arrange_scroll_stack()
            elif self.profile == LayoutProfile.FREEFORM:
                return self._arrange_freeform()
            else:
                return self._arrange_two_column()
        except Exception:
            return self._arrange_two_column()
    
    def _arrange_full_visual(self):
        """Full visual layout - visual takes most of screen, text as captions."""
        try:
            self.submobjects = []
            
            # Title at top if present
            if self._title:
                self._title.to_edge(UP, buff=0.3)
                self.add(self._title)
            
            # Main visual centered
            if self._main_visual or len(self._visual_content.submobjects) > 0:
                visual = self._main_visual or self._visual_content
                visual.center()
                max_visual_height = self._frame_height * 0.75
                if visual.height > max_visual_height:
                    visual.scale(max_visual_height / visual.height)
                self.add(visual)
            
            # Text as captions at bottom
            if len(self._text_content.submobjects) > 0:
                self._text_content.arrange(DOWN, aligned_edge=LEFT, buff=0.15)
                self._text_content.to_edge(DOWN, buff=0.5)
                self._text_content.scale(0.7)  # Smaller text for captions
                self.add(self._text_content)
            
            return self
        except Exception:
            return self
    
    def _arrange_progressive(self):
        """Progressive reveal layout - text items arranged for sequential reveal."""
        try:
            self.submobjects = []
            
            if self._title:
                self._title.to_edge(UP, buff=0.5)
                self.add(self._title)
            
            # Arrange text items vertically with spacing for progressive reveal
            if len(self._text_content.submobjects) > 0:
                self._text_content.arrange(DOWN, aligned_edge=LEFT, buff=0.5)
                self._text_content.next_to(self._title if self._title else UP*3, DOWN, buff=0.8)
                self.add(self._text_content)
            
            # Visual to the right if present
            if len(self._visual_content.submobjects) > 0:
                self._visual_content.arrange(DOWN, buff=0.3)
                self._visual_content.to_edge(RIGHT, buff=1.0)
                self.add(self._visual_content)
            
            return self
        except Exception:
            return self
    
    def _arrange_side_by_side(self):
        """Dynamic side-by-side layout with adaptive ratios."""
        try:
            self.submobjects = []
            
            if self._title:
                self._title.to_edge(UP, buff=0.5)
                self.add(self._title)
            
            # Calculate dynamic ratio based on content widths
            text_width = self._text_content.width if len(self._text_content.submobjects) > 0 else 0
            visual_width = self._visual_content.width if len(self._visual_content.submobjects) > 0 else 0
            total_width = text_width + visual_width + 1.0  # gap
            
            if total_width > 0:
                text_ratio = (text_width + 0.5) / total_width
                visual_ratio = (visual_width + 0.5) / total_width
            else:
                text_ratio = visual_ratio = 0.5
            
            # Arrange text on left
            if len(self._text_content.submobjects) > 0:
                self._text_content.arrange(DOWN, aligned_edge=LEFT, buff=0.3)
                max_text_width = self._frame_width * text_ratio * 0.8
                if self._text_content.width > max_text_width:
                    self._text_content.scale(max_text_width / self._text_content.width)
                self._text_content.to_edge(LEFT, buff=0.5)
                if self._title:
                    self._text_content.next_to(self._title, DOWN, buff=0.5, aligned_edge=LEFT)
                self.add(self._text_content)
            
            # Arrange visual on right
            if len(self._visual_content.submobjects) > 0:
                self._visual_content.arrange(DOWN, buff=0.3)
                max_visual_width = self._frame_width * visual_ratio * 0.8
                if self._visual_content.width > max_visual_width:
                    self._visual_content.scale(max_visual_width / self._visual_content.width)
                self._visual_content.to_edge(RIGHT, buff=0.5)
                if self._title:
                    self._visual_content.next_to(self._title, DOWN, buff=0.5, aligned_edge=RIGHT)
                self.add(self._visual_content)
            
            return self
        except Exception:
            return self
    
    def _arrange_focus_zoom(self):
        """Focus zoom layout - designed for zoom animations."""
        return self._arrange_full_visual()  # Similar to full visual initially
    
    def _arrange_layered(self):
        """Layered layout - content stacked in layers."""
        try:
            self.submobjects = []
            
            if self._title:
                self._title.to_edge(UP, buff=0.5)
                self._title.set_z_index(100)
                self.add(self._title)
            
            # Visual as base layer
            if len(self._visual_content.submobjects) > 0:
                self._visual_content.center()
                self._visual_content.set_z_index(1)
                self.add(self._visual_content)
            
            # Text overlaid on top
            if len(self._text_content.submobjects) > 0:
                self._text_content.arrange(DOWN, aligned_edge=LEFT, buff=0.2)
                self._text_content.to_corner(UL, buff=1.0)
                self._text_content.set_z_index(10)
                self.add(self._text_content)
            
            return self
        except Exception:
            return self
    
    def _arrange_cinematic(self):
        """Cinematic layout - optimized for dramatic camera movements."""
        return self._arrange_full_visual()  # Use full visual as base
    
    def _arrange_space_pack(self):
        """Pack all elements into open space, avoid overlaps."""
        try:
            self.submobjects = []
            items = []
            if self._title:
                items.append(self._title)
            if len(self._visual_content.submobjects) > 0:
                items.append(self._visual_content)
            if len(self._text_content.submobjects) > 0:
                items.append(self._text_content)
            if len(self._captions.submobjects) > 0:
                items.append(self._captions)
            if len(self._overlays.submobjects) > 0:
                items.append(self._overlays)
            layout = NoOverlapLayout(*items, margin=0.4, buff=0.35)
            layout.arrange_freeform()
            self.add(layout)
            return self
        except Exception:
            return self

    def _arrange_scroll_stack(self):
        """Vertical stack for scroll/doomscroll layouts."""
        try:
            self.submobjects = []
            stack_items = []
            if self._title:
                stack_items.append(self._title)
            if len(self._text_content.submobjects) > 0:
                stack_items.append(self._text_content)
            if len(self._visual_content.submobjects) > 0:
                stack_items.append(self._visual_content)
            if len(self._captions.submobjects) > 0:
                stack_items.append(self._captions)
            if len(self._overlays.submobjects) > 0:
                stack_items.append(self._overlays)
            stack = VGroup(*stack_items)
            stack.arrange(DOWN, aligned_edge=LEFT, buff=0.45)
            responsive_scale(stack, max_height=self._frame_height * 0.9, max_width=self._frame_width * 0.9)
            stack.move_to(ORIGIN)
            self.add(stack)
            return self
        except Exception:
            return self

    def _arrange_freeform(self):
        """Keep author positions; only resolve overlaps and frame overflow."""
        try:
            self.submobjects = []
            items = []
            if self._title:
                items.append(self._title)
            if len(self._visual_content.submobjects) > 0:
                items.append(self._visual_content)
            if len(self._text_content.submobjects) > 0:
                items.append(self._text_content)
            if len(self._captions.submobjects) > 0:
                items.append(self._captions)
            if len(self._overlays.submobjects) > 0:
                items.append(self._overlays)
            for item in items:
                self.add(item)
            ensure_no_overlap(items, margin=0.3, max_passes=4, direction=RIGHT)
            for item in items:
                keep_in_frame(item, margin=0.3)
            return self
        except Exception:
            return self

    def _arrange_two_column(self):
        """Standard two-column layout."""
        try:
            self.submobjects = []
            
            if self._title:
                self._title.to_edge(UP, buff=0.5)
                self.add(self._title)
            
            layout = TwoColumnLayout()
            layout.add_left(self._text_content)
            layout.add_right(self._visual_content)
            if self._title:
                layout.next_to(self._title, DOWN, buff=0.6)
            self.add(layout)
            
            return self
        except Exception:
            return self


# --- PHASE 5: 3D SURFACE LIBRARY ---

SURFACE_LIBRARY = {
    'sphere': lambda u, v: np.array([
        np.cos(u) * np.sin(v),
        np.sin(u) * np.sin(v),
        np.cos(v)
    ]),
    'torus': lambda u, v, R=2, r=1: np.array([
        (R + r * np.cos(v)) * np.cos(u),
        (R + r * np.cos(v)) * np.sin(u),
        r * np.sin(v)
    ]),
    'klein_bottle': lambda u, v: np.array([
        (2/15) * (3 + 5 * np.cos(u) * np.sin(u)) * np.sin(v) if v <= np.pi else 
        (2/15) * (3 + 5 * np.cos(u) * np.sin(u)) * np.sin(v) + (6 * np.cos(u) * (1 + np.sin(u))),
        (2/15) * (3 + 5 * np.cos(u) * np.sin(u)) * np.cos(v),
        (2/15) * 6 * np.sin(u)
    ]),
    'mobius': lambda u, v: np.array([
        (1 + v/2 * np.cos(u/2)) * np.cos(u),
        (1 + v/2 * np.cos(u/2)) * np.sin(u),
        v/2 * np.sin(u/2)
    ]),
    'paraboloid': lambda u, v: np.array([u, v, u**2 + v**2]),
    'hyperboloid': lambda u, v: np.array([
        np.cosh(v) * np.cos(u),
        np.cosh(v) * np.sin(u),
        np.sinh(v)
    ]),
    'helix_surface': lambda u, v: np.array([
        v * np.cos(u),
        v * np.sin(u),
        u
    ]),
    'saddle': lambda u, v: np.array([u, v, u**2 - v**2]),
    'helicoid': lambda u, v: np.array([
        v * np.cos(u),
        v * np.sin(u),
        u
    ]),
    'catenoid': lambda u, v: np.array([
        np.cosh(v) * np.cos(u),
        np.cosh(v) * np.sin(u),
        v
    ]),
    'enneper': lambda u, v: np.array([
        u - u**3/3 + u*v**2,
        v - v**3/3 + v*u**2,
        u**2 - v**2
    ]),
    'cone': lambda u, v: np.array([
        v * np.cos(u),
        v * np.sin(u),
        v
    ]),
    'cylinder': lambda u, v: np.array([
        np.cos(u),
        np.sin(u),
        v
    ]),
}

def get_surface_function(name: str):
    """Get a parametric surface function by name."""
    return SURFACE_LIBRARY.get(name.lower())

def create_surface_from_library(name: str, u_range=None, v_range=None, **kwargs):
    """Create a Manim Surface from the library."""
    try:
        func = get_surface_function(name)
        if func is None:
            return Safe3DObject('sphere')
        
        # Default ranges based on surface type
        default_ranges = {
            'sphere': ([0, 2*np.pi], [0, np.pi]),
            'torus': ([0, 2*np.pi], [0, 2*np.pi]),
            'mobius': ([0, 2*np.pi], [-0.5, 0.5]),
            'paraboloid': ([-2, 2], [-2, 2]),
            'hyperboloid': ([0, 2*np.pi], [-2, 2]),
            'saddle': ([-2, 2], [-2, 2]),
            'helicoid': ([0, 4*np.pi], [-1, 1]),
            'catenoid': ([0, 2*np.pi], [-2, 2]),
            'enneper': ([-1, 1], [-1, 1]),
            'cone': ([0, 2*np.pi], [0, 2]),
            'cylinder': ([0, 2*np.pi], [-1, 1]),
        }
        
        ranges = default_ranges.get(name.lower(), ([-2, 2], [-2, 2]))
        u_range = u_range or ranges[0]
        v_range = v_range or ranges[1]
        
        return SafeParametricSurface(func, u_range=u_range, v_range=v_range, **kwargs)
    except Exception:
        return Safe3DObject('sphere')

# Backwards-compatible alias with safe fallback (no text placeholders)
SafeSurfaceFromLibrary = create_surface_from_library


# --- 3D CAMERA PRESETS ---

class CameraPreset:
    """Camera preset configurations for 3D scenes."""
    OVERHEAD = {'phi': 0, 'theta': -90}           # Top-down view
    FRONT = {'phi': 90, 'theta': 0}               # Direct front view  
    ISOMETRIC = {'phi': 60, 'theta': -45}         # Classic 3D isometric
    THREE_QUARTER = {'phi': 70, 'theta': -45}     # 3/4 viewing angle
    SIDE = {'phi': 90, 'theta': -90}              # Side view
    DRAMATIC = {'phi': 50, 'theta': 30}           # Dramatic angle
    LOW_ANGLE = {'phi': 100, 'theta': -45}        # Looking up

def get_camera_preset(name: str) -> dict:
    """Get camera preset by name."""
    presets = {
        'overhead': CameraPreset.OVERHEAD,
        'top': CameraPreset.OVERHEAD,
        'front': CameraPreset.FRONT,
        'isometric': CameraPreset.ISOMETRIC,
        'iso': CameraPreset.ISOMETRIC,
        'three_quarter': CameraPreset.THREE_QUARTER,
        '3/4': CameraPreset.THREE_QUARTER,
        'side': CameraPreset.SIDE,
        'dramatic': CameraPreset.DRAMATIC,
        'low': CameraPreset.LOW_ANGLE,
        'low_angle': CameraPreset.LOW_ANGLE,
    }
    return presets.get(name.lower(), CameraPreset.ISOMETRIC)


# --- PHASE 4: ANIMATION TEMPLATES LIBRARY ---

def build_equation_step_by_step(scene, equations: list, wait_between=1.5, run_time=1.0):
    """
    Progressive equation derivation animation.
    
    Args:
        scene: The Manim scene to animate in
        equations: List of equation strings or MathTex objects
        wait_between: Wait time between steps
        run_time: Animation run time
    
    Example:
        build_equation_step_by_step(self, [
            r"a^2 + b^2 = c^2",
            r"c = \\sqrt{a^2 + b^2}",
            r"c \\approx 5"
        ])
    """
    try:
        prev = None
        for i, eq in enumerate(equations):
            if isinstance(eq, str):
                eq_mob = SafeMathTex(eq)
            else:
                eq_mob = eq
            
            if prev is None:
                scene.play(Write(eq_mob), run_time=run_time)
            else:
                scene.play(TransformMatchingShapes(prev, eq_mob), run_time=run_time)
            
            prev = eq_mob
            scene.wait(wait_between)
        
        return prev
    except Exception:
        return VGroup()

def morph_shape_sequence(scene, shapes: list, wait_between=1.0, run_time=1.5):
    """
    Smooth shape transformation sequence (A → B → C → D).
    
    Args:
        scene: The Manim scene
        shapes: List of Mobject shapes to morph between
        wait_between: Wait time between morphs
        run_time: Morph animation duration
    """
    try:
        if not shapes:
            return VGroup()
        
        current = shapes[0]
        scene.play(Create(current), run_time=run_time)
        scene.wait(wait_between)
        
        for next_shape in shapes[1:]:
            scene.play(ReplacementTransform(current, next_shape), run_time=run_time)
            current = next_shape
            scene.wait(wait_between)
        
        return current
    except Exception:
        return VGroup()

def parameter_sweep(scene, axes, func, param_name: str, param_range: tuple, 
                    labels=None, run_time=3.0, color=BLUE):
    """
    Show effect of changing parameters using ValueTracker.
    
    Args:
        scene: The Manim scene
        axes: Axes object to plot on
        func: Function that takes (x, param_value) and returns y
        param_name: Name of the parameter for label
        param_range: (start_value, end_value) for the parameter sweep
        labels: Optional label mobject to update
        run_time: Duration of the sweep animation
    """
    try:
        tracker = ValueTracker(param_range[0])
        
        graph = always_redraw(
            lambda: axes.plot(
                lambda x: func(x, tracker.get_value()),
                color=color
            )
        )
        
        if labels:
            param_label = always_redraw(
                lambda: SafeMathTex(f"{param_name} = {tracker.get_value():.2f}")
                .to_corner(UR)
            )
            scene.add(param_label)
        
        scene.add(graph)
        scene.play(tracker.animate.set_value(param_range[1]), run_time=run_time)
        
        return graph, tracker
    except Exception:
        return VGroup(), ValueTracker(0)

def zoom_to_detail(scene, mobject, target_scale=2.0, run_time=1.5, hold_time=2.0):
    """
    Focus/zoom on an important part of the scene.
    
    Args:
        scene: The Manim scene
        mobject: The object to zoom to
        target_scale: How much to zoom in (>1 for zoom in)
        run_time: Animation duration
        hold_time: How long to hold the zoom
    """
    try:
        # Create a surrounding highlight
        highlight = SurroundingRectangle(mobject, color=YELLOW, buff=0.2)
        scene.play(Create(highlight), run_time=0.5)
        
        # Zoom camera (if MovingCameraScene) or scale objects
        if hasattr(scene, 'camera') and hasattr(scene.camera, 'frame'):
            scene.play(
                scene.camera.frame.animate.scale(1/target_scale).move_to(mobject),
                run_time=run_time
            )
        else:
            # Fallback: pulse the object
            scene.play(mobject.animate.scale(target_scale), run_time=run_time)
        
        scene.wait(hold_time)
        
        # Zoom back out
        if hasattr(scene, 'camera') and hasattr(scene.camera, 'frame'):
            scene.play(scene.camera.frame.animate.restore(), run_time=run_time)
        else:
            scene.play(mobject.animate.scale(1/target_scale), run_time=run_time)
        
        scene.play(FadeOut(highlight), run_time=0.3)
        
        return mobject
    except Exception:
        return mobject

def layered_reveal(scene, items: list, lag_ratio=0.3, shift=UP*0.3, run_time=2.0):
    """
    Build complex diagrams piece by piece with staggered reveals.
    
    Args:
        scene: The Manim scene
        items: List of Mobjects to reveal
        lag_ratio: Stagger ratio between reveals
        shift: Direction items fade in from
        run_time: Total animation duration
    """
    try:
        animations = [FadeIn(item, shift=shift) for item in items]
        scene.play(LaggedStart(*animations, lag_ratio=lag_ratio), run_time=run_time)
        return VGroup(*items)
    except Exception:
        return VGroup(*items)

def cinematic_camera_orbit(scene, mobject=None, phi_range=(70, 50), theta_range=(-45, 45),
                           zoom_sequence=True, run_time=6.0):
    """
    Cinematic 3D camera work for dramatic reveals.
    
    Args:
        scene: ThreeDScene
        mobject: Optional object to center on
        phi_range: (start_phi, end_phi) in degrees
        theta_range: (start_theta, end_theta) in degrees
        zoom_sequence: Whether to include zoom in/out
        run_time: Total duration
    """
    try:
        if not hasattr(scene, "move_camera"):
            return

        focus = ORIGIN
        try:
            if mobject is not None and hasattr(mobject, "get_center"):
                focus = mobject.get_center()
        except Exception:
            focus = ORIGIN

        start_phi, end_phi = float(phi_range[0]), float(phi_range[1])
        start_theta, end_theta = float(theta_range[0]), float(theta_range[1])
        total = max(1.2, float(run_time))

        try:
            scene.set_camera_orientation(phi=start_phi * DEGREES, theta=start_theta * DEGREES)
        except Exception:
            pass

        if zoom_sequence:
            try:
                scene.move_camera(
                    phi=start_phi * DEGREES,
                    theta=start_theta * DEGREES,
                    zoom=1.15,
                    frame_center=focus,
                    run_time=total * 0.25,
                )
            except Exception:
                scene.move_camera(
                    phi=start_phi * DEGREES,
                    theta=start_theta * DEGREES,
                    zoom=1.15,
                    run_time=total * 0.25,
                )

        try:
            scene.move_camera(
                phi=end_phi * DEGREES,
                theta=end_theta * DEGREES,
                frame_center=focus,
                run_time=total * 0.5,
            )
        except Exception:
            scene.move_camera(
                phi=end_phi * DEGREES,
                theta=end_theta * DEGREES,
                run_time=total * 0.5,
            )

        if zoom_sequence:
            try:
                scene.move_camera(
                    phi=end_phi * DEGREES,
                    theta=end_theta * DEGREES,
                    zoom=1.0,
                    frame_center=focus,
                    run_time=total * 0.25,
                )
            except Exception:
                scene.move_camera(
                    phi=end_phi * DEGREES,
                    theta=end_theta * DEGREES,
                    zoom=1.0,
                    run_time=total * 0.25,
                )

    except Exception:
        pass


def _scene_focus_center(scene, mobject=None):
    """Get a robust camera focus center for 3D shots."""
    try:
        if mobject is not None and hasattr(mobject, "get_center"):
            return mobject.get_center()
    except Exception:
        pass
    try:
        visible = [
            m for m in (getattr(scene, "mobjects", []) or [])
            if not bool(getattr(m, "_kodisc_hud", False))
        ]
        if visible:
            return Group(*visible).get_center()
    except Exception:
        pass
    return ORIGIN


def follow_3d_mobject(scene, mobject, run_time=0.9, phi=64, theta=-36, zoom=1.08):
    """Follow a moving 3D object by recentering the camera around it."""
    try:
        if not hasattr(scene, "move_camera") or mobject is None:
            return
        center = _scene_focus_center(scene, mobject)
        try:
            scene.move_camera(
                phi=float(phi) * DEGREES,
                theta=float(theta) * DEGREES,
                zoom=float(zoom),
                frame_center=center,
                run_time=float(run_time),
            )
        except Exception:
            scene.move_camera(
                phi=float(phi) * DEGREES,
                theta=float(theta) * DEGREES,
                zoom=float(zoom),
                run_time=float(run_time),
            )
    except Exception:
        pass


def mvp_3d_camera_tour(scene, mobject=None, run_time=5.5):
    """MVP 3D camera language: normal view, cinematic sweeps, slow hover arc."""
    try:
        if not hasattr(scene, "move_camera"):
            return

        total = max(2.4, float(run_time))
        focus = _scene_focus_center(scene, mobject)

        # Start with a flat 2D-facing angle, then transition into 3D.
        try:
            scene.set_camera_orientation(phi=0 * DEGREES, theta=-90 * DEGREES, zoom=1.0)
        except Exception:
            pass

        follow_3d_mobject(scene, mobject or scene, run_time=total * 0.20, phi=68, theta=-40, zoom=1.0)

        # Fast cinematic sweeps (top and low angles).
        try:
            scene.move_camera(
                phi=82 * DEGREES,
                theta=20 * DEGREES,
                zoom=1.08,
                frame_center=focus,
                run_time=total * 0.16,
            )
            scene.move_camera(
                phi=55 * DEGREES,
                theta=-110 * DEGREES,
                zoom=1.14,
                frame_center=focus,
                run_time=total * 0.16,
            )
        except Exception:
            pass

        # Slow parabolic hover across the scene.
        try:
            for phi_deg, theta_deg in ((60, -65), (52, -25), (60, 25)):
                scene.move_camera(
                    phi=phi_deg * DEGREES,
                    theta=theta_deg * DEGREES,
                    frame_center=focus,
                    run_time=total * 0.12,
                )
        except Exception:
            pass

    except Exception:
        pass


# --- PHASE 6: COLLISION DETECTION AND TEXT COLUMN ---

def check_overlaps(mobjects: list) -> list:
    """
    Detect bounding box intersections between mobjects.
    
    Args:
        mobjects: List of Mobjects to check
    
    Returns:
        List of tuples (mob1, mob2) that overlap
    """
    try:
        collisions = []
        for i, m1 in enumerate(mobjects):
            for m2 in mobjects[i+1:]:
                try:
                    # Get bounding boxes
                    b1 = m1.get_bounding_box()
                    b2 = m2.get_bounding_box()
                    
                    # Check overlap (AABB collision detection)
                    # b[0] is min corner, b[2] is max corner
                    if (b1[0][0] <= b2[2][0] and b1[2][0] >= b2[0][0] and
                        b1[0][1] <= b2[2][1] and b1[2][1] >= b2[0][1]):
                        collisions.append((m1, m2))
                except Exception:
                    pass
        return collisions
    except Exception:
        return []

def auto_resolve_overlaps(mobjects: list, direction=RIGHT, buff=0.3):
    """
    Automatically reposition mobjects to prevent overlaps.
    
    Args:
        mobjects: List of Mobjects to arrange
        direction: Direction to shift overlapping items
        buff: Buffer space between items
    
    Returns:
        List of resolved mobjects
    """
    try:
        collisions = check_overlaps(mobjects)
        for m1, m2 in collisions:
            # Shift second mobject away from first
            m2.next_to(m1, direction, buff=buff)
        return mobjects
    except Exception:
        return mobjects

def _frame_bounds(margin=0.4):
    """Get safe frame bounds with a margin."""
    try:
        fw = float(getattr(_cfg, 'frame_width', 14.22))
        fh = float(getattr(_cfg, 'frame_height', 8.0))
    except Exception:
        fw, fh = 14.22, 8.0
    half_w = fw / 2.0
    half_h = fh / 2.0
    return {
        "xmin": -half_w + margin,
        "xmax": half_w - margin,
        "ymin": -half_h + margin,
        "ymax": half_h - margin,
        "width": fw - 2 * margin,
        "height": fh - 2 * margin,
    }

def keep_in_frame(mobject, margin=0.4):
    """Shift a mobject so its bounding box stays inside the frame."""
    try:
        bounds = _frame_bounds(margin=margin)
        bb = mobject.get_bounding_box()
        dx = 0.0
        dy = 0.0
        if bb[0][0] < bounds["xmin"]:
            dx = bounds["xmin"] - bb[0][0]
        if bb[2][0] > bounds["xmax"]:
            dx = bounds["xmax"] - bb[2][0]
        if bb[0][1] < bounds["ymin"]:
            dy = bounds["ymin"] - bb[0][1]
        if bb[2][1] > bounds["ymax"]:
            dy = bounds["ymax"] - bb[2][1]
        if abs(dx) > 1e-6 or abs(dy) > 1e-6:
            mobject.shift(np.array([dx, dy, 0]))
    except Exception:
        pass
    return mobject

def place_in_region(mobject, region="CENTER", margin=0.4):
    """Place a mobject into a named region without overlap guarantees."""
    try:
        bounds = _frame_bounds(margin=margin)
        if region == "UR":
            target = np.array([bounds["xmax"] - mobject.width / 2, bounds["ymax"] - mobject.height / 2, 0])
        elif region == "UL":
            target = np.array([bounds["xmin"] + mobject.width / 2, bounds["ymax"] - mobject.height / 2, 0])
        elif region == "DR":
            target = np.array([bounds["xmax"] - mobject.width / 2, bounds["ymin"] + mobject.height / 2, 0])
        elif region == "DL":
            target = np.array([bounds["xmin"] + mobject.width / 2, bounds["ymin"] + mobject.height / 2, 0])
        elif region == "TOP":
            target = np.array([0, bounds["ymax"] - mobject.height / 2, 0])
        elif region == "BOTTOM":
            target = np.array([0, bounds["ymin"] + mobject.height / 2, 0])
        elif region == "LEFT":
            target = np.array([bounds["xmin"] + mobject.width / 2, 0, 0])
        elif region == "RIGHT":
            target = np.array([bounds["xmax"] - mobject.width / 2, 0, 0])
        else:
            target = ORIGIN
        mobject.move_to(target)
        keep_in_frame(mobject, margin=margin)
    except Exception:
        pass
    return mobject

def ensure_no_overlap(mobjects: list, margin=0.3, max_passes=5, direction=RIGHT):
    """Iteratively resolve overlaps and keep elements inside frame."""
    try:
        for _ in range(max_passes):
            collisions = check_overlaps(mobjects)
            if not collisions:
                break
            for m1, m2 in collisions:
                try:
                    m2.next_to(m1, direction, buff=margin)
                except Exception:
                    pass
            for mob in mobjects:
                keep_in_frame(mob, margin=margin)
        # If still overlapping, compact slightly
        if check_overlaps(mobjects):
            for mob in mobjects:
                try:
                    mob.scale(0.93)
                except Exception:
                    pass
            for mob in mobjects:
                keep_in_frame(mob, margin=margin)
    except Exception:
        pass
    return mobjects

def push_group_to_edge(group, edge=UP, buff=0.3, scale=None):
    """Push an entire group to an edge to free space."""
    try:
        if scale and isinstance(scale, (int, float)):
            group.scale(float(scale))
        group.to_edge(edge, buff=buff)
    except Exception:
        pass
    return group

def scroll_camera_to(scene, target, run_time=1.5, rate_func=smooth):
    """Scroll camera frame to a target point or mobject."""
    try:
        if not (hasattr(scene, "camera") and hasattr(scene.camera, "frame")):
            return
        if hasattr(target, "get_center"):
            tgt = target.get_center()
        else:
            tgt = target
        scene.play(scene.camera.frame.animate.move_to(tgt), run_time=run_time, rate_func=rate_func)
    except Exception:
        pass

def stack_and_scroll(scene, groups: list, start_y=None, gap=0.6, run_time=1.4):
    """Stack groups vertically and optionally scroll camera between them."""
    try:
        bounds = _frame_bounds(margin=0.4)
        current_y = bounds["ymax"] - 0.6 if start_y is None else float(start_y)
        centers = []
        for grp in groups:
            try:
                h = grp.height
            except Exception:
                h = 1.0
            grp.move_to(np.array([0, current_y - h / 2, 0]))
            centers.append(grp.get_center())
            current_y -= (h + gap)
        if scene is not None and hasattr(scene, "camera"):
            for c in centers:
                scroll_camera_to(scene, c, run_time=run_time)
    except Exception:
        pass
    return groups

class GlowHighlight(VGroup):
    """Glowing highlight around a target (no arrows)."""
    def __init__(self, target, color=YELLOW, buff=0.2, stroke_width=6, opacity=0.5, glow_scale=1.12, **kwargs):
        try:
            super().__init__(**kwargs)
        except Exception:
            VGroup.__init__(self)
        try:
            base = SurroundingRectangle(target, color=color, buff=buff)
        except Exception:
            base = Rectangle(width=1.5, height=0.6, color=color)
        try:
            base.set_stroke(width=stroke_width, opacity=opacity)
        except Exception:
            pass
        try:
            glow = base.copy().scale(glow_scale)
            glow.set_stroke(width=stroke_width * 1.6, opacity=opacity * 0.5)
        except Exception:
            glow = VGroup()
        try:
            self.add(glow, base)
        except Exception:
            self.add(base)
        try:
            self.set_z_index(50)
        except Exception:
            pass

def glow_highlight(target, color=YELLOW, buff=0.2, stroke_width=6, opacity=0.5, glow_scale=1.12):
    """Create a GlowHighlight wrapper."""
    try:
        return GlowHighlight(target, color=color, buff=buff, stroke_width=stroke_width, opacity=opacity, glow_scale=glow_scale)
    except Exception:
        return VGroup()

def pulse_glow(scene, target, color=YELLOW, run_time=1.0, hold_time=0.3):
    """Animate a glow highlight for narration emphasis."""
    try:
        glow = glow_highlight(target, color=color, buff=0.18, stroke_width=6, opacity=0.6, glow_scale=1.15)
        scene.play(FadeIn(glow), run_time=run_time * 0.4)
        scene.play(glow.animate.scale(1.03), run_time=run_time * 0.4)
        scene.wait(hold_time)
        scene.play(FadeOut(glow), run_time=run_time * 0.3)
        return glow
    except Exception:
        return VGroup()

class NoOverlapLayout(VGroup):
    """Freeform layout that packs elements without overlap."""
    def __init__(self, *items, margin=0.4, buff=0.3, prefer=None, **kwargs):
        try:
            super().__init__(**kwargs)
        except Exception:
            VGroup.__init__(self)
        self.margin = margin
        self.buff = buff
        self.prefer = prefer or ["CENTER", "UR", "UL", "DR", "DL"]
        self.items = [i for i in items if i is not None]
        for item in self.items:
            try:
                self.add(item)
            except Exception:
                pass

    def arrange_freeform(self):
        try:
            bounds = _frame_bounds(margin=self.margin)
            placed = []
            for item in self.items:
                responsive_scale(item, max_width=bounds["width"], max_height=bounds["height"])
                placed_ok = False
                for region in self.prefer:
                    place_in_region(item, region=region, margin=self.margin)
                    if not check_overlaps(placed + [item]):
                        placed_ok = True
                        break
                if not placed_ok:
                    if placed:
                        item.next_to(placed[-1], DOWN, buff=self.buff)
                    keep_in_frame(item, margin=self.margin)
                placed.append(item)
            ensure_no_overlap(placed, margin=self.buff, max_passes=5, direction=RIGHT)
            for item in placed:
                keep_in_frame(item, margin=self.margin)
        except Exception:
            pass
        return self

    def push_all(self, edge=UP, scale=0.85):
        try:
            grp = VGroup(*self.items)
            if scale and isinstance(scale, (int, float)):
                grp.scale(float(scale))
            grp.arrange(DOWN, aligned_edge=LEFT, buff=self.buff)
            push_group_to_edge(grp, edge=edge, buff=self.margin)
            self.submobjects = []
            self.add(grp)
        except Exception:
            pass
        return self

class TextColumn(VGroup):
    """
    Auto-wrapping text column that fits within specified width.
    
    Maintains consistent line spacing and supports bullet points.
    Never allows text to spill outside designated area.
    """
    
    def __init__(self, text: str = None, items: list = None, width: float = 6.0,
                 font_size: int = 26, line_spacing: float = 0.3, 
                 bullet_char: str = "•", indent: float = 0.4, **kwargs):
        try:
            super().__init__(**kwargs)
        except Exception:
            VGroup.__init__(self)
        
        self.width = width
        self.font_size = font_size
        self.line_spacing = line_spacing
        self.bullet_char = bullet_char
        self.indent = indent
        self._lines = []
        
        if text:
            self._add_text(text)
        elif items:
            self._add_items(items)
    
    def _wrap_text(self, text: str) -> list:
        """Wrap text to fit within column width."""
        try:
            from textwrap import wrap
            # Estimate chars per line based on width and font size
            chars_per_line = int(self.width * 10 / (self.font_size / 26))
            return wrap(text, width=max(20, chars_per_line))
        except Exception:
            return [text]
    
    def _add_text(self, text: str):
        """Add wrapped text to the column."""
        try:
            lines = self._wrap_text(text)
            for line in lines:
                text_mob = SafeText(line, font_size=self.font_size)
                # Scale if still too wide
                if text_mob.width > self.width:
                    text_mob.scale(self.width / text_mob.width * 0.95)
                self._lines.append(text_mob)
                self.add(text_mob)
            self.arrange(DOWN, aligned_edge=LEFT, buff=self.line_spacing)
        except Exception:
            pass
    
    def _add_items(self, items: list):
        """Add bulleted items to the column."""
        try:
            for item in items:
                if isinstance(item, str):
                    # Wrap each item
                    wrapped = self._wrap_text(item)
                    for i, line in enumerate(wrapped):
                        prefix = f"{self.bullet_char} " if i == 0 else "  "
                        text_mob = SafeText(f"{prefix}{line}", font_size=self.font_size)
                        if text_mob.width > self.width:
                            text_mob.scale(self.width / text_mob.width * 0.95)
                        if i > 0:
                            text_mob.shift(RIGHT * self.indent)
                        self._lines.append(text_mob)
                        self.add(text_mob)
                elif isinstance(item, Mobject):
                    self._lines.append(item)
                    self.add(item)
            self.arrange(DOWN, aligned_edge=LEFT, buff=self.line_spacing)
        except Exception:
            pass
    
    def add_bullet(self, text: str):
        """Add a single bullet point."""
        self._add_items([text])
        return self
    
    def add_paragraph(self, text: str):
        """Add a paragraph of text."""
        self._add_text(text)
        return self
    
    @property
    def lines(self):
        """Get all line mobjects."""
        return self._lines


def responsive_scale(mobject, max_width=None, max_height=None, margin=0.9):
    """
    Auto-scale content to fit available space while maintaining aspect ratio.
    
    Args:
        mobject: Mobject to scale
        max_width: Maximum allowed width
        max_height: Maximum allowed height
        margin: Fraction of max dimensions to use (0.9 = 90%)
    
    Returns:
        The scaled mobject
    """
    try:
        if max_width is None:
            max_width = float(getattr(_cfg, 'frame_width', 14.22)) * margin
        if max_height is None:
            max_height = float(getattr(_cfg, 'frame_height', 8.0)) * margin
        
        if mobject.width > max_width:
            mobject.scale(max_width / mobject.width)
        if mobject.height > max_height:
            mobject.scale(max_height / mobject.height)
        
        return mobject
    except Exception:
        return mobject


# --- PHASE 3: AUTO-SVG INJECTION ---

# Concept-to-icon mappings for auto-fetching SVGs
_CONCEPT_SVG_MAPPINGS = {
    # Mathematics
    'calculus': ['calculator', 'function', 'graph'],
    'algebra': ['calculator', 'function'],
    'geometry': ['geometry', 'triangle', 'compass'],
    'trigonometry': ['triangle', 'function', 'graph'],
    'statistics': ['chart', 'graph'],
    'probability': ['chart'],
    'integral': ['function', 'graph'],
    'derivative': ['function', 'graph'],
    'function': ['function', 'graph'],
    'equation': ['calculator'],
    'matrix': ['calculator'],
    'vector': ['geometry'],
    
    # Physics
    'physics': ['atom', 'magnet', 'wave'],
    'mechanics': ['gear', 'pulley'],
    'electricity': ['lightning'],
    'magnetism': ['magnet'],
    'wave': ['wave'],
    'optics': ['wave'],
    'thermodynamics': ['thermometer'],
    'quantum': ['atom'],
    'relativity': ['atom'],
    'force': ['gear'],
    'energy': ['lightning'],
    'momentum': ['gear'],
    
    # Chemistry
    'chemistry': ['atom', 'molecule', 'beaker'],
    'chemical': ['molecule', 'beaker'],
    'atom': ['atom'],
    'molecule': ['molecule'],
    'reaction': ['beaker', 'flask'],
    'element': ['atom'],
    'compound': ['molecule'],
    'organic': ['molecule'],
    'inorganic': ['molecule'],
    
    # Biology
    'biology': ['dna', 'cell', 'microscope'],
    'cell': ['cell'],
    'dna': ['dna'],
    'genetics': ['dna'],
    'evolution': ['dna', 'plant'],
    'ecology': ['plant', 'animal'],
    'anatomy': ['cell'],
    'physiology': ['cell'],
    
    # Computer Science
    'programming': ['code', 'terminal'],
    'algorithm': ['code', 'function'],
    'data structure': ['code'],
    'computer': ['code', 'terminal'],
    'software': ['code'],
    'code': ['code'],
    
    # General Education
    'education': ['book', 'pencil'],
    'learning': ['book'],
    'study': ['book', 'pencil'],
    'school': ['book', 'pencil', 'ruler'],
    'university': ['book'],
    'lecture': ['book'],
}

def analyze_scene_for_icons(script: str, title: str = None) -> list:
    """
    Analyze scene script/title to determine relevant icons/SVGs to fetch.
    
    Args:
        script: The narration/script text for the scene
        title: Optional scene title
    
    Returns:
        List of relevant icon names to fetch
    """
    try:
        text = (f"{title or ''} {script or ''}").lower()
        found_icons = set()
        
        for concept, icons in _CONCEPT_SVG_MAPPINGS.items():
            if concept in text:
                found_icons.update(icons)
        
        return list(found_icons)[:3]  # Limit to 3 icons per scene
    except Exception:
        return []

def auto_inject_svg(icon_name: str, position=None, scale=0.8, **kwargs):
    """
    Auto-fetch and create an SVG mobject for the given icon name.
    
    Args:
        icon_name: Name of the icon to fetch (e.g., 'atom', 'graph', 'book')
        position: Optional position (e.g., RIGHT * 4)
        scale: Scale factor for the SVG
        **kwargs: Additional arguments for WebSVG
    
    Returns:
        SVGMobject or VGroup fallback
    """
    try:
        # Try to use EnhancedSVGService if available
        try:
            from backend.new_backend.services.enhanced_svg_service import get_svg_service
            svg_service = get_svg_service()
            svg_path = svg_service.search_and_fetch_svg(icon_name)
            if svg_path:
                svg = SVGMobject(svg_path, **kwargs)
                svg.scale(scale)
                if position is not None:
                    svg.move_to(position)
                return svg
        except ImportError:
            pass
        
        # Fallback: Try WebSVG with known mappings
        svg_urls = {
            'atom': 'https://upload.wikimedia.org/wikipedia/commons/3/3d/Atom.svg',
            'molecule': 'https://upload.wikimedia.org/wikipedia/commons/8/8c/Molecule.svg',
            'beaker': 'https://upload.wikimedia.org/wikipedia/commons/9/9f/Beaker.svg',
            'microscope': 'https://upload.wikimedia.org/wikipedia/commons/8/8c/Microscope.svg',
            'dna': 'https://upload.wikimedia.org/wikipedia/commons/2/2c/DNA.svg',
            'cell': 'https://upload.wikimedia.org/wikipedia/commons/8/8c/Cell.svg',
            'book': 'https://upload.wikimedia.org/wikipedia/commons/8/8c/Book.svg',
            'calculator': 'https://upload.wikimedia.org/wikipedia/commons/2/2c/Calculator.svg',
            'graph': 'https://upload.wikimedia.org/wikipedia/commons/8/8c/Graph.svg',
            'triangle': 'https://upload.wikimedia.org/wikipedia/commons/8/8c/Triangle.svg',
            'gear': 'https://upload.wikimedia.org/wikipedia/commons/8/8c/Gear.svg',
            'wave': 'https://upload.wikimedia.org/wikipedia/commons/8/8c/Wave.svg',
            'lightning': 'https://upload.wikimedia.org/wikipedia/commons/2/2c/Lightning.svg',
        }
        
        if icon_name.lower() in svg_urls:
            try:
                svg = WebSVG(svg_urls[icon_name.lower()], **kwargs)
                svg.scale(scale)
                if position is not None:
                    svg.move_to(position)
                return svg
            except Exception:
                pass
        
        # Final fallback: return a simple shape placeholder
        fallback_shapes = {
            'atom': lambda: VGroup(
                Circle(radius=0.3, color=BLUE),
                *[Dot(point=0.5*np.array([np.cos(a), np.sin(a), 0]), color=RED, radius=0.08) 
                  for a in np.linspace(0, 2*np.pi, 3, endpoint=False)]
            ),
            'molecule': lambda: VGroup(
                Dot(ORIGIN, color=RED, radius=0.15),
                Dot(LEFT*0.5, color=BLUE, radius=0.1),
                Dot(RIGHT*0.5, color=BLUE, radius=0.1),
                Line(ORIGIN, LEFT*0.5, color=WHITE),
                Line(ORIGIN, RIGHT*0.5, color=WHITE),
            ),
            'graph': lambda: VGroup(
                Axes(x_range=[-1, 1, 0.5], y_range=[-1, 1, 0.5], x_length=2, y_length=2)
            ),
            'book': lambda: VGroup(
                Rectangle(width=0.8, height=1.0, color=BLUE, fill_opacity=0.8),
                Line(ORIGIN + LEFT*0.1 + UP*0.4, ORIGIN + LEFT*0.1 + DOWN*0.4, color=WHITE),
            ),
        }
        
        if icon_name.lower() in fallback_shapes:
            shape = fallback_shapes[icon_name.lower()]()
            shape.scale(scale)
            if position is not None:
                shape.move_to(position)
            return shape
        
        # Generic circle fallback
        circle = Circle(radius=0.4, color=BLUE, fill_opacity=0.3)
        if position is not None:
            circle.move_to(position)
        return circle
        
    except Exception:
        # Return empty VGroup on any error
        return VGroup()

def create_scene_with_auto_svg(title: str, script: str, content_mobjects: list, 
                                icon_position=RIGHT*5, **kwargs):
    """
    Helper to create a scene layout with automatically fetched SVG icons.
    
    Args:
        title: Scene title
        script: Narration script
        content_mobjects: List of main content mobjects
        icon_position: Where to place the auto-fetched icon
        **kwargs: Additional arguments
    
    Returns:
        VGroup containing the complete scene layout
    """
    try:
        # Analyze content for relevant icons
        relevant_icons = analyze_scene_for_icons(script, title)
        
        # Create layout
        layout = VGroup()
        
        # Add title
        title_mob = TitleBlock(title)
        layout.add(title_mob)
        
        # Add main content
        if content_mobjects:
            content = VGroup(*content_mobjects)
            content.next_to(title_mob, DOWN, buff=0.8)
            layout.add(content)
        
        # Add auto-fetched icon if relevant icons found
        if relevant_icons:
            icon = auto_inject_svg(relevant_icons[0], position=icon_position, scale=0.6)
            if icon and len(icon.submobjects) > 0:
                layout.add(icon)
        
        return layout
    except Exception:
        return VGroup()


# --- PHASE 7: SCENE LAYOUT MANAGER (PREVENTS ALL OVERLAPS) ---

class SceneLayoutManager:
    """
    Central layout manager that tracks all placed elements in a scene.
    Prevents overlaps by maintaining a spatial registry of placed mobjects.
    Supports auto-scrolling when the scene runs out of space.
    
    Usage in generated code:
        layout_mgr = SceneLayoutManager(self)
        layout_mgr.place_title("My Title")
        layout_mgr.place_content(my_diagram, region="LEFT")
        layout_mgr.place_content(my_text, region="RIGHT")
        # If space runs out:
        layout_mgr.scroll_up(amount=2.0)  # Pushes everything up
        layout_mgr.place_content(new_content, region="CENTER")
    """
    
    def __init__(self, scene=None, margin=0.5):
        self._scene = scene
        self._margin = margin
        self._placed: list = []  # List of (mobject, bbox) tuples
        self._title_mob = None
        self._title_height = 0.0
        
        try:
            fw = float(getattr(_cfg, 'frame_width', 14.22))
            fh = float(getattr(_cfg, 'frame_height', 8.0))
        except Exception:
            fw, fh = 14.22, 8.0
        
        self._frame_w = fw
        self._frame_h = fh
        self._half_w = fw / 2.0
        self._half_h = fh / 2.0
        
        # Define regions
        self._content_top = self._half_h - margin  # Start below top
        self._content_bottom = -self._half_h + margin
        self._content_left = -self._half_w + margin
        self._content_right = self._half_w - margin
        
        # Track the lowest y position used (for scroll detection)
        self._lowest_y = self._content_top
        self._scroll_offset = 0.0
    
    def _get_bbox(self, mob):
        """Get bounding box as (xmin, ymin, xmax, ymax)."""
        try:
            bb = mob.get_bounding_box()
            return (float(bb[0][0]), float(bb[0][1]), float(bb[2][0]), float(bb[2][1]))
        except Exception:
            return (0, 0, 1, 1)
    
    def _boxes_overlap(self, b1, b2, buffer=0.15):
        """Check if two bounding boxes overlap (with buffer)."""
        return not (
            b1[2] + buffer < b2[0] or  # b1 right < b2 left
            b2[2] + buffer < b1[0] or  # b2 right < b1 left
            b1[3] + buffer < b2[1] or  # b1 top < b2 bottom
            b2[3] + buffer < b1[1]     # b2 top < b1 bottom
        )
    
    def _find_clear_position(self, mob, preferred_pos, direction=DOWN):
        """Find a position for mob starting from preferred_pos that doesn't overlap."""
        mob.move_to(preferred_pos)
        bbox = self._get_bbox(mob)
        
        # Check against all placed mobjects
        for _, placed_bbox in self._placed:
            if self._boxes_overlap(bbox, placed_bbox):
                # Shift down
                overlap_amount = placed_bbox[1] - bbox[3]  # How far to shift
                shift_y = overlap_amount - 0.3  # Extra buffer
                mob.shift(np.array([0, shift_y, 0]))
                bbox = self._get_bbox(mob)
        
        return mob
    
    def place_title(self, title_text, subtitle=None, animate=True):
        """Place a title at the top of the scene."""
        try:
            title = TitleBlock(str(title_text), subtitle=subtitle)
            title.to_edge(UP, buff=0.5)
            
            self._title_mob = title
            bbox = self._get_bbox(title)
            self._title_height = bbox[3] - bbox[1]
            self._content_top = bbox[1] - 0.4  # Content starts below title
            self._placed.append((title, bbox))
            
            if self._scene and animate:
                self._scene.play(FadeIn(title, shift=DOWN * 0.3), run_time=0.8)
            elif self._scene:
                self._scene.add(title)
            
            return title
        except Exception:
            return VGroup()
    
    def place_content(self, mobject, region="CENTER", animate=True, animation=None):
        """Place content in a specific region, avoiding all overlaps.
        
        Regions: "CENTER", "LEFT", "RIGHT", "BOTTOM_LEFT", "BOTTOM_RIGHT",
                 "BELOW_LAST"
        """
        try:
            # Scale down if too large
            responsive_scale(mobject, 
                             max_width=(self._content_right - self._content_left) * 0.9,
                             max_height=(self._content_top - self._content_bottom) * 0.8)
            
            # Determine target position
            mid_y = (self._content_top + self._content_bottom) / 2
            
            if region == "LEFT":
                target = np.array([self._content_left + mobject.width / 2 + 0.3, mid_y, 0])
            elif region == "RIGHT":
                target = np.array([self._content_right - mobject.width / 2 - 0.3, mid_y, 0])
            elif region == "BOTTOM_LEFT":
                target = np.array([self._content_left + mobject.width / 2 + 0.3, 
                                   self._content_bottom + mobject.height / 2 + 0.3, 0])
            elif region == "BOTTOM_RIGHT":
                target = np.array([self._content_right - mobject.width / 2 - 0.3,
                                   self._content_bottom + mobject.height / 2 + 0.3, 0])
            elif region == "BELOW_LAST":
                if self._placed:
                    last_bbox = self._placed[-1][1]
                    target = np.array([0, last_bbox[1] - mobject.height / 2 - 0.4, 0])
                else:
                    target = np.array([0, mid_y, 0])
            else:  # CENTER
                target = np.array([0, mid_y, 0])
            
            # Move and resolve overlaps
            mobject.move_to(target)
            self._resolve_overlaps(mobject)
            keep_in_frame(mobject, margin=self._margin)
            
            # Track it
            bbox = self._get_bbox(mobject)
            self._placed.append((mobject, bbox))
            self._lowest_y = min(self._lowest_y, bbox[1])
            
            # Animate
            if self._scene and animate:
                if animation:
                    self._scene.play(animation)
                else:
                    self._scene.play(FadeIn(mobject, shift=UP * 0.2), run_time=0.6)
            elif self._scene:
                self._scene.add(mobject)
            
            return mobject
        except Exception:
            if self._scene:
                try:
                    self._scene.add(mobject)
                except Exception:
                    pass
            return mobject
    
    def place_two_columns(self, left_content, right_content, animate=True):
        """Place content in a two-column layout below the title."""
        try:
            avail_w = self._content_right - self._content_left
            col_w = (avail_w - 1.0) / 2  # 1.0 gap between columns
            
            # Scale each to fit column
            for mob in [left_content, right_content]:
                if mob.width > col_w:
                    mob.scale(col_w / mob.width * 0.95)
            
            mid_y = (self._content_top + self._content_bottom) / 2
            
            left_x = self._content_left + col_w / 2 + 0.2
            right_x = self._content_right - col_w / 2 - 0.2
            
            left_content.move_to(np.array([left_x, mid_y, 0]))
            right_content.move_to(np.array([right_x, mid_y, 0]))
            
            # Align tops
            try:
                top_y = max(left_content.get_top()[1], right_content.get_top()[1])
                target_top = self._content_top - 0.3
                left_content.shift(UP * (target_top - left_content.get_top()[1]))
                right_content.shift(UP * (target_top - right_content.get_top()[1]))
            except Exception:
                pass
            
            # Track both
            for mob in [left_content, right_content]:
                keep_in_frame(mob, margin=self._margin)
                bbox = self._get_bbox(mob)
                self._placed.append((mob, bbox))
                self._lowest_y = min(self._lowest_y, bbox[1])
            
            if self._scene and animate:
                self._scene.play(
                    FadeIn(left_content, shift=RIGHT * 0.3),
                    FadeIn(right_content, shift=LEFT * 0.3),
                    run_time=0.8
                )
            elif self._scene:
                self._scene.add(left_content, right_content)
            
            return left_content, right_content
        except Exception:
            return left_content, right_content
    
    def _resolve_overlaps(self, new_mob, max_passes=5):
        """Shift new_mob to avoid overlapping any placed mobjects."""
        for _ in range(max_passes):
            new_bbox = self._get_bbox(new_mob)
            has_overlap = False
            
            for _, placed_bbox in self._placed:
                if self._boxes_overlap(new_bbox, placed_bbox, buffer=0.2):
                    has_overlap = True
                    # Shift down below the conflicting element
                    shift_y = placed_bbox[1] - new_bbox[3] - 0.3
                    new_mob.shift(np.array([0, shift_y, 0]))
                    break
            
            if not has_overlap:
                break
    
    def needs_scroll(self) -> bool:
        """Check if we've run out of vertical space."""
        return self._lowest_y < self._content_bottom + 0.5
    
    def scroll_up(self, amount=2.0, animate=True):
        """Scroll all placed content up to make room for new content."""
        try:
            shift_vec = UP * amount
            all_mobs = VGroup(*[mob for mob, _ in self._placed])
            
            if self._scene and animate:
                self._scene.play(all_mobs.animate.shift(shift_vec), run_time=0.8)
            else:
                all_mobs.shift(shift_vec)
            
            # Update tracked positions
            new_placed = []
            for mob, bbox in self._placed:
                new_bbox = (bbox[0], bbox[1] + amount, bbox[2], bbox[3] + amount)
                new_placed.append((mob, new_bbox))
            self._placed = new_placed
            
            self._lowest_y += amount
            self._scroll_offset += amount
            
        except Exception:
            pass
    
    def clear_content(self, keep_title=True, animate=True):
        """Clear all content (optionally keeping the title)."""
        try:
            mobs_to_remove = []
            new_placed = []
            
            for mob, bbox in self._placed:
                if keep_title and mob is self._title_mob:
                    new_placed.append((mob, bbox))
                else:
                    mobs_to_remove.append(mob)
            
            if mobs_to_remove and self._scene and animate:
                self._scene.play(
                    *[FadeOut(m) for m in mobs_to_remove],
                    run_time=0.5
                )
            elif mobs_to_remove and self._scene:
                for m in mobs_to_remove:
                    self._scene.remove(m)
            
            self._placed = new_placed
            self._lowest_y = self._content_top
            
        except Exception:
            pass
    
    def replace_content(self, old_mob, new_mob, animate=True):
        """Replace old content with new content in the same position."""
        try:
            old_center = old_mob.get_center()
            new_mob.move_to(old_center)
            
            # Update tracking
            self._placed = [(m, b) for m, b in self._placed if m is not old_mob]
            bbox = self._get_bbox(new_mob)
            self._placed.append((new_mob, bbox))
            
            if self._scene and animate:
                self._scene.play(
                    ReplacementTransform(old_mob, new_mob),
                    run_time=0.8
                )
            elif self._scene:
                self._scene.remove(old_mob)
                self._scene.add(new_mob)
            
            return new_mob
        except Exception:
            return new_mob


class WebImageMobject(_RealGroup):
    """Load and display a REAL image from the web as a Manim mobject.
    
    Uses the WebImageService (DuckDuckGo image search) to find and download
    real images. NEVER shows a placeholder - if the image can't be loaded,
    the mobject is simply empty/invisible.
    
    NOTE: Extends _RealGroup (the original manim.Group, NOT the monkey-patched
    VGroup version) because ImageMobject is not a VMobject and cannot be 
    added to a VGroup.
    
    Usage:
        img = WebImageMobject("Civil Rights March 1963", height=3)
        self.play(FadeIn(img))
    """
    
    def __init__(self, query: str, height: float = 3.0, width: float = None,
                 fallback_text: str = None, **kwargs):
        try:
            super().__init__(**kwargs)
        except Exception:
            _RealGroup.__init__(self)
        
        self._query = query
        self._loaded = False
        
        # Try to load a real web image - NO PLACEHOLDERS EVER
        local_path = self._find_and_download_image(query)
        
        if local_path and os.path.exists(local_path):
            try:
                img = ImageMobject(local_path)
                h = height or 3.0
                try:
                    img.set_height(h)
                except (AttributeError, DeprecationWarning):
                    try:
                        img.stretch_to_fit_height(h)
                    except Exception:
                        img.scale(h / max(getattr(img, "height", 1) or 1, 1e-6))
                if width:
                    try:
                        img.set_width(width)
                    except (AttributeError, DeprecationWarning):
                        try:
                            img.stretch_to_fit_width(width)
                        except Exception:
                            pass
                self.add(img)
                self._loaded = True
            except Exception as _e:
                import logging as _log
                _log.getLogger(__name__).warning(f"WebImageMobject: failed to load image for '{query}': {_e}")
        
        # NO PLACEHOLDER - if image failed, this Group stays empty
        # The scene will simply not show an image rather than showing
        # an ugly placeholder rectangle

    def _find_and_download_image(self, query: str):
        """Try to find and download a real image. Returns local path or None."""
        # Method 1: Use the WebImageService (DDGS-based, reliable)
        try:
            from backend.new_backend.services.web_image_service import get_web_image_service
            svc = get_web_image_service()
            result = svc.get_educational_image(query)
            if result and os.path.exists(result):
                return result
        except ImportError:
            pass
        except Exception:
            pass
        
        # Method 2: Direct DDGS image search as last resort
        try:
            try:
                from duckduckgo_search import DDGS
            except ImportError:
                from ddgs import DDGS
            
            with DDGS() as ddgs:
                results = list(ddgs.images(query, max_results=3))
                for r in results:
                    img_url = r.get("image")
                    if not img_url or not img_url.startswith("http"):
                        continue
                    try:
                        import requests as _req
                        import hashlib as _hash
                        import tempfile as _tmp
                        resp = _req.get(img_url, timeout=10, headers={
                            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"
                        })
                        if resp.status_code == 200 and len(resp.content) > 1000:
                            url_hash = _hash.md5(img_url.encode()).hexdigest()
                            ct = resp.headers.get("content-type", "")
                            ext = ".jpg"
                            if "png" in ct:
                                ext = ".png"
                            path = os.path.join(_tmp.gettempdir(), "kodisc_web_images", f"{url_hash}{ext}")
                            os.makedirs(os.path.dirname(path), exist_ok=True)
                            with open(path, "wb") as f:
                                f.write(resp.content)
                            return path
                    except Exception:
                        continue
        except Exception:
            pass
        
        return None


def SafeWebImage(query: str, **kwargs):
    """Safe wrapper for WebImageMobject. NEVER returns a placeholder."""
    try:
        return WebImageMobject(query, **kwargs)
    except Exception:
        return VGroup()


# --- PHASE 8: ENHANCED CODE SANITIZATION HELPERS ---

def sanitize_mobject_kwargs(kwargs: dict) -> dict:
    """
    Sanitize kwargs for Mobject constructors by removing invalid parameters
    and converting common mistakes.
    
    This is a utility function that can be used in custom wrappers.
    """
    try:
        # Remove invalid kwargs
        for invalid in _INVALID_MOBJECT_KWARGS:
            kwargs.pop(invalid, None)
        
        # Convert common mistakes
        # linestyle -> use DashedLine instead
        if 'linestyle' in kwargs:
            del kwargs['linestyle']
        
        # stroke -> stroke_width and stroke_color
        if 'stroke' in kwargs:
            stroke = kwargs.pop('stroke')
            if isinstance(stroke, (int, float)):
                kwargs['stroke_width'] = stroke
        
        # size -> scale (handled after creation)
        if 'size' in kwargs:
            del kwargs['size']
        
        return kwargs
    except Exception:
        return kwargs

# ----------------------------------------------------------------------
# PHASE 2: SCENE LAYOUT MANAGER - Zero Overlap Guarantee
# Tracks all placed elements and prevents overlap automatically.
# ----------------------------------------------------------------------

class SceneLayoutManager:
    """Manages scene layout to prevent element overlap.
    
    ZERO OVERLAP GUARANTEE: This manager tracks all placed elements
    and provides methods to ensure proper spacing.
    
    Key Layout Rules:
    - Title ALWAYS at top via TitleBlock
    - Content below title with next_to(title, DOWN, buff=0.6) minimum
    - Text on ONE side, diagram on OTHER side (two-column layout)
    - ALWAYS FadeOut old content before adding new
    - Scale large objects with .scale(0.65) to fit
    
    Usage:
        layout = SceneLayoutManager(self)  # self is the Scene
        title = layout.add_title("My Title")
        
        # Two-column approach (preferred)
        left_content = layout.add_left(bullet_list)
        right_content = layout.add_right(diagram)
        
        # Or stacked approach
        content = layout.add_below_title(content_group)
    """
    
    # Frame boundaries (with margin)
    FRAME_LEFT = -6.5
    FRAME_RIGHT = 6.5
    FRAME_TOP = 3.5
    FRAME_BOTTOM = -3.5
    TITLE_Y = 3.2
    CONTENT_TOP_Y = 2.0
    
    def __init__(self, scene=None):
        self.scene = scene
        self.placed_elements: list[tuple[Mobject, dict]] = []  # (mobject, bounding_box_dict)
        self.title_element = None
        self.left_column = VGroup()
        self.right_column = VGroup()
        self._current_y = self.CONTENT_TOP_Y
    
    def _get_bounding_box(self, mobject) -> dict:
        """Get bounding box as dict for collision detection."""
        try:
            return {
                'left': mobject.get_left()[0],
                'right': mobject.get_right()[0],
                'top': mobject.get_top()[1],
                'bottom': mobject.get_bottom()[1],
                'center': mobject.get_center()
            }
        except Exception:
            return {'left': 0, 'right': 0, 'top': 0, 'bottom': 0, 'center': ORIGIN}
    
    def _check_collision(self, box1: dict, box2: dict, margin: float = 0.2) -> bool:
        """Check if two bounding boxes overlap with margin."""
        try:
            # Add margin to avoid near-collisions
            return not (
                box1['right'] + margin < box2['left'] or
                box1['left'] - margin > box2['right'] or
                box1['bottom'] - margin > box2['top'] or
                box1['top'] + margin < box2['bottom']
            )
        except Exception:
            return False
    
    def _would_collide(self, mobject, exclude=None) -> bool:
        """Check if mobject would collide with any placed elements."""
        new_box = self._get_bounding_box(mobject)
        for placed, placed_box in self.placed_elements:
            if exclude and placed in exclude:
                continue
            if self._check_collision(new_box, placed_box):
                return True
        return False
    
    def _fit_to_frame(self, mobject, max_width=None, max_height=None) -> Mobject:
        """Scale mobject to fit within frame bounds."""
        try:
            max_width = max_width or (self.FRAME_RIGHT - self.FRAME_LEFT - 1.0)
            max_height = max_height or (self.CONTENT_TOP_Y - self.FRAME_BOTTOM - 0.5)
            
            if mobject.width > max_width:
                mobject.scale(max_width / mobject.width * 0.95)
            if mobject.height > max_height:
                mobject.scale(max_height / mobject.height * 0.95)
            
            # Ensure within frame
            if mobject.get_right()[0] > self.FRAME_RIGHT:
                mobject.shift(LEFT * (mobject.get_right()[0] - self.FRAME_RIGHT + 0.3))
            if mobject.get_left()[0] < self.FRAME_LEFT:
                mobject.shift(RIGHT * (self.FRAME_LEFT - mobject.get_left()[0] + 0.3))
            if mobject.get_top()[1] > self.FRAME_TOP:
                mobject.shift(DOWN * (mobject.get_top()[1] - self.FRAME_TOP + 0.3))
            if mobject.get_bottom()[1] < self.FRAME_BOTTOM:
                mobject.shift(UP * (self.FRAME_BOTTOM - mobject.get_bottom()[1] + 0.3))
            
            return mobject
        except Exception:
            return mobject
    
    def add_title(self, title_text: str, **kwargs) -> Mobject:
        """Add title at top of scene. ALWAYS first element."""
        try:
            title = TitleBlock(title_text, **kwargs)
            title.to_edge(UP, buff=0.5)
            self.title_element = title
            self.placed_elements.append((title, self._get_bounding_box(title)))
            self._current_y = title.get_bottom()[1] - 0.6
            return title
        except Exception:
            return SafeText(title_text).to_edge(UP)
    
    def add_below_title(self, mobject, buff=0.6) -> Mobject:
        """Add content below the title with proper spacing."""
        try:
            mobject = self._fit_to_frame(mobject)
            
            if self.title_element:
                mobject.next_to(self.title_element, DOWN, buff=buff)
            else:
                mobject.move_to(UP * self._current_y)
            
            # Check collision and shift if needed
            while self._would_collide(mobject, exclude=[self.title_element]):
                mobject.shift(DOWN * 0.3)
                if mobject.get_bottom()[1] < self.FRAME_BOTTOM:
                    mobject.scale(0.9)
                    break
            
            self.placed_elements.append((mobject, self._get_bounding_box(mobject)))
            self._current_y = mobject.get_bottom()[1] - 0.4
            return mobject
        except Exception:
            return mobject
    
    def add_left(self, mobject, scale_factor=0.6) -> Mobject:
        """Add to left column (for two-column layout)."""
        try:
            mobject.scale(min(1.0, scale_factor))
            mobject = self._fit_to_frame(mobject, max_width=5.5)
            mobject.move_to(LEFT * 3.5 + UP * (self._current_y - mobject.height/2))
            
            # Ensure no collision with title
            if self.title_element and self._check_collision(
                self._get_bounding_box(mobject), 
                self._get_bounding_box(self.title_element)
            ):
                mobject.next_to(self.title_element, DOWN, buff=0.6)
                mobject.shift(LEFT * 3.5 - mobject.get_center()[0] * RIGHT)
            
            self.left_column.add(mobject)
            self.placed_elements.append((mobject, self._get_bounding_box(mobject)))
            return mobject
        except Exception:
            return mobject
    
    def add_right(self, mobject, scale_factor=0.6) -> Mobject:
        """Add to right column (for two-column layout)."""
        try:
            mobject.scale(min(1.0, scale_factor))
            mobject = self._fit_to_frame(mobject, max_width=5.5)
            mobject.move_to(RIGHT * 3.5 + UP * (self._current_y - mobject.height/2))
            
            # Ensure no collision with title
            if self.title_element and self._check_collision(
                self._get_bounding_box(mobject), 
                self._get_bounding_box(self.title_element)
            ):
                mobject.next_to(self.title_element, DOWN, buff=0.6)
                mobject.shift(RIGHT * 3.5 - mobject.get_center()[0] * LEFT)
            
            self.right_column.add(mobject)
            self.placed_elements.append((mobject, self._get_bounding_box(mobject)))
            return mobject
        except Exception:
            return mobject
    
    def clear_and_add(self, mobject, exclude_title=True) -> tuple:
        """FadeOut all existing content (except title) and add new content.
        
        Returns (fade_out_anim, new_mobject) for use in scene.play().
        """
        try:
            to_remove = []
            for placed, _ in self.placed_elements:
                if exclude_title and placed == self.title_element:
                    continue
                to_remove.append(placed)
            
            # Clear tracking
            self.placed_elements = [(self.title_element, self._get_bounding_box(self.title_element))] if self.title_element and exclude_title else []
            self.left_column = VGroup()
            self.right_column = VGroup()
            self._current_y = self.CONTENT_TOP_Y
            if self.title_element:
                self._current_y = self.title_element.get_bottom()[1] - 0.6
            
            # Add new content
            new_mobject = self.add_below_title(mobject)
            
            if to_remove:
                return FadeOut(VGroup(*to_remove)), new_mobject
            return Wait(0.1), new_mobject
        except Exception:
            return Wait(0.1), mobject
    
    def get_safe_position(self, mobject, preferred_position=ORIGIN) -> np.ndarray:
        """Find a safe position for mobject that doesn't collide with anything."""
        try:
            mobject.move_to(preferred_position)
            
            # Try original position
            if not self._would_collide(mobject):
                return preferred_position
            
            # Try shifting in various directions
            for shift in [DOWN * 0.5, UP * 0.5, LEFT * 1, RIGHT * 1, DOWN * 1, DOWN * 1.5]:
                mobject.move_to(preferred_position + shift)
                if not self._would_collide(mobject):
                    return preferred_position + shift
            
            # Scale down and try again
            mobject.scale(0.8)
            for shift in [DOWN * 0.5, ORIGIN, LEFT * 1, RIGHT * 1]:
                mobject.move_to(preferred_position + shift)
                if not self._would_collide(mobject):
                    return preferred_position + shift
            
            return preferred_position
        except Exception:
            return preferred_position


def ensure_no_overlap(scene, *mobjects, buff=0.3):
    """Utility function to ensure mobjects don't overlap.
    
    Automatically arranges mobjects vertically if they would collide.
    """
    try:
        arranged = VGroup(*mobjects)
        arranged.arrange(DOWN, buff=buff, aligned_edge=LEFT)
        return arranged
    except Exception:
        return VGroup(*mobjects)


def keep_in_frame(mobject, margin=0.3) -> Mobject:
    """Ensure mobject stays within visible frame bounds."""
    try:
        fw = float(getattr(_cfg, 'frame_width', 14.22))
        fh = float(getattr(_cfg, 'frame_height', 8.0))
        
        # Scale if too large
        if mobject.width > fw - 2 * margin:
            mobject.scale((fw - 2 * margin) / mobject.width * 0.95)
        if mobject.height > fh - 2 * margin:
            mobject.scale((fh - 2 * margin) / mobject.height * 0.95)
        
        # Shift into frame
        if mobject.get_right()[0] > fw/2 - margin:
            mobject.shift(LEFT * (mobject.get_right()[0] - fw/2 + margin))
        if mobject.get_left()[0] < -fw/2 + margin:
            mobject.shift(RIGHT * (-fw/2 + margin - mobject.get_left()[0]))
        if mobject.get_top()[1] > fh/2 - margin:
            mobject.shift(DOWN * (mobject.get_top()[1] - fh/2 + margin))
        if mobject.get_bottom()[1] < -fh/2 + margin:
            mobject.shift(UP * (-fh/2 + margin - mobject.get_bottom()[1]))
        
        return mobject
    except Exception:
        return mobject


class AdaptiveLayout(VGroup):
    """Automatically adapts content layout based on what's being displayed.
    
    - If both text and diagram: two-column layout
    - If only text: centered text
    - If only diagram: centered diagram
    - Always ensures title at top
    """
    
    def __init__(self, title=None, text_content=None, diagram=None, **kwargs):
        super().__init__()
        
        try:
            # Title always at top
            if title:
                if isinstance(title, str):
                    self.title = TitleBlock(title)
                else:
                    self.title = title
                self.title.to_edge(UP, buff=0.5)
                self.add(self.title)
            else:
                self.title = None
            
            content_top = self.title.get_bottom()[1] - 0.6 if self.title else 2.5
            
            # Two-column layout
            if text_content and diagram:
                # Text on left
                if isinstance(text_content, str):
                    text_content = SafeText(text_content, font_size=32)
                text_content = keep_in_frame(text_content)
                text_content.scale(min(1.0, 5.5 / max(text_content.width, 0.1)))
                text_content.move_to(LEFT * 3.5 + UP * (content_top - 1.5))
                self.add(text_content)
                
                # Diagram on right
                diagram = keep_in_frame(diagram)
                diagram.scale(min(1.0, 5.5 / max(diagram.width, 0.1)))
                diagram.move_to(RIGHT * 3.5 + UP * (content_top - 1.5))
                self.add(diagram)
                
            elif text_content:
                # Centered text
                if isinstance(text_content, str):
                    text_content = SafeText(text_content, font_size=36)
                text_content = keep_in_frame(text_content)
                text_content.move_to(UP * (content_top - text_content.height/2 - 0.5))
                self.add(text_content)
                
            elif diagram:
                # Centered diagram
                diagram = keep_in_frame(diagram)
                diagram.move_to(UP * (content_top - diagram.height/2 - 0.5))
                self.add(diagram)
                
        except Exception:
            pass


# --- COMPONENT REGISTRY EXPORTS ---
try:
    from backend.kodisc_components.registry import COMPONENTS as _KODISC_COMPONENTS  # type: ignore
    for _name, _obj in (_KODISC_COMPONENTS or {}).items():
        if _name not in globals():
            globals()[_name] = _obj
except Exception:
    pass


# Monkey Patching
def _monkey_patch_manim():
    try:
        import manim

        manim.Text = SafeText
        manim.MathTex = SafeMathTex
        manim.Tex = SafeTex
        manim.Title = SafeTitle
        manim.Arrow = SafeArrow
        manim.Vector = SafeVector
        manim.Line = SafeLine
        manim.ArcBetweenPoints = SafeArcBetweenPoints
        manim.NumberPlane = SafeNumberPlane
        manim.Matrix = SafeMatrix
        manim.Table = SafeTable
        
        # Patch heavy 3D objects
        # For now, we didn't implement SafeParametricSurface/SafeSurface specifically, 
        # but if needed we can alias them to VGroup or safer versions.
        # The prelude had them. Let's add them as VGroup aliases for safety or keeping original if Safe* not implemented.
        pass
    except Exception:
        pass

# Run monkey patch on import
_monkey_patch_manim()


# --- VENDOR-PRIORITY COMPONENT RESOLUTION ---
# Vendor implementations from manim-kodisc-master and manim-Astronomy take priority
# over the local fallback implementations defined earlier in this file.
# This block runs AFTER all local definitions, so it overrides them when vendors are available.
def _apply_vendor_priority():
    """Override local fallback components with vendor implementations when available."""
    _g = globals()
    
    # manim-kodisc vendor components (Card, PiChart, SlopeField, RotatingFunction, etc.)
    try:
        _local_card_impl = _g.get('Card')
        _local_card_suit = _g.get('CardSuit')
        from manim_kodisc.card import Card as _VendorCard, CardSuit as _VendorCardSuit
        _g['CardSuit'] = _VendorCardSuit

        def _normalize_vendor_suit(s):
            try:
                if isinstance(s, _VendorCardSuit):
                    return s
                if _local_card_suit and isinstance(s, _local_card_suit):
                    nm = str(getattr(s, "name", "") or getattr(s, "value", "")).upper()
                else:
                    nm = str(s or "").strip().upper()
                mapping = {
                    "HEART": _VendorCardSuit.HEARTS,
                    "HEARTS": _VendorCardSuit.HEARTS,
                    "DIAMOND": _VendorCardSuit.DIAMONDS,
                    "DIAMONDS": _VendorCardSuit.DIAMONDS,
                    "CLUB": _VendorCardSuit.CLUBS,
                    "CLUBS": _VendorCardSuit.CLUBS,
                    "SPADE": _VendorCardSuit.SPADES,
                    "SPADES": _VendorCardSuit.SPADES,
                }
                return mapping.get(nm)
            except Exception:
                return None

        def _normalize_vendor_value(v):
            try:
                if isinstance(v, (int, np.integer)):
                    return int(v)
                sv = str(v or "").strip().upper()
                face = {"A": 1, "J": 11, "Q": 12, "K": 13}
                if sv in face:
                    return face[sv]
                return int(float(sv))
            except Exception:
                return 1

        def _coerce_card_vmobject(card_obj):
            """Ensure returned card is VMobject-compatible for VGroup usage."""
            try:
                if isinstance(card_obj, VMobject):
                    return card_obj
                if isinstance(card_obj, Mobject):
                    vm_children = [sm for sm in (getattr(card_obj, "submobjects", []) or []) if isinstance(sm, VMobject)]
                    if vm_children:
                        return VGroup(*vm_children)
            except Exception:
                pass
            return None

        def _CardCompat(suit='Hearts', value=1, face_up=True, **kwargs):
            if suit is None:
                suit = 'Hearts'
            if value is None or str(value).strip() == "":
                value = 1

            # Try vendor card with normalized enum/int inputs first.
            try:
                vendor_suit = _normalize_vendor_suit(suit) or _VendorCardSuit.HEARTS
                vendor_value = _normalize_vendor_value(value)
                card = _safe_call(_VendorCard, vendor_suit, vendor_value, face_up=face_up, **kwargs)
                normalized = _coerce_card_vmobject(card)
                if normalized is not None:
                    return normalized
            except Exception:
                pass

            # Fallback to local implementation captured before vendor override.
            try:
                if callable(_local_card_impl):
                    card = _safe_call(_local_card_impl, suit, value, face_up=face_up, **kwargs)
                    normalized = _coerce_card_vmobject(card)
                    if normalized is not None:
                        return normalized
            except Exception:
                pass

            try:
                return VGroup(
                    RoundedRectangle(width=1.2, height=1.8, fill_color=WHITE, fill_opacity=0.85, stroke_color=BLACK),
                    SafeText(f"{value} {suit}", font_size=16),
                )
            except Exception:
                return VGroup()

        # Expose compatibility wrappers. Generated code can call Card(...) safely.
        _g['Card'] = _CardCompat
        _g['SafeCard'] = _CardCompat
    except ImportError:
        pass
    
    try:
        from manim_kodisc.pi_chart import PiChart as _VendorPiChart
        _g['PiChart'] = _VendorPiChart
        def _SafePiChartVendor(data=None, **kwargs):
            try:
                return _safe_call(_VendorPiChart, data, **kwargs) or SafeText('PiChart')
            except Exception:
                return SafeText('PiChart')
        _g['SafePiChart'] = _SafePiChartVendor
    except ImportError:
        pass
    
    try:
        from manim_kodisc.slope_field import SlopeField as _VendorSlopeField
        _g['SlopeField'] = _VendorSlopeField
    except ImportError:
        pass
    
    try:
        _local_rotating_impl = _g.get("RotatingFunction")
        from manim_kodisc.rotating_function import RotatingFunction as _VendorRotFunc

        def _normalize_rot_inputs(args, kwargs):
            a = list(args or [])
            kw = dict(kwargs or {})

            func = a.pop(0) if a else kw.pop("func", kw.pop("function", None))
            if func is None:
                func = lambda x: 0.0

            axis = kw.pop("axis", kw.pop("rotation_axis", kw.pop("about_axis", None)))
            x_range = kw.pop("x_range", kw.pop("domain", kw.pop("u_range", kw.pop("x_domain", None))))
            x_min = kw.pop("x_min", None)
            x_max = kw.pop("x_max", None)
            if x_range is None and x_min is not None and x_max is not None:
                x_range = [x_min, x_max]

            if a and axis is None:
                cand = a.pop(0)
                if isinstance(cand, str):
                    axis = cand
                elif isinstance(cand, (list, tuple, np.ndarray)):
                    try:
                        vals = [float(v) for v in list(cand)]
                        if len(vals) >= 3 and abs(vals[2]) > 0:
                            axis = cand
                        elif len(vals) >= 2 and abs(abs(vals[0]) + abs(vals[1]) - 1.0) < 0.45:
                            axis = cand
                        else:
                            x_range = x_range or vals[:2]
                    except Exception:
                        axis = cand
                else:
                    axis = cand

            if a and x_range is None:
                cand = a.pop(0)
                try:
                    vals = [float(v) for v in list(cand)]
                    if len(vals) >= 2:
                        x_range = vals[:2]
                except Exception:
                    pass

            if axis is None:
                axis = RIGHT
            else:
                try:
                    _, axis_kind = _normalize_rot_axis(axis)
                    axis = RIGHT if axis_kind == "x" else UP
                except Exception:
                    pass

            try:
                x_range = _normalize_rot_x_range(x_range)
            except Exception:
                x_range = [-2.0, 2.0]
            return func, axis, x_range, kw

        def _RotatingFunctionCompat(*args, **kwargs):
            func, axis, x_range, kw = _normalize_rot_inputs(args, kwargs)

            # Try vendor implementation with multiple common signatures.
            try:
                out = _safe_call(_VendorRotFunc, func, axis=axis, x_range=x_range, **kw)
                if out is not None:
                    return out
            except Exception:
                pass
            try:
                out = _safe_call(_VendorRotFunc, func, axis, x_range, **kw)
                if out is not None:
                    return out
            except Exception:
                pass
            try:
                out = _safe_call(_VendorRotFunc, func, axis=axis, **kw)
                if out is not None:
                    return out
            except Exception:
                pass

            # Fallback to local robust implementation.
            try:
                if callable(_local_rotating_impl):
                    out = _safe_call(_local_rotating_impl, func, axis=axis, x_range=x_range, **kw)
                    if out is not None:
                        return out
            except Exception:
                pass
            return VGroup()

        _g["RotatingFunction"] = _RotatingFunctionCompat
        _g["SafeRotatingFunction"] = _RotatingFunctionCompat
    except ImportError:
        pass
    
    try:
        from manim_kodisc.particle_simulation import ParticleSimulation as _VendorParticleSim
        _g['ParticleSimulation'] = _VendorParticleSim
    except ImportError:
        pass
    
    try:
        from manim_kodisc.force_diagram import ForceDiagram as _VendorForceDiagram
        _g['ForceDiagram'] = _VendorForceDiagram
    except ImportError:
        pass
    
    # manim-Astronomy vendor components (Star, Planet, etc.)
    try:
        from manim_Astronomy.stellar_objects import Star as _VendorStar

        def _StarCompat(*args, **kwargs):
            try:
                kw = dict(kwargs or {})
                if "position" in kw and "center" not in kw:
                    kw["center"] = kw.pop("position")
                star = _safe_call(_VendorStar, *args, **kw)
                if star is not None:
                    return star
            except Exception:
                pass
            return _safe_call(SafeStar, *args, **kwargs) or Dot3D(radius=0.25, color=YELLOW)

        _g['Star'] = _StarCompat
        _g['SafeStar'] = _StarCompat
    except ImportError:
        _g['Star'] = SafeStar
        _g['SafeStar'] = SafeStar
    
    try:
        from manim_Astronomy.stellar_objects import Planet as _VendorPlanet

        def _PlanetCompat(*args, **kwargs):
            try:
                kw = dict(kwargs or {})
                if "position" in kw and "center" not in kw:
                    kw["center"] = kw.pop("position")
                # These are common LLM/vendor mismatch kwargs and can crash some Planet impls.
                kw.pop("texture", None)
                kw.pop("atmosphere", None)
                kw.pop("include_atmosphere", None)
                planet = _safe_call(_VendorPlanet, *args, **kw)
                if planet is not None:
                    return planet
            except Exception:
                pass
            return _safe_call(SafePlanet, *args, **kwargs) or Dot3D(radius=0.2, color=BLUE)

        _g['Planet'] = _PlanetCompat
        _g['SafePlanet'] = _PlanetCompat
    except ImportError:
        _g['Planet'] = SafePlanet
        _g['SafePlanet'] = SafePlanet
    
    try:
        from manim_Astronomy.stellar_objects import SpaceTimeFabric as _VendorSTF
        _g['SpaceTimeFabric'] = _VendorSTF
    except ImportError:
        try:
            _g['SpaceTimeFabric'] = SafeSpaceTimeFabric
        except Exception:
            pass
    
    try:
        from manim_Astronomy.stellar_objects import HubbleSpaceTelescope as _VendorHST
        _g['HubbleSpaceTelescope'] = _VendorHST
    except ImportError:
        try:
            _g['HubbleSpaceTelescope'] = SafeHubble
        except Exception:
            pass
    
    try:
        from manim_Astronomy.stellar_objects import JamesWebbSpaceTelescope as _VendorJWST
        _g['JamesWebbSpaceTelescope'] = _VendorJWST
    except ImportError:
        try:
            _g['JamesWebbSpaceTelescope'] = SafeJWST
        except Exception:
            pass

_apply_vendor_priority()


# --- COMPATIBILITY STUBS for common LLM hallucinations ---
# These prevent NameError for symbols LLMs frequently reference but don't exist in Manim.

# Pyramid: LLMs hallucinate this; approximate with a Cone
try:
    Pyramid
except NameError:
    def Pyramid(base_radius=1.5, height=2, color=BLUE, fill_opacity=0.6, **kwargs):
        """Compatibility stub: Pyramid approximated as a Cone."""
        try:
            return SafeCone(base_radius=base_radius, height=height, color=color, fill_opacity=fill_opacity, **kwargs)
        except Exception:
            return VGroup()

# MoveTo: LLMs write MoveTo(obj, target) but it's not a Manim animation
try:
    MoveTo
except NameError:
    class MoveTo:
        """Compatibility stub: MoveTo(obj, target) -> obj.animate.move_to(target)."""
        def __new__(cls, mobject, target, **kwargs):
            try:
                return mobject.animate.move_to(target)
            except Exception:
                return Wait(0.1)

# fix_in_frame: LLMs call obj.fix_in_frame() which doesn't exist on Text/SafeText
# We monkey-patch a fallback onto Mobject so it never crashes
try:
    from manim import Mobject as _MobjectBase
    if not hasattr(_MobjectBase, 'fix_in_frame'):
        def _fix_in_frame_compat(self):
            """Compatibility stub: fix_in_frame -> keep_in_frame."""
            try:
                keep_in_frame(self)
            except Exception:
                pass
            return self
        _MobjectBase.fix_in_frame = _fix_in_frame_compat
except Exception:
    pass

# RingSystem: common hallucinated astronomy helper.
try:
    RingSystem
except NameError:
    def RingSystem(
        center=ORIGIN,
        planet_radius=0.28,
        ring_width=1.0,
        ring_height=0.38,
        planet_color=BLUE,
        ring_color=GREY_B,
        tilt=20 * DEGREES,
        **kwargs,
    ):
        try:
            c = np.array(center if center is not None else ORIGIN, dtype=float)
            body = SafePlanet(radius=planet_radius, color=planet_color)
            if hasattr(body, "move_to"):
                body.move_to(c)
            ring = Ellipse(width=max(0.4, float(ring_width)), height=max(0.15, float(ring_height)))
            ring.set_stroke(color=ring_color, width=2.0, opacity=0.9)
            ring.set_fill(opacity=0.0)
            ring.move_to(c)
            try:
                ring.rotate(float(tilt))
            except Exception:
                pass
            grp = _RealGroup(ring, body)
            return grp
        except Exception:
            return _RealGroup(Dot(radius=0.2, color=planet_color))

# Compatibility patch: ignore unsupported dash kwargs on set_stroke.
try:
    _orig_vm_set_stroke = VMobject.set_stroke

    def _set_stroke_compat(self, *args, **kwargs):
        try:
            kwargs.pop("dash_length", None)
            kwargs.pop("dash_offset", None)
        except Exception:
            pass
        return _orig_vm_set_stroke(self, *args, **kwargs)

    VMobject.set_stroke = _set_stroke_compat
except Exception:
    pass

# Compatibility patch: accept about_point kwarg form across Manim versions.
try:
    _orig_apply_points_about = Mobject.apply_points_function_about_point

    def _apply_points_about_compat(self, func, about_point=None, about_edge=None, **kwargs):
        try:
            if about_point is not None:
                try:
                    return _orig_apply_points_about(self, func, about_point)
                except TypeError:
                    pass
            return _orig_apply_points_about(self, func)
        except Exception:
            return self

    Mobject.apply_points_function_about_point = _apply_points_about_compat
except Exception:
    pass

# Compatibility patch: provide Axes/ThreeDAxes.plot_line(...) helper when missing.
# LLMs often hallucinate plot_line for trajectory/path plotting.
try:
    def _plot_line_compat(self, func, t_range=None, **kwargs):
        try:
            tr = list(t_range) if isinstance(t_range, (list, tuple)) else [0, 1]
            if len(tr) < 2:
                tr = [0, 1]
            # Strip non-ParametricFunction kwargs that occasionally leak in.
            kwargs.pop("edge", None)
            kwargs.pop("aligned_edge", None)

            def _safe_point(t):
                try:
                    out = func(t)
                    arr = np.array(out, dtype=float).reshape(-1)
                    if arr.size >= 3:
                        if hasattr(self, "c2p"):
                            return self.c2p(float(arr[0]), float(arr[1]), float(arr[2]))
                        return np.array([float(arr[0]), float(arr[1]), float(arr[2])])
                    if arr.size == 2:
                        if hasattr(self, "c2p"):
                            return self.c2p(float(arr[0]), float(arr[1]), 0.0)
                        return np.array([float(arr[0]), float(arr[1]), 0.0])
                    y = float(arr[0]) if arr.size == 1 else 0.0
                    if hasattr(self, "c2p"):
                        return self.c2p(float(t), y, 0.0)
                    return np.array([float(t), y, 0.0])
                except Exception:
                    if hasattr(self, "c2p"):
                        return self.c2p(float(t), 0.0, 0.0)
                    return np.array([float(t), 0.0, 0.0])

            return ParametricFunction(_safe_point, t_range=tr, **kwargs)
        except Exception:
            return VGroup()

    if not hasattr(Axes, "plot_line"):
        Axes.plot_line = _plot_line_compat
except Exception:
    pass

try:
    if 'ThreeDAxes' in globals() and not hasattr(ThreeDAxes, "plot_line"):
        ThreeDAxes.plot_line = _plot_line_compat  # type: ignore[attr-defined]
except Exception:
    pass


# Export all - Dynamic export ensures ALL Manim objects (BackgroundRect, SurroundingRectangle, etc.) are available
# This fixes NameError issues when LLM-generated code uses standard Manim objects not in the restrictive list
__all__ = [name for name in dir() if not name.startswith("_")]
