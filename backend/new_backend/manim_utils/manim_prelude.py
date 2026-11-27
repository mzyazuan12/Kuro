"""
Simplified Manim prelude generator.

This module generates a clean, minimal prelude for Manim scenes that includes:
- Safe text/math rendering with LaTeX fallbacks
- Color constant fixes
- 3D scene helpers
- Layout utilities
"""


def build_minimal_prelude(bg_color: str = "#000000", transparent: bool = False, 
                         language: str | None = None, latex_available: bool = False) -> str:
    """
    Build a minimal, efficient prelude for Manim scenes.
    
    Args:
        bg_color: Background color for the scene
        transparent: Whether to use transparent background
        language: Language code for font selection
        latex_available: Whether LaTeX toolchain is available
    
    Returns:
        Complete prelude code as a string
    """
    
    latex_ok = "True" if latex_available else "False"
    lang = (language or "").lower()
    
    lines = [
        "from manim import *",
        "from manim import config as _cfg",
        "import numpy as np",
        "import warnings as _w",
        "",
        "# Silence warnings",
        "try:",
        "    _w.filterwarnings('ignore', category=SyntaxWarning)",
        "except Exception:",
        "    pass",
        "",
    ]
    
    # Background configuration
    if bg_color or transparent:
        lines.extend([
            "# Background configuration",
            "try:",
        ])
        if bg_color:
            lines.append(f"    _cfg.background_color = {bg_color!r}")
        if transparent:
            lines.extend([
                "    _cfg.transparent = True",
                "    _cfg.background_opacity = 0.0",
            ])
        lines.extend([
            "except Exception:",
            "    pass",
            "",
        ])
    
    # Language/Font support
    lines.extend([
        "# Font selection",
        f"_LANG = {lang!r}",
        "_FONTS = {",
        "    'zh': 'PingFang SC',",
        "    'ja': 'Hiragino Sans',",
        "    'ko': 'Apple SD Gothic Neo',",
        "    'ar': 'Geeza Pro',",
        "    'default': 'Helvetica'",
        "}",
        "_DEFAULT_FONT = _FONTS.get(_LANG, _FONTS['default'])",
        "",
    ])
    
    # Safe text/LaTeX wrappers
    lines.extend([
        f"# LaTeX availability: {latex_ok}",
        f"_LATEX_OK = {latex_ok}",
        "",
        "def SafeText(text, font=None, **kwargs):",
        "    try:",
        "        if font is None:",
        "            kwargs['font'] = _DEFAULT_FONT",
        "        return Text(str(text), **kwargs)",
        "    except Exception:",
        "        return Text(str(text))",
        "",
        "def SafeTex(*args, **kwargs):",
        "    if _LATEX_OK:",
        "        try:",
        "            return Tex(*args, **kwargs)",
        "        except Exception:",
        "            pass",
        "    # Fallback to formatted text",
        "    s = str(args[0]) if args else ''",
        "    s = s.replace(r'\\int', '∫').replace(r'\\ln', 'ln')",
        "    return SafeText(s, font_size=kwargs.get('font_size', 32))",
        "",
        "def SafeMathTex(*args, **kwargs):",
        "    if _LATEX_OK:",
        "        try:",
        "            return MathTex(*args, **kwargs)",
        "        except Exception:",
        "            pass",
        "    # Fallback",
        "    s = str(args[0]) if args else ''",
        "    s = s.replace(r'\\int', '∫').replace(r'\\frac{1}{x}', '1/x')",
        "    return SafeText(s, font_size=kwargs.get('font_size', 32))",
        "",
    ])
    
    # 3D helpers (only if needed)
    lines.extend([
        "# 3D scene detection",
        "def _is_3d_scene():",
        "    try:",
        "        import inspect",
        "        frame = inspect.currentframe()",
        "        while frame:",
        "            if 'self' in frame.f_locals:",
        "                obj = frame.f_locals['self']",
        "                if 'ThreeDScene' in str(type(obj).__mro__):",
        "                    return True",
        "            frame = frame.f_back",
        "        return False",
        "    except Exception:",
        "        return False",
        "",
    ])
    
    # Essential edu helpers
    lines.extend([
        "# Educational components",
        "def ProgramContainer(title='Code', code='', **kwargs):",
        "    try:",
        "        header = SafeText(title, font_size=28)",
        "        body_lines = code.splitlines()[:20]  # Limit lines",
        "        body = VGroup(*[SafeText(ln, font_size=16, font='Menlo') for ln in body_lines])",
        "        body.arrange(DOWN, aligned_edge=LEFT, buff=0.1)",
        "        content = VGroup(header, body)",
        "        content.arrange(DOWN, buff=0.3)",
        "        if content.width > 12:",
        "            content.scale(12 / content.width)",
        "        if content.height > 6:",
        "            content.scale(6 / content.height)",
        "        bg = RoundedRectangle(",
        "            width=content.width + 0.6,",
        "            height=content.height + 0.6,",
        "            corner_radius=0.1,",
        "            fill_opacity=0.1",
        "        )",
        "        return VGroup(bg, content)",
        "    except Exception:",
        "        return SafeText('Code')",
        "",
        "def ExplainerPanel(lines, title='', **kwargs):",
        "    try:",
        "        items = [SafeText(title, font_size=28)] if title else []",
        "        for ln in (lines or []):",
        "            items.append(SafeText(str(ln), font_size=22))",
        "        panel = VGroup(*items)",
        "        panel.arrange(DOWN, aligned_edge=LEFT, buff=0.2)",
        "        if panel.width > 12:",
        "            panel.scale(12 / panel.width)",
        "        bg = RoundedRectangle(",
        "            width=panel.width + 0.5,",
        "            height=panel.height + 0.4,",
        "            corner_radius=0.1,",
        "            fill_opacity=0.1",
        "        )",
        "        return VGroup(bg, panel)",
        "    except Exception:",
        "        return SafeText('Panel')",
        "",
    ])
    
    # Pin text to 2D in 3D scenes
    lines.extend([
        "# Auto-pin text to 2D in 3D scenes",
        "try:",
        "    _Scene_add_original = Scene.add",
        "except Exception:",
        "    _Scene_add_original = None",
        "",
        "def _smart_add(self, *mobjs):",
        "    if _Scene_add_original and _is_3d_scene():",
        "        text_types = (Text, Tex, MathTex) if _LATEX_OK else (Text,)",
        "        fixed = [m for m in mobjs if isinstance(m, text_types)]",
        "        rest = [m for m in mobjs if m not in fixed]",
        "        if fixed:",
        "            try:",
        "                self.add_fixed_in_frame_mobjects(*fixed)",
        "            except Exception:",
        "                rest.extend(fixed)",
        "        if rest:",
        "            return _Scene_add_original(self, *rest)",
        "    elif _Scene_add_original:",
        "        return _Scene_add_original(self, *mobjs)",
        "",
        "if _Scene_add_original:",
        "    Scene.add = _smart_add",
        "",
    ])
    
    # Color constant fixes (minimal)
    lines.extend([
        "# Ensure BROWN exists (missing in some Manim versions)",
        "try:",
        "    BROWN",
        "except NameError:",
        "    BROWN = '#A0522D'",
        "",
    ])
    
    return "\n".join(lines) + "\n"


def build_component_stubs() -> str:
    """
    Build stub definitions for advanced components that might not be available.
    
    Returns minimal fallback implementations.
    """
    return """
# Component stubs for manim_kodisc compatibility
try:
    import sys as _sys, types as _types
    _mk = _sys.modules.get('manim_kodisc') or _types.ModuleType('manim_kodisc')
    _sys.modules['manim_kodisc'] = _mk
    
    # Stub implementations
    def Card(suit, value, **kwargs):
        try:
            rect = RoundedRectangle(width=1.2, height=1.8, fill_color=WHITE, 
                                   fill_opacity=0.8, stroke_color=BLACK)
            text = SafeText(f'{value}\\n{suit}', font_size=18)
            return VGroup(rect, text)
        except Exception:
            return SafeText(f'{value} {suit}')
    
    class CardSuit:
        HEARTS = 'Hearts'
        DIAMONDS = 'Diamonds'
        CLUBS = 'Clubs'
        SPADES = 'Spades'
    
    _mk.Card = Card
    _mk.CardSuit = CardSuit
    _mk._KODISC_AVAILABLE = True
except Exception:
    pass
"""

