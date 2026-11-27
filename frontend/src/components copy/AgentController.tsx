/**
 * AgentController.tsx
 * 
 * Refactored agent controller for reliable screen automation.
 * This component provides:
 * - Visual feedback for agent actions
 * - Continuous looping until task completion
 * - Session management with the backend
 */

import { useState, useEffect, useRef, useCallback } from 'react';
import { X, Play, Check, XCircle, Shield, History, StopCircle, Loader2, Eye, Target, MousePointer, Type, ArrowDown, ExternalLink, RefreshCw, Zap } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { createPortal } from 'react-dom';

// =====================================================================
// TYPES
// =====================================================================

interface AgentAction {
    type: 'click' | 'type' | 'scroll' | 'wait' | 'none';
    x_percent?: number;
    y_percent?: number;
    text?: string;
    scroll_direction?: 'up' | 'down';
    description?: string;
}

interface ExecutionInstructions {
    type: string;
    x_percent?: number;
    y_percent?: number;
    text?: string;
    direction?: string;
    amount?: number;
    description?: string;
    instruction?: string;
}

interface AgentSession {
    id: string;
    goal: string;
    status: 'active' | 'completed' | 'stopped' | 'blocked' | 'max_iterations';
    actionCount: number;
}

interface AgentControllerProps {
    isOpen: boolean;
    onClose: () => void;
    screenCaptureDataUrl?: string | null;
    autoAllow?: boolean;
    onCursorPositionChange?: (position: { x: number; y: number }) => void;
    onActionChange?: (action: { type: string; description: string } | null) => void;
}

// =====================================================================
// VISUAL CURSOR COMPONENT
// =====================================================================

