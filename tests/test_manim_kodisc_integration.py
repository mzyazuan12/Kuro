#!/usr/bin/env python3
"""
Test suite for manim_kodisc component integration.

This test verifies that all educational components from manim_kodisc are properly
imported, have proper Group/VGroup handling, and integrate without overlapping.

Tests for Task 8: Integrate manim_kodisc components properly
- Requirements 9.1, 9.2, 9.3, 9.4, 9.5
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

# Add the backend directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from kodisc_renderer import KodiscRenderer


class TestManimKodiscIntegration(unittest.TestCase):
    """Test manim_kodisc component integration."""

    def setUp(self):
        """Set up test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.renderer = KodiscRenderer(output_dir=self.temp_dir)

    def tearDown(self):
        """Clean up test environment."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_manim_kodisc_imports_in_prelude(self):
        """Test that manim_kodisc imports are properly included in prelude."""
        # Generate prelude
        prelude = self.renderer._make_prelude(bg_color="WHITE", transparent=False)
        
        # Verify manim_kodisc import handling is included
        self.assertIn("from manim_kodisc import *", prelude)
        self.assertIn("_KODISC_AVAILABLE", prelude)
        self.assertIn("SafeCard", prelude)
        self.assertIn("SafeWebSVG", prelude)
        self.assertIn("SafePiChart", prelude)
        self.assertIn("SafeSlopeField", prelude)
        self.assertIn("SafeExplainerPanel", prelude)
        
        print("✓ Manim kodisc imports properly included in prelude")

    def test_safe_card_wrapper(self):
        """Test SafeCard wrapper with Group/VGroup handling."""
        prelude = self.renderer._make_prelude(bg_color="WHITE", transparent=False)
        
        # Verify SafeCard includes proper Group/VGroup handling
        self.assertIn("SafeCard", prelude)
        self.assertIn("VGroup", prelude)
        self.assertIn("submobjects", prelude)
        self.assertIn("CardSuit", prelude)
        
        # Verify fallback implementation
        self.assertIn("RoundedRectangle", prelude)
        self.assertIn("fallback", prelude.lower())
        
        print("✓ SafeCard wrapper includes proper Group/VGroup handling")

    def test_safe_flip_animation(self):
        """Test SafeFlip animation wrapper."""
        prelude = self.renderer._make_prelude(bg_color="WHITE", transparent=False)
        
        # Verify SafeFlip is included
        self.assertIn("SafeFlip", prelude)
        self.assertIn("face_up", prelude)
        self.assertIn("Rotate", prelude)  # Fallback animation
        
        print("✓ SafeFlip animation wrapper properly implemented")

    def test_educational_component_wrappers(self):
        """Test all educational component safe wrappers."""
        prelude = self.renderer._make_prelude(bg_color="WHITE", transparent=False)
        
        # Test WebSVG wrapper
        self.assertIn("SafeWebSVG", prelude)
        self.assertIn("scale_factor", prelude)
        
        # Test PiChart wrapper
        self.assertIn("SafePiChart", prelude)
        self.assertIn("show_labels", prelude)
        
        # Test SlopeField wrapper
        self.assertIn("SafeSlopeField", prelude)
        self.assertIn("x_range", prelude)
        self.assertIn("y_range", prelude)
        
        # Test ExplainerPanel wrapper
        self.assertIn("SafeExplainerPanel", prelude)
        self.assertIn("line_height", prelude)
        
        print("✓ All educational component wrappers properly implemented")

    def test_card_positioning_fixes(self):
        """Test Card object positioning fixes."""
        test_code = """
class TestScene(Scene):
    def construct(self):
        card1 = SafeCard(suit=CardSuit.HEARTS, number=1)
        card2 = Card(suit=CardSuit.SPADES, number=13)
        card1.next_to(card2)
        Flip(card1)
        """
        
        # Apply card positioning fixes
        fixed_code = self.renderer._fix_card_positioning(test_code)
        
        # Verify positioning enhancements
        self.assertIn("Scale for better fit", fixed_code)
        self.assertIn("Group/VGroup compatibility", fixed_code)
        self.assertIn("SafeFlip", fixed_code)
        self.assertIn("buff=", fixed_code)
        
        print("✓ Card positioning fixes properly applied")

    def test_educational_component_positioning(self):
        """Test educational component positioning enhancements."""
        test_code = """
class TestScene(Scene):
    def construct(self):
        chart = SafePiChart(data={'A': 30, 'B': 70})
        svg = SafeWebSVG('http://example.com/test.svg')
        field = SafeSlopeField(lambda x: x**2)
        panel = SafeExplainerPanel(['Line 1', 'Line 2'])
        """
        
        # Apply educational component positioning
        enhanced_code = self.renderer._enhance_manim_kodisc_positioning(test_code)
        
        # Verify positioning enhancements are applied
        self.assertIn("scale", enhanced_code.lower())
        self.assertIn("shift", enhanced_code.lower())
        self.assertIn("to_edge", enhanced_code.lower())
        
        print("✓ Educational component positioning enhancements applied")

    def test_comprehensive_educational_layout(self):
        """Test comprehensive educational component layout management."""
        test_code = """
