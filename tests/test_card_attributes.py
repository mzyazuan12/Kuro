#!/usr/bin/env python3
"""
Test script to verify that Card objects now preserve suit and value attributes.
"""

import sys
sys.path.append('/Users/mac/project6/backend')

from kodisc_renderer import KodiscRenderer

def test_card_attributes():
    """Test that Card objects preserve suit and value attributes."""
    renderer = KodiscRenderer()
    
    # Test scene code that uses card.suit attribute
    test_code = '''
class TestCardAttributes(Scene):
    def construct(self):
        # Create a card and test its attributes
        card = Card(CardSuit.HEARTS, 'A')
        
        # This should work now - accessing card.suit
        print(f"Card suit: {card.suit}")
        print(f"Card value: {card.value}")
        print(f"Card face_up: {card.face_up}")
        
        # Test with a deck of cards
        deck = VGroup(*[Card(CardSuit.HEARTS, i) for i in range(1, 5)])
        
        # This should work - filtering by suit
        hearts = Group(*[card for card in deck if card.suit == CardSuit.HEARTS])
        print(f"Found {len(hearts)} hearts cards")
        
        # Add cards to scene
        self.add(card)
        self.add(deck.arrange(RIGHT, buff=0.2).shift(DOWN))
        
        # Simple text to show success
        success_text = SafeText("Card attributes working!", color=GREEN)
        success_text.to_edge(UP)
        self.add(success_text)
'''
    
    try:
        result = renderer.render_scene(test_code, "test_card_attributes")
        if result:
            print(f"✅ Card attributes test passed! Video saved to: {result}")
            return True
        else:
            print(f"❌ Card attributes test failed: {renderer.last_error}")
            return False
    except Exception as e:
        print(f"❌ Test error: {e}")
        return False

if __name__ == "__main__":
    success = test_card_attributes()
    sys.exit(0 if success else 1)