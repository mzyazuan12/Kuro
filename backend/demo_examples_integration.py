#!/usr/bin/env python3
"""
Demonstration of Manim Examples Integration System

This script shows how the system enhances video generation by teaching the LLM
from curated Manim examples.
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'new_backend'))

from new_backend.services.manim_examples_service import manim_examples_service

def demo_topic_analysis():
    """Demonstrate how the system analyzes topics and finds relevant examples"""
    
    print("=== Topic Analysis Demonstration ===\n")
    
    test_topics = [
        "calculus integration",
        "3D surface visualization", 
        "trigonometric functions",
        "vector physics",
        "probability with cards"
    ]
    
    for topic in test_topics:
        print(f"Topic: '{topic}'")
        examples = manim_examples_service.get_examples_for_topic(topic)
        
        if examples:
            print(f"  Found {len(examples)} relevant examples:")
            for ex in examples:
                print(f"    - {ex.name} ({ex.category}, {ex.difficulty})")
                print(f"      Description: {ex.description}")
                print(f"      Key concepts: {', '.join(ex.key_concepts)}")
        else:
            print("  No specific examples found, will use general techniques")
        print()

def demo_learning_prompt():
    """Demonstrate learning prompt generation"""
    
    print("=== Learning Prompt Generation ===\n")
    
    topic = "calculus derivatives"
    prompt = manim_examples_service.get_learning_prompt(topic, difficulty="intermediate")
    
    print(f"Topic: '{topic}'")
    print(f"Prompt length: {len(prompt)} characters")
    print("\nFirst 500 characters of the learning prompt:")
    print("-" * 50)
    print(prompt[:500] + "...")
    print("-" * 50)
    print()

def demo_technique_summary():
    """Demonstrate technique summary generation"""
    
    print("=== Technique Summary ===\n")
    
    summary = manim_examples_service.get_technique_summary()
    
    print("Key Manim Techniques Summary:")
    print(f"Length: {len(summary)} characters")
    print("\nFirst 300 characters:")
    print("-" * 50)
    print(summary[:300] + "...")
    print("-" * 50)
    print()

def demo_code_enhancement():
    """Demonstrate how code would be enhanced with examples"""
    
    print("=== Code Enhancement Demonstration ===\n")
    
    # Sample generated code (what the LLM might produce)
    sample_code = '''from manim import *

class DerivativeExample(Scene):
    def construct(self):
        title = Text("Derivatives")
        axes = Axes(x_range=[-3, 3], y_range=[-2, 4])
        graph = axes.plot(lambda x: x**2, color=BLUE)
        
        self.play(Create(axes))
        self.play(Create(graph))
        self.wait()'''
    
    print("Original generated code:")
    print("-" * 50)
    print(sample_code)
    print("-" * 50)
    
    # Simulate the enhancement process
    topic = "calculus derivatives"
    relevant_examples = manim_examples_service.get_examples_for_topic(topic)
    
    print(f"\nRelevant examples for '{topic}':")
    for ex in relevant_examples:
        print(f"  - {ex.name}: {ex.description}")
    
    print("\nEnhancements that would be applied:")
    print("  1. Add proper title positioning (to_edge(UP))")
    print("  2. Add smooth animation timing (run_time=2)")
    print("  3. Add axis labels (get_axis_labels())")
    print("  4. Add graph labels (get_graph_label())")
    print("  5. Add proper spacing and layout")
    
    # Show what the enhanced code would look like
    enhanced_code = '''from manim import *

class DerivativeExample(Scene):
    def construct(self):
        title = Text("Derivatives", font_size=42).to_edge(UP)
        axes = Axes(x_range=[-3, 3], y_range=[-2, 4])
        axes_labels = axes.get_axis_labels()
        graph = axes.plot(lambda x: x**2, color=BLUE)
        graph_label = axes.get_graph_label(graph, "f(x) = x²")
        
        self.play(Write(title), run_time=2)
        self.play(Create(axes), run_time=2)
        self.play(Create(graph), run_time=2)
        self.play(Write(graph_label), run_time=1)
        self.wait(2)'''
    
    print("\nEnhanced code (after example-based improvements):")
    print("-" * 50)
    print(enhanced_code)
    print("-" * 50)
    print()

def demo_category_breakdown():
    """Show breakdown of examples by category and difficulty"""
    
    print("=== Example Categories and Difficulty Levels ===\n")
    
    categories = manim_examples_service.categories
    difficulties = ["basic", "intermediate", "advanced"]
    
    print("Examples by Category:")
    for category in categories:
        examples = manim_examples_service.get_examples_by_category(category)
        print(f"  {category}: {len(examples)} examples")
        for ex in examples:
            print(f"    - {ex.name} ({ex.difficulty})")
    print()
    
    print("Examples by Difficulty:")
    for difficulty in difficulties:
        examples = manim_examples_service.get_examples_by_difficulty(difficulty)
        print(f"  {difficulty}: {len(examples)} examples")
        for ex in examples:
            print(f"    - {ex.name} ({ex.category})")
    print()

def main():
    """Run all demonstrations"""
    
    print("🎬 Manim Examples Integration System Demonstration")
    print("=" * 60)
    print()
    
    demo_topic_analysis()
    demo_learning_prompt()
    demo_technique_summary()
    demo_code_enhancement()
    demo_category_breakdown()
    
    print("✅ Demonstration completed!")
    print("\nThis system enhances video generation by:")
    print("  1. Teaching the LLM from proven Manim examples")
    print("  2. Applying best practices consistently")
    print("  3. Improving code quality and reducing errors")
    print("  4. Creating more engaging educational videos")

if __name__ == "__main__":
    main()
