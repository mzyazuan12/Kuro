import { X, FileText, Video, GraduationCap, BarChart3, Play, Clock } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { useUIStore } from '../store/ui-store';

interface VoiceItemsPanelProps {
    isOpen: boolean;
    onClose: () => void;
    onOpenItem: (item: any) => void;
}

export function VoiceItemsPanel({ isOpen, onClose, onOpenItem }: VoiceItemsPanelProps) {
    const { voiceStudyItems } = useUIStore();

    const getIcon = (type: string) => {
        switch (type) {
            case 'flashcard': return <FileText className="w-4 h-4" />;
            case 'video': return <Video className="w-4 h-4" />;
            case 'exam': return <GraduationCap className="w-4 h-4" />;
            case 'graph': return <BarChart3 className="w-4 h-4" />;
            default: return <FileText className="w-4 h-4" />;
        }
    };

    const getTypeLabel = (type: string) => {
        switch (type) {
            case 'flashcard': return 'Flashcards';
            case 'video': return 'Video';
            case 'exam': return 'Practice Exam';
            case 'graph': return 'Graph';
            default: return type;
        }
    };

    const getTypeColor = (type: string) => {
        switch (type) {
            case 'flashcard': return 'from-blue-500 to-indigo-600';
            case 'video': return 'from-purple-500 to-pink-600';
            case 'exam': return 'from-emerald-500 to-teal-600';
            case 'graph': return 'from-orange-500 to-red-600';
            default: return 'from-gray-500 to-gray-600';
        }
    };

    return (
        <AnimatePresence>
            {isOpen && (
                <motion.div
                    initial={{ opacity: 0, x: 20 }}
                    animate={{ opacity: 1, x: 0 }}
                    exit={{ opacity: 0, x: 20 }}
                    transition={{ duration: 0.2 }}
                    className="absolute top-0 right-0 bottom-0 w-72 bg-white/95 dark:bg-gray-900/95 backdrop-blur-xl border-l border-gray-200 dark:border-white/10 z-40 flex flex-col shadow-2xl"
                >
                    {/* Header */}
                    <div className="flex items-center justify-between px-4 py-3 border-b border-gray-200 dark:border-white/10">
                        <h3 className="text-sm font-semibold text-gray-900 dark:text-white flex items-center gap-2">
                            <FileText className="w-4 h-4" />
                            Created Items
                        </h3>
                        <button
                            onClick={onClose}
                            className="p-1.5 rounded-lg hover:bg-gray-100 dark:hover:bg-white/10 text-gray-500 dark:text-white/50 transition-colors"
                        >
                            <X className="w-4 h-4" />
                        </button>
                    </div>

                    {/* Items List */}
                    <div className="flex-1 overflow-y-auto p-3 space-y-2">
                        {voiceStudyItems.length === 0 ? (
                            <div className="flex flex-col items-center justify-center h-full text-center px-4">
                                <div className="w-12 h-12 rounded-full bg-gray-100 dark:bg-white/5 flex items-center justify-center mb-3">
                                    <FileText className="w-6 h-6 text-gray-400 dark:text-white/30" />
                                </div>
                                <p className="text-sm text-gray-500 dark:text-white/50">No items yet</p>
                                <p className="text-xs text-gray-400 dark:text-white/30 mt-1">
                                    Ask me to create flashcards, videos, or exams
                                </p>
                            </div>
                        ) : (
                            voiceStudyItems.map((item) => (
                                <motion.button
                                    key={item.id}
                                    initial={{ opacity: 0, y: 10 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    onClick={() => onOpenItem(item)}
                                    className="w-full p-3 rounded-xl bg-gray-50 dark:bg-white/5 hover:bg-gray-100 dark:hover:bg-white/10 border border-gray-200 dark:border-white/10 transition-all duration-200 text-left group"
                                >
                                    <div className="flex items-start gap-3">
                                        <div className={`w-8 h-8 rounded-lg bg-gradient-to-br ${getTypeColor(item.type)} flex items-center justify-center text-white shadow-lg flex-shrink-0`}>
                                            {getIcon(item.type)}
                                        </div>
                                        <div className="flex-1 min-w-0">
                                            <div className="flex items-center gap-2">
                                                <span className="text-xs font-medium text-gray-500 dark:text-white/50 uppercase tracking-wide">
                                                    {getTypeLabel(item.type)}
                                                </span>
                                            </div>
                                            <p className="text-sm text-gray-900 dark:text-white truncate mt-0.5">
                                                {item.message.content?.slice(0, 50) || 'Untitled'}...
                                            </p>
                                            <div className="flex items-center gap-1 mt-1 text-[10px] text-gray-400 dark:text-white/30">
                                                <Clock className="w-3 h-3" />
                                                {new Date(item.createdAt).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                                            </div>
                                        </div>
                                        {item.type === 'video' && (
                                            <div className="p-1.5 rounded-full bg-white dark:bg-white/10 opacity-0 group-hover:opacity-100 transition-opacity">
                                                <Play className="w-3 h-3 text-gray-600 dark:text-white" />
                                            </div>
                                        )}
                                    </div>
                                </motion.button>
                            ))
                        )}
                    </div>
                </motion.div>
            )}
        </AnimatePresence>
    );
}
