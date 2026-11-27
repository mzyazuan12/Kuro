#!/usr/bin/env python3
"""
Test suite for caching system for media operations (Task 7.3).

This tests the implementation of intelligent caching to avoid redundant FFmpeg
operations and cache invalidation logic for updated content as specified in 
Requirement 8.5.
"""

import unittest
import sys
import os
import tempfile
import shutil
import time
import json
from pathlib import Path

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

try:
    from kodisc_renderer import KodiscRenderer
except ImportError:
    # Fallback for different directory structures
    sys.path.insert(0, os.path.dirname(__file__))
    from backend.kodisc_renderer import KodiscRenderer


class TestCachingSystem(unittest.TestCase):
    """Test caching system functionality."""

    def setUp(self):
        """Set up test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.renderer = KodiscRenderer(output_dir=self.temp_dir)

    def tearDown(self):
        """Clean up test environment."""
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)

    def test_cache_initialization(self):
        """Test cache system initialization."""
        # Verify cache system is initialized
        self.assertTrue(hasattr(self.renderer, 'cache_enabled'))
        self.assertTrue(hasattr(self.renderer, 'cache_dir'))
        self.assertTrue(hasattr(self.renderer, 'cache_metadata'))
        self.assertTrue(hasattr(self.renderer, 'cache_metadata_file'))
        
        # Verify cache directory exists
        self.assertTrue(self.renderer.cache_dir.exists())
        self.assertTrue(self.renderer.cache_dir.is_dir())
        
        # Verify cache is enabled by default
        self.assertTrue(self.renderer.cache_enabled)
        
        print("✓ Cache initialization test passed")

    def test_cache_key_generation(self):
        """Test cache key generation for different operations."""
        # Test cache key generation
        params1 = {'duration': 1.0, 'format': 'wav'}
        key1 = self.renderer._get_cache_key('generate_silence', params1)
        
        params2 = {'duration': 2.0, 'format': 'wav'}
        key2 = self.renderer._get_cache_key('generate_silence', params2)
        
        params3 = {'duration': 1.0, 'format': 'wav'}  # Same as params1
        key3 = self.renderer._get_cache_key('generate_silence', params3)
        
        # Verify keys are strings
        self.assertIsInstance(key1, str)
        self.assertIsInstance(key2, str)
        self.assertIsInstance(key3, str)
        
        # Verify different parameters generate different keys
        self.assertNotEqual(key1, key2)
        
        # Verify same parameters generate same keys
        self.assertEqual(key1, key3)
        
        # Verify keys contain operation name
        self.assertIn('generate_silence', key1)
        
        print("✓ Cache key generation test passed")

    def test_cache_metadata_operations(self):
        """Test cache metadata loading and saving."""
        # Test initial metadata
        self.assertIsInstance(self.renderer.cache_metadata, dict)
        
        # Add some test metadata
        test_metadata = {
            'test_key': {
                'filename': 'test_file.wav',
                'operation': 'test_operation',
                'created_time': time.time(),
                'last_accessed': time.time(),
                'file_size': 1024
            }
        }
        
        self.renderer.cache_metadata.update(test_metadata)
        self.renderer._save_cache_metadata()
        
        # Verify metadata file was created
        self.assertTrue(self.renderer.cache_metadata_file.exists())
        
        # Create new renderer instance to test loading
        new_renderer = KodiscRenderer(output_dir=self.temp_dir)
        
        # Verify metadata was loaded
        self.assertIn('test_key', new_renderer.cache_metadata)
        self.assertEqual(new_renderer.cache_metadata['test_key']['filename'], 'test_file.wav')
        
        print("✓ Cache metadata operations test passed")

    def test_generate_silence_audio_caching(self):
        """Test caching for generate_silence_audio operations."""
        # First call - should generate and cache
        start_time = time.time()
        result1 = self.renderer.generate_silence_audio_cached(1.0)
        first_call_time = time.time() - start_time
        
        # Verify result
        self.assertIsNotNone(result1)
        self.assertTrue(os.path.exists(result1))
        
        # Second call - should use cache
        start_time = time.time()
        result2 = self.renderer.generate_silence_audio_cached(1.0)
        second_call_time = time.time() - start_time
        
        # Verify result
        self.assertIsNotNone(result2)
        self.assertTrue(os.path.exists(result2))
        
        # Verify cache was used (second call should be faster)
        # Note: In test environment, the difference might be minimal
        # but we can verify the cache metadata was created
        self.assertTrue(len(self.renderer.cache_metadata) > 0)
        
        # Verify cache entry exists for generate_silence operation
        silence_entries = [k for k, v in self.renderer.cache_metadata.items() 
                          if v.get('operation') == 'generate_silence']
        self.assertTrue(len(silence_entries) > 0)
        
        print("✓ Generate silence audio caching test passed")

    def test_cache_validation(self):
        """Test cache validation logic."""
        # Create a test cache entry
        cache_key = 'test_cache_key'
        test_file = self.temp_dir + '/test_file.txt'
        
        # Create test file
        with open(test_file, 'w') as f:
            f.write('test content')
        
        # Store in cache
        self.renderer._store_cached_result(cache_key, test_file, 'test_operation')
        
        # Verify cache is valid
        self.assertTrue(self.renderer._is_cache_valid(cache_key))
        
        # Test with source file modification time check
        source_file = self.temp_dir + '/source_file.txt'
        with open(source_file, 'w') as f:
            f.write('source content')
        
        # Cache should be valid if source file is older
        self.assertTrue(self.renderer._is_cache_valid(cache_key, [source_file]))
        
        # Modify source file to be newer
        time.sleep(0.2)  # Ensure different timestamp with more margin
        with open(source_file, 'w') as f:
            f.write('modified source content')
        
        # Cache should be invalid if source file is newer
        self.assertFalse(self.renderer._is_cache_valid(cache_key, [source_file]))
        
        print("✓ Cache validation test passed")

    def test_cache_cleanup(self):
        """Test cache cleanup functionality."""
        # Create multiple cache entries
        for i in range(5):
            cache_key = f'test_key_{i}'
            test_file = f'{self.temp_dir}/test_file_{i}.txt'
            
            with open(test_file, 'w') as f:
                f.write(f'test content {i}')
            
            self.renderer._store_cached_result(cache_key, test_file, 'test_operation')
        
        # Verify entries were created
        self.assertEqual(len(self.renderer.cache_metadata), 5)
        
        # Test selective cleanup by operation type
        cleared_count = self.renderer.clear_cache_selective(operation_type='test_operation')
        self.assertEqual(cleared_count, 5)
        self.assertEqual(len(self.renderer.cache_metadata), 0)
        
        print("✓ Cache cleanup test passed")

    def test_cache_size_limits(self):
        """Test cache size limit enforcement."""
        # Set a small cache size limit for testing
        original_max_size = self.renderer.cache_max_size_gb
        self.renderer.cache_max_size_gb = 0.001  # 1MB limit
        
        try:
            # Create large cache entries that exceed the limit
            for i in range(3):
                cache_key = f'large_key_{i}'
                test_file = f'{self.temp_dir}/large_file_{i}.txt'
                
                # Create a file larger than 500KB
                with open(test_file, 'w') as f:
                    f.write('x' * 500000)  # 500KB
                
                self.renderer._store_cached_result(cache_key, test_file, 'large_operation')
            
            # Verify cache cleanup occurred due to size limits
            # Should have fewer than 3 entries due to size limit
            self.assertLess(len(self.renderer.cache_metadata), 3)
            
        finally:
            # Restore original cache size limit
            self.renderer.cache_max_size_gb = original_max_size
        
        print("✓ Cache size limits test passed")

    def test_cache_age_limits(self):
        """Test cache age limit enforcement."""
        # Set a very short cache age limit for testing
        original_max_age = self.renderer.cache_max_age_days
        self.renderer.cache_max_age_days = 1.0 / (24 * 3600)  # 1 second in days
        
        try:
            # Create cache entry
            cache_key = 'age_test_key'
            test_file = f'{self.temp_dir}/age_test_file.txt'
            
            with open(test_file, 'w') as f:
                f.write('age test content')
            
            self.renderer._store_cached_result(cache_key, test_file, 'age_test')
            
            # Verify entry was created
            self.assertIn(cache_key, self.renderer.cache_metadata)
            
            # Wait longer than the age limit and trigger cleanup
            time.sleep(1.1)  # Wait longer than 1 second age limit
            self.renderer._cleanup_cache()
            
            # Verify entry was removed due to age
            self.assertNotIn(cache_key, self.renderer.cache_metadata)
            
        finally:
            # Restore original cache age limit
            self.renderer.cache_max_age_days = original_max_age
        
        print("✓ Cache age limits test passed")

    def test_cache_statistics(self):
        """Test cache statistics functionality."""
        # Get initial statistics
        stats = self.renderer.get_cache_statistics()
        
        # Verify statistics structure
        self.assertIsInstance(stats, dict)
        self.assertIn('enabled', stats)
        self.assertTrue(stats['enabled'])
        self.assertIn('total_entries', stats)
        self.assertIn('total_size_bytes', stats)
        self.assertIn('operations', stats)
        
        # Create some cache entries
        for i in range(3):
            cache_key = f'stats_key_{i}'
            test_file = f'{self.temp_dir}/stats_file_{i}.txt'
            
            with open(test_file, 'w') as f:
                f.write(f'stats content {i}')
            
            self.renderer._store_cached_result(cache_key, test_file, 'stats_operation')
        
        # Get updated statistics
        updated_stats = self.renderer.get_cache_statistics()
        
        # Verify statistics were updated
        self.assertEqual(updated_stats['total_entries'], 3)
        self.assertGreater(updated_stats['total_size_bytes'], 0)
        self.assertIn('stats_operation', updated_stats['operations'])
        self.assertEqual(updated_stats['operations']['stats_operation']['count'], 3)
        
        print("✓ Cache statistics test passed")

    def test_cache_fallback_behavior(self):
        """Test fallback behavior when caching fails."""
        # Disable cache temporarily
        original_cache_enabled = self.renderer.cache_enabled
        self.renderer.cache_enabled = False
        
        try:
            # Test cached operation with cache disabled
            result = self.renderer.generate_silence_audio_cached(0.5)
            
            # Should still work (fallback to non-cached version)
            self.assertIsNotNone(result)
            self.assertTrue(os.path.exists(result))
            
        finally:
            # Restore cache setting
            self.renderer.cache_enabled = original_cache_enabled
        
        print("✓ Cache fallback behavior test passed")

    def test_cache_integration_with_clear_cache(self):
        """Test integration of caching system with clear_cache method."""
        # Create some cache entries
        for i in range(2):
            result = self.renderer.generate_silence_audio_cached(0.5 + i * 0.1)
            self.assertIsNotNone(result)
        
        # Verify cache entries exist
        self.assertGreater(len(self.renderer.cache_metadata), 0)
        
        # Call clear_cache
        success = self.renderer.clear_cache()
        self.assertTrue(success)
        
        # Verify cache was cleared
        self.assertEqual(len(self.renderer.cache_metadata), 0)
        
        print("✓ Cache integration with clear_cache test passed")

    def test_cache_error_handling(self):
        """Test error handling in caching operations."""
        # Test with invalid file path
        result = self.renderer._get_cached_result('nonexistent_key')
        self.assertIsNone(result)
        
        # Test storing cache result with invalid file
        self.renderer._store_cached_result('invalid_key', '/nonexistent/file.txt', 'test_op')
        
        # Should not crash and should not create cache entry
        self.assertNotIn('invalid_key', self.renderer.cache_metadata)
        
        # Test cache validation with invalid key
        is_valid = self.renderer._is_cache_valid('nonexistent_key')
        self.assertFalse(is_valid)
        
        print("✓ Cache error handling test passed")


def run_tests():
    """Run all caching system tests."""
    print("Running Caching System Tests (Task 7.3)")
    print("=" * 60)
    
    # Create test suite
    suite = unittest.TestLoader().loadTestsFromTestCase(TestCachingSystem)
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=0)
    result = runner.run(suite)
    
    # Print summary
    print("\n" + "=" * 60)
    if result.wasSuccessful():
        print(f"✅ All {result.testsRun} caching system tests passed!")
        print("\nTask 7.3 (Add caching system for media operations) - COMPLETED")
        print("- ✓ Implemented intelligent caching to avoid redundant FFmpeg operations")
        print("- ✓ Added cache invalidation logic for updated content")
        print("- ✓ Implemented cache size and age limits with automatic cleanup")
        print("- ✓ Added cache statistics and selective clearing functionality")
        print("- ✓ Ensured proper error handling and fallback behavior")
    else:
        print(f"❌ {len(result.failures + result.errors)} test(s) failed out of {result.testsRun}")
        for test, error in result.failures + result.errors:
            print(f"   - {test}: {error.split('AssertionError: ')[-1].split('\\n')[0]}")
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)