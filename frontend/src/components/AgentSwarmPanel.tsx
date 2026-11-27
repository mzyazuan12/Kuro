'use client';

import { useState, useEffect, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
    Bot,
    CheckCircle2,
    Loader2,
    Code2,
    Search,
    Layout,
    Palette,
    Database,
    Component,
    AlertCircle,
    ChevronDown,
    ChevronRight,
    FileCode2,
    Zap,
} from 'lucide-react';
import { cn } from '../utils/cn';
import { getApiHeaders } from '../lib/api';

/**
 * SubAgent represents a specialized agent working on a task
 */
export interface SubAgent {
    id: string;
    role: string;
    task: string;
    status: 'pending' | 'working' | 'complete' | 'error';
    progress: number;
    files: string[];
    error?: string;
}

/**
 * FileProgress tracks the progress of a file being generated
 */
export interface FileProgress {
    path: string;
    agentId: string;
    status: 'writing' | 'complete';
    progress: number;
    lineCount: number;
    chunks: string[];
}

/**
 * SwarmEvent represents an event from the SSE stream
 */
export interface SwarmEvent {
    type: string;
    agent_id?: string;
    agent_role?: string;
    task_description?: string;
    file_path?: string;
    code_chunk?: string;
    line_number?: number;
    total_lines?: number;
    progress?: number;
    status?: string;
    error_message?: string;
    metadata?: Record<string, unknown>;
}

interface AgentSwarmPanelProps {
    agents: SubAgent[];
    isActive: boolean;
    onAgentClick?: (agent: SubAgent) => void;
    className?: string;
    compact?: boolean;
}

/**
 * Map agent roles to their corresponding icons
 */
const roleIcons: Record<string, React.ComponentType<{ className?: string }>> = {
    frontend: Code2,
    styling: Palette,
    backend: Database,
    components: Component,
    layout: Layout,
    state: Zap,
    orchestrator: Bot,
    research: Search,
};

/**
 * Map agent roles to their display colors
 */
const roleColors: Record<string, { bg: string; text: string; border: string }> = {
    frontend: {
        bg: 'bg-blue-100 dark:bg-blue-500/20',
        text: 'text-blue-600 dark:text-blue-400',
        border: 'border-blue-200 dark:border-blue-500/30',
    },
    styling: {
        bg: 'bg-pink-100 dark:bg-pink-500/20',
        text: 'text-pink-600 dark:text-pink-400',
        border: 'border-pink-200 dark:border-pink-500/30',
    },
    backend: {
        bg: 'bg-green-100 dark:bg-green-500/20',
        text: 'text-green-600 dark:text-green-400',
        border: 'border-green-200 dark:border-green-500/30',
    },
    components: {
        bg: 'bg-purple-100 dark:bg-purple-500/20',
        text: 'text-purple-600 dark:text-purple-400',
        border: 'border-purple-200 dark:border-purple-500/30',
    },
    layout: {
        bg: 'bg-orange-100 dark:bg-orange-500/20',
        text: 'text-orange-600 dark:text-orange-400',
        border: 'border-orange-200 dark:border-orange-500/30',
    },
    state: {
        bg: 'bg-yellow-100 dark:bg-yellow-500/20',
        text: 'text-yellow-600 dark:text-yellow-400',
        border: 'border-yellow-200 dark:border-yellow-500/30',
    },
    orchestrator: {
        bg: 'bg-gray-100 dark:bg-white/10',
        text: 'text-gray-600 dark:text-gray-400',
        border: 'border-gray-200 dark:border-white/10',
    },
    research: {
        bg: 'bg-cyan-100 dark:bg-cyan-500/20',
        text: 'text-cyan-600 dark:text-cyan-400',
        border: 'border-cyan-200 dark:border-cyan-500/30',
    },
};

/**
 * AgentSwarmPanel - Displays real-time progress of sub-agents
 * 
 * This component visualizes the parallel execution of specialized agents
 * working together to generate code, similar to the Kimi K2.5 paradigm.
 */
