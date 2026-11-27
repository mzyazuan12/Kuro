import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Plus,
  Search,
  Users,
  FileText,
  Video,
  Download,
  GraduationCap,
  Layout,
  Clock,
  ChevronRight,
  ChevronDown,
  X,
  MessageSquare,
  LineChart,
  Trash2,
  ExternalLink
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { cn } from '../utils/cn';
import { useUser } from '@supabase/auth-helpers-react';
import { MathMarkdown } from './MathMarkdown';
import { VideoPlayer } from './VideoPlayer';
import { FlipCard } from './FlipCard';
import { MiniChatPanel } from './MiniChatPanel';
import { useChatStore } from '../store/chat-store';
import { useUIStore } from '../store/ui-store';
import GraphBackground from './GraphBackground';
import { Award } from 'lucide-react';

interface ClassroomItem {
  id: string;
  title: string;
  type: string;
  description: string;
  dueDate?: string;
  createdAt: string;
  status: 'active' | 'completed' | 'overdue';
  video_url?: string;
  questions?: any[];
  flashcards?: any[];
  graph_state?: any;
}

interface Classroom {
  id: string;
  name: string;
  description: string;
  studentCount: number;
  items: ClassroomItem[];
}

const ALLOWED_TYPES = ['video', 'flashcard', 'exam', 'graph'] as const;
type AllowedItemType = typeof ALLOWED_TYPES[number];

const normalizeType = (type: string): AllowedItemType => {
  const t = (type || '').toLowerCase() as AllowedItemType;
  return ALLOWED_TYPES.includes(t) ? t : 'flashcard';
};

// Item type configuration for organized display (monochrome)
const ITEM_TYPE_CONFIG: Record<AllowedItemType, {
  label: string;
  icon: typeof Video;
  bgColor: string;
  textColor: string;
  borderColor: string;
}> = {
  video: {
    label: 'Videos',
    icon: Video,
    bgColor: 'bg-gray-100 dark:bg-white/10',
    textColor: 'text-gray-900 dark:text-white',
    borderColor: 'border-gray-300 dark:border-white/15'
  },
  flashcard: {
    label: 'Flashcards',
    icon: Layout,
    bgColor: 'bg-gray-100 dark:bg-white/10',
    textColor: 'text-gray-900 dark:text-white',
    borderColor: 'border-gray-300 dark:border-white/15'
  },
  exam: {
    label: 'Practice Exams',
    icon: GraduationCap,
    bgColor: 'bg-gray-100 dark:bg-white/10',
    textColor: 'text-gray-900 dark:text-white',
    borderColor: 'border-gray-300 dark:border-white/15'
  },
  graph: {
    label: 'Graphs',
    icon: LineChart,
    bgColor: 'bg-gray-100 dark:bg-white/10',
    textColor: 'text-gray-900 dark:text-white',
    borderColor: 'border-gray-300 dark:border-white/15'
  }
};

