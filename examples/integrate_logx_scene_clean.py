from manim import *

class integratelogxScene(Scene):
    def construct(self):
        # Title
        title = Text("Integrating log(x)").to_edge(UP)
        self.play(Write(title))

        # Define functions
        func_log = lambda x: np.log(x) if x > 0 else 0  # Handle x <= 0
        func_int_log = lambda x: x * np.log(x) - x if x > 0 else 0 # Handle x <= 0

        # Create axes
        axes = Axes(x_range=[0.1, 5, 1], y_range=[-3, 3, 1], axis_config={"include_numbers": True})
        axes.add_coordinate_labels()
        self.play(Create(axes), run_time=2)

        # Plot log(x)
        log_graph = axes.plot(func_log, x_range=[0.1, 5], color=BLUE)
        log_label = MathTex("log(x)").next_to(log_graph, RIGHT)
        self.play(Create(log_graph), Write(log_label), run_time=2)

        # Show integration by parts formula
        integration_by_parts = MathTex(r"\int u \, dv = uv - \int v \, du").to_edge(UL, buff=0.5)
        self.play(Write(integration_by_parts), run_time=2)

        # Explain u and dv
        u_eq = MathTex("u = log(x)").next_to(integration_by_parts, DOWN, aligned_edge=LEFT)
        dv_eq = MathTex("dv = dx").next_to(u_eq, DOWN, aligned_edge=LEFT)
        du_eq = MathTex(r"du = \frac{dx}{x}").next_to(dv_eq, DOWN, aligned_edge=LEFT)
        v_eq = MathTex("v = x").next_to(du_eq, DOWN, aligned_edge=LEFT)
        self.play(Write(u_eq), Write(dv_eq), Write(du_eq), Write(v_eq), run_time=2)

        # Plot the integral of log(x)
        int_log_graph = axes.plot(func_int_log, x_range=[0.1, 5], color=GREEN)
        int_log_label = MathTex(r"\int log(x) \, dx").next_to(int_log_graph, RIGHT)
        self.play(Create(int_log_graph), Write(int_log_label), run_time=2)

        # Show the result
        result = MathTex(r"\int log(x) \, dx = x \cdot log(x) - x + C").to_edge(DOWN)
        self.play(Write(result), run_time=2)

        # Highlight the area under the curve (optional, for visualization)
        # area = axes.get_area(log_graph, x_range=[1, 3], color=YELLOW, opacity=0.5)
        # self.play(Create(area), run_time=1)

        # Final pause
        self.wait(3)