export function AgentSwarmPanel({
    agents,
    isActive,
    onAgentClick,
    className,
    compact = false,
}: AgentSwarmPanelProps) {
    const [expandedAgents, setExpandedAgents] = useState<Set<string>>(new Set());

    // Auto-expand working agents
    useEffect(() => {
        const workingAgentIds = agents
            .filter((a) => a.status === 'working')
            .map((a) => a.id);

        setExpandedAgents((prev) => {
            const next = new Set(prev);
            workingAgentIds.forEach((id) => next.add(id));
            return next;
        });
    }, [agents]);

    const toggleExpanded = useCallback((agentId: string) => {
        setExpandedAgents((prev) => {
            const next = new Set(prev);
            if (next.has(agentId)) {
                next.delete(agentId);
            } else {
                next.add(agentId);
            }
            return next;
        });
    }, []);

    const workingCount = agents.filter((a) => a.status === 'working').length;
    const completedCount = agents.filter((a) => a.status === 'complete').length;
    const errorCount = agents.filter((a) => a.status === 'error').length;

    return (
        <div
            className={cn(
                'flex flex-col h-full bg-gray-50 dark:bg-[#0d1117]',
                'border-t border-gray-200 dark:border-white/10',
                className
            )}
        >
            {/* Header */}
            <div className="flex items-center justify-between px-4 py-3 border-b border-gray-200 dark:border-white/10">
                <div className="flex items-center gap-2">
                    <Bot className="w-4 h-4 text-blue-500" />
                    <span className="text-sm font-medium text-gray-700 dark:text-white/80">
                        Agent Swarm
                    </span>
                    {isActive && (
                        <span className="flex items-center gap-1 px-2 py-0.5 text-xs rounded-full bg-blue-100 dark:bg-blue-500/20 text-blue-600 dark:text-blue-400">
                            <span className="w-1.5 h-1.5 bg-blue-500 rounded-full animate-pulse" />
                            {workingCount} active
                        </span>
                    )}
                </div>

                {/* Stats */}
                <div className="flex items-center gap-3 text-xs text-gray-500 dark:text-white/50">
                    {completedCount > 0 && (
                        <span className="flex items-center gap-1">
                            <CheckCircle2 className="w-3 h-3 text-green-500" />
                            {completedCount}
                        </span>
                    )}
                    {errorCount > 0 && (
                        <span className="flex items-center gap-1">
                            <AlertCircle className="w-3 h-3 text-red-500" />
                            {errorCount}
                        </span>
                    )}
                </div>
            </div>

            {/* Agent List */}
            <div className="flex-1 overflow-y-auto p-3 space-y-2">
                {agents.length === 0 ? (
                    <div className="flex flex-col items-center justify-center h-full text-gray-400 dark:text-white/30">
                        <Bot className="w-8 h-8 mb-2 opacity-50" />
                        <span className="text-sm">Waiting for agents...</span>
                    </div>
                ) : (
                    <AnimatePresence mode="popLayout">
                        {agents.map((agent) => (
                            <AgentCard
                                key={agent.id}
                                agent={agent}
                                expanded={expandedAgents.has(agent.id)}
                                onToggle={() => toggleExpanded(agent.id)}
                                onClick={() => onAgentClick?.(agent)}
                                compact={compact}
                            />
                        ))}
                    </AnimatePresence>
                )}
            </div>

            {/* Footer with summary */}
            {agents.length > 0 && (
                <div className="px-4 py-2 border-t border-gray-200 dark:border-white/10">
                    <div className="flex items-center justify-between text-xs text-gray-500 dark:text-white/50">
                        <span>{agents.length} agents</span>
                        <span>
                            {agents.reduce((acc, a) => acc + a.files.length, 0)} files
                        </span>
                    </div>
                </div>
            )}
        </div>
    );
}

interface AgentCardProps {
    agent: SubAgent;
    expanded: boolean;
    onToggle: () => void;
    onClick?: () => void;
    compact?: boolean;
}

