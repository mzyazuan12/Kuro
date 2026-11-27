import React, { useState, useEffect, useRef, useCallback } from 'react';
import { X, GraduationCap, FileText, Award, ChevronLeft, ChevronRight } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { useUIStore } from '../store/ui-store';
import { PracticeExamDisplay } from './PracticeExamDisplay';
import { FlipCard } from './FlipCard';
import { MathMarkdown } from './MathMarkdown';
import { cn } from '../utils/cn';

// Progress Line Component for flashcards
function FlashcardProgressLine({ 
  totalCards, 
  currentIndex, 
  onCardClick 
}: { 
  totalCards: number; 
  currentIndex: number;
  onCardClick: (index: number) => void;
}) {
  return (
    <div className="flex items-center gap-1 py-3 px-2">
      {Array.from({ length: totalCards }).map((_, index) => {
        const isActive = index === currentIndex;
        const isPast = index < currentIndex;
        
        return (
          <button
            key={index}
            onClick={() => onCardClick(index)}
            className={`
              relative flex-1 h-1.5 rounded-full transition-all duration-300 cursor-pointer
              ${isActive 
                ? 'bg-gray-900 dark:bg-white shadow-[0_0_8px_rgba(0,0,0,0.3)] dark:shadow-[0_0_8px_rgba(255,255,255,0.4)]' 
                : isPast
                  ? 'bg-gray-500 dark:bg-white/50'
                  : 'bg-gray-200 dark:bg-white/10'
              }
              hover:bg-gray-600 dark:hover:bg-white/60
            `}
            title={`Card ${index + 1}`}
          >
            {isActive && (
              <motion.div
                layoutId="flashcardActiveIndicator"
                className="absolute -top-1 left-1/2 -translate-x-1/2 w-2 h-2 rounded-full bg-gray-900 dark:bg-white"
                initial={false}
                transition={{ type: "spring", stiffness: 500, damping: 30 }}
              />
            )}
          </button>
        );
      })}
    </div>
  );
}

