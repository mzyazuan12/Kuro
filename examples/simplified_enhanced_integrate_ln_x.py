from manim import *
from manim_kodisc import *
import numpy as np

class IntegrateLnXAnimation(Scene):
    def construct(self):
        """Optimized integration animation with improved flow and positioning"""
        
        # Create all elements first for better memory management
        title, intro_text, formulas = self._create_all_elements()
        
        # Orchestrated presentation flow
        self._present_title_and_intro(title, intro_text)
        self._present_mathematical_content(formulas)
        visual_element = self._add_enhanced_visuals()
        self._create_optimized_conclusion(title, formulas, visual_element)
    
    def _create_all_elements(self):
        """Create all UI elements with optimized positioning and styling"""
        
        # Title with consistent styling
        title = Text("Integrating ln(x)", font_size=48, color=BLUE)
        title.to_edge(UP, buff=0.8)
        
        # Introduction text
        intro_text = Text("Integration by Parts", font_size=36, color=WHITE)
        intro_text.next_to(title, DOWN, buff=1.2)
        
        # Optimized mathematical formulas with consistent LaTeX formatting
        formula_data = [
            (r"\int \ln(x) \,dx", 48, YELLOW),  # Main problem - highlighted
            (r"u = \ln(x), \quad dv = dx", 40, WHITE),  # Substitution pair
            (r"du = \frac{1}{x} \,dx, \quad v = x", 40, WHITE),  # Derivative pair
            (r"\int u \,dv = uv - \int v \,du", 42, GREEN),  # Integration by parts formula
            (r"\int \ln(x) \,dx = x\ln(x) - \int x \cdot \frac{1}{x} \,dx", 36, WHITE),
            (r"\int \ln(x) \,dx = x\ln(x) - \int 1 \,dx", 38, WHITE),
            (r"\int \ln(x) \,dx = x\ln(x) - x + C", 44, YELLOW)  # Final answer - highlighted
        ]
        
        formulas = []
        for latex_text, font_size, color in formula_data:
            formula = MathTex(latex_text, font_size=font_size, color=color)
            formulas.append(formula)
        
        # Arrange formulas with optimal spacing
        formula_group = VGroup(*formulas)
        formula_group.arrange(DOWN, buff=0.6)
        formula_group.move_to(ORIGIN)
        
        return title, intro_text, formulas
    
    def _present_title_and_intro(self, title, intro_text):
        """Present title and introduction with smooth transitions"""
        self.play(Write(title), run_time=1.5)
        self.wait(0.8)
        
        self.play(FadeIn(intro_text), run_time=1.2)
        self.wait(1.5)
        
        # Smooth transition out
        self.play(FadeOut(intro_text), run_time=0.8)
        self.wait(0.3)
    
    def _present_mathematical_content(self, formulas):
        """Present mathematical content with logical grouping and optimal timing"""
        
        # Present main problem
        self.play(Write(formulas[0]), run_time=1.5)
        self.wait(1.2)
        
        # Present substitution pairs as logical groups
        self.play(Write(formulas[1]), run_time=1.3)
        self.wait(0.8)
        
        self.play(Write(formulas[2]), run_time=1.3)
        self.wait(0.8)
        
        # Present integration by parts formula with emphasis
        self.play(Write(formulas[3]), run_time=1.8)
        self.wait(1.5)
        
        # Move setup formulas up to make space for solution
        setup_group = VGroup(*formulas[:4])
        self.play(setup_group.animate.shift(UP * 2.2), run_time=1.2)
        self.wait(0.5)
        
        # Present solution steps with appropriate pacing
        solution_steps = formulas[4:]
        for i, formula in enumerate(solution_steps):
            run_time = 1.8 if i == len(solution_steps) - 1 else 1.4
            wait_time = 2.2 if i == len(solution_steps) - 1 else 1.2
            
            self.play(Write(formula), run_time=run_time)
            self.wait(wait_time)
    
    def _add_enhanced_visuals(self):
        """Add enhanced visual elements with robust error handling"""
        
        # Summary section with optimal positioning
        summary = Text("Final Answer:", font_size=38, color=GREEN, weight=BOLD)
        summary.shift(DOWN * 2.8)
        self.play(FadeIn(summary), run_time=1.2)
        self.wait(1)
        
        # Enhanced rotating function with comprehensive error handling
        try:
            rotating_func = RotatingFunction(
                func=lambda x: np.log(x) if x > 0.01 else -4.6,  # Handle domain issues
                axis=[1, 0, 0],
                color=YELLOW,
                opacity=0.75,
                x_range=[0.1, 4],
                resolution=60,
                stroke_width=3
            )
            
            # Optimal positioning for visual appeal
            rotating_func.scale(0.8).shift(DOWN * 1.2)
            self.play(Create(rotating_func), run_time=2.5)
            self.wait(2)
            
            return VGroup(summary, rotating_func)
            
        except Exception as e:
            # Robust fallback with mathematical relevance
            fallback_visual = VGroup(
                Circle(radius=0.8, color=YELLOW, stroke_width=3),
                Text("ln(x)", font_size=24, color=WHITE)
            )
            fallback_visual.shift(DOWN * 1.2)
            self.play(Create(fallback_visual), run_time=2)
            self.wait(2)
            
            return VGroup(summary, fallback_visual)
    
    def _create_optimized_conclusion(self, title, formulas, visual_element):
        """Create optimized conclusion with proper element management and smooth transitions"""
        
        # Conclusion with enhanced styling
        conclusion = Text(
            "Thank you for watching!", 
            font_size=42, 
            color=BLUE,
            weight=BOLD
        )
        conclusion.shift(DOWN * 3.2)
        
        # Smooth conclusion presentation
        self.play(Write(conclusion), run_time=1.8)
        self.wait(1.5)
        
        # Optimized final fadeout with all elements properly grouped
        all_elements = VGroup(
            title,
            *formulas,
            visual_element,
            conclusion
        )
        
        # Elegant final transition
        self.play(
            FadeOut(all_elements), 
            run_time=2.5,
            rate_func=smooth
        )
        self.wait(1)
