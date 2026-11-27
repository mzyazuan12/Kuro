#!/usr/bin/env python3
"""
Test Card Integration - Verify Card components work properly
"""

import sys
import os
sys.path.insert(0, '/Users/mac/project6/backend')

from kodisc_renderer import KodiscRenderer

def test_card_integration():
    """Test that Card components are properly integrated and render correctly."""
    print("Testing Card component integration...")
    
    renderer = KodiscRenderer()
    
    # Test code that should use Card components for probability
    test_code = """
from manim import *

class TestCardScene(Scene):
    def construct(self):
        title = Text("Probability with Cards", font_size=42)
        title.to_edge(UP, buff=0.5)
        self.play(Write(title))
        
        # Create cards using Card component
        heart_card = Card(CardSuit.HEARTS, 'A')
        spade_card = Card(CardSuit.SPADES, 'K')
        diamond_card = Card(CardSuit.DIAMONDS, 7)
        club_card = Card(CardSuit.CLUBS, 'Q')
        
        # Position cards with proper spacing
        cards = VGroup(heart_card, spade_card, diamond_card, club_card)
        cards.arrange(RIGHT, buff=0.3)
        cards.move_to(ORIGIN)
        
        # Add cards to scene
        for card in cards:
            self.play(FadeIn(card))
        
        # Add probability text
        prob_text = Text("P(Heart) = 13/52 = 1/4", font_size=24)
        prob_text.next_to(cards, DOWN, buff=0.5)
        self.play(Write(prob_text))
        
        self.wait(2)
"""
    
    print("Rendering test scene with Card components...")
    result = renderer.render_scene(test_code, scene_name="TestCardScene")
    
    if result:
        print(f"✓ Card integration test PASSED: {result}")
        return True
    else:
        print("✗ Card integration test FAILED")
        return False

def test_prelude_card_functions():
    """Test that Card functions are properly defined in prelude."""
    print("Testing Card functions in prelude...")
    
    renderer = KodiscRenderer()
    prelude = renderer._make_prelude(bg_color="#000000", transparent=False)
    
    # Check for Card-related functions
    required_functions = [
        'def Card(',
        'class CardSuit:',
        'def SafeCard(',
        'def SafeFlip(',
        'HEARTS = \'Hearts\'',
        'DIAMONDS = \'Diamonds\'',
        'CLUBS = \'Clubs\'',
        'SPADES = \'Spades\''
    ]
    
    missing_functions = []
    for func in required_functions:
        if func not in prelude:
            missing_functions.append(func)
    
    if missing_functions:
        print(f"✗ Missing functions in prelude: {missing_functions}")
        return False
    else:
        print("✓ All Card functions properly defined in prelude")
        return True

if __name__ == "__main__":
    print("=== Card Integration Test Suite ===")
    
    # Test 1: Prelude functions
    prelude_test = test_prelude_card_functions()
    
    # Test 2: Card rendering
    render_test = test_card_integration()
    
    # Summary
    print("\n=== Test Results ===")
    print(f"Prelude functions: {'PASS' if prelude_test else 'FAIL'}")
    print(f"Card rendering: {'PASS' if render_test else 'FAIL'}")
    
    if prelude_test and render_test:
        print("\n🎉 All Card integration tests PASSED!")
        print("Card components are properly integrated and should work in generated scenes.")
    else:
        print("\n❌ Some Card integration tests FAILED.")
        print("Card components may not work properly in generated scenes.")