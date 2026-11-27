#!/usr/bin/env python3
"""
Test script to verify ImageMobject replacement functionality
"""

import re

def _replace_image_mobjects(code: str) -> str:
    """Replace ImageMobject calls with WebSVG alternatives to avoid local file dependencies."""
    
    # Pattern to match ImageMobject calls with string literals
    image_pattern = r'ImageMobject\s*\(\s*["\']([^"\'\.]+(?:\.[^"\'\.]+)*)["\']\s*\)'
    
    def replace_with_websvg(match):
        filename = match.group(1)
        # Generate a relevant SVG URL based on the filename
        if any(keyword in filename.lower() for keyword in ['einstein', 'scientist', 'person', 'portrait']):
            svg_url = "https://cdn.jsdelivr.net/npm/heroicons@2.0.18/24/outline/user-circle.svg"
        elif any(keyword in filename.lower() for keyword in ['car', 'vehicle', 'transport']):
            svg_url = "https://cdn.jsdelivr.net/npm/heroicons@2.0.18/24/outline/truck.svg"
        elif any(keyword in filename.lower() for keyword in ['graph', 'chart', 'plot']):
            svg_url = "https://cdn.jsdelivr.net/npm/heroicons@2.0.18/24/outline/chart-bar.svg"
        elif any(keyword in filename.lower() for keyword in ['atom', 'molecule', 'science']):
            svg_url = "https://cdn.jsdelivr.net/npm/heroicons@2.0.18/24/outline/beaker.svg"
        else:
            # Generic fallback
            svg_url = "https://cdn.jsdelivr.net/npm/heroicons@2.0.18/24/outline/photo.svg"
        
        return f'WebSVG("{svg_url}")'
    
    # Replace all ImageMobject calls
    code = re.sub(image_pattern, replace_with_websvg, code)
    
    return code

def test_image_replacement():
    """Test the ImageMobject replacement function"""
    
    # Test cases
    test_cases = [
        {
            'input': 'ImageMobject("einstein.jpg")',
            'description': 'Einstein image replacement'
        },
        {
            'input': 'scene.add(ImageMobject("car.png"))',
            'description': 'Car image in scene.add()'
        },
        {
            'input': 'img = ImageMobject("graph.svg")',
            'description': 'Graph image assignment'
        },
        {
            'input': 'ImageMobject("atom.jpg")',
            'description': 'Atom image replacement'
        },
        {
            'input': 'ImageMobject("unknown_file.png")',
            'description': 'Unknown file fallback'
        },
        {
            'input': 'some_code_without_images = "hello world"',
            'description': 'Code without ImageMobject (should remain unchanged)'
        }
    ]
    
    print("Testing ImageMobject replacement function...\n")
    
    for i, test_case in enumerate(test_cases, 1):
        input_code = test_case['input']
        description = test_case['description']
        
        print(f"Test {i}: {description}")
        print(f"Input:  {input_code}")
        
        try:
            result = _replace_image_mobjects(input_code)
            print(f"Output: {result}")
            
            # Check if replacement occurred
            if 'ImageMobject' in input_code and 'WebSVG' in result:
                print("✅ SUCCESS: ImageMobject replaced with WebSVG")
            elif 'ImageMobject' not in input_code and input_code == result:
                print("✅ SUCCESS: Non-ImageMobject code unchanged")
            else:
                print("❌ UNEXPECTED: Replacement behavior unexpected")
                
        except Exception as e:
            print(f"❌ ERROR: {e}")
        
        print("-" * 60)
    
    print("\nTest completed!")

if __name__ == "__main__":
    test_image_replacement()