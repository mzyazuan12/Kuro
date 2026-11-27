#!/usr/bin/env python3
"""
Manim Examples Service - Provides curated examples to enhance LLM video generation

This service provides categorized Manim examples that the LLM can learn from
to generate better, more engaging educational videos.
"""

import json
import random
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass


@dataclass
class ManimExample:
    """Represents a Manim example with metadata for LLM learning"""
    name: str
    category: str
    description: str
    code: str
    key_concepts: List[str]
    difficulty: str  # "basic", "intermediate", "advanced"
    duration_estimate: int  # seconds
    tags: List[str]


class ManimExamplesService:
    """Service that provides Manim examples for LLM learning and inspiration"""
    
    def __init__(self):
        self.examples = self._load_examples()
        self.categories = self._get_categories()
    
    def _load_examples(self) -> List[ManimExample]:
        """Load all Manim examples with metadata"""
        return [
            # Basic Concepts Examples
            ManimExample(
                name="ManimCELogo",
                category="basic_concepts",
                description="Simple logo creation with basic shapes and colors",
                code="""from manim import *

class ManimCELogo(Scene):
    def construct(self):
        self.camera.background_color = "#ece6e2"
        logo_green = "#87c2a5"
        logo_blue = "#525893"
        logo_red = "#e07a5f"
        logo_black = "#343434"
        ds_m = MathTex(r"\\mathbb{M}", fill_color=logo_black).scale(7)
        ds_m.shift(2.25 * LEFT + 1.5 * UP)
        circle = Circle(color=logo_green, fill_opacity=1).shift(LEFT)
        square = Square(color=logo_blue, fill_opacity=1).shift(UP)
        triangle = Triangle(color=logo_red, fill_opacity=1).shift(RIGHT)
        logo = VGroup(triangle, square, circle, ds_m)
        logo.move_to(ORIGIN)
        self.add(logo)""",
                key_concepts=["VGroup", "MathTex", "basic_shapes", "color_management"],
                difficulty="basic",
                duration_estimate=5,
                tags=["logo", "shapes", "colors", "grouping"]
            ),
            
            ManimExample(
                name="BraceAnnotation",
                category="basic_concepts", 
                description="Using braces to annotate mathematical relationships",
                code="""from manim import *

class BraceAnnotation(Scene):
    def construct(self):
        dot = Dot([-2, -1, 0])
        dot2 = Dot([2, 1, 0])
        line = Line(dot.get_center(), dot2.get_center()).set_color(ORANGE)
        b1 = Brace(line)
        b1text = b1.get_text("Horizontal distance")
        b2 = Brace(line, direction=line.copy().rotate(PI / 2).get_unit_vector())
        b2text = b2.get_tex("x-x_1")
        self.add(line, dot, dot2, b1, b2, b1text, b2text)""",
                key_concepts=["Brace", "get_text", "get_tex", "annotations"],
                difficulty="basic",
                duration_estimate=8,
                tags=["annotations", "braces", "mathematics", "text"]
            ),
            
            ManimExample(
                name="VectorArrow",
                category="basic_concepts",
                description="Vector visualization with coordinate system",
                code="""from manim import *

class VectorArrow(Scene):
    def construct(self):
        dot = Dot(ORIGIN)
        arrow = Arrow(ORIGIN, [2, 2, 0], buff=0)
        numberplane = NumberPlane()
        origin_text = Text('(0, 0)').next_to(dot, DOWN)
        tip_text = Text('(2, 2)').next_to(arrow.get_end(), RIGHT)
        self.add(numberplane, dot, arrow, origin_text, tip_text)""",
                key_concepts=["Arrow", "NumberPlane", "Dot", "positioning"],
                difficulty="basic",
                duration_estimate=6,
                tags=["vectors", "coordinates", "arrows", "positioning"]
            ),
            
            # Animation Examples
            ManimExample(
                name="PointMovingOnShapes",
                category="animations",
                description="Complex animation with path following and rotation",
                code="""from manim import *

class PointMovingOnShapes(Scene):
    def construct(self):
        circle = Circle(radius=1, color=BLUE)
        dot = Dot()
        dot2 = dot.copy().shift(RIGHT)
        self.add(dot)

        line = Line([3, 0, 0], [5, 0, 0])
        self.add(line)

        self.play(GrowFromCenter(circle))
        self.play(Transform(dot, dot2))
        self.play(MoveAlongPath(dot, circle), run_time=2, rate_func=linear)
        self.play(Rotating(dot, about_point=[2, 0, 0]), run_time=1.5)
        self.wait()""",
                key_concepts=["MoveAlongPath", "Transform", "Rotating", "GrowFromCenter"],
                difficulty="intermediate",
                duration_estimate=15,
                tags=["path_animation", "rotation", "transformation", "timing"]
            ),
            
            ManimExample(
                name="MovingAround",
                category="animations",
                description="Basic object transformations and movements",
                code="""from manim import *

class MovingAround(Scene):
    def construct(self):
        square = Square(color=BLUE, fill_opacity=1)

        self.play(square.animate.shift(LEFT))
        self.play(square.animate.set_fill(ORANGE))
        self.play(square.animate.scale(0.3))
        self.play(square.animate.rotate(0.4))""",
                key_concepts=["animate", "shift", "set_fill", "scale", "rotate"],
                difficulty="basic",
                duration_estimate=12,
                tags=["transformation", "movement", "scaling", "rotation"]
            ),
            
            ManimExample(
                name="MovingAngle",
                category="animations",
                description="Dynamic angle measurement with ValueTracker",
                code="""from manim import *

class MovingAngle(Scene):
    def construct(self):
        rotation_center = LEFT

        theta_tracker = ValueTracker(110)
        line1 = Line(LEFT, RIGHT)
        line_moving = Line(LEFT, RIGHT)
        line_ref = line_moving.copy()
        line_moving.rotate(
            theta_tracker.get_value() * DEGREES, about_point=rotation_center
        )
        a = Angle(line1, line_moving, radius=0.5, other_angle=False)
        tex = MathTex(r"\\theta").move_to(
            Angle(
                line1, line_moving, radius=0.5 + 3 * SMALL_BUFF, other_angle=False
            ).point_from_proportion(0.5)
        )

        self.add(line1, line_moving, a, tex)
        self.wait()

        line_moving.add_updater(
            lambda x: x.become(line_ref.copy()).rotate(
                theta_tracker.get_value() * DEGREES, about_point=rotation_center
            )
        )

        a.add_updater(
            lambda x: x.become(Angle(line1, line_moving, radius=0.5, other_angle=False))
        )
        tex.add_updater(
            lambda x: x.move_to(
                Angle(
                    line1, line_moving, radius=0.5 + 3 * SMALL_BUFF, other_angle=False
                ).point_from_proportion(0.5)
            )
        )

        self.play(theta_tracker.animate.set_value(40))
        self.play(theta_tracker.animate.increment_value(140))
        self.play(tex.animate.set_color(RED), run_time=0.5)
        self.play(theta_tracker.animate.set_value(350))""",
                key_concepts=["ValueTracker", "add_updater", "Angle", "dynamic_animation"],
                difficulty="intermediate",
                duration_estimate=20,
                tags=["updaters", "angles", "trackers", "dynamic"]
            ),
            
            # Plotting Examples
            ManimExample(
                name="SinAndCosFunctionPlot",
                category="plotting",
                description="Function plotting with axes and labels",
                code="""from manim import *

class SinAndCosFunctionPlot(Scene):
    def construct(self):
        axes = Axes(
            x_range=[-10, 10.3, 1],
            y_range=[-1.5, 1.5, 1],
            x_length=10,
            axis_config={"color": GREEN},
            x_axis_config={
                "numbers_to_include": np.arange(-10, 10.01, 2),
                "numbers_with_elongated_ticks": np.arange(-10, 10.01, 2),
            },
            tips=False,
        )
        axes_labels = axes.get_axis_labels()
        sin_graph = axes.plot(lambda x: np.sin(x), color=BLUE)
        cos_graph = axes.plot(lambda x: np.cos(x), color=RED)

        sin_label = axes.get_graph_label(
            sin_graph, "\\sin(x)", x_val=-10, direction=UP / 2
        )
        cos_label = axes.get_graph_label(cos_graph, label="\\cos(x)")

        vert_line = axes.get_vertical_line(
            axes.i2gp(TAU, cos_graph), color=YELLOW, line_func=Line
        )
        line_label = axes.get_graph_label(
            cos_graph, r"x=2\\pi", x_val=TAU, direction=UR, color=WHITE
        )

        plot = VGroup(axes, sin_graph, cos_graph, vert_line)
        labels = VGroup(axes_labels, sin_label, cos_label, line_label)
        self.add(plot, labels)""",
                key_concepts=["Axes", "plot", "get_graph_label", "get_vertical_line"],
                difficulty="intermediate",
                duration_estimate=10,
                tags=["functions", "plotting", "trigonometry", "axes"]
            ),
            
            ManimExample(
                name="GraphAreaPlot",
                category="plotting",
                description="Area plotting with Riemann rectangles",
                code="""from manim import *

class GraphAreaPlot(Scene):
    def construct(self):
        ax = Axes(
            x_range=[0, 5],
            y_range=[0, 6],
            x_axis_config={"numbers_to_include": [2, 3]},
            tips=False,
        )

        labels = ax.get_axis_labels()

        curve_1 = ax.plot(lambda x: 4 * x - x ** 2, x_range=[0, 4], color=BLUE_C)
        curve_2 = ax.plot(
            lambda x: 0.8 * x ** 2 - 3 * x + 4,
            x_range=[0, 4],
            color=GREEN_B,
        )

        line_1 = ax.get_vertical_line(ax.input_to_graph_point(2, curve_1), color=YELLOW)
        line_2 = ax.get_vertical_line(ax.i2gp(3, curve_1), color=YELLOW)

        riemann_area = ax.get_riemann_rectangles(curve_1, x_range=[0.3, 0.6], dx=0.03, color=BLUE, fill_opacity=0.5)
        area = ax.get_area(curve_2, [2, 3], bounded_graph=curve_1, color=GREY, opacity=0.5)

        self.add(ax, labels, curve_1, curve_2, line_1, line_2, riemann_area, area)""",
                key_concepts=["get_riemann_rectangles", "get_area", "bounded_graphs"],
                difficulty="intermediate",
                duration_estimate=12,
                tags=["area", "integration", "riemann", "bounded"]
            ),
            
            # 3D Examples
            ManimExample(
                name="ThreeDSurfacePlot",
                category="3d",
                description="3D surface plotting with parametric functions",
                code="""from manim import *

class ThreeDSurfacePlot(ThreeDScene):
    def construct(self):
        resolution_fa = 24
        self.set_camera_orientation(phi=75 * DEGREES, theta=-30 * DEGREES)

        def param_gauss(u, v):
            x = u
            y = v
            sigma, mu = 0.4, [0.0, 0.0]
            d = np.linalg.norm(np.array([x - mu[0], y - mu[1]]))
            z = np.exp(-(d ** 2 / (2.0 * sigma ** 2)))
            return np.array([x, y, z])

        gauss_plane = Surface(
            param_gauss,
            resolution=(resolution_fa, resolution_fa),
            v_range=[-2, +2],
            u_range=[-2, +2]
        )

        gauss_plane.scale(2, about_point=ORIGIN)
        gauss_plane.set_style(fill_opacity=1,stroke_color=GREEN)
        gauss_plane.set_fill_by_checkerboard(ORANGE, BLUE, opacity=0.5)
        axes = ThreeDAxes()
        self.add(axes,gauss_plane)""",
                key_concepts=["ThreeDScene", "Surface", "set_camera_orientation", "parametric"],
                difficulty="advanced",
                duration_estimate=15,
                tags=["3d", "surface", "parametric", "camera"]
            ),
            
            ManimExample(
                name="ThreeDCameraRotation",
                category="3d",
                description="3D camera movement and rotation",
                code="""from manim import *

class ThreeDCameraRotation(ThreeDScene):
    def construct(self):
        axes = ThreeDAxes()
        circle=Circle()
        self.set_camera_orientation(phi=75 * DEGREES, theta=30 * DEGREES)
        self.add(circle,axes)
        self.begin_ambient_camera_rotation(rate=0.1)
        self.wait()
        self.stop_ambient_camera_rotation()
        self.move_camera(phi=75 * DEGREES, theta=30 * DEGREES)
        self.wait()""",
                key_concepts=["begin_ambient_camera_rotation", "stop_ambient_camera_rotation", "move_camera"],
                difficulty="intermediate",
                duration_estimate=10,
                tags=["3d", "camera", "rotation", "movement"]
            ),
            
            # Advanced Examples
            ManimExample(
                name="OpeningManim",
                category="advanced",
                description="Complex scene with multiple transformations and effects",
                code="""from manim import *

class OpeningManim(Scene):
    def construct(self):
        title = Tex(r"This is some \\LaTeX")
        basel = MathTex(r"\\sum_{n=1}^\\infty \\frac{1}{n^2} = \\frac{\\pi^2}{6}")
        VGroup(title, basel).arrange(DOWN)
        self.play(
            Write(title),
            FadeIn(basel, shift=DOWN),
        )
        self.wait()

        transform_title = Tex("That was a transform")
        transform_title.to_corner(UP + LEFT)
        self.play(
            Transform(title, transform_title),
            LaggedStart(*[FadeOut(obj, shift=DOWN) for obj in basel]),
        )
        self.wait()

        grid = NumberPlane()
        grid_title = Tex("This is a grid", font_size=72)
        grid_title.move_to(transform_title)

        self.add(grid, grid_title)
        self.play(
            FadeOut(title),
            FadeIn(grid_title, shift=UP),
            Create(grid, run_time=3, lag_ratio=0.1),
        )
        self.wait()

        grid_transform_title = Tex(
            r"That was a non-linear function \\ applied to the grid"
        )
        grid_transform_title.move_to(grid_title, UL)
        grid.prepare_for_nonlinear_transform()
        self.play(
            grid.animate.apply_function(
                lambda p: p
                          + np.array(
                    [
                        np.sin(p[1]),
                        np.sin(p[0]),
                        0,
                    ]
                )
            ),
            run_time=3,
        )
        self.wait()
        self.play(Transform(grid_title, grid_transform_title))
        self.wait()""",
                key_concepts=["Transform", "LaggedStart", "prepare_for_nonlinear_transform", "apply_function"],
                difficulty="advanced",
                duration_estimate=25,
                tags=["transformation", "nonlinear", "grid", "complex"]
            ),
            
            ManimExample(
                name="SineCurveUnitCircle",
                category="advanced",
                description="Complex animation with updaters and path tracing",
                code="""from manim import *

class SineCurveUnitCircle(Scene):
    def construct(self):
        self.show_axis()
        self.show_circle()
        self.move_dot_and_draw_curve()
        self.wait()

    def show_axis(self):
        x_start = np.array([-6,0,0])
        x_end = np.array([6,0,0])

        y_start = np.array([-4,-2,0])
        y_end = np.array([-4,2,0])

        x_axis = Line(x_start, x_end)
        y_axis = Line(y_start, y_end)

        self.add(x_axis, y_axis)
        self.add_x_labels()

        self.origin_point = np.array([-4,0,0])
        self.curve_start = np.array([-3,0,0])

    def add_x_labels(self):
        x_labels = [
            MathTex(r"\\pi"), MathTex(r"2 \\pi"),
            MathTex(r"3 \\pi"), MathTex(r"4 \\pi"),
        ]

        for i in range(len(x_labels)):
            x_labels[i].next_to(np.array([-1 + 2*i, 0, 0]), DOWN)
            self.add(x_labels[i])

    def show_circle(self):
        circle = Circle(radius=1)
        circle.move_to(self.origin_point)
        self.add(circle)
        self.circle = circle

    def move_dot_and_draw_curve(self):
        orbit = self.circle
        origin_point = self.origin_point

        dot = Dot(radius=0.08, color=YELLOW)
        dot.move_to(orbit.point_from_proportion(0))
        self.t_offset = 0
        rate = 0.25

        def go_around_circle(mob, dt):
            self.t_offset += (dt * rate)
            mob.move_to(orbit.point_from_proportion(self.t_offset % 1))

        def get_line_to_circle():
            return Line(origin_point, dot.get_center(), color=BLUE)

        def get_line_to_curve():
            x = self.curve_start[0] + self.t_offset * 4
            y = dot.get_center()[1]
            return Line(dot.get_center(), np.array([x,y,0]), color=YELLOW_A, stroke_width=2 )

        self.curve = VGroup()
        self.curve.add(Line(self.curve_start,self.curve_start))
        def get_curve():
            last_line = self.curve[-1]
            x = self.curve_start[0] + self.t_offset * 4
            y = dot.get_center()[1]
            new_line = Line(last_line.get_end(),np.array([x,y,0]), color=YELLOW_D)
            self.curve.add(new_line)
            return self.curve

        dot.add_updater(go_around_circle)

        origin_to_circle_line = always_redraw(get_line_to_circle)
        dot_to_curve_line = always_redraw(get_line_to_curve)
        sine_curve_line = always_redraw(get_curve)

        self.add(dot)
        self.add(orbit, origin_to_circle_line, dot_to_curve_line, sine_curve_line)
        self.wait(8.5)

        dot.remove_updater(go_around_circle)""",
                key_concepts=["add_updater", "always_redraw", "point_from_proportion", "complex_animation"],
                difficulty="advanced",
                duration_estimate=30,
                tags=["updaters", "path_tracing", "trigonometry", "complex"]
            )
        ]
    
    def _get_categories(self) -> List[str]:
        """Get all available categories"""
        return list(set(example.category for example in self.examples))
    
    def get_examples_by_category(self, category: str) -> List[ManimExample]:
        """Get all examples in a specific category"""
        return [ex for ex in self.examples if ex.category == category]
    
    def get_examples_by_difficulty(self, difficulty: str) -> List[ManimExample]:
        """Get all examples of a specific difficulty level"""
        return [ex for ex in self.examples if ex.difficulty == difficulty]
    
    def get_examples_by_tags(self, tags: List[str]) -> List[ManimExample]:
        """Get examples that match any of the given tags"""
        return [ex for ex in self.examples if any(tag in ex.tags for tag in tags)]
    
    def get_random_examples(self, count: int = 3, category: Optional[str] = None) -> List[ManimExample]:
        """Get random examples, optionally filtered by category"""
        examples = self.examples
        if category:
            examples = self.get_examples_by_category(category)
        return random.sample(examples, min(count, len(examples)))
    
    def get_examples_for_topic(self, topic: str) -> List[ManimExample]:
        """Get examples that are relevant to a specific topic"""
        topic_lower = topic.lower()
        relevant_examples = []
        
        # Direct topic matching
        for example in self.examples:
            if any(tag in topic_lower for tag in example.tags):
                relevant_examples.append(example)
        
        # Concept matching
        concept_mapping = {
            "function": ["plotting", "functions"],
            "graph": ["plotting", "axes"],
            "animation": ["animations", "movement"],
            "3d": ["3d", "surface"],
            "vector": ["vectors", "arrows"],
            "math": ["mathematics", "formulas"],
            "geometry": ["shapes", "angles"],
            "trigonometry": ["trigonometry", "sine", "cosine"],
            "calculus": ["integration", "derivatives", "area"],
            "probability": ["cards", "random"],
            "physics": ["forces", "motion", "vectors"]
        }
        
        for concept, tags in concept_mapping.items():
            if concept in topic_lower:
                relevant_examples.extend(self.get_examples_by_tags(tags))
        
        # Remove duplicates and return
        seen = set()
        unique_examples = []
        for example in relevant_examples:
            if example.name not in seen:
                seen.add(example.name)
                unique_examples.append(example)
        
        return unique_examples
    
    def get_learning_prompt(self, topic: str, difficulty: str = "intermediate") -> str:
        """Generate a learning prompt with relevant examples for the LLM"""
        relevant_examples = self.get_examples_for_topic(topic)
        difficulty_examples = self.get_examples_by_difficulty(difficulty)
        
        # Combine and prioritize
        all_examples = relevant_examples + difficulty_examples
        if len(all_examples) > 6:
            all_examples = all_examples[:6]
        
        prompt = f"""Here are relevant Manim examples to learn from for creating educational content about "{topic}":

"""
        
        for i, example in enumerate(all_examples, 1):
            prompt += f"""Example {i}: {example.name} ({example.category}, {example.difficulty})
Description: {example.description}
Key Concepts: {', '.join(example.key_concepts)}
Duration: {example.duration_estimate} seconds

Code:
{example.code}

"""
        
        prompt += f"""
Learn from these examples to create engaging educational content about "{topic}". 
Focus on:
- Using appropriate animation techniques for the topic
- Creating clear visual explanations
- Maintaining good pacing and timing
- Using proper positioning and layout
- Incorporating relevant mathematical concepts

Apply these patterns and techniques to create your own educational scene."""
        
        return prompt
    
    def get_technique_summary(self) -> str:
        """Get a summary of key Manim techniques for the LLM"""
        return """Key Manim Techniques for Educational Videos:

1. BASIC CONCEPTS:
   - VGroup: Group multiple objects together
   - MathTex: Render mathematical expressions
   - Text: Simple text with positioning
   - Basic shapes: Circle, Square, Triangle, Rectangle
   - Positioning: to_edge(), next_to(), move_to()

2. ANIMATIONS:
   - Transform: Smooth transitions between objects
   - MoveAlongPath: Follow complex paths
   - Rotating: Rotate objects around points
   - FadeIn/FadeOut: Smooth appearance/disappearance
   - Write: Animate text writing
   - Create: Build objects step by step

3. PLOTTING:
   - Axes: Create coordinate systems
   - plot(): Draw function graphs
   - get_graph_label(): Add labels to graphs
   - get_area(): Fill areas under curves
   - get_riemann_rectangles(): Show integration

4. 3D VISUALIZATION:
   - ThreeDScene: 3D scene class
   - Surface: Parametric 3D surfaces
   - set_camera_orientation(): Position camera
   - begin_ambient_camera_rotation(): Auto-rotate
   - ThreeDAxes: 3D coordinate system

5. ADVANCED TECHNIQUES:
   - ValueTracker: Animate changing values
   - add_updater(): Dynamic object updates
   - always_redraw(): Continuous redrawing
   - prepare_for_nonlinear_transform(): Complex transformations
   - apply_function(): Apply mathematical functions

6. LAYOUT BEST PRACTICES:
   - Use VGroup().arrange() for multiple objects
   - Position titles with to_edge(UP)
   - Use buff parameter for spacing
   - Avoid overlapping elements
   - Scale objects appropriately

7. TIMING AND PACING:
   - Use run_time parameter for animation speed
   - Add wait() for pauses
   - Use rate_func for animation curves
   - Balance content density with clarity"""
    
    def get_example_code_snippets(self, category: str = None) -> List[str]:
        """Get code snippets from examples for quick reference"""
        examples = self.examples
        if category:
            examples = self.get_examples_by_category(category)
        
        snippets = []
        for example in examples[:5]:  # Limit to 5 examples
            # Extract key parts of the code
            lines = example.code.split('\n')
            key_lines = []
            for line in lines:
                if any(keyword in line for keyword in ['self.play', 'self.add', 'VGroup', 'MathTex', 'Axes', 'Surface']):
                    key_lines.append(line.strip())
            
            if key_lines:
                snippet = f"# {example.name} - {example.description}\n" + '\n'.join(key_lines[:3])
                snippets.append(snippet)
        
        return snippets


# Global instance for easy access
manim_examples_service = ManimExamplesService()
