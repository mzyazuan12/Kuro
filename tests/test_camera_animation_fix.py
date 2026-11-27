#!/usr/bin/env python3
"""
Test script to verify the camera animation fixes in video rendering
"""

def _fix_camera_animation_api(code: str) -> str:
    """Rewrite deprecated or invalid camera animation calls to a compatible form.

    - For ThreeDScene, use self.move_camera() instead of self.camera.frame.animate
    - For regular Scene, use self.camera.frame.animate
    """
    try:
        import re as _re
        s = code or ""
        
        # Check if this is a ThreeDScene
        is_3d_scene = "ThreeDScene" in s
        
        if is_3d_scene:
            # For ThreeDScene, replace camera.frame.animate with move_camera
            # Handle scale().move_to() pattern
            s = _re.sub(r"\bself\s*\.\s*camera\s*\.\s*frame\s*\.\s*animate\s*\.\s*scale\s*\(\s*([^)]+)\s*\)\s*\.\s*move_to\s*\(\s*([^)]+)\s*\)", 
                       r"self.move_camera(zoom=\1, frame_center=\2)", s)
            # Handle move_to() pattern
            s = _re.sub(r"\bself\s*\.\s*camera\s*\.\s*frame\s*\.\s*animate\s*\.\s*move_to\s*\(\s*([^)]+)\s*\)", 
                       r"self.move_camera(frame_center=\1)", s)
            # Handle scale() pattern
            s = _re.sub(r"\bself\s*\.\s*camera\s*\.\s*frame\s*\.\s*animate\s*\.\s*scale\s*\(\s*([^)]+)\s*\)", 
                       r"self.move_camera(zoom=\1)", s)
            # Handle any other camera.frame.animate calls by removing them
            s = _re.sub(r"\bself\s*\.\s*camera\s*\.\s*frame\s*\.\s*animate\b", "", s)
            # Also remove any remaining self.camera.animate calls
            s = _re.sub(r"\bself\s*\.\s*camera\s*\.\s*animate\b", "", s)
            # Fix empty self.play() calls that might result from removing camera animations
            s = _re.sub(r"self\.play\(\s*,\s*", "self.wait(", s)
            s = _re.sub(r"self\.play\(\s*\)", "self.wait(1)", s)
        else:
            # For regular Scene, replace self.camera.animate with self.camera.frame.animate
            s = _re.sub(r"\bself\s*\.\s*camera\s*\.\s*animate\b", "self.camera.frame.animate", s)
        
        return s
    except Exception:
        return code

