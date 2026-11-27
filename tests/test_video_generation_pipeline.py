#!/usr/bin/env python3
"""
Comprehensive Video Generation Pipeline Test

This script tests the entire video generation pipeline to ensure all fixes are working correctly.
"""

import os
import sys
import json
import time
import requests
from pathlib import Path
from typing import Dict, Any, Optional

def test_backend_health():
    """Test backend health endpoint"""
    print("🔍 Testing backend health...")
    try:
        response = requests.get('http://localhost:5005/api/health', timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Backend healthy: {data}")
            return True
        else:
            print(f"❌ Backend health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Backend health check error: {e}")
        return False

def test_kodisc_renderer():
    """Test KodiscRenderer functionality"""
    print("🔍 Testing KodiscRenderer...")
    try:
        from backend.kodisc_renderer import KodiscRenderer
        renderer = KodiscRenderer()
        
        # Test smoke test
        if renderer.smoke_test():
            print("✅ KodiscRenderer smoke test passed")
        else:
            print("❌ KodiscRenderer smoke test failed")
            return False
        
        # Test environment info
        env_info = renderer.get_env_info()
        print(f"✅ KodiscRenderer environment: {env_info}")
        
        return True
    except Exception as e:
        print(f"❌ KodiscRenderer test error: {e}")
        return False

def test_validation_service():
    """Test ValidationService functionality"""
    print("🔍 Testing ValidationService...")
    try:
        from backend.services.validation_service import UnifiedValidationService
        validator = UnifiedValidationService()
        
        # Test with simple valid code
        test_code = """from manim import *
class TestScene(Scene):
    def construct(self):
        text = Text("Hello World")
        self.add(text)
        self.wait(1)"""
        
        result = validator.validate_and_fix_manim_code(test_code)
        if result.is_valid:
            print("✅ ValidationService test passed")
        else:
            print(f"❌ ValidationService test failed: {result.issues}")
            return False
        
        return True
    except Exception as e:
        print(f"❌ ValidationService test error: {e}")
        return False

def test_video_generation():
    """Test video generation endpoint"""
    print("🔍 Testing video generation...")
    try:
        # Test with a simple prompt
        payload = {
            "prompt": "Create a simple animation showing a circle",
            "user_id": "test_user_123"
        }
        
        response = requests.post(
            'http://localhost:5005/api/generate',
            json=payload,
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Video generation test passed: {data.get('success', False)}")
            return True
        else:
            print(f"❌ Video generation test failed: {response.status_code}")
            print(f"Response: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Video generation test error: {e}")
        return False

def test_manim_rendering():
    """Test Manim rendering with a simple scene"""
    print("🔍 Testing Manim rendering...")
    try:
        from backend.kodisc_renderer import KodiscRenderer
        renderer = KodiscRenderer()
        
        # Create a simple test scene
        test_code = """from manim import *
class SimpleTest(Scene):
    def construct(self):
        circle = Circle(radius=1, color=BLUE)
        self.play(Create(circle))
        self.wait(1)
        self.play(FadeOut(circle))
        self.wait(1)"""
        
        # Render the scene
        output_path = renderer.render_scene(test_code, "simple_test")
        
        if output_path and Path(output_path).exists():
            print(f"✅ Manim rendering test passed: {output_path}")
            return True
        else:
            print("❌ Manim rendering test failed: no output file")
            return False
    except Exception as e:
        print(f"❌ Manim rendering test error: {e}")
        return False

def test_latex_processing():
    """Test LaTeX processing capabilities"""
    print("🔍 Testing LaTeX processing...")
    try:
        from backend.services.validation_service import UnifiedValidationService
        validator = UnifiedValidationService()
        
        # Test with LaTeX code
        latex_code = """from manim import *
class LatexTest(Scene):
    def construct(self):
        formula = MathTex(r"\\int_{0}^{1} x^2 dx = \\frac{1}{3}")
        self.add(formula)
        self.wait(1)"""
        
        result = validator.validate_and_fix_manim_code(latex_code)
        if result.is_valid:
            print("✅ LaTeX processing test passed")
            return True
        else:
            print(f"❌ LaTeX processing test failed: {result.issues}")
            return False
    except Exception as e:
        print(f"❌ LaTeX processing test error: {e}")
        return False

def test_error_handling():
    """Test error handling capabilities"""
    print("🔍 Testing error handling...")
    try:
        from backend.services.validation_service import UnifiedValidationService
        validator = UnifiedValidationService()
        
        # Test with invalid code
        invalid_code = """from manim import *
class InvalidTest(Scene):
    def construct(self):
        # Missing closing parenthesis
        text = Text("Hello World"
        self.add(text)
        self.wait(1)"""
        
        result = validator.validate_and_fix_manim_code(invalid_code)
        if result.is_valid:
            print("✅ Error handling test passed - invalid code was fixed")
            return True
        else:
            print(f"❌ Error handling test failed: {result.issues}")
            return False
    except Exception as e:
        print(f"❌ Error handling test error: {e}")
        return False

def test_performance():
    """Test performance and resource usage"""
    print("🔍 Testing performance...")
    try:
        # Check temporary directories
        temp_dirs = ['/tmp/video_output', '/tmp/audio_output']
        for temp_dir in temp_dirs:
            temp_path = Path(temp_dir)
            if temp_path.exists():
                file_count = len(list(temp_path.rglob('*')))
                if file_count > 1000:
                    print(f"⚠️  Warning: Many files in {temp_dir}: {file_count}")
                else:
                    print(f"✅ {temp_dir} has reasonable file count: {file_count}")
        
        # Check memory usage (simplified)
        import psutil
        process = psutil.Process()
        memory_mb = process.memory_info().rss / 1024 / 1024
        print(f"✅ Memory usage: {memory_mb:.1f} MB")
        
        return True
    except Exception as e:
        print(f"❌ Performance test error: {e}")
        return False

def run_comprehensive_test():
    """Run all tests and generate a comprehensive report"""
    print("🚀 Starting Comprehensive Video Generation Pipeline Test")
    print("=" * 60)
    
    tests = [
        ("Backend Health", test_backend_health),
        ("KodiscRenderer", test_kodisc_renderer),
        ("ValidationService", test_validation_service),
        ("LaTeX Processing", test_latex_processing),
        ("Error Handling", test_error_handling),
        ("Manim Rendering", test_manim_rendering),
        ("Performance", test_performance),
        ("Video Generation", test_video_generation),
    ]
    
    results = {}
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n📋 Running {test_name} test...")
        try:
            start_time = time.time()
            success = test_func()
            end_time = time.time()
            
            results[test_name] = {
                'success': success,
                'duration': end_time - start_time,
                'error': None
            }
            
            if success:
                passed += 1
                print(f"✅ {test_name} test passed ({results[test_name]['duration']:.2f}s)")
            else:
                print(f"❌ {test_name} test failed ({results[test_name]['duration']:.2f}s)")
                
        except Exception as e:
            results[test_name] = {
                'success': False,
                'duration': 0,
                'error': str(e)
            }
            print(f"❌ {test_name} test error: {e}")
    
    # Generate report
    print(f"\n📊 Test Results Summary")
    print("=" * 60)
    print(f"Total Tests: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {total - passed}")
    print(f"Success Rate: {(passed/total)*100:.1f}%")
    
    if passed == total:
        print("\n🎉 ALL TESTS PASSED! Video generation pipeline is working correctly.")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed. Please check the issues above.")
    
    # Save detailed report
    report = {
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
        'summary': {
            'total_tests': total,
            'passed_tests': passed,
            'failed_tests': total - passed,
            'success_rate': (passed/total)*100
        },
        'results': results
    }
    
    report_file = Path("video_generation_test_report.json")
    with open(report_file, 'w') as f:
        json.dump(report, f, indent=2, default=str)
    
    print(f"\n📄 Detailed report saved to: {report_file}")
    
    return passed == total

if __name__ == "__main__":
    success = run_comprehensive_test()
    sys.exit(0 if success else 1)
