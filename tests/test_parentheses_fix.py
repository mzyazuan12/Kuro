#!/usr/bin/env python3
"""
Test script to verify the _fix_duplicate_parameters function fix
"""

import sys
sys.path.insert(0, '/Users/mac/project6/backend')

from backend.new_backend.routes.generate import _fix_duplicate_parameters

# Test cases that were causing unmatched parentheses
test_cases = [
    # Case 1: ParametricSurface with numpy functions (should be preserved)
    '''
from manim import *

class WormholeScene(ThreeDScene):
    def construct(self):
        surface = ParametricSurface(
            lambda u, v: np.array([
                u * np.cos(v),
                u * np.sin(v),
                0.5 * u
            ]),
            u_range=[-2, 2],
            v_range=[0, 2*PI]
        )
        self.add(surface)
''',
    
    # Case 2: Function with actual duplicate parameters (should be fixed)
    '''
from manim import *

class TestScene(Scene):
    def construct(self):
        text = Text("Hello", font_size=24, color=RED, font_size=36)
        self.add(text)
''',
    
    # Case 3: Complex 3D surface (should be preserved)
    '''
from manim import *

class ComplexSurface(ThreeDScene):
    def construct(self):
        wormhole = SafeParametricSurface(
            lambda u, v: np.array([
                u * np.cosh(v),
                u * np.sinh(v),
                v
            ])
        )
        self.add(wormhole)
'''
]

def test_fix():
    print("Testing _fix_duplicate_parameters function...\n")
    
    for i, test_code in enumerate(test_cases, 1):
        print(f"=== Test Case {i} ===")
        print("Original:")
        print(test_code)
        
        fixed_code = _fix_duplicate_parameters(test_code)
        
        print("\nFixed:")
        print(fixed_code)
        
        # Check parentheses balance
        paren_count = fixed_code.count('(') - fixed_code.count(')')
        bracket_count = fixed_code.count('[') - fixed_code.count(']')
        brace_count = fixed_code.count('{') - fixed_code.count('}')
        
        print(f"\nParentheses balance: {paren_count} (should be 0)")
        print(f"Brackets balance: {bracket_count} (should be 0)")
        print(f"Braces balance: {brace_count} (should be 0)")
        
        if paren_count == 0 and bracket_count == 0 and brace_count == 0:
            print("✅ PASS: Syntax is balanced")
        else:
            print("❌ FAIL: Unbalanced syntax detected")
        
        print("\n" + "="*50 + "\n")

if __name__ == "__main__":
    test_fix()