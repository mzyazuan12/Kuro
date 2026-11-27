#!/usr/bin/env python3
"""Test script for aggressive indentation fixes.

This script tests the comprehensive indentation fixing functions
to ensure they handle all types of indentation errors properly.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def _fix_aggressive_indentation_issues(code: str) -> str:
    """Aggressively fix all types of indentation issues in Python code.
    
    This function addresses:
    - Mixed tabs and spaces
    - Inconsistent indentation levels
    - Unexpected indents in function calls
    - Malformed multi-line expressions
    - Lambda function indentation problems
    - Method chaining indentation issues
    """
    try:
        import re as _re
        
        # First pass: normalize all whitespace to spaces and remove excessive indentation
        code = code.expandtabs(4)  # Convert tabs to 4 spaces
        
        # Remove lines with only whitespace
        lines = [line.rstrip() for line in code.split('\n')]
        
        # Second pass: systematic indentation reconstruction
        fixed_lines = []
        indent_level = 0
        in_multiline = False
        multiline_base_indent = 0
        
        for i, line in enumerate(lines):
            stripped = line.strip()
            
            # Skip empty lines
            if not stripped:
                fixed_lines.append('')
                continue
            
            # Check for structural keywords that reset indentation
            if _re.match(r'^\s*(class|def|import|from)\s+', stripped):
                if stripped.startswith('class'):
                    indent_level = 0
                    fixed_lines.append(stripped)
                elif stripped.startswith('def'):
                    # Check if we're in a class (look back for class definition)
                    in_class = any(_re.match(r'^\s*class\s+', prev_line.strip()) 
                                 for prev_line in lines[max(0, i-20):i] 
                                 if prev_line.strip() and not prev_line.strip().startswith('#'))
                    
                    if in_class:
                        indent_level = 1  # Method in class
                        fixed_lines.append('    ' + stripped)
                    else:
                        indent_level = 0  # Top-level function
                        fixed_lines.append(stripped)
                else:
                    # Import statements
                    fixed_lines.append(stripped)
                
                in_multiline = False
                continue
            
            # Count brackets to detect multiline expressions
            open_brackets = line.count('(') + line.count('[') + line.count('{')
            close_brackets = line.count(')') + line.count(']') + line.count('}')
            
            # Determine if we're starting or continuing a multiline expression
            if open_brackets > close_brackets and not in_multiline:
                # Starting a multiline expression
                in_multiline = True
                multiline_base_indent = (indent_level + 1) * 4
                fixed_lines.append(' ' * multiline_base_indent + stripped)
            elif in_multiline:
                # Continuing or ending a multiline expression
                if close_brackets >= open_brackets and close_brackets > 0:
                    # Ending multiline expression
                    in_multiline = False
                    # Check if this line only contains closing brackets
                    if _re.match(r'^\s*[\)\]\}\s,]*$', stripped):
                        fixed_lines.append(' ' * multiline_base_indent + stripped)
                    else:
                        fixed_lines.append(' ' * (multiline_base_indent + 4) + stripped)
                else:
                    # Continuation line in multiline expression
                    fixed_lines.append(' ' * (multiline_base_indent + 4) + stripped)
            else:
                # Regular line - use standard indentation
                base_indent = (indent_level + 1) * 4
                fixed_lines.append(' ' * base_indent + stripped)
        
        result = '\n'.join(fixed_lines)
        
        # Apply additional pattern-specific fixes
        result = _fix_specific_indentation_patterns(result)
        
        return result
        
    except Exception as e:
        print(f"Aggressive indentation fix failed: {e}")
        return code


def _fix_specific_indentation_patterns(code: str) -> str:
    """Fix specific problematic indentation patterns that commonly cause errors."""
    try:
        import re as _re
        
        # Fix lambda expressions with unexpected indents
        code = _re.sub(r'\n\s+(lambda\s+[^:]+:)', r' \1', code)
        
        # Fix method chaining with improper indentation
        code = _re.sub(r'\n\s+(\.\w+\()', r'\1', code)
        
        # Fix function call parameters split across lines
        code = _re.sub(r'\n\s{12,}([^\s])', r'\n        \1', code)  # Max 8 spaces for continuation
        
        # Fix numpy/math expressions with excessive indentation
        code = _re.sub(r'\n\s+(np\.[^,\)\]]+)', r' \1', code)
        code = _re.sub(r'\n\s+(math\.[^,\)\]]+)', r' \1', code)
        
        # Fix self.play() and self.wait() indentation
        code = _re.sub(r'\n\s+(self\.(play|wait)\()', r'\n        \1', code)
        
        # Fix MathTex and Text object indentation
        code = _re.sub(r'\n\s+(MathTex\(|Text\(|Title\()', r'\n        \1', code)
        
        # Fix animation object indentation (Write, Create, etc.)
        code = _re.sub(r'\n\s+(Write\(|Create\(|Transform\(|FadeIn\(|FadeOut\()', r'\n        \1', code)
        
        # Fix coordinate and positioning indentation
        code = _re.sub(r'\n\s+(UP\*|DOWN\*|LEFT\*|RIGHT\*|ORIGIN)', r' \1', code)
        
        return code
        
    except Exception as e:
        print(f"Specific indentation pattern fix failed: {e}")
        return code


def test_aggressive_indentation_fixes():
    """Test various problematic indentation patterns."""
    
    print("🧪 Testing Aggressive Indentation Fixes")
    print("=" * 50)
    
    # Test Case 1: Mixed indentation in class methods
    test1 = '''from manim import *

class TestScene(Scene):
    def construct(self):
      title = Title("Test")
        self.play(Write(title))
          self.wait()
            text = Text("Hello")
        self.play(Create(text))'''
    
    print("\n📝 Test 1: Mixed indentation in class methods")
    print("BEFORE:")
    print(repr(test1))
    fixed1 = _fix_aggressive_indentation_issues(test1)
    print("\nAFTER:")
    print(repr(fixed1))
    print("\nFIXED CODE:")
    print(fixed1)
    
    # Test Case 2: Lambda function indentation issues
    test2 = '''from manim import *

class TestScene(Scene):
    def construct(self):
        surface = ParametricSurface(
            lambda u, v: [
                    u * np.cos(v),
                        u * np.sin(v),
                            u**2
            ]
        )'''
    
    print("\n📝 Test 2: Lambda function indentation issues")
    print("BEFORE:")
    print(repr(test2))
    fixed2 = _fix_aggressive_indentation_issues(test2)
    print("\nAFTER:")
    print(repr(fixed2))
    print("\nFIXED CODE:")
    print(fixed2)
    
    # Test Case 3: Method chaining and function call indentation
    test3 = '''from manim import *

class TestScene(Scene):
    def construct(self):
        text = Text("Hello")
            .scale(2)
                .shift(UP)
        self.play(
                Write(text),
                    run_time=2
        )'''
    
    print("\n📝 Test 3: Method chaining and function call indentation")
    print("BEFORE:")
    print(repr(test3))
    fixed3 = _fix_aggressive_indentation_issues(test3)
    print("\nAFTER:")
    print(repr(fixed3))
    print("\nFIXED CODE:")
    print(fixed3)
    
    # Test Case 4: Complex multi-line expressions
    test4 = '''from manim import *

class TestScene(Scene):
    def construct(self):
        equation = MathTex(
                r"\\frac{d}{dx}",
                    r"x^2",
                        r"=",
                            r"2x"
        )
            self.play(Write(equation))'''
    
    print("\n📝 Test 4: Complex multi-line expressions")
    print("BEFORE:")
    print(repr(test4))
    fixed4 = _fix_aggressive_indentation_issues(test4)
    print("\nAFTER:")
    print(repr(fixed4))
    print("\nFIXED CODE:")
    print(fixed4)
    
    # Test syntax validity
    print("\n🔍 Testing syntax validity of fixed code...")
    
    test_cases = [fixed1, fixed2, fixed3, fixed4]
    for i, code in enumerate(test_cases, 1):
        try:
            compile(code, f'<test{i}>', 'exec')
            print(f"✅ Test {i}: Syntax is valid")
        except SyntaxError as e:
            print(f"❌ Test {i}: Syntax error - {e}")
        except IndentationError as e:
            print(f"❌ Test {i}: Indentation error - {e}")
    
    print("\n🎉 Aggressive indentation fixes testing completed!")


if __name__ == "__main__":
    test_aggressive_indentation_fixes()