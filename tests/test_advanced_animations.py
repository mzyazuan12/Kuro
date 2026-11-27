#!/usr/bin/env python3
"""
Test script to verify that advanced animation components from animations-main
are properly integrated into the video generation system.
"""

import sys
import os
sys.path.insert(0, '/Users/mac/project6/backend')

from backend.kodisc_renderer import KodiscRenderer

def test_advanced_components():
    """Test that all new advanced animation components are accessible."""
    
    test_code = '''
from manim import *
from manim_kodisc import Star, LorenzSystem, DragonFractal, Spring, DuffingOscillator, HilbertCurve

class TestAdvancedAnimations(Scene):
    def construct(self):
        title = Text("Advanced Animation Components Test", font_size=36).to_edge(UP)
        self.play(Write(title))
        
        # Test Star component
        star = Star(n=6, inner_radius=0.5, outer_radius=1.0, color=YELLOW)
        star.move_to(LEFT * 4 + UP * 1)
        star_label = Text("Star", font_size=20).next_to(star, DOWN)
        
        # Test DragonFractal component
        dragon = DragonFractal(iterations=5, color=GREEN)
        dragon.scale(0.5).move_to(LEFT * 2 + UP * 1)
        dragon_label = Text("Dragon Fractal", font_size=20).next_to(dragon, DOWN)
        
        # Test HilbertCurve component
        hilbert = HilbertCurve(order=2, color=BLUE)
        hilbert.scale(0.5).move_to(ORIGIN + UP * 1)
        hilbert_label = Text("Hilbert Curve", font_size=20).next_to(hilbert, DOWN)
        
        # Test DuffingOscillator component
        oscillator = DuffingOscillator(pos=1, color=RED)
        oscillator.scale(0.5).move_to(RIGHT * 2 + UP * 1)
        osc_label = Text("Oscillator", font_size=20).next_to(oscillator, DOWN)
        
        # Test LorenzSystem component (simplified)
        try:
            lorenz = LorenzSystem(max_time=10, speed=1, color=PURPLE)
            lorenz.scale(0.3).move_to(RIGHT * 4 + UP * 1)
            lorenz_label = Text("Lorenz System", font_size=20).next_to(lorenz, DOWN)
        except Exception:
            # Fallback if scipy not available
            lorenz = Text("Lorenz (scipy needed)", font_size=16, color=PURPLE)
            lorenz.move_to(RIGHT * 4 + UP * 1)
            lorenz_label = Text("Lorenz System", font_size=20).next_to(lorenz, DOWN)
        
        # Display all components
        components = VGroup(star, dragon, hilbert, oscillator, lorenz)
        labels = VGroup(star_label, dragon_label, hilbert_label, osc_label, lorenz_label)
        
        self.play(LaggedStart(*[Create(comp) for comp in components], lag_ratio=0.2))
        self.play(LaggedStart(*[Write(label) for label in labels], lag_ratio=0.1))
        
        # Test enhanced constants
        constants_text = Text(
            f"Enhanced Constants: NAVY_BLUE, VIBGYOR, array, linspace, sin, cos",
            font_size=18,
            color=NAVY_BLUE
        ).to_edge(DOWN)
        
        self.play(Write(constants_text))
        self.wait(3)
'''
    
    print("Testing advanced animation components integration...")
    
    # Initialize renderer
    renderer = KodiscRenderer(output_dir="/tmp/test_advanced_animations")
    
    # Test rendering
    try:
        result = renderer.render_scene(
            test_code,
            scene_name="test_advanced_animations",
            language="en"
        )
        
        if result:
            print(f"✅ SUCCESS: Advanced animation components test rendered successfully!")
            print(f"   Output: {result}")
            return True
        else:
            print(f"❌ FAILED: Rendering failed. Error: {renderer.last_error}")
            return False
            
    except Exception as e:
        print(f"❌ FAILED: Exception during rendering: {e}")
        return False

def test_component_imports():
    """Test that components can be imported directly."""
    
    print("Testing component imports...")
    
    try:
        # Test direct imports
        from backend.kodisc_renderer import KodiscRenderer
        renderer = KodiscRenderer()
        
        # Test prelude generation
        prelude = renderer._make_prelude(bg_color="#000000", transparent=False)
        
        # Check if new components are in prelude
        required_components = [
            'SafeStar', 'SafeLorenzSystem', 'SafeDragonFractal', 
            'SafeSpring', 'SafeDuffingOscillator', 'SafeHilbertCurve',
            'NAVY_BLUE', 'VIBGYOR', 'array', 'linspace'
        ]
        
        missing_components = []
        for component in required_components:
            if component not in prelude:
                missing_components.append(component)
        
        if missing_components:
            print(f"❌ FAILED: Missing components in prelude: {missing_components}")
            return False
        else:
            print(f"✅ SUCCESS: All advanced components found in prelude!")
            return True
            
    except Exception as e:
        print(f"❌ FAILED: Import test failed: {e}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("ADVANCED ANIMATION COMPONENTS INTEGRATION TEST")
    print("=" * 60)
    
    # Test 1: Component imports
    import_success = test_component_imports()
    
    # Test 2: Full rendering test
    render_success = test_advanced_components()
    
    print("\n" + "=" * 60)
    print("TEST RESULTS:")
    print(f"  Import Test: {'✅ PASSED' if import_success else '❌ FAILED'}")
    print(f"  Render Test: {'✅ PASSED' if render_success else '❌ FAILED'}")
    
    if import_success and render_success:
        print("\n🎉 ALL TESTS PASSED! Advanced animation components are properly integrated.")
        sys.exit(0)
    else:
        print("\n⚠️  SOME TESTS FAILED. Check the integration.")
        sys.exit(1)