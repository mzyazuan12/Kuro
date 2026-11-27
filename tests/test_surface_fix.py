#!/usr/bin/env python3
"""
Simple test script to verify Surface parameter sanitization logic.
"""

import re

def fix_duplicate_parameters_test(code: str) -> str:
    """Test version of the _fix_duplicate_parameters function."""
    if not code:
        return code
        
    try:
        # First, fix the specific issue where Surface constructor parameters
        # get mixed into numpy function calls within lambda expressions
        def fix_numpy_surface_params(func_name, params):
            # Remove Surface constructor parameters from numpy function calls
            surface_params = ['resolution', 'fill_opacity', 'stroke_width', 'stroke_color']
            
            # More robust parameter parsing that handles nested structures
            param_parts = []
            current_param = ""
            paren_depth = 0
            bracket_depth = 0
            brace_depth = 0
            in_string = False
            string_char = None
            
            for char in params:
                if not in_string:
                    if char in ['"', "'"]:
                        in_string = True
                        string_char = char
                    elif char == '(':
                        paren_depth += 1
                    elif char == ')':
                        paren_depth -= 1
                    elif char == '[':
                        bracket_depth += 1
                    elif char == ']':
                        bracket_depth -= 1
                    elif char == '{':
                        brace_depth += 1
                    elif char == '}':
                        brace_depth -= 1
                    elif char == ',' and paren_depth == 0 and bracket_depth == 0 and brace_depth == 0:
                        param_parts.append(current_param.strip())
                        current_param = ""
                        continue
                else:
                    if char == string_char:
                        in_string = False
                        string_char = None
                
                current_param += char
            
            if current_param.strip():
                param_parts.append(current_param.strip())
            
            # Filter out Surface constructor parameters
            valid_params = []
            for param in param_parts:
                param = param.strip()
                if not param:  # Skip empty parameters
                    continue
                if '=' in param:
                    param_name = param.split('=')[0].strip()
                    if param_name not in surface_params:
                        valid_params.append(param)
                else:
                    # Positional parameter, always keep
                    valid_params.append(param)
            
            # Ensure we don't create empty parameter lists or trailing commas
            params_str = ', '.join(valid_params) if valid_params else ''
            return f"np.{func_name}({params_str})"
        
        # Fix numpy functions that might have Surface parameters mixed in
        numpy_funcs = ['cosh', 'sinh', 'cos', 'sin', 'tan', 'exp', 'log', 'sqrt', 'abs']
        for func in numpy_funcs:
            pattern = rf'np\.{func}\(([^)]+)\)'
            def make_fix_func(func_name):
                def fix_func(match):
                    return fix_numpy_surface_params(func_name, match.group(1))
                return fix_func
            code = re.sub(pattern, make_fix_func(func), code)
        
        return code
        
    except Exception as e:
        print(f"Error in fix_duplicate_parameters_test: {e}")
        return code

def test_surface_parameter_fix():
    """Test that Surface constructor parameters are properly separated from numpy function calls."""
    
    # Test case 1: The problematic code from the terminal error
    problematic_code = '''surface = Surface(lambda u, v: np.array([
    np.cosh(u, resolution=(8, 8), fill_opacity=0.6) * np.cos(v),
    np.cosh(u) * np.sin(v),
    u
]))'''
    
    print("Original problematic code:")
    print(problematic_code)
    print("\n" + "="*50 + "\n")
    
    # Apply the fix
    fixed_code = fix_duplicate_parameters_test(problematic_code)
    
    print("Fixed code:")
    print(fixed_code)
    print("\n" + "="*50 + "\n")
    
    # Verify the fix worked
    if "np.cosh(u, resolution=" in fixed_code:
        print("❌ FAILED: Surface parameters still mixed in numpy function call")
        return False
    elif "np.cosh(u)" in fixed_code and "resolution=" not in fixed_code.split('np.cosh(u)')[0]:
        print("✅ SUCCESS: Surface parameters removed from numpy function call")
        return True
    else:
        print("⚠️  UNCLEAR: Could not determine if fix worked")
        print(f"Debug: Looking for 'np.cosh(u, resolution=' in: {repr(fixed_code)}")
        return False

def test_surface_optimization_fix():
    """Test that the Surface optimization regex works correctly."""
    
    # Simulate the fixed optimization function
    def fix_surface_params(match):
        content = match.group(1)
        # Check if this is a lambda function - if so, add parameters after the lambda
        if 'lambda' in content:
            # Find the end of the lambda function to properly place Surface parameters
            paren_count = 0
            lambda_end = -1
            for i, char in enumerate(content):
                if char == '(':
                    paren_count += 1
                elif char == ')':
                    paren_count -= 1
                    if paren_count == 0:
                        lambda_end = i + 1
                        break
            if lambda_end > 0:
                lambda_part = content[:lambda_end]
                remaining_part = content[lambda_end:]
                if remaining_part.strip().startswith(','):
                    return f"Surface({lambda_part}{remaining_part}, resolution=(8, 8), fill_opacity=0.6)"
                else:
                    return f"Surface({lambda_part}, resolution=(8, 8), fill_opacity=0.6){remaining_part})"
        # For non-lambda Surface calls, add parameters normally
        return f"Surface({content}, resolution=(8, 8), fill_opacity=0.6)"
    
    test_surface_code = "Surface(lambda u, v: np.array([np.cosh(u) * np.cos(v), np.cosh(u) * np.sin(v), u]))"
    
    print("Testing Surface optimization fix:")
    print(f"Original: {test_surface_code}")
    
    fixed_surface = re.sub(r"Surface\(([^)]+)\)", fix_surface_params, test_surface_code)
    
    print(f"Fixed: {fixed_surface}")
    
    # Check if parameters are correctly placed
    if "lambda u, v: np.array([np.cosh(u) * np.cos(v)" in fixed_surface and "resolution=(8, 8)" in fixed_surface:
        print("✅ SUCCESS: Surface parameters correctly placed outside lambda function")
        return True
    else:
        print("❌ FAILED: Surface parameters not correctly placed")
        return False

if __name__ == "__main__":
    print("Testing Surface parameter sanitization fixes...\n")
    
    test1_result = test_surface_parameter_fix()
    print()
    test2_result = test_surface_optimization_fix()
    
    print("\n" + "="*50)
    print("SUMMARY:")
    print(f"Parameter sanitization test: {'✅ PASSED' if test1_result else '❌ FAILED'}")
    print(f"Surface optimization test: {'✅ PASSED' if test2_result else '❌ FAILED'}")
    
    if test1_result and test2_result:
        print("\n🎉 All tests passed! Surface parameter fixes are working correctly.")
    else:
        print("\n⚠️  Some tests failed. Surface parameter fixes need more work.")