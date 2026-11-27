#!/usr/bin/env python3
import sys
import os

# Add Kodisc path
sys.path.insert(0, '/Users/mac/project6/backend/manim-kodisc-master/src')

from manim import *

# Import additional color constants
try:
    from manim_color_constants import *
except ImportError:
    # Define essential colors if import fails
    BROWN = "#8B4513"
    LIGHT_BROWN = "#A0522D"
    DARK_BROWN = "#654321"
    OXYGEN = "#FF6B6B"
    CARBON = "#2C2C2C"
    NITROGEN = "#3498DB"
    HYDROGEN = "#FFFFFF"

# Layout helpers to reduce overlapping between text and graphs
def _reserve_text_top(text_mobj: Mobject, y_offset: float = 3.0):
    try:
        text_mobj.to_edge(UP)
        text_mobj.shift(DOWN * (max(0.0, 3.5 - y_offset)))
    except Exception:
        pass

def _place_graph_bottom(graph_mobj: Mobject):
    try:
        graph_mobj.to_edge(DOWN)
    except Exception:
        pass

# Import Kodisc components
try:
    from card import Card
    from pi_chart import PiChart
    from web_image import WebImage
    from web_svg import WebSVG
    from particle_simulation import ParticleSimulation
    from rotating_function import RotatingFunction
    from slope_field import SlopeField
except ImportError as e:
    print(f"Warning: Could not import Kodisc component: {e}")

# Unicode-safe helpers and compatibility shims for non-Latin scripts
# Wrap MathTex/Tex to auto-fallback to Text when LaTeX cannot compile or content is non-ASCII
try:
    _RealMathTex = MathTex  # type: ignore
except Exception:  # pragma: no cover
    _RealMathTex = None  # type: ignore

try:
    _RealTex = Tex  # type: ignore
except Exception:  # pragma: no cover
    _RealTex = None  # type: ignore

def _should_use_text_fallback(s: str) -> bool:
    try:
        # Use Text if string contains any non-ASCII. Avoid backslash heuristics to prevent escaping issues.
        return any(ord(c) > 127 for c in s)
    except Exception:
        return True

def MathTex(s: str, **kwargs):  # type: ignore
    try:
        if _should_use_text_fallback(s) or _RealMathTex is None:
            return Text(s, **kwargs)
        try:
            return _RealMathTex(s, **kwargs)
        except Exception:
            return Text(s, **kwargs)
    except Exception:
        return Text(s, **kwargs)

def Tex(s: str, **kwargs):  # type: ignore
    try:
        if _should_use_text_fallback(s) or _RealTex is None:
            return Text(s, **kwargs)
        try:
            return _RealTex(s, **kwargs)
        except Exception:
            return Text(s, **kwargs)
    except Exception:
        return Text(s, **kwargs)

# Keep a convenience wrapper for explicit safe usage with reserved layout space
def SafeMath(content, **kwargs):
    try:
        m = None
        if _should_use_text_fallback(content):
            m = Text(content, **kwargs)
        else:
            m = MathTex(content, **kwargs)
        _reserve_text_top(m)
        return m
    except Exception:
        m = Text(content, **kwargs)
        _reserve_text_top(m)
        return m

# Backwards-compat alias so any MathText(...) also routes through our MathTex wrapper
MathText = MathTex  # type: ignore

# Title shim: if non-ASCII text is provided, use Text instead of LaTeX-based Title
try:
    _RealTitle = Title  # type: ignore
except Exception:
    _RealTitle = None  # type: ignore

def Title(text, *args, **kwargs):  # type: ignore
    try:
        if _should_use_text_fallback(str(text)) or _RealTitle is None:
            return Text(str(text), *args, **kwargs).to_edge(UP)
        try:
            return _RealTitle(text, *args, **kwargs)
        except Exception:
            return Text(str(text), *args, **kwargs).to_edge(UP)
    except Exception:
        return Text(str(text), *args, **kwargs).to_edge(UP)

# 3D helpers for broader Manim compatibility
try:
    from manim import ThreeDScene, ThreeDAxes, Cube
except Exception:
    ThreeDScene = Scene  # type: ignore
    class ThreeDAxes(Axes):
        pass
    class Cube(VGroup):
        def __init__(self, side_length=2.0, **kwargs):
            super().__init__(**kwargs)
            s = side_length
            self.add(Square(s), Square(s))

# Safe math helper and compatibility alias
def SafeMath(content, **kwargs):
    try:
        if any(ord(c) > 127 for c in content):
            return Text(content, **kwargs)
        return MathTex(content, **kwargs)
    except Exception:
        return Text(content, **kwargs)

# User's Manim code
from manim import *

class FinalCalculation(Scene):
    def construct(self):
        title = Tex("Final Calculation").to_edge(UP)
        
        at_4_value = MathTex(
            "\text{At } x=4: \frac{1024}{5} - 732 + \frac{1664}{3} = \frac{3072-10980+8320}{15} = \frac{412}{15}"
        ).next_to(title, DOWN, buff=0.5).scale(0.7)
        at_1_value = MathTex(
            "\text{At } x=1: \frac{1}{5} + 3 + \frac{26}{3} = \frac{3+45+130}{15} = \frac{178}{15}"
        ).next_to(at_4_value, DOWN, buff=0.3).scale(0.7)
        
        self.play(Write(title))
        self.play(Write(at_4_value))
        self.play(Write(at_1_value))
        self.wait(3)
        
        difference = MathTex(
            "\text{Difference: } \frac{412}{15} - \frac{178}{15} = \frac{234}{15} = \frac{78}{5}"
        ).next_to(at_1_value, DOWN, buff=0.5)
        self.play(Write(difference))
        self.wait(2)
        
        volume_result = MathTex(
            "V = \\pi \\cdot \\frac{78}{5} = \\frac{78\\pi}{5}"
        ).next_to(difference, DOWN, buff=0.8)
        box = SurroundingRectangle(volume_result, color=YELLOW)
        
        self.play(Write(volume_result))
        self.play(Create(box))
        self.wait(4)
