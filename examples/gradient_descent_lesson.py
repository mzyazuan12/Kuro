#!/usr/bin/env python3
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Iterable, List

import numpy as np

BASE_DIR = Path(__file__).resolve().parent
KODISC_SRC = BASE_DIR / "backend" / "manim-kodisc-master" / "src"
if KODISC_SRC.exists() and str(KODISC_SRC) not in sys.path:
    sys.path.insert(0, str(KODISC_SRC))

from manim import *  # noqa: E402,F401
from manim import config as _config  # noqa: E402

try:
    _config.background_color = "#0d0d0d"
except Exception:
    pass

try:
    from manim_kodisc.edu_components import ExplainerPanel, StepBadge  # type: ignore  # noqa: E402
except Exception:  # pragma: no cover - graceful fallback if package missing
    ExplainerPanel = None  # type: ignore
    StepBadge = None  # type: ignore

_LATEX_CACHE = {"ok": True}


def tex_or_text(expr: str, fallback: str, **kwargs) -> Mobject:
    """Create MathTex if LaTeX works, otherwise use Text."""
    if _LATEX_CACHE["ok"]:
        try:
            return MathTex(expr, **kwargs)
        except Exception:
            _LATEX_CACHE["ok"] = False
    return Text(fallback, **kwargs)


def matrix_or_table(entries: Iterable[Iterable[float | int]], **kwargs) -> Mobject:
    """Create a Matrix if LaTeX works, otherwise build a plain Text table."""
    array = [list(row) for row in entries]
    if _LATEX_CACHE["ok"]:
        try:
            return Matrix(array, **kwargs)
        except Exception:
            _LATEX_CACHE["ok"] = False
    text_rows: List[List[str]] = [[f"{value}" for value in row] for row in array]
    return Table(
        text_rows,
        include_outer_lines=True,
        element_to_mobject=lambda txt: Text(str(txt), font_size=28),
        **kwargs,
    )


class NarratedScene(Scene):
    """Base Scene storing narration text for downstream TTS."""

    narration: str = ""

    def set_narration(self, text: str) -> None:
        self.narration = text.strip()


def _build_step_groups(labels: List[str], start_index: int = 1, color: ManimColor = YELLOW) -> VGroup:
    items = VGroup()
    for idx, label in enumerate(labels, start=start_index):
        badge = StepBadge(idx, color=color) if StepBadge else Text(f"{idx}", font_size=26)
        text = Text(label, font_size=28)
        group = VGroup(badge, text)
        if isinstance(badge, Mobject):
            text.next_to(badge, RIGHT, buff=0.3)
        group.arrange(RIGHT, buff=0.3)
        items.add(group)
    items.arrange(DOWN, aligned_edge=LEFT, buff=0.35)
    return items


class Scene01Intro(NarratedScene):
    def construct(self) -> None:
        self.set_narration(
            "Gradient descent drives countless learning systems toward optimal solutions. "
            "This lesson tracks how geometry, step control, and curvature team up to turn a raw loss landscape into predictable progress. "
            "We'll move quickly, reserving each diagram for a single precise insight about convergence."
        )

        title = Title("Gradient Descent Deep Dive")
        self.play(Write(title))

        panel_lines = [
            "Focus: convex quadratic models",
            "Tools: geometry, step control, curvature",
        ]
        panel = ExplainerPanel(panel_lines) if ExplainerPanel else VGroup(*[Text(line, font_size=28) for line in panel_lines])
        panel.to_edge(LEFT).shift(DOWN * 0.4)

        steps = _build_step_groups(
            ["Landscape intuition", "Curvature metrics", "Algorithmic control"],
            color=YELLOW,
        )
        steps.next_to(panel, RIGHT, buff=0.8, aligned_edge=UP)

        underline = Line(title.get_left() + DOWN * 0.1, title.get_right() + DOWN * 0.1)

        self.play(FadeIn(panel, shift=RIGHT), Create(underline))
        self.play(LaggedStart(*[FadeIn(group, shift=RIGHT) for group in steps], lag_ratio=0.2))
        self.wait(1.5)


