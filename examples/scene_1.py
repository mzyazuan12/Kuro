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

class IntroScene(Scene):
    def construct(self):
        # Title
        title = Text("Integration of sqrt(cot(x))", font_size=40)
        title.to_edge(UP)
        
        # Problem statement
        problem = MathTex(r"\int \sqrt{\cot(x)} \, dx", font_size=40)
        problem.next_to(title, DOWN, buff=1)
        
        # Explanation text
        explanation = Text(
            "We'll solve this using substitution and trigonometric identities.", 
            font_size=24
        )
        explanation.next_to(problem, DOWN, buff=1)
        
        # Function graph
        axes = Axes(
            x_range=[0, 2*PI, PI/2],
            y_range=[-2, 2, 1],
            x_length=8,
            y_length=4,
            tips=False
        ).next_to(explanation, DOWN, buff=0.5)
        
        cot_graph = axes.plot(lambda x: np.sqrt(1/np.tan(x)) if np.tan(x) > 0 else 0, 
                             x_range=[0.1, PI/2-0.1], color=YELLOW)
        cot_label = axes.get_graph_label(cot_graph, label=r"y = \sqrt{\cot(x)}")
        
        # Animate elements
        self.play(Write(title))
        self.play(Write(problem))
        self.play(Write(explanation))
        self.play(Create(axes))
        self.play(Create(cot_graph), Write(cot_label))
        self.wait(2)
