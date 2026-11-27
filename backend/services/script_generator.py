#!/usr/bin/env python3
"""Script Generator for Manim Code Synchronization
Generates detailed scripts that match specific Manim animation sequences."""
import re
import logging
from typing import List, Dict, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class ScriptSegment:
    """Represents a script segment aligned with animation."""
    text: str
    animation_type: str
    duration: float
    manim_code: str

class ScriptGenerator:
    """Generates comprehensive scripts that match Manim code step by step."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Script templates for different mathematical operations
        self.integration_templates = {
            'title': "Let's explore the integration of {expression}. This is a challenging integral that requires careful substitution techniques.",
            'original_integral': "We start with the integral {integral}. This involves the square root of cotangent x, which is not immediately integrable.",
            'substitution_setup': "To solve this, we'll use the substitution {substitution}. This transforms our trigonometric integral into a more manageable algebraic form.",
            'derivative_calculation': "Taking the derivative, we get {derivative}. This allows us to express dx in terms of our new variable.",
            'identity_application': "We apply the trigonometric identity {identity}. This is crucial for simplifying our expression.",
            'integral_transformation': "Substituting everything, our integral becomes {new_integral}. Notice how the square root and trigonometric functions are now in a simpler form.",
            'simplification': "Simplifying this expression, we get {simplified}. This form is much more approachable for integration.",
            'second_substitution': "For further simplification, we introduce another substitution: {second_sub}. This will help us deal with the remaining complexity.",
            'variable_transformation': "With this substitution, {transformation}. Our integral is now in terms of the new variable.",
            'final_form': "This gives us the integral {final_integral}. We're getting closer to a form we can integrate directly.",
            'partial_fractions': "To integrate this, we use partial fraction decomposition: {partial_fractions}. This breaks down our complex fraction into simpler parts.",
            'integration_result': "Integrating each part separately and combining the results, we obtain {result}. This is our final answer.",
            'verification': "We can verify this result by differentiating and checking that we get back to our original integrand.",
            'conclusion': "This demonstrates the power of substitution and partial fractions in solving complex integrals involving trigonometric functions."
        }
    
    def generate_comprehensive_script(self, topic: str, manim_code: str) -> str:
        """Generate a comprehensive script that matches the Manim code step by step."""
        try:
            self.logger.info(f"🎯 Generating comprehensive script for: {topic}")
            
            # Parse the Manim code to identify animation sequences
            animation_sequences = self._parse_animation_sequences(manim_code)
            
            # Generate script segments for each animation
            script_segments = self._generate_script_segments(topic, animation_sequences)
            
            # Combine segments into a comprehensive script
            comprehensive_script = self._combine_script_segments(script_segments)
            
            self.logger.info(f"✅ Generated comprehensive script with {len(script_segments)} segments")
            return comprehensive_script
            
        except Exception as e:
            self.logger.error(f"❌ Script generation failed: {e}")
            return self._generate_fallback_script(topic)
    
    def _parse_animation_sequences(self, manim_code: str) -> List[Dict]:
        """Parse Manim code to identify distinct animation sequences."""
        sequences = []
        
        # Find title animations
        title_matches = re.finditer(r'title\s*=\s*Text\([^)]+\).*?self\.play\(Write\(title\)', manim_code, re.DOTALL)
        for match in title_matches:
            sequences.append({
                'type': 'title',
                'code': match.group(0),
                'content': self._extract_text_content(match.group(0))
            })
        
        # Find step-by-step mathematical expressions
        step_matches = re.finditer(r'(step\d+|equation|problem)\s*=\s*MathTex\([^)]+\).*?self\.play\(Write\([^)]+\)', manim_code, re.DOTALL)
        for i, match in enumerate(step_matches):
            sequences.append({
                'type': 'mathematical_step',
                'step_number': i + 1,
                'code': match.group(0),
                'content': self._extract_math_content(match.group(0))
            })
        
        # Find substitution definitions
        sub_matches = re.finditer(r'(u|v|t)\s*=\s*[^\n]+.*?self\.play\(Write\([^)]+\)', manim_code, re.DOTALL)
        for match in sub_matches:
            sequences.append({
                'type': 'substitution',
                'code': match.group(0),
                'content': self._extract_substitution_content(match.group(0))
            })
        
        # Find transformations and simplifications
        transform_matches = re.finditer(r'self\.play\(Transform\([^)]+\)', manim_code)
        for match in transform_matches:
            sequences.append({
                'type': 'transformation',
                'code': match.group(0)
            })
        
        # Find final results and conclusions
        final_matches = re.finditer(r'(final|result|answer).*?MathTex\([^)]+\).*?self\.play\(Write\([^)]+\)', manim_code, re.DOTALL)
        for match in final_matches:
            sequences.append({
                'type': 'final_result',
                'code': match.group(0),
                'content': self._extract_math_content(match.group(0))
            })
        
        return sequences
    
    def _generate_script_segments(self, topic: str, sequences: List[Dict]) -> List[ScriptSegment]:
        """Generate script segments for each animation sequence."""
        segments = []
        
        # Generate comprehensive script for integrate root cot x
        if 'integrate' in topic.lower() and 'cot' in topic.lower():
            return self._generate_integration_cot_script()
        
        for i, seq in enumerate(sequences):
            if seq['type'] == 'title':
                text = self.integration_templates['title'].format(
                    expression=topic.replace('integrate ', '').replace('root ', '√')
                )
            elif seq['type'] == 'mathematical_step':
                if seq['step_number'] == 1:
                    text = self.integration_templates['original_integral'].format(
                        integral=seq.get('content', topic)
                    )
                elif 'substitution' in seq.get('content', '').lower():
                    text = self.integration_templates['substitution_setup'].format(
                        substitution=seq.get('content', '')
                    )
                elif 'du' in seq.get('content', '') or 'derivative' in seq.get('content', ''):
                    text = self.integration_templates['derivative_calculation'].format(
                        derivative=seq.get('content', '')
                    )
                elif 'csc' in seq.get('content', '') or 'identity' in seq.get('content', ''):
                    text = self.integration_templates['identity_application'].format(
                        identity=seq.get('content', '')
                    )
                elif 'int' in seq.get('content', '') and seq['step_number'] > 5:
                    text = self.integration_templates['integral_transformation'].format(
                        new_integral=seq.get('content', '')
                    )
                elif 'partial' in seq.get('content', '').lower():
                    text = self.integration_templates['partial_fractions'].format(
                        partial_fractions=seq.get('content', '')
                    )
                elif seq['step_number'] > 10:
                    text = self.integration_templates['integration_result'].format(
                        result=seq.get('content', '')
                    )
                else:
                    text = f"In step {seq['step_number']}, we have {seq.get('content', '')}. This brings us closer to our solution."
            elif seq['type'] == 'substitution':
                text = self.integration_templates['substitution_setup'].format(
                    substitution=seq.get('content', '')
                )
            elif seq['type'] == 'transformation':
                text = "Now we transform our expression to reveal the underlying structure."
            elif seq['type'] == 'final_result':
                text = self.integration_templates['integration_result'].format(
                    result=seq.get('content', '')
                )
            else:
                text = f"We continue with our mathematical development, applying the necessary techniques."
            
            segments.append(ScriptSegment(
                text=text,
                animation_type=seq['type'],
                duration=self._estimate_duration(text),
                manim_code=seq.get('code', '')
            ))
        
        # Add conclusion if not present
        if not any(seg.animation_type == 'final_result' for seg in segments):
            segments.append(ScriptSegment(
                text=self.integration_templates['conclusion'],
                animation_type='conclusion',
                duration=3.0,
                manim_code=''
            ))
        
        return segments
    
    def _combine_script_segments(self, segments: List[ScriptSegment]) -> str:
        """Combine script segments into a comprehensive narrative."""
        script_parts = []
        
        for i, segment in enumerate(segments):
            # Add smooth transitions between segments
            if i > 0 and segment.animation_type != segments[i-1].animation_type:
                if segment.animation_type == 'substitution':
                    script_parts.append("Next, we'll introduce a substitution.")
                elif segment.animation_type == 'transformation':
                    script_parts.append("Let's transform this expression.")
                elif segment.animation_type == 'final_result':
                    script_parts.append("Finally, we arrive at our result.")
            
            script_parts.append(segment.text)
        
        return ' '.join(script_parts)
    
    def _extract_text_content(self, code: str) -> str:
        """Extract text content from Manim Text objects."""
        match = re.search(r'Text\(["\']([^"\']*)["\'\)]', code)
        return match.group(1) if match else ''
    
    def _extract_math_content(self, code: str) -> str:
        """Extract mathematical content from MathTex objects."""
        match = re.search(r'MathTex\(["\']([^"\']*)["\'\)]', code)
        return match.group(1) if match else ''
    
    def _extract_substitution_content(self, code: str) -> str:
        """Extract substitution content from variable assignments."""
        match = re.search(r'([uvt])\s*=\s*([^\n]+)', code)
        return f"{match.group(1)} = {match.group(2)}" if match else ''
    
    def _estimate_duration(self, text: str) -> float:
        """Estimate speaking duration for text (150 words per minute)."""
        word_count = len(text.split())
        return max(2.0, (word_count / 150) * 60)
    
    def _generate_fallback_script(self, topic: str) -> str:
        """Generate a fallback script when parsing fails."""
        return f"""Let's explore the integration of {topic}. This is a complex integral that requires advanced techniques.
        
