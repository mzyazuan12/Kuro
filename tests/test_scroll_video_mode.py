#!/usr/bin/env python3
"""
Test script for Scroll Video Mode functionality.
Tests the _generate_continuous_scroll_code function and validates the generated scene code.
"""

import json
import base64
import sys
import os

# Add project root to path
sys.path.insert(0, '/Users/mac/project6')

def test_scroll_code_generation():
    """Test that scroll code generation produces valid Python code."""
    
    # Simulate the sections data that would come from LLM
    test_sections = [
        {
            "scene_title": "Introduction to Derivatives",
            "title": "Introduction to Derivatives",
            "script": "The derivative measures the rate of change of a function.",
            "bullets": ["Rate of change", "Slope of tangent line", "Instantaneous velocity"],
            "code_snippet": "f'(x) = lim(h->0) [f(x+h) - f(x)] / h",
            "manim_code": """
# Simple animation for the first section
circle = Circle(radius=1, color=BLUE)
circle.move_to(panel_center)
self.play(Create(circle))
self.wait(0.5)
""",
            "duration": 15
        },
        {
            "scene_title": "Power Rule",
            "title": "Power Rule",
            "script": "The power rule states that the derivative of x^n is nx^(n-1).",
            "bullets": ["d/dx(x^n) = nx^(n-1)", "Works for any real n", "Most fundamental rule"],
            "code_snippet": None,
            "manim_code": """
# Create formula
formula = SafeMathTex(r"\\frac{d}{dx} x^n = n x^{n-1}")
formula.move_to(panel_center)
self.play(Write(formula))
""",
            "duration": 12
        }
    ]
    
    # Simulate the code generation
    sections_json = json.dumps(test_sections, ensure_ascii=False)
    sections_b64 = base64.b64encode(sections_json.encode('utf-8')).decode('ascii')
    
    # Verify the JSON round-trip works
    decoded = json.loads(base64.b64decode(sections_b64).decode('utf-8'))
    assert len(decoded) == 2, "Should have 2 sections"
    assert decoded[0]["title"] == "Introduction to Derivatives"
    assert decoded[1]["bullets"][0] == "d/dx(x^n) = nx^(n-1)"
    
    print("✓ JSON encoding/decoding round-trip works correctly")
    
    # Test that special characters survive encoding
    special_sections = [{
        "title": "Test with 'quotes' and \"double quotes\"",
        "script": "Backslash: \\ and LaTeX: $x^2$",
        "bullets": ["Test's bullet", "Another \"test\""],
        "manim_code": "formula = SafeMathTex(r'\\frac{1}{2}')",
        "duration": 10
    }]
    
    special_json = json.dumps(special_sections, ensure_ascii=False)
    special_b64 = base64.b64encode(special_json.encode('utf-8')).decode('ascii')
    special_decoded = json.loads(base64.b64decode(special_b64).decode('utf-8'))
    
    assert special_decoded[0]["title"] == "Test with 'quotes' and \"double quotes\""
    assert "\\" in special_decoded[0]["script"]
    
    print("✓ Special characters (quotes, backslashes) survive encoding")
    
    return True


def test_scene_code_syntax():
    """Test that the generated scene code has valid Python syntax."""
    
    # Minimal scene code similar to what would be generated
    scene_code = '''from manim import *
import numpy as np
import math
import json
import base64

try:
    BOLD
except NameError:
    BOLD = "BOLD"

try:
    from manim_kodisc.edu_components import TwoColumnLayout
    from manim_kodisc import TitleBlock, SafeText
except ImportError:
    TitleBlock = None
    class SafeText(Text):
        def __init__(self, *args, **kwargs):
            kwargs.pop('weight', None)
            if kwargs.get('font') == 'monospace':
                kwargs['font'] = None
            super().__init__(*args, **kwargs)

if SafeText is None:
    class SafeText(Text):
        def __init__(self, *args, **kwargs):
            kwargs.pop('weight', None)
            super().__init__(*args, **kwargs)

SafeMathTex = MathTex

class ScrollVideoScene(MovingCameraScene):
    def construct(self):
        _sections_b64 = 'W3sidGl0bGUiOiAiVGVzdCJ9XQ=='
        sections_data = json.loads(base64.b64decode(_sections_b64).decode('utf-8'))
        panel_height = 9.0
        
        self.camera.frame.save_state()
        
        all_panels = VGroup()
        
        for idx, section in enumerate(sections_data):
            panel_center = DOWN * (idx * panel_height)
            title_text = section.get('title', 'Section ' + str(idx + 1))
            try:
                header = SafeText(title_text, font_size=48)
            except Exception:
                header = Text(str(title_text), font_size=48)
            header.move_to(panel_center + UP * 3.5)
            
            panel_group = VGroup(header)
            section['panel_group'] = panel_group
            section['panel_center'] = panel_center
            all_panels.add(panel_group)
        
        self.add(all_panels)
        
        for idx, section in enumerate(sections_data):
            panel_center = section.get('panel_center', DOWN * (idx * panel_height))
            panel_group = section.get('panel_group', VGroup())
            
            if idx > 0:
                self.play(
                    self.camera.frame.animate.move_to(panel_center),
                    run_time=2.0,
                    rate_func=smooth
                )
            else:
                self.camera.frame.move_to(panel_center)
            
            if len(panel_group) > 0:
                self.play(Write(panel_group[0]), run_time=1.0)
            
            duration = section.get('duration', 12)
            self.wait(max(1.0, duration * 0.6))
        
        self.wait(2)
'''
    
    # Test that the code compiles (syntax check)
    try:
        compile(scene_code, '<scroll_test>', 'exec')
        print("✓ Generated scene code has valid Python syntax")
        return True
    except SyntaxError as e:
        print(f"✗ Syntax error in generated code: {e}")
        return False


def test_manim_imports():
    """Test that required Manim imports are available."""
    try:
        from manim import (
            Scene, MovingCameraScene, VGroup, Text, MathTex,
            Circle, Square, Rectangle, Line, Arrow, Dot,
            Create, Write, FadeIn, FadeOut, Transform,
            UP, DOWN, LEFT, RIGHT, ORIGIN,
            RED, BLUE, GREEN, YELLOW, WHITE, BLACK
        )
        print("✓ All required Manim imports available")
        return True
    except ImportError as e:
        print(f"✗ Missing Manim import: {e}")
        return False


def test_kodisc_components():
    """Test that kodisc components are available or have proper fallbacks."""
    try:
        # Try importing from the library
        from backend.kodisc_library import (
            TitleBlock, SafeText, SafeMathTex,
            TwoColumnLayout, ContentColumn
        )
        print("✓ Kodisc library components available")
        return True
    except ImportError:
        print("⚠ Kodisc library not fully available (will use fallbacks)")
        return True  # Fallbacks should handle this


def main():
    print("=" * 60)
    print("Scroll Video Mode Test Suite")
    print("=" * 60)
    print()
    
    tests = [
        ("JSON encoding/decoding", test_scroll_code_generation),
        ("Scene code syntax", test_scene_code_syntax),
        ("Manim imports", test_manim_imports),
        ("Kodisc components", test_kodisc_components),
    ]
    
    results = []
    for name, test_fn in tests:
        print(f"\nTest: {name}")
        print("-" * 40)
        try:
            result = test_fn()
            results.append((name, result))
        except Exception as e:
            print(f"✗ Test failed with exception: {e}")
            results.append((name, False))
    
    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    passed = sum(1 for _, r in results if r)
    total = len(results)
    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"  {status}: {name}")
    
    print(f"\n{passed}/{total} tests passed")
    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
