import { useEffect, useState } from 'react';
import { TrendingUp, CheckCircle2, Loader2, Circle, Grid3X3, PenLine } from 'lucide-react';

interface GraphLoadingAnimationProps {
    onComplete?: () => void;
    durationMs?: number;
}

export function GraphLoadingAnimation({ onComplete, durationMs = 3000 }: GraphLoadingAnimationProps) {
    const [progress, setProgress] = useState(0);
    const [activeStep, setActiveStep] = useState(0);

    const steps = [
        { label: "Parsing Expression", icon: PenLine, detail: "Interpreting mathematical function..." },
        { label: "Computing Points", icon: Grid3X3, detail: "Calculating coordinate values..." },
        { label: "Rendering Graph", icon: TrendingUp, detail: "Drawing curves and axes..." },
    ];

    useEffect(() => {
        const t0 = performance.now();

        const id = requestAnimationFrame(function tick(now) {
            const elapsed = now - t0;
            const p = Math.min(100, (elapsed / durationMs) * 100);
            setProgress(p);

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
        <div className="w-full max-w-md mx-auto font-sans">
            <div className="relative rounded-2xl border border-gray-200 dark:border-white/10 bg-white/95 dark:bg-black/60 backdrop-blur-md shadow-2xl overflow-hidden">
                {/* Header */}
                <div className="p-4 border-b border-gray-200 dark:border-white/5 flex items-center justify-between">
                    <div className="flex items-center gap-3">
                        <div className="w-9 h-9 rounded-lg bg-emerald-500/20 flex items-center justify-center border border-emerald-500/30">
                            <TrendingUp className="w-4 h-4 text-emerald-600 dark:text-emerald-300" />
                        </div>
                        <div>
                            <h3 className="text-sm font-medium text-gray-900 dark:text-white/90">Generating Graph</h3>
                            <p className="text-xs text-gray-600 dark:text-white/40">Mathematical Visualization</p>
                        </div>
                    </div>
                    <div className="text-lg font-light text-gray-900 dark:text-white/80 tabular-nums">
                        {Math.round(progress)}<span className="text-xs opacity-50">%</span>
                    </div>
                </div>

                {/* Graph Preview Animation */}
                <div className="p-6 bg-gray-50/50 dark:bg-black/20 flex items-center justify-center">
                    <div className="w-48 h-32 border border-gray-300 dark:border-white/10 rounded-lg bg-white dark:bg-black/30 relative overflow-hidden">
                        {/* Axes */}
                        <div className="absolute left-1/2 top-0 bottom-0 w-px bg-gray-400 dark:bg-white/20" />
                        <div className="absolute top-1/2 left-0 right-0 h-px bg-gray-400 dark:bg-white/20" />

                        {/* Animated curve */}
                        <svg className="absolute inset-0 w-full h-full" viewBox="0 0 100 100" preserveAspectRatio="none">
                            <path
                                d="M 0,80 Q 25,20 50,50 T 100,20"
                                fill="none"
                                stroke="url(#graphGradient)"
                                strokeWidth="2"
                                strokeLinecap="round"
                                style={{
                                    strokeDasharray: 200,
                                    strokeDashoffset: 200 - (progress * 2),
                                    transition: 'stroke-dashoffset 0.1s linear'
                                }}
                            />
                            <defs>
                                <linearGradient id="graphGradient" x1="0%" y1="0%" x2="100%" y2="0%">
                                    <stop offset="0%" stopColor="#10b981" />
                                    <stop offset="100%" stopColor="#3b82f6" />
                                </linearGradient>
                            </defs>
                        </svg>
                    </div>
                </div>

                {/* Steps List */}
                <div className="p-3 space-y-1.5 bg-gray-50/50 dark:bg-black/20">
                    {steps.map((step, idx) => {
                        const isActive = idx === activeStep;
                        const isCompleted = idx < activeStep;

                        return (
                            <div
                                key={idx}
                                className={`flex items-center gap-3 p-2 rounded-lg transition-all duration-300 ${isActive
                                    ? "bg-gray-100 dark:bg-white/10 border border-gray-200 dark:border-white/10"
                                    : "opacity-60"
                                    }`}
                            >
                                <div className="flex-shrink-0">
                                    {isCompleted ? (
                                        <CheckCircle2 className="w-4 h-4 text-green-600 dark:text-green-400" />
                                    ) : isActive ? (
                                        <Loader2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400 animate-spin" />
                                    ) : (
                                        <Circle className="w-4 h-4 text-gray-400 dark:text-white/20" />
                                    )}
                                </div>

                                <div className="flex-1 min-w-0">
                                    <span className={`text-xs font-medium ${isActive ? 'text-gray-900 dark:text-white' : 'text-gray-600 dark:text-white/60'}`}>
                                        {step.label}
                                    </span>
                                    {isActive && (
                                        <p className="text-[10px] text-gray-500 dark:text-white/30 mt-0.5 truncate">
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
                        className="h-full bg-emerald-500 shadow-[0_0_10px_rgba(16,185,129,0.5)] transition-all duration-200 ease-linear"
                        style={{ width: `${progress}%` }}
                    />
                </div>
            </div>
        </div>
    );
}