export function StudySidebar() {
  const {
    isStudySidebarOpen,
    closeStudySidebar,
    activeStudyMessage,
    studySidebarWidth,
    setStudySidebarWidth,
    certificates,
    openCertificate
  } = useUIStore();

  const [activeTab, setActiveTab] = useState<'study' | 'certificates'>('study');
  const [isResizing, setIsResizing] = useState(false);
  const sidebarRef = useRef<HTMLDivElement>(null);
  const resizeFrameRef = useRef<number | null>(null);

  // Flashcard local state for the sidebar view
  const [currentCardIndex, setCurrentCardIndex] = useState(0);
  const [showAnswer, setShowAnswer] = useState(false);

  // Reset flashcard state when message changes
  useEffect(() => {
    setCurrentCardIndex(0);
    setShowAnswer(false);
  }, [activeStudyMessage?.id]);

  // Smooth Resizing Logic with requestAnimationFrame
  const handleMouseMove = useCallback((e: MouseEvent) => {
    if (!isResizing) return;

    // Cancel any pending frame
    if (resizeFrameRef.current) {
      cancelAnimationFrame(resizeFrameRef.current);
    }

    // Use requestAnimationFrame for smooth updates
    resizeFrameRef.current = requestAnimationFrame(() => {
      // Calculate new width (from right edge of screen)
      const newWidth = window.innerWidth - e.clientX;

      // Only enforce minimum width (200px), allow any maximum
      const clampedWidth = Math.max(200, newWidth);
      setStudySidebarWidth(clampedWidth);
    });
  }, [isResizing, setStudySidebarWidth]);

  const handleMouseUp = useCallback(() => {
    setIsResizing(false);
    document.body.style.cursor = '';
    document.body.style.userSelect = '';
    if (resizeFrameRef.current) {
      cancelAnimationFrame(resizeFrameRef.current);
      resizeFrameRef.current = null;
    }
  }, []);

  useEffect(() => {
    if (isResizing) {
      document.addEventListener('mousemove', handleMouseMove, { passive: true });
      document.addEventListener('mouseup', handleMouseUp);
      document.body.style.cursor = 'ew-resize';
      document.body.style.userSelect = 'none';
    }

    return () => {
      document.removeEventListener('mousemove', handleMouseMove);
      document.removeEventListener('mouseup', handleMouseUp);
      document.body.style.cursor = '';
      document.body.style.userSelect = '';
      if (resizeFrameRef.current) {
        cancelAnimationFrame(resizeFrameRef.current);
        resizeFrameRef.current = null;
      }
    };
  }, [isResizing, handleMouseMove, handleMouseUp]);

  const isExam = activeStudyMessage && ((activeStudyMessage.questions && activeStudyMessage.questions.length > 0) ||
    (activeStudyMessage.practice_exam?.questions && activeStudyMessage.practice_exam.questions.length > 0));

  const isFlashcard = activeStudyMessage && activeStudyMessage.flashcards && activeStudyMessage.flashcards.length > 0;

  // Flashcard Helpers
  const currentCard = isFlashcard ? activeStudyMessage!.flashcards![currentCardIndex] : null;
  const totalCards = isFlashcard ? activeStudyMessage!.flashcards!.length : 0;

  const goToNextCard = () => {
    if (currentCardIndex < totalCards - 1) {
      setCurrentCardIndex(prev => prev + 1);
      setShowAnswer(false);
    }
  };

  const goToPrevCard = () => {
    if (currentCardIndex > 0) {
      setCurrentCardIndex(prev => prev - 1);
      setShowAnswer(false);
    }
  };

  const handleCardClick = (index: number) => {
    setCurrentCardIndex(index);
    setShowAnswer(false);
  };

  return (
    <AnimatePresence>
      {isStudySidebarOpen && activeStudyMessage && (
        <motion.div
          ref={sidebarRef}
          initial={{ x: studySidebarWidth, opacity: 0 }}
          animate={{ x: 0, opacity: 1 }}
          exit={{ x: studySidebarWidth, opacity: 0 }}
          transition={{ type: 'spring', damping: 25, stiffness: 200 }}
          style={{ width: `${studySidebarWidth}px` }}
          className="fixed top-0 right-0 h-full z-40 flex bg-white dark:bg-[#0A0A0A] border-l border-gray-200 dark:border-white/5 shadow-2xl"
        >
          {/* Resizer Handle - ChatGPT Style (Subtle & Smooth) */}
            <div
              className={`absolute left-0 top-0 bottom-0 w-0.5 cursor-ew-resize group z-50 transition-all duration-150 ${isResizing
                  ? 'bg-gray-400/80 dark:bg-white/40 w-1'
                  : 'hover:w-1 hover:bg-gray-300/60 dark:hover:bg-white/20'
                }`}
              onMouseDown={(e) => {
                e.preventDefault();
                setIsResizing(true);
              }}
            >
              {/* Subtle grip dots indicator - ChatGPT style */}
              <div className={`absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 flex flex-col gap-1 transition-opacity duration-200 ${isResizing ? 'opacity-100' : 'opacity-0 group-hover:opacity-100'
                }`}>
                <div className={`w-1 h-1 rounded-full ${isResizing ? 'bg-gray-900 dark:bg-white' : 'bg-gray-400 dark:bg-white/40'
                  }`} />
                <div className={`w-1 h-1 rounded-full ${isResizing ? 'bg-gray-900 dark:bg-white' : 'bg-gray-400 dark:bg-white/40'
                  }`} />
                <div className={`w-1 h-1 rounded-full ${isResizing ? 'bg-gray-900 dark:bg-white' : 'bg-gray-400 dark:bg-white/40'
                  }`} />
              </div>
            </div>

            <div className="flex-1 flex flex-col h-full overflow-hidden">
              {/* Tabs - ChatGPT Style */}
              <div className="flex border-b border-gray-200 dark:border-white/5 bg-white dark:bg-[#0A0A0A]">
                <button
                  onClick={() => setActiveTab('study')}
                  className={cn(
                    "flex-1 py-3 text-xs font-medium transition-colors border-b-2",
                    activeTab === 'study' 
                      ? "border-gray-900 dark:border-white text-gray-900 dark:text-white" 
                      : "border-transparent text-gray-500 dark:text-white/40 hover:text-gray-900 dark:hover:text-white"
                  )}
                >
                  Study Mode
                </button>
                <button
                  onClick={() => setActiveTab('certificates')}
                  className={cn(
                    "flex-1 py-3 text-xs font-medium transition-colors border-b-2 flex items-center justify-center gap-2",
                    activeTab === 'certificates' 
                      ? "border-gray-900 dark:border-white text-gray-900 dark:text-white" 
                      : "border-transparent text-gray-500 dark:text-white/40 hover:text-gray-900 dark:hover:text-white"
                  )}
                >
                  <Award className="w-3 h-3" />
                  Certificates
                  {certificates.length > 0 && (
                    <span className="w-4 h-4 rounded-full bg-gray-900 dark:bg-white text-white dark:text-black text-[10px] flex items-center justify-center">
                      {certificates.length}
                    </span>
                  )}
                </button>
              </div>

              {/* Header Content Info */}
              <div className="flex items-center justify-between px-4 py-3 border-b border-gray-200 dark:border-white/5 bg-gray-50/30 dark:bg-white/[0.02]">
                <div className="flex items-center gap-3">
                  <div className={`p-2 rounded-lg transition-colors ${isExam
                      ? 'bg-gray-100 dark:bg-white/10 text-gray-900 dark:text-white'
                      : 'bg-gray-100 dark:bg-white/10 text-gray-900 dark:text-white'
                    }`}>
                    {activeTab === 'study' ? (
                      isExam ? <GraduationCap className="w-4 h-4" /> : <FileText className="w-4 h-4" />
                    ) : (
                      <Award className="w-4 h-4" />
                    )}
                  </div>
                  <div>
                    <h2 className="font-semibold text-sm text-gray-900 dark:text-white">
                      {activeTab === 'study' ? (isExam ? 'Practice Exam' : 'Flashcards') : 'My Certificates'}
                    </h2>
                    <p className="text-xs text-gray-500 dark:text-white/40">
                      {activeTab === 'study' 
                        ? (activeStudyMessage!.title || (isExam ? 'Exam Session' : 'Study Set'))
                        : `${certificates.length} earned`
                      }
                    </p>
                  </div>
                </div>
                <button
                  onClick={() => closeStudySidebar()}
                  className="p-1.5 hover:bg-gray-100 dark:hover:bg-white/10 rounded-lg transition-colors text-gray-500 dark:text-white/40 hover:text-gray-900 dark:hover:text-white"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>

              {/* Content Area - ChatGPT Style */}
              <div className="flex-1 overflow-y-auto p-4 aesthetic-scrollbar bg-white dark:bg-[#0A0A0A]">
                {activeTab === 'study' ? (
                  <>
                    {isExam && (
                      <motion.div
                        initial={{ opacity: 0, x: 20 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ duration: 0.3, ease: 'easeOut' }}
                      >
                        <PracticeExamDisplay message={activeStudyMessage!} />
                      </motion.div>
                    )}

                    {isFlashcard && currentCard && (
                      <motion.div
                        initial={{ opacity: 0, x: 20 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ duration: 0.3, ease: 'easeOut' }}
                        className="space-y-4"
                      >
                        {/* Progress Line */}
                        <div className="rounded-lg border border-gray-200 dark:border-white/10 bg-white dark:bg-[#0A0A0A] p-2">
                          <div className="flex justify-between items-center px-2 mb-1">
                            <span className="text-xs font-medium text-gray-500 dark:text-white/40">
                              Card {currentCardIndex + 1} of {totalCards}
                            </span>
                          </div>
                          <FlashcardProgressLine
                            totalCards={totalCards}
                            currentIndex={currentCardIndex}
                            onCardClick={handleCardClick}
                          />
                        </div>

                        <FlipCard
                          isFlipped={showAnswer}
                          onToggle={() => setShowAnswer(!showAnswer)}
                          front={
                            <div className="p-6">
                              <MathMarkdown content={String(currentCard.front ?? '')} className="text-lg text-gray-900 dark:text-white" />
                            </div>
                          }
                          back={
                            <div className="p-6">
                              <MathMarkdown content={String(currentCard.back ?? '')} className="text-lg text-gray-900 dark:text-white" />
                            </div>
                          }
                        />

                        {/* Flashcard Navigation */}
                        <div className="flex items-center justify-between gap-3">
                          <button
                            onClick={goToPrevCard}
                            disabled={currentCardIndex === 0}
                            className="flex items-center gap-2 flex-1 py-2.5 px-4 rounded-lg border border-gray-200 dark:border-white/10 bg-white dark:bg-white/5 hover:bg-gray-50 dark:hover:bg-white/10 disabled:opacity-50 disabled:cursor-not-allowed transition-all text-sm font-medium text-gray-900 dark:text-white justify-center"
                          >
                            <ChevronLeft className="w-4 h-4" />
                            Previous
                          </button>
                          <button
                            onClick={goToNextCard}
                            disabled={currentCardIndex === totalCards - 1}
                            className="flex items-center gap-2 flex-1 py-2.5 px-4 rounded-lg bg-gray-900 dark:bg-white text-white dark:text-gray-900 hover:bg-gray-800 dark:hover:bg-white/90 disabled:opacity-50 disabled:cursor-not-allowed transition-all text-sm font-medium justify-center"
                          >
                            Next
                            <ChevronRight className="w-4 h-4" />
                          </button>
                        </div>
                      </motion.div>
                    )}
                  </>
                ) : (
                  <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="space-y-4"
                  >
                    {certificates.length === 0 ? (
                      <div className="flex flex-col items-center justify-center py-20 text-center px-4">
                        <div className="w-16 h-16 rounded-full bg-gray-100 dark:bg-white/5 flex items-center justify-center mb-4">
                          <Award className="w-8 h-8 text-gray-300 dark:text-white/20" />
                        </div>
                        <h3 className="text-sm font-medium text-gray-900 dark:text-white mb-1">No certificates yet</h3>
                        <p className="text-xs text-gray-500 dark:text-white/40">Pass an exam to earn your first certificate!</p>
                      </div>
                    ) : (
                      certificates.map((cert) => (
                        <button
                          key={cert.id}
                          onClick={() => openCertificate(cert)}
                          className="w-full text-left p-4 rounded-xl border border-gray-200 dark:border-white/10 bg-gray-50/50 dark:bg-white/[0.02] hover:bg-gray-100 dark:hover:bg-white/[0.05] transition-all group"
                        >
                          <div className="flex items-start justify-between gap-4">
                            <div className="flex-1 min-w-0">
                              <h4 className="text-sm font-medium text-gray-900 dark:text-white truncate group-hover:text-blue-500 transition-colors">
                                {cert.courseName}
                              </h4>
                              <p className="text-xs text-gray-500 dark:text-white/40 mt-1">
                                Earned on {cert.date}
                              </p>
                            </div>
                            <div className="p-2 rounded-lg bg-white dark:bg-white/5 border border-gray-200 dark:border-white/10 text-gray-400 dark:text-white/20 group-hover:text-yellow-500 dark:group-hover:text-yellow-400 transition-colors">
                              <Award className="w-4 h-4" />
                            </div>
                          </div>
                        </button>
                      ))
                    )}
                  </motion.div>
                )}
              </div>
            </div>

        </motion.div>
      )}
    </AnimatePresence>
  );
}

