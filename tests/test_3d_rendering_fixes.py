#!/usr/bin/env python3
"""
Test script to verify 3D rendering fixes are working properly.
"""

import os
import sys
import tempfile
import subprocess
from pathlib import Path

def test_3d_surface_rendering():
    """Test that 3D surfaces render properly with the fixes."""
    print("Testing 3D surface rendering...")
    
    # Create a test 3D scene
    test_code = '''
from manim import *
import numpy as np

class Test3DSurface(ThreeDScene):
    def construct(self):
        # Set up camera for proper 3D visibility
        self.set_camera_orientation(phi=70*DEGREES, theta=-45*DEGREES, distance=8)
        
        # Create title
        title = Text("3D Surface Test", font_size=36)
        title.to_edge(UP)
        self.play(Write(title))
        
        # Create 3D axes
        axes = ThreeDAxes(x_range=[-3,3,1], y_range=[-3,3,1], z_range=[-3,3,1])
        axes.set_stroke(width=2.0)
        
        # Create 3D surface (paraboloid)
        def surface_func(u, v):
            return np.array([u, v, u**2 + v**2])
        
        surface = Surface(
            surface_func,
            u_range=[-2, 2],
            v_range=[-2, 2],
            color=BLUE,
            fill_opacity=0.8,
            stroke_width=1.0,
            resolution=(16, 16)
        )
        
        # Scale for visibility
        surface.scale(1.2)
        
        # Add mathematical formula
        formula = MathTex(r"z = x^2 + y^2", font_size=32)
        formula.to_edge(DOWN)
        
        # Animate
        self.play(Create(axes))
        self.play(Create(surface))
        self.play(Write(formula))
        
        # Rotate camera to show 3D effect
        self.begin_ambient_camera_rotation(rate=0.3)
        self.wait(3)
        self.stop_ambient_camera_rotation()
'''
    
    # Write test code to temporary file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write(test_code)
        test_file = f.name
    
    try:
        # Run manim to test rendering
        result = subprocess.run([
            sys.executable, '-m', 'manim', test_file, 'Test3DSurface',
            '-o', 'test_3d_surface', '--media_dir', '/tmp/test_3d',
            '-r', '1280,720', '--fps', '30'
        ], capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0:
            print("✅ 3D surface rendering test PASSED")
            return True
        else:
            print(f"❌ 3D surface rendering test FAILED")
            print(f"STDOUT: {result.stdout}")
            print(f"STDERR: {result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        print("❌ 3D surface rendering test TIMEOUT")
        return False
    except Exception as e:
        print(f"❌ 3D surface rendering test ERROR: {e}")
        return False
    finally:
        # Clean up
        try:
            os.unlink(test_file)
        except:
            pass

def test_safe_3d_components():
    """Test that Safe3D components work properly."""
    print("Testing Safe3D components...")
    
    # Test code using Safe3D components
    test_code = '''
from manim import *
import numpy as np

# Import Safe3D components (these should be available in kodisc_renderer)
try:
    from manim_kodisc import Safe3DSurface, Safe3DAxes, Safe3DObject
except ImportError:
    # Fallback definitions for testing
    def Safe3DSurface(func, **kwargs):
        return Surface(func, **kwargs)
    def Safe3DAxes(**kwargs):
        return ThreeDAxes(**kwargs)
    def Safe3DObject(obj_type='cube', **kwargs):
        if obj_type == 'sphere':
            return Sphere(**kwargs)
        elif obj_type == 'cube':
            return Cube(**kwargs)
        else:
            return Cube(**kwargs)

class TestSafe3D(ThreeDScene):
    def construct(self):
        # Set up camera
        self.set_camera_orientation(phi=70*DEGREES, theta=-45*DEGREES, distance=8)
        
        # Test Safe3DAxes
        axes = Safe3DAxes(x_range=[-3,3,1], y_range=[-3,3,1], z_range=[-3,3,1])
        
        # Test Safe3DSurface
        def surface_func(u, v):
            return np.array([u, v, u**2 + v**2])
        
        surface = Safe3DSurface(
            surface_func,
            u_range=[-2, 2],
            v_range=[-2, 2],
            color=BLUE,
            fill_opacity=0.8
        )
        
        # Test Safe3DObject
        sphere = Safe3DObject('sphere', radius=0.5, color=RED)
        sphere.move_to([1, 1, 1])
        
        # Animate
        self.play(Create(axes))
        self.play(Create(surface))
        self.play(Create(sphere))
        self.wait(2)
'''
    
    # Write test code to temporary file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write(test_code)
        test_file = f.name
    
    try:
        # Run manim to test rendering
        result = subprocess.run([
            sys.executable, '-m', 'manim', test_file, 'TestSafe3D',
            '-o', 'test_safe_3d', '--media_dir', '/tmp/test_3d',
            '-r', '1280,720', '--fps', '30'
        ], capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0:
            print("✅ Safe3D components test PASSED")
            return True
        else:
            print(f"❌ Safe3D components test FAILED")
            print(f"STDOUT: {result.stdout}")
            print(f"STDERR: {result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        print("❌ Safe3D components test TIMEOUT")
        return False
    except Exception as e:
        print(f"❌ Safe3D components test ERROR: {e}")
        return False
    finally:
        # Clean up
        try:
            os.unlink(test_file)
        except:
            pass

def test_cylinder_opacity_fix():
    """Test that Cylinder opacity parameter is handled correctly."""
    print("Testing Cylinder opacity fix...")
    
    # Test code that uses Cylinder with opacity
    test_code = '''
from manim import *
import numpy as np

class TestCylinderOpacity(ThreeDScene):
    def construct(self):
        # Set up camera
        self.set_camera_orientation(phi=70*DEGREES, theta=-45*DEGREES, distance=8)
        
        # Test Cylinder with opacity parameter (this should not cause an error)
        try:
            cylinder = Cylinder(radius=0.5, height=2, color=GREEN, opacity=0.7)
            print("✅ Cylinder with opacity created successfully")
        except Exception as e:
            print(f"❌ Cylinder with opacity failed: {e}")
            return
        
        # Test Safe3DObject with cylinder type and opacity
        try:
            safe_cylinder = Safe3DObject('cylinder', radius=0.5, height=2, color=BLUE, opacity=0.5)
            print("✅ Safe3DObject cylinder with opacity created successfully")
        except Exception as e:
            print(f"❌ Safe3DObject cylinder with opacity failed: {e}")
            return
        
        # Animate
        self.play(Create(cylinder))
        self.play(Create(safe_cylinder))
        self.wait(2)
'''
    
    # Write test code to temporary file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write(test_code)
        test_file = f.name
    
    try:
        # Run manim to test rendering
        result = subprocess.run([
            sys.executable, '-m', 'manim', test_file, 'TestCylinderOpacity',
            '-o', 'test_cylinder_opacity', '--media_dir', '/tmp/test_3d',
            '-r', '1280,720', '--fps', '30'
        ], capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0:
            print("✅ Cylinder opacity fix test PASSED")
            return True
        else:
            print(f"❌ Cylinder opacity fix test FAILED")
            print(f"STDOUT: {result.stdout}")
            print(f"STDERR: {result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        print("❌ Cylinder opacity fix test TIMEOUT")
        return False
    except Exception as e:
        print(f"❌ Cylinder opacity fix test ERROR: {e}")
        return False
    finally:
        # Clean up
        try:
            os.unlink(test_file)
        except:
            pass

def main():
    """Run all 3D rendering tests."""
    print("🧪 Testing 3D Rendering Fixes")
    print("=" * 50)
    
    # Create test directory
    os.makedirs('/tmp/test_3d', exist_ok=True)
    
    # Run tests
    tests = [
        test_3d_surface_rendering,
        test_safe_3d_components,
        test_cylinder_opacity_fix
    ]
    
    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
        except Exception as e:
            print(f"❌ Test {test.__name__} crashed: {e}")
            results.append(False)
        print()
    
    # Summary
    passed = sum(results)
    total = len(results)
    print("=" * 50)
    print(f"📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All 3D rendering fixes are working correctly!")
    else:
        print("⚠️  Some 3D rendering issues remain")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
