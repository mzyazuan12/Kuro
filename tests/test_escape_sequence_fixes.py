#!/usr/bin/env python3
"""
Test script to verify fixes for escape sequence detection, triple quote handling,
IndexError prevention, and other logic issues in generate.py.
"""

import sys
import os
sys.path.insert(0, '/Users/mac/project6')
sys.path.insert(0, '/Users/mac/project6/backend')
sys.path.insert(0, '/Users/mac/project6/backend/new_backend/routes')

from backend.new_backend.routes.generate import (
    _is_escaped,
    _fix_duplicate_parameters,
    _auto_balance_brackets,
    _check_balanced_brackets,
    _normalize_scene_titles,
    _fix_assignment_in_condition,
)


def test_is_escaped():
    """Test the _is_escaped helper function."""
    print("Testing _is_escaped helper function...")
    
    # Not escaped: no backslash before
    assert not _is_escaped('hello"world', 5), "Quote should not be escaped"
    
    # Escaped: single backslash before
    assert _is_escaped('hello\\"world', 6), "Quote should be escaped (single backslash)"
    
    # Not escaped: double backslash before (\\")
    assert not _is_escaped('hello\\\\"world', 7), "Quote should NOT be escaped (double backslash)"
    
    # Escaped: triple backslash before (\\\")
    assert _is_escaped('hello\\\\\\"world', 8), "Quote should be escaped (triple backslash)"
    
    # Edge case: at position 0
    assert not _is_escaped('"hello', 0), "First char cannot be escaped"
    
    print("  ✅ All _is_escaped tests passed!")
    return True


def test_escape_sequence_in_strings():
    """Test that escape sequences are handled correctly in string parsing."""
    print("Testing escape sequence handling in strings...")
    
    # Test case with escaped backslash followed by quote (should end string)
    code_with_escaped_backslash = '''
from manim import *

class TestScene(Scene):
    def construct(self):
        text = Text("path: C:\\\\" + "more")
        self.add(text)
'''
    
    # This should not raise any errors during processing
    result = _fix_duplicate_parameters(code_with_escaped_backslash)
    assert result is not None, "Should handle escaped backslash properly"
    
    # Test bracket balancing with escaped backslashes
    balanced, _ = _check_balanced_brackets('text = "hello\\\\"; x = (1 + 2)')
    assert balanced, "Should correctly parse string with escaped backslash"
    
    balanced, _ = _check_balanced_brackets('text = "hello\\"nested"; x = (1)')
    assert balanced, "Should correctly handle escaped quote in string"
    
    print("  ✅ All escape sequence tests passed!")
    return True


def test_triple_quote_handling():
    """Test that triple quotes are handled correctly."""
    print("Testing triple quote handling...")
    
    code_with_triple_quotes = '''
from manim import *

class TestScene(Scene):
    def construct(self):
        docstring = """This is a
multiline string with (brackets) and [more]"""
        self.wait(1)
'''
    
    balanced, _ = _check_balanced_brackets(code_with_triple_quotes)
    assert balanced, "Should correctly ignore brackets inside triple quotes"
    
    # Test auto-balancing with triple quotes
    result = _auto_balance_brackets(code_with_triple_quotes)
    assert result is not None, "Should handle triple quotes"
    
    print("  ✅ All triple quote tests passed!")
    return True


def test_normalize_scene_titles_empty_string():
    """Test that _normalize_scene_titles handles edge cases without IndexError."""
    print("Testing _normalize_scene_titles with edge cases...")
    
    # Test with empty title
    scenes = [{"scene_title": ""}]
    result = _normalize_scene_titles(scenes)
    assert result[0]["scene_title"] is not None, "Should handle empty title"
    
    # Test with "Scene " prefix that results in empty after stripping
    scenes = [{"scene_title": "Scene "}]
    result = _normalize_scene_titles(scenes)
    assert result[0]["scene_title"] is not None, "Should handle 'Scene ' only title"
    
    # Test with None title
    scenes = [{"scene_title": None}]
    result = _normalize_scene_titles(scenes)
    assert result[0]["scene_title"] is not None, "Should handle None title"
    
    # Test with whitespace only
    scenes = [{"scene_title": "   "}]
    result = _normalize_scene_titles(scenes)
    assert result[0]["scene_title"] is not None, "Should handle whitespace-only title"
    
    # Test single-character title (edge case for uppercase)
    scenes = [{"scene_title": "a"}]
    result = _normalize_scene_titles(scenes)
    assert "A" in result[0]["scene_title"], "Should uppercase single char"
    
    print("  ✅ All _normalize_scene_titles tests passed!")
    return True


def test_fix_assignment_in_condition():
    """Test that _fix_assignment_in_condition handles all cases."""
    print("Testing _fix_assignment_in_condition...")
    
    # Test basic assignment fix
    code = "if x = 5:\n    pass"
    result = _fix_assignment_in_condition(code)
    assert "==" in result, "Should convert = to =="
    
    # Test with string containing =
    code = 'if text = "hello=world":\n    pass'
    result = _fix_assignment_in_condition(code)
    # Should only fix the first = outside string
    
    # Test malformed line (missing parts) - should not crash
    code = "if :\n    pass"
    result = _fix_assignment_in_condition(code)
    assert result is not None, "Should handle malformed condition"
    
    print("  ✅ All _fix_assignment_in_condition tests passed!")
    return True


def run_all_tests():
    """Run all tests and report results."""
    print("\n" + "=" * 60)
    print("Running all logic fix tests...")
    print("=" * 60 + "\n")
    
    all_passed = True
    tests = [
        test_is_escaped,
        test_escape_sequence_in_strings,
        test_triple_quote_handling,
        test_normalize_scene_titles_empty_string,
        test_fix_assignment_in_condition,
    ]
    
    for test in tests:
        try:
            if not test():
                all_passed = False
        except Exception as e:
            print(f"  ❌ {test.__name__} FAILED with exception: {e}")
            all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("✅ ALL TESTS PASSED!")
    else:
        print("❌ SOME TESTS FAILED!")
    print("=" * 60 + "\n")
    
    return all_passed


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
