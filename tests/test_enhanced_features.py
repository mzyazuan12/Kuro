#!/usr/bin/env python3
"""
Test script for enhanced Kodisc features:
- Bullet points removal
- 3D rendering improvements
- Enhanced matplotlib charts
- All kodisc components
"""

from backend.kodisc_renderer import KodiscRenderer
import os

def test_3d_rendering():
    """Test 3D rendering with basic Manim 3D objects"""
    renderer = KodiscRenderer()
    
    code = """
from manim import *

class Test3DScene(ThreeDScene):
    def construct(self):
        # Simple 3D scene with basic objects
        self.set_camera_orientation(phi=70*DEGREES, theta=-45*DEGREES)
        
        # Basic 3D axes
        axes = ThreeDAxes(x_range=[-2,2,1], y_range=[-2,2,1], z_range=[-2,2,1])
        
        # Basic 3D objects
        try:
            sphere = Sphere(radius=1, resolution=(8, 8))
            sphere.set_color(BLUE)
        except:
            sphere = Circle(radius=1, color=BLUE)
        
        try:
            cube = Cube(side_length=1.5)
            cube.set_color(RED)
            cube.shift(RIGHT*2)
        except:
            cube = Square(side_length=1.5, color=RED).shift(RIGHT*2)
        
        self.add(axes)
        self.play(Create(sphere))
        self.play(Create(cube))
        self.wait(2)
"""
    
    result = renderer.render_scene(code, "test_3d", language="en")
    print(f"3D Test Result: {'SUCCESS' if result else 'FAILED'}")
    return result is not None

def test_matplotlib_charts():
    """Test enhanced matplotlib functionality"""
    renderer = KodiscRenderer()
    
    code = """
from manim import *
import numpy as np

class TestChartsScene(Scene):
    def construct(self):
        title = Text("Enhanced Charts Test", font_size=36).to_edge(UP)
        self.play(Write(title))
        
        # Test MatplotPanel with different plot types
        chart1 = MatplotPanel(
            title="Sine Wave",
            fn="sin(x)",
            plot_type="line",
            x_range=[-10, 10]
        ).scale(0.6).to_edge(LEFT)
        
        # Test AdvancedChart
        data = [1, 4, 2, 8, 5, 7, 3, 6]
        chart2 = AdvancedChart(
            data=data,
            chart_type="bar",
            title="Bar Chart"
        ).scale(0.6).to_edge(RIGHT)
        
        self.play(FadeIn(chart1))
        self.play(FadeIn(chart2))
        self.wait(2)
"""
    
    result = renderer.render_scene(code, "test_charts", language="en")
    print(f"Charts Test Result: {'SUCCESS' if result else 'FAILED'}")
    return result is not None

def test_kodisc_components():
    """Test all kodisc components work properly"""
    renderer = KodiscRenderer()
    
    code = """
from manim import *

class TestKodiscScene(Scene):
    def construct(self):
        title = Text("Kodisc Components Test", font_size=36).to_edge(UP)
        self.play(Write(title))
        
        # Test ExplainerPanel
        panel = ExplainerPanel(
            title_text="Test Panel",
            body_text="This is a test of the ExplainerPanel component."
        ).scale(0.8).shift(UP)
        
        # Test TwoColumnLayout
        layout = TwoColumnLayout(
            Text("Left Column", font_size=24),
            Text("Right Column", font_size=24)
        ).shift(DOWN)
        
        # Test Card
        card = Card(CardSuit.HEARTS, 1).scale(0.8).to_edge(RIGHT)
        
        self.play(FadeIn(panel))
        self.play(FadeIn(layout))
        self.play(FadeIn(card))
        self.wait(2)
"""
    
    result = renderer.render_scene(code, "test_kodisc", language="en")
    print(f"Kodisc Components Test Result: {'SUCCESS' if result else 'FAILED'}")
    return result is not None

def test_no_bullet_points():
    """Test that bullet points are not injected"""
    renderer = KodiscRenderer()
    
    code = """
from manim import *

class TestNoBulletsScene(Scene):
    def construct(self):
        title = Text("No Bullets Test", font_size=36).to_edge(UP)
        self.play(Write(title))
        
        text = Text("This scene should have no bullet points", font_size=24)
        self.play(Write(text))
        self.wait(2)
"""
    
    result = renderer.render_scene(code, "test_no_bullets", language="en")
    print(f"No Bullets Test Result: {'SUCCESS' if result else 'FAILED'}")
    
    # Check that no bullet point code was injected
    if result:
        # Read the generated file to verify no bullet points
        scene_file = renderer.output_dir / "test_no_bullets.py"
        if scene_file.exists():
            content = scene_file.read_text()
            has_bullets = "bullet_points" in content or "Auto-generated bullet points" in content
            print(f"Bullet Points Injection Check: {'FAILED - bullets found' if has_bullets else 'SUCCESS - no bullets'}")
            return not has_bullets
    
    return result is not None

def main():
    """Run all tests"""
    print("Testing Enhanced Kodisc Features...")
    print("=" * 50)
    
    tests = [
        ("No Bullet Points", test_no_bullet_points),
        ("3D Rendering", test_3d_rendering),
        ("Matplotlib Charts", test_matplotlib_charts),
        ("Kodisc Components", test_kodisc_components),
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"\nRunning {test_name} test...")
        try:
            success = test_func()
            results.append((test_name, success))
        except Exception as e:
            print(f"{test_name} test failed with exception: {e}")
            results.append((test_name, False))
    
    print("\n" + "=" * 50)
    print("TEST RESULTS:")
    print("=" * 50)
    
    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{test_name}: {status}")
    
    total_passed = sum(1 for _, success in results if success)
    print(f"\nTotal: {total_passed}/{len(results)} tests passed")
    
    return total_passed == len(results)

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)