import React, { useState, useEffect, useMemo, useRef } from 'react';
import { Message, BackendPracticeExam, ExamQuestion, ExamOption } from '../types';
import { MathMarkdown } from './MathMarkdown';
import confetti from 'canvas-confetti';
import { useUIStore } from '../store/ui-store';
import { useUser } from '@supabase/auth-helpers-react';
import { motion, AnimatePresence } from 'framer-motion';
import { Check, X as XIcon, ChevronLeft, ChevronRight } from 'lucide-react';

interface PracticeExamDisplayProps {
  message: Message;
}

interface Answer {
  questionIndex: number;
  selectedOptionId: string | null;
}

// Helper function to convert backend format to frontend format
const convertBackendToFrontendFormat = (backendExam: BackendPracticeExam): {
  exam_title: string;
  questions: ExamQuestion[];
  total_questions: number;
  passing_score_percentage: number;
} => {
  const convertedQuestions: ExamQuestion[] = backendExam.questions.map((backendQuestion, index) => {
    // Convert options from object format to ExamOption array
    let options: ExamOption[] = [];
    
    if (Array.isArray(backendQuestion.options)) {
      // Handle array format (old format)
      options = backendQuestion.options.map((optionString, optionIndex) => {
        const match = optionString.match(new RegExp('^([A-D])\\)\\s*(.+)$'));
        if (match) {
          return {
            id: match[1],
            text: match[2]
          };
        } else {
          return {
            id: String.fromCharCode(65 + optionIndex),
            text: optionString
          };
        }
      });
    } else if (typeof backendQuestion.options === 'object' && backendQuestion.options !== null) {
      // Handle object format (new format) - options is {A: "A) text", B: "B) text", ...}
      options = Object.entries(backendQuestion.options).map(([key, value]) => {
        const optionString = String(value);
        // Handle format like "A) x³ + x² - 5x + C"
        const match = optionString.match(new RegExp('^([A-D])\\)\\s*(.+)$'));
        if (match) {
          return {
            id: match[1],
            text: match[2]
          };
        } else {
          // If no match, use the key as ID and the value as text
          return {
            id: key,
            text: optionString
          };
        }
      });
    }

    // Handle correct answer field - check both possible field names
    const correctAnswer = backendQuestion.correct_answer || backendQuestion.correct_answer_id;

    return {
      question_text: backendQuestion.question,
      question_type: 'multiple_choice',
      options: options,
      correct_answer_id: correctAnswer || 'A', // Default to 'A' if not found
      explanation: backendQuestion.explanation
    };
  });

  return {
    exam_title: backendExam.exam_title,
    questions: convertedQuestions,
    total_questions: convertedQuestions.length,
    passing_score_percentage: backendExam.passing_score_percentage || 70
  };
};

const renderMarkdown = (text: string) => <MathMarkdown content={String(text ?? '')} />;

// Typewriter Text Component
function TypewriterText({ text, onComplete, speed = 20 }: { text: string; onComplete?: () => void; speed?: number }) {
  const [displayedText, setDisplayedText] = useState('');
  const [isComplete, setIsComplete] = useState(false);
  
  useEffect(() => {
    setDisplayedText('');
    setIsComplete(false);
    let index = 0;
    const timer = setInterval(() => {
      if (index < text.length) {
        setDisplayedText(text.slice(0, index + 1));
        index++;
      } else {
        clearInterval(timer);
        setIsComplete(true);
        onComplete?.();
      }
    }, speed);
    
    return () => clearInterval(timer);
  }, [text, speed, onComplete]);
  
  return (
    <span>
      {displayedText}
      {!isComplete && <span className="animate-pulse">|</span>}
    </span>
  );
}

