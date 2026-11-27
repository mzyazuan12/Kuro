import React, { useEffect, useState } from 'react';
import { Layers, CheckCircle2, Loader2 } from 'lucide-react';

interface FlashcardLoadingAnimationProps {
  onComplete?: () => void;
  durationMs?: number;
}

export function FlashcardLoadingAnimation({ onComplete, durationMs = 4000 }: FlashcardLoadingAnimationProps) {
  const [cardsGenerated, setCardsGenerated] = useState(0);
  const totalCards = 10; // Simulated target

  useEffect(() => {
    const interval = durationMs / totalCards;
    const timer = setInterval(() => {
      setCardsGenerated(prev => {
        if (prev >= totalCards) {
          clearInterval(timer);
          onComplete?.();
          return prev;
        }
        return prev + 1;
      });
    }, interval);

    return () => clearInterval(timer);
  }, [onComplete, durationMs]);

  return (
    <div className="w-full max-w-2xl mx-auto font-sans">
      <div className="relative rounded-2xl border border-gray-200 dark:border-white/10 bg-white dark:bg-[#0A0A0A] shadow-sm overflow-hidden">
        {/* Header */}
        <div className="p-5 border-b border-gray-200 dark:border-white/5 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-gray-100 dark:bg-white/5 flex items-center justify-center border border-gray-200 dark:border-white/10">
              <Layers className="w-5 h-5 text-gray-700 dark:text-white/70" />
            </div>
            <div>
              <h3 className="text-base font-medium text-gray-900 dark:text-white">Creating Flashcards</h3>
              <p className="text-xs text-gray-500 dark:text-white/40">Extracting key concepts</p>
            </div>
          </div>
          <div className="flex items-center gap-2 px-3 py-1 rounded-full bg-gray-100 dark:bg-white/5 border border-gray-200 dark:border-white/10">
            <span className="text-sm font-medium text-gray-900 dark:text-white tabular-nums">
              {cardsGenerated} <span className="text-gray-500 dark:text-white/40">/ {totalCards}</span>
            </span>
          </div>
        </div>

        {/* Content Area - Simple card stack */}
        <div className="p-6 bg-gray-50/50 dark:bg-white/[0.02] min-h-[200px] flex flex-col items-center justify-center relative">
          
          {/* Central Stack Animation */}
          <div className="relative w-full max-w-md h-32 flex items-center justify-center">
             {/* Background stack hints */}
             <div className="absolute w-64 h-40 bg-gray-100 dark:bg-white/5 border border-gray-200 dark:border-white/5 rounded-xl transform -rotate-6 scale-90 translate-y-4" />
             <div className="absolute w-64 h-40 bg-gray-100 dark:bg-white/5 border border-gray-200 dark:border-white/5 rounded-xl transform rotate-3 scale-95 translate-y-2" />
             
             {/* Active Card */}
             <div className="absolute w-64 h-40 bg-white dark:bg-[#111] border border-gray-200 dark:border-white/10 rounded-xl shadow-lg flex flex-col p-4">
                <div className="flex items-center justify-between mb-3">
                   <div className="w-16 h-2 bg-gray-200 dark:bg-white/10 rounded animate-pulse" />
                   <div className="w-3 h-3 rounded-full bg-gray-200 dark:bg-white/10 animate-pulse" />
                </div>
                <div className="space-y-2">
                   <div className="w-full h-2 bg-gray-200 dark:bg-white/10 rounded animate-pulse" />
                   <div className="w-5/6 h-2 bg-gray-200 dark:bg-white/10 rounded animate-pulse" />
                   <div className="w-4/6 h-2 bg-gray-200 dark:bg-white/10 rounded animate-pulse" />
                </div>
                <div className="mt-auto flex justify-center">
                   <div className="text-[10px] text-gray-500 dark:text-white/40 font-mono">GENERATING...</div>
                </div>
             </div>
          </div>

          <div className="mt-8 text-center space-y-1">
             <div className="flex items-center gap-2 justify-center text-sm text-gray-700 dark:text-white/70">
                {cardsGenerated < totalCards ? (
                  <>
                    <Loader2 className="w-3.5 h-3.5 animate-spin text-gray-700 dark:text-white/70" />
                    <span>Processing source material...</span>
                  </>
                ) : (
                  <>
                    <CheckCircle2 className="w-3.5 h-3.5 text-gray-900 dark:text-white" />
                    <span>Deck Ready</span>
                  </>
                )}
             </div>
             <p className="text-xs text-gray-500 dark:text-white/40 max-w-xs mx-auto">
               Identifying key definitions, formulas, and relationships.
             </p>
          </div>
        </div>

        {/* Progress Bar */}
        <div className="h-1 w-full bg-gray-200 dark:bg-white/5">
           <div 
             className="h-full bg-gray-900 dark:bg-white transition-all duration-200"
             style={{ width: `${(cardsGenerated / totalCards) * 100}%` }}
           />
        </div>
      </div>
    </div>
  );
}
