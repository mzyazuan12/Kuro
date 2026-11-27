#!/usr/bin/env python3
"""Test script for voice response length limiting."""

import re

def _limit_response_length(text: str) -> str:
    """Limit response length to maximum 5 sentences for brevity and clarity."""
    # Split text into sentences using regex that handles multiple punctuation
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())

    # Remove empty sentences
    sentences = [s.strip() for s in sentences if s.strip()]

    if len(sentences) <= 5:
        return text.strip()

    # Take first 5 sentences and join them
    limited_text = ' '.join(sentences[:5])

    # Add a brief closing if we truncated
    if len(sentences) > 5:
        limited_text += " Ask if you'd like me to elaborate further."

    return limited_text

# Test cases
test_cases = [
    # Short response (should remain unchanged)
    "This is a short response.",

    # Exactly 5 sentences (should remain unchanged)
    "Sentence one. Sentence two. Sentence three. Sentence four. Sentence five.",

    # More than 5 sentences (should be truncated)
    "Sentence one. Sentence two. Sentence three. Sentence four. Sentence five. Sentence six. Sentence seven.",

    # Response with questions and exclamations
    "What is this? This is amazing! How does it work? Let me explain. First you do this. Then you do that. Finally you see results. That's incredible!",

    # Single long sentence
    "This is a very long sentence that goes on and on and on without any punctuation marks to break it up into smaller sentences so it should be returned as is since it's only one sentence.",

    # Empty and edge cases
    "",
    "   ",
    "No punctuation here at all",
]

print("Testing voice response length limiting...")
print("=" * 50)

for i, test in enumerate(test_cases, 1):
    print(f"\nTest {i}:")
    print(f"Input: {repr(test)}")
    result = _limit_response_length(test)
    print(f"Output: {repr(result)}")

    # Count sentences in result (properly handle punctuation)
    sentences_in_result = re.findall(r'[^.!?]+[.!?]+', result.strip())
    sentences_in_result = [s.strip() for s in sentences_in_result if s.strip()]
    print(f"Sentences in result: {len(sentences_in_result)}")
    print("-" * 30)
