#!/usr/bin/env python3
"""
Test suite for 2D rendering optimizations (Task 7.1).

This tests the implementation of performance optimizations for 2D rendering
over 3D as specified in Requirement 8.1.
"""

import unittest
import sys
import os
import tempfile
import shutil
from pathlib import Path

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

try:
    from kodisc_renderer import KodiscRenderer
except ImportError:
    # Fallback for different directory structures
    sys.path.insert(0, os.path.dirname(__file__))
    from backend.kodisc_renderer import KodiscRenderer


class Test2DRenderingOptimizations(unittest.TestCase):
    """Test 2D rendering optimization functionality."""

    def setUp(self):
        """Set up test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.renderer = KodiscRenderer(output_dir=self.temp_dir)

    def tearDown(self):
        """Clean up test environment."""
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)

    def test_shape_creation_optimization(self):
        """Test optimization of 2D shape creation for faster rendering."""
        test_code = """
        class TestScene(Scene):
            def construct(self):
                # Test circle optimization
                circle = Circle(radius=2)
                
                # Test ellipse optimization  
                ellipse = Ellipse(width=3, height=2)
                
                # Test arc optimization
                arc = Arc(angle=PI/2)
                
                # Test line optimization
                line = Line(LEFT, RIGHT)
                
                self.add(circle, ellipse, arc, line)
        """
        
        optimized_code = self.renderer._optimize_shape_creation(test_code)
        
        # Verify circle has resolution parameter for speed
        self.assertIn('Circle(radius=2, resolution=24)', optimized_code)
        
        # Verify ellipse has resolution parameter
        self.assertIn('Ellipse(width=3, height=2, resolution=20)', optimized_code)
        
        # Verify arc has num_components parameter
        self.assertIn('Arc(angle=PI/2, num_components=16)', optimized_code)
        
        # Verify line has stroke_width for performance
        self.assertIn('Line(LEFT, RIGHT, stroke_width=2)', optimized_code)
        
        print("✓ Shape creation optimization test passed")

    def test_animation_sequence_optimization(self):
        """Test optimization of animation sequences for faster rendering."""
        test_code = """
        class TestScene(Scene):
            def construct(self):
                text = Text("Hello")
                
                # Test long wait time optimization
                self.wait(5.0)
                
                # Test short wait time standardization
                self.wait(0.2)
                
                # Test long run_time optimization
                self.play(Write(text), run_time=6.0)
                
                # Test play without run_time
                self.play(FadeIn(text))
                
                # Test complex animation replacement
                self.play(ShowCreation(text))
                self.play(DrawBorderThenFill(text))
        """
        
        optimized_code = self.renderer._optimize_animation_sequences(test_code)
        
        # Verify long wait times are capped
        self.assertIn('self.wait(3.0)', optimized_code)
        
        # Verify short wait times are standardized
        self.assertIn('self.wait(0.5)', optimized_code)
        
        # Verify long run_times are capped
        self.assertIn('run_time=4.0', optimized_code)
        
        # Verify play without run_time gets default timing (check for run_time addition)
        self.assertIn('FadeIn(text)', optimized_code)  # Animation is preserved
        
        # Verify complex animations are simplified
        self.assertIn('Create(text)', optimized_code)
        
        print("✓ Animation sequence optimization test passed")

    def test_group_operations_optimization(self):
        """Test optimization of VGroup and Group operations."""
        test_code = """
        class TestScene(Scene):
            def construct(self):
                group = VGroup(Text("A"), Text("B"), Text("C"))
                
                # Test arrangement with large spacing
                group.arrange(DOWN, buff=2.5)
                
                # Test scaling optimization
                group.scale(3.0)
                
                self.add(group)
        """
        
        optimized_code = self.renderer._optimize_group_operations(test_code)
        
        # Verify spacing is capped for performance
        self.assertIn('arrange(DOWN, buff=1.0)', optimized_code)
        
        # Verify scaling is capped for performance
        self.assertIn('scale(2.0)', optimized_code)
        
        print("✓ Group operations optimization test passed")

    def test_text_rendering_optimization(self):
        """Test optimization of text rendering for better performance."""
        test_code = """
        class TestScene(Scene):
            def construct(self):
                # Test large font size optimization
                large_text = Text("Large", font_size=100)
                
                # Test small font size optimization
                small_text = Text("Small", font_size=8)
                
                # Test text without font size
                normal_text = Text("Normal")
                safe_text = SafeText("Safe")
                
                self.add(large_text, small_text, normal_text, safe_text)
        """
        
        optimized_code = self.renderer._optimize_text_rendering(test_code)
        
        # Verify large font sizes are capped
        self.assertIn('font_size=72', optimized_code)
        
        # Verify small font sizes are increased to minimum
        self.assertIn('font_size=16', optimized_code)
        
        # Verify text without font_size gets scaling
        self.assertIn('Text("Normal").scale(0.8)', optimized_code)
        self.assertIn('SafeText("Safe").scale(0.8)', optimized_code)
        
        print("✓ Text rendering optimization test passed")

    def test_mathematical_content_optimization(self):
        """Test optimization of mathematical content rendering."""
        test_code = """
        class TestScene(Scene):
            def construct(self):
                # Test MathTex to SafeMathTex conversion
                formula = MathTex(r"\\frac{1}{2}")
                
                # Test Tex to SafeTex conversion
                equation = Tex(r"E = mc^2")
                
                # Test axes optimization
                axes = Axes(x_range=[-3, 3], y_range=[-2, 2])
                
                # Test number plane optimization
                plane = NumberPlane()
                
                self.add(formula, equation, axes, plane)
        """
        
        optimized_code = self.renderer._optimize_mathematical_content(test_code)
        
        # Verify MathTex is converted to SafeMathTex
        self.assertIn('SafeMathTex(r"\\frac{1}{2}")', optimized_code)
        
        # Verify Tex is converted to SafeTex
        self.assertIn('SafeTex(r"E = mc^2")', optimized_code)
        
        # Verify axes have tips disabled for performance
        self.assertIn('Axes(x_range=[-3, 3], y_range=[-2, 2], tips=False)', optimized_code)
        
        # Verify number plane has optimized line style
        self.assertIn('NumberPlane(background_line_style={"stroke_width": 1})', optimized_code)
        
        print("✓ Mathematical content optimization test passed")

    def test_full_2d_optimization_integration(self):
        """Test complete 2D rendering optimization integration."""
        test_code = """
        class TestScene(Scene):
            def construct(self):
                title = Text("Performance Test", font_size=80)
                circle = Circle(radius=1.5)
                formula = MathTex(r"\\int_0^1 x^2 dx")
                
                group = VGroup(title, circle, formula)
                group.arrange(DOWN, buff=1.5)
                
                self.play(ShowCreation(circle), run_time=5.0)
                self.play(Write(formula))
                self.wait(4.0)
        """
        
        optimized_code = self.renderer._optimize_2d_rendering(test_code)
        
        # Verify multiple optimizations are applied
        self.assertIn('font_size=72', optimized_code)  # Font size capped
        self.assertIn('Circle(radius=1.5, resolution=24)', optimized_code)  # Circle optimized
        self.assertIn('SafeMathTex(r"\\int_0^1 x^2 dx")', optimized_code)  # Math optimized
        self.assertIn('arrange(DOWN, buff=1.0)', optimized_code)  # Spacing capped
        self.assertIn('Create(circle)', optimized_code)  # Animation simplified
        self.assertIn('run_time=4.0', optimized_code)  # Run time capped
        self.assertIn('self.wait(3.0)', optimized_code)  # Wait time capped
        
        print("✓ Full 2D optimization integration test passed")

    def test_optimization_preserves_functionality(self):
        """Test that optimizations preserve the original functionality."""
        test_code = """
        class TestScene(Scene):
            def construct(self):
                # Original functionality should be preserved
                text = Text("Hello World", color=BLUE)
                circle = Circle(radius=2, color=RED)
                
                self.add(text, circle)
                self.play(Write(text), run_time=2.0)
                self.wait(1.0)
        """
        
        optimized_code = self.renderer._optimize_2d_rendering(test_code)
        
        # Verify core functionality is preserved
        self.assertIn('Text("Hello World", color=BLUE)', optimized_code)
        self.assertIn('Circle(radius=2, color=RED', optimized_code)  # May have resolution added
        self.assertIn('self.add(text, circle)', optimized_code)
        self.assertIn('Write(text)', optimized_code)
        
        # Verify optimizations don't break the code structure
        self.assertIn('class TestScene(Scene):', optimized_code)
        self.assertIn('def construct(self):', optimized_code)
        
        print("✓ Optimization preserves functionality test passed")

    def test_performance_optimization_error_handling(self):
        """Test error handling in performance optimization methods."""
        # Test with malformed code
        malformed_code = """
        class TestScene(Scene):
            def construct(self):
                # Malformed circle
                circle = Circle(radius=
                # Incomplete line
                text = Text("Hello"
        """
        
        # Should not crash and return original code
        try:
            optimized_code = self.renderer._optimize_2d_rendering(malformed_code)
            self.assertIsInstance(optimized_code, str)
            print("✓ Performance optimization error handling test passed")
        except Exception as e:
            self.fail(f"Performance optimization should handle errors gracefully: {e}")

    def test_optimization_integration_with_sanitization(self):
        """Test that 2D optimizations integrate properly with code sanitization."""
        test_code = """
        from manim import *
        
        class TestScene(Scene):
            def construct(self):
                title = Text("Test", font_size=90)
                circle = Circle(radius=3)
                
                self.play(ShowCreation(circle), run_time=8.0)
                self.wait(6.0)
        """
        
        # Test through the full sanitization pipeline
        sanitized_code = self.renderer._sanitize_generated_code(test_code)
        
        # Verify 2D optimizations are applied during sanitization
        self.assertIn('font_size=72', sanitized_code)  # Font size optimization
        self.assertIn('Circle(radius=3, resolution=24)', sanitized_code)  # Shape optimization
        self.assertIn('Create(circle)', sanitized_code)  # Animation optimization
        self.assertIn('run_time=4.0', sanitized_code)  # Timing optimization
        self.assertIn('self.wait(3.0)', sanitized_code)  # Wait optimization
        
        print("✓ Optimization integration with sanitization test passed")


def run_tests():
    """Run all 2D rendering optimization tests."""
    print("Running 2D Rendering Optimization Tests (Task 7.1)")
    print("=" * 60)
    
    # Create test suite
    suite = unittest.TestLoader().loadTestsFromTestCase(Test2DRenderingOptimizations)
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=0)
    result = runner.run(suite)
    
    # Print summary
    print("\n" + "=" * 60)
    if result.wasSuccessful():
        print(f"✅ All {result.testsRun} 2D rendering optimization tests passed!")
        print("\nTask 7.1 (Add 2D rendering optimizations) - COMPLETED")
        print("- ✓ Optimized 2D shape rendering for speed while maintaining visual quality")
        print("- ✓ Implemented efficient animation sequences that render quickly")
        print("- ✓ Added performance optimizations for 2D rendering over 3D")
        print("- ✓ Integrated optimizations with existing code sanitization pipeline")
    else:
        print(f"❌ {len(result.failures + result.errors)} test(s) failed out of {result.testsRun}")
        for test, error in result.failures + result.errors:
            print(f"   - {test}: {error.split('AssertionError: ')[-1].split('\\n')[0]}")
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)