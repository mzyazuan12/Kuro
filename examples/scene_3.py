#!/usr/bin/env python3
import sys
import os

# Add Kodisc path
sys.path.insert(0, '/Users/mac/project6/backend/manim-kodisc-master/src')

from manim import *
from manim import config as _config
import numpy as np

# Background configuration
try:
    if True:
        try:
            _config.background_color = '#000000'
        except Exception:
            pass
    if False:
        try:
            _config.transparent = True
            _config.background_opacity = 0.0
        except Exception:
            pass
except Exception:
    pass

# Global flag for LaTeX availability
_LATEX_OK = True

from manim import *

class TransformScene(Scene):
    def construct(self):
        # Title
        title = Text("Transforming the Integral", font_size=36)
        title.to_edge(UP)
        
        # Original integral
        original = MathTex(r"\int \sqrt{\cot(x)} \, dx", font_size=36)
        original.next_to(title, DOWN, buff=0.8)
        
        # After substitution
        substituted = MathTex(r"\int u \cdot \frac{-2u}{\csc^2(x)} \, du", font_size=36)
        substituted.next_to(original, DOWN, buff=0.8)
        
        # Identity
        identity = MathTex(r"\csc^2(x) = \cot^2(x) + 1 = u^4 + 1", font_size=36)
        identity.next_to(substituted, DOWN, buff=0.8)
        
        # Final form
        final_form = MathTex(r"\int \frac{-2u^2}{u^4 + 1} \, du", font_size=36)
        final_form.next_to(identity, DOWN, buff=0.8)
        
        # Animate
        self.play(Write(title))
        self.play(Write(original))
        self.play(Write(substituted))
        self.play(Write(identity))
        self.play(Write(final_form))
        self.wait(2)
