import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Plus,
  Trash2,
  Edit3,
  Video,
  Layout,
  GraduationCap,
  LineChart,
  BookOpen,
  FileText,
  ChevronDown,
  ChevronRight,
  X,
  Clock,
  Download,
  ArrowLeft
} from 'lucide-react';
import { useChatStore } from '../store/chat-store';
import { cn } from '../utils/cn';
import { PracticeExamDisplay } from './PracticeExamDisplay';
import { MathMarkdown } from './MathMarkdown';
import { VideoPlayer } from './VideoPlayer';
import { FlipCard } from './FlipCard';
import GraphBackground from './GraphBackground';

// Item type configuration
const ITEM_TYPE_CONFIG = {
  video: {
    label: 'Videos',
    icon: Video,
    bgColor: 'bg-purple-500/10',
    textColor: 'text-purple-600 dark:text-purple-400',
    borderColor: 'border-purple-500/20'
  },
  flashcard: {
    label: 'Flashcards',
    icon: Layout,
    bgColor: 'bg-emerald-500/10',
    textColor: 'text-emerald-600 dark:text-emerald-400',
    borderColor: 'border-emerald-500/20'
  },
  exam: {
    label: 'Practice Exams',
    icon: GraduationCap,
    bgColor: 'bg-blue-500/10',
    textColor: 'text-blue-600 dark:text-blue-400',
    borderColor: 'border-blue-500/20'
  },
  graph: {
    label: 'Graphs',
    icon: LineChart,
    bgColor: 'bg-orange-500/10',
    textColor: 'text-orange-600 dark:text-orange-400',
    borderColor: 'border-orange-500/20'
  },
  material: {
    label: 'Materials',
    icon: BookOpen,
    bgColor: 'bg-gray-500/10',
    textColor: 'text-gray-600 dark:text-gray-400',
    borderColor: 'border-gray-500/20'
  },
  assignment: {
    label: 'Assignments',
    icon: FileText,
    bgColor: 'bg-red-500/10',
    textColor: 'text-red-600 dark:text-red-400',
    borderColor: 'border-red-500/20'
  }
};

