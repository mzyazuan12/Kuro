/**
 * Generate a meaningful title from user message content
 * Extracts key topics and creates a concise title
 */
export function generateTitleFromMessage(message: string): string {
  if (!message || !message.trim()) {
    return 'New Chat';
  }

  // Clean the message
  let cleaned = message.trim();

  // Remove markdown links and formatting
  cleaned = cleaned.replace(/\[([^\]]+)\]\([^\)]+\)/g, '$1'); // [text](url) -> text
  cleaned = cleaned.replace(/\*\*([^\*]+)\*\*/g, '$1'); // **bold** -> bold
  cleaned = cleaned.replace(/\*([^\*]+)\*/g, '$1'); // *italic* -> italic
  cleaned = cleaned.replace(/`([^`]+)`/g, '$1'); // `code` -> code

  // Extract first sentence or first 100 chars
  const firstSentence = cleaned.split(/[\.\!\?\n]/)[0].trim();
  const textToUse = firstSentence || cleaned.slice(0, 100);

  // Remove common question starters and make it title-like
  let title = textToUse
    .replace(/^(can you|could you|please|how do|what is|what are|explain|tell me|show me|help me|i want|i need)/i, '')
    .trim()
    .replace(/^[^\w]+/, '') // Remove leading punctuation
    .slice(0, 50); // Max 50 chars

  // Capitalize first letter
  if (title.length > 0) {
    title = title.charAt(0).toUpperCase() + title.slice(1);
  }

  // If title is too short or empty, use a fallback
  if (!title || title.length < 3) {
    // Try to extract key words
    const words = cleaned.split(/\s+/).filter(w => w.length > 3);
    if (words.length > 0) {
      title = words.slice(0, 3).join(' ').slice(0, 50);
      title = title.charAt(0).toUpperCase() + title.slice(1);
    }
  }

  return title || 'New Chat';
}

