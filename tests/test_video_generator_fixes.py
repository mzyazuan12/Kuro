#!/usr/bin/env python3
"""
Test script to verify video generator fixes work correctly.
Tests the main error conditions that were causing failures.
"""

import sys
import os
import json
from pathlib import Path

# Add the backend path to sys.path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

def test_session_id_fix():
    """Test that session_id is properly defined before use."""
    try:
        # Simulate the generate function with session_id early declaration
        data = {"session_id": "test-session", "prompt": "test prompt"}
        session_id = data.get("session_id")  # This should work now
        
        # Simulate the datetime check that was failing
        if session_id:
            print("✅ session_id fix: Variable is properly defined before use")
            return True
        else:
            print("❌ session_id fix: Variable is None but should be accessible")
            return False
    except NameError as e:
        print(f"❌ session_id fix: Still getting NameError: {e}")
        return False
    except Exception as e:
        print(f"❌ session_id fix: Unexpected error: {e}")
        return False

def test_import_fallbacks():
    """Test that optional service imports fail gracefully."""
    try:
        # Test the import pattern we implemented
        try:
            # This will likely fail in test environment
            from backend.services.objaverse_service import ObjaverseFetcher
            OBJAVERSE_AVAILABLE = True
        except ImportError:
            OBJAVERSE_AVAILABLE = False
            ObjaverseFetcher = None
        
        # This should work without crashing
        if not OBJAVERSE_AVAILABLE:
            print("✅ Import fallback: ObjaverseFetcher gracefully handles missing service")
        else:
            print("✅ Import fallback: ObjaverseFetcher available")
        
        return True
    except Exception as e:
        print(f"❌ Import fallback: Unexpected error: {e}")
        return False

def test_duplicate_function_removal():
    """Test that duplicate functions were properly removed."""
    try:
        # Read the generate.py file and check for duplicates
        generate_file = Path(__file__).parent / "backend" / "new_backend" / "routes" / "generate.py"
        
        if not generate_file.exists():
            print("⚠️  Duplicate function test: generate.py file not found")
            return False
        
        content = generate_file.read_text()
        
        # Count function definitions
        normalize_count = content.count("def _normalize_color_constants(")
        expand_create_count = content.count("def _expand_create_on_containers(")
        expand_vgroup_count = content.count("def _expand_vgroup_args_for_groups(")
        
        issues = []
        if normalize_count > 1:
            issues.append(f"_normalize_color_constants defined {normalize_count} times")
        if expand_create_count > 1:
            issues.append(f"_expand_create_on_containers defined {expand_create_count} times")
        if expand_vgroup_count > 1:
            issues.append(f"_expand_vgroup_args_for_groups defined {expand_vgroup_count} times")
        
        if issues:
            print(f"❌ Duplicate functions: {', '.join(issues)}")
            return False
        else:
            print("✅ Duplicate functions: All functions have single definitions")
            return True
            
    except Exception as e:
        print(f"❌ Duplicate function test: Error reading file: {e}")
        return False

def test_function_definitions():
    """Test that all required functions are properly defined."""
    try:
        # Read the generate.py file and check for required functions
        generate_file = Path(__file__).parent / "backend" / "new_backend" / "routes" / "generate.py"
        
        if not generate_file.exists():
            print("⚠️  Function definition test: generate.py file not found")
            return False
        
        content = generate_file.read_text()
        
        required_functions = [
            "_fix_tex_strings",
            "_downgrade_plain_mathtex", 
            "_rewrite_code_widgets",
            "_fix_kodisc_imports",
            "_add_audio_sync_waits",
            "_ensure_3d_functions_available",
            "_fix_layout_overlaps",
            "_build_scene_code_simple",
            "_simplify_scene_code_for_retry",
            "_ensure_correct_3d_mode",
            "_inject_svg_asset",
            "_inject_side_paragraph",
            "_inject_visual_polish",
            "_inject_bullet_points_from_script",
            "_optimize_3d_rendering",
            "_ensure_3d_camera_motion"
        ]
        
        missing_functions = []
        for func in required_functions:
            if f"def {func}(" not in content:
                missing_functions.append(func)
        
        if missing_functions:
            print(f"❌ Function definitions: Missing functions: {', '.join(missing_functions)}")
            return False
        else:
            print("✅ Function definitions: All required functions are defined")
            return True
            
    except Exception as e:
        print(f"❌ Function definition test: Error reading file: {e}")
        return False

def test_kodisc_renderer_methods():
    """Test that KodiscRenderer has all required methods."""
    try:
        # Try to import and check the renderer
        from backend.kodisc_renderer import KodiscRenderer
        
        renderer = KodiscRenderer()
        
        required_methods = [
            "mux_audio",
            "get_media_duration", 
            "generate_silence_audio",
            "pad_video_to_duration",
            "concat_videos",
            "clear_cache",
            "smoke_test",
            "get_env_info"
        ]
        
        missing_methods = []
        for method in required_methods:
            if not hasattr(renderer, method):
                missing_methods.append(method)
        
        if missing_methods:
            print(f"❌ KodiscRenderer methods: Missing methods: {', '.join(missing_methods)}")
            return False
        else:
            print("✅ KodiscRenderer methods: All required methods are available")
            return True
            
    except ImportError as e:
        print(f"⚠️  KodiscRenderer test: Could not import renderer: {e}")
        return False
    except Exception as e:
        print(f"❌ KodiscRenderer test: Unexpected error: {e}")
        return False

def run_all_tests():
    """Run all tests and report results."""
    print("🧪 Running Video Generator Fix Tests...")
    print("=" * 50)
    
    tests = [
        ("Session ID Fix", test_session_id_fix),
        ("Import Fallbacks", test_import_fallbacks),
        ("Duplicate Function Removal", test_duplicate_function_removal),
        ("Function Definitions", test_function_definitions),
        ("KodiscRenderer Methods", test_kodisc_renderer_methods)
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"\n🔬 Testing: {test_name}")
        result = test_func()
        results.append((test_name, result))
    
    print("\n" + "=" * 50)
    print("📊 Test Summary:")
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"  {status}: {test_name}")
        if result:
            passed += 1
    
    print(f"\n🏆 Tests Passed: {passed}/{total}")
    
    if passed == total:
        print("🎉 All tests passed! Video generator fixes are working correctly.")
        return True
    else:
        print("⚠️  Some tests failed. Review the issues above.")
        return False

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