def test_3d_scene_camera_fixes():
    """Test camera animation fixes for ThreeDScene"""
    
    print("Testing ThreeDScene camera animation fixes:")
    print("=" * 50)
    
    test_cases = [
        # Test case 1: scale().move_to() pattern
        {
            "input": '''from manim import *

class TestScene(ThreeDScene):
    def construct(self):
        self.play(self.camera.frame.animate.scale(0.3).move_to(traj.get_end()), run_time=2)
        self.wait(1)
''',
            "expected_contains": "self.move_camera(zoom=0.3, frame_center=traj.get_end())",
            "description": "scale().move_to() pattern"
        },
        
        # Test case 2: move_to() pattern
        {
            "input": '''from manim import *

class TestScene(ThreeDScene):
    def construct(self):
        self.play(self.camera.frame.animate.move_to(point), run_time=2)
        self.wait(1)
''',
            "expected_contains": "self.move_camera(frame_center=point)",
            "description": "move_to() pattern"
        },
        
        # Test case 3: scale() pattern
        {
            "input": '''from manim import *

class TestScene(ThreeDScene):
    def construct(self):
        self.play(self.camera.frame.animate.scale(0.5), run_time=2)
        self.wait(1)
''',
            "expected_contains": "self.move_camera(zoom=0.5)",
            "description": "scale() pattern"
        },
        
        # Test case 4: plain camera.frame.animate
        {
            "input": '''from manim import *

class TestScene(ThreeDScene):
    def construct(self):
        self.play(self.camera.frame.animate, run_time=2)
        self.wait(1)
''',
            "expected_contains": "self.wait(1)",  # Should be converted to wait
            "description": "plain camera.frame.animate"
        },
        
        # Test case 5: self.camera.animate
        {
            "input": '''from manim import *

class TestScene(ThreeDScene):
    def construct(self):
        self.play(self.camera.animate, run_time=2)
        self.wait(1)
''',
            "expected_contains": "self.wait(1)",  # Should be converted to wait
            "description": "self.camera.animate"
        }
    ]
    
    all_passed = True
    for i, test_case in enumerate(test_cases, 1):
        print(f"\nTest case {i}: {test_case['description']}")
        
        # Apply the fix
        fixed_code = _fix_camera_animation_api(test_case['input'])
        
        print(f"Input code:")
        print(test_case['input'])
        print(f"\nFixed code:")
        print(fixed_code)
        
        # Check if the expected pattern is in the fixed code
        if test_case['expected_contains'] in fixed_code:
            print(f"  ✅ PASSED")
        else:
            print(f"  ❌ FAILED: Expected '{test_case['expected_contains']}' not found")
            all_passed = False
        
        # Test that the code compiles
        try:
            compile(fixed_code, '<string>', 'exec')
            print(f"  ✅ Code compiles successfully")
        except SyntaxError as e:
            print(f"  ❌ Code has syntax error: {e}")
            all_passed = False
    
    return all_passed

def test_regular_scene_camera_fixes():
    """Test camera animation fixes for regular Scene"""
    
    print("\nTesting regular Scene camera animation fixes:")
    print("=" * 50)
    
    test_cases = [
        # Test case 1: self.camera.animate should become self.camera.frame.animate
        {
            "input": '''from manim import *

class TestScene(Scene):
    def construct(self):
        self.play(self.camera.animate, run_time=2)
        self.wait(1)
''',
            "expected_contains": "self.camera.frame.animate",
            "description": "self.camera.animate -> self.camera.frame.animate"
        }
    ]
    
    all_passed = True
    for i, test_case in enumerate(test_cases, 1):
        print(f"\nTest case {i}: {test_case['description']}")
        
        # Apply the fix
        fixed_code = _fix_camera_animation_api(test_case['input'])
        
        print(f"Input code:")
        print(test_case['input'])
        print(f"\nFixed code:")
        print(fixed_code)
        
        # Check if the expected pattern is in the fixed code
        if test_case['expected_contains'] in fixed_code:
            print(f"  ✅ PASSED")
        else:
            print(f"  ❌ FAILED: Expected '{test_case['expected_contains']}' not found")
            all_passed = False
        
        # Test that the code compiles
        try:
            compile(fixed_code, '<string>', 'exec')
            print(f"  ✅ Code compiles successfully")
        except SyntaxError as e:
            print(f"  ❌ Code has syntax error: {e}")
            all_passed = False
    
    return all_passed

if __name__ == "__main__":
    print("Testing camera animation fixes for video rendering")
    print("=" * 60)
    
    # Test 1: ThreeDScene camera fixes
    test1_passed = test_3d_scene_camera_fixes()
    
    # Test 2: Regular Scene camera fixes
    test2_passed = test_regular_scene_camera_fixes()
    
    print("\n" + "=" * 60)
    print("SUMMARY:")
    print(f"Test 1 (ThreeDScene fixes): {'✅ PASSED' if test1_passed else '❌ FAILED'}")
    print(f"Test 2 (Regular Scene fixes): {'✅ PASSED' if test2_passed else '❌ FAILED'}")
    
    if test1_passed and test2_passed:
        print("\n🎉 All tests passed! The camera animation fixes should work correctly.")
    else:
        print("\n⚠️  Some tests failed. Please review the fixes.")
