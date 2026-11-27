import React, { useEffect, useState } from 'react';
import { MessageSquare } from 'lucide-react';

export function ChatLoading() {
  const [dots, setDots] = useState(0);
  useEffect(() => {
    const id = setInterval(() => setDots((d) => (d + 1) % 4), 350);
    return () => clearInterval(id);
  }, []);

  const dotsText = '.'.repeat(dots).padEnd(3, ' ');

  return (
    <>
      <style>{`
        .shimmer-text {
          background: linear-gradient(90deg, rgba(107,114,128,0.6) 0%, rgba(17,24,39,1) 50%, rgba(107,114,128,0.6) 100%);
          background-size: 200% 100%;
          -webkit-background-clip: text;
          background-clip: text;
          -webkit-text-fill-color: transparent;
          color: rgb(17,24,39);
          animation: shimmer 2s infinite linear;
        }
        .dark .shimmer-text {
          background: linear-gradient(90deg, rgba(255,255,255,0.4) 0%, rgba(255,255,255,0.9) 50%, rgba(255,255,255,0.4) 100%);
          color: rgba(255,255,255,0.9);
        }
        @keyframes shimmer {
          0% { background-position: 100% 0; }
          100% { background-position: -100% 0; }
        }
      `}</style>
      <div className="flex items-center gap-3">
        <div className="relative w-8 h-8 flex items-center justify-center">
          <div className="absolute w-8 h-8 bg-gray-200 dark:bg-gray-700 rounded-full animate-pulse" />
          <MessageSquare className="relative w-4 h-4 text-gray-700 dark:text-gray-300" />
        </div>
        <div className="text-sm text-gray-600 dark:text-gray-300">
          <span className="shimmer-text">Thinking</span>
          <span>{dotsText}</span>
        </div>
      </div>
    </>
  );
}

