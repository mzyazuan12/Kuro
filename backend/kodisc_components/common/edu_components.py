from __future__ import annotations

from typing import List, Optional

import numpy as np
from manim import *

try:
    # Reuse WebSVG if available inside this package
    from .web_svg import WebSVG  # type: ignore
except Exception:
    WebSVG = None  # type: ignore


class ExplainerPanel(VGroup):
    """
    A semi-transparent rounded rectangle with stacked Text lines for narration.
    Useful to keep text readable without overlapping visuals.
    """

    def __init__(self, lines: List[str], width: float = 5.8, line_height: float = 0.52, font_size: int = 28, **kwargs):
        super().__init__(**kwargs)
        self.panel = RoundedRectangle(
            width=width,
            height=max(1.0, line_height * max(1, len(lines)) + 0.6),
            corner_radius=0.2,
            color=GREY_B,
            fill_color=BLACK,
            fill_opacity=0.18,
            stroke_width=1,
        )
        texts = VGroup(*[Text(str(t), font_size=font_size) for t in lines])
        texts.arrange(DOWN, aligned_edge=LEFT, buff=0.16)
        texts.move_to(self.panel.get_center()).shift(LEFT * (width / 2 - 0.35))
        self.add(self.panel, texts)


class TwoColumnLayout(VGroup):
    """
    Two columns for left and right groups, with configurable spacing and alignment.
    """

    def __init__(self, left: Mobject, right: Mobject, col_gap: float = 1.0, align: str = "top", **kwargs):
        super().__init__(**kwargs)
        self.left = left
        self.right = right
        self.add(self.left, self.right)
        if align == "center":
            self.left.move_to(ORIGIN + LEFT * col_gap)
            self.right.move_to(ORIGIN + RIGHT * col_gap)
        else:
            # default: top align
            self.left.to_edge(LEFT)
            self.right.to_edge(RIGHT)
            # vertical align roughly to top
            dy = (self.left.get_top()[1] - self.right.get_top()[1])
            self.right.shift(UP * dy)


class SVGPanel(VGroup):
    """
    Safe SVG loader using WebSVG if available, falls back to SVGMobject.
    Provides a subtle panel behind to avoid overlaps.
    """

    def __init__(self, url_or_path: str, scale_factor: float = 0.9, **kwargs):
        super().__init__(**kwargs)
        svg: Optional[Mobject] = None
        try:
            if WebSVG is not None and (url_or_path.startswith("http://") or url_or_path.startswith("https://")):
                svg = WebSVG(url_or_path)
            else:
                svg = SVGMobject(url_or_path)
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


class StepBadge(VGroup):
    """
    Small numbered badge for step-by-step flows.
    """

    def __init__(self, number: int, color: ManimColor = YELLOW, **kwargs):
        super().__init__(**kwargs)
        circ = Circle(radius=0.25, color=color, fill_color=color, fill_opacity=0.9, stroke_width=0)
        label = Text(str(number), font_size=24, color=BLACK)
        label.move_to(circ.get_center())
        self.add(circ, label)


class HUDText(VGroup):
    """
    Heads-up display text near the top; good for subtitles / hints.
    """

    def __init__(self, text: str, font_size: int = 28, **kwargs):
        super().__init__(**kwargs)
        box = RoundedRectangle(width=6.6, height=0.9, corner_radius=0.2, color=GREY_B, fill_color=BLACK, fill_opacity=0.18)
        label = Text(str(text), font_size=font_size)
        label.move_to(box.get_center())
        self.add(box, label)


def layout_title_and_panel(title_text: str, lines: List[str]) -> VGroup:
    """
    Convenience layout: Title at top, explainer panel on left.
    Returns a VGroup(title, panel).
    """
    title = Title(title_text)
    panel = ExplainerPanel(lines)
    panel.to_edge(LEFT).shift(DOWN * 1.0)
    return VGroup(title, panel)

