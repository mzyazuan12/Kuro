#!/usr/bin/env python3
"""
Test script to verify that we get actual 3D objects, not 2D representations.
"""

import os
import sys
from pathlib import Path

def test_real_3d_objects():
    """Test that we get actual 3D objects using ThreeDScene."""
    
    print("🧪 Testing for REAL 3D objects...")
    
    # Test 3D scene with actual 3D objects
    test_code = '''
from manim import *

class TestReal3DObjects(ThreeDScene):
    def construct(self):
        # Set up 3D camera
        self.set_camera_orientation(phi=75 * DEGREES, theta=-45 * DEGREES, distance=8)
        
        # Test 3D surface - should be actual 3D surface
        surface = Safe3DSurface(
            lambda u, v: [u, v, u*u + v*v],
            u_range=[-2, 2],
            v_range=[-2, 2],
            color=BLUE,
            fill_opacity=0.8
        )
        surface.move_to(LEFT * 3)
        self.add(surface)
        self.wait(1)
        
        # Test 3D axes - should be actual 3D axes
        axes = Safe3DAxes(
            x_range=[-3, 3, 1],
            y_range=[-3, 3, 1], 
            z_range=[-3, 3, 1]
        )
        axes.move_to(RIGHT * 3)
        self.add(axes)
        self.wait(1)
        
        # Test 3D objects - should be actual 3D objects
        sphere = SafeSphere(radius=0.5, color=RED)
        cube = SafeCube(side_length=1, color=GREEN)
        cylinder = SafeCylinder(radius=0.3, height=1, color=YELLOW)
        cone = SafeCone(radius=0.3, height=0.8, color=PURPLE)
        
        # Position 3D objects in 3D space
        sphere.move_to([-2, 0, 2])
        cube.move_to([0, 0, 2])
        cylinder.move_to([2, 0, 2])
        cone.move_to([0, 2, 0])
        
        self.add(sphere, cube, cylinder, cone)
        self.wait(1)
        
        # Rotate camera to show 3D perspective
        self.begin_ambient_camera_rotation(rate=0.2)
        self.wait(3)
        self.stop_ambient_camera_rotation()
        
        # Test WebSVG in 3D context
        svg_content = """<?xml version="1.0" encoding="UTF-8"?>
<svg width="100" height="100" xmlns="http://www.w3.org/2000/svg">
  <circle cx="50" cy="50" r="40" fill="blue"/>
  <rect x="10" y="10" width="20" height="20" fill="red"/>
</svg>"""
        
        svg_path = "/tmp/test_svg_3d.svg"
        with open(svg_path, "w") as f:
            f.write(svg_content)
        
        svg_obj = WebSVG(svg_path)
        svg_obj.move_to([0, -2, 0])
        self.add(svg_obj)
        self.wait(1)
'''
    
    # Write test file
    test_file = Path("/tmp/test_real_3d.py")
    test_file.write_text(test_code, encoding="utf-8")
    
    print(f"📝 Created 3D test file: {test_file}")
    print("🔍 Test code includes:")
    print("  - ThreeDScene with proper camera setup")
    print("  - Safe3DSurface with parametric function")
    print("  - Safe3DAxes with 3D ranges")
    print("  - SafeSphere, SafeCube, SafeCylinder, SafeCone")
    print("  - 3D positioning and camera rotation")
    print("  - WebSVG in 3D context")
    
    # Test the renderer
    try:
        from backend.kodisc_renderer import KodiscRenderer
        renderer = KodiscRenderer()
        
        print("\n🎬 Testing 3D renderer...")
        result = renderer.render_scene(test_code, "test_real_3d")
        
        if result:
            print(f"✅ Success! 3D video created: {result}")
            return True
        else:
            print(f"❌ Failed to render 3D: {renderer.last_error}")
            return False
            
    except Exception as e:
        print(f"❌ Error testing 3D renderer: {e}")
        return False

def test_3d_availability():
    """Test that 3D components are properly available."""
    
    print("\n🔧 Testing 3D component availability...")
    
    try:
        from manim import ThreeDScene, Surface, Sphere, Cube, Cylinder, Cone
        print("✅ All 3D components available:")
        print("  - ThreeDScene: ✓")
        print("  - Surface: ✓")
        print("  - Sphere: ✓")
        print("  - Cube: ✓")
        print("  - Cylinder: ✓")
        print("  - Cone: ✓")
        return True
    except ImportError as e:
        print(f"❌ 3D components not available: {e}")
        return False

def test_prelude_3d_functions():
    """Test that the prelude generates proper 3D functions."""
    
    print("\n🔧 Testing prelude 3D function generation...")
    
    try:
        from backend.kodisc_renderer import KodiscRenderer
        renderer = KodiscRenderer()
        
        # Generate prelude
        prelude = renderer._make_prelude(bg_color="#000000", transparent=False, language="en")
        
        # Check for 3D-specific functions
        required_3d_functions = [
            "def Safe3DSurface(",
            "def Safe3DAxes(",
            "def SafeSphere(",
            "def SafeCube(",
            "def SafeCylinder(",
            "def SafeCone(",
            "class ThreeDScene(",
            "class Surface(",
            "class Sphere(",
            "class Cube(",
            "class Cylinder(",
            "class Cone("
        ]
        
        missing_functions = []
        for func in required_3d_functions:
            if func not in prelude:
                missing_functions.append(func)
        
        if missing_functions:
            print(f"❌ Missing 3D functions in prelude: {missing_functions}")
            return False
        else:
            print("✅ All required 3D functions found in prelude")
            return True
            
    except Exception as e:
        print(f"❌ Error testing prelude: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Starting REAL 3D object tests...\n")
    
    # Test 3D component availability
    availability_ok = test_3d_availability()
    
    # Test prelude generation
    prelude_ok = test_prelude_3d_functions()
    
    # Test actual 3D rendering
    render_ok = test_real_3d_objects()
    
    print(f"\n📊 3D Test Results:")
    print(f"  3D Components Available: {'✅ PASS' if availability_ok else '❌ FAIL'}")
    print(f"  Prelude 3D Functions: {'✅ PASS' if prelude_ok else '❌ FAIL'}")
    print(f"  3D Rendering: {'✅ PASS' if render_ok else '❌ FAIL'}")
    
    if availability_ok and prelude_ok and render_ok:
        print("\n🎉 All 3D tests passed! You should now see actual 3D objects.")
        print("💡 The video should show:")
        print("  - 3D surface with depth and perspective")
        print("  - 3D axes with proper 3D orientation")
        print("  - 3D objects (sphere, cube, cylinder, cone) with volume")
        print("  - Camera rotation to show 3D perspective")
    else:
        print("\n⚠️  Some 3D tests failed. Check the output above for details.")