export default function ClassroomPage() {
  const navigate = useNavigate();
  const userId = useChatStore((state) => state.userId);
  const [classrooms, setClassrooms] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [itemsByClassroom, setItemsByClassroom] = useState<{ [key: string]: any[] }>({});
  const [selectedItem, setSelectedItem] = useState<any>(null);
  const [showItemModal, setShowItemModal] = useState(false);
  const [expandedClassrooms, setExpandedClassrooms] = useState<Record<string, boolean>>({});
  const [expandedSections, setExpandedSections] = useState<Record<string, Record<string, boolean>>>({});
  
  // Flashcard state
  const [flashIndexById, setFlashIndexById] = useState<Record<string, number>>({});
  const [flashShowById, setFlashShowById] = useState<Record<string, boolean>>({});

  const fetchClassrooms = async () => {
    if (!userId) return;
    setLoading(true);
    try {
      const res = await fetch('/api/classrooms', {
        headers: userId ? { 'X-User-ID': userId } : {}
      });
      const data = await res.json();
      if (data.success && Array.isArray(data.classrooms)) {
        setClassrooms(data.classrooms);
        // Initialize expanded state
        const expanded: Record<string, boolean> = {};
        data.classrooms.forEach((c: any) => {
          expanded[c.id] = true;
        });
        setExpandedClassrooms(expanded);
        // Fetch items for each classroom
        for (const classroom of data.classrooms) {
          fetchClassroomItems(classroom);
        }
      } else {
        setClassrooms([]);
      }
    } catch (err) {
      setClassrooms([]);
    } finally {
      setLoading(false);
    }
  };

  const fetchClassroomItems = async (classroom: any) => {
    if (!userId) return;
    try {
      const res = await fetch(`/api/classrooms/${encodeURIComponent(classroom.title)}/items`, {
        headers: userId ? { 'X-User-ID': userId } : {}
      });
      const data = await res.json();
      if (data.success && Array.isArray(data.items)) {
        setItemsByClassroom((prev) => ({ ...prev, [classroom.id]: data.items }));
        // Initialize section expansion state
        setExpandedSections((prev) => ({
          ...prev,
          [classroom.id]: {
            video: true,
            flashcard: true,
            exam: true,
            graph: true,
            material: true,
            assignment: true
          }
        }));
      }
    } catch (err) {
      // ignore
    }
  };

  useEffect(() => {
    if (userId) {
      fetchClassrooms();
    }
  }, [userId]);

  const addClassroom = async (title: string) => {
    if (!userId) return;
    setLoading(true);
    try {
      const res = await fetch('/api/classrooms', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(userId && { 'X-User-ID': userId })
        },
        body: JSON.stringify({ title })
      });
      const data = await res.json();
      if (data.success && data.classroom) {
        setClassrooms((prev) => [...prev, data.classroom]);
        setExpandedClassrooms((prev) => ({ ...prev, [data.classroom.id]: true }));
        fetchClassroomItems(data.classroom);
      }
    } finally {
      setLoading(false);
    }
  };

  const deleteClassroom = async (id: string) => {
    if (!userId) return;
    setLoading(true);
    try {
      const res = await fetch(`/api/classrooms/${id}`, {
        method: 'DELETE',
        headers: userId ? { 'X-User-ID': userId } : {}
      });
      const data = await res.json();
      if (data.success) {
        setClassrooms((prev) => prev.filter((c) => c.id !== id));
        setItemsByClassroom((prev) => {
          const copy = { ...prev };
          delete copy[id];
          return copy;
        });
      } else {
        const errorMsg = typeof data.error === 'string' ? data.error : JSON.stringify(data.error);
        alert(errorMsg || 'Failed to delete classroom.');
        await fetchClassrooms();
      }
    } catch (err) {
      alert('Failed to delete classroom. Please try again.');
      await fetchClassrooms();
    } finally {
      setLoading(false);
    }
  };

  const editClassroom = async (id: string, currentTitle: string) => {
    const newTitle = prompt('Edit classroom title:', currentTitle);
    if (!newTitle || newTitle === currentTitle) return;
    setLoading(true);
    try {
      const res = await fetch(`/api/classrooms/${id}`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
          'X-User-ID': userId || ''
        },
        body: JSON.stringify({ title: newTitle })
      });
      const data = await res.json();
      if (data.success) {
        setClassrooms((prev) => prev.map((c) => (c.id === id ? { ...c, title: newTitle } : c)));
      }
    } finally {
      setLoading(false);
    }
  };

  const handleAddClassroom = async () => {
    const title = prompt('Enter classroom title:');
    if (title) {
      await addClassroom(title);
    }
  };

  const handleDeleteClassroom = async (id: string) => {
    if (window.confirm('Are you sure you want to delete this classroom?')) {
      await deleteClassroom(id);
    }
  };

  const handleOpenItem = async (classroomId: string, itemId: string) => {
    if (!userId) return;
    try {
      const res = await fetch(`/api/classrooms/${classroomId}/items/${itemId}`, {
        headers: userId ? { 'X-User-ID': userId } : {}
      });
      const data = await res.json();
      if (data.success && data.item) {
        setSelectedItem({ ...data.item, classroomId });
        setShowItemModal(true);
      }
    } catch (err) {
      // ignore
    }
  };

  const toggleClassroom = (id: string) => {
    setExpandedClassrooms((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const toggleSection = (classroomId: string, type: string) => {
    setExpandedSections((prev) => ({
      ...prev,
      [classroomId]: {
        ...prev[classroomId],
        [type]: !prev[classroomId]?.[type]
      }
    }));
  };

  // Group items by type
  const groupItemsByType = (items: any[]) => {
    return items.reduce((acc, item) => {
      const type = item.type || 'material';
      if (!acc[type]) acc[type] = [];
      acc[type].push(item);
      return acc;
    }, {} as Record<string, any[]>);
  };

  // Flashcard helpers
  const getFlashIndex = (id: string, total: number) => Math.min(Math.max(flashIndexById[id] ?? 0, 0), Math.max(total - 1, 0));
  const setFlashIndex = (id: string, val: number) => setFlashIndexById(prev => ({ ...prev, [id]: val }));
  const getFlashShow = (id: string) => !!flashShowById[id];
  const setFlashShow = (id: string, val: boolean) => setFlashShowById(prev => ({ ...prev, [id]: val }));

  const safeClassrooms = Array.isArray(classrooms) ? classrooms : [];

  return (
    <GraphBackground className="min-h-screen font-sans text-gray-900 dark:text-white bg-white dark:bg-[#050505]">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header */}
        <div className="flex items-center justify-between mb-8">
          <div className="flex items-center gap-4">
            <button
              onClick={() => navigate('/chat')}
              className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-white/10 text-gray-500 dark:text-white/50 transition-colors"
            >
              <ArrowLeft className="w-5 h-5" />
            </button>
            <div>
              <h1 className="text-2xl font-semibold text-gray-900 dark:text-white">
                My Classrooms
              </h1>
              <p className="text-sm text-gray-500 dark:text-white/50 mt-1">
                Organize your study materials by subject
              </p>
            </div>
          </div>
          <button
            onClick={handleAddClassroom}
            className="flex items-center gap-2 px-4 py-2.5 bg-gray-900 dark:bg-white text-white dark:text-black rounded-xl text-sm font-medium hover:opacity-90 transition-opacity shadow-lg"
          >
            <Plus className="w-4 h-4" />
            New Classroom
          </button>
        </div>

        {/* Loading State */}
        {loading && (
          <div className="text-center py-12 text-gray-500 dark:text-white/50">
            Loading classrooms...
          </div>
        )}

        {/* Classrooms Grid */}
        <div className="space-y-6">
          {safeClassrooms.map((classroom) => {
            const items = itemsByClassroom[classroom.id] || [];
            const groupedItems = groupItemsByType(items);
            const isExpanded = expandedClassrooms[classroom.id];

            return (
              <motion.div
                key={classroom.id}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                className="bg-white/60 dark:bg-[#0A0A0A]/60 border border-gray-200 dark:border-white/5 rounded-2xl overflow-hidden backdrop-blur-md shadow-sm"
              >
                {/* Classroom Header */}
                <div
                  className="flex items-center justify-between p-5 cursor-pointer hover:bg-gray-50 dark:hover:bg-white/[0.02] transition-colors"
                  onClick={() => toggleClassroom(classroom.id)}
                >
                  <div className="flex items-center gap-4">
                    <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-gray-200 to-gray-100 dark:from-white/10 dark:to-white/5 flex items-center justify-center">
                      <GraduationCap className="w-5 h-5 text-gray-700 dark:text-white/80" />
                    </div>
                    <div>
                      <h2 className="text-lg font-medium text-gray-900 dark:text-white">
                        {classroom.title}
                      </h2>
                      <p className="text-sm text-gray-500 dark:text-white/50">
                        {items.length} {items.length === 1 ? 'item' : 'items'}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={(e) => { e.stopPropagation(); editClassroom(classroom.id, classroom.title); }}
                      className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-white/10 text-gray-500 dark:text-white/50 transition-colors"
                    >
                      <Edit3 className="w-4 h-4" />
                    </button>
                    <button
                      onClick={(e) => { e.stopPropagation(); handleDeleteClassroom(classroom.id); }}
                      className="p-2 rounded-lg hover:bg-red-100 dark:hover:bg-red-500/10 text-gray-500 dark:text-white/50 hover:text-red-600 dark:hover:text-red-400 transition-colors"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                    <ChevronDown className={cn(
                      "w-5 h-5 text-gray-400 dark:text-white/40 transition-transform duration-200",
                      isExpanded && "rotate-180"
                    )} />
                  </div>
                </div>

                {/* Classroom Content */}
                <AnimatePresence>
                  {isExpanded && (
                    <motion.div
                      initial={{ opacity: 0, height: 0 }}
                      animate={{ opacity: 1, height: 'auto' }}
                      exit={{ opacity: 0, height: 0 }}
                      transition={{ duration: 0.2 }}
                      className="border-t border-gray-200 dark:border-white/5"
                    >
                      {items.length === 0 ? (
                        <div className="p-8 text-center text-gray-500 dark:text-white/50">
                          No items in this classroom yet.
                        </div>
                      ) : (
                        <div className="p-5 space-y-4">
                          {Object.entries(groupedItems).map(([type, typeItems]) => {
                            const config = ITEM_TYPE_CONFIG[type as keyof typeof ITEM_TYPE_CONFIG] || ITEM_TYPE_CONFIG.material;
                            const Icon = config.icon;
                            const isSectionExpanded = expandedSections[classroom.id]?.[type] ?? true;

                            return (
                              <div key={type}>
                                {/* Section Header */}
                                <button
                                  onClick={() => toggleSection(classroom.id, type)}
                                  className="w-full flex items-center justify-between p-3 rounded-xl bg-gray-50/80 dark:bg-white/[0.02] border border-gray-200 dark:border-white/5 hover:bg-gray-100 dark:hover:bg-white/[0.04] transition-colors mb-3"
                                >
                                  <div className="flex items-center gap-3">
                                    <div className={cn("p-2 rounded-lg", config.bgColor, config.textColor)}>
                                      <Icon className="w-4 h-4" />
                                    </div>
                                    <div className="text-left">
                                      <h3 className="text-sm font-medium text-gray-900 dark:text-white">
                                        {config.label}
                                      </h3>
                                      <p className="text-xs text-gray-500 dark:text-white/50">
                                        {typeItems.length} {typeItems.length === 1 ? 'item' : 'items'}
                                      </p>
                                    </div>
                                  </div>
                                  <ChevronDown className={cn(
                                    "w-4 h-4 text-gray-400 dark:text-white/40 transition-transform duration-200",
                                    isSectionExpanded && "rotate-180"
                                  )} />
                                </button>

                                {/* Section Items */}
                                <AnimatePresence>
                                  {isSectionExpanded && (
                                    <motion.div
                                      initial={{ opacity: 0, height: 0 }}
                                      animate={{ opacity: 1, height: 'auto' }}
                                      exit={{ opacity: 0, height: 0 }}
                                      className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3 overflow-hidden"
                                    >
                                      {typeItems.map((item: any, idx: number) => (
                                        <motion.div
                                          key={item.id}
                                          initial={{ opacity: 0, y: 10 }}
                                          animate={{ opacity: 1, y: 0 }}
                                          transition={{ delay: idx * 0.03 }}
                                          onClick={() => handleOpenItem(classroom.id, item.id)}
                                          className="group p-4 rounded-xl bg-white dark:bg-[#0A0A0A] border border-gray-200 dark:border-white/5 hover:border-gray-300 dark:hover:border-white/10 cursor-pointer transition-all duration-200 hover:shadow-md"
                                        >
                                          <div className="flex items-start gap-3">
                                            <div className={cn("p-2 rounded-lg border flex-shrink-0", config.bgColor, config.borderColor, config.textColor)}>
                                              <Icon className="w-3.5 h-3.5" />
                                            </div>
                                            <div className="flex-1 min-w-0">
                                              <h4 className="text-sm font-medium text-gray-900 dark:text-white truncate">
                                                {item.title || `Untitled ${config.label.slice(0, -1)}`}
                                              </h4>
                                              {item.summary && (
                                                <p className="text-xs text-gray-500 dark:text-white/50 mt-0.5 line-clamp-2">
                                                  {item.summary}
                                                </p>
                                              )}
                                              <div className="flex items-center gap-1.5 mt-2 text-[10px] text-gray-400 dark:text-white/30">
                                                <Clock className="w-3 h-3" />
                                                <span>{new Date(item.created_at || Date.now()).toLocaleDateString()}</span>
                                              </div>
                                            </div>
                                          </div>
                                        </motion.div>
                                      ))}
                                    </motion.div>
                                  )}
                                </AnimatePresence>
                              </div>
                            );
                          })}
                        </div>
                      )}
                    </motion.div>
                  )}
                </AnimatePresence>
              </motion.div>
            );
          })}

          {/* Add New Classroom Card */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            onClick={handleAddClassroom}
            className="border-2 border-dashed border-gray-300 dark:border-white/10 rounded-2xl p-8 flex flex-col items-center justify-center cursor-pointer hover:border-gray-400 dark:hover:border-white/20 hover:bg-gray-50 dark:hover:bg-white/[0.02] transition-all duration-200"
          >
            <div className="w-12 h-12 rounded-xl bg-gray-100 dark:bg-white/5 flex items-center justify-center mb-3">
              <Plus className="w-6 h-6 text-gray-500 dark:text-white/50" />
            </div>
            <h3 className="text-sm font-medium text-gray-700 dark:text-white/70">
              Add New Classroom
            </h3>
            <p className="text-xs text-gray-500 dark:text-white/40 mt-1">
              Create a new subject to organize your materials
            </p>
          </motion.div>
        </div>
      </div>

      {/* Item Detail Modal */}
      <AnimatePresence>
        {showItemModal && selectedItem && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4"
            onClick={(e) => e.target === e.currentTarget && setShowItemModal(false)}
          >
            <motion.div
              initial={{ opacity: 0, scale: 0.95, y: 20 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.95, y: 20 }}
              className="w-full max-w-3xl max-h-[85vh] flex flex-col bg-white dark:bg-[#111] border border-gray-200 dark:border-white/10 rounded-2xl shadow-2xl overflow-hidden"
            >
              {/* Modal Header */}
              <div className="p-5 border-b border-gray-200 dark:border-white/10 flex items-center justify-between shrink-0">
                <div className="flex items-center gap-3">
                  {(() => {
                    const config = ITEM_TYPE_CONFIG[selectedItem.type as keyof typeof ITEM_TYPE_CONFIG] || ITEM_TYPE_CONFIG.material;
                    const Icon = config.icon;
                    return (
                      <div className={cn("p-2 rounded-lg", config.bgColor, config.textColor)}>
                        <Icon className="w-4 h-4" />
                      </div>
                    );
                  })()}
                  <div>
                    <h3 className="font-medium text-gray-900 dark:text-white">
                      {selectedItem.title || selectedItem.type}
                    </h3>
                    <p className="text-xs text-gray-500 dark:text-white/50 capitalize">
                      {selectedItem.type}
                    </p>
                  </div>
                </div>
                <button
                  onClick={() => setShowItemModal(false)}
                  className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-white/10 text-gray-500 dark:text-white/50 transition-colors"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>

              {/* Modal Content */}
              <div className="flex-1 overflow-y-auto p-6 aesthetic-scrollbar">
                {/* Video */}
                {selectedItem.type === 'video' && selectedItem.data?.video_url && (
                  <div className="rounded-xl overflow-hidden border border-gray-200 dark:border-white/10">
                    <VideoPlayer src={selectedItem.data.video_url} title={selectedItem.title} />
                  </div>
                )}

                {/* Flashcards */}
                {selectedItem.type === 'flashcard' && selectedItem.data?.flashcards && (
                  <div className="space-y-4">
                    <div className="w-full max-w-lg mx-auto">
                      <FlipCard
                        isFlipped={getFlashShow(selectedItem.id)}
                        onToggle={() => setFlashShow(selectedItem.id, !getFlashShow(selectedItem.id))}
                        front={
                          <div className="p-6 flex flex-col items-center justify-center min-h-[200px] text-center">
                            <span className="text-xs uppercase tracking-widest text-gray-400 dark:text-white/30 mb-3">Question</span>
                            <div className="text-lg font-medium text-gray-800 dark:text-white">
                              <MathMarkdown content={String(selectedItem.data.flashcards[getFlashIndex(selectedItem.id, selectedItem.data.flashcards.length)]?.front || '')} />
                            </div>
                          </div>
                        }
                        back={
                          <div className="p-6 flex flex-col items-center justify-center min-h-[200px] text-center">
                            <span className="text-xs uppercase tracking-widest text-gray-400 dark:text-white/30 mb-3">Answer</span>
                            <div className="text-lg font-medium text-gray-800 dark:text-white">
                              <MathMarkdown content={String(selectedItem.data.flashcards[getFlashIndex(selectedItem.id, selectedItem.data.flashcards.length)]?.back || '')} />
                            </div>
                          </div>
                        }
                      />
                      <div className="flex items-center justify-center gap-4 mt-4">
                        <button
                          onClick={() => { setFlashIndex(selectedItem.id, getFlashIndex(selectedItem.id, selectedItem.data.flashcards.length) - 1); setFlashShow(selectedItem.id, false); }}
                          disabled={getFlashIndex(selectedItem.id, selectedItem.data.flashcards.length) === 0}
                          className="p-2 rounded-full bg-white dark:bg-white/10 border border-gray-200 dark:border-white/10 disabled:opacity-30 hover:bg-gray-50 dark:hover:bg-white/20 transition-colors"
                        >
                          <ChevronRight className="w-4 h-4 rotate-180" />
                        </button>
                        <span className="text-sm font-mono text-gray-500 dark:text-white/50">
                          {getFlashIndex(selectedItem.id, selectedItem.data.flashcards.length) + 1} / {selectedItem.data.flashcards.length}
                        </span>
                        <button
                          onClick={() => { setFlashIndex(selectedItem.id, getFlashIndex(selectedItem.id, selectedItem.data.flashcards.length) + 1); setFlashShow(selectedItem.id, false); }}
                          disabled={getFlashIndex(selectedItem.id, selectedItem.data.flashcards.length) === selectedItem.data.flashcards.length - 1}
                          className="p-2 rounded-full bg-white dark:bg-white/10 border border-gray-200 dark:border-white/10 disabled:opacity-30 hover:bg-gray-50 dark:hover:bg-white/20 transition-colors"
                        >
                          <ChevronRight className="w-4 h-4" />
                        </button>
                      </div>
                    </div>
                  </div>
                )}

                {/* Exam */}
                {selectedItem.type === 'exam' && selectedItem.data?.questions && (
                  <div className="bg-gray-50/50 dark:bg-white/5 rounded-xl border border-gray-200 dark:border-white/5 overflow-hidden">
                    <PracticeExamDisplay
                      message={{
                        practice_exam: {
                          exam_title: selectedItem.title,
                          questions: selectedItem.data.questions,
                          passing_score_percentage: 70
                        }
                      } as any}
                    />
                  </div>
                )}
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </GraphBackground>
  );
}
