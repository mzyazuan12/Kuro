import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  X, 
  Plus, 
  GraduationCap, 
  Video, 
  FileText, 
  Layout, 
  LineChart,
  Check,
  Loader2,
  Home
} from 'lucide-react';
import { cn } from '../utils/cn';
import { useChatStore } from '../store/chat-store';

interface SaveToClassroomModalProps {
  isOpen: boolean;
  onClose: () => void;
  itemType: 'video' | 'flashcard' | 'exam' | 'graph';
  itemTitle: string;
  itemData: any;
}

export function SaveToClassroomModal({
  isOpen,
  onClose,
  itemType,
  itemTitle,
  itemData
}: SaveToClassroomModalProps) {
  const userId = useChatStore(state => state.userId);
  const [classrooms, setClassrooms] = useState<any[]>([]);
  const [selectedClassroomId, setSelectedClassroomId] = useState<string>('');
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [saveStatus, setSaveStatus] = useState<'idle' | 'success' | 'error'>('idle');
  const [errorMsg, setErrorMsg] = useState('');
  
  // Create classroom form
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [newClassroomTitle, setNewClassroomTitle] = useState('');
  const [isCreating, setIsCreating] = useState(false);

  // Fetch classrooms when modal opens
  useEffect(() => {
    if (isOpen && userId) {
      fetchClassrooms();
    }
  }, [isOpen, userId]);

  const fetchClassrooms = async () => {
    if (!userId) return;
    setIsLoading(true);
    try {
      const res = await fetch('/api/classrooms', {
        headers: { 'X-User-ID': userId }
      });
      const data = await res.json();
      if (data.success) {
        const list = Array.isArray(data.classrooms) ? data.classrooms : [];
        setClassrooms(list);
        if (list.length === 0) {
          setShowCreateForm(true);
        }
      }
    } catch (error) {
      console.error('Failed to fetch classrooms:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleCreateClassroom = async () => {
    const title = newClassroomTitle.trim();
    if (!title || !userId) return;
    
    setIsCreating(true);
    try {
      const res = await fetch('/api/classrooms', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-User-ID': userId
        },
        body: JSON.stringify({ title })
      });
      const data = await res.json();
      if (data.success && data.classroom) {
        const created = data.classroom;
        setClassrooms(prev => [...prev, created]);
        setSelectedClassroomId(created.id ?? created.classroom_id ?? '');
        setNewClassroomTitle('');
        setShowCreateForm(false);
      }
    } catch (error) {
      console.error('Failed to create classroom:', error);
    } finally {
      setIsCreating(false);
    }
  };

  const handleSave = async () => {
    if (!selectedClassroomId || !userId) {
      setErrorMsg('Please select a classroom.');
      return;
    }

    const selectedClassroom = classrooms.find(
      (c: any) => c.id === selectedClassroomId || c.classroom_id === selectedClassroomId
    );
    
    if (!selectedClassroom) {
      setErrorMsg('Selected classroom not found.');
      return;
    }

    setIsSaving(true);
    setSaveStatus('idle');
    setErrorMsg('');

    try {
      const res = await fetch(`/api/classrooms/by-id/${encodeURIComponent(selectedClassroom.id)}/items`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-User-ID': userId
        },
        body: JSON.stringify({
          item_type: itemType,
          title: itemTitle,
          data: itemData
        })
      });
      
      const result = await res.json();
      if (result.success) {
        setSaveStatus('success');
        setTimeout(() => {
          onClose();
          setSaveStatus('idle');
        }, 1500);
      } else {
        setSaveStatus('error');
        const errorMessage = (typeof result.error === 'object' && result.error.message)
          ? result.error.message
          : (result.error || 'Failed to save.');
        setErrorMsg(errorMessage);
      }
    } catch (error) {
      setSaveStatus('error');
      setErrorMsg('Failed to save. Please try again.');
    } finally {
      setIsSaving(false);
    }
  };

  const getItemIcon = () => {
    switch (itemType) {
      case 'video': return <Video className="w-4 h-4" />;
      case 'flashcard': return <Layout className="w-4 h-4" />;
      case 'exam': return <GraduationCap className="w-4 h-4" />;
      case 'graph': return <LineChart className="w-4 h-4" />;
      default: return <FileText className="w-4 h-4" />;
    }
  };

  const getItemTypeLabel = () => {
    switch (itemType) {
      case 'video': return 'Video';
      case 'flashcard': return 'Flashcards';
      case 'exam': return 'Practice Exam';
      case 'graph': return 'Graph';
      default: return 'Item';
    }
  };

  if (!isOpen) return null;

  return (
    <AnimatePresence>
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4"
        onClick={(e) => e.target === e.currentTarget && onClose()}
      >
        <motion.div
          initial={{ opacity: 0, scale: 0.95, y: 20 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          exit={{ opacity: 0, scale: 0.95, y: 20 }}
          transition={{ duration: 0.2 }}
          className="w-full max-w-md bg-white dark:bg-[#1a1a1a] border border-gray-200 dark:border-white/10 rounded-2xl shadow-2xl overflow-hidden"
        >
            {/* Header */}
            <div className="p-5 border-b border-gray-200 dark:border-white/10 flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-lg bg-gray-100 dark:bg-white/10 text-gray-700 dark:text-white/70">
                  <Home className="w-4 h-4" />
                </div>
                <h3 className="font-medium text-gray-900 dark:text-white">Save to Classroom</h3>
              </div>
            <button
              onClick={onClose}
              className="p-1.5 rounded-lg text-gray-500 hover:text-gray-900 dark:text-white/50 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-white/10 transition-colors"
            >
              <X className="w-4 h-4" />
            </button>
          </div>

          {/* Content */}
          <div className="p-5 space-y-5">
            {/* Select Classroom Section */}
            <div>
              <label className="flex items-center gap-2 text-xs font-medium text-gray-500 dark:text-white/50 uppercase tracking-wider mb-3">
                <GraduationCap className="w-3.5 h-3.5" />
                Select Classroom
              </label>
              
              {isLoading ? (
                <div className="flex items-center justify-center py-8">
                  <Loader2 className="w-5 h-5 text-gray-400 dark:text-white/40 animate-spin" />
                </div>
              ) : (
                <div className="space-y-2 max-h-48 overflow-y-auto aesthetic-scrollbar">
                  {classrooms.length > 0 ? (
                    classrooms.map((classroom: any) => (
                        <button
                          key={classroom.id}
                          onClick={() => setSelectedClassroomId(classroom.id)}
                          className={cn(
                            "w-full flex items-center gap-3 p-3 rounded-xl border transition-all duration-200 text-left",
                            selectedClassroomId === classroom.id
                              ? "border-gray-400 dark:border-white/30 bg-gray-100 dark:bg-white/10"
                              : "border-gray-200 dark:border-white/10 hover:border-gray-300 dark:hover:border-white/20 hover:bg-gray-50 dark:hover:bg-white/5"
                          )}
                        >
                          <div className={cn(
                            "w-5 h-5 rounded-full border-2 flex items-center justify-center transition-colors",
                            selectedClassroomId === classroom.id
                              ? "border-gray-900 dark:border-white bg-gray-900 dark:bg-white"
                              : "border-gray-300 dark:border-white/30"
                          )}>
                            {selectedClassroomId === classroom.id && (
                              <Check className="w-3 h-3 text-white dark:text-black" />
                            )}
                        </div>
                        <div className="flex-1 min-w-0">
                          <div className="font-medium text-gray-900 dark:text-white text-sm truncate">
                            {classroom.name || classroom.title}
                          </div>
                          {classroom.description && (
                            <div className="text-xs text-gray-500 dark:text-white/50 truncate">
                              {classroom.description}
                            </div>
                          )}
                        </div>
                      </button>
                    ))
                  ) : (
                    <div className="text-center py-4 text-sm text-gray-500 dark:text-white/50">
                      No classrooms yet. Create one below.
                    </div>
                  )}
                </div>
              )}

              {/* Create New Classroom */}
              <div className="mt-3">
                {!showCreateForm ? (
                  <button
                    onClick={() => setShowCreateForm(true)}
                    className="flex items-center gap-2 px-3 py-2 text-sm text-gray-600 dark:text-white/70 hover:text-gray-900 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-white/5 rounded-lg transition-colors"
                  >
                    <Plus className="w-4 h-4" />
                    <span>Create new classroom</span>
                  </button>
                ) : (
                  <div className="flex items-center gap-2 p-3 bg-gray-50 dark:bg-white/5 rounded-xl border border-gray-200 dark:border-white/10">
                      <input
                        type="text"
                        value={newClassroomTitle}
                        onChange={(e) => setNewClassroomTitle(e.target.value)}
                        placeholder="Classroom name..."
                        className="flex-1 px-3 py-2 text-sm bg-white dark:bg-black/40 border border-gray-200 dark:border-white/10 rounded-lg text-gray-900 dark:text-white placeholder:text-gray-400 dark:placeholder:text-white/30 focus:outline-none focus:ring-1 focus:ring-gray-400 dark:focus:ring-white/30"
                        autoFocus
                        onKeyDown={(e) => e.key === 'Enter' && handleCreateClassroom()}
                      />
                      <button
                        onClick={handleCreateClassroom}
                        disabled={!newClassroomTitle.trim() || isCreating}
                        className="px-3 py-2 text-sm bg-gray-900 dark:bg-white text-white dark:text-black rounded-lg hover:bg-gray-800 dark:hover:bg-gray-100 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                      >
                      {isCreating ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Create'}
                    </button>
                    <button
                      onClick={() => {
                        setShowCreateForm(false);
                        setNewClassroomTitle('');
                      }}
                      className="px-3 py-2 text-sm text-gray-600 dark:text-white/70 hover:bg-gray-200 dark:hover:bg-white/10 rounded-lg transition-colors"
                    >
                      Cancel
                    </button>
                  </div>
                )}
              </div>
            </div>

            {/* Preview Section */}
            <div>
              <label className="flex items-center gap-2 text-xs font-medium text-gray-500 dark:text-white/50 uppercase tracking-wider mb-3">
                <FileText className="w-3.5 h-3.5" />
                Preview
              </label>
                <div className="p-4 rounded-xl bg-gray-50 dark:bg-white/5 border border-gray-200 dark:border-white/10">
                  <div className="flex items-start gap-3">
                    <div className="p-2 rounded-lg flex-shrink-0 bg-gray-100 dark:bg-white/10 text-gray-700 dark:text-white/70">
                      {getItemIcon()}
                    </div>
                  <div className="flex-1 min-w-0">
                    <div className="text-xs text-gray-500 dark:text-white/50 mb-0.5">
                      {getItemTypeLabel()}
                    </div>
                    <div className="font-medium text-gray-900 dark:text-white text-sm truncate">
                      {itemTitle || `Untitled ${getItemTypeLabel()}`}
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* Error Message */}
            {errorMsg && (
              <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/20 text-red-600 dark:text-red-400 text-sm">
                {errorMsg}
              </div>
            )}
          </div>

            {/* Footer */}
            <div className="p-5 border-t border-gray-200 dark:border-white/10 flex gap-3">
              <button
                onClick={onClose}
                className="flex-1 px-4 py-2.5 text-sm font-medium text-gray-700 dark:text-white/70 bg-gray-100 dark:bg-white/5 hover:bg-gray-200 dark:hover:bg-white/10 rounded-xl transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={handleSave}
                disabled={!selectedClassroomId || isSaving || saveStatus === 'success'}
                className={cn(
                  "flex-1 px-4 py-2.5 text-sm font-medium rounded-xl transition-all duration-200 flex items-center justify-center gap-2",
                  saveStatus === 'success'
                    ? "bg-gray-900 dark:bg-white text-white dark:text-black"
                    : "bg-gray-900 dark:bg-white hover:bg-gray-800 dark:hover:bg-gray-100 text-white dark:text-black disabled:opacity-50 disabled:cursor-not-allowed"
                )}
              >
              {isSaving ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  <span>Saving...</span>
                </>
              ) : saveStatus === 'success' ? (
                <>
                  <Check className="w-4 h-4" />
                  <span>Saved!</span>
                </>
              ) : (
                <span>Save</span>
              )}
            </button>
          </div>
        </motion.div>
      </motion.div>
    </AnimatePresence>
  );
}
