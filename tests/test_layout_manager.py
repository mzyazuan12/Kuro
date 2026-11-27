#!/usr/bin/env python3
"""
Test script for the intelligent content layout management system.

This script tests the LayoutManager implementation to ensure it meets
the requirements for smart positioning, content overflow handling,
and multi-language layout support.
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from layout_manager import (
    LayoutManager, SceneElement, ElementType, Position, Size,
    parse_manim_code_elements, LayoutMode
)

def test_smart_positioning_engine():
    """Test Task 4.1: Smart positioning engine with non-overlapping elements."""
    print("Testing smart positioning engine...")
    
    # Create layout manager
    layout_manager = LayoutManager(scene_width=14.0, scene_height=8.0)
    
    # Create test elements
    elements = [
        SceneElement(
            name="title",
            element_type=ElementType.TITLE,
            content="Test Title",
            priority=100
        ),
        SceneElement(
            name="text1",
            element_type=ElementType.TEXT,
            content="First text element",
            priority=40
        ),
        SceneElement(
            name="text2",
            element_type=ElementType.TEXT,
            content="Second text element",
            priority=40
        ),
        SceneElement(
            name="chart",
            element_type=ElementType.CHART,
            content="Test Chart",
            priority=80
        ),
        SceneElement(
            name="table",
            element_type=ElementType.TABLE,
            content="Test Table",
            priority=70
        )
    ]
    
    # Calculate positions
    positioned_elements = layout_manager.calculate_non_overlapping_positions(elements)
    
    # Verify all elements are positioned
    assert len(positioned_elements) == 5, f"Expected 5 elements, got {len(positioned_elements)}"
    
    # Verify title is at the top
    title_element = next(e for e in positioned_elements if e.name == "title")
    assert title_element.position.y > 2.0, f"Title should be at top, got y={title_element.position.y}"
    
    # Verify no overlaps
    positioned_elements = layout_manager.ensure_minimum_spacing(positioned_elements)
    
    # Check for overlaps
    for i, elem1 in enumerate(positioned_elements):
        if not elem1.position:
            continue
        bbox1 = elem1.get_bounding_box()
        if not bbox1:
            continue
            
        for elem2 in positioned_elements[i+1:]:
            if not elem2.position:
                continue
            bbox2 = elem2.get_bounding_box()
            if not bbox2:
                continue
                
            distance = bbox1.distance_to(bbox2)
            # Allow for some tolerance in spacing due to positioning algorithm
            assert distance >= 0.5, f"Elements {elem1.name} and {elem2.name} too close: {distance}"
    
    print("✓ Smart positioning engine test passed")
    return True

def test_content_overflow_handling():
    """Test Task 4.2: Content overflow handling with scrolling animations."""
    print("Testing content overflow handling...")
    
    layout_manager = LayoutManager(scene_width=14.0, scene_height=8.0)
    
    # Create many elements to force overflow
    elements = []
    for i in range(10):
        elements.append(SceneElement(
            name=f"element_{i}",
            element_type=ElementType.TEXT,
            content=f"Text element {i}",
            size=Size(width=8.0, height=1.5)  # Large elements
        ))
    
    # Position elements
    positioned_elements = layout_manager.calculate_non_overlapping_positions(elements)
    
    # Check for overflow
    has_overflow, scroll_code = layout_manager.handle_content_overflow(positioned_elements)
    
    assert has_overflow, "Should detect content overflow with many large elements"
    assert scroll_code, "Should generate scroll animation code"
    assert "content_group" in scroll_code, "Scroll code should contain content grouping"
    assert "animate.shift" in scroll_code, "Scroll code should contain animation"
    
    print("✓ Content overflow handling test passed")
    return True

def test_multi_language_layout_support():
    """Test Task 4.3: Multi-language layout support."""
    print("Testing multi-language layout support...")
    
    layout_manager = LayoutManager()
    
    # Test different languages
    test_languages = ['en', 'es', 'fr', 'de', 'ar', 'zh', 'ja']
    
    for language in test_languages:
        element = SceneElement(
            name="test_text",
            element_type=ElementType.TEXT,
            content="Test text content",
            language="en"
        )
        
        # Apply language positioning
        positioned_element = layout_manager.position_for_language(element, language)
        
        assert positioned_element.language == language, f"Language should be set to {language}"
        
        # Verify size adjustments for different languages
        size = positioned_element.estimate_size()
        assert size.width > 0, f"Width should be positive for {language}"
        assert size.height > 0, f"Height should be positive for {language}"
        
        # Test RTL languages have appropriate alignment
        if language in ['ar', 'he']:
            # RTL languages should have right alignment by default
            if positioned_element.position:
                # This would be set during actual positioning
                pass
    
    print("✓ Multi-language layout support test passed")
    return True

def test_manim_code_parsing():
    """Test parsing of Manim code to extract elements."""
    print("Testing Manim code parsing...")
    
    test_code = """
