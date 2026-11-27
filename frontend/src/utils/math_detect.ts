export function isCodeLike(text: string): boolean {
  if (!text) return false;
  if (/```[\s\S]*```/.test(text)) return true;
  if (/\b(class|def|function|public|private|const|let|var|import|#include|console\.log|return)\b/.test(text)) return true;
  if (/[{};<>]/.test(text) && /\n/.test(text)) return true;
  return false;
}

export function isChemLike(text: string): boolean {
  if (!text) return false;
  // Simple chemistry cues: element symbols with digits, reaction arrows
  if (/\b([A-Z][a-z]?\d{1,3}){1,}\b/.test(text)) return true; // H2O, C6H12O6
  if (/(->|⇌|⟶|⟷)/.test(text)) return true;
  return false;
}

export function isMathLike(text: string): boolean {
  if (!text) return false;
  // LaTeX delimiters or commands
  if (/\$|\\\[|\\\(|\\begin\{/.test(text)) return true;
  if (/\\(frac|sqrt|int|sum|lim|pm|cdot|times|div|pi)\b/.test(text)) return true;
  // Operators and variables together
  // Avoid treating natural-language hyphens/em-dashes as math: require non-letter around minus
  const hasRealMinus = /(^|\s)[\-−](?=\s|\d|\()/.test(text);
  const hasOp = /[=+*/^]/.test(text) || hasRealMinus;
  // Require at least one explicit math token or digits adjacent to variables to avoid false positives on prose
  if (hasOp && (/[A-Za-zπ]\d|\d[A-Za-zπ]/.test(text) || /\\(frac|sqrt|pm|cdot|times|div|pi)\b/.test(text))) return true;
  // Unicode math symbols
  if (/[∫√±×÷∞≈≤≥≠]/.test(text)) return true;
  // Superscripts in unicode
  if (/[⁰¹²³⁴⁵⁶⁷⁸⁹]/.test(text)) return true;
  return false;
}

export function isFormulaLike(text: string): boolean {
  return isMathLike(text) || isChemLike(text);
}

