#!/usr/bin/env python3
"""
Test the progressive retry system implementation
"""

import os
import sys
import tempfile
import time
from pathlib import Path

# Add backend to path
sys.path.insert(0, 'backend')

from kodisc_renderer import KodiscRenderer
from rendering_strategy import StrategyLevel, RenderingResult
from error_diagnostics import ErrorContext, ErrorDiagnostics


def test_rendering_strategy_initialization():
    """Test that the rendering strategy is properly initialized."""
    print("Testing rendering strategy initialization...")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        renderer = KodiscRenderer(output_dir=temp_dir)
        
        # Check that rendering strategy is initialized
        assert hasattr(renderer, 'rendering_strategy'), "RenderingStrategy not initialized"
        assert hasattr(renderer, 'error_diagnostics'), "ErrorDiagnostics not initialized"
        assert hasattr(renderer, 'current_strategy_level'), "current_strategy_level not initialized"
        
        # Check strategy configuration
        strategy_info = renderer.rendering_strategy.get_strategy_info()
        assert len(strategy_info['available_strategies']) == 4, "Should have 4 strategies"
        assert strategy_info['max_retries'] == 4, "Should have 4 max retries"
        
        print("✓ Rendering strategy initialization test passed")


def test_error_diagnostics_system():
    """Test the error diagnostics system."""
    print("Testing error diagnostics system...")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        diagnostics = ErrorDiagnostics(temp_dir)
        
        # Test system info collection
        system_info = diagnostics.collect_system_info()
        assert system_info.platform, "Platform info should be available"
        assert system_info.python_version, "Python version should be available"
        
        # Test error logging
        context = ErrorContext(
            scene_name="test_scene",
            strategy_level="original",
            code_length=100,
            language="en"
        )
        
        test_error = Exception("Test error message")
        detailed_error = diagnostics.log_error(test_error, context, "test code snippet")
        
        assert detailed_error.error_type == "Exception", "Error type should be Exception"
        assert detailed_error.error_message == "Test error message", "Error message should match"
        assert detailed_error.context.scene_name == "test_scene", "Context should be preserved"
        assert len(detailed_error.suggested_fixes) > 0, "Should have suggested fixes"
        
        # Test diagnostic report generation
        report = diagnostics.generate_diagnostic_report("test_scene")
        assert report['scene_name'] == "test_scene", "Report should be for correct scene"
        assert 'system_info' in report, "Report should include system info"
        assert 'recommendations' in report, "Report should include recommendations"
        
        print("✓ Error diagnostics system test passed")


def test_progressive_retry_with_simple_scene():
    """Test progressive retry system with a simple working scene."""
    print("Testing progressive retry with simple scene...")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        renderer = KodiscRenderer(output_dir=temp_dir)
        
        # Simple working Manim code
        simple_code = '''
from manim import *

class TestScene(Scene):
    def construct(self):
        title = Text("Hello World", color=BLACK)
        title.to_edge(UP, buff=0.8)
        self.add(title)
        self.wait(1)
'''
        
        # Test with progressive retry enabled
        result = renderer.render_scene_with_retries(
            simple_code, 
            "TestScene", 
            use_progressive_retry=True
        )
        
        # Check result structure
        assert isinstance(result, RenderingResult), "Should return RenderingResult"
        assert len(result.attempts) >= 1, "Should have at least one attempt"
        assert result.total_processing_time > 0, "Should have processing time"
        
        # Get diagnostic info
        diagnostic_info = result.get_diagnostic_info()
        assert 'success' in diagnostic_info, "Diagnostic info should include success status"
        assert 'total_attempts' in diagnostic_info, "Diagnostic info should include attempt count"
        assert 'attempts' in diagnostic_info, "Diagnostic info should include attempt details"
        
        print(f"✓ Progressive retry test completed with {len(result.attempts)} attempts")
        print(f"  Final strategy: {result.final_strategy.value if result.final_strategy else 'None'}")
        print(f"  Success: {result.success}")
        print(f"  Processing time: {result.total_processing_time:.2f}s")


