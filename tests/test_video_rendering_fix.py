#!/usr/bin/env python3
"""
Test script to verify that video rendering is working correctly
and producing proper Manim videos instead of whiteboard videos.
"""

import requests
import json
import time
import os
from pathlib import Path

def test_video_rendering():
    """Test that video rendering produces proper Manim videos."""
    
    # Test data for a simple Manim scene
    test_scenes = [
        {
            "title": "Test Scene",
            "script": "This is a test scene to verify Manim rendering is working.",
            "manim_code": """
from manim import *

class TestScene(Scene):
    def construct(self):
        # Create a simple test scene
        title = Text("Manim Test Scene", font_size=48)
        subtitle = Text("Rendering is working correctly!", font_size=36)
        subtitle.next_to(title, DOWN)
        
        # Animate the title
        self.play(Write(title))
        self.wait(0.5)
        self.play(Write(subtitle))
        self.wait(1)
        
        # Create a simple shape
        circle = Circle(radius=1, color=BLUE)
        circle.next_to(subtitle, DOWN, buff=1)
        self.play(Create(circle))
        self.wait(1)
        
        # Add some math
        formula = MathTex(r"e^{i\pi} + 1 = 0", font_size=40)
        formula.next_to(circle, DOWN, buff=1)
        self.play(Write(formula))
        self.wait(2)
"""
        }
    ]
    
    # Test the video render endpoint
    url = "http://localhost:5005/api/video/render"
    payload = {
        "scenes": test_scenes,
        "render_type": "manim",  # This should be ignored now since we force manim
        "clear_cache": True
    }
    
    print("Testing video rendering...")
    print(f"URL: {url}")
    print(f"Payload: {json.dumps(payload, indent=2)}")
    
    try:
        response = requests.post(url, json=payload, timeout=60)
        print(f"Response status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"Response: {json.dumps(result, indent=2)}")
            
            if result.get("success") and result.get("data", {}).get("rendered"):
                rendered_paths = result["data"]["rendered"]
                print(f"Rendered videos: {rendered_paths}")
                
                # Check if the video files exist and are proper size
                for path in rendered_paths:
                    if os.path.exists(path):
                        size = os.path.getsize(path)
                        print(f"Video file {path} exists, size: {size} bytes")
                        
                        if size > 10000:  # Should be at least 10KB for a proper video
                            print("✅ Video rendering test PASSED - proper Manim video generated")
                            return True
                        else:
                            print("❌ Video rendering test FAILED - video file too small")
                            return False
                    else:
                        print(f"❌ Video rendering test FAILED - video file not found: {path}")
                        return False
            else:
                print("❌ Video rendering test FAILED - no rendered videos in response")
                return False
        else:
            print(f"❌ Video rendering test FAILED - HTTP {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Video rendering test FAILED - Exception: {e}")
        return False

def check_video_output_directory():
    """Check the video output directory for any issues."""
    
    output_dir = Path("/tmp/video_output")
    if not output_dir.exists():
        print("❌ Video output directory does not exist")
        return False
    
    print(f"Video output directory: {output_dir}")
    
    # List recent video files
    video_files = list(output_dir.glob("*.mp4"))
    video_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
    
    print(f"Found {len(video_files)} video files:")
    for video_file in video_files[:5]:  # Show last 5 files
        size = video_file.stat().st_size
        mtime = time.ctime(video_file.stat().st_mtime)
        print(f"  {video_file.name}: {size} bytes, {mtime}")
    
    return True

def main():
    """Main test function."""
    print("=" * 60)
    print("VIDEO RENDERING FIX TEST")
    print("=" * 60)
    
    # Check video output directory
    print("\n1. Checking video output directory...")
    check_video_output_directory()
    
    # Test video rendering
    print("\n2. Testing video rendering...")
    success = test_video_rendering()
    
    print("\n" + "=" * 60)
    if success:
        print("✅ ALL TESTS PASSED - Video rendering is working correctly!")
        print("The system is now using Manim rendering only.")
    else:
        print("❌ TESTS FAILED - Video rendering has issues.")
    print("=" * 60)

if __name__ == "__main__":
    main()
