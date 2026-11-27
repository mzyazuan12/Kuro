#!/usr/bin/env python3
"""
Test script to verify that Surface constructor parameters are not incorrectly placed in class definitions.
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend', 'new_backend', 'routes'))

from generate import _fix_duplicate_parameters

def test_class_definition_fix():
    """Test that Surface constructor parameters are removed from class definitions."""
    
    # Test case 1: Class with Surface parameters incorrectly placed
    problematic_code = """
from manim import *

class WormholeSurface(ThreeDScene, resolution=(8, 8), fill_opacity=0.6):
    def construct(self):
        surface = Surface(lambda u, v: np.array([
            u * np.cos(v),
            u * np.sin(v),
            u
        ]))
        self.add(surface)
        self.wait(2.8)
"""
    
    # Expected result: Surface parameters removed from class definition
    expected_code = """
from manim import *

class WormholeSurface(ThreeDScene):
    def construct(self):
        surface = Surface(lambda u, v: np.array([
            u * np.cos(v),
            u * np.sin(v),
            u
        ]))
        self.add(surface)
        self.wait(2.8)
"""
    
    # Apply the fix
    fixed_code = _fix_duplicate_parameters(problematic_code)
    
    print("Original problematic code:")
    print(problematic_code)
    print("\n" + "="*50 + "\n")
    
    print("Fixed code:")
    print(fixed_code)
    print("\n" + "="*50 + "\n")
    
    # Check if the fix worked
    if "class WormholeSurface(ThreeDScene):" in fixed_code:
        print("✅ SUCCESS: Surface parameters removed from class definition")
        return True
    else:
        print("❌ FAILED: Surface parameters still present in class definition")
        return False

def test_multiple_surface_params():
    """Test class definition with multiple Surface parameters."""
    
    problematic_code = """
class TestScene(Scene, resolution=(16, 16), fill_opacity=0.8, stroke_width=2):
    def construct(self):
        pass
"""
    
    fixed_code = _fix_duplicate_parameters(problematic_code)
    
    print("Multiple parameters test:")
    print("Original:", problematic_code.strip())
    print("Fixed:", fixed_code.strip())
    
    if "class TestScene(Scene):" in fixed_code:
        print("✅ SUCCESS: Multiple Surface parameters removed from class definition")
        return True
    else:
        print("❌ FAILED: Multiple Surface parameters still present")
        return False

def test_valid_surface_instantiation():
    """Test that valid Surface instantiation is not affected."""
    
    valid_code = """
class ValidScene(ThreeDScene):
    def construct(self):
        surface = Surface(
            lambda u, v: np.array([u, v, u*v]),
            resolution=(8, 8),
            fill_opacity=0.6
        )
        self.add(surface)
"""
    
    fixed_code = _fix_duplicate_parameters(valid_code)
    
    print("Valid Surface instantiation test:")
    print("Original:", valid_code.strip())
    print("Fixed:", fixed_code.strip())
    
    # Should preserve valid Surface instantiation
    if "Surface(" in fixed_code and "resolution=(8, 8)" in fixed_code:
        print("✅ SUCCESS: Valid Surface instantiation preserved")
        return True
    else:
        print("❌ FAILED: Valid Surface instantiation was modified incorrectly")
        return False

if __name__ == "__main__":
    print("Testing class definition Surface parameter fixes...\n")
    
    test1 = test_class_definition_fix()
    print()
    test2 = test_multiple_surface_params()
    print()
    test3 = test_valid_surface_instantiation()
    
    print("\n" + "="*50)
    if all([test1, test2, test3]):
        print("🎉 ALL TESTS PASSED: Class definition fix is working correctly!")
    else:
        print("⚠️  SOME TESTS FAILED: Class definition fix needs more work")