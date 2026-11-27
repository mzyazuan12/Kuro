import React, { useEffect, useState } from 'react';
import { GraduationCap, CheckCircle2, Loader2, Circle, FileText, Brain, PenTool } from 'lucide-react';

interface ExamLoadingAnimationProps {
  onComplete?: () => void;
  durationMs?: number;
}

export function ExamLoadingAnimation({ onComplete, durationMs = 5000 }: ExamLoadingAnimationProps) {
  const [progress, setProgress] = useState(0);
  const [activeStep, setActiveStep] = useState(0);

  const steps = [
    { label: "Analyzing Context", icon: Brain, detail: "Extracting key topics and difficulty level..." },
    { label: "Drafting Questions", icon: PenTool, detail: "Generating multiple-choice items..." },
    { label: "Verifying Answers", icon: CheckCircle2, detail: "Cross-referencing solutions..." },
    { label: "Finalizing Exam", icon: FileText, detail: "Formatting layout..." },
  ];

  useEffect(() => {
    const t0 = performance.now();

    const id = requestAnimationFrame(function tick(now) {
      const elapsed = now - t0;
      const p = Math.min(100, (elapsed / durationMs) * 100);
      setProgress(p);

      // Calculate active step based on progress
      const currentStep = Math.min(steps.length - 1, Math.floor((elapsed / durationMs) * steps.length));
      setActiveStep(currentStep);

      if (elapsed < durationMs) {
        requestAnimationFrame(tick);
      } else {
        onComplete?.();
      }
    });
    return () => cancelAnimationFrame(id);
  }, [onComplete, durationMs]);

  return (
    <div className="w-full max-w-2xl mx-auto font-sans">
      <div className="relative rounded-xl border border-gray-200 dark:border-white/10 bg-white dark:bg-[#0A0A0A] shadow-sm overflow-hidden">
        {/* Header */}
        <div className="p-5 border-b border-gray-200 dark:border-white/5 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-gray-100 dark:bg-white/5 flex items-center justify-center border border-gray-200 dark:border-white/10">
              <GraduationCap className="w-5 h-5 text-gray-700 dark:text-white/70" />
            </div>
            <div>
              <h3 className="text-base font-medium text-gray-900 dark:text-white">Creating Practice Exam</h3>
              <p className="text-xs text-gray-500 dark:text-white/40">Generating questions</p>
            </div>
          </div>
          <div className="text-xl font-light text-gray-900 dark:text-white tabular-nums">
            {Math.round(progress)}<span className="text-sm opacity-50">%</span>
          </div>
        </div>

        {/* Steps List */}
        <div className="p-4 space-y-2 bg-gray-50/50 dark:bg-white/[0.02]">
          {steps.map((step, idx) => {
            const isActive = idx === activeStep;
            const isCompleted = idx < activeStep;

            return (
              <div 
                key={idx}
                className={`flex items-center gap-4 p-3 rounded-lg border transition-all duration-300 ${
                  isActive 
                    ? "bg-white dark:bg-white/5 border-gray-200 dark:border-white/10" 
                    : "bg-transparent border-transparent opacity-60"
                }`}
              >
                <div className="flex-shrink-0">
                  {isCompleted ? (
                    <CheckCircle2 className="w-5 h-5 text-gray-900 dark:text-white" />
                  ) : isActive ? (
                    <Loader2 className="w-5 h-5 text-gray-700 dark:text-white/70 animate-spin" />
                  ) : (
                    <Circle className="w-5 h-5 text-gray-300 dark:text-white/20" />
                  )}
                </div>
                
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between">
                    <span className={`text-sm font-medium ${isActive ? 'text-gray-900 dark:text-white' : 'text-gray-600 dark:text-white/60'}`}>
                      {step.label}
                    </span>
                    {isActive && (
                      <span className="text-[10px] uppercase tracking-wider px-1.5 py-0.5 rounded border border-gray-300 dark:border-white/10 bg-gray-100 dark:bg-white/5 text-gray-700 dark:text-white/70">
                        Processing
                      </span>
                    )}
                  </div>
                  {(isActive || isCompleted) && (
                    <p className={`text-xs mt-0.5 truncate ${isActive ? 'text-gray-600 dark:text-white/50' : 'text-gray-500 dark:text-white/30'}`}>
                      {step.detail}
                    </p>
                  )}
                </div>
              </div>
            );
          })}
        </div>

        {/* Progress Bar Footer */}
        <div className="h-1 w-full bg-gray-200 dark:bg-white/5">
          <div 
            className="h-full bg-gray-900 dark:bg-white transition-all duration-300 ease-linear" 
            style={{ width: `${progress}%` }}
          />
        </div>
      </div>
    </div>
  );
}
