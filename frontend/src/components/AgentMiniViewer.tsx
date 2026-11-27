import { useRef, useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { MousePointer, X, Eye, Zap, Loader2, Check, AlertCircle, Target, Maximize2, Minimize2 } from 'lucide-react';
import { cn } from '../utils/cn';

type VerificationState = 'idle' | 'proposing' | 'verifying' | 'verified' | 'adjusting' | 'failed';

interface AgentMiniViewerProps {
    videoRef: React.RefObject<HTMLVideoElement>;
    cursorPosition: { x: number; y: number };
    cursorAction?: string;
    currentAction?: {
        type: string;
        description: string;
        target?: string;
    } | null;
    isVisible: boolean;
    isAnalyzing?: boolean;
    verificationState?: VerificationState;
    verificationMessage?: string;
    onClose: () => void;
    placement?: 'floating' | 'inline';
}

export function AgentMiniViewer({
    videoRef,
    cursorPosition,
    cursorAction,
    currentAction,
    isVisible,
    isAnalyzing = false,
    verificationState = 'idle',
    verificationMessage,
    onClose,
    placement = 'floating',
}: AgentMiniViewerProps) {
    const canvasRef = useRef<HTMLCanvasElement>(null);
    const [dimensions, setDimensions] = useState({ width: 400, height: 225 });
    const [isExpanded, setIsExpanded] = useState(true);

    useEffect(() => {
        if (!isVisible || !videoRef.current || !canvasRef.current) return;

        const video = videoRef.current;
        const canvas = canvasRef.current;
        const ctx = canvas.getContext('2d');
        if (!ctx) return;

        let animationId: number;

        const drawFrame = () => {
            if (!video.paused && !video.ended && video.readyState >= 2) {
                const videoWidth = video.videoWidth || 640;
                const videoHeight = video.videoHeight || 360;
                const aspectRatio = videoWidth / videoHeight;

                const targetWidth =
                    placement === 'inline'
                        ? (isExpanded ? 620 : 460)
                        : (isExpanded ? 560 : 400);
                const targetHeight = targetWidth / aspectRatio;

                if (canvas.width !== targetWidth || canvas.height !== targetHeight) {
                    canvas.width = targetWidth;
                    canvas.height = targetHeight;
                    setDimensions({ width: targetWidth, height: targetHeight });
                }

                ctx.drawImage(video, 0, 0, targetWidth, targetHeight);
            }
            animationId = requestAnimationFrame(drawFrame);
        };

        drawFrame();

        return () => {
            cancelAnimationFrame(animationId);
        };
    }, [isVisible, videoRef, isExpanded, placement]);

    if (!isVisible) return null;

    const getVerificationColors = () => {
        switch (verificationState) {
            case 'verifying':
                return { ring: 'ring-amber-500/50', bg: 'bg-amber-500', shadow: 'shadow-amber-500/30', pulse: 'bg-amber-500/40', border: 'border-amber-400' };
            case 'verified':
                return { ring: 'ring-emerald-500/50', bg: 'bg-emerald-500', shadow: 'shadow-emerald-500/30', pulse: 'bg-emerald-500/40', border: 'border-emerald-400' };
            case 'adjusting':
                return { ring: 'ring-orange-500/50', bg: 'bg-orange-500', shadow: 'shadow-orange-500/30', pulse: 'bg-orange-500/40', border: 'border-orange-400/50' };
            case 'failed':
                return { ring: 'ring-red-500/50', bg: 'bg-red-500', shadow: 'shadow-red-500/30', pulse: 'bg-red-500/40', border: 'border-red-400' };
            default:
                return { ring: 'ring-gray-400/30 dark:ring-white/20', bg: 'bg-gray-700 dark:bg-white/90', shadow: 'shadow-gray-500/20 dark:shadow-white/10', pulse: 'bg-gray-500/30 dark:bg-white/20', border: 'border-gray-300 dark:border-white/10' };
        }
    };

    const colors = getVerificationColors();

    return (
        <AnimatePresence>
            <motion.div
                initial={{ opacity: 0, scale: 0.95, y: -10 }}
                animate={{ opacity: 1, scale: 1, y: 0 }}
                exit={{ opacity: 0, scale: 0.95, y: -10 }}
                transition={{ type: 'spring', duration: 0.3, bounce: 0.1 }}
                className={cn(
                    placement === 'inline'
                        ? "relative w-full rounded-2xl overflow-hidden"
                        : "absolute top-4 right-4 z-30 rounded-2xl overflow-hidden",
                    "bg-white/95 dark:bg-[#0A0A0A]/95 backdrop-blur-xl",
                    "border border-gray-200 dark:border-white/10",
                    "shadow-2xl shadow-gray-200/50 dark:shadow-black/50",
                    "ring-1 ring-gray-100 dark:ring-white/5"
                )}
            >
                <div className="flex items-center justify-between px-4 py-3 border-b border-gray-100 dark:border-white/5 bg-gray-50/80 dark:bg-white/[0.02]">
                    <div className="flex items-center gap-3">
                        <div className="p-1.5 rounded-lg bg-gradient-to-br from-gray-100 to-gray-50 dark:from-white/10 dark:to-white/5 ring-1 ring-gray-200/50 dark:ring-white/10">
                            <Eye className="w-3.5 h-3.5 text-gray-700 dark:text-white/80" />
                        </div>
                        <div className="flex flex-col">
                            <span className="text-xs font-medium text-gray-900 dark:text-white/90">Agent View</span>
                            {isAnalyzing && (
                                <span className="flex items-center gap-1.5 text-[10px] text-gray-500 dark:text-white/50">
                                    <Loader2 className="w-2.5 h-2.5 animate-spin" />
                                    Analyzing screen...
                                </span>
                            )}
                        </div>
                    </div>
                    <div className="flex items-center gap-1">
                        <button
                            onClick={() => setIsExpanded(!isExpanded)}
                            className="p-1.5 rounded-lg hover:bg-gray-100 dark:hover:bg-white/10 text-gray-500 dark:text-white/50 transition-colors"
                        >
                            {isExpanded ? <Minimize2 className="w-3.5 h-3.5" /> : <Maximize2 className="w-3.5 h-3.5" />}
                        </button>
                        <button
                            onClick={onClose}
                            className="p-1.5 rounded-lg hover:bg-gray-100 dark:hover:bg-white/10 text-gray-500 dark:text-white/50 transition-colors"
                        >
                            <X className="w-3.5 h-3.5" />
                        </button>
                    </div>
                </div>

                <div className="relative bg-gray-900" style={{ width: dimensions.width, height: dimensions.height }}>
                    <canvas ref={canvasRef} className="w-full h-full" style={{ imageRendering: 'auto' }} />
                    <div className="absolute inset-0 pointer-events-none ring-1 ring-inset ring-black/10" />

                    <motion.div
                        initial={{ opacity: 0, scale: 0 }}
                        animate={{ opacity: 1, scale: 1, left: `${cursorPosition.x}%`, top: `${cursorPosition.y}%` }}
                        transition={{ type: 'spring', stiffness: verificationState === 'adjusting' ? 120 : 180, damping: verificationState === 'adjusting' ? 18 : 22 }}
                        className="absolute pointer-events-none"
                        style={{ transform: 'translate(-50%, -50%)' }}
                    >
                        <motion.div
                            animate={{ scale: [1, 1.5, 1], opacity: [0.5, 0, 0.5] }}
                            transition={{ duration: 1.5, repeat: Infinity }}
                            className={cn("absolute inset-0 -m-3 rounded-full", colors.pulse)}
                            style={{ width: 36, height: 36 }}
                        />

                        {(verificationState === 'verifying' || verificationState === 'verified' || verificationState === 'adjusting') && (
                            <motion.div
                                initial={{ scale: 0.8, opacity: 0 }}
                                animate={{ scale: verificationState === 'verified' ? [1, 1.15, 1] : 1, opacity: 1, rotate: verificationState === 'verifying' ? [0, 360] : 0 }}
                                transition={{ rotate: { duration: 2, repeat: Infinity, ease: 'linear' }, scale: { duration: 0.4 } }}
                                className={cn("absolute inset-0 -m-4 rounded-full border-2", colors.border, (verificationState === 'verifying' || verificationState === 'adjusting') && 'border-dashed')}
                                style={{ width: 40, height: 40 }}
                            />
                        )}

                        <div className={cn("relative w-7 h-7 rounded-full shadow-lg flex items-center justify-center transition-all duration-200 ring-2 ring-white/30", colors.bg, colors.shadow)}>
                            {verificationState === 'verifying' ? <Target className="w-3.5 h-3.5 text-white animate-pulse" /> :
                             verificationState === 'verified' ? <motion.div initial={{ scale: 0 }} animate={{ scale: 1 }} transition={{ type: 'spring', duration: 0.3 }}><Check className="w-3.5 h-3.5 text-white" /></motion.div> :
                             verificationState === 'adjusting' ? <Loader2 className="w-3.5 h-3.5 text-white animate-spin" /> :
                             verificationState === 'failed' ? <AlertCircle className="w-3.5 h-3.5 text-white" /> :
                             <MousePointer className="w-3.5 h-3.5 text-gray-900 dark:text-gray-900" />}
                        </div>

                        {verificationMessage && (
                            <motion.div
                                initial={{ opacity: 0, y: 5, scale: 0.9 }}
                                animate={{ opacity: 1, y: 0, scale: 1 }}
                                className={cn(
                                    "absolute left-1/2 -translate-x-1/2 top-10 whitespace-nowrap px-2.5 py-1 rounded-lg text-[10px] font-medium shadow-lg backdrop-blur-sm",
                                    verificationState === 'verified' ? 'bg-emerald-600 text-white' :
                                    verificationState === 'failed' ? 'bg-red-600 text-white' :
                                    verificationState === 'adjusting' ? 'bg-orange-500 text-white' :
                                    'bg-gray-900/90 dark:bg-white/90 text-white dark:text-gray-900'
                                )}
                            >
                                {verificationMessage}
                            </motion.div>
                        )}
                    </motion.div>
                </div>

                {currentAction && (
                    <motion.div initial={{ opacity: 0, y: 5 }} animate={{ opacity: 1, y: 0 }} className="px-4 py-3 border-t border-gray-100 dark:border-white/5 bg-gray-50/80 dark:bg-white/[0.02]">
                        <div className="flex items-start gap-3">
                            <div className="p-1.5 rounded-lg bg-gradient-to-br from-emerald-100 to-emerald-50 dark:from-emerald-500/20 dark:to-emerald-500/10 ring-1 ring-emerald-200/50 dark:ring-emerald-500/20">
                                <Zap className="w-3 h-3 text-emerald-600 dark:text-emerald-400" />
                            </div>
                            <div className="flex flex-col gap-0.5 min-w-0 flex-1">
                                <span className="text-xs font-medium text-gray-900 dark:text-white/90 truncate">
                                    {currentAction.type.charAt(0).toUpperCase() + currentAction.type.slice(1)}: {currentAction.target || currentAction.description}
                                </span>
                                <span className="text-[10px] text-gray-500 dark:text-white/40 flex items-center gap-1.5">
                                    <span className="inline-block w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
                                    Executing automatically
                                </span>
                            </div>
                        </div>
                    </motion.div>
                )}

                {cursorAction && !currentAction && (
                    <motion.div
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        className="absolute px-2.5 py-1.5 rounded-lg bg-gray-900/95 dark:bg-white/95 backdrop-blur-sm text-white dark:text-gray-900 text-[10px] font-medium shadow-xl ring-1 ring-white/10 dark:ring-gray-900/10"
                        style={{ left: `${Math.min(cursorPosition.x + 5, 80)}%`, top: `${Math.min(cursorPosition.y + 5, 80)}%`, transform: 'translate(0, 24px)' }}
                    >
                        {cursorAction}
                    </motion.div>
                )}
            </motion.div>
        </AnimatePresence>
    );
}
