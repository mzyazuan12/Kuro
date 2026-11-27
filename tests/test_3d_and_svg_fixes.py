#!/usr/bin/env python3
"""
Test script to verify 3D surfaces and WebSVG fixes are working properly.
"""

import os
import sys
from pathlib import Path

def test_3d_and_svg_functionality():
    """Test that 3D surfaces and WebSVG create actual objects instead of text."""
    
    print("🧪 Testing 3D surfaces and WebSVG functionality...")
    
    # Test 3D surface creation
    test_code = '''
from manim import *

class Test3DAndSVG(ThreeDScene):
    def construct(self):
        # Set up 3D camera for proper 3D rendering
        self.set_camera_orientation(phi=75 * DEGREES, theta=-45 * DEGREES, distance=8)
        
        # Test 3D surface
        surface = Safe3DSurface(
            lambda u, v: [u, v, u*u + v*v],
            u_range=[-2, 2],
            v_range=[-2, 2],
            color=BLUE,
            fill_opacity=0.8
        )
        self.add(surface)
        self.wait(1)
        
        # Test 3D axes
        axes = Safe3DAxes(
            x_range=[-3, 3, 1],
            y_range=[-3, 3, 1],
            z_range=[-3, 3, 1]
        )
        self.add(axes)
        self.wait(1)
        
        # Test 3D objects with 3D positioning
        sphere = SafeSphere(radius=0.5, color=RED)
        cube = SafeCube(side_length=1, color=GREEN)
        cylinder = SafeCylinder(radius=0.3, height=1, color=YELLOW)
        cone = SafeCone(radius=0.3, height=0.8, color=PURPLE)
        
        # Position objects in 3D space
        sphere.move_to([-2, 0, 0])
        cube.move_to([0, 0, 0])
        cylinder.move_to([2, 0, 0])
        cone.move_to([0, 2, 0])
        
        self.add(sphere, cube, cylinder, cone)
        self.wait(1)
        
        # Rotate camera to show 3D perspective
        self.begin_ambient_camera_rotation(rate=0.2)
        self.wait(2)
        self.stop_ambient_camera_rotation()
        
        # Test WebSVG (create a simple SVG file first)
        svg_content = """<?xml version="1.0" encoding="UTF-8"?>
<svg width="100" height="100" xmlns="http://www.w3.org/2000/svg">
  <circle cx="50" cy="50" r="40" fill="blue"/>
  <rect x="10" y="10" width="20" height="20" fill="red"/>
</svg>"""
        
        svg_path = "/tmp/test_svg.svg"
        with open(svg_path, "w") as f:
            f.write(svg_content)
        
        svg_obj = WebSVG(svg_path)
        svg_obj.move_to(UP * 2)
        self.add(svg_obj)
        self.wait(1)
'''
    
    # Write test file
    test_file = Path("/tmp/test_3d_svg.py")
    test_file.write_text(test_code, encoding="utf-8")
    
    print(f"📝 Created test file: {test_file}")
    print("🔍 Test code includes:")
    print("  - Safe3DSurface with parametric function")
    print("  - Safe3DAxes")
    print("  - SafeSphere, SafeCube, SafeCylinder")
    print("  - WebSVG with actual SVG content")
    
    # Test the renderer
    try:
        from backend.kodisc_renderer import KodiscRenderer
        renderer = KodiscRenderer()
        
        print("\n🎬 Testing renderer...")
        result = renderer.render_scene(test_code, "test_3d_svg")
        
        if result:
            print(f"✅ Success! Video created: {result}")
            return True
        else:
            print(f"❌ Failed to render: {renderer.last_error}")
            return False
            
    except Exception as e:
        print(f"❌ Error testing renderer: {e}")
        return False

def test_prelude_generation():
    """Test that the prelude generates proper 3D and SVG functions."""
    
    print("\n🔧 Testing prelude generation...")
    
    try:
        from backend.kodisc_renderer import KodiscRenderer
        renderer = KodiscRenderer()
        
        # Generate prelude
        prelude = renderer._make_prelude(bg_color="#000000", transparent=False, language="en")
        
        # Check for key functions
        required_functions = [
            "def Safe3DSurface(",
            "def Safe3DAxes(",
            "def SafeSphere(",
            "def SafeCube(",
            "def SafeCylinder(",
            "def SafeCone(",
            "def WebSVG(",
            "def SafeWebSVG(",
            "class Surface(",
            "class ThreeDAxes(",
            "class Sphere(",
            "class Cube(",
            "class Cylinder(",
            "class Cone("
        ]
        
        missing_functions = []
        for func in required_functions:
            if func not in prelude:
                missing_functions.append(func)
        
        if missing_functions:
            print(f"❌ Missing functions in prelude: {missing_functions}")
            return False
        else:
            print("✅ All required functions found in prelude")
            return True
            
    except Exception as e:
        print(f"❌ Error testing prelude: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Starting 3D and WebSVG functionality tests...\n")
    
    # Test prelude generation
    prelude_ok = test_prelude_generation()
    
    # Test actual rendering
    render_ok = test_3d_and_svg_functionality()
    
    print(f"\n📊 Test Results:")
    print(f"  Prelude Generation: {'✅ PASS' if prelude_ok else '❌ FAIL'}")
    print(f"  Rendering: {'✅ PASS' if render_ok else '❌ FAIL'}")
    
    if prelude_ok and render_ok:
        print("\n🎉 All tests passed! 3D surfaces and WebSVG should now work properly.")
    else:
        print("\n⚠️  Some tests failed. Check the output above for details.")