class Scene02LossSurface(NarratedScene, ThreeDScene):
    def construct(self) -> None:
        self.set_narration(
            "The surface f(x,y)=x^2+0.5y^2 forms a convex bowl with its minimum at the origin. "
            "Following the orange dot, each iteration slides downhill along the steepest axis. "
            "Notice how the path shortens as gradients shrink near the basin."
        )

        axes = ThreeDAxes(x_range=(-3.5, 3.5, 1), y_range=(-3.5, 3.5, 1), z_range=(0, 7, 1))
        surface = ParametricSurface(
            lambda u, v: axes.c2p(u, v, u * u + 0.5 * v * v),
            u_range=(-3, 3),
            v_range=(-3, 3),
        )
        surface.set_style(fill_opacity=0.8, stroke_color=BLUE_B, fill_color=BLUE_E)

        start = np.array([2.6, -1.8])
        eta = 0.25
        steps = [start]
        current = start.copy()
        for _ in range(6):
            grad = np.array([2 * current[0], current[1]])
            current = current - eta * grad
            steps.append(current.copy())

        path_lines = VGroup()
        dot = Dot3D(point=axes.c2p(start[0], start[1], start[0] ** 2 + 0.5 * start[1] ** 2), color=ORANGE, radius=0.08)

        self.set_camera_orientation(phi=70 * DEGREES, theta=45 * DEGREES, zoom=0.8)
        self.play(Create(axes), run_time=1.5)
        self.play(Create(surface), run_time=2.0)
        self.play(FadeIn(dot))
        self.begin_ambient_camera_rotation(rate=0.08)

        for idx in range(1, len(steps)):
            prev = steps[idx - 1]
            nxt = steps[idx]
            start_point = axes.c2p(prev[0], prev[1], prev[0] ** 2 + 0.5 * prev[1] ** 2)
            end_point = axes.c2p(nxt[0], nxt[1], nxt[0] ** 2 + 0.5 * nxt[1] ** 2)
            segment = Line(start_point, end_point, color=ORANGE)
            path_lines.add(segment)
            self.play(Create(segment), dot.animate.move_to(end_point), run_time=1.0)

        self.wait(1.0)
        self.stop_ambient_camera_rotation()


class Scene03Contours(NarratedScene):
    def construct(self) -> None:
        self.set_narration(
            "Projecting that surface into contours reveals elliptical ridges of equal loss. "
            "The dot's route bends whenever the gradient is not perfectly aligned with the level curve. "
            "Watching the segments shrink clarifies how Euclidean geometry encodes diminishing step lengths."
        )

        plane = NumberPlane(x_range=(-4, 4, 1), y_range=(-4, 4, 1), background_line_style={"stroke_opacity": 0.25})
        plane.scale(0.9)

        levels = [0.5, 1.0, 1.6, 2.4]
        colors = [BLUE_A, BLUE_C, BLUE_E, TEAL_B]
        ellipses = VGroup()
        for value, color in zip(levels, colors):
            width = 2 * math.sqrt(value)
            height = 2 * math.sqrt(2 * value)
            ellipse = Ellipse(width=width, height=height, color=color, stroke_width=3)
            ellipses.add(ellipse)
        ellipses.move_to(ORIGIN)

        start = np.array([2.6, -1.8])
        eta = 0.25
        steps = [start]
        current = start.copy()
        for _ in range(6):
            grad = np.array([2 * current[0], current[1]])
            current = current - eta * grad
            steps.append(current.copy())

        dot = Dot(plane.c2p(*(steps[0])), color=ORANGE, radius=0.09)
        trail = VGroup()

        sample_point = steps[2]
        gradient_vec = np.array([2 * sample_point[0], sample_point[1]])
        gradient_dir = gradient_vec / np.linalg.norm(gradient_vec)
        gradient_arrow = Arrow(
            plane.c2p(*sample_point),
            plane.c2p(*(sample_point + 0.8 * gradient_dir)),
            buff=0,
            color=YELLOW,
        )

        self.play(Create(plane))
        self.play(LaggedStart(*[Create(e) for e in ellipses], lag_ratio=0.12))
        self.play(FadeIn(dot))

        for idx in range(1, len(steps)):
            start_point = plane.c2p(*steps[idx - 1])
            end_point = plane.c2p(*steps[idx])
            segment = Line(start_point, end_point, color=ORANGE)
            trail.add(segment)
            self.play(Create(segment), dot.animate.move_to(end_point), run_time=0.8)

        self.play(GrowArrow(gradient_arrow))
        self.wait(1.0)


