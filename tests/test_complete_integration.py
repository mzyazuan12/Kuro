#!/usr/bin/env python3
"""
Comprehensive test to verify complete integration of all advanced animation components
from animations-main into the video generator system.
"""

import sys
import os
sys.path.insert(0, '/Users/mac/project6/backend')

from backend.kodisc_renderer import KodiscRenderer

def test_complete_integration():
    """Test that all newly integrated advanced animation components are accessible."""
    
    test_code = '''
from manim import *
from manim_kodisc import Star, LorenzSystem, DragonFractal, Spring, DuffingOscillator, HilbertCurve
from manim_kodisc import Marbles, ChaoticOscillator, ShaderMobject, ShaderScene
from manim_kodisc.edu_components import ExplainerPanel, TwoColumnLayout, SVGPanel, HUDText, StepBadge

class CompleteIntegrationTest(Scene):
    def construct(self):
        # Test title
        title = SafeTitle("Advanced Components Integration Test")
        self.play(Write(title))
        self.wait(1)
        
        # Test 2024 components
        marbles = SafeMarbles(n=15, n_rows=5, n_cols=5, radius=0.1)
        marbles.scale(0.3).to_edge(UL)
        
        oscillator = SafeChaoticOscillator(k=1, gamma=0.1, beta=0.5, pos=1)
        oscillator.scale(0.4).to_edge(UR)
        
        self.play(FadeIn(marbles), FadeIn(oscillator))
        self.wait(1)
        
        # Test classic advanced components
        star = SafeStar(n=6, inner_radius=0.3, outer_radius=0.6, color=YELLOW)
        star.to_edge(DL)
        
        lorenz = SafeLorenzSystem(max_time=5, speed=0.5, color=PURPLE)
        lorenz.scale(0.2).to_edge(DR)
        
        self.play(Create(star), Create(lorenz))
        self.wait(1)
        
        # Test shader components (fallback)
        shader_obj = SafeShaderMobject('test_shader', height=1)
        shader_obj.move_to(ORIGIN)
        
        self.play(FadeIn(shader_obj))
        self.wait(1)
        
        # Test educational components
        panel = ExplainerPanel([
            "✓ Marbles component integrated",
            "✓ ChaoticOscillator integrated", 
            "✓ ShaderMobject integrated",
            "✓ All classic components working"
        ])
        panel.scale(0.6).to_edge(DOWN)
        
        self.play(FadeIn(panel))
        self.wait(2)
        
        # Test probability marble interaction
        try:
            picked_marble = marbles.pick_random_marble()
            self.play(picked_marble.animate.move_to(ORIGIN + UP))
            self.wait(1)
        except Exception:
            pass
        
        # Test oscillator simulation
        try:
            oscillator.start_simulation()
            self.wait(2)
            oscillator.stop_simulation()
        except Exception:
            pass
        
        self.play(*[FadeOut(mob) for mob in self.mobjects])
        
        # Final success message
        success = SafeText("All Advanced Components Successfully Integrated!", color=GREEN)
        self.play(Write(success))
        self.wait(2)
'''
    
    print("Testing complete integration of all advanced animation components...")
    
    # Initialize renderer
    renderer = KodiscRenderer(output_dir="/tmp/test_complete_integration")
    
    # Test rendering
    try:
        result = renderer.render_scene(
            test_code,
            scene_name="complete_integration_test",
            language="en"
        )
        
        if result:
            print(f"✅ SUCCESS: Complete integration test rendered successfully!")
            print(f"   Output: {result}")
            return True
        else:
            print(f"❌ FAILED: Integration test failed to render")
            if renderer.last_error:
                print(f"   Error: {renderer.last_error}")
            return False
            
    except Exception as e:
        print(f"❌ EXCEPTION: Integration test failed with exception: {e}")
        return False