function AgentCursor({ x, y, action, isVisible }: {
    x: number;
    y: number;
    action?: string;
    isVisible: boolean
}) {
    if (!isVisible) return null;

    return createPortal(
        <motion.div
            initial={{ opacity: 0, scale: 0 }}
            animate={{
                opacity: 1,
                scale: 1,
                left: `${x}%`,
                top: `${y}%`
            }}
            exit={{ opacity: 0, scale: 0 }}
            transition={{ type: "spring", stiffness: 300, damping: 30 }}
            className="fixed z-[9999] pointer-events-none"
            style={{ transform: 'translate(-50%, -50%)' }}
        >
            {/* Pulse ring */}
            <motion.div
                animate={{ scale: [1, 2, 1], opacity: [0.5, 0, 0.5] }}
                transition={{ duration: 1, repeat: Infinity }}
                className="absolute inset-0 -m-4 rounded-full bg-purple-500/30"
                style={{ width: 48, height: 48 }}
            />

            {/* Cursor */}
            <div className="relative w-10 h-10 rounded-full bg-gradient-to-br from-purple-500 to-blue-500 shadow-lg shadow-purple-500/50 flex items-center justify-center">
                {action === 'type' ? (
                    <Type className="w-5 h-5 text-white" />
                ) : action === 'scroll' ? (
                    <ArrowDown className="w-5 h-5 text-white" />
                ) : (
                    <MousePointer className="w-5 h-5 text-white" />
                )}
            </div>

            {/* Action label */}
            {action && (
                <motion.div
                    initial={{ opacity: 0, y: 5 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="absolute top-12 left-1/2 -translate-x-1/2 whitespace-nowrap bg-black/90 text-white text-xs px-3 py-1.5 rounded-lg shadow-lg"
                >
                    {action}
                </motion.div>
            )}
        </motion.div>,
        document.body
    );
}

// =====================================================================
// MAIN COMPONENT
// =====================================================================

export function AgentController({
    isOpen,
    onClose,
    screenCaptureDataUrl,
    autoAllow = false,
    onCursorPositionChange,
    onActionChange
}: AgentControllerProps) {
    // State
    const [goal, setGoal] = useState('');
    const [session, setSession] = useState<AgentSession | null>(null);
    const [isRunning, setIsRunning] = useState(false);
    const [isProcessing, setIsProcessing] = useState(false);
    const [lastAction, setLastAction] = useState<string | null>(null);
    const [lastError, setLastError] = useState<string | null>(null);
    const [cursorPosition, setCursorPosition] = useState({ x: 50, y: 50 });
    const [showCursor, setShowCursor] = useState(false);
    const [actionLog, setActionLog] = useState<string[]>([]);

    // Refs
    const abortControllerRef = useRef<AbortController | null>(null);
    const isRunningRef = useRef(false);
    const sessionIdRef = useRef<string | null>(null);

    // Keep ref in sync
    useEffect(() => {
        isRunningRef.current = isRunning;
    }, [isRunning]);

    // =====================================================================
    // SYSTEM ACTION EXECUTION
    // =====================================================================

    const executeSystemAction = useCallback(async (instructions: ExecutionInstructions): Promise<boolean> => {
        const { type, x_percent, y_percent, text, direction, amount } = instructions;

        try {
            if (type === 'click') {
                if (x_percent === undefined || y_percent === undefined) {
                    console.error('Click requires coordinates');
                    return false;
                }

                // Show cursor at target position
                setCursorPosition({ x: x_percent, y: y_percent });
                setShowCursor(true);
                onCursorPositionChange?.({ x: x_percent, y: y_percent });

                // Small delay for visual feedback
                await new Promise(r => setTimeout(r, 300));

                // Execute click via backend
                const res = await fetch('/api/agent/system-action', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        action: 'click',
                        x_percent,
                        y_percent
                    })
                });

                const data = await res.json();
                if (!data.success) {
                    console.error('Click failed:', data.error);
                    return false;
                }

                console.log(`Clicked at (${data.data?.clicked_at?.x}, ${data.data?.clicked_at?.y})`);
                return true;
            }

            if (type === 'type') {
                if (!text) {
                    console.error('Type requires text');
                    return false;
                }

                // If we have coordinates, click first to focus
                if (x_percent !== undefined && y_percent !== undefined) {
                    setCursorPosition({ x: x_percent, y: y_percent });
                    setShowCursor(true);
                    await new Promise(r => setTimeout(r, 200));

                    await fetch('/api/agent/system-action', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({
                            action: 'click',
                            x_percent,
                            y_percent
                        })
                    });

                    // Wait for focus
                    await new Promise(r => setTimeout(r, 300));
                }

                // Type the text
                const res = await fetch('/api/agent/system-action', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        action: 'type',
                        text
                    })
                });

                const data = await res.json();
                if (!data.success) {
                    console.error('Type failed:', data.error);
                    return false;
                }

                console.log(`Typed: "${text}"`);
                return true;
            }

            if (type === 'scroll') {
                const res = await fetch('/api/agent/system-action', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        action: 'scroll',
                        direction: direction || 'down',
                        amount: amount || 3,
                        x_percent: x_percent ?? 50,
                        y_percent: y_percent ?? 50
                    })
                });

                const data = await res.json();
                if (!data.success) {
                    console.error('Scroll failed:', data.error);
                    return false;
                }

                console.log(`Scrolled ${direction}`);
                return true;
            }

            if (type === 'wait') {
                await new Promise(r => setTimeout(r, 1500));
                return true;
            }

            return true;
        } catch (err) {
            console.error('Action execution failed:', err);
            return false;
        }
    }, [onCursorPositionChange]);

    // =====================================================================
    // AGENT LOOP
    // =====================================================================

    const runAgentLoop = useCallback(async (goalText: string) => {
        if (!screenCaptureDataUrl) {
            setLastError('No screen capture. Please enable screen sharing.');
            return;
        }

        setIsRunning(true);
        setLastError(null);
        setActionLog([]);
        setShowCursor(true);
        isRunningRef.current = true;

        // Create abort controller for this loop
        abortControllerRef.current = new AbortController();

        let loopCount = 0;
        const maxLoops = 50;  // Increased safety limit for longer tasks
        const actionHistory: string[] = []; // Track actions for context

        try {
            while (loopCount < maxLoops && isRunningRef.current) {
                loopCount++;

                // Check if aborted
                if (abortControllerRef.current?.signal.aborted) {
                    break;
                }

                // Call agent API
                setIsProcessing(true);
                setLastAction(`Analyzing screen (step ${loopCount})...`);

                let response;
                try {
                    response = await fetch('/api/agent/voice-action', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({
                            goal: goalText,
                            image_data: screenCaptureDataUrl,
                            session_id: sessionIdRef.current || undefined,
                            action_history: actionHistory.slice(-5) // Send last 5 actions for context
                        }),
                        signal: abortControllerRef.current?.signal
                    });
                } catch (err: any) {
                    if (err.name === 'AbortError') {
                        break;
                    }
                    throw err;
                }

                if (!response.ok) {
                    setLastError(`API error: ${response.status}`);
                    break;
                }

                const result = await response.json();

                if (!result.success) {
                    setLastError(result.error || 'Agent failed');
                    break;
                }

                const data = result.data;
                sessionIdRef.current = data.session_id;

                // Update session info
                setSession({
                    id: data.session_id,
                    goal: goalText,
                    status: data.status === 'goal_completed' ? 'completed' :
                        data.status === 'blocked' ? 'blocked' : 'active',
                    actionCount: data.action_count || loopCount
                });

                // Check completion
                if (data.status === 'goal_completed') {
                    setActionLog(prev => [...prev, '✅ Goal completed!']);
                    setLastAction('Goal completed!');
                    break;
                }

                if (data.status === 'blocked') {
                    setActionLog(prev => [...prev, `❌ Blocked: ${data.reason || 'Unknown'}`]);
                    setLastError(data.reason || 'Agent blocked');
                    break;
                }

                if (data.status === 'max_iterations') {
                    setActionLog(prev => [...prev, '⚠️ Maximum iterations reached']);
                    break;
                }

                // Execute action if we have instructions
                if (data.execution_instructions) {
                    const exec = data.execution_instructions;
                    const actionDesc = exec.instruction || `${exec.type} action`;

                    setLastAction(actionDesc);
                    setActionLog(prev => [...prev, `▶ ${actionDesc}`]);
                    onActionChange?.({ type: exec.type, description: actionDesc });

                    // Track action in history for context
                    actionHistory.push(`${exec.type}: ${actionDesc}`);

                    // Update cursor position
                    if (exec.x_percent !== undefined) {
                        setCursorPosition({
                            x: exec.x_percent,
                            y: exec.y_percent ?? 50
                        });
                    }

                    // Execute the action
                    const success = await executeSystemAction(exec);

                    if (!success) {
                        setActionLog(prev => [...prev, `❌ Action failed - retrying...`]);
                        actionHistory.push('failed: retrying');
                        // Continue trying - maybe next action will work
                    } else {
                        setActionLog(prev => [...prev, `✓ Action completed`]);
                    }

                    setIsProcessing(false);

                    // Wait for screen to update
                    await new Promise(r => setTimeout(r, 1000));
                } else if (data.status === 'no_action_needed' || data.status === 'waiting') {
                    // No action but goal not complete - wait and re-analyze
                    setLastAction('Waiting for screen update...');
                    setActionLog(prev => [...prev, '⏳ Waiting for screen update...']);
                    await new Promise(r => setTimeout(r, 1500));
                    // Continue loop to re-analyze
                } else {
                    // Unexpected state - still continue analysis
                    console.warn('Unexpected state:', data.status);
                    setActionLog(prev => [...prev, `⚠️ Unexpected: ${data.status || 'no status'}`]);
                    await new Promise(r => setTimeout(r, 1000));
                    // Don't break - continue trying
                }
            }
        } catch (err: any) {
            if (err.name !== 'AbortError') {
                setLastError(err.message || 'Agent loop failed');
                console.error('Agent loop error:', err);
            }
        } finally {
            setIsRunning(false);
            setIsProcessing(false);
            setShowCursor(false);
            isRunningRef.current = false;
            onActionChange?.(null);
        }
    }, [screenCaptureDataUrl, executeSystemAction, onActionChange]);

    // =====================================================================
    // HANDLERS
    // =====================================================================

    const handleStart = useCallback(() => {
        if (!goal.trim()) return;
        sessionIdRef.current = null;  // Fresh session
        runAgentLoop(goal.trim());
    }, [goal, runAgentLoop]);

    const handleStop = useCallback(async () => {
        // Abort current operation
        abortControllerRef.current?.abort();
        isRunningRef.current = false;
        setIsRunning(false);
        setShowCursor(false);

        // Tell backend to stop
        try {
            await fetch('/api/agent/stop', { method: 'POST' });
        } catch { }

        setLastAction('Stopped');
        setSession(prev => prev ? { ...prev, status: 'stopped' } : null);
    }, []);

    const handleReset = useCallback(() => {
        handleStop();
        setSession(null);
        setGoal('');
        setActionLog([]);
        setLastError(null);
        sessionIdRef.current = null;
    }, [handleStop]);

    // Cleanup on unmount - ensure complete reset
    useEffect(() => {
        return () => {
            // Abort any running operations
            abortControllerRef.current?.abort();
            isRunningRef.current = false;
            sessionIdRef.current = null;

            // Tell backend to stop and reset
            try { fetch('/api/agent/stop', { method: 'POST' }); } catch { }
        };
    }, []);

    // =====================================================================
    // RENDER
    // =====================================================================

    if (!isOpen) return null;

    return (
        <>
            {/* Agent Cursor */}
            <AnimatePresence>
                {showCursor && (
                    <AgentCursor
                        x={cursorPosition.x}
                        y={cursorPosition.y}
                        action={lastAction || undefined}
                        isVisible={showCursor}
                    />
                )}
            </AnimatePresence>

            {/* Modal */}
            <AnimatePresence>
                <motion.div
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                    className="fixed inset-0 bg-black/40 backdrop-blur-sm z-50 flex items-center justify-center p-4"
                    onClick={(e) => e.target === e.currentTarget && !isRunning && onClose()}
                >
                    <motion.div
                        initial={{ scale: 0.95, opacity: 0 }}
                        animate={{ scale: 1, opacity: 1 }}
                        exit={{ scale: 0.95, opacity: 0 }}
                        className="bg-gray-50/95 dark:bg-[#0A0A0A]/95 backdrop-blur-xl rounded-2xl shadow-2xl max-w-lg w-full overflow-hidden border border-gray-200 dark:border-white/10"
                    >
                        {/* Header */}
                        <div className="flex items-center justify-between px-5 py-4 border-b border-gray-200 dark:border-white/5 bg-white/50 dark:bg-black/30">
                            <div className="flex items-center gap-3">
                                <div className={`p-2 rounded-xl shadow-lg ${isRunning
                                    ? 'bg-gradient-to-br from-green-500 to-emerald-500 shadow-green-500/25'
                                    : 'bg-gradient-to-br from-purple-500 to-blue-500 shadow-purple-500/25'}`}>
                                    {isRunning ? (
                                        <Zap className="w-5 h-5 text-white animate-pulse" />
                                    ) : (
                                        <Shield className="w-5 h-5 text-white" />
                                    )}
                                </div>
                                <div>
                                    <h3 className="font-semibold text-gray-900 dark:text-white">Agent Controller</h3>
                                    <p className="text-xs text-gray-500 dark:text-gray-400">
                                        {session ? `${session.actionCount} actions` : 'Screen automation'}
                                    </p>
                                </div>
                            </div>
                            <button
                                onClick={onClose}
                                disabled={isRunning}
                                className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-white/5 text-gray-500 dark:text-gray-400 transition-colors disabled:opacity-50"
                            >
                                <X className="w-5 h-5" />
                            </button>
                        </div>

                        {/* Content */}
                        <div className="p-5 space-y-4 max-h-[60vh] overflow-y-auto">
                            {/* Error Display */}
                            {lastError && (
                                <motion.div
                                    initial={{ opacity: 0, y: -10 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    className="bg-red-50 dark:bg-red-500/10 border border-red-200 dark:border-red-500/30 rounded-xl p-3"
                                >
                                    <p className="text-sm text-red-700 dark:text-red-300">{lastError}</p>
                                </motion.div>
                            )}

                            {/* No Screen Warning */}
                            {!screenCaptureDataUrl && (
                                <div className="bg-amber-50 dark:bg-amber-500/10 border border-amber-200 dark:border-amber-500/30 rounded-xl p-3">
                                    <p className="text-sm text-amber-700 dark:text-amber-300">
                                        ⚠️ Enable screen sharing in Voice Assistant first
                                    </p>
                                </div>
                            )}

                            {/* Goal Input (when not running) */}
                            {!isRunning && !session && (
                                <div className="space-y-4">
                                    <div className="text-center py-4">
                                        <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-purple-500/20 to-blue-500/20 border border-purple-500/30 flex items-center justify-center mx-auto mb-3">
                                            <Eye className="w-7 h-7 text-purple-400" />
                                        </div>
                                        <h4 className="font-medium text-gray-800 dark:text-gray-200 mb-1">
                                            What should I do?
                                        </h4>
                                        <p className="text-sm text-gray-500 dark:text-gray-400">
                                            Describe the task you want automated
                                        </p>
                                    </div>

                                    <input
                                        type="text"
                                        value={goal}
                                        onChange={(e) => setGoal(e.target.value)}
                                        placeholder="e.g., Search for cats on YouTube"
                                        className="w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-white/10 bg-white dark:bg-white/5 text-gray-900 dark:text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-purple-500/50"
                                        onKeyDown={(e) => e.key === 'Enter' && handleStart()}
                                    />

                                    <button
                                        onClick={handleStart}
                                        disabled={!goal.trim() || !screenCaptureDataUrl}
                                        className="w-full flex items-center justify-center gap-2 px-4 py-3 rounded-xl bg-gradient-to-r from-purple-500 to-blue-500 hover:from-purple-600 hover:to-blue-600 text-white font-medium transition-all disabled:opacity-50 disabled:cursor-not-allowed shadow-lg shadow-purple-500/25"
                                    >
                                        <Play className="w-5 h-5" />
                                        Start Agent
                                    </button>
                                </div>
                            )}

                            {/* Running State */}
                            {isRunning && (
                                <div className="space-y-4">
                                    {/* Current Goal */}
                                    <div className="bg-gradient-to-br from-purple-50 to-blue-50 dark:from-purple-500/10 dark:to-blue-500/10 rounded-xl p-4 border border-purple-200 dark:border-purple-500/30">
                                        <div className="flex items-center justify-between mb-2">
                                            <h4 className="font-medium text-purple-800 dark:text-purple-200 flex items-center gap-2">
                                                <Loader2 className="w-4 h-4 animate-spin" />
                                                Running
                                            </h4>
                                            <span className="text-xs text-purple-600 dark:text-purple-300 bg-purple-100 dark:bg-purple-500/20 px-2 py-0.5 rounded-full">
                                                {session?.actionCount || 0} actions
                                            </span>
                                        </div>
                                        <p className="text-sm text-purple-700 dark:text-purple-300">{goal}</p>
                                    </div>

                                    {/* Current Action */}
                                    {lastAction && (
                                        <div className="bg-white dark:bg-white/5 rounded-xl p-3 border border-gray-200 dark:border-white/10">
                                            <p className="text-sm text-gray-700 dark:text-gray-300 flex items-center gap-2">
                                                <Target className="w-4 h-4 text-blue-500" />
                                                {lastAction}
                                            </p>
                                        </div>
                                    )}

                                    {/* Action Log */}
                                    {actionLog.length > 0 && (
                                        <div className="bg-gray-100 dark:bg-black/30 rounded-xl p-3 max-h-40 overflow-y-auto">
                                            <div className="space-y-1">
                                                {actionLog.slice(-10).map((log, i) => (
                                                    <p key={i} className="text-xs text-gray-600 dark:text-gray-400 font-mono">
                                                        {log}
                                                    </p>
                                                ))}
                                            </div>
                                        </div>
                                    )}

                                    {/* Stop Button */}
                                    <button
                                        onClick={handleStop}
                                        className="w-full flex items-center justify-center gap-2 px-4 py-3 rounded-xl bg-red-500 hover:bg-red-600 text-white font-medium transition-colors shadow-lg shadow-red-500/25"
                                    >
                                        <StopCircle className="w-5 h-5" />
                                        Stop Agent
                                    </button>
                                </div>
                            )}

                            {/* Completed/Stopped State */}
                            {!isRunning && session && (
                                <div className="space-y-4">
                                    <div className={`text-center py-6 rounded-xl ${session.status === 'completed'
                                        ? 'bg-green-50 dark:bg-green-500/10'
                                        : 'bg-gray-50 dark:bg-white/5'
                                        }`}>
                                        <div className={`w-14 h-14 rounded-full flex items-center justify-center mx-auto mb-3 ${session.status === 'completed'
                                            ? 'bg-green-100 dark:bg-green-500/20'
                                            : 'bg-gray-100 dark:bg-white/10'
                                            }`}>
                                            {session.status === 'completed' ? (
                                                <Check className="w-7 h-7 text-green-600 dark:text-green-400" />
                                            ) : (
                                                <StopCircle className="w-7 h-7 text-gray-600 dark:text-gray-400" />
                                            )}
                                        </div>
                                        <h4 className="font-medium text-gray-800 dark:text-gray-200">
                                            {session.status === 'completed' ? 'Goal Completed!' :
                                                session.status === 'blocked' ? 'Agent Blocked' : 'Agent Stopped'}
                                        </h4>
                                        <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
                                            {session.actionCount} actions performed
                                        </p>
                                    </div>

                                    {/* Action Log */}
                                    {actionLog.length > 0 && (
                                        <div className="bg-gray-100 dark:bg-black/30 rounded-xl p-3 max-h-32 overflow-y-auto">
                                            <div className="space-y-1">
                                                {actionLog.map((log, i) => (
                                                    <p key={i} className="text-xs text-gray-600 dark:text-gray-400 font-mono">
                                                        {log}
                                                    </p>
                                                ))}
                                            </div>
                                        </div>
                                    )}

                                    <button
                                        onClick={handleReset}
                                        className="w-full flex items-center justify-center gap-2 px-4 py-2 rounded-xl bg-gray-100 dark:bg-white/10 text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-white/20 transition-colors font-medium"
                                    >
                                        <RefreshCw className="w-4 h-4" />
                                        Start New Task
                                    </button>
                                </div>
                            )}
                        </div>

                        {/* Footer */}
                        {isRunning && (
                            <div className="px-5 py-3 border-t border-gray-200 dark:border-white/5 bg-gray-100/50 dark:bg-black/30">
                                <p className="text-xs text-gray-500 dark:text-gray-400 text-center">
                                    Move mouse to screen corner to trigger emergency stop
                                </p>
                            </div>
                        )}
                    </motion.div>
                </motion.div>
            </AnimatePresence>
        </>
    );
}