class Scene04GradientVectors(NarratedScene):
    def construct(self) -> None:
        self.set_narration(
            "Every arrow in this vector field shows the negative gradient direction. "
            "Near the origin arrows shrink, expressing that curvature localizes the search. "
            "Tracking the vanilla gradient and the projected step exposes where orthogonality to contours accelerates convergence."
        )

        field = VectorField(
            lambda p: np.array([-2 * p[0], -p[1], 0.0]),
            x_range=[-4, 4],
            y_range=[-4, 4],
            step_multiple=0.9,
        )
        field.scale(0.9)

        label = tex_or_text(r"\nabla f = (2x, y)", "grad f = (2x, y)", font_size=36)
        label.to_corner(UL)

        start_point = np.array([2.2, -1.6, 0])
        dot = Dot(point=start_point, color=ORANGE)
        gradient_vec = np.array([2 * start_point[0], start_point[1], 0])
        gradient_arrow = Arrow(dot.get_center(), dot.get_center() - 0.6 * gradient_vec / np.linalg.norm(gradient_vec), color=YELLOW, buff=0)
        projected_arrow = Arrow(dot.get_center(), dot.get_center() + np.array([-0.9, 0.45, 0]), color=TEAL, buff=0)

        legend = VGroup()
        legend_items = [
            (YELLOW, "Negative gradient"),
            (TEAL, "Projected step"),
        ]
        for color, text in legend_items:
            swatch = Square(side_length=0.25, fill_color=color, fill_opacity=1.0, stroke_width=0)
            label_text = Text(text, font_size=24)
            label_text.next_to(swatch, RIGHT, buff=0.2)
            item = VGroup(swatch, label_text)
            legend.add(item)
        legend.arrange(DOWN, aligned_edge=LEFT, buff=0.25)
        legend.to_corner(UR)

        self.play(Create(field))
        self.play(FadeIn(dot), FadeIn(label))
        self.play(GrowArrow(gradient_arrow))
        self.play(GrowArrow(projected_arrow))
        self.play(LaggedStart(*[FadeIn(item) for item in legend], lag_ratio=0.15))
        self.wait(1.0)


class Scene05UpdateRule(NarratedScene):
    def construct(self) -> None:
        self.set_narration(
            "The update x_{k+1}=x_k-η∇f(x_k) ties progress to both local slope and step size. "
            "Highlighting η reminds us it scales squared gradients into actual displacement. "
            "The constraint arrow indicates why units must stay consistent for stable improvement."
        )

        equation = tex_or_text(r"x_{k+1} = x_k - \eta \nabla f(x_k)", "x_{k+1} = x_k - eta * grad f(x_k)", font_size=44)
        equation.move_to(ORIGIN + UP * 0.8)

        eta_label = tex_or_text(r"\eta\colon step\;scale", "eta: step scale", font_size=32)
        eta_label.next_to(equation, DOWN, buff=0.6)

        box = SurroundingRectangle(equation, color=BLUE_B, buff=0.3)

        arrow = Arrow(eta_label.get_bottom() + DOWN * 0.2, eta_label.get_bottom() + DOWN * 1.2, color=TEAL)
        arrow_label = Text("Unit check", font_size=28)
        arrow_label.next_to(arrow, DOWN)

        self.play(Write(equation))
        self.play(Create(box))
        self.play(FadeIn(eta_label, shift=DOWN))
        self.play(GrowArrow(arrow), FadeIn(arrow_label))
        self.wait(1.0)