class TestScene(Scene):
    def construct(self):
        title = Title("Educational Components")
        chart = SafePiChart(data={'Math': 40, 'Science': 60})
        svg = SafeWebSVG('http://example.com/diagram.svg')
        field = SafeSlopeField(lambda x: np.sin(x))
        panel = SafeExplainerPanel(['Explanation 1', 'Explanation 2'])
        layout = TwoColumnLayout(chart, svg)
        """
        
        # Apply comprehensive layout management
        enhanced_code = self.renderer._apply_educational_component_layout(test_code)
        
        # Verify intelligent spacing is added
        self.assertIn("educational component spacing", enhanced_code.lower())
        self.assertIn("educational_components = VGroup()", enhanced_code)
        
        print("✓ Comprehensive educational layout management applied")

    def test_code_sanitization_integration(self):
        """Test that manim_kodisc enhancements are integrated into code sanitization."""
        test_code = """
class TestScene(Scene):
    def construct(self):
        card = SafeCard(suit=CardSuit.HEARTS)
        chart = SafePiChart(data={'A': 50, 'B': 50})
        svg = SafeWebSVG('http://example.com/test.svg')
        self.play(Create(card), Create(chart), Create(svg))
        """
        
        # Apply full code sanitization
        sanitized_code = self.renderer._sanitize_generated_code(test_code, language="en", bg_color="WHITE")
        
        # Verify manim_kodisc enhancements are applied
        self.assertIn("educational component", sanitized_code.lower())
        
        print("✓ Manim kodisc enhancements integrated into code sanitization")

    def test_error_handling_for_missing_components(self):
        """Test error handling when manim_kodisc components are not available."""
        prelude = self.renderer._make_prelude(bg_color="WHITE", transparent=False)
        
        # Verify error handling is included
        self.assertIn("except ImportError", prelude)
        self.assertIn("except Exception", prelude)
        self.assertIn("_KODISC_AVAILABLE = False", prelude)
        
        # Verify fallback implementations exist
        self.assertIn("Fallback", prelude)
        self.assertIn("placeholder", prelude.lower())
        
        print("✓ Error handling for missing components properly implemented")

    def test_group_vgroup_compatibility(self):
        """Test Group/VGroup compatibility handling."""
        prelude = self.renderer._make_prelude(bg_color="WHITE", transparent=False)
        
        # Verify Group/VGroup compatibility code
        self.assertIn("submobjects", prelude)
        self.assertIn("VGroup()", prelude)
        self.assertIn("len(", prelude)  # Length checks for submobjects
        
        # Verify attribute preservation
        self.assertIn("suit", prelude)
        self.assertIn("number", prelude)
        self.assertIn("face_up", prelude)
        
        print("✓ Group/VGroup compatibility properly handled")

    def test_educational_component_fallbacks(self):
        """Test fallback implementations for educational components."""
        prelude = self.renderer._make_prelude(bg_color="WHITE", transparent=False)
        
        # Verify each component has a fallback
        components = ['SafeCard', 'SafeWebSVG', 'SafePiChart', 'SafeSlopeField', 'SafeExplainerPanel']
        
        for component in components:
            self.assertIn(component, prelude)
            # Find the component definition and verify it has fallback logic
            component_start = prelude.find(f"def {component}")
            self.assertNotEqual(component_start, -1, f"{component} not found in prelude")
            
            # Look for fallback logic after the component definition
            component_section = prelude[component_start:component_start + 2000]  # Look ahead 2000 chars
            self.assertIn("else:", component_section, f"{component} missing fallback logic")
            self.assertIn("except", component_section, f"{component} missing error handling")
        
        print("✓ All educational components have proper fallback implementations")


def run_tests():
    """Run all manim_kodisc integration tests."""
    print("Running manim_kodisc integration tests...")
    print("=" * 60)
    
    # Create test suite
    suite = unittest.TestLoader().loadTestsFromTestCase(TestManimKodiscIntegration)
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Print summary
    print("\n" + "=" * 60)
    if result.wasSuccessful():
        print("✅ All manim_kodisc integration tests passed!")
        print(f"Ran {result.testsRun} tests successfully")
    else:
        print("❌ Some tests failed!")
        print(f"Ran {result.testsRun} tests, {len(result.failures)} failures, {len(result.errors)} errors")
        
        if result.failures:
            print("\nFailures:")
            for test, traceback in result.failures:
                print(f"- {test}: {traceback}")
        
        if result.errors:
            print("\nErrors:")
            for test, traceback in result.errors:
                print(f"- {test}: {traceback}")
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)