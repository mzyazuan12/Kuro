#!/usr/bin/env python3
"""
Test script to verify that the duplicate parameter fix is working correctly.
"""

import sys
import os
sys.path.insert(0, '/Users/mac/project6')
sys.path.insert(0, '/Users/mac/project6/backend')
sys.path.insert(0, '/Users/mac/project6/backend/new_backend/routes')

# Import the functions we need to test
try:
    from backend.new_backend.routes.generate import _fix_duplicate_parameters, _validate_scene_code_basic
except ImportError:
    print("Error: Could not import functions from generate.py")
    sys.exit(1)

def test_duplicate_parameter_fix():
    """Test that duplicate parameters are properly fixed and validation passes."""
    
    # Test case 1: Simple duplicate parameter
    test_code_1 = """
from manim import *

class TestScene(Scene):
    def construct(self):
        text = Text("Hello", font_size=24, font_size=36)
        self.add(text)
        self.wait(1)
"""
    
    print("Test 1: Simple duplicate parameter")
    print("Original code:")
    print(test_code_1)
    
    fixed_code_1 = _fix_duplicate_parameters(test_code_1)
    print("\nFixed code:")
    print(fixed_code_1)
    
    is_valid_1, errors_1 = _validate_scene_code_basic(fixed_code_1)
    print(f"\nValidation result: {is_valid_1}")
    print(f"Errors: {errors_1}")
    
    # Test case 2: Complex duplicate parameter with nested calls
    test_code_2 = """
from manim import *

class TestScene(Scene):
    def construct(self):
        rect = Rectangle(width=2, height=1, width=3)
        self.add(rect)
        self.wait(1)
"""
    
    print("\n" + "="*50)
    print("Test 2: Complex duplicate parameter")
    print("Original code:")
    print(test_code_2)
    
    fixed_code_2 = _fix_duplicate_parameters(test_code_2)
    print("\nFixed code:")
    print(fixed_code_2)
    
    is_valid_2, errors_2 = _validate_scene_code_basic(fixed_code_2)
    print(f"\nValidation result: {is_valid_2}")
    print(f"Errors: {errors_2}")
    
    # Test case 3: No duplicate parameters (should pass through unchanged)
    test_code_3 = """
from manim import *

class TestScene(Scene):
    def construct(self):
        text = Text("Hello", font_size=24)
        self.add(text)
        self.wait(1)
"""
    
    print("\n" + "="*50)
    print("Test 3: No duplicate parameters")
    print("Original code:")
    print(test_code_3)
    
    fixed_code_3 = _fix_duplicate_parameters(test_code_3)
    print("\nFixed code:")
    print(fixed_code_3)
    
    is_valid_3, errors_3 = _validate_scene_code_basic(fixed_code_3)
    print(f"\nValidation result: {is_valid_3}")
    print(f"Errors: {errors_3}")
    
    # Summary
    print("\n" + "="*50)
    print("SUMMARY:")
    print(f"Test 1 (simple duplicate): Valid={is_valid_1}, Errors={len(errors_1)}")
    print(f"Test 2 (complex duplicate): Valid={is_valid_2}, Errors={len(errors_2)}")
    print(f"Test 3 (no duplicates): Valid={is_valid_3}, Errors={len(errors_3)}")
    
    # Check if duplicate parameter errors are gone
    all_errors = errors_1 + errors_2 + errors_3
    duplicate_errors = [e for e in all_errors if "duplicate parameter" in e.lower()]
    
    if duplicate_errors:
        print(f"\n❌ FAILED: Still getting duplicate parameter errors: {duplicate_errors}")
        return False
    else:
        print(f"\n✅ SUCCESS: No duplicate parameter errors detected!")
        return True

if __name__ == "__main__":
    success = test_duplicate_parameter_fix()
    sys.exit(0 if success else 1)