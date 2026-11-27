import React, { useEffect, useRef } from 'react';
import { motion } from 'framer-motion';

type DesmosCalculatorProps = {
  /** LaTeX, e.g., y=x^2 or y=sin(x) */
  latex?: string;
  /** Optional initial math bounds */
  bounds?: { left: number; right: number; top: number; bottom: number };
  /** Height in pixels (width fills container) */
  height?: number;
  /** Show/hide UI chrome */
  options?: Record<string, any>;
  /** Optional callback to access the calculator instance */
  onReady?: (calc: any) => void;
  /** Optional message id to persist graph state */
  messageId?: string;
  /** Optional previously saved Desmos state to restore */
  initialState?: any;
  /** Optional callback whenever state changes */
  onStateChange?: (state: any) => void;
};


export const DesmosCalculator: React.FC<DesmosCalculatorProps> = ({
  latex,
  bounds,
  height = 360,
  options,
  onReady,
  messageId,
  initialState,
  onStateChange,
}) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const calcRef = useRef<any>(null);

  useEffect(() => {
    const container = containerRef.current;
    if (!container || typeof (window as any).Desmos === 'undefined') return;

    // Create calculator
    const calc = (window as any).Desmos.GraphingCalculator(container, {
      keypad: true,
      expressions: true,
      settingsMenu: true,
      zoomButtons: true,
      border: true,
      ...options,
    });
    calcRef.current = calc;
    if (initialState) {
      try { calc.setState(initialState); } catch { }
    } else if (latex) {
      calc.setExpression({ id: 'expr-1', latex });
    }
    if (bounds) {
      try { calc.setMathBounds(bounds); } catch { }
    }
    onReady?.(calc);

    return () => {
      try { calc.destroy?.(); } catch { }
      calcRef.current = null;
    };
  }, []); // init once

  useEffect(() => {
    if (!calcRef.current) return;
    if (initialState) {
      try { calcRef.current.setState(initialState); } catch { }
      return;
    }
    if (latex) {
      try { calcRef.current.setExpression({ id: 'expr-1', latex }); } catch { }
    }
  }, [latex, initialState]);

  useEffect(() => {
    if (calcRef.current && bounds) {
      try { calcRef.current.setMathBounds(bounds); } catch { }
    }
  }, [bounds]);

  // Persist graph state when it changes, if messageId provided
  useEffect(() => {
    if (!calcRef.current || !messageId) return;
    const calc = calcRef.current;
    const handler = () => {
      try {
        const state = calc.getState();
        onStateChange?.(state);
        fetch(`/api/messages/${encodeURIComponent(messageId)}/graph-state`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ state }),
        }).catch(() => { });
      } catch { }
    };
    try {
      calc.observeEvent('change', handler);
    } catch {
      // Fallback: poll once after init
      try { handler(); } catch { }
    }
    return () => {
      try { calc.unobserveEvent?.('change', handler); } catch { }
    };
  }, [messageId]);

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
      className="w-full"
    >
      <div
        ref={containerRef}
        style={{ width: '100%', height }}
        className="rounded-lg overflow-hidden border border-dark-200 dark:border-dark-600 bg-white dark:bg-dark-700"
      />
    </motion.div>
  );
};