function AgentCard({ agent, expanded, onToggle, onClick, compact }: AgentCardProps) {
    const Icon = roleIcons[agent.role.toLowerCase()] || Bot;
    const colors = roleColors[agent.role.toLowerCase()] || roleColors.orchestrator;

    const statusStyles = {
        pending: 'bg-gray-50 dark:bg-white/5 border-gray-200 dark:border-white/10',
        working: `bg-gradient-to-r from-white to-${colors.bg} dark:from-[#161b22] dark:to-[#1a1f26] ${colors.border}`,
        complete: 'bg-green-50 dark:bg-green-500/5 border-green-200 dark:border-green-500/20',
        error: 'bg-red-50 dark:bg-red-500/5 border-red-200 dark:border-red-500/20',
    };

    return (
        <motion.div
            layout
            initial={{ opacity: 0, y: 10, scale: 0.95 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, scale: 0.95 }}
            transition={{ duration: 0.2, ease: 'easeOut' }}
            className={cn(
                'rounded-lg border transition-all duration-200 overflow-hidden',
                statusStyles[agent.status],
                onClick && 'cursor-pointer hover:shadow-md'
            )}
            onClick={onClick}
        >
            <div className="p-3">
                <div className="flex items-start gap-3">
                    {/* Status Icon */}
                    <div
                        className={cn(
                            'p-2 rounded-lg shrink-0 transition-colors',
                            agent.status === 'working' && colors.bg,
                            agent.status === 'complete' && 'bg-green-100 dark:bg-green-500/20',
                            agent.status === 'error' && 'bg-red-100 dark:bg-red-500/20',
                            agent.status === 'pending' && 'bg-gray-100 dark:bg-white/10'
                        )}
                    >
                        {agent.status === 'working' ? (
                            <Loader2 className={cn('w-4 h-4 animate-spin', colors.text)} />
                        ) : agent.status === 'complete' ? (
                            <CheckCircle2 className="w-4 h-4 text-green-500" />
                        ) : agent.status === 'error' ? (
                            <AlertCircle className="w-4 h-4 text-red-500" />
                        ) : (
                            <Icon className="w-4 h-4 text-gray-400" />
                        )}
                    </div>

                    {/* Agent Info */}
                    <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 mb-0.5">
                            <span
                                className={cn(
                                    'text-sm font-medium capitalize',
                                    agent.status === 'working'
                                        ? colors.text
                                        : 'text-gray-900 dark:text-white'
                                )}
                            >
                                {agent.role} Agent
                            </span>
                            {agent.status === 'working' && (
                                <motion.span
                                    initial={{ opacity: 0 }}
                                    animate={{ opacity: 1 }}
                                    className={cn('text-xs', colors.text)}
                                >
                                    working...
                                </motion.span>
                            )}
                        </div>
                        <p className="text-xs text-gray-500 dark:text-white/50 truncate">
                            {agent.task}
                        </p>

                        {/* Files Generated */}
                        {agent.files.length > 0 && !compact && (
                            <div className="mt-2">
                                <button
                                    onClick={(e) => {
                                        e.stopPropagation();
                                        onToggle();
                                    }}
                                    className="flex items-center gap-1 text-xs text-gray-500 dark:text-white/50 hover:text-gray-700 dark:hover:text-white/70 transition-colors"
                                >
                                    {expanded ? (
                                        <ChevronDown className="w-3 h-3" />
                                    ) : (
                                        <ChevronRight className="w-3 h-3" />
                                    )}
                                    <FileCode2 className="w-3 h-3" />
                                    {agent.files.length} file{agent.files.length !== 1 && 's'}
                                </button>

                                <AnimatePresence>
                                    {expanded && (
                                        <motion.div
                                            initial={{ height: 0, opacity: 0 }}
                                            animate={{ height: 'auto', opacity: 1 }}
                                            exit={{ height: 0, opacity: 0 }}
                                            transition={{ duration: 0.2 }}
                                            className="overflow-hidden"
                                        >
                                            <div className="mt-2 flex flex-wrap gap-1">
                                                {agent.files.map((file) => (
                                                    <span
                                                        key={file}
                                                        className="px-1.5 py-0.5 text-[10px] rounded bg-gray-100 dark:bg-white/10 text-gray-600 dark:text-white/60 font-mono truncate max-w-[150px]"
                                                        title={file}
                                                    >
                                                        {file.split('/').pop()}
                                                    </span>
                                                ))}
                                            </div>
                                        </motion.div>
                                    )}
                                </AnimatePresence>
                            </div>
                        )}

                        {/* Error Message */}
                        {agent.status === 'error' && agent.error && (
                            <p className="mt-1 text-xs text-red-500 truncate">{agent.error}</p>
                        )}
                    </div>
                </div>

                {/* Progress Bar */}
                {agent.status === 'working' && (
                    <div className="mt-3 h-1 rounded-full bg-gray-200 dark:bg-white/10 overflow-hidden">
                        <motion.div
                            className={cn('h-full', colors.bg.replace('bg-', 'bg-').replace('/20', ''))}
                            style={{ backgroundColor: 'currentColor' }}
                            initial={{ width: 0 }}
                            animate={{ width: `${Math.max(5, agent.progress)}%` }}
                            transition={{ duration: 0.3, ease: 'easeOut' }}
                        />
                    </div>
                )}
            </div>
        </motion.div>
    );
}