// Progress Line Component
function ProgressLine({ 
  totalQuestions, 
  currentIndex, 
  answeredIndices,
  onQuestionClick 
}: { 
  totalQuestions: number; 
  currentIndex: number;
  answeredIndices: Set<number>;
  onQuestionClick: (index: number) => void;
}) {
  return (
    <div className="flex items-center gap-1 py-4 px-2">
      {Array.from({ length: totalQuestions }).map((_, index) => {
        const isActive = index === currentIndex;
        const isAnswered = answeredIndices.has(index);
        const isPast = index < currentIndex;
        
        return (
          <button
            key={index}
            onClick={() => onQuestionClick(index)}
            className={`
              relative flex-1 h-1.5 rounded-full transition-all duration-300 cursor-pointer
              ${isActive 
                ? 'bg-gray-900 dark:bg-white shadow-[0_0_8px_rgba(0,0,0,0.3)] dark:shadow-[0_0_8px_rgba(255,255,255,0.4)]' 
                : isAnswered 
                  ? 'bg-gray-700 dark:bg-white/70' 
                  : isPast
                    ? 'bg-gray-400 dark:bg-white/40'
                    : 'bg-gray-200 dark:bg-white/10'
              }
              hover:bg-gray-600 dark:hover:bg-white/60
            `}
            title={`Question ${index + 1}`}
          >
            {isActive && (
              <motion.div
                layoutId="activeIndicator"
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

export function PracticeExamDisplay({ message }: PracticeExamDisplayProps) {
  // Check if we have practice exam data in the message
  const hasPracticeExamData = message.practice_exam && message.practice_exam.questions && message.practice_exam.questions.length > 0;
  
  // Convert backend format to frontend format if needed - use useMemo to prevent infinite re-renders
  const examData = useMemo(() => {
    if (hasPracticeExamData) {
      return convertBackendToFrontendFormat(message.practice_exam!);
    } else {
      // Normalize top-level questions (initial render path) to the frontend shape
      const rawQs = Array.isArray(message.questions) ? message.questions : [];
      const normalizedQs = rawQs.map((q: any) => {
        const questionText = String(q?.question ?? q?.question_text ?? '').trim();
        const options = q?.options ?? [];
        const ca = String(q?.correct_answer_id ?? q?.correct_answer ?? '').trim();
        const letter = (ca.match(/^[A-D]/i)?.[0] ?? ca.charAt(0) ?? '').toUpperCase();
        return {
          question_text: questionText,
          options,
          correct_answer_id: letter,
          explanation: q?.explanation ? String(q.explanation) : undefined,
        } as any;
      });
      return {
        exam_title: message.exam_title || 'Practice Exam',
        questions: normalizedQs,
        total_questions: (normalizedQs?.length || 0) || message.total_questions || 0,
        passing_score_percentage: message.passing_score_percentage || 70
      };
    }
  }, [hasPracticeExamData, message.practice_exam, message.exam_title, message.questions, message.total_questions, message.passing_score_percentage]);
  
  // Additional validation to ensure we have valid exam data
  if (!examData.questions || examData.questions.length === 0) {
    return (
      <div className="mt-4 p-6 bg-white dark:bg-[#0A0A0A] border border-gray-200 dark:border-white/10 rounded-xl">
        <div className="text-center text-gray-600 dark:text-gray-400">
          <p>No practice exam questions available.</p>
          <p className="text-sm mt-2">Please try generating a new practice exam.</p>
        </div>
      </div>
    );
  }

  const { exam_title, questions, passing_score_percentage } = examData;
  const [currentQuestionIndex, setCurrentQuestionIndex] = useState(0);
  const [selectedAnswers, setSelectedAnswers] = useState<Answer[]>([]);
  const [showResults, setShowResults] = useState(false);
  const [score, setScore] = useState(0);
  const [questionRevealed, setQuestionRevealed] = useState<Set<number>>(new Set([0]));
  const [optionsRevealed, setOptionsRevealed] = useState<Set<number>>(new Set());

  const currentQuestion = questions ? questions[currentQuestionIndex] : null;
  
  // Normalize options to an array
  const toOptionsArray = (q: any): ExamOption[] => {
    if (!q) return [];
    const opts: any = q.options;
    if (Array.isArray(opts)) {
      return (opts as any[]).map((optionString: any, optionIndex: number) => {
        const s = String(optionString?.text ?? optionString);
        const m = s.match(new RegExp('^([A-D])\\)\\s*(.+)$'));
        return {
          id: (optionString?.id ?? (m ? m[1] : String.fromCharCode(65 + optionIndex))) as string,
          text: m ? m[2] : s,
        } as ExamOption;
      });
    }
    if (opts && typeof opts === 'object') {
      return Object.entries(opts).map(([key, value]) => {
        const s = String(value);
        const m = s.match(new RegExp('^([A-D])\\)\\s*(.+)$'));
        return {
          id: m ? m[1] : key,
          text: m ? m[2] : s,
        } as ExamOption;
      });
    }
    return [] as ExamOption[];
  };

  const normalizedOptions = useMemo(() => {
    if (!currentQuestion) return [] as ExamOption[];
    return toOptionsArray(currentQuestion);
  }, [currentQuestion]);

  // Get answered question indices
  const answeredIndices = useMemo(() => {
    const set = new Set<number>();
    selectedAnswers.forEach(ans => {
      if (ans.selectedOptionId !== null) {
        set.add(ans.questionIndex);
      }
    });
    return set;
  }, [selectedAnswers]);

  useEffect(() => {
    // Initialize selectedAnswers when questions are loaded
    if (questions) {
      setSelectedAnswers(
        questions.map((_, index) => ({ questionIndex: index, selectedOptionId: null }))
      );
    }
    // Reset states when a new exam message comes in
    setCurrentQuestionIndex(0);
    setShowResults(false);
    setScore(0);
    setQuestionRevealed(new Set([0]));
    setOptionsRevealed(new Set());
  }, [questions]);

  // Reveal options after question is shown
  useEffect(() => {
    if (questionRevealed.has(currentQuestionIndex) && !optionsRevealed.has(currentQuestionIndex)) {
      const timer = setTimeout(() => {
        setOptionsRevealed(prev => new Set([...prev, currentQuestionIndex]));
      }, 500);
      return () => clearTimeout(timer);
    }
  }, [currentQuestionIndex, questionRevealed, optionsRevealed]);

  const handleOptionSelect = (optionId: string) => {
    setSelectedAnswers(prevAnswers =>
      prevAnswers.map(ans =>
        ans.questionIndex === currentQuestionIndex
          ? { ...ans, selectedOptionId: optionId }
          : ans
      )
    );
  };

  const handleQuestionClick = (index: number) => {
    setCurrentQuestionIndex(index);
    setQuestionRevealed(prev => new Set([...prev, index]));
  };

  const goToNextQuestion = () => {
    const nextIndex = Math.min(questions.length - 1, currentQuestionIndex + 1);
    setCurrentQuestionIndex(nextIndex);
    setQuestionRevealed(prev => new Set([...prev, nextIndex]));
  };

  const goToPrevQuestion = () => {
    setCurrentQuestionIndex(prev => Math.max(0, prev - 1));
  };

  const { addCertificate } = useUIStore();
  const user = useUser();

  const handleSubmitExam = () => {
    if (!questions) return;
    let correctAnswers = 0;
    questions.forEach((q, index) => {
      const userAnswer = selectedAnswers.find(ans => ans.questionIndex === index);
      if (userAnswer && userAnswer.selectedOptionId === q.correct_answer_id) {
        correctAnswers++;
      }
    });
    const finalScore = (correctAnswers / questions.length) * 100;
    setScore(finalScore);
    setShowResults(true);

    const passed = passing_score_percentage && finalScore >= passing_score_percentage;
    if (passed) {
      // Trigger Confetti
      const duration = 5 * 1000;
      const animationEnd = Date.now() + duration;
      const defaults = { startVelocity: 30, spread: 360, ticks: 60, zIndex: 0 };

      const randomInRange = (min: number, max: number) => Math.random() * (max - min) + min;

      const interval: any = setInterval(function() {
        const timeLeft = animationEnd - Date.now();

        if (timeLeft <= 0) {
          return clearInterval(interval);
        }

        const particleCount = 50 * (timeLeft / duration);
        confetti({ ...defaults, particleCount, origin: { x: randomInRange(0.1, 0.3), y: Math.random() - 0.2 } });
        confetti({ ...defaults, particleCount, origin: { x: randomInRange(0.7, 0.9), y: Math.random() - 0.2 } });
      }, 250);

      // Add Certificate
      addCertificate({
        userName: user?.user_metadata?.full_name || user?.email?.split('@')[0] || 'Student',
        courseName: exam_title || 'Expert Course',
        date: new Date().toLocaleDateString('en-US', { 
          year: 'numeric', 
          month: 'long', 
          day: 'numeric' 
        })
      });
    }
  };

  // Check if all questions are answered
  const allAnswered = selectedAnswers.every(ans => ans.selectedOptionId !== null);

  if (showResults) {
    const passed = passing_score_percentage && score >= passing_score_percentage;
    const correctAnswers = questions?.filter((q, index) => {
      const userAnswer = selectedAnswers.find(ans => ans.questionIndex === index);
      return userAnswer && userAnswer.selectedOptionId === q.correct_answer_id;
    }).length || 0;
    const wrongAnswers = (questions?.length || 0) - correctAnswers;
    
    return (
      <div className="mt-4">
        <div className="rounded-xl border border-gray-200 dark:border-white/10 bg-white dark:bg-[#0A0A0A] overflow-hidden">
          {/* Results Header */}
          <div className="p-6 border-b border-gray-200 dark:border-white/5">
            <h3 className="text-xl font-semibold text-gray-900 dark:text-white mb-2">
              Exam Results
            </h3>
            <p className="text-sm text-gray-500 dark:text-white/50">{exam_title}</p>
          </div>
          
          {/* Score Summary */}
          <div className="p-6 border-b border-gray-200 dark:border-white/5">
            <div className="grid grid-cols-3 gap-4">
              <div className="text-center p-4 rounded-lg bg-gray-50 dark:bg-white/5">
                <p className="text-xs font-medium text-gray-500 dark:text-white/40 uppercase tracking-wider mb-1">Score</p>
                <p className={`text-3xl font-bold ${passed ? 'text-gray-900 dark:text-white' : 'text-red-600 dark:text-red-400'}`}>
                  {score.toFixed(0)}%
                </p>
              </div>
              <div className="text-center p-4 rounded-lg bg-gray-50 dark:bg-white/5">
                <p className="text-xs font-medium text-gray-500 dark:text-white/40 uppercase tracking-wider mb-1">Correct</p>
                <p className="text-3xl font-bold text-gray-900 dark:text-white">{correctAnswers}</p>
              </div>
              <div className="text-center p-4 rounded-lg bg-gray-50 dark:bg-white/5">
                <p className="text-xs font-medium text-gray-500 dark:text-white/40 uppercase tracking-wider mb-1">Wrong</p>
                <p className="text-3xl font-bold text-gray-900 dark:text-white">{wrongAnswers}</p>
              </div>
            </div>
            
            {passing_score_percentage && (
              <div className={`mt-4 p-4 rounded-lg ${passed ? 'bg-gray-100 dark:bg-white/5' : 'bg-red-50 dark:bg-red-900/10'}`}>
                <p className={`text-sm font-medium ${passed ? 'text-gray-900 dark:text-white' : 'text-red-700 dark:text-red-300'}`}>
                  {passed ? '✓ Congratulations, you passed!' : `✗ Passing score: ${passing_score_percentage}%`}
                </p>
              </div>
            )}
          </div>

          {/* Question Analysis */}
          <div className="p-6">
            <h4 className="text-sm font-semibold text-gray-900 dark:text-white mb-4 uppercase tracking-wider">
              Question Analysis
            </h4>
            <div className="space-y-3 max-h-[400px] overflow-y-auto aesthetic-scrollbar pr-2">
              {questions?.map((question, index) => {
                const userAnswer = selectedAnswers.find(ans => ans.questionIndex === index);
                const isCorrect = userAnswer && userAnswer.selectedOptionId === question.correct_answer_id;
                const optsArr = toOptionsArray(question);
                const userSelectedOption = optsArr.find(opt => opt.id === userAnswer?.selectedOptionId);
                const correctOption = optsArr.find(opt => opt.id === question.correct_answer_id);
              
                return (
                  <div 
                    key={`question-analysis-${index}`} 
                    className={`p-4 rounded-lg border ${
                      isCorrect 
                        ? 'border-gray-200 dark:border-white/10 bg-gray-50 dark:bg-white/5' 
                        : 'border-red-200 dark:border-red-800/30 bg-red-50/50 dark:bg-red-900/10'
                    }`}
                  >
                    <div className="flex items-start gap-3">
                      <div className={`flex-shrink-0 w-6 h-6 rounded-full flex items-center justify-center ${
                        isCorrect 
                          ? 'bg-gray-900 dark:bg-white text-white dark:text-black' 
                          : 'bg-red-500 text-white'
                      }`}>
                        {isCorrect ? <Check className="w-3.5 h-3.5" /> : <XIcon className="w-3.5 h-3.5" />}
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium text-gray-900 dark:text-white mb-2">
                          Q{index + 1}: {renderMarkdown(question.question_text)}
                        </p>
                        
                        {!isCorrect && (
                          <div className="space-y-1 text-xs">
                            <p className="text-red-600 dark:text-red-400">
                              Your answer: {userSelectedOption ? `${userSelectedOption.id}. ${userSelectedOption.text}` : 'No answer'}
                            </p>
                            <p className="text-gray-600 dark:text-gray-400">
                              Correct: {correctOption ? `${correctOption.id}. ${correctOption.text}` : 'Unknown'}
                            </p>
                          </div>
                        )}
                        
                        {question.explanation && (
                          <div className="mt-2 p-2 rounded bg-gray-100 dark:bg-white/5 text-xs text-gray-600 dark:text-gray-400">
                            {renderMarkdown(question.explanation)}
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Action Buttons */}
          <div className="p-6 border-t border-gray-200 dark:border-white/5 flex gap-3">
            <button
              onClick={() => {
                setShowResults(false);
                setCurrentQuestionIndex(0);
                setSelectedAnswers(questions.map((_, index) => ({ questionIndex: index, selectedOptionId: null })));
                setQuestionRevealed(new Set([0]));
                setOptionsRevealed(new Set());
              }}
              className="flex-1 px-4 py-2.5 bg-gray-900 dark:bg-white text-white dark:text-black rounded-lg hover:bg-gray-800 dark:hover:bg-white/90 transition-colors text-sm font-medium"
            >
              Retake Exam
            </button>
            <button
              onClick={() => {
                setShowResults(false);
                setCurrentQuestionIndex(0);
              }}
              className="flex-1 px-4 py-2.5 border border-gray-200 dark:border-white/10 bg-white dark:bg-white/5 text-gray-900 dark:text-white rounded-lg hover:bg-gray-50 dark:hover:bg-white/10 transition-colors text-sm font-medium"
            >
              Review Questions
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="mt-4">
      <div className="rounded-xl border border-gray-200 dark:border-white/10 bg-white dark:bg-[#0A0A0A] overflow-hidden">
        {/* Header with title */}
        <div className="p-4 border-b border-gray-200 dark:border-white/5 flex items-center justify-between">
          <div>
            <span className="inline-block px-2 py-0.5 text-[10px] font-semibold rounded-full bg-gray-900 dark:bg-white text-white dark:text-black mb-1">
              PRACTICE
            </span>
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
              {exam_title || 'Practice Test'}
            </h3>
          </div>
          <div className="text-sm text-gray-500 dark:text-white/50">
            {currentQuestionIndex + 1} / {questions?.length || 0}
          </div>
        </div>

        {/* Progress Lines */}
        <div className="px-4 border-b border-gray-200 dark:border-white/5">
          <ProgressLine 
            totalQuestions={questions?.length || 0}
            currentIndex={currentQuestionIndex}
            answeredIndices={answeredIndices}
            onQuestionClick={handleQuestionClick}
          />
        </div>

        {/* Question Content */}
        <AnimatePresence mode="wait">
          {currentQuestion && (
            <motion.div
              key={currentQuestionIndex}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -10 }}
              transition={{ duration: 0.2 }}
              className="p-6"
            >
              {/* Question */}
              <div className="mb-6">
                <div className="flex items-start gap-3">
                  <div className="flex h-7 w-7 items-center justify-center rounded-full bg-gray-900 dark:bg-white text-white dark:text-black text-sm font-bold flex-shrink-0">
                    {currentQuestionIndex + 1}
                  </div>
                  <div className="text-base md:text-lg font-medium text-gray-900 dark:text-white leading-relaxed flex-1">
                    {questionRevealed.has(currentQuestionIndex) ? (
                      renderMarkdown(currentQuestion.question_text)
                    ) : (
                      <TypewriterText 
                        text={currentQuestion.question_text} 
                        onComplete={() => setQuestionRevealed(prev => new Set([...prev, currentQuestionIndex]))}
                      />
                    )}
                  </div>
                </div>
              </div>

              {/* Options */}
              <AnimatePresence>
                {optionsRevealed.has(currentQuestionIndex) && (
                  <motion.div 
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="space-y-2.5"
                  >
                    {normalizedOptions.map((option, optionIndex) => {
                      const isSelected = selectedAnswers.find(
                        ans => ans.questionIndex === currentQuestionIndex
                      )?.selectedOptionId === option.id;
                      
                      return (
                        <motion.button
                          key={`${currentQuestionIndex}-${option.id}`}
                          initial={{ opacity: 0, x: -10 }}
                          animate={{ opacity: 1, x: 0 }}
                          transition={{ delay: optionIndex * 0.05 }}
                          onClick={() => handleOptionSelect(option.id)}
                          className={`w-full p-4 text-left rounded-lg border transition-all ${
                            isSelected
                              ? 'bg-gray-100 dark:bg-white/10 border-gray-900 dark:border-white'
                              : 'bg-white dark:bg-white/5 border-gray-200 dark:border-white/10 hover:bg-gray-50 dark:hover:bg-white/10'
                          }`}
                        >
                          <div className="flex items-center gap-3">
                            <span className={`w-7 h-7 rounded-full border-2 flex items-center justify-center text-xs font-semibold transition-colors ${
                              isSelected
                                ? 'bg-gray-900 dark:bg-white border-gray-900 dark:border-white text-white dark:text-black'
                                : 'border-gray-300 dark:border-white/20 text-gray-600 dark:text-white/60'
                            }`}>
                              {option.id}
                            </span>
                            <MathMarkdown inline content={String(option.text ?? '')} className="text-gray-900 dark:text-white text-sm md:text-base" />
                          </div>
                        </motion.button>
                      );
                    })}
                  </motion.div>
                )}
              </AnimatePresence>

              {/* Navigation */}
              <div className="flex justify-between items-center pt-6 mt-6 border-t border-gray-200 dark:border-white/5">
                <button
                  onClick={goToPrevQuestion}
                  disabled={currentQuestionIndex === 0}
                  className="flex items-center gap-2 px-4 py-2.5 rounded-lg border border-gray-200 dark:border-white/10 bg-white dark:bg-white/5 hover:bg-gray-50 dark:hover:bg-white/10 disabled:opacity-50 disabled:cursor-not-allowed transition-colors text-gray-700 dark:text-white text-sm font-medium"
                >
                  <ChevronLeft className="w-4 h-4" />
                  Previous
                </button>
                
                {currentQuestionIndex === (questions?.length || 0) - 1 ? (
                  <button
                    onClick={handleSubmitExam}
                    disabled={!allAnswered}
                    className="px-6 py-2.5 bg-gray-900 dark:bg-white text-white dark:text-black rounded-lg hover:bg-gray-800 dark:hover:bg-white/90 disabled:opacity-50 disabled:cursor-not-allowed transition-colors text-sm font-medium"
                  >
                    Submit Exam
                  </button>
                ) : (
                  <button
                    onClick={goToNextQuestion}
                    className="flex items-center gap-2 px-4 py-2.5 bg-gray-900 dark:bg-white text-white dark:text-black rounded-lg hover:bg-gray-800 dark:hover:bg-white/90 transition-colors text-sm font-medium"
                  >
                    Next
                    <ChevronRight className="w-4 h-4" />
                  </button>
                )}
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}
