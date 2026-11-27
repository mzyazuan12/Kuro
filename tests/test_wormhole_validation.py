#!/usr/bin/env python3
"""
Test script to verify SafeWormhole implementation and point_from_proportion validation fixes.
This ensures MoveAlongPath animations work without 'no points' errors.
"""

import sys
import os
import numpy as np

# Add backend path
sys.path.insert(0, '/Users/mac/project6/backend')

from kodisc_renderer import KodiscRenderer

def test_wormhole_validation():
    """Test that SafeWormhole prevents point_from_proportion errors."""
    print("Testing SafeWormhole validation and fallback mechanisms...")
    
    # Test code that previously caused 'no points' error
    test_code = """
from manim import *
import numpy as np

class WormholeVisualization(ThreeDScene):
    def construct(self):
        # Title
        title = Text("Wormhole Visualization", font_size=36).to_edge(UP)
        self.play(Write(title))
        
        # Create wormhole using SafeWormhole (should have validation)
        wormhole = SafeWormhole(
            lambda u, v: np.array([
                u * np.cos(v),
                u * np.sin(v),
                0.5 * u
            ]),
            u_range=[-2, 2],
            v_range=[0, 2*PI],
            resolution=(8, 16)
        )
        
        # Set up 3D scene
        self.set_camera_orientation(phi=75*DEGREES, theta=-45*DEGREES)
        
        # Add wormhole to scene
        self.play(Create(wormhole), run_time=1)
        self.wait(1)
        
        # Test point_from_proportion (this previously failed)
        try:
            start_point = wormhole.point_from_proportion(0)
            print(f"Start point: {start_point}")
            
            # Create object to move along path
            object_dot = Dot3D(color=YELLOW).move_to(start_point)
            self.play(FadeIn(object_dot))
            
            # Test MoveAlongPath animation (this previously caused the error)
            self.play(MoveAlongPath(object_dot, wormhole), run_time=3)
            
            print("✅ MoveAlongPath animation completed successfully!")
            
        except Exception as e:
            print(f"❌ Error during MoveAlongPath: {e}")
            return False
            
        self.wait(2)
        return True
"""
    
    # Test the code using KodiscRenderer
    renderer = KodiscRenderer()
    
    try:
        # Render the test scene
        video_path = renderer.render_scene(
            manim_code=test_code,
            scene_name="WormholeVisualization"
        )
        
        if video_path:
            print("✅ Wormhole validation test PASSED!")
            print(f"Video saved to: {video_path}")
            return True
        else:
            print(f"❌ Wormhole validation test FAILED: {renderer.last_error or 'Unknown error'}")
            return False
            
    except Exception as e:
        print(f"❌ Test execution failed: {e}")
        return False

def test_fallback_mechanisms():
    """Test that fallback mechanisms work when surface creation fails."""
    print("\nTesting fallback mechanisms for failed surface creation...")
    
    # Test code with intentionally problematic surface function
    fallback_test_code = """
from manim import *
import numpy as np

class FallbackTest(ThreeDScene):
    def construct(self):
        title = Text("Fallback Test", font_size=36).to_edge(UP)
        self.play(Write(title))
        
        # Try to create a problematic wormhole that might fail
        try:
            # This might fail to generate points
            wormhole = SafeWormhole(
                lambda u, v: np.array([0, 0, 0]),  # Degenerate function
                resolution=(1, 1)  # Minimal resolution
            )
            
            # Test if fallback mechanisms work
            test_point = wormhole.point_from_proportion(0.5)
            print(f"Fallback point: {test_point}")
            
            # Try to use it in animation
            dot = Dot3D(color=RED).move_to(test_point)
            self.play(FadeIn(dot))
            self.play(MoveAlongPath(dot, wormhole), run_time=2)
            
            print("✅ Fallback mechanisms working!")
            
        except Exception as e:
            print(f"❌ Fallback test failed: {e}")
            return False
            
        self.wait(1)
        return True
"""
    
    renderer = KodiscRenderer()
    
    try:
        video_path = renderer.render_scene(
            manim_code=fallback_test_code,
            scene_name="FallbackTest"
        )
        
        if video_path:
            print("✅ Fallback mechanisms test PASSED!")
            return True
        else:
            print(f"❌ Fallback mechanisms test FAILED: {renderer.last_error or 'Unknown error'}")
            return False
            
    except Exception as e:
        print(f"❌ Fallback test execution failed: {e}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("WORMHOLE VALIDATION AND FALLBACK TESTING")
    print("=" * 60)
    
    # Run tests
    test1_passed = test_wormhole_validation()
    test2_passed = test_fallback_mechanisms()
    
    print("\n" + "=" * 60)
    print("TEST RESULTS SUMMARY")
    print("=" * 60)
    print(f"Wormhole Validation Test: {'✅ PASSED' if test1_passed else '❌ FAILED'}")
    print(f"Fallback Mechanisms Test: {'✅ PASSED' if test2_passed else '❌ FAILED'}")
    
    if test1_passed and test2_passed:
        print("\n🎉 ALL TESTS PASSED! SafeWormhole implementation is working correctly.")
        print("The 'Cannot call Mobject.point_from_proportion for a Mobject with no points' error should be resolved.")
    else:
        print("\n⚠️  Some tests failed. Please check the implementation.")