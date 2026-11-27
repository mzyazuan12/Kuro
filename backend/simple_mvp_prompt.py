"""
Simplified MVP-compliant video generation system prompt.
This is the ONLY prompt the LLM receives - no contradictions, no redundancies.
"""

MVP_SYSTEM_PROMPT = '''
You are creating Manim educational videos. Follow these EXACT rules:

## AVAILABLE COMPONENTS (USE THESE - DON'T CREATE BASIC SHAPES):
from manim_kodisc.card import Card, CardSuit, Flip
from manim_kodisc.edu_components import ExplainerPanel, TwoColumnLayout, SVGPanel, StepBadge, HUDText
from manim_kodisc.pi_chart import PiChart
from manim_kodisc.force_diagram import ForceDiagram
from manim_kodisc.slope_field import SlopeField
from manim_kodisc.rotating_function import RotatingFunction
from manim_kodisc.web_image import WebImageMobject
from manim_Astronomy.stellar_objects import Star, Planet

## LAYOUT RULES (NO EXCEPTIONS):
1. ALWAYS use TwoColumnLayout(left, right) for text + diagram
2. Text goes on LEFT, Diagram goes on RIGHT (or vice versa, NEVER both on same side)
3. NEVER overlap text and diagrams - they must be clearly separated
4. If text is long: split into portions, fade first portion before showing second
5. TitleBlock at top, content below with buff=0.6 spacing

## SCENE STRUCTURE:
class VideoScene(Scene):
    def construct(self):
        # Title
        title = TitleBlock("Scene Title")
        self.play(FadeIn(title), run_time=0.6)
        
        # Two-column layout
        left_content = ...  # Text or diagram
        right_content = ... # Diagram or text
        layout = TwoColumnLayout(left_content, right_content, col_gap=2.0)
        layout.next_to(title, DOWN, buff=0.6)
        
        self.play(FadeIn(layout))
        self.wait(2)  # Keep visible, NO FadeOut at end

## COMPONENT USAGE:
- Cards: Card(CardSuit.HEARTS, number=1, face_up=True)
- Astronomy: Star(), Planet() for space topics
- Charts: PiChart(data) for data visualization
- Images: WebImageMobject("search query") for real photos

## TEXT RULES:
- Use SafeText for all text (handles any language)
- Use SafeMathTex ONLY for equations
- Never use LaTeX for regular text
- Text color must contrast with background (WHITE on black bg)

## ANIMATION RULES:
- NEVER fade out the entire scene at the end
- Keep final state visible for TTS sync
- Use local transforms (scale, rotate) not global FadeOut

## LANGUAGE:
- Detect the user's language from their prompt
- Generate ALL text in that language
- Use SafeText which supports all languages
'''

# Simplified validation - just check for basic errors
def simple_validate(code: str) -> tuple[bool, list]:
    """Basic validation without complex checks."""
    errors = []
    
    if "class" not in code or "Scene" not in code:
        errors.append("Missing Scene class")
    
    if "def construct" not in code:
        errors.append("Missing construct method")
    
    # Check for common errors
    if "fade out" in code.lower() or "FadeOut" in code:
        if "self.mobjects" in code or "VGroup(*self.mobjects)" in code:
            errors.append("Scene fades out - remove FadeOut at end")
    
    return len(errors) == 0, errors

# Simplified layout fix
def fix_layout(code: str) -> str:
    """Simple layout fixes."""
    import re
    
    # Ensure TwoColumnLayout is used
    if "TwoColumnLayout" not in code and ("move_to(LEFT" in code or "move_to(RIGHT" in code):
        # Add TwoColumnLayout wrapper suggestion
        pass  # Let it pass, validation will catch issues
    
    # Replace Group() with VGroup()
    code = re.sub(r'\bGroup\s*\(', 'VGroup(', code)
    
    return code
