#!/usr/bin/env python3
"""
Enhanced SVG System Demo

This script demonstrates the new enhanced SVG system with Manim.
Run with: manim -pql svg_demo.py SVGDemo
"""

from manim import *
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import our enhanced SVG system
try:
    from backend.enhanced_web_svg import WebSVG, SafeWebSVG
    SVG_SYSTEM_AVAILABLE = True
except ImportError:
    SVG_SYSTEM_AVAILABLE = False
    print("Enhanced SVG system not available, using fallbacks")

class SVGDemo(Scene):
    def construct(self):
        # Title
        title = Text("Enhanced SVG System Demo", font_size=36)
        title.to_edge(UP)
        self.play(Write(title))
        self.wait(1)
        
        if not SVG_SYSTEM_AVAILABLE:
            # Fallback demo
            self.play(FadeOut(title))
            fallback_title = Text("SVG System Not Available", font_size=32, color=RED)
            fallback_title.move_to(ORIGIN)
            self.play(Write(fallback_title))
            self.wait(2)
            return
        
        # Demo different SVG loading methods
        self.demo_direct_url()
        self.demo_search_query()
        self.demo_safe_loading()
        self.demo_chemistry_svgs()
        
        # Final summary
        self.play(FadeOut(title))
        summary = Text("Enhanced SVG System Working!", font_size=32, color=GREEN)
        summary.move_to(ORIGIN)
        self.play(Write(summary))
        self.wait(2)
    
    def demo_direct_url(self):
        """Demonstrate loading SVG from direct URL."""
        subtitle = Text("Direct URL Loading", font_size=24, color=BLUE)
        subtitle.next_to(title, DOWN)
        self.play(Write(subtitle))
        
        # Try to load a known working SVG
        try:
            svg = WebSVG("https://upload.wikimedia.org/wikipedia/commons/0/02/SVG_logo.svg")
            if svg.mobject:
                svg.mobject.scale(0.5).move_to(ORIGIN)
                self.play(Create(svg.mobject))
                self.wait(1)
                self.play(FadeOut(svg.mobject))
            else:
                self.show_fallback("Direct URL failed")
        except Exception:
            self.show_fallback("Direct URL failed")
        
        self.play(FadeOut(subtitle))
    
    def demo_search_query(self):
        """Demonstrate loading SVG by search query."""
        subtitle = Text("Search Query Loading", font_size=24, color=GREEN)
        subtitle.next_to(title, DOWN)
        self.play(Write(subtitle))
        
        # Try different search queries
        queries = ["calculator", "star", "book"]
        for i, query in enumerate(queries):
            try:
                svg = WebSVG(query)
                if svg.mobject:
                    svg.mobject.scale(0.4).move_to(ORIGIN + RIGHT * (i - 1) * 2)
                    self.play(Create(svg.mobject))
                
                # Add label
                label = Text(query, font_size=16)
                label.next_to(svg.mobject, DOWN)
                self.play(Write(label))
                
            except Exception:
                # Show fallback for this query
                fallback = Circle(radius=0.3, color=RED)
                fallback.move_to(ORIGIN + RIGHT * (i - 1) * 2)
                self.play(Create(fallback))
                
                label = Text(f"{query} (fallback)", font_size=12, color=RED)
                label.next_to(fallback, DOWN)
                self.play(Write(label))
        
        self.wait(2)
        self.play(FadeOut(subtitle))
        # Clear all objects
        self.clear()
        self.play(Write(title))
    
    def demo_safe_loading(self):
        """Demonstrate safe SVG loading."""
        subtitle = Text("Safe Loading (Never Fails)", font_size=24, color=YELLOW)
        subtitle.next_to(title, DOWN)
        self.play(Write(subtitle))
        
        # Try safe loading with invalid queries
        invalid_queries = ["invalid_query_123", "nonexistent_svg", "broken_url"]
        for i, query in enumerate(invalid_queries):
            try:
                svg = SafeWebSVG(query)
                if svg:
                    svg.scale(0.3).move_to(ORIGIN + RIGHT * (i - 1) * 2)
                    self.play(Create(svg))
                
                label = Text(f"Safe: {query[:10]}...", font_size=12)
                label.next_to(svg, DOWN)
                self.play(Write(label))
                
            except Exception:
                # Even SafeWebSVG failed, show error
                error_circle = Circle(radius=0.3, color=RED)
                error_circle.move_to(ORIGIN + RIGHT * (i - 1) * 2)
                self.play(Create(error_circle))
                
                label = Text("Error", font_size=12, color=RED)
                label.next_to(error_circle, DOWN)
                self.play(Write(label))
        
        self.wait(2)
        self.play(FadeOut(subtitle))
        # Clear all objects
        self.clear()
        self.play(Write(title))
    
    def demo_chemistry_svgs(self):
        """Demonstrate chemistry-related SVGs."""
        subtitle = Text("Chemistry SVGs", font_size=24, color=PURPLE)
        subtitle.next_to(title, DOWN)
        self.play(Write(subtitle))
        
        # Try chemistry-related queries
        chemistry_queries = ["atom", "molecule", "beaker", "flask"]
        for i, query in enumerate(chemistry_queries):
            try:
                svg = WebSVG(query, tags=["chemistry", "science"])
                if svg.mobject:
                    svg.mobject.scale(0.4).move_to(ORIGIN + RIGHT * (i - 1.5) * 1.5)
                    self.play(Create(svg.mobject))
                
                label = Text(query, font_size=14)
                label.next_to(svg.mobject, DOWN)
                self.play(Write(label))
                
            except Exception:
                # Show fallback
                fallback = Circle(radius=0.3, color=BLUE)
                fallback.move_to(ORIGIN + RIGHT * (i - 1.5) * 1.5)
                self.play(Create(fallback))
                
                label = Text(f"{query} (fallback)", font_size=10, color=BLUE)
                label.next_to(fallback, DOWN)
                self.play(Write(label))
        
        self.wait(2)
        self.play(FadeOut(subtitle))
        # Clear all objects
        self.clear()
        self.play(Write(title))
    
    def show_fallback(self, message):
        """Show a fallback message when SVG loading fails."""
        fallback = Circle(radius=0.5, color=RED)
        fallback.move_to(ORIGIN)
        self.play(Create(fallback))
        
        text = Text(message, font_size=16, color=RED)
        text.next_to(fallback, DOWN)
        self.play(Write(text))
        self.wait(1)
        self.play(FadeOut(fallback), FadeOut(text))

