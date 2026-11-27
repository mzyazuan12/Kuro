import { useEffect, useState, useCallback } from 'react';
import { X, ExternalLink, Sparkles, User } from 'lucide-react';
import { Message } from '../types';
import { MathMarkdown } from './MathMarkdown';
import { motion, AnimatePresence } from 'framer-motion';

interface VoiceChatBubbleProps {
    message: Message;
    onDismiss?: () => void;
    onOpenInStudyPanel?: (message: Message) => void;
    autoHideDelay?: number; // ms, 0 = no auto-hide
}

export function VoiceChatBubble({
    message,
    onDismiss,
    onOpenInStudyPanel,
    autoHideDelay = 8000
}: VoiceChatBubbleProps) {
    const [isHovered, setIsHovered] = useState(false);

    const isUser = message.role === 'user';
    const hasStudyContent = !!(
        (message as any).flashcards?.length ||
        (message as any).questions?.length ||
        (message as any).graph_image
    );

    // Auto-dismiss after delay (paused on hover)
    useEffect(() => {
        if (autoHideDelay <= 0 || isHovered) return;

        const timer = setTimeout(() => {
            onDismiss?.();
        }, autoHideDelay);

        return () => clearTimeout(timer);
    }, [autoHideDelay, onDismiss, isHovered]);

    const handleOpenStudyPanel = useCallback(() => {
        onOpenInStudyPanel?.(message);
    }, [message, onOpenInStudyPanel]);

    return (
        <motion.div
            initial={{ opacity: 0, x: 100, scale: 0.9 }}
            animate={{ opacity: 1, x: 0, scale: 1 }}
            exit={{ opacity: 0, x: 100, scale: 0.9 }}
            transition={{ type: 'spring', stiffness: 400, damping: 30 }}
            className={`relative max-w-sm w-full backdrop-blur-xl rounded-xl shadow-2xl overflow-hidden ${isUser
                ? 'bg-emerald-500/90 dark:bg-emerald-600/80 border border-emerald-400/50'
                : 'bg-white/95 dark:bg-gray-800/90 border border-gray-200/50 dark:border-white/10'
                }`}
            onMouseEnter={() => setIsHovered(true)}
            onMouseLeave={() => setIsHovered(false)}
        >
            {/* Header */}
            <div className={`px-3 py-2 flex items-center justify-between ${isUser
                ? 'border-b border-emerald-400/30'
                : 'border-b border-gray-200/50 dark:border-white/10'
                }`}>
                <div className="flex items-center gap-2">
                    <div className={`w-5 h-5 rounded-full flex items-center justify-center ${isUser
                        ? 'bg-white/20'
                        : 'bg-gradient-to-br from-sky-500 to-indigo-600'
                        }`}>
                        {isUser ? (
                            <User className="w-3 h-3 text-white" />
                        ) : (
                            <Sparkles className="w-3 h-3 text-white" />
                        )}
                    </div>
                    <span className={`text-xs font-medium ${isUser ? 'text-white' : 'text-gray-700 dark:text-white/90'
                        }`}>
                        {isUser ? 'You' : 'Assistant'}
                    </span>
                </div>

                <button
                    onClick={onDismiss}
                    className={`p-1 rounded-full transition-colors ${isUser
                        ? 'hover:bg-white/20 text-white/70 hover:text-white'
                        : 'hover:bg-gray-100 dark:hover:bg-white/10 text-gray-400 hover:text-gray-600 dark:text-white/50 dark:hover:text-white'
                        }`}
                >
                    <X className="w-3.5 h-3.5" />
                </button>
            </div>

            {/* Content */}
            <div className={`px-3 py-2 text-sm max-h-32 overflow-y-auto ${isUser ? 'text-white' : 'text-gray-700 dark:text-white/90'
                }`}>
                {isUser ? (
                    <p className="line-clamp-3">{message.content}</p>
                ) : (
                    <div className="prose prose-sm dark:prose-invert max-w-none prose-p:my-1 prose-p:leading-relaxed line-clamp-4">
                        <MathMarkdown content={message.content?.slice(0, 300) + (message.content?.length > 300 ? '...' : '')} />
                    </div>
                )}
            </div>

            {/* Actions */}
            {!isUser && hasStudyContent && (
                <div className="px-3 py-2 border-t border-gray-200/50 dark:border-white/10 bg-gray-50/50 dark:bg-white/5">
                    <button
                        onClick={handleOpenStudyPanel}
                        className="w-full flex items-center justify-center gap-2 px-3 py-1.5 rounded-lg bg-emerald-500 hover:bg-emerald-600 text-white text-xs font-medium transition-colors"
                    >
                        <ExternalLink className="w-3.5 h-3.5" />
                        Open in Study Panel
                    </button>
                </div>
            )}

            {/* Auto-hide progress indicator */}
            {autoHideDelay > 0 && !isHovered && (
                <div className="h-0.5 w-full bg-gray-200/30 dark:bg-white/10">
                    <motion.div
                        initial={{ width: '100%' }}
                        animate={{ width: '0%' }}
                        transition={{ duration: autoHideDelay / 1000, ease: 'linear' }}
                        className={`h-full ${isUser ? 'bg-white/50' : 'bg-emerald-500'}`}
                    />
                </div>
            )}
        </motion.div>
    );
}

interface VoiceChatBubbleStackProps {
    messages: Message[];
    onDismiss: (messageId: string) => void;
    onOpenInStudyPanel?: (message: Message) => void;
    maxVisible?: number;
}

export function VoiceChatBubbleStack({
    messages,
    onDismiss,
    onOpenInStudyPanel,
    maxVisible = 4
}: VoiceChatBubbleStackProps) {
    const visibleMessages = messages.slice(-maxVisible);

    return (
        <div className="fixed top-20 right-4 z-50 flex flex-col gap-3 pointer-events-none">
            <AnimatePresence mode="popLayout">
                {visibleMessages.map((msg) => (
                    <div key={msg.id} className="pointer-events-auto">
                        <VoiceChatBubble
                            message={msg}
                            onDismiss={() => onDismiss(msg.id)}
                            onOpenInStudyPanel={onOpenInStudyPanel}
                        />
                    </div>
                ))}
            </AnimatePresence>
        </div>
    );
}