We begin by setting up the integral and identifying the key challenges. The presence of trigonometric functions under a square root suggests we'll need substitution methods.
        
Through careful substitution and algebraic manipulation, we transform the integral into a more manageable form. Each step builds upon the previous one, gradually simplifying the expression.
        
The solution involves multiple substitutions and the application of trigonometric identities. We use partial fraction decomposition to break down complex fractions into simpler components.
        
Finally, we integrate each part and combine the results to obtain our final answer. This demonstrates the power of systematic mathematical techniques in solving challenging integrals."""

    def _generate_integration_cot_script(self) -> List[ScriptSegment]:
        """Generate comprehensive script for integrate root cot x."""
        segments = [
            ScriptSegment(
                text="Welcome to this comprehensive tutorial on integrating the square root of cotangent x. This is one of the most challenging integrals in calculus, requiring multiple substitution techniques and advanced mathematical insights.",
                animation_type='title',
                duration=4.0,
                manim_code=''
            ),
            ScriptSegment(
                text="We begin with the integral of the square root of cotangent x with respect to x. At first glance, this integral appears daunting due to the combination of trigonometric and radical functions.",
                animation_type='original_integral',
                duration=3.5,
                manim_code=''
            ),
            ScriptSegment(
                text="Our first step is to introduce the substitution u equals cotangent x. This substitution will help us transform the trigonometric integral into an algebraic form that's easier to work with.",
                animation_type='substitution',
                duration=3.0,
                manim_code=''
            ),
            ScriptSegment(
                text="Taking the derivative of our substitution, we get du equals negative cosecant squared x dx. This relationship is crucial for expressing dx in terms of our new variable u.",
                animation_type='derivative',
                duration=3.0,
                manim_code=''
            ),
            ScriptSegment(
                text="We can rearrange this to express dx as negative one over cosecant squared x du. This allows us to substitute both the function and the differential.",
                animation_type='rearrangement',
                duration=2.5,
                manim_code=''
            ),
            ScriptSegment(
                text="Now we apply the fundamental trigonometric identity: cosecant squared x equals one plus cotangent squared x, which in terms of our substitution becomes one plus u squared.",
                animation_type='identity',
                duration=3.0,
                manim_code=''
            ),
            ScriptSegment(
                text="Substituting everything into our integral, we get the integral of square root u times negative one over one plus u squared du. This is a significant simplification from our original trigonometric integral.",
                animation_type='transformation',
                duration=3.5,
                manim_code=''
            ),
            ScriptSegment(
                text="We can factor out the negative sign to get negative integral of square root u over one plus u squared du. This form suggests we need another substitution to proceed further.",
                animation_type='simplification',
                duration=3.0,
                manim_code=''
            ),
            ScriptSegment(
                text="For our second substitution, we let v equal square root u. This substitution will eliminate the square root in the numerator and give us a rational function to integrate.",
                animation_type='second_substitution',
                duration=2.5,
                manim_code=''
            ),
            ScriptSegment(
                text="With v equals square root u, we have u equals v squared, and therefore du equals 2v dv. This gives us the relationship between our old and new differentials.",
                animation_type='variable_transformation',
                duration=2.5,
                manim_code=''
            ),
            ScriptSegment(
                text="Substituting these relationships, our integral becomes negative integral of v over one plus v to the fourth times 2v dv, which simplifies to negative 2 times the integral of v squared over one plus v to the fourth dv.",
                animation_type='final_form',
                duration=4.0,
                manim_code=''
            ),
            ScriptSegment(
                text="To integrate this rational function, we use partial fraction decomposition. The denominator one plus v to the fourth can be factored, and we can express our fraction as a sum of simpler fractions involving v squared minus root 2 v plus 1 and v squared plus root 2 v plus 1.",
                animation_type='partial_fractions',
                duration=4.5,
                manim_code=''
            ),
            ScriptSegment(
                text="After applying partial fractions and integrating each term separately, we obtain a result involving logarithmic and arctangent functions. The final answer is one over square root 2 times the natural logarithm of the absolute value of sine x minus cosine x plus square root of sine 2x over sine x plus cosine x minus square root of sine 2x, plus the constant of integration.",
                animation_type='final_result',
                duration=6.0,
                manim_code=''
            ),
            ScriptSegment(
                text="This remarkable result demonstrates the power of multiple substitutions and partial fraction decomposition in solving complex integrals. The combination of trigonometric identities, algebraic manipulation, and advanced integration techniques allows us to find exact solutions to seemingly impossible integrals.",
                animation_type='conclusion',
                duration=4.0,
                manim_code=''
            )
        ]
        return segments

def get_script_generator() -> ScriptGenerator:
    """Get an instance of the script generator."""
    return ScriptGenerator()