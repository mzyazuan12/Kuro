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

class PartialFractionScene(Scene):
    def construct(self):
        # Title
        title = Text("Partial Fraction Decomposition", font_size=36)
        title.to_edge(UP)
        
        # Integral to decompose
        integral = MathTex(r"\int \frac{-2u^2}{u^4 + 1} \, du", font_size=36)
        integral.next_to(title, DOWN, buff=0.8)
        
        # Factoring
        factoring = MathTex(r"u^4 + 1 = (u^2 + \sqrt{2}u + 1)(u^2 - \sqrt{2}u + 1)", font_size=30)
        factoring.next_to(integral, DOWN, buff=0.8)
        
        # Decomposition form
        decomposition = MathTex(r"\frac{-2u^2}{u^4 + 1} = \frac{Au + B}{u^2 + \sqrt{2}u + 1} + \frac{Cu + D}{u^2 - \sqrt{2}u + 1}", font_size=24)
        decomposition.next_to(factoring, DOWN, buff=0.5)
        
        # Solution
        solution = MathTex(r"A = \frac{\sqrt{2}}{2}, B = 0, C = -\frac{\sqrt{2}}{2}, D = 0", font_size=24)
        solution.next_to(decomposition, DOWN, buff=0.5)
        
        # Animate
        self.play(Write(title))
        self.play(Write(integral))
        self.play(Write(factoring))
        self.play(Write(decomposition))
        self.play(Write(solution))
        self.wait(2)
