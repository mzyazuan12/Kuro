import React from 'react';

// Eagerly import all SVGs under /src/assets/icons as raw strings
const ICON_SVGS = import.meta.glob('/src/assets/icons/**/*.svg', {
  as: 'raw',
  eager: true,
}) as Record<string, string>;

function normalizeName(name: string): string {
  return name.trim().toLowerCase().replace(/\s+/g, '-');
}

function findSvgContent(name: string): string | null {
  const norm = normalizeName(name);
  // Try exact filename match first
  for (const [path, content] of Object.entries(ICON_SVGS)) {
    if (path.toLowerCase().endsWith(`/${norm}.svg`)) return content;
  }
  // Fallback: contains segment
  for (const [path, content] of Object.entries(ICON_SVGS)) {
    if (path.toLowerCase().includes(`/${norm}`)) return content;
  }
  return null;
}

function injectSvgAttrs(
  svg: string,
  opts: { width?: number | string; height?: number | string; className?: string; title?: string; fill?: string; stroke?: string }
): string {
  const attrs: string[] = [
    'role="img"',
    opts.title ? `aria-label="${opts.title.replace(/"/g, '&quot;')}"` : '',
    opts.className ? `class="${opts.className}"` : '',
    opts.width !== undefined ? `width="${String(opts.width)}"` : '',
    opts.height !== undefined ? `height="${String(opts.height)}"` : '',
    opts.fill ? `fill="${opts.fill}"` : '',
    opts.stroke ? `stroke="${opts.stroke}"` : '',
    'focusable="false"'
  ].filter(Boolean);

  // Insert attributes into root <svg ...>
  const withAttrs = svg.replace(/<svg(\s[^>]*)?>/, (m) => {
    if (m.includes('role=')) return m; // avoid double insert
    return m.replace('<svg', `<svg ${attrs.join(' ')}`);
  });

  // Optionally inject <title> for accessibility if not present
  if (opts.title && !/\<(title)\>/i.test(withAttrs)) {
    return withAttrs.replace(/<svg[^>]*>/, (open) => `${open}<title>${opts.title}</title>`);
  }
  return withAttrs;
}

export type SVGIconProps = {
  name: string;
  title?: string;
  className?: string;
  width?: number | string;
  height?: number | string;
  fill?: string;
  stroke?: string;
} & React.HTMLAttributes<HTMLSpanElement>;

export const SVGIcon: React.FC<SVGIconProps> = ({
  name,
  title,
  className,
  width = 18,
  height = 18,
  fill,
  stroke,
  ...rest
}) => {
  const raw = findSvgContent(name);
  if (!raw) {
    // Fallback: simple dot
    return (
      <span
        aria-label={title || name}
        className={className}
        style={{ display: 'inline-block', width, height, borderRadius: '9999px', background: fill || 'currentColor' }}
        {...rest}
      />
    );
  }

  const html = injectSvgAttrs(raw, { width, height, className, title, fill, stroke });

  return (
    <span
      role="img"
      aria-label={title || name}
      data-icon={name}
      dangerouslySetInnerHTML={{ __html: html }}
      {...rest}
    />
  );
};

export default SVGIcon;