class Scene06StepSize(NarratedScene):
    def construct(self) -> None:
        self.set_narration(
            "On this one-dimensional slice, an oversized η leaps past the minimum and oscillates. "
            "A tiny η crawls forward, wasting iterations despite pointing correctly. "
            "The sweet-spot dot lands inside the quadratic well, balancing speed with guaranteed contraction."
        )

        number_line = NumberLine(x_range=[-3, 2, 1], include_numbers=True, stroke_width=2)
        number_line.scale(1.1)
        number_line.to_edge(DOWN).shift(UP * 1.4)

        minimum = Dot(number_line.n2p(0), color=GREEN)
        minimum_label = Text("Minimum", font_size=26, color=GREEN)
        minimum_label.next_to(minimum, DOWN)

        overshoot = Dot(number_line.n2p(1.4), color=RED)
        overshoot_label = Text("η too large", font_size=24, color=RED)
        overshoot_label.next_to(overshoot, UP)

        tiny = Dot(number_line.n2p(-1.4), color=BLUE_E)
        tiny_label = Text("η too small", font_size=24, color=BLUE_E)
        tiny_label.next_to(tiny, UP)

        optimal = Dot(number_line.n2p(-0.2), color=ORANGE)
        optimal_label = Text("Balanced", font_size=26, color=ORANGE)
        optimal_label.next_to(optimal, UP)

        brace = BraceBetweenPoints(number_line.n2p(-0.2), number_line.n2p(0), color=ORANGE)
        brace_text = Text("Contraction zone", font_size=28, color=ORANGE)
        brace_text.next_to(brace, UP)

        self.play(Create(number_line))
        self.play(FadeIn(minimum), FadeIn(minimum_label))
        self.play(FadeIn(overshoot), FadeIn(overshoot_label))
        self.play(FadeIn(tiny), FadeIn(tiny_label))
        self.play(FadeIn(optimal), FadeIn(optimal_label))
        self.play(GrowFromCenter(brace), FadeIn(brace_text))
        self.wait(1.0)


class Scene07QuadraticModel(NarratedScene):
    def construct(self) -> None:
        self.set_narration(
            "Modeling f(x)=½x^TQx+b^Tx uses the symmetric matrix Q to store curvature directions. "
            "Displaying its eigenvectors inside the table helps separate orientation from scale. "
            "The affine term b shifts the minimum without disturbing the quadratic bowl's shape."
        )

        matrix = matrix_or_table([[4, 1], [1, 2]], h_buff=1.0, v_buff=0.8)
        matrix.scale(0.9)
        matrix.to_edge(LEFT).shift(RIGHT * 1.2)

        eigenvectors = VGroup(
            tex_or_text(r"v_1 = (1, 1)", "v1 = (1, 1)", font_size=32),
            tex_or_text(r"v_2 = (1, -2)", "v2 = (1, -2)", font_size=32),
        )
        eigenvectors.arrange(DOWN, aligned_edge=LEFT, buff=0.3)
        eigenvectors.next_to(matrix, RIGHT, buff=1.0)

        b_vector = tex_or_text(r"b = \begin{bmatrix} -1 \\ 2 \end{bmatrix}", "b = (-1, 2)", font_size=34)
        b_vector.next_to(eigenvectors, DOWN, aligned_edge=LEFT, buff=0.8)

        panel_lines = [
            "Q symmetric ⇒ diagonalizable",
            "Eigenvectors set descent axes",
            "b translates optimum",
        ]
        panel = ExplainerPanel(panel_lines) if ExplainerPanel else VGroup(*[Text(line, font_size=26) for line in panel_lines])
        panel.to_edge(DOWN).shift(UP * 0.4)

        self.play(Write(matrix))
        self.play(LaggedStart(*[FadeIn(item, shift=RIGHT) for item in eigenvectors], lag_ratio=0.2))
        self.play(FadeIn(b_vector, shift=RIGHT))
        self.play(FadeIn(panel, shift=UP))
        self.wait(1.0)


