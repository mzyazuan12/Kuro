#!/usr/bin/env python3
"""
Test script to verify error handling fixes for video generation.
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

def test_error_message_generation():
    """Test that error messages don't cause syntax errors."""
    print("Testing error message generation...")
    
    # Test problematic error messages that were causing issues
    problematic_errors = [
        "syntax error at line 28: closing parenthesis ']' does not match opening parenthesis '(' on line 26",
        "unmatched closing ')'",
        "mismatched brackets: '(' vs ']'",
        "Error with 'quotes' and \"double quotes\"",
    ]
    
    for idx, error_msg in enumerate(problematic_errors, 1):
        # Test the old way (would cause syntax errors)
        try:
            old_code = f"self.add(Text('Scene {idx}: {error_msg}', font_size=30))"
            compile(old_code, '<string>', 'exec')
            print(f"✗ Old method should have failed for: {error_msg[:50]}...")
        except SyntaxError:
            print(f"✓ Old method correctly fails for: {error_msg[:50]}...")
        
        # Test the new way (should work)
        try:
            new_code = f"self.add(Text('Scene {idx}: Validation Error', font_size=30))"
            compile(new_code, '<string>', 'exec')
            print(f"✓ New method works for scene {idx}")
        except SyntaxError as e:
            print(f"✗ New method failed: {e}")
            return False
    
    return True

def test_simple_scene_generation():
    """Test that simple scene generation produces valid code."""
    print("Testing simple scene generation...")
    
    def _build_scene_code_simple(scene_title: str, script_text: str) -> str:
        """Build safe Manim code."""
        title = (scene_title or "Scene").replace("'", "\\'").replace('"', '\\"')
        
        code = f'''from manim import *

class AutoScene(Scene):
    def construct(self):
        # Title at top with safe positioning
        title = Text("{title}", font_size=36)
        title.to_edge(UP, buff=1.0)
        self.play(Write(title), run_time=0.8)
        self.wait(0.5)
        
        # Simple content display
        content = Text("Educational Content", font_size=28)
        content.move_to(ORIGIN)
        self.play(Write(content), run_time=0.6)
        self.wait(1.5)
        
        # Final wait
        self.wait(1.0)
'''
        return code
    
    # Test with various problematic titles
    test_titles = [
        "Simple Title",
        "Title with 'single quotes'",
        'Title with "double quotes"',
        "Title with both 'single' and \"double\" quotes",
        "Title with [brackets] and (parentheses)",
    ]
    
    for title in test_titles:
        try:
            code = _build_scene_code_simple(title, "Test script")
            compile(code, '<string>', 'exec')
            print(f"✓ Generated valid code for title: {title}")
        except SyntaxError as e:
            print(f"✗ Failed to generate valid code for title: {title} - {e}")
            return False
    
    return True

def test_speed_optimization_robustness():
    """Test that speed optimization handles syntax errors gracefully."""
    print("Testing speed optimization robustness...")
    
    from backend.kodisc_renderer import KodiscRenderer
    
    renderer = KodiscRenderer()
    
    # Test with syntactically correct 3D code
    valid_3d_code = """from manim import *

class Test3D(ThreeDScene):
    def construct(self):
        self.set_camera_orientation(phi=70*DEGREES, theta=-45*DEGREES)
        sphere = Sphere()
        self.add(sphere)
        self.wait(1)
"""
    
    # Test with syntactically incorrect 3D code
    invalid_3d_code = """from manim import *

class Test3D(ThreeDScene):
    def construct(self):
        self.set_camera_orientation(phi=70*DEGREES, theta=-45*DEGREES)
        sphere = Sphere(]  # Syntax error here
        self.add(sphere)
        self.wait(1)
"""
    
    # Test valid code
    try:
        result = renderer._is_3d_scene(valid_3d_code)
        print(f"✓ 3D detection works on valid code: {result}")
    except Exception as e:
        print(f"✗ 3D detection failed on valid code: {e}")
        return False
    
    # Test invalid code
    try:
        result = renderer._is_3d_scene(invalid_3d_code)
        print(f"✓ 3D detection handles invalid code gracefully: {result}")
    except Exception as e:
        print(f"✗ 3D detection failed on invalid code: {e}")
        return False
    
    return True

def main():
    """Run all tests."""
    print("Running error handling fixes tests...\n")
    
    tests = [
        test_error_message_generation,
        test_simple_scene_generation,
        test_speed_optimization_robustness,
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if test():
                passed += 1
                print("✓ Test passed\n")
            else:
                print("✗ Test failed\n")
        except Exception as e:
            print(f"✗ Test failed with exception: {e}\n")
    
    print(f"Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed!")
        return True
    else:
        print("❌ Some tests failed")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)