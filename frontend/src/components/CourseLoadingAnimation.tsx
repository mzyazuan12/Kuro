import React, { useEffect, useState, useRef, useMemo } from "react";
import { CheckCircle2, Loader2, Circle, BookOpen, FileText, GraduationCap, Award } from "lucide-react";
import { motion } from "framer-motion";
import { useVideoProgressPolling } from "../hooks/useVideoProgressPolling";

type CourseLoadingAnimationProps = {
  onComplete?: () => void;
  sessionId?: string | null;
};

type Stage = "outline" | "modules" | "notes" | "quizzes" | "exam" | "certificate" | "complete";

interface StageInfo {
  label: string;
  icon: React.ReactNode;
  description: string;
}

const STAGES: Record<Stage, StageInfo> = {
  outline: {
    label: "Creating Outline",
    icon: <BookOpen className="w-4 h-4" />,
    description: "Designing course structure and modules",
  },
  modules: {
    label: "Generating Modules",
    icon: <FileText className="w-4 h-4" />,
    description: "Building module content and descriptions",
  },
  notes: {
    label: "Writing Notes",
    icon: <FileText className="w-4 h-4" />,
    description: "Creating detailed notes with LaTeX formatting",
  },
  quizzes: {
    label: "Creating Quizzes",
    icon: <GraduationCap className="w-4 h-4" />,
    description: "Generating quiz questions for each module",
  },
  exam: {
    label: "Final Exam",
    icon: <GraduationCap className="w-4 h-4" />,
    description: "Preparing comprehensive final exam",
  },
  certificate: {
    label: "Certificate Template",
    icon: <Award className="w-4 h-4" />,
    description: "Designing completion certificate",
  },
  complete: {
    label: "Complete",
    icon: <CheckCircle2 className="w-4 h-4" />,
    description: "Course is ready!",
  },
};

const STAGE_ORDER: Stage[] = ["outline", "modules", "notes", "quizzes", "exam", "certificate", "complete"];

const STATUS_WEIGHTS: Record<string, number> = {
  pending: 0.05,
  rendering: 0.35,
  complete: 1,
  done: 1,
};

function computeProgressPercent(progress: any): number {
  if (!progress) return 5;
  if (progress.is_complete) return 100;
  
  const scenes = progress.scenes ?? [];
  const planned = progress.planned ?? [];
  const totalScenes = planned.length || scenes.length;
  
  if (!totalScenes) return 10;
  
  const weightPerScene = 100 / totalScenes;
  let total = 0;
  
  const weightForStatus = (status: string | undefined) => {
    if (!status) return STATUS_WEIGHTS.pending;
    const key = status.toLowerCase();
    return STATUS_WEIGHTS[key] ?? STATUS_WEIGHTS.pending;
  };
  
  if (planned.length) {
    for (const plan of planned) {
      const index = plan.index ?? 0;
      const scene = scenes.find((s: any) => s.scene_index === index);
      const statusWeight = weightForStatus(scene?.status);
      total += weightPerScene * statusWeight;
    }
  }
  
  return Math.min(98, Math.max(5, total));
}

export function CourseLoadingAnimation({ onComplete, sessionId }: CourseLoadingAnimationProps) {
  const { progress, error } = useVideoProgressPolling(sessionId ?? null, 800);
  const completionRef = useRef(false);
  
  const percent = useMemo(() => {
    if (!progress) return 5;
    return computeProgressPercent(progress);
  }, [progress]);
  
  const isComplete = Boolean(progress?.is_complete);
  
  useEffect(() => {
    if (isComplete && !completionRef.current && onComplete) {
      completionRef.current = true;
      setTimeout(() => onComplete(), 500);
    }
  }, [isComplete, onComplete]);
  
  // Determine current stage from progress
  const currentStageIndex = useMemo(() => {
    if (!progress?.scenes?.length) return 0;
    const scenes = progress.scenes || [];
    const completedCount = scenes.filter((s: any) => 
      s.status === "complete" || s.status === "done"
    ).length;
    if (isComplete) return STAGE_ORDER.length - 1;
    return Math.min(STAGE_ORDER.length - 2, completedCount);
  }, [progress, isComplete]);
  
  const currentStage = isComplete ? "complete" : STAGE_ORDER[currentStageIndex] || "outline";
  const currentStageInfo = STAGES[currentStage];
  const headerText = progress?.header || "Creating course...";

  return (
    <div className="w-full max-w-2xl mx-auto font-sans">
      <div className="relative bg-white dark:bg-[#050505] border border-gray-200 dark:border-white/5 rounded-lg p-6">
        {/* Header */}
        <div className="text-center mb-6">
          <motion.div
            key={currentStage}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="flex items-center justify-center gap-3 mb-2"
          >
            {!isComplete ? (
              <Loader2 className="w-5 h-5 text-gray-400 dark:text-white/40 animate-spin" />
            ) : (
              <div className="text-gray-900 dark:text-white">{currentStageInfo.icon}</div>
            )}
            <h3 className="text-base font-medium text-gray-900 dark:text-white/90">{headerText}</h3>
          </motion.div>
          <p className="text-xs text-gray-500 dark:text-white/50">{currentStageInfo.description}</p>
        </div>

        {/* Progress Bar */}
        <div className="mb-6">
          <div className="h-2 bg-gray-100 dark:bg-white/5 rounded-full overflow-hidden">
            <motion.div
              className="h-full bg-gray-900 dark:bg-white/90 rounded-full"
              initial={{ width: "0%" }}
              animate={{ width: `${percent}%` }}
              transition={{ duration: 0.3, ease: "easeOut" }}
            />
          </div>
          <div className="text-xs text-gray-500 dark:text-white/40 mt-2 text-right">
            {Math.round(percent)}%
          </div>
        </div>

        {/* Stage Progress List */}
        <div className="space-y-2">
          {STAGE_ORDER.map((stage, index) => {
            const stageInfo = STAGES[stage];
            const isCompleteStage = index < currentStageIndex;
            const isCurrent = index === currentStageIndex && !isComplete;
            const isPending = index > currentStageIndex;

            return (
              <motion.div
                key={stage}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: index * 0.05 }}
                className={`
                  flex items-center gap-3 p-2.5 rounded-lg transition-all text-sm
                  ${isCompleteStage ? "text-gray-900 dark:text-white/70" : ""}
                  ${isCurrent ? "bg-gray-50 dark:bg-white/5 text-gray-900 dark:text-white/90" : ""}
                  ${isPending ? "text-gray-400 dark:text-white/30" : ""}
                `}
              >
                <div className="flex-shrink-0">
                  {isCompleteStage ? (
                    <CheckCircle2 className="w-4 h-4 text-gray-900 dark:text-white/60" />
                  ) : isCurrent ? (
                    <Loader2 className="w-4 h-4 text-gray-500 dark:text-white/50 animate-spin" />
                  ) : (
                    <Circle className="w-4 h-4 text-gray-300 dark:text-white/20" />
                  )}
                </div>
                <div className="flex-1">
                  <div className="font-medium">{stageInfo.label}</div>
                  <div className="text-xs text-gray-500 dark:text-white/40">{stageInfo.description}</div>
                </div>
              </motion.div>
            );
          })}
        </div>
        
        {error && (
          <div className="mt-4 text-xs text-gray-500 dark:text-white/40 text-center">
            {error}
          </div>
        )}
      </div>
    </div>
  );
}
