import { useEffect, useRef, useState, useMemo } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { ChevronDown, ChevronRight, Clock } from 'lucide-react';
import { MathMarkdown } from './MathMarkdown';

interface ReasoningContainerProps {
  reasoning: string;
  isStreaming: boolean;
  thinkingTime?: number;
  reasoningTokens?: number;
  onComplete?: () => void;
  hasContent?: boolean; // New prop to detect if real output has arrived
}

// Chunk interface for animated text blocks
interface TextChunk {
  id: number;
  text: string;
  isVisible: boolean;
  displayedChars: number;
}

export function ReasoningContainer({
  reasoning,
  isStreaming,
  thinkingTime,
  reasoningTokens,
  onComplete,
  hasContent = false, // Default to false
}: ReasoningContainerProps) {
  const [isExpanded, setIsExpanded] = useState(false);
  const [elapsedTime, setElapsedTime] = useState(0);
  const [chunks, setChunks] = useState<TextChunk[]>([]);
  const [processedLength, setProcessedLength] = useState(0);
  const scrollRef = useRef<HTMLDivElement>(null);
  const contentRef = useRef<HTMLDivElement>(null);
  const animationRef = useRef<number | null>(null);
  const lastReasoningRef = useRef<string>('');

  // Chunk size configuration
  const CHUNK_SIZE = 80; // Characters per chunk
  const CHARS_PER_FRAME = 3; // Characters to reveal per animation frame

  // Live timer effect when streaming
  useEffect(() => {
    if (!isStreaming) {
      if (thinkingTime) setElapsedTime(thinkingTime);
      return;
    }

    const startTime = Date.now();
    const timer = setInterval(() => {
      setElapsedTime((Date.now() - startTime) / 1000);
    }, 100);

    return () => clearInterval(timer);
  }, [isStreaming, thinkingTime]);

  // Process new incoming reasoning text into chunks
  useEffect(() => {
    if (!isStreaming || hasContent) {
      // Not streaming or content arrived - show everything immediately
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current);
        animationRef.current = null;
      }
      setChunks([]);
      setProcessedLength(0);
      lastReasoningRef.current = '';
      return;
    }

    if (!reasoning) {
      setChunks([]);
      setProcessedLength(0);
      lastReasoningRef.current = '';
      return;
    }

    // Check if we have new text to process
    const newText = reasoning.slice(processedLength);
    if (newText.length >= CHUNK_SIZE || (newText.length > 0 && reasoning.length === reasoning.length)) {
      // Create new chunks from the new text
      const newChunks: TextChunk[] = [];
      let remainingText = newText;
      let chunkId = chunks.length;

      while (remainingText.length > 0) {
        // Try to break at word boundaries or punctuation
        let breakPoint = CHUNK_SIZE;
        if (remainingText.length > CHUNK_SIZE) {
          // Look for natural break points
          const searchRange = remainingText.slice(0, Math.min(CHUNK_SIZE + 20, remainingText.length));
          const lastSpace = searchRange.lastIndexOf(' ');
          const lastNewline = searchRange.lastIndexOf('\n');
          const lastPeriod = searchRange.lastIndexOf('. ');

          breakPoint = Math.max(lastNewline, lastPeriod + 1, lastSpace);
          if (breakPoint <= 0 || breakPoint > CHUNK_SIZE + 20) {
            breakPoint = Math.min(CHUNK_SIZE, remainingText.length);
          }
        } else {
          breakPoint = remainingText.length;
        }

        const chunkText = remainingText.slice(0, breakPoint);
        newChunks.push({
          id: chunkId++,
          text: chunkText,
          isVisible: true,
          displayedChars: 0, // Start with no characters visible
        });
        remainingText = remainingText.slice(breakPoint);
      }

      if (newChunks.length > 0) {
        setChunks(prev => [...prev, ...newChunks]);
        setProcessedLength(reasoning.length - remainingText.length);
      }
    }

    lastReasoningRef.current = reasoning;
  }, [reasoning, isStreaming, hasContent, processedLength, chunks.length]);

  // Typewriter animation for chunks
  useEffect(() => {
    if (!isStreaming || hasContent || chunks.length === 0) {
      return;
    }

    const animate = () => {
      setChunks(prevChunks => {
        let updated = false;
        const newChunks = prevChunks.map(chunk => {
          if (chunk.displayedChars < chunk.text.length) {
            updated = true;
            return {
              ...chunk,
              displayedChars: Math.min(chunk.displayedChars + CHARS_PER_FRAME, chunk.text.length),
            };
          }
          return chunk;
        });

        if (updated) {
          animationRef.current = requestAnimationFrame(animate);
        }

        return newChunks;
      });
    };

    animationRef.current = requestAnimationFrame(animate);

    return () => {
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current);
        animationRef.current = null;
      }
    };
  }, [chunks.length, isStreaming, hasContent]);

  // Handle completion
  useEffect(() => {
    if (!isStreaming || hasContent) {
      if (reasoning && onComplete) {
        const timeout = setTimeout(onComplete, 600);
        return () => clearTimeout(timeout);
      }
    }
  }, [isStreaming, hasContent, reasoning, onComplete]);

  // Auto-scroll logic with smooth behavior
  useEffect(() => {
    if (isExpanded && isStreaming && scrollRef.current) {
      const el = scrollRef.current;
      // Smooth auto-scroll for streaming tokens
      requestAnimationFrame(() => {
        el.scrollTo({ top: el.scrollHeight, behavior: 'smooth' });
      });
    }
  }, [chunks, isExpanded, isStreaming]);

  // Auto-expand on start
  useEffect(() => {
    if (isStreaming && !isExpanded) setIsExpanded(true);
  }, [isStreaming]);

  // Reset chunks when reasoning changes significantly (new message)
  useEffect(() => {
    if (!reasoning) {
      setChunks([]);
      setProcessedLength(0);
    }
  }, [reasoning]);

  const formattedTime = (val: number) => {
    if (val < 60) return `${val.toFixed(1)}s`;
    const m = Math.floor(val / 60);
    const s = (val % 60).toFixed(0);
    return `${m}m ${s}s`;
  };

  // Rendered content - either animated chunks or static text
  const renderedContent = useMemo(() => {
    // When not streaming (Thought Process mode), show all text at once with no animation
    if (!isStreaming || hasContent) {
      return (
        <div className="reasoning-text-static">
          <MathMarkdown
            content={reasoning}
            className="text-[13px] leading-relaxed !text-gray-600 dark:!text-white/50"
          />
        </div>
      );
    }

    // When streaming, show animated chunks with cursor at the end of last displayed char
    // Find if we're still animating (any chunk not fully revealed)
    const lastActiveChunkIndex = chunks.findIndex(c => c.displayedChars < c.text.length);
    const cursorAfterChunkIndex = lastActiveChunkIndex === -1 ? chunks.length - 1 : lastActiveChunkIndex;

    return (
      <>
        {chunks.map((chunk, index) => (
          <motion.span
            key={chunk.id}
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{
              duration: 0.3,
              ease: 'easeOut',
              delay: index * 0.02 // Staggered fade-in from top to bottom
            }}
            className="reasoning-chunk"
          >
            {chunk.text.slice(0, chunk.displayedChars)}
            {/* Render cursor inline after the last displayed character */}
            {index === cursorAfterChunkIndex && (
              <span className="inline-block w-1.5 h-3.5 ml-0.5 align-middle bg-gray-400 dark:bg-white/50 animate-pulse rounded-[1px]" />
            )}
          </motion.span>
        ))}
      </>
    );
  }, [chunks, isStreaming, hasContent, reasoning]);

  if (!reasoning && !isStreaming) return null;

  return (
    <div className="w-full max-w-3xl mx-auto mb-4 font-sans group">
      <style>
        {`
          @keyframes shimmer-white {
            0% { background-position: 200% center; }
            100% { background-position: -200% center; }
          }
          .animate-shimmer-white {
            background: linear-gradient(
              to right,
              rgb(156 163 175) 0%,
              rgb(255 255 255) 50%,
              rgb(156 163 175) 100%
            );
            background-size: 200% auto;
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            animation: shimmer-white 3s linear infinite;
          }
          .dark .animate-shimmer-white {
            background: linear-gradient(
              to right,
              rgb(107 114 128) 0%,
              rgb(255 255 255) 50%,
              rgb(107 114 128) 100%
            );
            background-size: 200% auto;
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
          }
        `}
      </style>
      {/* Header / Toggle - Redesigned to be invisible and pushed up */}
      <button
        onClick={() => setIsExpanded(!isExpanded)}
        className="flex items-center gap-2 py-1 text-sm transition-all duration-200 outline-none w-full text-left bg-transparent border-none"
      >
        <span className={`font-medium tracking-tight transition-colors text-[13px] ${isStreaming && !hasContent
          ? "animate-shimmer-white"
          : "text-gray-500 dark:text-white/40 group-hover:text-gray-900 dark:group-hover:text-white/80"
          }`}>
          {isStreaming && !hasContent ? "Reasoning" : "Thought Process"}
        </span>

        {/* Live Timer / Token Count */}
        <div className="flex items-center gap-2 ml-2 opacity-60 text-xs text-gray-500 dark:text-white/40 font-mono translate-y-[0.5px]">
          {(elapsedTime > 0 || thinkingTime) && (
            <span className="flex items-center gap-1">
              <Clock className="w-3 h-3" />
              {formattedTime(isStreaming && !hasContent ? elapsedTime : (thinkingTime || 0))}
            </span>
          )}
          {reasoningTokens && (
            <>
              <span>·</span>
              <span>{reasoningTokens.toLocaleString()} tokens</span>
            </>
          )}
        </div>

        <div className="ml-auto opacity-0 group-hover:opacity-100 transition-opacity">
          {isExpanded ? <ChevronDown className="w-4 h-4 text-gray-500 dark:text-white/40" /> : <ChevronRight className="w-4 h-4 text-gray-500 dark:text-white/40" />}
        </div>
      </button>

      {/* Content Area */}
      <AnimatePresence initial={false}>
        {isExpanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.3, ease: [0.23, 1, 0.32, 1] }} // Bezier for "Apple-like" smooth drop
            className="overflow-hidden"
          >
            <div className="flex pl-3">
              {/* Vertical decorative line - Subtle solid line as requested */}
              <div className="w-[1px] bg-gray-200 dark:bg-white/10 mr-4 flex-shrink-0" />

              <div className="relative flex-1 py-2 min-w-0">

                {/* Top Fade Mask */}
                <div className="absolute top-0 left-0 right-0 h-4 bg-gradient-to-b from-white dark:from-[#050505] to-transparent z-10 pointer-events-none" />

                <div
                  ref={scrollRef}
                  className="max-h-[300px] overflow-y-auto pr-2 aesthetic-scrollbar"
                  style={{
                    // CSS Mask for fading edges
                    maskImage: 'linear-gradient(to bottom, transparent, black 15px, black calc(100% - 15px), transparent)',
                    WebkitMaskImage: 'linear-gradient(to bottom, transparent, black 15px, black calc(100% - 15px), transparent)'
                  }}
                >
                  {/* Spacer for mask */}
                  <div className="h-4" />

                  <div
                    ref={contentRef}
                    className={`text-[13px] leading-relaxed text-gray-600 dark:text-white/50 font-sans selection:bg-gray-900/20 dark:selection:bg-white/20 selection:text-gray-900 dark:selection:text-white ${isStreaming && !hasContent ? 'whitespace-pre-wrap' : ''}`}
                  >
                    {renderedContent}
                  </div>

                  {/* Spacer for mask */}
                  <div className="h-4" />
                </div>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
