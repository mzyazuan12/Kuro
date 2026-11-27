#!/usr/bin/env python3
"""
Test script to verify that all indentation errors in the video generator have been fixed.
"""

import sys
import os
from pathlib import Path

# Add the backend path to sys.path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

def test_import_success():
    """Test that the generate module can be imported without syntax errors."""
    try:
        import backend.new_backend.routes.generate as generate_module
        print("✅ Import successful - no syntax errors")
        return True
    except Exception as e:
        print(f"❌ Import failed: {e}")
        return False

def test_helper_functions_accessible():
    """Test that all helper functions are accessible at module level."""
    try:
        from backend.new_backend.routes.generate import (
            _simplify_scene_code_for_retry,
            _build_scene_code_simple,
            _inject_objaverse_wireframe,
            _inject_svg_asset,
            _ensure_correct_3d_mode,
            _inject_side_paragraph,
            _inject_diagram_suite,
            _inject_visual_polish,
            _inject_bullet_points_from_script,
            _infer_svg_tags,
            _optimize_3d_rendering,
            _ensure_3d_camera_motion,
            _fix_tex_strings,
            _downgrade_plain_mathtex,
            _fix_kodisc_imports,
            _add_audio_sync_waits,
            _ensure_3d_functions_available,
            _fix_layout_overlaps
        )
        print("✅ All helper functions imported successfully")
        return True
    except Exception as e:
        print(f"❌ Helper function import failed: {e}")
        return False

def test_function_calls():
    """Test that helper functions can be called without errors."""
    try:
        from backend.new_backend.routes.generate import _build_scene_code_simple
        
        # Test the function with sample data
        result = _build_scene_code_simple("Test Scene", "This is a test script with some content.")
        
        if result and "class AutoScene" in result:
            print("✅ Helper function call successful")
            return True
        else:
            print("❌ Helper function returned unexpected result")
            return False
    except Exception as e:
        print(f"❌ Helper function call failed: {e}")
        return False

def test_syntax_validation():
    """Test that the entire file passes Python syntax validation."""
    try:
        import py_compile
        py_compile.compile("backend/new_backend/routes/generate.py", doraise=True)
        print("✅ Syntax validation passed")
        return True
    except Exception as e:
        print(f"❌ Syntax validation failed: {e}")
        return False

def run_all_tests():
    """Run all tests and return overall success status."""
    print("🧪 Testing Video Generator Indentation Fixes...\n")
    
    tests = [
        ("Import Success", test_import_success),
        ("Helper Functions Accessible", test_helper_functions_accessible),
        ("Function Calls", test_function_calls),
        ("Syntax Validation", test_syntax_validation),
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"Testing: {test_name}")
        try:
            success = test_func()
            results.append((test_name, success))
            print()
        except Exception as e:
            print(f"❌ Test failed with exception: {e}")
            results.append((test_name, False))
            print()
    
    # Summary
    print("📊 Test Results Summary:")
    print("=" * 40)
    
    passed = 0
    total = len(results)
    
    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{test_name}: {status}")
        if success:
            passed += 1
    
    print("=" * 40)
    print(f"Overall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Indentation errors have been fixed.")
        return True
    else:
        print("⚠️  Some tests failed. Please review the issues above.")
        return False

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)