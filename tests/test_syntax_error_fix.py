#!/usr/bin/env python3
"""
Test script to verify the syntax error fixes in video rendering
"""

def test_error_message_sanitization():
    """Test that error messages with quotes are properly sanitized"""
    
    # Test the problematic error message from the logs
    error_msg = "invalid syntax. Maybe you meant '==' or ':=' instead of '='?"
    
    # Apply the same sanitization logic as in the fixed code
    safe_msg = (error_msg
        .replace('\\', '\\\\')  # Escape backslashes first
        .replace('"', '\\"')  # Escape double quotes
        .replace("'", "\\'")  # Escape single quotes
        .replace('\n', ' ')   # Replace newlines
        .replace('\r', ' ')   # Replace carriage returns
        .replace('\t', ' ')   # Replace tabs
    )
    
    # Create the SafeScene code with the sanitized message
    scene_code = f'''from manim import *

class SafeScene(Scene):
    def construct(self):
        self.add(Text("Scene 4: {safe_msg}", font_size=30))
        self.wait(1)
'''
    
    print("Original error message:")
    print(repr(error_msg))
    print("\nSanitized error message:")
    print(repr(safe_msg))
    print("\nGenerated SafeScene code:")
    print(scene_code)
    
    # Test that the code is valid Python syntax
    try:
        compile(scene_code, '<string>', 'exec')
        print("\n✅ SUCCESS: Generated code compiles without syntax errors")
        return True
    except SyntaxError as e:
        print(f"\n❌ FAILED: Syntax error in generated code: {e}")
        return False

def test_multiple_error_scenarios():
    """Test various error message scenarios"""
    
    test_cases = [
        "invalid syntax. Maybe you meant '==' or ':=' instead of '='?",
        "unexpected token '}'",
        "missing closing quote: 'hello world",
        "unexpected character: \"",
        "backslash in string: \\n",
        "mixed quotes: 'hello\"world'",
        "newline\nin error",
        "tab\tin error",
    ]
    
    print("Testing multiple error scenarios:")
    print("=" * 50)
    
    all_passed = True
    for i, error_msg in enumerate(test_cases, 1):
        print(f"\nTest case {i}: {repr(error_msg)}")
        
        # Apply sanitization
        safe_msg = (error_msg
            .replace('\\', '\\\\')  # Escape backslashes first
            .replace('"', '\\"')  # Escape double quotes
            .replace("'", "\\'")  # Escape single quotes
            .replace('\n', ' ')
            .replace('\r', ' ')
            .replace('\t', ' ')
        )
        
        # Generate code
        scene_code = f'''from manim import *

class SafeScene(Scene):
    def construct(self):
        self.add(Text("Scene {i}: {safe_msg}", font_size=30))
        self.wait(1)
'''
        
        # Test compilation
        try:
            compile(scene_code, '<string>', 'exec')
            print(f"  ✅ PASSED")
        except SyntaxError as e:
            print(f"  ❌ FAILED: {e}")
            all_passed = False
    
    return all_passed

if __name__ == "__main__":
    print("Testing syntax error fixes for video rendering")
    print("=" * 60)
    
    # Test 1: Basic error message sanitization
    test1_passed = test_error_message_sanitization()
    
    print("\n" + "=" * 60)
    
    # Test 2: Multiple error scenarios
    test2_passed = test_multiple_error_scenarios()
    
    print("\n" + "=" * 60)
    print("SUMMARY:")
    print(f"Test 1 (Basic sanitization): {'✅ PASSED' if test1_passed else '❌ FAILED'}")
    print(f"Test 2 (Multiple scenarios): {'✅ PASSED' if test2_passed else '❌ FAILED'}")
    
    if test1_passed and test2_passed:
        print("\n🎉 All tests passed! The syntax error fixes should work correctly.")
    else:
        print("\n⚠️  Some tests failed. Please review the fixes.")