/**
 * Hook for managing SSE connection to the code-stream endpoint
 */
export function useAgentSwarmStream(
    sessionId: string | null,
    onFileChunk?: (path: string, chunk: string) => void
) {
    const [agents, setAgents] = useState<SubAgent[]>([]);
    const [isConnected, setIsConnected] = useState(false);
    const [error, setError] = useState<string | null>(null);

    const handleEvent = useCallback((event: SwarmEvent) => {
        switch (event.type) {
            case 'agent_created':
                setAgents((prev) => [
                    ...prev,
                    {
                        id: event.agent_id || `agent_${Date.now()}`,
                        role: event.agent_role || 'unknown',
                        task: event.task_description || '',
                        status: 'pending',
                        progress: 0,
                        files: event.metadata?.target_files as string[] || [],
                    },
                ]);
                break;

            case 'agent_working':
                setAgents((prev) =>
                    prev.map((a) =>
                        a.id === event.agent_id
                            ? { ...a, status: 'working' as const }
                            : a
                    )
                );
                break;

            case 'file_started':
                // Optional: notify start of file
                break;

            case 'file_chunk':
                // Send chunk to callback
                if (onFileChunk && event.file_path && event.code_chunk) {
                    onFileChunk(event.file_path, event.code_chunk);
                }

                setAgents((prev) =>
                    prev.map((a) =>
                        a.id === event.agent_id
                            ? {
                                ...a,
                                progress: event.progress || a.progress,
                                files: event.file_path && !a.files.includes(event.file_path)
                                    ? [...a.files, event.file_path]
                                    : a.files,
                            }
                            : a
                    )
                );
                break;

            case 'agent_complete':
                setAgents((prev) =>
                    prev.map((a) =>
                        a.id === event.agent_id
                            ? {
                                ...a,
                                status: 'complete' as const,
                                progress: 100,
                                files: event.metadata?.files as string[] || a.files,
                            }
                            : a
                    )
                );
                break;

            case 'agent_error':
                setAgents((prev) =>
                    prev.map((a) =>
                        a.id === event.agent_id
                            ? {
                                ...a,
                                status: 'error' as const,
                                error: event.error_message,
                            }
                            : a
                    )
                );
                break;

            case 'swarm_complete':
                setIsConnected(false);
                break;

            case 'error':
                setError(event.error_message || 'Unknown error');
                setIsConnected(false);
                break;

            default:
                break;
        }
    }, []);

    const connect = useCallback(
        async (prompt: string, framework: string = 'nextjs') => {
            if (!sessionId) return;

            setAgents([]);
            setError(null);
            setIsConnected(true);

            try {
                const response = await fetch('/api/generate/code-stream', {
                    method: 'POST',
                    headers: getApiHeaders(),
                    body: JSON.stringify({
                        message: prompt,
                        session_id: sessionId,
                        framework,
                        agent_swarm_mode: true,
                    }),
                });

                if (!response.ok) {
                    throw new Error(`HTTP ${response.status}`);
                }

                const reader = response.body?.getReader();
                if (!reader) {
                    throw new Error('No response body');
                }

                const decoder = new TextDecoder();
                let buffer = '';

                while (true) {
                    const { done, value } = await reader.read();
                    if (done) break;

                    buffer += decoder.decode(value, { stream: true });
                    const lines = buffer.split('\n');
                    buffer = lines.pop() || '';

                    for (const line of lines) {
                        if (line.startsWith('data: ')) {
                            const data = line.slice(6);
                            if (data === '[DONE]') {
                                setIsConnected(false);
                                return;
                            }
                            try {
                                const event = JSON.parse(data) as SwarmEvent;
                                handleEvent(event);
                            } catch {
                                // Ignore parse errors
                            }
                        }
                    }
                }
            } catch (err) {
                setError(err instanceof Error ? err.message : 'Connection failed');
                setIsConnected(false);
            }
        },
        [sessionId, handleEvent]
    );

    const reset = useCallback(() => {
        setAgents([]);
        setError(null);
        setIsConnected(false);
    }, []);

    return {
        agents,
        isConnected,
        error,
        connect,
        reset,
    };
}

export default AgentSwarmPanel;