class Scene08Hessian3D(NarratedScene, ThreeDScene):
    def construct(self) -> None:
        self.set_narration(
            "The ellipsoid represents the Hessian's level set Qx·x=1 in three dimensions. "
            "Long axes correspond to small curvature, so gradient descent can overshoot along them. "
            "Short axes encode stiff directions where conservative steps are mandatory for stability."
        )

        axes = ThreeDAxes(x_range=(-2.5, 2.5, 1), y_range=(-2.5, 2.5, 1), z_range=(-2, 2, 1))
        a, b, c = 2.0, 1.2, 0.7
        ellipsoid = ParametricSurface(
            lambda u, v: axes.c2p(
                a * math.cos(u) * math.sin(v),
                b * math.sin(u) * math.sin(v),
                c * math.cos(v),
            ),
            u_range=(0, TAU),
            v_range=(0, PI),
            resolution=(32, 16),
        )
        ellipsoid.set_style(fill_opacity=0.6, fill_color=BLUE_D, stroke_color=BLUE_B)

        principal_axes = VGroup()
        directions = [
            (np.array([a, 0, 0]), RED),
            (np.array([0, b, 0]), TEAL),
            (np.array([0, 0, c]), YELLOW),
        ]
        for vec, color in directions:
            start = axes.c2p(*(np.zeros(3)))
            end = axes.c2p(*vec)
            axis = Line(start, end, color=color, stroke_width=6)
            mirrored = Line(start, axes.c2p(*(-vec)), color=color, stroke_width=6)
            principal_axes.add(axis, mirrored)

        self.set_camera_orientation(phi=70 * DEGREES, theta=40 * DEGREES)
        self.play(Create(axes))
        self.play(FadeIn(ellipsoid))
        self.play(LaggedStart(*[Create(axis) for axis in principal_axes], lag_ratio=0.2))
        self.wait(1.0)


class Scene09ConditionNumber(NarratedScene):
    def construct(self) -> None:
        self.set_narration(
            "This bar chart compares eigenvalues λ_max and λ_min, forming the condition number κ=λ_max/λ_min. "
            "A tall ratio signals skewed curvature that slows naive descent. "
            "Preconditioning effectively compresses the tallest bar, neutralizing anisotropy before iterations begin dramatically."
        )

        axes = Axes(
            x_range=(0, 3, 1),
            y_range=(0, 6, 1),
            x_length=5.5,
            y_length=3.5,
            axis_config={"include_numbers": False},
            tips=False,
        )
        axes.to_edge(DOWN).shift(UP * 0.5)

        heights = [5.2, 1.1]
        colors = [BLUE_E, TEAL_D]
        bar_group = VGroup()
        for idx, (height, color) in enumerate(zip(heights, colors), start=1):
            bar = Rectangle(
                width=0.8,
                height=axes.y_axis.n2p(height)[1] - axes.y_axis.n2p(0)[1],
                color=color,
                fill_color=color,
                fill_opacity=0.75,
                stroke_width=0,
            )
            bar.move_to(axes.c2p(idx, height / 2))
            bar_group.add(bar)

        labels = VGroup()
        names = ["λ_max", "λ_min"]
        for idx, name in enumerate(names, start=1):
            label = tex_or_text(name, name, font_size=30)
            label.next_to(axes.c2p(idx, 0), DOWN, buff=0.3)
            labels.add(label)

        kappa_label = tex_or_text(r"\kappa = \frac{\lambda_{\max}}{\lambda_{\min}}", "kappa = lambda_max / lambda_min", font_size=36)
        kappa_label.to_edge(UP)

        self.play(Create(axes))
        self.play(LaggedStart(*[GrowFromEdge(bar, DOWN) for bar in bar_group], lag_ratio=0.15))
        self.add(bar_group)
        self.play(FadeIn(labels))
        self.play(FadeIn(kappa_label, shift=DOWN))

        compressed = bar_group[0].copy()
        compressed.set_height(bar_group[0].height * 0.4, stretch=True)
        compressed.set_fill(color=GREEN, opacity=0.75)
        compressed.move_to(bar_group[0].get_center())
        self.play(Transform(bar_group[0], compressed, run_time=1.2))
        self.wait(1.0)