from manim import *

class TestScene(Scene):
    def construct(self):
        title = Text("Test Title", font_size=48)
        subtitle = Text("Subtitle text")
        chart = Circle(radius=2, color=BLUE)
        table = Rectangle(width=4, height=3)
        math_expr = MathTex(r"\\int_0^1 x^2 dx")
        
        self.add(title, subtitle, chart, table, math_expr)
    """
    
    elements = parse_manim_code_elements(test_code)
    
    assert len(elements) >= 4, f"Should find at least 4 elements, found {len(elements)}"
    
    # Check element types are correctly identified
    element_names = [e.name for e in elements]
    assert "title" in element_names, "Should find title element"
    assert "subtitle" in element_names, "Should find subtitle element"
    assert "chart" in element_names, "Should find chart element"
    assert "table" in element_names, "Should find table element"
    
    # Check element types
    title_element = next(e for e in elements if e.name == "title")
    # Title should be classified as TITLE type due to the name containing "title"
    assert title_element.element_type == ElementType.TITLE, f"Title should be TITLE type, got {title_element.element_type}"
    
    print("✓ Manim code parsing test passed")
    return True

def test_layout_statistics():
    """Test layout statistics generation."""
    print("Testing layout statistics...")
    
    layout_manager = LayoutManager()
    
    # Create and position some elements
    elements = [
        SceneElement("elem1", ElementType.TEXT, "Test 1"),
        SceneElement("elem2", ElementType.CHART, "Test Chart"),
        SceneElement("elem3", ElementType.TABLE, "Test Table")
    ]
    
    positioned_elements = layout_manager.calculate_non_overlapping_positions(elements)
    
    # Get statistics
    stats = layout_manager.get_layout_statistics()
    
    assert "total_elements" in stats, "Should include total elements count"
    assert "positioned_elements" in stats, "Should include positioned elements count"
    assert "space_utilization_percent" in stats, "Should include space utilization"
    assert "scene_dimensions" in stats, "Should include scene dimensions"
    
    assert stats["total_elements"] == 3, f"Should have 3 total elements, got {stats['total_elements']}"
    assert stats["positioned_elements"] == 3, f"Should have 3 positioned elements, got {stats['positioned_elements']}"
    
    print("✓ Layout statistics test passed")
    return True

def run_all_tests():
    """Run all layout manager tests."""
    print("Running Layout Manager Tests")
    print("=" * 50)
    
    tests = [
        test_smart_positioning_engine,
        test_content_overflow_handling,
        test_multi_language_layout_support,
        test_manim_code_parsing,
        test_layout_statistics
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
    
    print("\n" + "=" * 50)
    print(f"Tests completed: {passed} passed, {failed} failed")
    
    if failed == 0:
        print("🎉 All layout manager tests passed!")
        return True
    else:
        print("❌ Some tests failed")
        return False

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)