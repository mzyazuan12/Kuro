from manim import *
from manim_kodisc import *
class WhatAreJacobiansAnimation(Scene):
    def construct(self):
        # Title
        title = Text("What are Jacobians?", font_size=48, color=BLUE)
        title.to_edge(UP, buff=0.8)
        self.play(Write(title))
        self.wait(1)

        # Introduction
        intro_text = Text("Jacobians: Transformations and Derivatives", font_size=32)
        intro_text.shift(UP * 1.2)
        self.play(FadeIn(intro_text))
        self.wait(1.5)

        # Define Jacobian
        jacobian_def = MathTex(r"J = \begin{bmatrix} \frac{\partial f_1}{\partial x_1} & \cdots & \frac{\partial f_1}{\partial x_n} \ \vdots & \ddots & \vdots \ \frac{\partial f_m}{\partial x_1} & \cdots & \frac{\partial f_m}{\partial x_n} \end{bmatrix}", font_size=36)
        jacobian_def.shift(UP * 0.5)

        # Explanation 1: Multivariable derivative
        explain1 = Text("Multivariable Derivative:", font_size=28)
        explain1.shift(DOWN * 1)
        explain1_detail = Text("Generalization of derivative for vector-valued functions", font_size=24)
        explain1_detail.shift(DOWN * 1.5)

        # Explanation 2: Transformation of coordinates
        explain2 = Text("Coordinate Transformation:", font_size=28)
        explain2.shift(DOWN * 2.5)
        explain2_detail = Text("How areas/volumes change under transformations", font_size=24)
        explain2_detail.shift(DOWN * 3)

        # Group explanations
        explanations = VGroup(explain1, explain1_detail, explain2, explain2_detail)
        explanations.arrange(DOWN, buff=0.5)

        # Animate Jacobian definition and explanations
        self.play(FadeOut(intro_text))
        self.wait(0.5)
        self.play(Write(jacobian_def))
        self.wait(1.5)
        self.play(FadeIn(explanations))
        self.wait(2)

        # Example: Polar coordinates
        example_title = Text("Example: Polar to Cartesian", font_size=32, color=GREEN)
        example_title.shift(UP * 2.5)

        # Move previous content up
        content_group = VGroup(jacobian_def, explanations)
        self.play(content_group.animate.shift(UP * 1.0))
        self.play(FadeIn(example_title))
        self.wait(0.5)

        # Define transformation
        x_eq = MathTex(r"x = r \cos(\theta)", font_size=30)
        y_eq = MathTex(r"y = r \sin(\theta)", font_size=30)
        transformation = VGroup(x_eq, y_eq)
        transformation.arrange(DOWN, buff=0.3)
        transformation.shift(DOWN * 1)

        # Jacobian for polar coordinates
        jacobian_polar = MathTex(r"J = \begin{bmatrix} \frac{\partial x}{\partial r} & \frac{\partial x}{\partial \theta} \ \frac{\partial y}{\partial r} & \frac{\partial y}{\partial \theta} \end{bmatrix} = \begin{bmatrix} \cos(\theta) & -r \sin(\theta) \ \sin(\theta) & r \cos(\theta) \end{bmatrix}", font_size=28)
        jacobian_polar.shift(DOWN * 2.5)

        # Determinant
        determinant = MathTex(r"\det(J) = r \cos^2(\theta) + r \sin^2(\theta) = r", font_size=28)
        determinant.shift(DOWN * 3.2)

        # Animate example
        self.play(Write(transformation))
        self.wait(1)
        self.play(Write(jacobian_polar))
        self.wait(1.5)
        self.play(Write(determinant))
        self.wait(2)

        # Application: Area scaling
        application_text = Text("Area Scaling: dA = r dr dθ", font_size=30, color=YELLOW)
        application_text.shift(DOWN * 0.5)

        group = VGroup(transformation, jacobian_polar, determinant)
        self.play(FadeOut(group))
        self.wait(0.3)
        self.play(application_text.animate.move_to(ORIGIN))
        self.wait(1)

        # Summary
        summary_text = Text("Jacobians: Key for multivariable calculus and transformations", font_size=32, color=GREEN)
        summary_text.shift(UP * 2.8)

        # Clear previous content
        self.play(FadeOut(example_title, content_group, application_text))
        self.wait(0.5)
        self.play(Write(summary_text))
        self.wait(1)

        # Bullet points
        point1 = Text("• Relate derivatives in different coordinate systems", font_size=26)
        point2 = Text("• Determine area/volume scaling", font_size=26)
        point3 = Text("• Used in optimization and change of variables", font_size=26)

        bullet_points = VGroup(point1, point2, point3)
        bullet_points.arrange(DOWN, buff=0.4)
        bullet_points.move_to(ORIGIN)
        bullet_points.shift(UP * 0.5)

        self.play(FadeIn(bullet_points, lag_ratio=0.3))
        self.wait(2)

        # Conclusion
        conclusion_text = Text("Thank you for watching!", font_size=40, color=BLUE)
        conclusion_text.shift(DOWN * 2)
        self.play(Write(conclusion_text))
        self.wait(1)

        # Final fadeout
        all_elements = VGroup(title, summary_text, bullet_points, conclusion_text)
        self.play(FadeOut(all_elements))
        self.wait(1)