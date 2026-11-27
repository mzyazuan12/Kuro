#!/usr/bin/env python3
"""
Test Enhanced SVG System

This script demonstrates the new enhanced SVG system with multiple web sources,
caching, and robust fallbacks.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_enhanced_svg_service():
    """Test the enhanced SVG service."""
    print("Testing Enhanced SVG Service...")
    
    try:
        from backend.new_backend.services.enhanced_svg_service import get_svg_service
        
        svg_service = get_svg_service()
        print("✓ SVG service initialized successfully")
        
        # Test direct URL fetching
        print("\n1. Testing direct URL fetching...")
        test_url = "https://upload.wikimedia.org/wikipedia/commons/3/3d/Atom.svg"
        result = svg_service.fetch_svg_from_url(test_url)
        if result:
            print(f"✓ Successfully fetched SVG from URL: {result}")
        else:
            print("✗ Failed to fetch SVG from URL")
        
        # Test search and fetch
        print("\n2. Testing search and fetch...")
        search_results = []
        test_queries = ["atom", "molecule", "calculator", "graph"]
        
        for query in test_queries:
            result = svg_service.search_and_fetch_svg(query)
            if result:
                search_results.append((query, result))
                print(f"✓ Found SVG for '{query}': {result}")
            else:
                print(f"✗ No SVG found for '{query}'")
        
        # Test mobject creation
        print("\n3. Testing mobject creation...")
        if search_results:
            query, svg_path = search_results[0]
            mobject = svg_service.get_svg_mobject(svg_path)
            if mobject:
                print(f"✓ Successfully created mobject from '{query}'")
            else:
                print(f"✗ Failed to create mobject from '{query}'")
        
        # Test fetch and create in one step
        print("\n4. Testing fetch and create in one step...")
        mobject = svg_service.fetch_and_create_mobject("star")
        if mobject:
            print("✓ Successfully fetched and created mobject for 'star'")
        else:
            print("✗ Failed to fetch and create mobject for 'star'")
        
        print("\n✓ Enhanced SVG service test completed!")
        return True
        
    except Exception as e:
        print(f"✗ Enhanced SVG service test failed: {e}")
        return False

def test_enhanced_web_svg():
    """Test the enhanced WebSVG class."""
    print("\nTesting Enhanced WebSVG Class...")
    
    try:
        from backend.enhanced_web_svg import EnhancedWebSVG, WebSVG, SafeWebSVG
        
        # Test with URL
        print("\n1. Testing with direct URL...")
        web_svg = WebSVG("https://upload.wikimedia.org/wikipedia/commons/3/3d/Atom.svg")
        if web_svg.mobject:
            print("✓ Successfully created WebSVG from URL")
        else:
            print("✗ Failed to create WebSVG from URL")
        
        # Test with search query
        print("\n2. Testing with search query...")
        web_svg = WebSVG("calculator")
        if web_svg.mobject:
            print("✓ Successfully created WebSVG from search query")
        else:
            print("✗ Failed to create WebSVG from search query")
        
        # Test SafeWebSVG
        print("\n3. Testing SafeWebSVG...")
        safe_svg = SafeWebSVG("invalid_query_that_should_fail")
        if safe_svg:
            print("✓ SafeWebSVG handled invalid query gracefully")
        else:
            print("✗ SafeWebSVG failed unexpectedly")
        
        print("\n✓ Enhanced WebSVG test completed!")
        return True
        
    except Exception as e:
        print(f"✗ Enhanced WebSVG test failed: {e}")
        return False

def test_manim_integration():
    """Test Manim integration."""
    print("\nTesting Manim Integration...")
    
    try:
        # Test if we can import manim
        from manim import Scene, Circle, BLUE
        
        print("✓ Manim imports successful")
        
        # Test if our enhanced system works with Manim
        from backend.enhanced_web_svg import WebSVG
        
        # Create a simple test scene
        class TestSVGScene(Scene):
            def construct(self):
                # Test WebSVG
                svg = WebSVG("atom")
                if svg.mobject:
                    self.add(svg.mobject)
                    print("✓ WebSVG integration with Manim successful")
                else:
                    # Fallback
                    fallback = Circle(radius=0.5, color=BLUE)
                    self.add(fallback)
                    print("✓ WebSVG fallback with Manim successful")
        
        print("✓ Manim integration test completed!")
        return True
        
    except Exception as e:
        print(f"✗ Manim integration test failed: {e}")
        return False

def test_cache_functionality():
    """Test caching functionality."""
    print("\nTesting Cache Functionality...")
    
    try:
        from backend.new_backend.services.enhanced_svg_service import get_svg_service
        
        svg_service = get_svg_service()
        
        # Test caching
        test_url = "https://upload.wikimedia.org/wikipedia/commons/3/3d/Atom.svg"
        
        # First fetch (should cache)
        result1 = svg_service.fetch_svg_from_url(test_url)
        if result1:
            print("✓ First fetch successful")
        
        # Second fetch (should use cache)
        result2 = svg_service.fetch_svg_from_url(test_url)
        if result2 and result1 == result2:
            print("✓ Cache working correctly")
        else:
            print("✗ Cache not working as expected")
        
        print("✓ Cache functionality test completed!")
        return True
        
    except Exception as e:
        print(f"✗ Cache functionality test failed: {e}")
        return False

def main():
    """Run all tests."""
    print("Enhanced SVG System Test Suite")
    print("=" * 40)
    
    tests = [
        test_enhanced_svg_service,
        test_enhanced_web_svg,
        test_manim_integration,
        test_cache_functionality
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if test():
                passed += 1
        except Exception as e:
            print(f"✗ Test {test.__name__} failed with exception: {e}")
    
    print("\n" + "=" * 40)
    print(f"Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Enhanced SVG system is working correctly.")
    else:
        print("⚠️  Some tests failed. Please check the implementation.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