class Scene10Momentum(NarratedScene):
    def construct(self) -> None:
        self.set_narration(
            "The blue curve plots plain gradient descent energy over iterations, decaying slowly. "
            "The orange curve includes momentum, revealing exponential-like contraction once oscillations damp. "
            "Comparing slopes clarifies why coupling velocity to gradients reuses directional memory instead of restarting each step."
        )

        axes = Axes(
            x_range=(0, 8, 1),
            y_range=(0, 6, 1),
            x_length=6.0,
            y_length=3.5,
            tips=False,
        )
        axes.to_edge(DOWN).shift(UP * 0.5)
        axes_labels = VGroup(Text("Iterations", font_size=28), Text("Energy", font_size=28))
        axes_labels[0].next_to(axes.x_axis.get_end(), DOWN)
        axes_labels[1].next_to(axes.y_axis.get_top(), LEFT)

        plain_curve = axes.plot(lambda x: 5 * (0.8 ** x) + 0.2, x_range=(0, 7.5), color=BLUE_E)
        momentum_curve = axes.plot(lambda x: 5 * math.exp(-1.2 * x) + 0.1 * math.cos(2 * x), x_range=(0, 7.5), color=ORANGE)

        legend = VGroup()
        entries = [
            (BLUE_E, "Plain descent"),
            (ORANGE, "Momentum"),
        ]
        for color, text in entries:
            swatch = Square(side_length=0.25, fill_color=color, fill_opacity=1.0, stroke_width=0)
            label = Text(text, font_size=24)
            label.next_to(swatch, RIGHT, buff=0.2)
            item = VGroup(swatch, label)
            legend.add(item)
        legend.arrange(DOWN, aligned_edge=LEFT, buff=0.2)
        legend.to_corner(UR)

        self.play(Create(axes))
        self.play(FadeIn(axes_labels))
        self.play(Create(plain_curve, run_time=1.6))
        self.play(Create(momentum_curve, run_time=1.6))
        self.play(FadeIn(legend, shift=LEFT))
        self.wait(1.0)


class Scene11LineSearch(NarratedScene):
    def construct(self) -> None:
        self.set_narration(
            "A focused line search evaluates a quadratic model along the current direction, then picks the minimizer α*. "
            "Step badges summarize: bracket the minimum, fit the parabola, accept the safest α*. "
            "This disciplined micro-solver keeps global descent monotonic."
        )

        axes = Axes(
            x_range=(0, 3, 0.5),
            y_range=(0, 5, 1),
            x_length=5.5,
            y_length=3.0,
            tips=False,
        )
        axes.to_edge(LEFT).shift(RIGHT * 0.5)
        curve = axes.plot(lambda a: (a - 1.1) ** 2 + 1.0, x_range=(0, 2.4), color=BLUE_C)
        alpha_star = Dot(axes.c2p(1.1, 1.0), color=ORANGE)
        alpha_label = tex_or_text(r"\alpha^*", "alpha*", font_size=28)
        alpha_label.next_to(alpha_star, DOWN)

        steps = _build_step_groups([
            "Bracket minimum",
            "Fit quadratic",
            "Select safe α*",
        ], color=TEAL_D)
        steps.to_edge(RIGHT).shift(LEFT * 0.8)

        self.play(Create(axes))
        self.play(Create(curve))
        self.play(FadeIn(alpha_star), FadeIn(alpha_label, shift=DOWN))
        self.play(LaggedStart(*[FadeIn(group, shift=LEFT) for group in steps], lag_ratio=0.2))
        self.wait(1.0)


class Scene12Summary(NarratedScene):
    def construct(self) -> None:
        self.set_narration(
            "Convergence hinges on matching landscape geometry with adaptive step control. "
            "Curvature-aware moves, conditioning, and momentum each attack the same slowdown from different angles. "
            "Carry these diagnostics into fresh models to audit optimization pipelines with surgical precision."
        )

        panel_lines = [
            "Match steps to curvature",
            "Tame anisotropy with conditioning",
            "Reuse momentum for speed",
        ]
        panel = ExplainerPanel(panel_lines) if ExplainerPanel else VGroup(*[Text(line, font_size=30) for line in panel_lines])
        panel.move_to(ORIGIN)

        title = Text("Optimization Checklist", font_size=44)
        title.to_edge(UP)

        underline = Line(title.get_left() + DOWN * 0.2, title.get_right() + DOWN * 0.2)

        self.play(Write(title))
        self.play(Create(underline))
        self.play(FadeIn(panel, shift=UP))
        self.wait(1.5)
