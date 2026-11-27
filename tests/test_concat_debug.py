#!/usr/bin/env python3

import sys
import os
sys.path.append('/Users/mac/project6')

from backend.kodisc_renderer import KodiscRenderer

def test_concat_videos():
    """Test the concat_videos method with existing video files"""
    
    # Initialize the renderer
    renderer = KodiscRenderer()
    
    # Check what video files exist in /tmp/video_output
    output_dir = "/tmp/video_output"
    if not os.path.exists(output_dir):
        print(f"Output directory {output_dir} does not exist")
        return
    
    # Find some existing video files to test with
    video_files = []
    for file in os.listdir(output_dir):
        if file.endswith('.mp4') and file.startswith('scene_'):
            video_files.append(os.path.join(output_dir, file))
            if len(video_files) >= 2:  # We only need 2 files for testing
                break
    
    if len(video_files) < 2:
        print(f"Not enough video files found in {output_dir}")
        print(f"Available files: {os.listdir(output_dir)}")
        return
    
    print(f"Testing concatenation with files: {video_files}")
    
    # Test the concat_videos method
    result = renderer.concat_videos(video_files, "test_final_debug.mp4")
    
    print(f"Concatenation result: {result}")
    
    if result:
        print(f"Success! Final video created at: {result}")
        if os.path.exists(result):
            print(f"File exists and size: {os.path.getsize(result)} bytes")
        else:
            print("ERROR: Result path returned but file doesn't exist!")
    else:
        print("ERROR: Concatenation failed!")

if __name__ == "__main__":
    test_concat_videos()