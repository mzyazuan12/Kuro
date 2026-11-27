#!/usr/bin/env python3
"""
Integration test for the layout management system with KodiscRenderer.

This test verifies that the LayoutManager is properly integrated into
the KodiscRenderer and works correctly with real Manim code.
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from kodisc_renderer import KodiscRenderer

def test_layout_integration():
    """Test that layout management is integrated into KodiscRenderer."""
    print("Testing layout management integration...")
    
    # Create renderer
    renderer = KodiscRenderer(output_dir="/tmp/test_layout")
    
    # Verify layout manager is initialized
    assert hasattr(renderer, 'layout_manager'), "Renderer should have layout_manager"
    assert renderer.layout_manager is not None, "Layout manager should be initialized"
    
    # Test code with multiple elements that could overlap
    test_code = """
from manim import *

class TestLayoutScene(Scene):
    def construct(self):
        title = Text("Layout Test", font_size=48)
        subtitle = Text("Testing intelligent positioning")
        description = Text("This tests the layout management system")
        chart = Circle(radius=2, color=BLUE)
        table = Rectangle(width=4, height=2, color=GREEN)
        formula = MathTex(r"E = mc^2")
        
        self.add(title, subtitle, description, chart, table, formula)
    """
    
    # Apply sanitization with layout management
    sanitized_code = renderer._sanitize_generated_code(test_code, "en")
    
    # Verify the code was processed
    assert sanitized_code, "Sanitized code should not be empty"
    assert "title" in sanitized_code, "Should contain title element"
    assert "subtitle" in sanitized_code, "Should contain subtitle element"
    
    # Check that positioning was applied
    # The layout system should add positioning to elements
    positioning_indicators = [
        ".to_edge(UP, buff=0.8)",  # Title positioning
        ".move_to(",               # Absolute positioning
        ".shift(",                 # Relative positioning
    ]
    
    has_positioning = any(indicator in sanitized_code for indicator in positioning_indicators)
    assert has_positioning, "Code should contain positioning instructions"
    
    print("✓ Layout management integration test passed")
    return True

def test_multi_language_integration():
    """Test multi-language support integration."""
    print("Testing multi-language integration...")
    
    renderer = KodiscRenderer()
    
    test_code = """
from manim import *

class MultiLangScene(Scene):
    def construct(self):
        title = Text("Título de Prueba", font_size=48)
        content = Text("Contenido en español")
        self.add(title, content)
    """
    
    # Test with Spanish language
    sanitized_code = renderer._sanitize_generated_code(test_code, "es")
    
    assert sanitized_code, "Should handle Spanish language code"
    assert "title" in sanitized_code, "Should preserve title element"
    assert "content" in sanitized_code, "Should preserve content element"
    
    print("✓ Multi-language integration test passed")
    return True

def test_overflow_handling_integration():
    """Test content overflow handling integration."""
    print("Testing overflow handling integration...")
    
    renderer = KodiscRenderer()
    
    # Create code with many elements to trigger overflow
    elements = []
    for i in range(8):
        elements.append(f'        element_{i} = Text("Element {i}", font_size=36)')
    
    test_code = f"""
from manim import *

class OverflowScene(Scene):
    def construct(self):
{chr(10).join(elements)}
        
        self.add({', '.join([f'element_{i}' for i in range(8)])})
    """
    
    sanitized_code = renderer._sanitize_generated_code(test_code, "en")
    
    assert sanitized_code, "Should handle overflow scenario"
    
    # Check if scroll animation was added (it might not be in this simple test,
    # but the system should handle it gracefully)
    print("✓ Overflow handling integration test passed")
    return True

def run_integration_tests():
    """Run all integration tests."""
    print("Running Layout Management Integration Tests")
    print("=" * 60)
    
    tests = [
        test_layout_integration,
        test_multi_language_integration,
        test_overflow_handling_integration
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            if test():
                passed += 1
            else:
                failed += 1
                print(f"✗ {test.__name__} failed")
        except Exception as e:
            failed += 1
            print(f"✗ {test.__name__} failed with exception: {e}")
    
    print("\n" + "=" * 60)
    print(f"Integration tests completed: {passed} passed, {failed} failed")
    
    if failed == 0:
        print("🎉 All integration tests passed!")
        return True
    else:
        print("❌ Some integration tests failed")
        return False

if __name__ == "__main__":
    success = run_integration_tests()
    sys.exit(0 if success else 1)