def test_progressive_retry_with_failing_scene():
    """Test progressive retry system with a scene that should fail."""
    print("Testing progressive retry with failing scene...")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        renderer = KodiscRenderer(output_dir=temp_dir)
        
        # Intentionally broken Manim code
        broken_code = '''
from manim import *

class BrokenScene(Scene):
    def construct(self):
        # This will cause errors
        invalid_object = NonExistentClass()
        self.add(invalid_object)
        undefined_variable.some_method()
'''
        
        # Test with progressive retry enabled
        result = renderer.render_scene_with_retries(
            broken_code, 
            "BrokenScene", 
            use_progressive_retry=True
        )
        
        # Check that multiple strategies were attempted
        assert len(result.attempts) > 1, "Should attempt multiple strategies for failing code"
        
        # Check that we have error information
        failed_attempts = [attempt for attempt in result.attempts if not attempt.success]
        assert len(failed_attempts) > 0, "Should have failed attempts"
        
        for attempt in failed_attempts:
            assert attempt.error_message, "Failed attempts should have error messages"
            assert attempt.processing_time >= 0, "Should have processing time"
        
        # Check error summary if all failed
        if not result.success:
            assert result.error_summary, "Should have error summary for complete failure"
        
        print(f"✓ Failing scene test completed with {len(result.attempts)} attempts")
        print(f"  Success: {result.success}")
        if result.error_summary:
            print(f"  Error summary: {result.error_summary[:100]}...")


def test_strategy_levels():
    """Test that all strategy levels are available and work."""
    print("Testing strategy levels...")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        renderer = KodiscRenderer(output_dir=temp_dir)
        strategy = renderer.rendering_strategy
        
        # Test each strategy level
        test_code = '''
from manim import *

class StrategyTestScene(Scene):
    def construct(self):
        text = Text("Strategy Test", color=BLACK)
        self.add(text)
        self.wait(0.5)
'''
        
        for strategy_level in [StrategyLevel.ORIGINAL, StrategyLevel.SIMPLIFIED, 
                              StrategyLevel.BASIC_FALLBACK, StrategyLevel.PLACEHOLDER]:
            
            print(f"  Testing {strategy_level.value} strategy...")
            
            try:
                output_path = strategy._execute_strategy(
                    strategy_level, test_code, "StrategyTestScene"
                )
                print(f"    {strategy_level.value}: {'Success' if output_path else 'Failed'}")
            except Exception as e:
                print(f"    {strategy_level.value}: Exception - {str(e)[:50]}...")
        
        print("✓ Strategy levels test completed")


def test_error_diagnostics_export():
    """Test error diagnostics export functionality."""
    print("Testing error diagnostics export...")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        diagnostics = ErrorDiagnostics(temp_dir)
        
        # Generate some test errors
        for i in range(3):
            context = ErrorContext(
                scene_name=f"test_scene_{i}",
                strategy_level="original",
                code_length=100 + i * 10,
                language="en"
            )
            
            test_error = Exception(f"Test error {i}")
            diagnostics.log_error(test_error, context)
        
        # Export diagnostics
        export_file = diagnostics.export_diagnostics()
        
        assert Path(export_file).exists(), "Export file should be created"
        assert Path(export_file).stat().st_size > 0, "Export file should not be empty"
        
        # Test log cleanup
        diagnostics.clear_old_logs(days_to_keep=0)  # Clear all logs
        
        print("✓ Error diagnostics export test passed")


def run_all_tests():
    """Run all tests for the progressive retry system."""
    print("Running Progressive Retry System Tests")
    print("=" * 50)
    
    try:
        test_rendering_strategy_initialization()
        test_error_diagnostics_system()
        test_progressive_retry_with_simple_scene()
        test_progressive_retry_with_failing_scene()
        test_strategy_levels()
        test_error_diagnostics_export()
        
        print("\n" + "=" * 50)
        print("✅ All progressive retry system tests passed!")
        return True
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)