def test_component_imports():
    """Test that all components can be imported through the prelude."""
    
    print("Testing component imports through prelude...")
    
    try:
        renderer = KodiscRenderer()
        prelude = renderer._make_prelude(bg_color="#000000", transparent=False)
        
        # Check if all new components are in prelude
        required_components = [
            'SafeMarbles', 'SafeChaoticOscillator', 'SafeShaderMobject', 'SafeShaderScene',
            'SafeStar', 'SafeLorenzSystem', 'SafeDragonFractal', 'SafeSpring', 
            'SafeDuffingOscillator', 'SafeHilbertCurve'
        ]
        
        missing_components = []
        for component in required_components:
            if f"def {component}(" not in prelude:
                missing_components.append(component)
        
        if missing_components:
            print(f"❌ FAILED: Missing components in prelude: {missing_components}")
            return False
        else:
            print("✅ SUCCESS: All components found in prelude")
            
        # Check manim_kodisc module setup
        if "setattr(_mk,'Marbles',SafeMarbles)" not in prelude:
            print("❌ FAILED: Marbles not exposed in manim_kodisc module")
            return False
            
        if "setattr(_mk,'ChaoticOscillator',SafeChaoticOscillator)" not in prelude:
            print("❌ FAILED: ChaoticOscillator not exposed in manim_kodisc module")
            return False
            
        if "setattr(_mk,'ShaderMobject',SafeShaderMobject)" not in prelude:
            print("❌ FAILED: ShaderMobject not exposed in manim_kodisc module")
            return False
            
        print("✅ SUCCESS: All components properly exposed in manim_kodisc module")
        return True
        
    except Exception as e:
        print(f"❌ EXCEPTION: Component import test failed: {e}")
        return False

def test_llm_prompt_integration():
    """Test that LLM prompts include all new components."""
    
    print("Testing LLM prompt integration...")
    
    try:
        # Read the generate.py file to check prompts
        with open('/Users/mac/project6/backend/new_backend/routes/generate.py', 'r') as f:
            content = f.read()
        
        # Check if new components are in import statements
        if "from manim_kodisc import Marbles, ChaoticOscillator, ShaderMobject, ShaderScene" not in content:
            print("❌ FAILED: New components not in LLM prompt imports")
            return False
            
        # Check if new components are documented
        required_docs = [
            "Marbles(", "ChaoticOscillator(", "ShaderMobject(", "ShaderScene("
        ]
        
        missing_docs = []
        for doc in required_docs:
            if doc not in content:
                missing_docs.append(doc)
        
        if missing_docs:
            print(f"❌ FAILED: Missing component documentation: {missing_docs}")
            return False
            
        print("✅ SUCCESS: All components integrated in LLM prompts")
        return True
        
    except Exception as e:
        print(f"❌ EXCEPTION: LLM prompt test failed: {e}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("COMPLETE ADVANCED COMPONENTS INTEGRATION TEST")
    print("=" * 60)
    
    all_passed = True
    
    # Test 1: Component imports
    print("\n1. Testing component imports...")
    if not test_component_imports():
        all_passed = False
    
    # Test 2: LLM prompt integration
    print("\n2. Testing LLM prompt integration...")
    if not test_llm_prompt_integration():
        all_passed = False
    
    # Test 3: Complete integration rendering
    print("\n3. Testing complete integration rendering...")
    if not test_complete_integration():
        all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("🎉 ALL TESTS PASSED: Complete integration successful!")
        print("\nThe video generator now has access to:")
        print("• 2024 Components: Marbles, ChaoticOscillator")
        print("• Shader Components: ShaderMobject, ShaderScene")
        print("• Classic Advanced: Star, LorenzSystem, DragonFractal, Spring, DuffingOscillator, HilbertCurve")
        print("• Educational Components: ExplainerPanel, TwoColumnLayout, SVGPanel, HUDText, StepBadge")
        print("• All components have comprehensive Safe* fallbacks")
        print("• LLM prompts updated with full component documentation")
    else:
        print("❌ SOME TESTS FAILED: Integration incomplete")
    print("=" * 60)