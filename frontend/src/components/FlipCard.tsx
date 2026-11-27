import React from 'react';
import { RefreshCw, HelpCircle, CheckCircle } from 'lucide-react';

interface FlipCardProps {
  isFlipped: boolean;
  onToggle: () => void;
  front: React.ReactNode;
  back: React.ReactNode;
}

export const FlipCard: React.FC<FlipCardProps> = ({ isFlipped, onToggle, front, back }) => {
  return (
    <div className="w-full max-w-2xl mx-auto font-sans group perspective-1000">
      {/* CSS for 3D Flip */}
      <style>{`
        .perspective-1000 { perspective: 1000px; }
        .transform-style-3d { transform-style: preserve-3d; }
        .backface-hidden { backface-visibility: hidden; }
        .rotate-y-180 { transform: rotateY(180deg); }
      `}</style>

      {/* Card Container */}
      <div 
        className={`relative w-full min-h-[320px] transition-transform duration-700 transform-style-3d cursor-pointer ${isFlipped ? 'rotate-y-180' : ''}`}
        onClick={onToggle}
      >
        
        {/* --- FRONT SIDE (Question) --- */}
        <div className="absolute inset-0 w-full h-full backface-hidden">
          <div className="h-full rounded-2xl border border-gray-200 dark:border-white/10 bg-white dark:bg-[#0A0A0A] shadow-sm overflow-hidden flex flex-col">
            
            {/* Header */}
            <div className="p-5 border-b border-gray-200 dark:border-white/5 flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="p-1.5 rounded-lg bg-gray-100 dark:bg-white/5 border border-gray-200 dark:border-white/10">
                  <HelpCircle className="w-4 h-4 text-gray-700 dark:text-white/70" />
                </div>
                <div className="space-y-0.5">
                  <h3 className="text-sm font-medium text-gray-900 dark:text-white">
                    Question
                  </h3>
                  <p className="text-[10px] uppercase tracking-wider text-gray-500 dark:text-white/40">
                    Tap to reveal
                  </p>
                </div>
              </div>
              <div className="text-right">
                <div className="h-2 w-2 rounded-full bg-gray-400 dark:bg-white/20 ring-4 ring-gray-100 dark:ring-white/5" />
              </div>
            </div>

            {/* Content Body */}
            <div className="flex-1 p-6 flex items-center justify-center bg-gray-50/50 dark:bg-white/[0.02]">
              <div className="text-center text-lg md:text-xl font-light text-gray-900 dark:text-white leading-relaxed">
                {front}
              </div>
            </div>

            {/* Footer */}
            <div className="p-4 border-t border-gray-200 dark:border-white/5 bg-gray-50/50 dark:bg-white/[0.02]">
               <div className="flex items-center justify-center gap-2 text-xs text-gray-500 dark:text-white/40">
                  <RefreshCw className="w-3 h-3" />
                  <span>Click card to flip</span>
               </div>
            </div>
          </div>
        </div>

        {/* --- BACK SIDE (Answer) --- */}
        <div className="absolute inset-0 w-full h-full backface-hidden rotate-y-180">
          <div className="h-full rounded-2xl border border-gray-200 dark:border-white/10 bg-white dark:bg-[#0A0A0A] shadow-sm overflow-hidden flex flex-col">
            
            {/* Header */}
            <div className="p-5 border-b border-gray-200 dark:border-white/5 flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="p-1.5 rounded-lg bg-gray-100 dark:bg-white/5 border border-gray-200 dark:border-white/10">
                  <CheckCircle className="w-4 h-4 text-gray-700 dark:text-white/70" />
                </div>
                <div className="space-y-0.5">
                  <h3 className="text-sm font-medium text-gray-900 dark:text-white">
                    Answer
                  </h3>
                  <p className="text-[10px] uppercase tracking-wider text-gray-500 dark:text-white/40">
                    Revealed
                  </p>
                </div>
              </div>
              <div className="text-right">
                 <div className="h-2 w-2 rounded-full bg-gray-900 dark:bg-white ring-4 ring-gray-200 dark:ring-white/10" />
              </div>
            </div>

            {/* Content Body */}
            <div className="flex-1 p-6 flex items-center justify-center bg-gray-50/50 dark:bg-white/[0.02]">
              <div className="text-center text-lg md:text-xl font-light text-gray-900 dark:text-white leading-relaxed">
                {back}
              </div>
            </div>

            {/* Footer */}
            <div className="p-4 border-t border-gray-200 dark:border-white/5 bg-gray-50/50 dark:bg-white/[0.02]">
               <div className="flex items-center justify-center gap-2 text-xs text-gray-500 dark:text-white/40">
                  <RefreshCw className="w-3 h-3" />
                  <span>Click to hide answer</span>
               </div>
            </div>
          </div>
        </div>

      </div>
    </div>
  );
};