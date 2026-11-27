#!/usr/bin/env python3
"""
Comprehensive test suite for multi-language support system.

This test suite validates all aspects of the multi-language support
implementation including text rendering, TTS integration, and LaTeX support.

Tests cover:
- Task 9.1: International text rendering support
- Task 9.2: Multi-language TTS integration
- Task 9.3: LaTeX multi-language support
- Requirements 10.1, 10.2, 10.3, 10.4, 10.5
"""

import unittest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import sys
import os

# Add backend to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

try:
    from multi_language_support import MultiLanguageSupport, LanguageConfig, multi_language_support
    from tts_integration import MultiLanguageTTSIntegration, TTSRequest, TTSResult, tts_integration
    from kodisc_renderer import KodiscRenderer
except ImportError as e:
    print(f"Import error: {e}")
    print("Make sure you're running this from the project root directory")
    sys.exit(1)

class TestMultiLanguageSupport(unittest.TestCase):
    """Test the MultiLanguageSupport class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.ml_support = MultiLanguageSupport()
    
    def test_language_config_initialization(self):
        """Test that language configurations are properly initialized."""
        # Test English (default)
        en_config = self.ml_support.get_language_config('en')
        self.assertEqual(en_config.code, 'en')
        self.assertEqual(en_config.direction, 'ltr')
        self.assertEqual(en_config.font_family, 'Arial')
        
        # Test Arabic (RTL)
        ar_config = self.ml_support.get_language_config('ar')
        self.assertEqual(ar_config.code, 'ar')
        self.assertEqual(ar_config.direction, 'rtl')
        self.assertTrue(ar_config.requires_special_handling)
        
        # Test Chinese (CJK)
        zh_config = self.ml_support.get_language_config('zh')
        self.assertEqual(zh_config.code, 'zh')
        self.assertEqual(zh_config.direction, 'ltr')
        self.assertTrue(zh_config.requires_special_handling)
        
        # Test fallback for unknown language
        unknown_config = self.ml_support.get_language_config('xyz')
        self.assertEqual(unknown_config.code, 'en')  # Should fallback to English
    
    def test_text_direction_detection(self):
        """Test text direction detection for various languages."""
        # Test LTR text
        self.assertEqual(self.ml_support.detect_text_direction("Hello world"), 'ltr')
        self.assertEqual(self.ml_support.detect_text_direction("Bonjour le monde", 'fr'), 'ltr')
        
        # Test RTL text
        self.assertEqual(self.ml_support.detect_text_direction("مرحبا بالعالم"), 'rtl')
        self.assertEqual(self.ml_support.detect_text_direction("שלום עולם"), 'rtl')
        
        # Test with language hint
        self.assertEqual(self.ml_support.detect_text_direction("Hello", 'ar'), 'rtl')
    
    def test_optimal_font_selection(self):
        """Test optimal font selection for different languages and text content."""
        # Test English
        font = self.ml_support.get_optimal_font('en', "Hello world")
        self.assertEqual(font, 'Arial')
        
        # Test Arabic text
        font = self.ml_support.get_optimal_font('ar', "مرحبا")
        self.assertEqual(font, 'Noto Sans Arabic')
        
        # Test Chinese text
        font = self.ml_support.get_optimal_font('zh', "你好世界")
        self.assertEqual(font, 'Noto Sans CJK SC')
        
        # Test Japanese text
        font = self.ml_support.get_optimal_font('ja', "こんにちは")
        self.assertEqual(font, 'Noto Sans CJK JP')
        
        # Test Hindi text
        font = self.ml_support.get_optimal_font('hi', "नमस्ते")
        self.assertEqual(font, 'Noto Sans Devanagari')
    
    def test_text_scaling_calculation(self):
        """Test text scaling calculation for different languages."""
        # Test English (baseline)
        scale, line_spacing = self.ml_support.calculate_text_scaling('en')
        self.assertEqual(scale, 1.0)
        self.assertEqual(line_spacing, 1.0)
        
        # Test German (longer words)
        scale, line_spacing = self.ml_support.calculate_text_scaling('de')
        self.assertEqual(scale, 1.15)
        
        # Test Arabic (needs more spacing)
        scale, line_spacing = self.ml_support.calculate_text_scaling('ar')
        self.assertEqual(scale, 1.2)
        self.assertEqual(line_spacing, 1.3)
        
        # Test Chinese (compact characters)
        scale, line_spacing = self.ml_support.calculate_text_scaling('zh')
        self.assertEqual(scale, 0.9)
        self.assertEqual(line_spacing, 1.4)
    
    def test_rtl_text_direction_application(self):
        """Test RTL text direction application to Manim code."""
        sample_code = '''
        title = Text("مرحبا", font_size=48)
        content = VGroup(
            Text("السطر الأول"),
            Text("السطر الثاني")
        ).arrange(DOWN, aligned_edge=LEFT)
        '''
        
        result = self.ml_support.apply_text_direction_to_manim_code(sample_code, 'ar')
        
        # Check that RTL direction is added
        self.assertIn('text_direction="rtl"', result)
        # Check that LEFT alignment is changed to RIGHT
        self.assertIn('aligned_edge=RIGHT', result)
    
    def test_manim_text_rendering_enhancement(self):
        """Test enhancement of Manim code for international text rendering."""
        sample_code = '''
        title = Text("Bonjour le monde")
        formula = MathTex(r"\\int_0^1 x^2 dx")
        '''
        
        result = self.ml_support.enhance_manim_text_rendering(sample_code, 'fr')
        
        # Check that font information is added
        self.assertIn('font=', result)
        # Check that font size is adjusted
        self.assertIn('font_size=', result)
    
    def test_latex_multi_language_template(self):
        """Test LaTeX template creation for multi-language support."""
        # Test English template
        template = self.ml_support.create_latex_multi_language_template('en')
        self.assertIn('\\usepackage[english]{babel}', template)
        
        # Test Arabic template
        template = self.ml_support.create_latex_multi_language_template('ar')
        self.assertIn('\\usepackage{bidi}', template)
        self.assertIn('\\usepackage[arabic]{babel}', template)
        
        # Test Chinese template
        template = self.ml_support.create_latex_multi_language_template('zh')
        self.assertIn('\\usepackage{xeCJK}', template)
    
    def test_layout_adjustment_for_language(self):
        """Test layout adjustment for different languages."""
        # Mock elements
        elements = [
            {'position': {'x': 1.0}, 'spacing': 1.0, 'alignment': 'left'},
            {'position': {'x': -1.0}, 'spacing': 1.0, 'alignment': 'right'}
        ]
        
        # Test RTL adjustment
        adjusted = self.ml_support.adjust_layout_for_language(elements, 'ar')
        
        # Check that positions are mirrored for RTL
        self.assertEqual(adjusted[0]['position']['x'], -1.0)  # Mirrored
        self.assertEqual(adjusted[1]['position']['x'], 1.0)   # Mirrored
        
        # Check that alignments are swapped
        self.assertEqual(adjusted[0]['alignment'], 'right')
        self.assertEqual(adjusted[1]['alignment'], 'left')
    
    def test_language_support_validation(self):
        """Test validation of language support features."""
        # Test English
        support = self.ml_support.validate_language_support('en')
        self.assertTrue(support['text_rendering'])
        self.assertFalse(support['rtl_support'])
        
        # Test Arabic
        support = self.ml_support.validate_language_support('ar')
        self.assertTrue(support['text_rendering'])
        self.assertTrue(support['rtl_support'])
        self.assertTrue(support['complex_script'])
        
        # Test Chinese
        support = self.ml_support.validate_language_support('zh')
        self.assertTrue(support['text_rendering'])
        self.assertFalse(support['rtl_support'])
        self.assertTrue(support['complex_script'])

class TestTTSIntegration(unittest.TestCase):
    """Test the TTS integration system."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.tts_integration = MultiLanguageTTSIntegration(cache_dir=self.temp_dir)
    
    def tearDown(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_language_detection(self):
        """Test automatic language detection from text."""
        # Test English
        lang = self.tts_integration.detect_language("Hello world, how are you?")
        self.assertEqual(lang, 'en')
        
        # Test Spanish
        lang = self.tts_integration.detect_language("Hola mundo, ¿cómo estás?")
        self.assertEqual(lang, 'es')
        
        # Test Arabic script
        lang = self.tts_integration.detect_language("مرحبا بالعالم")
        self.assertEqual(lang, 'ar')
        
        # Test Chinese characters
        lang = self.tts_integration.detect_language("你好世界")
        self.assertEqual(lang, 'zh')
    
    def test_provider_selection(self):
        """Test TTS provider selection for different languages."""
        # Mock available providers
        mock_provider = Mock()
        mock_provider.name = "Mock TTS"
        mock_provider.is_available.return_value = True
        mock_provider.supports_language.return_value = True
        
        self.tts_integration.available_providers = [mock_provider]
        
        provider = self.tts_integration.select_best_provider('en')
        self.assertIsNotNone(provider)
        self.assertEqual(provider.name, "Mock TTS")
    
    def test_voice_parameter_optimization(self):
        """Test voice parameter optimization for different languages and text."""
        # Test English text
        params = self.tts_integration.optimize_voice_parameters("Hello world", 'en')
        self.assertIn('speaking_rate', params)
        self.assertIn('pitch', params)
        self.assertIn('volume_gain_db', params)
        
        # Test complex German text (should be slower)
        params = self.tts_integration.optimize_voice_parameters(
            "Donaudampfschifffahrtsgesellschaftskapitän", 'de'
        )
        self.assertLess(params['speaking_rate'], 1.0)
        
        # Test Chinese text (tonal language, higher pitch)
        params = self.tts_integration.optimize_voice_parameters("你好世界", 'zh')
        self.assertGreater(params['pitch'], 0.0)
    
    @patch('subprocess.run')
    def test_espeak_tts_generation(self, mock_subprocess):
        """Test eSpeak TTS generation."""
        # Mock successful eSpeak execution
        mock_subprocess.return_value.returncode = 0
        
        # Mock file existence
        with patch('pathlib.Path.exists', return_value=True):
            from tts_integration import EspeakTTSProvider
            provider = EspeakTTSProvider()
            provider.available = True
            
            request = TTSRequest(
                text="Hello world",
                language_code="en",
                speaking_rate=1.0,
                pitch=0.0,
                volume_gain_db=0.0
            )
            
            result = provider.generate_speech(request)
            self.assertTrue(result.success)
            self.assertIsNotNone(result.audio_path)
    
    def test_cache_functionality(self):
        """Test TTS caching functionality."""
        # Test cache key generation
        request = TTSRequest(
            text="Hello world",
            language_code="en"
        )
        
        cache_key = self.tts_integration._get_cache_key(request)
        self.assertIsInstance(cache_key, str)
        self.assertEqual(len(cache_key), 32)  # MD5 hash length
        
        # Test that same request generates same cache key
        cache_key2 = self.tts_integration._get_cache_key(request)
        self.assertEqual(cache_key, cache_key2)
        
        # Test that different request generates different cache key
        request2 = TTSRequest(
            text="Different text",
            language_code="en"
        )
        cache_key3 = self.tts_integration._get_cache_key(request2)
        self.assertNotEqual(cache_key, cache_key3)
    
    def test_supported_languages(self):
        """Test getting supported languages across providers."""
        languages = self.tts_integration.get_supported_languages()
        self.assertIsInstance(languages, list)
        # Should at least support English even with no providers
        # (This test might need adjustment based on actual provider availability)
    
    def test_provider_info(self):
        """Test getting TTS provider information."""
        info = self.tts_integration.get_provider_info()
        self.assertIn('available_providers', info)
        self.assertIn('total_supported_languages', info)
        self.assertIn('cache_enabled', info)
        self.assertIn('cache_dir', info)

class TestKodiscRendererMultiLanguage(unittest.TestCase):
    """Test multi-language integration in KodiscRenderer."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.renderer = KodiscRenderer(output_dir=self.temp_dir)
    
    def tearDown(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_multi_language_code_sanitization(self):
        """Test that multi-language support is applied during code sanitization."""
        sample_code = '''
        class TestScene(Scene):
            def construct(self):
                title = Text("Bonjour le monde")
                self.add(title)
        '''
        
        # Test French language processing
        result = self.renderer._sanitize_generated_code(sample_code, language='fr')
        
        # The result should be enhanced with multi-language support
        self.assertIsInstance(result, str)
        self.assertIn('Text', result)
    
    @patch('backend.tts_integration.tts_integration')
    def test_tts_audio_generation(self, mock_tts):
        """Test TTS audio generation through renderer."""
        # Mock successful TTS result
        mock_result = TTSResult(
            success=True,
            audio_path="/tmp/test_audio.mp3",
            duration=5.0,
            voice_used="en-US-Standard-A"
        )
        mock_tts.generate_speech.return_value = mock_result
        
        # Test TTS generation
        result = self.renderer.generate_tts_audio(
            text="Hello world",
            language_code="en"
        )
        
        # Verify TTS was called
        mock_tts.generate_speech.assert_called_once()
        
        # Check result
        self.assertIsNotNone(result)
    
    def test_tts_supported_languages(self):
        """Test getting TTS supported languages through renderer."""
        languages = self.renderer.get_tts_supported_languages()
        self.assertIsInstance(languages, list)
        self.assertIn('en', languages)  # Should at least support English
    
    def test_tts_provider_info(self):
        """Test getting TTS provider info through renderer."""
        info = self.renderer.get_tts_provider_info()
        self.assertIsInstance(info, dict)
        self.assertIn('available_providers', info)

class TestIntegrationScenarios(unittest.TestCase):
    """Test complete integration scenarios."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.renderer = KodiscRenderer(output_dir=self.temp_dir)
    
    def tearDown(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_arabic_scene_rendering(self):
        """Test rendering a scene with Arabic text."""
        arabic_code = '''
        class ArabicScene(Scene):
            def construct(self):
                title = Text("مرحبا بالعالم", font_size=48)
                subtitle = Text("هذا مثال على النص العربي", font_size=36)
                
                title.to_edge(UP, buff=0.8)
                subtitle.next_to(title, DOWN, buff=1.0)
                
                self.add(title, subtitle)
                self.wait(2)
        '''
        
        # Test Arabic language processing
        result = self.renderer._sanitize_generated_code(arabic_code, language='ar')
        
        # Should contain RTL direction handling
        self.assertIn('text_direction="rtl"', result)
        # Should have proper font selection
        self.assertIn('font=', result)
    
    def test_chinese_mathematical_content(self):
        """Test rendering mathematical content with Chinese interface."""
        chinese_math_code = '''
        class ChineseMathScene(Scene):
            def construct(self):
                title = Text("数学公式示例", font_size=48)
                formula = MathTex(r"\\int_0^1 x^2 dx = \\frac{1}{3}")
                explanation = Text("这是一个积分的例子", font_size=36)
                
                title.to_edge(UP, buff=0.8)
                formula.next_to(title, DOWN, buff=1.0)
                explanation.next_to(formula, DOWN, buff=1.0)
                
                self.add(title, formula, explanation)
                self.wait(3)
        '''
        
        # Test Chinese language processing
        result = self.renderer._sanitize_generated_code(chinese_math_code, language='zh')
        
        # Should have proper font selection for Chinese text
        self.assertIn('font=', result)
        # Mathematical content should be preserved
        self.assertIn('MathTex', result)
    
    def test_multilingual_layout_adjustment(self):
        """Test layout adjustment for different text lengths in various languages."""
        # Test with German (longer words)
        german_code = '''
        class GermanScene(Scene):
            def construct(self):
                title = Text("Differentialgleichungen", font_size=48)
                subtitle = Text("Mathematische Grundlagen", font_size=36)
                
                title.to_edge(UP, buff=0.8)
                subtitle.next_to(title, DOWN, buff=1.0)
                
                self.add(title, subtitle)
        '''
        
        result = self.renderer._sanitize_generated_code(german_code, language='de')
        
        # Should have appropriate font size scaling for longer German words
        self.assertIn('font_size=', result)

def run_comprehensive_tests():
    """Run all multi-language support tests."""
    print("Running comprehensive multi-language support tests...")
    
    # Create test suite
    test_suite = unittest.TestSuite()
    
    # Add all test classes
    test_classes = [
        TestMultiLanguageSupport,
        TestTTSIntegration,
        TestKodiscRendererMultiLanguage,
        TestIntegrationScenarios
    ]
    
    for test_class in test_classes:
        tests = unittest.TestLoader().loadTestsFromTestCase(test_class)
        test_suite.addTests(tests)
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # Print summary
    print(f"\n{'='*60}")
    print(f"Multi-Language Support Test Summary")
    print(f"{'='*60}")
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Success rate: {((result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100):.1f}%")
    
    if result.failures:
        print(f"\nFailures:")
        for test, traceback in result.failures:
            print(f"- {test}: {traceback.split('AssertionError: ')[-1].split('\\n')[0]}")
    
    if result.errors:
        print(f"\nErrors:")
        for test, traceback in result.errors:
            print(f"- {test}: {traceback.split('\\n')[-2]}")
    
    return result.wasSuccessful()

if __name__ == '__main__':
    success = run_comprehensive_tests()
    sys.exit(0 if success else 1)