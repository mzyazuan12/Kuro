#!/usr/bin/env python3
"""Test script for strict voice response length limiting."""

import re

def _limit_response_length(text: str) -> str:
    """Limit response length to maximum 5 sentences for brevity and clarity."""
    # More robust sentence splitting that handles various cases
    text = text.strip()
    if not text:
        return text

    # Split on sentence-ending punctuation followed by whitespace or end of string
    sentences = re.split(r'(?<=[.!?])\s+|(?<=[.!?])$', text)

    # Clean and filter sentences
    sentences = [s.strip() for s in sentences if s.strip() and len(s.strip()) > 0]

    # If we have 5 or fewer sentences, return as-is
    if len(sentences) <= 5:
        return text

    # Take exactly 5 sentences and join them
    limited_sentences = sentences[:5]

    # Join the sentences back, ensuring proper spacing
    result = ''
    for i, sentence in enumerate(limited_sentences):
        if i == 0:
            result = sentence
        else:
            # Add space if needed
            if not result.endswith(' ') and not sentence.startswith(' '):
                result += ' '
            result += sentence

    # Always add the truncation notice
    if not result.endswith(' '):
        result += ' '
    result += 'Ask if you\'d like me to elaborate further.'

    return result

# Test cases
test_cases = [
    # Short response (should remain unchanged)
    "This is a short response.",

    # Exactly 5 sentences (should remain unchanged)
    "Sentence one. Sentence two. Sentence three. Sentence four. Sentence five.",

    # More than 5 sentences (should be truncated to exactly 5 + notice)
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

print("Testing strict voice response length limiting...")
print("=" * 50)

for i, test in enumerate(test_cases, 1):
    print(f"\nTest {i}:")
    print(f"Input: {repr(test)}")
    result = _limit_response_length(test)
    print(f"Output: {repr(result)}")

    # Count sentences in result (excluding the truncation notice)
    original_text = result
    if "Ask if you'd like me to elaborate further." in result:
        original_text = result.replace(" Ask if you'd like me to elaborate further.", "")

    sentences_in_original = re.findall(r'[^.!?]+[.!?]+', original_text.strip())
    sentences_in_original = [s.strip() for s in sentences_in_original if s.strip()]
    print(f"Sentences in result (before truncation notice): {len(sentences_in_original)}")
    print("-" * 30)
