import React from 'react';
import { motion } from 'framer-motion';

interface ThinkModeAnimationProps {
  durationMs?: number;
}

// Minimal, sleek Think Mode animation (black/white, v0-style)
export function ThinkModeAnimation({ durationMs: _durationMs = 4500 }: ThinkModeAnimationProps) {
  // Preserve prop for API stability (and to avoid unused-param linting) without rendering it.
  void _durationMs;
  return (
    <div className="w-full">
      <div className="flex items-center gap-3">
        {/* Subtle "core" indicator - Updated to match ChatGPTLayout theme */}
        <div className="relative w-9 h-9 rounded-full border border-gray-200 dark:border-white/10 bg-gray-100/50 dark:bg-white/5 backdrop-blur">
          <motion.div
            className="absolute inset-0 rounded-full"
            animate={{ opacity: [0.25, 0.55, 0.25] }}
            transition={{ duration: 1.4, repeat: Infinity, ease: 'easeInOut' }}
            style={{
              boxShadow: '0 0 0 1px rgba(0,0,0,0.05) inset',
            }}
          />
          <motion.div
            className="absolute left-1/2 top-1/2 w-1.5 h-1.5 -translate-x-1/2 -translate-y-1/2 rounded-full bg-gray-700 dark:bg-white/70"
            animate={{ scale: [1, 1.35, 1] }}
            transition={{ duration: 1.1, repeat: Infinity, ease: 'easeInOut' }}
          />
        </div>

        {/* Removed Thinking text to avoid congestion - visual indicator only */}
      </div>

      {/* Slim shimmer line (moves left -> right) - Updated to match ChatGPTLayout theme */}
      <div className="mt-3 h-[2px] w-full rounded-full bg-gray-200 dark:bg-white/10 overflow-hidden">
        <motion.div
          className="h-full w-1/3 bg-gradient-to-r from-transparent via-gray-400/40 to-transparent dark:via-white/40"
          animate={{ x: ['-40%', '140%'] }}
          transition={{ duration: 1.25, repeat: Infinity, ease: 'linear' }}
        />
      </div>

    </div>
  );
}

