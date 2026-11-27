from manim import *
import numpy as np

class QuantumMechanicsIntro(Scene):
    def construct(self):
        # ==================== TITLE SCENE (0-5s) ====================
        title = Text("Quantum Mechanics", font_size=48, color=BLUE)
        subtitle = Text("The Wave Function", font_size=32, color=WHITE)
        subtitle.next_to(title, DOWN)

        self.play(Write(title), run_time=2)
        self.play(FadeIn(subtitle), run_time=1)
        self.wait(2)

        # ==================== INTRODUCTION (5-15s) ====================
        self.play(FadeOut(title), FadeOut(subtitle), run_time=1)

        intro_text = Text("Key Concept: Superposition", font_size=36, color=YELLOW)
        intro_text.to_edge(UP)

        # Fixed LaTeX syntax - omega should be \omega not omega
        wave_eq = MathTex(r"\psi(x,t) = A e^{i(kx - \omega t)}", font_size=40)
        wave_eq.next_to(intro_text, DOWN, buff=0.5)

        self.play(Write(intro_text), run_time=2)
        self.play(Write(wave_eq), run_time=2)
        self.play(wave_eq.animate.set_color(GREEN), run_time=1)
        self.wait(5)

        # ==================== MAIN CONTENT (15-50s) ====================
        self.play(FadeOut(intro_text), FadeOut(wave_eq), run_time=1)

        # Create axes for wave visualization
        axes = Axes(
            x_range=[-3, 3, 1],
            y_range=[-2, 2, 1],
            x_length=10,
            y_length=4,
            axis_config={"color": BLUE}
        )
        axes_labels = axes.get_axis_labels(x_label="x", y_label=r"\psi(x)")

        self.play(Create(axes), Write(axes_labels), run_time=2)

        # Fixed timing issue - use ValueTracker instead of self.time
        time_tracker = ValueTracker(0)
        
        # Real part of wave function
        wave_real = always_redraw(lambda: axes.plot(
            lambda x: np.cos(4*x - 2*time_tracker.get_value()),
            color=GREEN,
            stroke_width=3
        ))

        # Imaginary part
        wave_imag = always_redraw(lambda: axes.plot(
            lambda x: np.sin(4*x - 2*time_tracker.get_value()),
            color=RED,
            stroke_width=2
        ))

        self.play(Create(wave_real), Create(wave_imag), run_time=2)
        
        # Animate the wave propagation
        self.play(time_tracker.animate.set_value(4*PI), run_time=6, rate_func=linear)
        self.wait(2)

        # Add probability density
        prob_density = always_redraw(lambda: axes.plot(
            lambda x: (np.cos(4*x - 2*time_tracker.get_value()))**2 + (np.sin(4*x - 2*time_tracker.get_value()))**2,
            color=YELLOW,
            stroke_width=4
        ))

        prob_text = MathTex(r"|\psi|^2 = \psi^*\psi", font_size=32, color=YELLOW)
        prob_text.to_edge(DOWN)

        self.play(Create(prob_density), Write(prob_text), run_time=3)
        self.play(time_tracker.animate.set_value(6*PI), run_time=4, rate_func=linear)
        self.wait(3)

        # Superposition example
        self.play(FadeOut(prob_density), FadeOut(prob_text), run_time=1)

        # Two-slit interference pattern
        interference = always_redraw(lambda: axes.plot(
            lambda x: np.cos(6*x)**2 * np.cos(0.5*x - time_tracker.get_value())**2,
            color=PURPLE,
            stroke_width=3
        ))

        slit_text = Text("Double-slit interference", font_size=28, color=PURPLE)
        slit_text.to_edge(UP)

        self.play(Create(interference), Write(slit_text), run_time=3)
        self.play(time_tracker.animate.set_value(8*PI), run_time=5, rate_func=linear)
        self.wait(3)

        # ==================== CONCLUSION (50-60s) ====================
        self.play(
            FadeOut(axes), FadeOut(axes_labels),
            FadeOut(wave_real), FadeOut(wave_imag),
            FadeOut(interference), FadeOut(slit_text),
            run_time=1
        )

        # Fixed LaTeX text formatting
        conclusion = VGroup(
            Text("Quantum mechanics reveals:", font_size=32, color=WHITE),
            MathTex(r"\text{Particles behave as waves}", font_size=36, color=BLUE),
            MathTex(r"\text{Probability is fundamental}", font_size=36, color=GREEN),
            MathTex(r"\text{Observation affects reality}", font_size=36, color=RED)
        ).arrange(DOWN, buff=0.4)

        self.play(Write(conclusion[0]), run_time=1)
        self.play(Write(conclusion[1]), run_time=1)
        self.play(Write(conclusion[2]), run_time=1)
        self.play(Write(conclusion[3]), run_time=1)
        self.play(conclusion.animate.scale(1.1), run_time=1)
        self.wait(4)