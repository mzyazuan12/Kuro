#!/usr/bin/env python3

import re as _re

def _fix_aggressive_indentation_issues(code: str) -> str:
    """Fix aggressive indentation issues with systematic reconstruction."""
    try:
        if not code or not code.strip():
            return code
        
        lines = code.split('\n')
        
        # First pass: normalize whitespace
        normalized_lines = []
        for line in lines:
            # Convert tabs to spaces and remove trailing whitespace
            normalized = line.expandtabs(4).rstrip()
            normalized_lines.append(normalized)
        
        # Second pass: systematic indentation reconstruction
        fixed_lines = []
        indent_level = 0
        in_multiline = False
        multiline_base_indent = 0
        block_stack = []  # Track nested blocks for proper indentation
        
        for i, line in enumerate(lines):
            stripped = line.strip()
            
            # Skip empty lines and comments (preserve as-is)
            if not stripped or stripped.startswith('#'):
                fixed_lines.append(line.rstrip())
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
                block_stack.clear()  # Reset block stack for new structural elements
                continue
            
            # Handle control flow statements that require indented blocks
            if _re.match(r'^\s*(for|while|if|elif|else|try|except|finally|with)\b', stripped):
                # These statements need proper indentation and create new blocks
                # Use current indent level + 1 to ensure they're inside the current block
                current_indent = (indent_level + 1) * 4
                fixed_lines.append(' ' * current_indent + stripped)
                # Push current indent level to stack and increase for block content
                block_stack.append(indent_level + 1)
                indent_level += 2  # Increase by 2 to account for the control flow block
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
                # Regular line - use current indentation level
                base_indent = indent_level * 4
                fixed_lines.append(' ' * base_indent + stripped)
        
        result = '\n'.join(fixed_lines)
        return result
        
    except Exception as e:
        print(f"Aggressive indentation fix failed: {e}")
        return code

def test_for_loop_specific():
    """Test the specific for loop case that's failing."""
    
    # Test case that was failing
    problematic_code = '''class TestScene(Scene):
    def construct(self):
for i in range(5):
        text = Text(f"Item {i}")
        self.add(text)'''
    
    print("🔍 Testing for loop indentation fix...")
    print("\nBEFORE:")
    print(repr(problematic_code))
    
    fixed_code = _fix_aggressive_indentation_issues(problematic_code)
    
    print("\nAFTER:")
    print(repr(fixed_code))
    
    print("\nFIXED CODE:")
    print(fixed_code)
    
    # Test syntax
    try:
        compile(fixed_code, '<test>', 'exec')
        print("\n✅ Syntax is valid!")
        return True
    except SyntaxError as e:
        print(f"\n❌ Syntax error: {e}")
        print(f"   Line {e.lineno}: {e.text}")
        return False

if __name__ == "__main__":
    test_for_loop_specific()