#!/usr/bin/env python3
"""
Test script for the Manim Examples Service
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'new_backend'))

from new_backend.services.manim_examples_service import manim_examples_service

def test_examples_service():
    """Test the Manim examples service functionality"""
    
    print("=== Testing Manim Examples Service ===\n")
    
    # Test 1: Get all categories
    print("1. Available categories:")
    categories = manim_examples_service.categories
    for cat in categories:
        print(f"   - {cat}")
    print()
    
    # Test 2: Get examples by category
    print("2. Examples by category:")
    for category in categories:
        examples = manim_examples_service.get_examples_by_category(category)
        print(f"   {category}: {len(examples)} examples")
        for ex in examples[:2]:  # Show first 2 examples
            print(f"     - {ex.name}: {ex.description}")
    print()
    
    # Test 3: Get examples by difficulty
    print("3. Examples by difficulty:")
    for difficulty in ["basic", "intermediate", "advanced"]:
        examples = manim_examples_service.get_examples_by_difficulty(difficulty)
        print(f"   {difficulty}: {len(examples)} examples")
    print()
    
    # Test 4: Get examples for specific topics
    print("4. Examples for specific topics:")
    test_topics = ["function", "animation", "3d", "vector", "trigonometry"]
    for topic in test_topics:
        examples = manim_examples_service.get_examples_for_topic(topic)
        print(f"   {topic}: {len(examples)} relevant examples")
        if examples:
            print(f"     - {examples[0].name}: {examples[0].description}")
    print()
    
    # Test 5: Generate learning prompt
    print("5. Learning prompt for 'calculus':")
    prompt = manim_examples_service.get_learning_prompt("calculus", difficulty="intermediate")
    print(f"   Prompt length: {len(prompt)} characters")
    print(f"   First 200 chars: {prompt[:200]}...")
    print()
    
    # Test 6: Get technique summary
    print("6. Technique summary:")
    summary = manim_examples_service.get_technique_summary()
    print(f"   Summary length: {len(summary)} characters")
    print(f"   First 200 chars: {summary[:200]}...")
    print()
    
    # Test 7: Get code snippets
    print("7. Code snippets from plotting examples:")
    snippets = manim_examples_service.get_example_code_snippets("plotting")
    for i, snippet in enumerate(snippets[:2], 1):
        print(f"   Snippet {i}:")
        print(f"   {snippet}")
        print()
    
    print("=== All tests completed successfully! ===")

if __name__ == "__main__":
    test_examples_service()
