from manim import *
from manim_kodisc import *

class EducationalScene(Scene):
    def construct(self):
            # Enhanced version with improved layout and flow
            # Title section with proper positioning
            title = Text("Integrating \ln(x)", font_size=48, color=BLUE)
            title.to_edge(UP, buff=0.8)
            self.play(Write(title))
            self.wait(1)
            # Introduction with clear positioning
            intro_text = Text("Integration by Parts", font_size=36)
            intro_text.next_to(title, DOWN, buff=1.0)
            self.play(FadeIn(intro_text))
            self.wait(1.5)
            # Mathematical content with optimized layout
            formulas = self._create_optimized_formulas()
            # Clear previous content smoothly
            self.play(FadeOut(intro_text))
            self.wait(0.5)
            # Present formulas with improved flow
            self._present_formulas_with_flow(formulas)
            # Enhanced visual elements
            self._add_enhanced_visuals()
            # Smooth conclusion
            self._create_smooth_conclusion(title, formulas)
        def _create_optimized_formulas(self):
            """Create optimized mathematical formulas"""
            formulas = []
            # Optimized LaTeX expressions
            formula_texts = [
                r"\int \ln(x) dx",
                r_u = \ln(x)",
                r_dv = dx",
                r_du = \frac{1}{x} dx",
                r_v = x",
                r"\int u_dv = uv - \int v_du",
                r"\int \ln(x) dx = x\ln(x) - \int x \cdot \frac{1}{x} dx",
                r"\int \ln(x) dx = x\ln(x) - \int 1_dx",
                r"\int \ln(x) dx = x\ln(x) - x + C"
            ]
            for i, formula_text in enumerate(formula_texts):
                formula = MathTex(formula_text, font_size=44)
                formulas.append(formula)
            # Arrange formulas with proper spacing
            formula_group = VGroup(*formulas)
            formula_group.arrange(DOWN, buff=0.4)
            formula_group.move_to(ORIGIN)
            return formulas
        def _present_formulas_with_flow(self, formulas):
            """Present formulas with enhanced flow"""
            # Present initial problem
            self.play(Write(formulas[0]))
            self.wait(1)
            # Show substitution setup
            substitution_group = VGroup(formulas[1], formulas[2])
            self.play(Write(substitution_group))
            self.wait(1)
            # Show derivatives
            derivative_group = VGroup(formulas[3], formulas[4])
            self.play(Write(derivative_group))
            self.wait(1)
            # Show integration by parts formula
            self.play(Write(formulas[5]))
            self.wait(1.5)
            # Move previous formulas up to make space
            previous_formulas = VGroup(*formulas[:6])
            self.play(previous_formulas.animate.shift(UP * 2.5))
            self.wait(0.5)
            # Show solution steps
            for i in range(6, len(formulas)):
                self.play(Write(formulas[i]))
                self.wait(1.5 if i == len(formulas)
        def _add_enhanced_visuals(self):
            """Add enhanced visual elements"""
            # Summary section with better positioning
            summary = Text("Final Answer:", font_size=36, color=GREEN)
            summary.shift(DOWN * 2.5)
            self.play(FadeIn(summary))
            self.wait(1)
            # Enhanced rotating function with better parameters
                rotating_func = RotatingFunction(
                    func=lambda x: np.log(x) if x > 0 else 0,
                    axis=[1, 0, 0],
                    color=YELLOW,
                    opacity=0.7,
                    x_range=[0.1, 5],
                    resolution=50
                )
                # Position the rotating function appropriately
                rotating_func.shift(DOWN * 1)
                self.play(Create(rotating_func))
                self.wait(2)
                return rotating_func
                # Fallback to simple visual if RotatingFunction fails
                simple_visual = Circle(radius=1, color=YELLOW, fill_opacity=0.3)
                simple_visual.shift(DOWN * 1)
                self.play(Create(simple_visual))
                self.wait(2)
                return simple_visual
        def _create_smooth_conclusion(self, title, formulas):
            """Create smooth conclusion"""
            conclusion = Text("Thank you for watching!", font_size=40, color=BLUE)
            conclusion.shift(DOWN * 3)
            self.play(Write(conclusion))
            self.wait(1)
            # Final fadeout with all elements
            all_elements = VGroup(title, *formulas, conclusion)
            self.play(FadeOut(all_elements), run_time=2)
            self.wait(1)