# Alternative demo scene for testing without Manim
class SimpleSVGDemo:
    """Simple demo class for testing SVG system without Manim."""
    
    def __init__(self):
        self.svg_service = None
        try:
            from backend.new_backend.services.enhanced_svg_service import get_svg_service
            self.svg_service = get_svg_service()
        except ImportError:
            print("SVG service not available")
    
    def test_basic_functionality(self):
        """Test basic SVG functionality."""
        if not self.svg_service:
            print("❌ SVG service not available")
            return False
        
        print("🧪 Testing Enhanced SVG System...")
        
        # Test search queries
        test_queries = ["calculator", "star", "book", "atom"]
        success_count = 0
        
        for query in test_queries:
            try:
                svg_path = self.svg_service.search_and_fetch_svg(query)
                if svg_path:
                    print(f"✅ Found SVG for '{query}': {svg_path}")
                    success_count += 1
                else:
                    print(f"❌ No SVG found for '{query}'")
            except Exception as e:
                print(f"❌ Error loading SVG for '{query}': {e}")
        
        print(f"\n📊 Results: {success_count}/{len(test_queries)} queries successful")
        return success_count > 0
    
    def test_cache_functionality(self):
        """Test caching functionality."""
        if not self.svg_service:
            return False
        
        print("\n💾 Testing cache functionality...")
        
        # Test URL fetching twice (second should use cache)
        test_url = "https://upload.wikimedia.org/wikipedia/commons/0/02/SVG_logo.svg"
        
        try:
            result1 = self.svg_service.fetch_svg_from_url(test_url)
            result2 = self.svg_service.fetch_svg_from_url(test_url)
            
            if result1 and result2 and result1 == result2:
                print("✅ Cache working correctly")
                return True
            else:
                print("⚠️ Cache behavior unexpected")
                return False
        except Exception as e:
            print(f"❌ Cache test failed: {e}")
            return False

if __name__ == "__main__":
    # Run simple demo if not using Manim
    demo = SimpleSVGDemo()
    demo.test_basic_functionality()
    demo.test_cache_functionality()
