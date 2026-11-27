#!/usr/bin/env python3
"""
Comprehensive test for all manim_kodisc components to verify they are properly defined.
Tests both 2D and 3D components.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from kodisc_renderer import KodiscRenderer

def test_2d_components():
    """Test all 2D educational components."""
    print("Testing 2D Components...")
    
    renderer = KodiscRenderer()
    
    # Test code with all 2D components
    test_code = '''from manim import *
from manim_kodisc import Card, CardSuit, PiChart, SlopeField, WebSVG, ForceDiagram
from manim_kodisc import QuickTable, ProgramContainer, TitleBlock, ContentColumn, BalancedColumns
from manim_kodisc.edu_components import ExplainerPanel, BulletedPanel, HUDText, StepBadge

class Test2DComponents(Scene):
    def construct(self):
        # Test TitleBlock
        title = TitleBlock("2D Component Test", subtitle="Verifying all components")
        self.add(title)
        
        # Test ContentColumn
        column = ContentColumn(
            SafeText("Item 1", font_size=28),
            SafeText("Item 2", font_size=28),
            SafeText("Item 3", font_size=28)
        )
        column.to_edge(LEFT)
        self.add(column)
        
        # Test QuickTable
        table = QuickTable(
            headers=["A", "B", "C"],
            rows=[["1", "2", "3"], ["4", "5", "6"]]
        )
        table.scale(0.5).to_corner(UR)
        self.add(table)
        
        # Test Card
        card = Card(CardSuit.HEARTS, "A")
        card.scale(0.4).to_corner(DR)
        self.add(card)
        
        # Test PiChart
        pie = PiChart(
            labels=["A", "B", "C"],
            values=[30, 50, 20]
        )
        pie.scale(0.3).to_edge(DOWN)
        self.add(pie)
        
        # Test HUDText
        hud = HUDText("HUD Overlay Text")
        self.add(hud)
        
        self.wait(0.5)
'''
    
    result = renderer.render_scene(test_code, "test_2d_components")
    if result:
        print("✅ 2D Components test PASSED")
        return True
    else:
        print("❌ 2D Components test FAILED")
        print(f"Error: {renderer.last_error}")
        return False


def test_3d_components():
    """Test all 3D components."""
    print("\nTesting 3D Components...")
    
    renderer = KodiscRenderer()
    
    # Test code with all 3D components
    test_code = '''from manim import *
import numpy as np
from manim_kodisc import Safe3DAxes, Safe3DObject, Safe3DSurface, SafeParametricSurface
from manim_kodisc import SafeSphere, SafeCube, SafeCylinder, SafeCone

class Test3DComponents(ThreeDScene):
    def construct(self):
        # Test Safe3DAxes
        axes = Safe3DAxes(
            x_range=[-3, 3, 1],
            y_range=[-3, 3, 1],
            z_range=[-3, 3, 1]
        )
        
        # Test SafeParametricSurface
        surface = SafeParametricSurface(
            lambda u, v: np.array([u, v, u**2 + v**2]),
            u_range=[-2, 2],
            v_range=[-2, 2],
            resolution=(8, 8)
        )
        surface.set_fill(BLUE, opacity=0.7)
        
        # Test SafeSphere
        sphere = SafeSphere(radius=0.5, resolution=(8, 8))
        sphere.shift(LEFT * 2)
        
        # Test SafeCube
        cube = SafeCube(side_length=0.8)
        cube.shift(RIGHT * 2)
        
        # Set camera orientation
        self.set_camera_orientation(phi=70*DEGREES, theta=-45*DEGREES)
        
        # Add objects
        self.add(axes)
        self.add(surface)
        self.add(sphere)
        self.add(cube)
        
        self.wait(0.5)
'''
    
    result = renderer.render_scene(test_code, "test_3d_components")
    if result:
        print("✅ 3D Components test PASSED")
        return True
    else:
        print("❌ 3D Components test FAILED")
        print(f"Error: {renderer.last_error}")
        return False


def test_mixed_components():
    """Test mixing 2D HUD elements with 3D objects."""
    print("\nTesting Mixed 2D/3D Components...")
    
    renderer = KodiscRenderer()
    
    # Test code with mixed components
    test_code = '''from manim import *
import numpy as np
from manim_kodisc import Safe3DAxes, SafeParametricSurface, TitleBlock, ContentColumn

class TestMixedComponents(ThreeDScene):
    def construct(self):
        # 2D HUD elements (should stay fixed)
        title = TitleBlock("3D Visualization", subtitle="With 2D overlay")
        
        info = ContentColumn(
            SafeText("X-axis: red", font_size=24),
            SafeText("Y-axis: green", font_size=24),
            SafeText("Z-axis: blue", font_size=24)
        )
        info.to_corner(UL).shift(DOWN * 1.5)
        
        # 3D objects
        axes = Safe3DAxes(
            x_range=[-2, 2, 1],
            y_range=[-2, 2, 1],
            z_range=[-2, 2, 1]
        )
        
        surface = SafeParametricSurface(
            lambda u, v: np.array([u, v, np.sin(u) * np.cos(v)]),
            u_range=[-2, 2],
            v_range=[-2, 2],
            resolution=(6, 6)
        )
        surface.set_fill(GREEN, opacity=0.6)
        
        # Set camera
        self.set_camera_orientation(phi=75*DEGREES, theta=-45*DEGREES)
        
        # Add all elements
        self.add(title)
        self.add(info)
        self.add(axes)
        self.add(surface)
        
        self.wait(0.5)
'''
    
    result = renderer.render_scene(test_code, "test_mixed_components")
    if result:
        print("✅ Mixed Components test PASSED")
        return True
    else:
        print("❌ Mixed Components test FAILED")
        print(f"Error: {renderer.last_error}")
        return False


def test_component_imports():
    """Test that all components can be imported correctly."""
    print("\nTesting Component Imports...")
    
    renderer = KodiscRenderer()
    
    # Test code that imports all components
    test_code = '''from manim import *
# Test all possible imports
from manim_kodisc import Card, CardSuit, PiChart, SlopeField, WebSVG, ForceDiagram
from manim_kodisc import Safe3DAxes, Safe3DObject, Safe3DSurface, SafeParametricSurface
from manim_kodisc import SafeSphere, SafeCube, SafeCylinder, SafeCone
from manim_kodisc import QuickTable, ProgramContainer, TitleBlock, ContentColumn, BalancedColumns
from manim_kodisc.edu_components import ExplainerPanel, BulletedPanel, HUDText, StepBadge, TwoColumnLayout

class TestImports(Scene):
    def construct(self):
        # Just verify imports work
        text = SafeText("All imports successful!", font_size=36)
        self.add(text)
        self.wait(0.2)
'''
    
    result = renderer.render_scene(test_code, "test_imports")
    if result:
        print("✅ Component Imports test PASSED")
        return True
    else:
        print("❌ Component Imports test FAILED")
        print(f"Error: {renderer.last_error}")
        return False


def main():
    """Run all tests."""
    print("=" * 60)
    print("MANIM_KODISC COMPONENTS COMPREHENSIVE TEST")
    print("=" * 60)
    
    results = []
    
    # Run all tests
    results.append(("Component Imports", test_component_imports()))
    results.append(("2D Components", test_2d_components()))
    results.append(("3D Components", test_3d_components()))
    results.append(("Mixed 2D/3D", test_mixed_components()))
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {name}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests PASSED! All components are working correctly.")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) FAILED. Please review the errors above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())

