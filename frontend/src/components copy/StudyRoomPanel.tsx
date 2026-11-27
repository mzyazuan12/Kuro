import { useState, useMemo } from 'react';
import { X, Library, Video, FileText, GraduationCap, BarChart3, ChevronRight, ChevronLeft } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { Message } from '../types';
import { useUIStore } from '../store/ui-store';
import { VideoPlayer } from './VideoPlayer';
import { FlipCard } from './FlipCard';
import { PracticeExamDisplay } from './PracticeExamDisplay';
import { MathMarkdown } from './MathMarkdown';

interface StudyRoomPanelProps {
    isOpen: boolean;
    onClose: () => void;
    messages: Message[];
}

interface StudyItem {
    id: string;
    type: 'flashcard' | 'video' | 'exam' | 'graph';
    message: Message;
    title: string;
    count?: number;
}

export function StudyRoomPanel({ isOpen, onClose, messages }: StudyRoomPanelProps) {
    const { openStudySidebar } = useUIStore();
    const [selectedItem, setSelectedItem] = useState<StudyItem | null>(null);
    const [currentCardIndex, setCurrentCardIndex] = useState(0);
    const [isCardFlipped, setIsCardFlipped] = useState(false);

    // Extract study items from messages
    const studyItems = useMemo(() => {
        const items: StudyItem[] = [];

        messages.forEach((msg) => {
            if (msg.role !== 'assistant') return;

            const msgAny = msg as any;

            // Check for flashcards
            if (msgAny.flashcards?.length > 0) {
                items.push({
                    id: `${msg.id}-flashcard`,
                    type: 'flashcard',
                    message: msg,
                    title: msg.title || 'Flashcards',
                    count: msgAny.flashcards.length,
                });
            }

            // Check for video
            if (msgAny.video_url) {
                items.push({
                    id: `${msg.id}-video`,
                    type: 'video',
                    message: msg,
                    title: msg.title || 'Generated Video',
                });
            }

            // Check for exam/questions
            if (msgAny.questions?.length > 0 || msgAny.practice_exam?.questions?.length > 0) {
                const questions = msgAny.questions || msgAny.practice_exam?.questions || [];
                items.push({
                    id: `${msg.id}-exam`,
                    type: 'exam',
                    message: msg,
                    title: msgAny.exam_title || msgAny.practice_exam?.exam_title || 'Practice Exam',
                    count: questions.length,
                });
            }

            // Check for graph
            if (msgAny.graph_image) {
                items.push({
                    id: `${msg.id}-graph`,
                    type: 'graph',
                    message: msg,
                    title: 'Math Graph',
                });
            }
        });

        return items;
    }, [messages]);

    const getIcon = (type: string) => {
        switch (type) {
            case 'flashcard': return <FileText className="w-5 h-5" />;
            case 'video': return <Video className="w-5 h-5" />;
            case 'exam': return <GraduationCap className="w-5 h-5" />;
            case 'graph': return <BarChart3 className="w-5 h-5" />;
            default: return <FileText className="w-5 h-5" />;
        }
    };

    const getTypeColor = (_type: string) => {
        // ChatGPT-style black/white theme - neutral colors for all types
        return 'bg-gray-800 dark:bg-white/10';
    };

    const getTypeLabel = (type: string) => {
        switch (type) {
            case 'flashcard': return 'Flashcards';
            case 'video': return 'Video';
            case 'exam': return 'Practice Exam';
            case 'graph': return 'Graph';
            default: return 'Item';
        }
    };

    const handleItemClick = (item: StudyItem) => {
        setSelectedItem(item);
        setCurrentCardIndex(0);
        setIsCardFlipped(false);
    };

    const renderSelectedContent = () => {
        if (!selectedItem) return null;

        const msgAny = selectedItem.message as any;

        switch (selectedItem.type) {
            case 'video':
                return (
                    <div className="w-full max-w-4xl mx-auto">
                        <VideoPlayer
                            src={msgAny.video_url}
                            title={selectedItem.title}
                            manimCode={msgAny.manim_code}
                            layout={msgAny.layout}
                            scrollPanels={msgAny.scroll_panels}
                        />
                    </div>
                );

            case 'flashcard':
                const flashcards = msgAny.flashcards || [];
                const currentCard = flashcards[currentCardIndex];
                const totalCards = flashcards.length;
                return (
                    <div className="w-full max-w-2xl mx-auto space-y-6">
                        {/* Progress Line */}
                        <div className="rounded-lg border border-gray-200 dark:border-white/10 bg-white dark:bg-[#0A0A0A] p-3">
                            <div className="flex justify-between items-center px-2 mb-2">
                                <span className="text-xs font-medium text-gray-500 dark:text-white/40">
                                    Card {currentCardIndex + 1} of {totalCards}
                                </span>
                            </div>
                            <div className="flex items-center gap-1 px-2">
                                {Array.from({ length: totalCards }).map((_, index) => {
                                    const isActive = index === currentCardIndex;
                                    const isPast = index < currentCardIndex;
                                    return (
                                        <button
                                            key={index}
                                            onClick={() => {
                                                setCurrentCardIndex(index);
                                                setIsCardFlipped(false);
                                            }}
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
                                        />
                                    );
                                })}
                            </div>
                        </div>

                        {currentCard && (
                            <FlipCard
                                isFlipped={isCardFlipped}
                                onToggle={() => setIsCardFlipped(!isCardFlipped)}
                                front={
                                    <div className="p-4">
                                        <MathMarkdown content={String(currentCard.front ?? '')} className="text-lg text-gray-900 dark:text-white" />
                                    </div>
                                }
                                back={
                                    <div className="p-4">
                                        <MathMarkdown content={String(currentCard.back ?? '')} className="text-lg text-gray-900 dark:text-white" />
                                    </div>
                                }
                            />
                        )}
                        <div className="flex justify-center gap-3">
                            <button
                                onClick={() => {
                                    setCurrentCardIndex(Math.max(0, currentCardIndex - 1));
                                    setIsCardFlipped(false);
                                }}
                                disabled={currentCardIndex === 0}
                                className="flex items-center gap-2 px-4 py-2.5 rounded-lg border border-gray-200 dark:border-white/10 bg-white dark:bg-white/5 hover:bg-gray-50 dark:hover:bg-white/10 disabled:opacity-50 disabled:cursor-not-allowed text-sm font-medium transition-colors text-gray-900 dark:text-white"
                            >
                                <ChevronLeft className="w-4 h-4" />
                                Previous
                            </button>
                            <button
                                onClick={() => {
                                    setCurrentCardIndex(Math.min(flashcards.length - 1, currentCardIndex + 1));
                                    setIsCardFlipped(false);
                                }}
                                disabled={currentCardIndex >= flashcards.length - 1}
                                className="flex items-center gap-2 px-4 py-2.5 rounded-lg bg-gray-900 dark:bg-white text-white dark:text-gray-900 hover:bg-gray-800 dark:hover:bg-white/90 disabled:opacity-50 disabled:cursor-not-allowed text-sm font-medium transition-colors"
                            >
                                Next
                                <ChevronRight className="w-4 h-4" />
                            </button>
                        </div>
                    </div>
                );

            case 'exam':
                return (
                    <div className="w-full max-w-3xl mx-auto">
                        <PracticeExamDisplay message={selectedItem.message} />
                    </div>
                );

            case 'graph':
                return (
                    <div className="w-full max-w-3xl mx-auto">
                        <img
                            src={msgAny.graph_image}
                            alt="Math Graph"
                            className="w-full rounded-xl border border-gray-200 dark:border-white/10"
                        />
                    </div>
                );

            default:
                return null;
        }
    };

    return (
        <AnimatePresence>
            {isOpen && (
                <>
                    {/* Backdrop */}
                    <motion.div
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        onClick={onClose}
                        className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50"
                    />

                    {/* Full-screen Panel */}
                    <motion.div
                        initial={{ opacity: 0, scale: 0.95 }}
                        animate={{ opacity: 1, scale: 1 }}
                        exit={{ opacity: 0, scale: 0.95 }}
                        transition={{ duration: 0.2, ease: 'easeOut' }}
                        className="fixed inset-4 sm:inset-6 md:inset-8 lg:inset-12 bg-white dark:bg-[#0a0a0a] rounded-2xl border border-gray-200 dark:border-white/10 shadow-2xl overflow-hidden z-50 flex"
                    >
                        {/* Left Sidebar - Item List */}
                        <div className="w-64 lg:w-72 border-r border-gray-200 dark:border-white/10 bg-gray-50 dark:bg-black/40 flex flex-col">
                            {/* Sidebar Header */}
                            <div className="p-4 border-b border-gray-200 dark:border-white/10">
                                <div className="flex items-center gap-3">
                                    <div className="w-10 h-10 rounded-xl bg-gray-800 dark:bg-white/10 flex items-center justify-center text-white shadow-lg">
                                        <Library className="w-5 h-5" />
                                    </div>
                                    <div>
                                        <h2 className="text-lg font-semibold text-gray-900 dark:text-white">Study Room</h2>
                                        <p className="text-xs text-gray-500 dark:text-white/50">
                                            {studyItems.length} item{studyItems.length !== 1 ? 's' : ''}
                                        </p>
                                    </div>
                                </div>
                            </div>

                            {/* Item List */}
                            <div className="flex-1 overflow-y-auto p-3 space-y-1 aesthetic-scrollbar">
                                {studyItems.length === 0 ? (
                                    <div className="flex flex-col items-center justify-center py-12 text-center px-4">
                                        <div className="w-12 h-12 rounded-full bg-gray-100 dark:bg-white/5 flex items-center justify-center mb-3">
                                            <Library className="w-6 h-6 text-gray-400 dark:text-white/30" />
                                        </div>
                                        <p className="text-sm text-gray-500 dark:text-white/40">
                                            No study materials yet
                                        </p>
                                        <p className="text-xs text-gray-400 dark:text-white/30 mt-1">
                                            Create flashcards, videos, or exams to see them here
                                        </p>
                                    </div>
                                ) : (
                                    studyItems.map((item) => (
                                        <button
                                            key={item.id}
                                            onClick={() => handleItemClick(item)}
                                            className={`w-full flex items-center gap-3 p-3 rounded-xl text-left transition-all ${selectedItem?.id === item.id
                                                ? 'bg-white dark:bg-white/10 shadow-sm border border-gray-200 dark:border-white/10'
                                                : 'hover:bg-white/50 dark:hover:bg-white/5'
                                                }`}
                                        >
                                            <div className={`w-9 h-9 rounded-lg ${getTypeColor(item.type)} flex items-center justify-center text-white shadow-md flex-shrink-0`}>
                                                {getIcon(item.type)}
                                            </div>
                                            <div className="flex-1 min-w-0">
                                                <p className="text-xs font-medium text-gray-500 dark:text-white/50 uppercase tracking-wide">
                                                    {getTypeLabel(item.type)}
                                                </p>
                                                <p className="text-sm font-medium text-gray-900 dark:text-white truncate">
                                                    {item.title}
                                                </p>
                                                {item.count && (
                                                    <p className="text-xs text-gray-400 dark:text-white/40">
                                                        {item.count} {item.type === 'flashcard' ? 'cards' : 'questions'}
                                                    </p>
                                                )}
                                            </div>
                                            <ChevronRight className={`w-4 h-4 text-gray-400 dark:text-white/30 transition-transform ${selectedItem?.id === item.id ? 'rotate-90' : ''
                                                }`} />
                                        </button>
                                    ))
                                )}
                            </div>
                        </div>

                        {/* Main Content Area */}
                        <div className="flex-1 flex flex-col min-w-0">
                            {/* Content Header */}
                            <div className="flex items-center justify-between px-6 py-4 border-b border-gray-200 dark:border-white/10 bg-white dark:bg-transparent">
                                <div>
                                    {selectedItem ? (
                                        <div className="flex items-center gap-3">
                                            <div className={`w-8 h-8 rounded-lg ${getTypeColor(selectedItem.type)} flex items-center justify-center text-white shadow-md`}>
                                                {getIcon(selectedItem.type)}
                                            </div>
                                            <div>
                                                <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
                                                    {selectedItem.title}
                                                </h3>
                                                <p className="text-xs text-gray-500 dark:text-white/50">
                                                    {getTypeLabel(selectedItem.type)}
                                                    {selectedItem.count && ` • ${selectedItem.count} ${selectedItem.type === 'flashcard' ? 'cards' : 'questions'}`}
                                                </p>
                                            </div>
                                        </div>
                                    ) : (
                                        <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
                                            Select an item
                                        </h3>
                                    )}
                                </div>
                                <button
                                    onClick={onClose}
                                    className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-white/10 text-gray-500 dark:text-white/50 transition-colors"
                                >
                                    <X className="w-5 h-5" />
                                </button>
                            </div>

                            {/* Content Body */}
                            <div className="flex-1 overflow-y-auto p-6 aesthetic-scrollbar">
                                {selectedItem ? (
                                    <AnimatePresence mode="wait">
                                        <motion.div
                                            key={selectedItem.id}
                                            initial={{ opacity: 0, y: 10 }}
                                            animate={{ opacity: 1, y: 0 }}
                                            exit={{ opacity: 0, y: -10 }}
                                            transition={{ duration: 0.2 }}
                                        >
                                            {renderSelectedContent()}
                                        </motion.div>
                                    </AnimatePresence>
                                ) : (
                                    <div className="flex flex-col items-center justify-center h-full text-center">
                                        <div className="w-20 h-20 rounded-2xl bg-gray-100 dark:bg-white/5 flex items-center justify-center mb-4">
                                            <Library className="w-10 h-10 text-gray-300 dark:text-white/20" />
                                        </div>
                                        <h4 className="text-lg font-medium text-gray-700 dark:text-white/70 mb-2">
                                            Select a study item
                                        </h4>
                                        <p className="text-sm text-gray-500 dark:text-white/40 max-w-sm">
                                            Choose an item from the sidebar to view and interact with your study materials
                                        </p>
                                    </div>
                                )}
                            </div>
                        </div>
                    </motion.div>
                </>
            )}
        </AnimatePresence>
    );
}
