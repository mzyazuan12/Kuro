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

class SubstitutionScene(Scene):
    def construct(self):
        # Title
        title = Text("Substitution Strategy", font_size=36)
        title.to_edge(UP)
        
        # Substitution definition
        substitution = MathTex(r"u = \sqrt{\cot(x)}", font_size=36)
        substitution.next_to(title, DOWN, buff=1)
        
        # Derivation steps
        step1 = MathTex(r"u^2 = \cot(x)", font_size=30)
        step2 = MathTex(r"2u \, du = -\csc^2(x) \, dx", font_size=30)
        step3 = MathTex(r"dx = \frac{-2u}{\csc^2(x)} \, du", font_size=30)
        
        steps = VGroup(step1, step2, step3).arrange(DOWN, buff=0.5)
        steps.next_to(substitution, DOWN, buff=1)
        
        # Box around key result
        box = SurroundingRectangle(step3, buff=0.2, color=YELLOW)
        
        # Animate
        self.play(Write(title))
        self.play(Write(substitution))
        self.play(Write(step1))
        self.play(Write(step2))
        self.play(Write(step3))
        self.play(Create(box))
        self.wait(2)
