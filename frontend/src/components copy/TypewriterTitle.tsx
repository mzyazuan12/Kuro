import React, { useState, useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';

interface TypewriterTitleProps {
  title: string;
  className?: string;
  speed?: number; // Milliseconds per character
}

/**
 * Animated title component with typewriter effect and fade transition
 */
export function TypewriterTitle({ title, className = '', speed = 30 }: TypewriterTitleProps) {
  const [displayedTitle, setDisplayedTitle] = useState(title);
  const [isTyping, setIsTyping] = useState(false);
  const prevTitleRef = useRef<string>(title);
  const isInitialMount = useRef<boolean>(true);
  const timeoutRefs = useRef<NodeJS.Timeout[]>([]);

  useEffect(() => {
    // Clear any existing timeouts
    timeoutRefs.current.forEach(clearTimeout);
    timeoutRefs.current = [];

    // If title hasn't changed, don't re-animate
    if (prevTitleRef.current === title) {
      if (isInitialMount.current) {
        setDisplayedTitle(title);
        isInitialMount.current = false;
      }
      return;
    }

    const prevTitle = prevTitleRef.current;
    
    // On initial mount, just set the title without animation
    if (isInitialMount.current) {
      setDisplayedTitle(title);
      prevTitleRef.current = title;
      isInitialMount.current = false;
      return;
    }

    // Title has changed after initial mount - animate the change
    prevTitleRef.current = title;

    // If switching from one title to another, fade out first
    if (prevTitle && prevTitle !== title) {
      setIsTyping(false);
      // Start typing new title after a brief delay
      const fadeOutDelay = setTimeout(() => {
        setDisplayedTitle('');
        setIsTyping(true);
        typeText(title, 0);
      }, 150);
      timeoutRefs.current.push(fadeOutDelay);
    } else {
      // New title (shouldn't happen after initial mount, but handle it)
      setIsTyping(true);
      typeText(title, 0);
    }

    return () => {
      timeoutRefs.current.forEach(clearTimeout);
    };
  }, [title, speed]);

  const typeText = (text: string, index: number) => {
    if (index < text.length) {
      setDisplayedTitle(text.slice(0, index + 1));
      const timeout = setTimeout(() => {
        typeText(text, index + 1);
      }, speed);
      timeoutRefs.current.push(timeout);
    } else {
      setIsTyping(false);
    }
  };

  return (
    <AnimatePresence mode="wait">
      <motion.span
        key={displayedTitle}
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        transition={{ duration: 0.2 }}
        className={className}
      >
        {displayedTitle}
        {isTyping && (
          <motion.span
            animate={{ opacity: [1, 0] }}
            transition={{ duration: 0.8, repeat: Infinity, repeatType: 'reverse' }}
            className="inline-block w-[2px] h-[1em] ml-[1px] bg-current align-text-bottom"
          />
        )}
      </motion.span>
    </AnimatePresence>
  );
}

