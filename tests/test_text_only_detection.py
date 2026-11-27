#!/usr/bin/env python3
"""
Test script for text-only scene detection and 2D/3D optimization.
This script tests the KodiscRenderer's ability to detect text-only scenes
and optimize them by using 2D Scene instead of ThreeDScene.
"""

import sys
import os
sys.path.append('/Users/mac/project6/backend')

from kodisc_renderer import KodiscRenderer
import logging

# Set up logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

def test_text_only_detection():
    """Test the text-only detection functionality."""
    renderer = KodiscRenderer(output_dir="/tmp/test_output")
    
    # Test cases: (description, code, expected_is_text_only)
    test_cases = [
        (
            "Pure text scene",
            '''
from manim import *

class TextScene(Scene):
    def construct(self):
        title = Text("Hello World")
        subtitle = Text("This is a subtitle")
        self.play(Write(title))
        self.play(Write(subtitle))
        self.wait(1)
''',
            True
        ),
        (
            "Text with MathTex",
            '''
from manim import *

class MathScene(Scene):
    def construct(self):
        title = Text("Mathematical Formula")
        formula = MathTex(r"E = mc^2")
        self.play(Write(title))
        self.play(Write(formula))
        self.wait(1)
''',
            True
        ),
        (
            "3D Scene with Sphere",
            '''
from manim import *

class ThreeDScene(ThreeDScene):
    def construct(self):
        sphere = Sphere(radius=1)
        self.add(sphere)
        self.move_camera(phi=75*DEGREES, theta=30*DEGREES)
        self.wait(1)
''',
            False
        ),
        (
            "Scene with 3D transformations",
            '''
from manim import *

class RotationScene(Scene):
    def construct(self):
        cube = Cube()
        self.play(Rotate(cube, angle=PI/2, axis=UP))
        self.wait(1)
''',
            False
        ),
        (
            "Mixed text and 2D graphics",
            '''
from manim import *

class MixedScene(Scene):
    def construct(self):
        title = Text("2D Graphics")
        circle = Circle(radius=1)
        square = Square(side_length=2)
        self.play(Write(title))
        self.play(Create(circle), Create(square))
        self.wait(1)
''',
            True
        ),
        (
            "Scene with ParametricSurface",
            '''
from manim import *

class SurfaceScene(ThreeDScene):
    def construct(self):
        surface = ParametricSurface(
            lambda u, v: np.array([u, v, u**2 + v**2]),
            u_range=[-2, 2],
            v_range=[-2, 2]
        )
        self.add(surface)
        self.wait(1)
''',
            False
        )
    ]
    
    print("\n=== Testing Text-Only Detection ===")
    
    for description, code, expected in test_cases:
        print(f"\nTesting: {description}")
        result = renderer._is_text_only_scene(code)
        status = "✓ PASS" if result == expected else "✗ FAIL"
        print(f"Expected: {expected}, Got: {result} - {status}")
        
        if result != expected:
            print(f"Code snippet:\n{code[:200]}...")
    
    print("\n=== Testing 2D Conversion ===")
    
    # Test 2D conversion
    threed_code = '''
from manim import *

class TestScene(ThreeDScene):
    def construct(self):
        title = Text("3D Scene Title")
        self.add(title)
        self.move_camera(phi=75*DEGREES)
        self.wait(1)
'''
    
    converted = renderer._convert_to_2d_scene(threed_code)
    print("Original ThreeDScene code:")
    print(threed_code)
    print("\nConverted to 2D Scene:")
    print(converted)
    
    # Check if conversion worked
    if "class TestScene(Scene):" in converted and "ThreeDScene" not in converted:
        print("✓ PASS - Successfully converted ThreeDScene to Scene")
    else:
        print("✗ FAIL - Conversion did not work properly")

def test_performance_optimization():
    """Test that 3D performance optimizations are applied."""
    print("\n=== Testing 3D Performance Optimization ===")
    
    # Check if environment variables are set for 3D optimization
    expected_vars = {
        'KODISC_3D_QUALITY': 'low',
        'KODISC_SURFACE_RES': '8',
        'KODISC_SPEED': '1.8'
    }
    
    for var, expected_value in expected_vars.items():
        actual_value = os.environ.get(var)
        if actual_value == expected_value:
            print(f"✓ PASS - {var} = {actual_value}")
        else:
            print(f"✗ INFO - {var} = {actual_value} (expected: {expected_value})")

def test_scene_rendering():
    """Test actual scene rendering with text-only detection."""
    print("\n=== Testing Scene Rendering ===")
    
    renderer = KodiscRenderer(output_dir="/tmp/test_output")
    
    # Test text-only scene
    text_scene = '''
from manim import *

class SimpleTextScene(Scene):
    def construct(self):
        title = Text("Test Scene", font_size=48)
        subtitle = Text("This should render as 2D", font_size=24)
        title.to_edge(UP)
        subtitle.next_to(title, DOWN, buff=0.5)
        
        self.play(Write(title), run_time=0.5)
        self.play(Write(subtitle), run_time=0.5)
        self.wait(0.5)
'''
    
    try:
        print("Rendering text-only scene...")
        path = renderer.render_scene(text_scene, "test_text_scene", language="en")
        if path and os.path.exists(path):
            print(f"✓ PASS - Text scene rendered successfully: {path}")
        else:
            print("✗ FAIL - Text scene rendering failed")
    except Exception as e:
        print(f"✗ FAIL - Text scene rendering error: {e}")

if __name__ == "__main__":
    print("Starting Text-Only Detection and Optimization Tests")
    print("=" * 60)
    
    try:
        test_text_only_detection()
        test_performance_optimization()
        test_scene_rendering()
        
        print("\n" + "=" * 60)
        print("Test suite completed!")
        
    except Exception as e:
        print(f"\nTest suite failed with error: {e}")
        import traceback
        traceback.print_exc()