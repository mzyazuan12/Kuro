import React, { useMemo } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkMath from 'remark-math';
import remarkGfm from 'remark-gfm';
import rehypeKatex from 'rehype-katex';
import 'katex/dist/katex.min.css';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism';

function hasInlineDollarMath(text: string): boolean {
  // Heuristic for paired inline math delimiters.
  // This intentionally trades strictness for safety so we do not double-wrap `$...$` lines.
  return /(^|[^\\$])\$(?!\$)(?:[^$\n\\]|\\.)+\$(?!\$)/m.test(text);
}

function hasMathDelimiters(text: string): boolean {
  return (
    text.includes('$$') ||
    text.includes('\\(') ||
    text.includes('\\)') ||
    text.includes('\\[') ||
    text.includes('\\]') ||
    hasInlineDollarMath(text)
  );
}

function looksLikeBareMathLine(line: string): boolean {
  const s = line.trim();
  if (!s) return false;
  if (s.length > 600) return false;

  // Avoid wrapping obvious markdown / code fences / tables / links.
  if (/^```/.test(s)) return false;
  if (/^\|.*\|$/.test(s)) return false;
  if (/^[-*]\s+/.test(s)) return false;
  if (/^\d+\.\s+/.test(s)) return false;
  if (/^\[.*\]\(.*\)$/.test(s)) return false;
  // If the line already has an unescaped $, leave delimiters alone.
  if (/(^|[^\\])\$/.test(s)) return false;

  // Count "math signals" — require multiple so normal prose doesn't get wrapped.
  let signals = 0;

  // LaTeX commands like \int, \frac, \sum, \alpha, ...
  if (/\\[A-Za-z]+/.test(s)) signals += 2;

  // Unicode math operators often produced by models (∫, √, ≤, ≥, …)
  if (/[∫√≤≥≠≈→←↔∞]/.test(s)) signals += 2;

  // Sub/superscript patterns like x^2, e^{xt}, a_b, \int_a^b
  if (/[A-Za-z0-9][_^](\{[^}]+\}|[A-Za-z0-9])/.test(s)) signals += 1;

  // Equations/relations
  if (/[=<>]/.test(s)) signals += 1;

  // Parenthesized fractions like (a)/x or .../x^2
  if (/[A-Za-z0-9\)}]\s*\/\s*[A-Za-z0-9\(\\]/.test(s)) signals += 1;

  return signals >= 3;
}

function preprocessLaTeX(content: string): string {
  if (!content) return '';

  let result = content;

  // Fix backspace character artifacts (common AI generation issue)
  result = result.replace(/\x08/g, '\\b');

  // Normalize common Unicode math symbols into KaTeX-friendly commands.
  // (Many models output these in flashcards instead of LaTeX commands.)
  result = result
    .replace(/∫/g, '\\int ')
    .replace(/≤/g, '\\le ')
    .replace(/≥/g, '\\ge ')
    .replace(/≠/g, '\\ne ')
    .replace(/≈/g, '\\approx ')
    .replace(/→/g, '\\to ')
    .replace(/←/g, '\\leftarrow ')
    .replace(/↔/g, '\\leftrightarrow ')
    .replace(/∞/g, '\\infty ');

  // Normalize display math: \[ ... \] -> $$ ... $$
  result = result.replace(/\\\[/g, '$$');
  result = result.replace(/\\\]/g, '$$');

  // Normalize inline math: \( ... \) -> $ ... $
  result = result.replace(/\\\(/g, '$');
  result = result.replace(/\\\)/g, '$');

  // If the model produced "bare" math (no delimiters), wrap math-looking lines in $$...$$.
  // This is mainly for flashcards where the whole front/back is often just an equation.
  if (!hasMathDelimiters(result)) {
    result = result
      .split('\n')
      .map((line) => {
        if (/(^|[^\\])\$/.test(line)) return line;
        return looksLikeBareMathLine(line) ? `$$${line.trim()}$$` : line;
      })
      .join('\n');
  }

  // Fix double-dollar signs that got concatenated: $$$$ -> $$ $$
  result = result.replace(/\${4,}/g, '$$ $$');

  // Handle environments not wrapped in delimiters
  // Match \begin{env}...\end{env} that aren't already inside $ or $$
  const envs = [
    'matrix', 'pmatrix', 'bmatrix', 'vmatrix', 'Vmatrix',
    'cases', 'align', 'align\\*', 'equation', 'equation\\*', 'array', 'gathered'
  ];
  
  const envPattern = new RegExp(
    `(\\\\begin\\{(?:${envs.join('|')})\\}[\\s\\S]*?\\\\end\\{(?:${envs.join('|')})\\})`,
    'g'
  );

  // Split by existing math delimiters to avoid double-wrapping
  const parts: Array<{ type: 'text' | 'math'; content: string }> = [];
  let lastIndex = 0;
  let inMath = false;
  let mathDelimiter = '';
  
  for (let i = 0; i < result.length; i++) {
    // Check for $$ (display math)
    if (result[i] === '$' && result[i + 1] === '$') {
      if (!inMath) {
        parts.push({ type: 'text', content: result.slice(lastIndex, i) });
        inMath = true;
        mathDelimiter = '$$';
        lastIndex = i;
        i++; // skip second $
      } else if (mathDelimiter === '$$') {
        parts.push({ type: 'math', content: result.slice(lastIndex, i + 2) });
        inMath = false;
        mathDelimiter = '';
        lastIndex = i + 2;
        i++; // skip second $
      }
    }
    // Check for single $ (inline math) - but not if we're in $$ mode
    else if (result[i] === '$' && !inMath) {
      parts.push({ type: 'text', content: result.slice(lastIndex, i) });
      inMath = true;
      mathDelimiter = '$';
      lastIndex = i;
    }
    else if (result[i] === '$' && inMath && mathDelimiter === '$') {
      parts.push({ type: 'math', content: result.slice(lastIndex, i + 1) });
      inMath = false;
      mathDelimiter = '';
      lastIndex = i + 1;
    }
  }
  
  // Add remaining text
  if (lastIndex < result.length) {
    parts.push({ type: inMath ? 'math' : 'text', content: result.slice(lastIndex) });
  }

  // Process text parts to wrap unwrapped environments
  const processed = parts.map((part) => {
    if (part.type === 'math') return part.content;
    
    // Wrap any bare \begin{env}...\end{env} in the text part
    return part.content.replace(
      envPattern,
      (_match, envBlock: string) => `\n\n$$\n${String(envBlock || '').trim()}\n$$\n\n`
    );
  }).join('');

  return processed;
}

interface MathMarkdownProps {
  content: string;
  className?: string;
  inline?: boolean;
}

export function MathMarkdown({ content, className, inline }: MathMarkdownProps) {
  const processedContent = useMemo(() => preprocessLaTeX(content), [content]);

  return (
    <div className={`chat-markdown ${inline ? 'inline' : ''} ${className || ''}`}>
      <ReactMarkdown
        remarkPlugins={[remarkMath, remarkGfm]}
        rehypePlugins={[rehypeKatex]}
        components={{
          h1: ({ children }) => <h1 className="text-2xl font-bold mt-6 mb-4">{children}</h1>,
          h2: ({ children }) => <h2 className="text-xl font-bold mt-5 mb-3">{children}</h2>,
          h3: ({ children }) => <h3 className="text-lg font-bold mt-4 mb-2">{children}</h3>,
          p: ({ children }) => <p className={`${inline ? 'inline' : 'mb-4 last:mb-0'} leading-7`}>{children}</p>,
          ul: ({ children }) => <ul className="list-disc pl-6 mb-4 space-y-1">{children}</ul>,
          ol: ({ children }) => <ol className="list-decimal pl-6 mb-4 space-y-1">{children}</ol>,
          li: ({ children }) => <li className="pl-1">{children}</li>,
          blockquote: ({ children }) => (
            <blockquote className="border-l-4 border-gray-300 dark:border-white/20 pl-4 py-1 my-4 text-gray-800 dark:text-white/80 bg-gray-50 dark:bg-white/5 rounded-r">
              {children}
            </blockquote>
          ),
          code({ inline: isInline, className: codeClass, children, ...props }) {
            const match = /language-(\w+)/.exec(codeClass || '');
            const isMatch = !!match;
            const codeContent = String(children).replace(/\n$/, '');

            if (!isInline && isMatch) {
              const lang = match[1];
              return (
                <div className="rounded-lg overflow-hidden my-6 border border-white/10 shadow-sm bg-black group">
                  <div className="flex items-center justify-between px-4 py-2 bg-[#202123] border-b border-white/10">
                    <span className="text-xs font-sans text-neutral-400 lowercase">{lang}</span>
                    <button
                      onClick={() => navigator.clipboard.writeText(codeContent)}
                      className="flex items-center gap-1.5 text-xs text-neutral-400 hover:text-white transition-colors"
                    >
                      <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path></svg>
                      Copy code
                    </button>
                  </div>
                  <div className="overflow-x-auto">
                    <SyntaxHighlighter
                      {...props}
                      style={vscDarkPlus}
                      language={lang}
                      PreTag="div"
                      customStyle={{
                        margin: 0,
                        padding: '1.5rem',
                        background: 'black',
                        fontSize: '0.9rem',
                        lineHeight: '1.6',
                        border: 'none',
                        borderRadius: 0,
                      }}
                      codeTagProps={{
                        style: { fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace' }
                      }}
                    >
                      {codeContent}
                    </SyntaxHighlighter>
                  </div>
                </div>
              );
            }

            if (!isInline && !isMatch) {
              return (
                <pre className="bg-gray-100 dark:bg-black/30 border border-gray-300 dark:border-white/10 rounded-md p-4 overflow-x-auto my-4 text-sm font-mono text-gray-900 dark:text-neutral-300">
                  {children}
                </pre>
              );
            }

            return (
              <code className="bg-gray-100 dark:bg-white/10 text-gray-900 dark:text-white/90 px-1.5 py-0.5 rounded text-[0.9em] font-mono border border-gray-300 dark:border-white/5" {...props}>
                {children}
              </code>
            );
          },
          table: ({ children }) => (
            <div className="overflow-x-auto my-6 border border-gray-300 dark:border-white/10 rounded-lg">
              <table className="w-full text-left text-sm border-collapse bg-gray-50 dark:bg-white/5">{children}</table>
            </div>
          ),
          thead: ({ children }) => <thead className="bg-gray-100 dark:bg-white/10 text-gray-900 dark:text-neutral-200 border-b border-gray-300 dark:border-white/10">{children}</thead>,
          th: ({ children }) => <th className="px-4 py-3 font-semibold border-r last:border-r-0 border-gray-300 dark:border-white/10 whitespace-nowrap text-gray-900 dark:text-white">{children}</th>,
          td: ({ children }) => <td className="px-4 py-3 border-r last:border-r-0 border-t border-gray-300 dark:border-white/10 text-gray-900 dark:text-neutral-300">{children}</td>,
        }}
      >
        {processedContent}
      </ReactMarkdown>
    </div>
  );
}