export function Classroom() {
  const navigate = useNavigate();
  const user = useUser();
  const [classrooms, setClassrooms] = useState<Classroom[]>([]);
  const [selectedClassroom, setSelectedClassroom] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [filterType, setFilterType] = useState<'all' | AllowedItemType>('all');
  const [isLoading, setIsLoading] = useState(true);

  // Expanded sections state
  const [expandedSections, setExpandedSections] = useState<Record<AllowedItemType, boolean>>(
    ALLOWED_TYPES.reduce((acc, type) => ({ ...acc, [type]: true }), {} as Record<AllowedItemType, boolean>)
  );

  // Modals & Forms
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newClassroomTitle, setNewClassroomTitle] = useState('');
  const [newClassroomDescription, setNewClassroomDescription] = useState('');

  const [showAddModal, setShowAddModal] = useState(false);
  const [newItemTitle, setNewItemTitle] = useState('');
  const [newItemType, setNewItemType] = useState<AllowedItemType>('video');
  const [newItemDescription, setNewItemDescription] = useState('');
  const [newItemData, setNewItemData] = useState<any>({});
  const [newFlashcardFront, setNewFlashcardFront] = useState('');
  const [newFlashcardBack, setNewFlashcardBack] = useState('');

  const [showExamModal, setShowExamModal] = useState(false);
  const [examItem, setExamItem] = useState<ClassroomItem | null>(null);

  // Flashcard State
  const [flashIndexById, setFlashIndexById] = useState<Record<string, number>>({});
  const [flashShowAnswerById, setFlashShowAnswerById] = useState<Record<string, boolean>>({});

  // Chat Integration
  const [isMiniChatOpen, setIsMiniChatOpen] = useState(false);
  const { conversations, setActiveConversation, createNewConversation, renameConversation } = useChatStore();
  const [showChatDashboard, setShowChatDashboard] = useState(false);
  const { certificates, openCertificate } = useUIStore();

  // Load classrooms
  useEffect(() => {
    const loadClassrooms = async () => {
      if (!user?.id) return;
      try {
        setIsLoading(true);
        const response = await fetch('/api/classrooms', {
          headers: { 'X-User-ID': user.id }
        });
        if (response.ok) {
          const data = await response.json();
          setClassrooms(Array.isArray(data.classrooms) ? data.classrooms : []);
        }
      } catch (error) {
        console.error('Error loading classrooms:', error);
      } finally {
        setIsLoading(false);
      }
    };
    loadClassrooms();
  }, [user?.id]);

  // Create Classroom
  const createClassroom = async () => {
    if (!newClassroomTitle.trim() || !user?.id) return;
    try {
      const response = await fetch('/api/classrooms', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-User-ID': user.id },
        body: JSON.stringify({ title: newClassroomTitle.trim(), description: newClassroomDescription.trim() })
      });
      if (response.ok) {
        const data = await response.json();
        setClassrooms(prev => [...prev, data.classroom]);
        setNewClassroomTitle('');
        setNewClassroomDescription('');
        setShowCreateModal(false);
      }
    } catch (error) { console.error(error); }
  };

  // Add Item
  const addItemToClassroom = async (classroomId: string, itemData: any) => {
    if (!user?.id) return;
    try {
      const response = await fetch(`/api/classrooms/${classroomId}/items`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-User-ID': user.id },
        body: JSON.stringify(itemData)
      });
      if (response.ok) {
        const loadResponse = await fetch('/api/classrooms', { headers: { 'X-User-ID': user.id } });
        if (loadResponse.ok) {
          const data = await loadResponse.json();
          setClassrooms(Array.isArray(data.classrooms) ? data.classrooms : []);
        }
      }
    } catch (error) { console.error(error); }
  };

  // Delete Item
  const deleteItem = async (classroomId: string, itemId: string) => {
    if (!user?.id) return;
    if (!window.confirm('Are you sure you want to delete this item?')) return;
    
    try {
      const response = await fetch(`/api/classrooms/${classroomId}/items/${itemId}`, {
        method: 'DELETE',
        headers: { 'X-User-ID': user.id }
      });
      if (response.ok) {
        // Reload classrooms
        const loadResponse = await fetch('/api/classrooms', { headers: { 'X-User-ID': user.id } });
        if (loadResponse.ok) {
          const data = await loadResponse.json();
          setClassrooms(Array.isArray(data.classrooms) ? data.classrooms : []);
        }
      }
    } catch (error) {
      console.error('Error deleting item:', error);
    }
  };

  // Helpers
  const getTypeIcon = (type: string) => {
    const config = ITEM_TYPE_CONFIG[normalizeType(type)];
    const Icon = config.icon;
    return <Icon className="w-3.5 h-3.5" />;
  };

  // Flashcard Logic
  const getFlashIndex = (id: string, total: number) => Math.min(Math.max(flashIndexById[id] ?? 0, 0), Math.max(total - 1, 0));
  const setFlashIndex = (id: string, val: number) => setFlashIndexById(prev => ({ ...prev, [id]: val }));
  const getFlashShow = (id: string) => !!flashShowAnswerById[id];
  const setFlashShow = (id: string, val: boolean) => setFlashShowAnswerById(prev => ({ ...prev, [id]: val }));

  // Toggle section expansion
  const toggleSection = (type: AllowedItemType) => {
    setExpandedSections(prev => ({ ...prev, [type]: !prev[type] }));
  };

  // Filtering and grouping
  const selectedClassroomData = classrooms.find(c => c.id === selectedClassroom);
  const normalizedItems = (selectedClassroomData?.items || []).map(item => ({
    ...item,
    type: normalizeType(item.type)
  }));
  const safeFilterType = filterType === 'all' || ALLOWED_TYPES.includes(filterType) ? filterType : 'all';

  const filteredItems = normalizedItems
    .filter(item => {
      const matchesSearch = (item.title || '').toLowerCase().includes(searchTerm.toLowerCase());
      const matchesType = safeFilterType === 'all' || item.type === safeFilterType;
      return matchesSearch && matchesType;
    })
    .sort((a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime());

  // Group items by type
  const groupedItems = filteredItems.reduce((acc, item) => {
    const type = normalizeType(item.type);
    if (!acc[type]) acc[type] = [];
    acc[type].push(item);
    return acc;
  }, {} as Record<AllowedItemType, ClassroomItem[]>);

  // Download Logic
  const handleDownloadItem = async (item: ClassroomItem) => {
    try {
      if (item.type === 'video' && item.video_url) {
        const safeBase = (item.title || 'video').replace(/[^a-z0-9\-\_]+/gi, '_');
        const link = document.createElement('a');
        link.href = item.video_url;
        link.download = `${safeBase}.mp4`;
        document.body.appendChild(link);
        link.click();
        link.remove();
        return;
      }
      const payload: any = { ...item };
      const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `${(item.title || 'item').replace(/\s+/g, '_')}.json`;
      document.body.appendChild(a);
      a.click();
      a.remove();
    } catch { }
  };

  // Render item card
  const renderItemCard = (item: ClassroomItem, index: number) => {
    const config = ITEM_TYPE_CONFIG[normalizeType(item.type)];
    
    return (
      <motion.div
        key={item.id}
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: index * 0.03 }}
        className="group relative p-4 rounded-xl bg-white/60 dark:bg-[#0A0A0A]/60 border border-gray-200 dark:border-white/5 hover:border-gray-300 dark:hover:border-white/10 hover:bg-white/80 dark:hover:bg-[#0A0A0A]/80 transition-all duration-300 backdrop-blur-md shadow-sm hover:shadow-md"
      >
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-start gap-3 flex-1 min-w-0">
            <div className={cn("p-2 rounded-lg border", config.bgColor, config.borderColor, config.textColor)}>
              {getTypeIcon(item.type)}
            </div>
            <div className="flex-1 min-w-0">
              <h3 className="text-sm font-medium text-gray-900 dark:text-white/90 truncate">
                {item.title || `Untitled ${config.label.slice(0, -1)}`}
              </h3>
              {item.description && (
                <p className="text-xs text-gray-500 dark:text-white/50 mt-0.5 line-clamp-1">
                  {item.description}
                </p>
              )}
              <div className="flex items-center gap-2 mt-1.5 text-[10px] text-gray-400 dark:text-white/30">
                <Clock className="w-3 h-3" />
                <span>{new Date(item.createdAt).toLocaleDateString()}</span>
              </div>
            </div>
          </div>
          
          <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
            <button
              onClick={() => handleDownloadItem(item)}
              className="p-1.5 rounded-lg hover:bg-gray-100 dark:hover:bg-white/10 text-gray-500 dark:text-white/50 transition-colors"
              title="Download"
            >
              <Download className="w-3.5 h-3.5" />
            </button>
            <button
              onClick={() => deleteItem(selectedClassroom!, item.id)}
              className="p-1.5 rounded-lg hover:bg-gray-100 dark:hover:bg-white/10 text-gray-500 dark:text-white/50 transition-colors"
              title="Delete"
            >
              <Trash2 className="w-3.5 h-3.5" />
            </button>
            {item.type === 'exam' && (
              <button
                onClick={() => { setExamItem(item); setShowExamModal(true); }}
                className="p-1.5 rounded-lg hover:bg-gray-100 dark:hover:bg-white/10 text-gray-500 dark:text-white/50 transition-colors"
                title="View Exam"
              >
                <ExternalLink className="w-3.5 h-3.5" />
              </button>
            )}
          </div>
        </div>

        {/* Content Preview */}
        {item.type === 'video' && item.video_url && (
          <div className="mt-3 rounded-lg overflow-hidden border border-gray-200 dark:border-white/10">
            <VideoPlayer src={item.video_url} title={item.title} />
          </div>
        )}

        {item.type === 'flashcard' && Array.isArray(item.flashcards) && item.flashcards.length > 0 && (
          <div className="mt-3">
            <div className="w-full max-w-md mx-auto">
              <FlipCard
                isFlipped={getFlashShow(item.id)}
                onToggle={() => setFlashShow(item.id, !getFlashShow(item.id))}
                front={
                  <div className="p-4 flex flex-col items-center justify-center min-h-[120px] text-center">
                    <span className="text-[10px] uppercase tracking-widest text-gray-400 dark:text-white/30 mb-2">Question</span>
                    <div className="text-sm font-medium text-gray-800 dark:text-white">
                      <MathMarkdown content={String(item.flashcards[getFlashIndex(item.id, item.flashcards.length)].front || '')} />
                    </div>
                  </div>
                }
                back={
                  <div className="p-4 flex flex-col items-center justify-center min-h-[120px] text-center">
                    <span className="text-[10px] uppercase tracking-widest text-gray-400 dark:text-white/30 mb-2">Answer</span>
                    <div className="text-sm font-medium text-gray-800 dark:text-white">
                      <MathMarkdown content={String(item.flashcards[getFlashIndex(item.id, item.flashcards.length)].back || '')} />
                    </div>
                  </div>
                }
              />
              <div className="flex items-center justify-center gap-3 mt-2">
                <button
                  onClick={() => { setFlashIndex(item.id, getFlashIndex(item.id, item.flashcards?.length || 0) - 1); setFlashShow(item.id, false); }}
                  disabled={getFlashIndex(item.id, item.flashcards?.length || 0) === 0}
                  className="p-1.5 rounded-full bg-white dark:bg-white/10 border border-gray-200 dark:border-white/10 disabled:opacity-30 hover:bg-gray-50 dark:hover:bg-white/20 transition-colors"
                >
                  <ChevronRight className="w-3 h-3 rotate-180" />
                </button>
                <span className="text-[10px] font-mono text-gray-500 dark:text-white/50">
                  {getFlashIndex(item.id, item.flashcards?.length || 0) + 1} / {item.flashcards.length}
                </span>
                <button
                  onClick={() => { setFlashIndex(item.id, getFlashIndex(item.id, item.flashcards?.length || 0) + 1); setFlashShow(item.id, false); }}
                  disabled={getFlashIndex(item.id, item.flashcards?.length || 0) === (item.flashcards?.length || 0) - 1}
                  className="p-1.5 rounded-full bg-white dark:bg-white/10 border border-gray-200 dark:border-white/10 disabled:opacity-30 hover:bg-gray-50 dark:hover:bg-white/20 transition-colors"
                >
                  <ChevronRight className="w-3 h-3" />
                </button>
              </div>
            </div>
          </div>
        )}

        {item.type === 'exam' && Array.isArray(item.questions) && item.questions.length > 0 && (
          <div className="mt-3 p-3 rounded-lg bg-gray-50 dark:bg-white/5 border border-gray-200 dark:border-white/5">
            <div className="text-xs text-gray-500 dark:text-white/50">
              {item.questions.length} questions
            </div>
            <button
              onClick={() => { setExamItem(item); setShowExamModal(true); }}
                  className="mt-2 text-xs text-gray-800 dark:text-white hover:underline"
            >
              Start Practice Exam →
            </button>
          </div>
        )}
      </motion.div>
    );
  };

  // Render item type section
  const renderItemSection = (type: string, items: ClassroomItem[]) => {
    const allowedType = normalizeType(type);
    const config = ITEM_TYPE_CONFIG[allowedType];
    const Icon = config.icon;
    const isExpanded = expandedSections[allowedType];

    return (
      <div key={type} className="mb-6">
        <button
          onClick={() => toggleSection(allowedType)}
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
                {items.length} {items.length === 1 ? 'item' : 'items'}
              </p>
            </div>
          </div>
          <ChevronDown className={cn(
            "w-4 h-4 text-gray-400 dark:text-white/40 transition-transform duration-200",
            isExpanded && "rotate-180"
          )} />
        </button>

        <AnimatePresence>
          {isExpanded && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              transition={{ duration: 0.2 }}
              className="grid grid-cols-1 md:grid-cols-2 gap-3 overflow-hidden"
            >
              {items.map((item, index) => renderItemCard(item, index))}
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    );
  };

  return (
    <GraphBackground className="h-screen w-full overflow-hidden font-sans text-gray-900 dark:text-white bg-white dark:bg-[#050505]">
      <div className="flex h-full w-full overflow-hidden">
        {/* Sidebar */}
        <div className="w-[280px] shrink-0 flex flex-col border-r border-gray-200 dark:border-white/5 bg-gray-50/80 dark:bg-black/40 backdrop-blur-xl transition-all duration-300">
          <div className="p-5 flex flex-col gap-4">
            <div className="flex items-center justify-between pl-1">
              <div className="flex items-center gap-3">
                <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-gray-200 to-gray-100 dark:from-white/10 dark:to-white/5 ring-1 ring-gray-300 dark:ring-white/10 flex items-center justify-center shadow-lg">
                  <GraduationCap className="w-4 h-4 text-gray-900 dark:text-white" />
                </div>
                <span className="font-medium text-lg tracking-tight text-gray-900 dark:text-white/90">
                  Classroom
                </span>
              </div>
            </div>

            <button
              onClick={() => setShowCreateModal(true)}
              className="group flex items-center gap-2 w-full px-3 py-2.5 text-sm font-medium bg-gray-100 dark:bg-white/5 hover:bg-gray-200 dark:hover:bg-white/10 text-gray-900 dark:text-white/90 rounded-xl transition-all duration-200 border border-gray-200 dark:border-white/5 hover:border-gray-300 dark:hover:border-white/10 shadow-sm"
            >
              <div className="p-0.5 rounded bg-gray-200 dark:bg-white/10 group-hover:scale-110 transition-transform duration-300">
                <Plus className="w-3.5 h-3.5" />
              </div>
              <span className="text-gray-700 dark:text-white/80 group-hover:text-gray-900 dark:group-hover:text-white">New Classroom</span>
            </button>
          </div>

          <div className="flex-1 overflow-y-auto px-3 pb-2 aesthetic-scrollbar">
            {isLoading ? (
              <div className="p-4 text-center text-xs text-gray-500 dark:text-white/30">Loading...</div>
            ) : (
              <>
                <div className="px-3 mb-2 text-[10px] font-bold text-gray-400 dark:text-white/20 uppercase tracking-widest">
                  Active Classes
                </div>
                <div className="space-y-0.5">
                  {classrooms.length === 0 ? (
                    <div className="p-4 text-center text-xs text-gray-500 dark:text-white/30 italic">No classrooms yet</div>
                  ) : (
                    classrooms.map((classroom) => (
                      <button
                        key={classroom.id}
                        onClick={() => setSelectedClassroom(classroom.id)}
                        className={cn(
                          "group relative flex flex-col items-start w-full px-3 py-3 rounded-xl cursor-pointer transition-all duration-200 border border-transparent",
                          selectedClassroom === classroom.id
                            ? "bg-gray-200 dark:bg-white/10 text-gray-900 dark:text-white border-gray-300 dark:border-white/5 shadow-inner"
                            : "text-gray-600 dark:text-white/40 hover:text-gray-900 dark:hover:text-white/80 hover:bg-gray-100 dark:hover:bg-white/[0.03]"
                        )}
                      >
                        <div className="flex justify-between items-center w-full mb-1">
                          <span className={cn("text-[13px] font-medium truncate flex-1", selectedClassroom === classroom.id ? "text-gray-900 dark:text-white" : "text-gray-700 dark:text-white/80")}>
                            {classroom.name}
                          </span>
                          {selectedClassroom === classroom.id && <ChevronRight className="w-3 h-3 text-gray-400 dark:text-white/30" />}
                        </div>
                        <div className="flex items-center gap-3 text-[10px] opacity-50">
                          <span className="flex items-center gap-1"><Users className="w-2.5 h-2.5" /> {classroom.studentCount}</span>
                          <span className="flex items-center gap-1"><FileText className="w-2.5 h-2.5" /> {classroom.items?.length ?? 0}</span>
                        </div>
                      </button>
                    ))
                  )}
                </div>

                {certificates.length > 0 && (
                  <div className="mt-8 pt-4 border-t border-gray-200 dark:border-white/5">
                    <div className="px-3 mb-2 text-[10px] font-bold text-gray-400 dark:text-white/20 uppercase tracking-widest">
                      Certificates
                    </div>
                    <div className="space-y-0.5">
                      {certificates.map((cert) => (
                        <button
                          key={cert.id}
                          onClick={() => openCertificate(cert)}
                          className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl transition-all duration-200 border border-transparent text-gray-600 dark:text-white/40 hover:text-gray-900 dark:hover:text-white/80 hover:bg-gray-100 dark:hover:bg-white/[0.03]"
                        >
                          <div className="p-1.5 rounded-lg bg-gray-200 dark:bg-white/10 text-gray-800 dark:text-white group-hover:scale-110 transition-transform">
                            <Award className="w-3.5 h-3.5" />
                          </div>
                          <div className="flex-1 text-left min-w-0">
                            <div className="text-[12px] font-medium truncate">{cert.courseName}</div>
                            <div className="text-[10px] opacity-50 truncate">{cert.date}</div>
                          </div>
                        </button>
                      ))}
                    </div>
                  </div>
                )}
              </>
            )}
          </div>

          <div className="p-4 border-t border-gray-200 dark:border-white/5">
            <button
              onClick={() => navigate('/chat')}
              className="flex items-center gap-3 w-full px-3 py-2 text-[13px] text-gray-600 dark:text-white/50 hover:text-gray-900 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-white/5 rounded-lg transition-all duration-200 group"
            >
              <MessageSquare className="w-4 h-4 opacity-60 group-hover:opacity-100 transition-opacity" />
              <span>Back to Chat</span>
            </button>
          </div>
        </div>

        {/* Main Content */}
        <div className="flex-1 flex flex-col min-w-0 bg-transparent relative h-full overflow-hidden">
          {selectedClassroomData ? (
            <div className="flex flex-col h-full">
              <div className="shrink-0 p-6 z-20 border-b border-gray-100 dark:border-white/5 bg-white/50 dark:bg-[#050505]/50 backdrop-blur-md">
                <div className="flex items-start justify-between mb-6">
                  <div>
                    <h1 className="text-2xl font-medium text-gray-900 dark:text-white tracking-tight">
                      <span>{selectedClassroomData.name}</span>
                    </h1>
                    <p className="text-sm text-gray-500 dark:text-white/50 mt-1 max-w-2xl">{selectedClassroomData.description || "No description provided."}</p>
                  </div>
                  <div className="flex gap-2">
                    <button onClick={() => setShowChatDashboard(!showChatDashboard)} className="px-3 py-2 bg-white/50 dark:bg-white/5 border border-gray-200 dark:border-white/10 text-gray-700 dark:text-white/70 rounded-lg text-xs font-medium hover:bg-white dark:hover:bg-white/10 transition-colors backdrop-blur-md">
                      {showChatDashboard ? 'Hide Chat' : 'Class Chat'}
                    </button>
                    <button onClick={() => setShowAddModal(true)} className="flex items-center gap-2 px-3 py-2 bg-gray-900 dark:bg-white text-white dark:text-black rounded-lg text-xs font-medium hover:opacity-90 transition-opacity shadow-lg">
                      <Plus className="w-3.5 h-3.5" />
                      Add Item
                    </button>
                  </div>
                </div>
                <div className="flex gap-3">
                  <div className="relative flex-1 group">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400 dark:text-white/30 group-focus-within:text-gray-900 dark:group-focus-within:text-white transition-colors" />
                    <input type="text" value={searchTerm} onChange={(e) => setSearchTerm(e.target.value)} placeholder="Search classroom materials..." className="w-full pl-9 pr-4 py-2 bg-gray-50/50 dark:bg-white/5 border border-gray-200 dark:border-white/10 rounded-xl text-sm text-gray-900 dark:text-white placeholder:text-gray-400 dark:placeholder:text-white/30 focus:outline-none focus:ring-1 focus:ring-gray-400/50 dark:focus:ring-white/50 transition-all" />
                  </div>
                  <select value={filterType} onChange={(e) => setFilterType(e.target.value as 'all' | AllowedItemType)} className="px-4 py-2 bg-gray-50/50 dark:bg-white/5 border border-gray-200 dark:border-white/10 rounded-xl text-sm text-gray-700 dark:text-white/80 focus:outline-none focus:ring-1 focus:ring-gray-400/50 dark:focus:ring-white/50 appearance-none min-w-[120px]">
                    <option value="all">All Items</option>
                    <option value="video">Videos</option>
                    <option value="flashcard">Flashcards</option>
                    <option value="exam">Exams</option>
                    <option value="graph">Graphs</option>
                  </select>
                </div>
              </div>

              <div className="flex-1 overflow-y-auto px-6 py-6 aesthetic-scrollbar relative">
                <AnimatePresence>
                  {showChatDashboard && (
                    <motion.div initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: 'auto' }} exit={{ opacity: 0, height: 0 }} className="mb-6 overflow-hidden">
                      <div className="p-4 rounded-2xl bg-gray-50/80 dark:bg-white/5 border border-gray-200 dark:border-white/10 backdrop-blur-md">
                        <div className="flex justify-between items-center mb-3">
                          <h3 className="text-sm font-medium text-gray-900 dark:text-white">Active Discussions</h3>
                          <button onClick={async () => {
                            await createNewConversation();
                            const id = useChatStore.getState().activeConversationId;
                            if (id) {
                              renameConversation(id, `Classroom: ${selectedClassroomData.name}`);
                              setActiveConversation(id);
                              setIsMiniChatOpen(true);
                              setShowChatDashboard(false);
                            }
                          }} className="text-xs text-gray-900 dark:text-white hover:underline">+ New Thread</button>
                        </div>
                        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-2">
                          {conversations.filter(c => (c.title || '').includes(selectedClassroomData.name)).length === 0 ? (
                            <div className="col-span-full text-center py-4 text-xs text-gray-500 dark:text-white/30">No active chats</div>
                          ) : (
                            conversations.filter(c => (c.title || '').includes(selectedClassroomData.name)).map(c => (
                              <button key={c.id} onClick={() => { setActiveConversation(c.id); setIsMiniChatOpen(true); }} className="text-left p-3 rounded-xl bg-white dark:bg-black/20 border border-gray-200 dark:border-white/5 hover:border-gray-900/30 dark:hover:border-white/30 transition-all">
                                <div className="text-xs font-medium text-gray-800 dark:text-white/90 truncate">{c.title}</div>
                                <div className="text-[10px] text-gray-500 dark:text-white/40 mt-1">{new Date(c.updatedAt).toLocaleDateString()}</div>
                              </button>
                            ))
                          )}
                        </div>
                      </div>
                    </motion.div>
                  )}
                </AnimatePresence>

                {filteredItems.length === 0 ? (
                  <div className="flex flex-col items-center justify-center h-64 text-center">
                    <div className="w-12 h-12 rounded-full bg-gray-100 dark:bg-white/5 flex items-center justify-center mb-3">
                      <Search className="w-5 h-5 text-gray-400 dark:text-white/20" />
                    </div>
                    <p className="text-sm text-gray-500 dark:text-white/40">No items found matching your criteria</p>
                  </div>
                ) : (
                  <div className="space-y-2">
                    {/* Render grouped items by type */}
                    {Object.entries(groupedItems).map(([type, items]) => 
                      renderItemSection(type, items)
                    )}
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="flex-1 flex flex-col items-center justify-center text-center p-6 px-4 md:px-8">
              <div className="max-w-3xl w-full mx-auto space-y-12">
                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.7 }}
                  className="space-y-6 text-center"
                >
                  <h1 className="text-4xl md:text-5xl font-medium tracking-tight">
                    <span>Welcome to your Study Room</span>
                  </h1>
                  <p className="text-gray-500 dark:text-white/40 text-sm max-w-lg mx-auto">
                    Select a classroom from the sidebar to manage assignments, view discussions, and access study materials.
                  </p>
                </motion.div>

                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                  {[
                    { label: 'Videos', icon: Video, desc: 'Watch educational videos' },
                    { label: 'Flashcards', icon: Layout, desc: 'Review your study cards' },
                    { label: 'Exams', icon: GraduationCap, desc: 'Practice with mock tests' },
                    { label: 'Graphs', icon: LineChart, desc: 'Interactive visualizations' },
                  ].map((mode, idx) => (
                    <motion.div
                      key={idx}
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: 0.1 * idx }}
                      className="group relative flex flex-col items-start p-4 rounded-xl border border-gray-200 dark:border-white/10 bg-gray-50/50 dark:bg-white/[0.02] hover:bg-gray-100 dark:hover:bg-white/[0.05] transition-all duration-300 hover:border-gray-300 dark:hover:border-white/15 hover:shadow-lg hover:-translate-y-0.5"
                    >
                      <div className="flex items-start justify-between w-full mb-3">
                        <div className="p-2 rounded-lg border bg-gray-100 dark:bg-white/10 text-gray-800 dark:text-white group-hover:scale-110 transition-transform">
                          <mode.icon className="w-4 h-4" />
                        </div>
                      </div>
                      <h3 className="text-sm font-medium text-gray-900 dark:text-white/90 mb-1 pl-0.5">
                        {mode.label}
                      </h3>
                      <p className="text-xs text-gray-600 dark:text-white/40 leading-relaxed pl-0.5 text-left">
                        {mode.desc}
                      </p>
                    </motion.div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Mini Chat */}
      {selectedClassroomData && (
        <MiniChatPanel
          classroomId={selectedClassroomData.id}
          classroomTitle={selectedClassroomData.name}
          open={isMiniChatOpen}
          onClose={() => setIsMiniChatOpen(false)}
        />
      )}

      {/* Shared Modal Backdrop */}
      {(showCreateModal || showAddModal || (showExamModal && examItem)) && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
          {showCreateModal && (
            <motion.div initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }} className="w-full max-w-md bg-white dark:bg-[#111] border border-gray-200 dark:border-white/10 rounded-2xl shadow-2xl overflow-hidden">
              <div className="p-5 border-b border-gray-200 dark:border-white/10 flex justify-between items-center">
                <h3 className="font-medium text-gray-900 dark:text-white">Create Classroom</h3>
                <button onClick={() => setShowCreateModal(false)} className="text-gray-500 hover:text-gray-900 dark:text-white/50 dark:hover:text-white"><X className="w-4 h-4" /></button>
              </div>
              <div className="p-5 space-y-4">
                <div>
                  <label className="block text-xs font-medium text-gray-700 dark:text-white/70 mb-1.5">Name</label>
                  <input autoFocus value={newClassroomTitle} onChange={e => setNewClassroomTitle(e.target.value)} className="w-full px-3 py-2 bg-gray-50 dark:bg-black/40 border border-gray-200 dark:border-white/10 rounded-lg text-sm dark:text-white focus:ring-1 focus:ring-gray-400/50 outline-none" placeholder="e.g. Advanced Physics" />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-700 dark:text-white/70 mb-1.5">Description</label>
                  <textarea value={newClassroomDescription} onChange={e => setNewClassroomDescription(e.target.value)} className="w-full px-3 py-2 bg-gray-50 dark:bg-black/40 border border-gray-200 dark:border-white/10 rounded-lg text-sm dark:text-white focus:ring-1 focus:ring-gray-400/50 outline-none resize-none h-24" placeholder="Optional description..." />
                </div>
                <div className="pt-2 flex gap-3">
                  <button onClick={() => setShowCreateModal(false)} className="flex-1 px-4 py-2 border border-gray-200 dark:border-white/10 rounded-lg text-sm text-gray-600 dark:text-white/70 hover:bg-gray-50 dark:hover:bg-white/5">Cancel</button>
                  <button onClick={createClassroom} disabled={!newClassroomTitle.trim()} className="flex-1 px-4 py-2 bg-gray-900 dark:bg-white text-white dark:text-black rounded-lg text-sm hover:opacity-90 disabled:opacity-50 transition-opacity">Create</button>
                </div>
              </div>
            </motion.div>
          )}

          {showAddModal && (
            <motion.div initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }} className="w-full max-w-lg bg-white dark:bg-[#111] border border-gray-200 dark:border-white/10 rounded-2xl shadow-2xl overflow-hidden">
              <div className="p-5 border-b border-gray-200 dark:border-white/10 flex justify-between items-center">
                <h3 className="font-medium text-gray-900 dark:text-white">Add Content</h3>
                <button onClick={() => setShowAddModal(false)} className="text-gray-500 hover:text-gray-900 dark:text-white/50 dark:hover:text-white"><X className="w-4 h-4" /></button>
              </div>
              <div className="p-5 space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-medium text-gray-700 dark:text-white/70 mb-1.5">Type</label>
                    <select value={newItemType} onChange={(e) => setNewItemType(e.target.value as AllowedItemType)} className="w-full px-3 py-2 bg-gray-50 dark:bg-black/40 border border-gray-200 dark:border-white/10 rounded-lg text-sm dark:text-white outline-none">
                      <option value="video">Video</option>
                      <option value="flashcard">Flashcard</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-gray-700 dark:text-white/70 mb-1.5">Title</label>
                    <input value={newItemTitle} onChange={e => setNewItemTitle(e.target.value)} className="w-full px-3 py-2 bg-gray-50 dark:bg-black/40 border border-gray-200 dark:border-white/10 rounded-lg text-sm dark:text-white outline-none" placeholder="Content title" />
                  </div>
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-700 dark:text-white/70 mb-1.5">Description</label>
                  <input value={newItemDescription} onChange={e => setNewItemDescription(e.target.value)} className="w-full px-3 py-2 bg-gray-50 dark:bg-black/40 border border-gray-200 dark:border-white/10 rounded-lg text-sm dark:text-white outline-none" placeholder="Brief description" />
                </div>
                {newItemType === 'video' && (
                  <div>
                    <label className="block text-xs font-medium text-gray-700 dark:text-white/70 mb-1.5">Video URL</label>
                    <input onChange={(e) => setNewItemData({ video_url: e.target.value })} className="w-full px-3 py-2 bg-gray-50 dark:bg-black/40 border border-gray-200 dark:border-white/10 rounded-lg text-sm dark:text-white outline-none" placeholder="https://..." />
                  </div>
                )}
                {newItemType === 'flashcard' && (
                  <div>
                    <label className="block text-xs font-medium text-gray-700 dark:text-white/70 mb-1.5">Flashcard (Front)</label>
                    <textarea value={newFlashcardFront} onChange={(e) => setNewFlashcardFront(e.target.value)} className="w-full px-3 py-2 bg-gray-50 dark:bg-black/40 border border-gray-200 dark:border-white/10 rounded-lg text-sm dark:text-white outline-none h-20 resize-none" placeholder="Question / prompt" />
                  </div>
                )}
                {newItemType === 'flashcard' && (
                  <div>
                    <label className="block text-xs font-medium text-gray-700 dark:text-white/70 mb-1.5">Flashcard (Back)</label>
                    <textarea value={newFlashcardBack} onChange={(e) => setNewFlashcardBack(e.target.value)} className="w-full px-3 py-2 bg-gray-50 dark:bg-black/40 border border-gray-200 dark:border-white/10 rounded-lg text-sm dark:text-white outline-none h-20 resize-none" placeholder="Answer" />
                  </div>
                )}
                <div className="pt-2 flex gap-3">
                  <button onClick={() => setShowAddModal(false)} className="flex-1 px-4 py-2 border border-gray-200 dark:border-white/10 rounded-lg text-sm text-gray-600 dark:text-white/70 hover:bg-gray-50 dark:hover:bg-white/5">Cancel</button>
                  <button onClick={async () => {
                    const payloadData = newItemType === 'flashcard'
                      ? { flashcards: [{ front: newFlashcardFront || 'Front', back: newFlashcardBack || 'Back' }] }
                      : newItemData;
                    await addItemToClassroom(selectedClassroomData!.id, { item_type: newItemType, title: newItemTitle || 'Item', description: newItemDescription, data: payloadData });
                    setShowAddModal(false);
                    setNewItemTitle(''); setNewItemDescription(''); setNewItemData({}); setNewFlashcardFront(''); setNewFlashcardBack('');
                  }} className="flex-1 px-4 py-2 bg-gray-900 dark:bg-white text-white dark:text-black rounded-lg text-sm hover:opacity-90 transition-opacity">Add Item</button>
                </div>
              </div>
            </motion.div>
          )}

          {showExamModal && examItem && (
            <motion.div initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }} className="w-full max-w-3xl max-h-[80vh] flex flex-col bg-white dark:bg-[#111] border border-gray-200 dark:border-white/10 rounded-2xl shadow-2xl overflow-hidden">
              <div className="p-5 border-b border-gray-200 dark:border-white/10 flex justify-between items-center shrink-0">
                <div>
                  <h3 className="font-medium text-gray-900 dark:text-white">{examItem.title}</h3>
                  <p className="text-xs text-gray-500 dark:text-white/50">Full Exam Preview</p>
                </div>
                <button onClick={() => setShowExamModal(false)} className="text-gray-500 hover:text-gray-900 dark:text-white/50 dark:hover:text-white"><X className="w-4 h-4" /></button>
              </div>
              <div className="flex-1 overflow-y-auto p-6 space-y-6">
                {Array.isArray(examItem.questions) && examItem.questions.map((q: any, i: number) => (
                  <div key={i} className="p-4 rounded-xl bg-gray-50 dark:bg-white/5 border border-gray-200 dark:border-white/5">
                    <div className="flex gap-3">
                      <span className="font-mono text-sm text-gray-400 dark:text-white/40">Q{i + 1}</span>
                      <div className="flex-1">
                        <div className="text-sm text-gray-800 dark:text-white mb-3"><MathMarkdown content={q.question} /></div>
                        {q.options && (
                          <div className="space-y-2 mb-4">
                            {Array.isArray(q.options) && q.options.map((opt: any, oi: number) => (
                              <div key={oi} className="flex items-center gap-2 text-sm text-gray-600 dark:text-white/70">
                                <div className="w-4 h-4 rounded-full border border-gray-300 dark:border-white/20" />
                                <MathMarkdown content={String(opt)} />
                              </div>
                            ))}
                          </div>
                        )}
                        {q.explanation && (
                          <div className="p-3 rounded-lg bg-gray-50 dark:bg-white/5 border border-gray-200 dark:border-white/10 text-xs text-gray-700 dark:text-gray-300">
                            <span className="font-semibold block mb-1">Explanation:</span>
                            <MathMarkdown content={q.explanation} />
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </motion.div>
          )}
        </div>
      )}
    </GraphBackground>
  );
}
