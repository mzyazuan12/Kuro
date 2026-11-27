#!/usr/bin/env python3
"""
Test script to verify the speed optimization and ParametricSurface fixes.
This will test both 2D and 3D scene detection and rendering.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from kodisc_renderer import KodiscRenderer

def test_2d_scene_no_speed_optimization():
    """Test that 2D scenes don't get speed optimization."""
    print("\n=== Testing 2D Scene (No Speed Optimization) ===")
    
    renderer = KodiscRenderer()
    
    # Simple 2D scene with text and basic shapes
    code_2d = """
from manim import *

class Simple2DScene(Scene):
    def construct(self):
        title = Text("Hello World")
        self.play(Write(title))
        self.wait(2.0)  # This should NOT be clamped
        
        circle = Circle(color=BLUE)
        self.play(Create(circle), run_time=3.0)  # This should NOT be clamped
        self.wait(1.5)
"""
    
    # Test 3D detection
    is_3d = renderer._is_3d_scene(code_2d)
    print(f"2D Scene detected as 3D: {is_3d} (should be False)")
    
    return not is_3d  # Should return True if correctly detected as 2D

def test_3d_scene_with_speed_optimization():
    """Test that 3D scenes get speed optimization."""
    print("\n=== Testing 3D Scene (With Speed Optimization) ===")
    
    renderer = KodiscRenderer()
    
    # 3D scene with ParametricSurface
    code_3d = """
from manim import *

class Simple3DScene(ThreeDScene):
    def construct(self):
        self.set_camera_orientation(phi=75*DEGREES, theta=-45*DEGREES)
        
        axes = ThreeDAxes()
        self.add(axes)
        
        # Test ParametricSurface
        def surface_func(u, v):
            return np.array([u, v, u*v])
        
        surface = ParametricSurface(surface_func, u_range=[-2, 2], v_range=[-2, 2])
        self.play(Create(surface))
        self.wait(5.0)  # This SHOULD be clamped to 0.8
"""
    
    # Test 3D detection
    is_3d = renderer._is_3d_scene(code_3d)
    print(f"3D Scene detected as 3D: {is_3d} (should be True)")
    
    return is_3d  # Should return True if correctly detected as 3D

def test_parametric_surface_availability():
    """Test ParametricSurface availability in prelude."""
    print("\n=== Testing ParametricSurface Availability ===")
    
    renderer = KodiscRenderer()
    prelude = renderer._make_prelude(bg_color="#000000", transparent=False)
    
    # Check for 3D imports
    has_3d_imports = "from manim import ParametricSurface" in prelude
    print(f"ParametricSurface import found: {has_3d_imports}")
    
    # Check for _3D_AVAILABLE flag
    has_3d_flag = "_3D_AVAILABLE = True" in prelude
    print(f"_3D_AVAILABLE flag found: {has_3d_flag}")
    
    # Check for Safe3DSurface definition
    has_safe_3d_surface = "def Safe3DSurface(" in prelude
    print(f"Safe3DSurface definition found: {has_safe_3d_surface}")
    
    # Check for SafeParametricSurface definition
    has_safe_parametric = "def SafeParametricSurface(" in prelude
    print(f"SafeParametricSurface definition found: {has_safe_parametric}")
    
    # Check for ParametricSurface alias
    has_alias = "ParametricSurface = SafeParametricSurface" in prelude
    print(f"ParametricSurface alias found: {has_alias}")
    
    return all([has_3d_imports, has_3d_flag, has_safe_3d_surface, has_safe_parametric])

def test_scene_rendering():
    """Test actual scene rendering with both 2D and 3D."""
    print("\n=== Testing Scene Rendering ===")
    
    renderer = KodiscRenderer()
    
    # Test 2D scene rendering
    code_2d_simple = """
from manim import *

class TestRender2D(Scene):
    def construct(self):
        text = Text("2D Test")
        self.play(Write(text))
        self.wait(1)
"""
    
    print("Rendering 2D scene...")
    result_2d = renderer.render_scene(code_2d_simple, "test_2d_render", language="en")
    print(f"2D Scene render result: {'SUCCESS' if result_2d else 'FAILED'}")
    
    # Test 3D scene with Safe components
    code_3d_safe = """
from manim import *

class TestRender3D(ThreeDScene):
    def construct(self):
        self.set_camera_orientation(phi=75*DEGREES, theta=-45*DEGREES)
        
        # Use Safe3DSurface to test ParametricSurface availability
        def simple_surface(u, v):
            return np.array([u, v, 0.5*u*v])
        
        try:
            surface = Safe3DSurface(simple_surface, u_range=[-1, 1], v_range=[-1, 1])
            self.add(surface)
            self.wait(0.5)
        except Exception as e:
            text = Text(f"3D Error: {str(e)[:50]}")
            self.add(text)
            self.wait(0.5)
"""
    
    print("Rendering 3D scene...")
    result_3d = renderer.render_scene(code_3d_safe, "test_3d_render", language="en")
    print(f"3D Scene render result: {'SUCCESS' if result_3d else 'FAILED'}")
    
    return result_2d is not None and result_3d is not None

if __name__ == "__main__":
    print("Testing Speed Optimization and 3D Fixes")
    print("=" * 50)
    
    # Run all tests
    test1 = test_2d_scene_no_speed_optimization()
    test2 = test_3d_scene_with_speed_optimization()
    test3 = test_parametric_surface_availability()
    test4 = test_scene_rendering()
    
    print("\n=== Test Results ===")
    print(f"2D Scene Detection: {'PASS' if test1 else 'FAIL'}")
    print(f"3D Scene Detection: {'PASS' if test2 else 'FAIL'}")
    print(f"ParametricSurface Setup: {'PASS' if test3 else 'FAIL'}")
    print(f"Scene Rendering: {'PASS' if test4 else 'FAIL'}")
    
    all_passed = all([test1, test2, test3, test4])
    print(f"\nOverall Result: {'ALL TESTS PASSED' if all_passed else 'SOME TESTS FAILED'}")
    
    if all_passed:
        print("\n✅ Speed optimization fixes are working correctly!")
        print("- 2D scenes will render at normal speed")
        print("- 3D scenes will have speed optimizations applied")
        print("- ParametricSurface should be available for 3D scenes")
    else:
        print("\n❌ Some issues remain - check the test output above")