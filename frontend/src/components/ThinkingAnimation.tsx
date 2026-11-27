import React, { useState, useEffect } from 'react';
import { Brain } from 'lucide-react';

interface ThinkingAnimationProps {
  onComplete?: () => void;
  duration?: number; // in milliseconds
  text?: string; // optional custom label
  subtitle?: string;
  className?: string;
}

export function ThinkingAnimation({ onComplete, duration = 3000, text, subtitle, className }: ThinkingAnimationProps) {
  const [currentIndex, setCurrentIndex] = useState(0);
  const displayText = text || "Thinking...";

  useEffect(() => {
    const interval = setInterval(() => {
      setCurrentIndex(prev => {
        if (prev >= displayText.length - 1) {
          return 0; // Reset animation
        }
        return prev + 1;
      });
    }, 200);

    // Complete after duration
    const timeout = setTimeout(() => {
      if (onComplete) {
        onComplete();
      }
    }, duration);

    return () => {
      clearInterval(interval);
      clearTimeout(timeout);
    };
  }, [onComplete, duration, displayText.length]);

  return (
    <div className={`flex flex-col items-center justify-center py-8 ${className || ''}`}>
      <Brain className="w-8 h-8 text-blue-500 mb-4 animate-pulse" />
      
      <div className="text-xl font-medium flex">
        {displayText.split('').map((char, index) => (
          <span
            key={index}
            className={`transition-all duration-300 ${
              index <= currentIndex
                ? 'text-gray-900 dark:text-white'
                : 'text-gray-400 dark:text-gray-500'
            }`}
            style={{
              animationDelay: `${index * 100}ms`,
              textShadow: index <= currentIndex 
                ? '0 0 15px rgba(17,24,39,0.3), 0 0 25px rgba(17,24,39,0.2), 0 0 35px rgba(17,24,39,0.1)'
                : 'none',
              filter: index <= currentIndex ? 'brightness(1.2)' : 'none'
            }}
          >
            {char}
          </span>
        ))}
      </div>
      
      <div className="mt-4 text-sm text-gray-500 dark:text-gray-400">
        {subtitle || "Processing your request..."}
      </div>
    </div>
  );
}