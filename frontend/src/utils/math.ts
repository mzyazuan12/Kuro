// Unified front-end math normalizer mirroring backend normalize_chat_latex
export function normalizeMathDelimiters(text: string | null | undefined): string {
  if (!text) return "";
  
  // Fix common AI-generated character artifacts like backspace (\b) instead of (\)
  let src = String(text).replace(/\r\n?/g, "\n");
  src = src.replace(/\x08/g, '\\');
  src = src.replace(/\\egin/g, '\\begin');
  src = src.replace(/\\end/g, '\\end');

  const segments: Array<{ kind: 'text'|'code_block'|'code_inline'; content: string }> = [];
  let i = 0;
  while (i < src.length) {
    if (src.startsWith("```", i)) {
      const j = src.indexOf("\n```", i + 3);
      const end = j !== -1 ? j + 4 : src.length;
      segments.push({ kind: 'code_block', content: src.slice(i, end) });
      i = end; continue;
    }
    if (src[i] === '`') {
      const j = src.indexOf('`', i + 1);
      const end = j !== -1 ? j + 1 : i + 1;
      segments.push({ kind: 'code_inline', content: src.slice(i, end) });
      i = end; continue;
    }
    const nextBlock = src.indexOf("```", i);
    const nextInline = src.indexOf('`', i);
    const next = [nextBlock, nextInline].filter(v => v !== -1);
    const end = next.length ? Math.min(...next) : src.length;
    segments.push({ kind: 'text', content: src.slice(i, end) });
    i = end;
  }

  const normText = (value: string): string => {
    const display = (inner: string) => `\n\n$$\n${inner.trim()}\n$$\n\n`;
    const inline = (inner: string) => `$${inner.trim()}$`;

    let v = value;

    // Fix matrix bodies with single backslashes
    v = v.replace(/(\\begin\{[pbvV]matrix\})([\s\S]*?)(\\end\{[pbvV]matrix\})/g, (match, begin, body, end) => {
      let fixedBody = body.replace(/([^\\])\\(?![\\{}&[\]\s])(\s*\d|\s*[a-zA-Z])/g, '$1\\\\$2');
      return `${begin}${fixedBody}${end}`;
    });

    v = v.replace(/\\\[([\s\S]+?)\\\]/g, (_m, inner) => display(inner));
    v = v.replace(/\\\(([\s\S]+?)\\\)/g, (_m, inner) => inline(inner));

    // Normalize existing $$ blocks
    v = v.replace(/\$\$\s*([\s\S]*?)\s*\$\$/g, (_m, inner) => display(inner));
    
    // Wrap raw environments if not already wrapped
    const environments = ['matrix', 'pmatrix', 'bmatrix', 'vmatrix', 'Vmatrix', 'cases', 'align', 'align*', 'equation', 'equation*', 'array'];
    environments.forEach(env => {
      const escapedEnv = env.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      const regex = new RegExp(`\\\\begin\\{${escapedEnv}\\}([\\s\\S]*?)\\\\end\\{${escapedEnv}\\}`, 'g');
      
      v = v.replace(regex, (match) => {
        const index = v.indexOf(match);
        const before = v.substring(0, index).trim();
        const after = v.substring(index + match.length).trim();
        
        if (before.endsWith('$') || after.startsWith('$')) {
          return match;
        }
        return `$$${match}$$`;
      });
    });

    // Balance inline dollars and escape stray ones
    let out = "";
    let openInline = false;
    for (let k = 0; k < v.length; k += 1) {
      const ch = v[k];
      if (ch === '$') {
        if (v[k + 1] === '$') { out += '$$'; k += 1; continue; }
        if (k > 0 && v[k - 1] === '\\') { out += '$'; continue; }
        openInline = !openInline; out += '$'; continue;
      }
      out += ch;
    }
    if (openInline) out = out.replace(/\$(?!.*\$)/, '\\$');
    v = out.replace(/\n{3,}/g, "\n\n");
    return v;
  };

  const normalized = segments.map(seg => seg.kind === 'text' ? normText(seg.content) : seg.content).join('').trim();
  return normalized;
}
