import { useEffect, useMemo, useRef, useState } from 'react';
import { MathMarkdown } from './MathMarkdown';

type TypewriterMarkdownProps = {
  content: string;
  enabled?: boolean;
  className?: string;
  /**
   * Optional callback when the reveal completes.
   */
  onDone?: () => void;
};

function prefersReducedMotion(): boolean {
  if (typeof window === 'undefined') return true;
  try {
    return window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  } catch {
    return false;
  }
}

export function TypewriterMarkdown({
  content,
  enabled = true,
  className,
  onDone,
}: TypewriterMarkdownProps) {
  const full = content || '';
  const [shown, setShown] = useState<string>(enabled ? '' : full);
  const doneRef = useRef<boolean>(!enabled);
  const onDoneRef = useRef(onDone);
  
  useEffect(() => {
    onDoneRef.current = onDone;
  }, [onDone]);

  const shouldAnimate = useMemo(() => {
    if (!enabled) return false;
    if (!full) return false;
    if (prefersReducedMotion()) return false;
    return true;
  }, [enabled, full]);

  useEffect(() => {
    if (!shouldAnimate) {
      doneRef.current = true;
      setShown(full);
      return;
    }

    if (doneRef.current) {
      setShown(full);
      return;
    }

    const len = full.length;
    const targetMs = Math.min(1100, Math.max(260, Math.round(len * 1.2)));
    const tickMs = 16;
    const steps = Math.max(10, Math.round(targetMs / tickMs));
    const chunk = Math.max(2, Math.ceil(len / steps));

    let idx = 0;
    const timer = window.setInterval(() => {
      idx = Math.min(len, idx + chunk);
      setShown(full.slice(0, idx));
      if (idx >= len) {
        window.clearInterval(timer);
        doneRef.current = true;
        onDoneRef.current?.();
      }
    }, tickMs);

    return () => {
      window.clearInterval(timer);
    };
  }, [full, shouldAnimate]);

  const isDone = doneRef.current || !shouldAnimate;

  return (
    <div className={className}>
      <MathMarkdown content={shown} />
      {!isDone && (
        <span className="inline-block ml-1 align-baseline text-neutral-500 dark:text-neutral-400 animate-pulse select-none">
          ▍
        </span>
      )}
    </div>
  );
}


