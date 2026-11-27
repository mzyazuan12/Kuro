import { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Plus, MessageSquare, Settings, LogOut, ChevronDown,
  User, Moon, Trash2, Search, PanelLeftClose, PanelLeftOpen, BookOpen, Library,
  GraduationCap, Video, Calendar
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

import { useChatStore } from '../store/chat-store';
import { useUIStore } from '../store/ui-store';
import { useTheme } from '../hooks/useTheme';
import { useSupabaseClient, useUser } from '@supabase/auth-helpers-react';
import { cn } from '../utils/cn';
import { MessageBubble } from './MessageBubble';
import { LoadingBubble } from './LoadingBubble';
import GraphBackground from './GraphBackground';
import { ChatInput } from './ChatInput';
import { StudySidebar } from './StudySidebar';
import { StudyRoomPanel } from './StudyRoomPanel';
import { TypewriterTitle } from './TypewriterTitle';
import { Certificate } from './Certificate';
import VoiceAssistantModal from './VoiceAssistantModal';
import { KuroLogo, KuroLogoMini } from './KuroLogo';
import { CodeSandboxSidebar } from './CodeSandboxSidebar';
import { AgentModeProvider } from '../contexts/AgentModeContext';
import { AgentModeMiniViewerSlot } from './AgentModeMiniViewerSlot';

export function ChatGPTLayout() {
  const navigate = useNavigate();
  const [isSidebarOpen, setIsSidebarOpen] = useState(true);
  const [isProfileDropdownOpen, setIsProfileDropdownOpen] = useState(false);
  const [welcomeDismissed, setWelcomeDismissed] = useState<Record<string, boolean>>({});
  const [isStudyRoomOpen, setIsStudyRoomOpen] = useState(false);

  const profileRef = useRef<HTMLDivElement>(null);
  const prevActiveIdRef = useRef<string | null>(null);
  const welcomeDismissedRef = useRef<Record<string, boolean>>({});
  const messagesScrollRef = useRef<HTMLDivElement>(null);
  const hasEnforcedKuroThemeRef = useRef(false);

  const {
    conversations,
    activeConversationId,
    setActiveConversation,
    createNewConversation,
    deleteConversation,
    isLoading,
    codeMode,
    setExclusiveMode,
  } = useChatStore();


  // Connect the UI Store for the right sidebar and certificates
  const {
    isStudySidebarOpen,
    studySidebarWidth,
    isCertificateModalOpen,
    activeCertificate,
    closeCertificate,
    isVoiceModalOpen,
    setIsVoiceModalOpen,
    isCodeSandboxOpen,
    closeCodeSandbox,
    resetCodeSandbox,
  } = useUIStore();

  const { theme, toggleTheme } = useTheme();
  const supabase = useSupabaseClient();
  const user = useUser();

  const avatarUrl = user?.user_metadata?.avatar_url || user?.user_metadata?.picture;
  const displayName = user?.user_metadata?.full_name || user?.user_metadata?.name || user?.email?.split('@')[0] || 'User Account';

  const activeConversation = conversations.find(c => c.id === activeConversationId);
  const messages = activeConversation?.messages || [];
  const applyKuroTheme = () => {
    if (theme !== 'dark') {
      toggleTheme();
    }
  };

  useEffect(() => {
    welcomeDismissedRef.current = welcomeDismissed;
  }, [welcomeDismissed]);

  useEffect(() => {
    const prev = prevActiveIdRef.current;
    const curr = activeConversationId;
    if (prev && prev.startsWith('temp-') && curr && curr !== prev && welcomeDismissedRef.current[prev] && !welcomeDismissedRef.current[curr]) {
      setWelcomeDismissed((m) => ({ ...m, [curr]: true }));
    }
    prevActiveIdRef.current = curr;
  }, [activeConversationId]);

  const handleSignOut = async () => {
    await supabase.auth.signOut();
    navigate('/');
  };

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (profileRef.current && !profileRef.current.contains(event.target as Node)) {
        setIsProfileDropdownOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // Kuro uses the dark visual system. Enforce once on first render.
  useEffect(() => {
    if (hasEnforcedKuroThemeRef.current) return;
    hasEnforcedKuroThemeRef.current = true;
    if (theme !== 'dark') {
      toggleTheme();
    }
  }, [theme, toggleTheme]);

  const showWelcome = messages.length === 0 && (!activeConversationId || !welcomeDismissed[activeConversationId]);

  // Auto-collapse left sidebar when code mode or sandbox opens
  useEffect(() => {
    if ((isCodeSandboxOpen || codeMode) && isSidebarOpen) {
      setIsSidebarOpen(false);
    }
  }, [isCodeSandboxOpen, codeMode]);

  // Close code sandbox when switching conversations or when code mode is off
  useEffect(() => {
    if (isCodeSandboxOpen && !codeMode) {
      closeCodeSandbox();
    }
  }, [codeMode, isCodeSandboxOpen]);

  // Reset code sandbox state when switching conversations (new chat)
  // This ensures the old code doesn't persist when opening a new conversation
  useEffect(() => {
    // Always reset sandbox state when conversation changes
    resetCodeSandbox();

    if (isCodeSandboxOpen) {
      closeCodeSandbox();
    }
    // Also turn off code mode when conversation changes
    if (codeMode) {
      setExclusiveMode('none');
    }
  }, [activeConversationId]);

  return (
    <GraphBackground className="min-h-screen font-sans dark:text-white text-gray-900 dark:selection:bg-white/20 selection:bg-gray-900/20">

      <div className="flex h-screen w-full bg-white dark:bg-[#050505] text-gray-900 dark:text-white font-sans dark:selection:bg-white/20 selection:bg-gray-900/20 overflow-hidden">

        {/* Sidebar */}
        <motion.aside
          initial={false}
          animate={{
            width: isSidebarOpen ? 280 : 64,
            opacity: 1,
            x: 0,
          }}
          transition={{
            duration: 0.2,
            ease: "easeOut"
          }}
          className={cn(
            "relative z-30 flex flex-col shrink-0 h-full border-r border-gray-200 dark:border-white/5 bg-gray-50/80 dark:bg-black/40 backdrop-blur-xl"
          )}
        >
          {isSidebarOpen ? (
            <>
              <div className="p-5 flex flex-col gap-4">
                <div className="flex items-center justify-between pl-1">
                  <div className="flex items-center gap-3">
                    <KuroLogo size={32} />
                    <span className="font-medium text-lg tracking-tight text-gray-900 dark:text-white/90">
                      Kuro
                    </span>
                  </div>
                  {/* Left Sidebar Close Button */}
                  <button
                    onClick={() => setIsSidebarOpen(false)}
                    className="p-1.5 rounded-md hover:bg-gray-200 dark:hover:bg-white/10 text-gray-500 dark:text-white/40 transition-colors"
                  >
                    <PanelLeftClose className="w-4 h-4" />
                  </button>
                </div>

                <button
                  onClick={() => createNewConversation()}
                  className="group flex items-center gap-2 w-full px-3 py-2.5 text-sm font-medium bg-gray-100 dark:bg-white/5 hover:bg-gray-200 dark:hover:bg-white/10 text-gray-900 dark:text-white/90 rounded-xl transition-all duration-200 border border-gray-200 dark:border-white/5 hover:border-gray-300 dark:hover:border-white/10 shadow-sm"
                >
                  <div className="p-0.5 rounded bg-gray-200 dark:bg-white/10 group-hover:scale-110 transition-transform duration-300">
                    <Plus className="w-3.5 h-3.5" />
                  </div>
                  <span className="text-gray-700 dark:text-white/80 group-hover:text-gray-900 dark:group-hover:text-white">New Chat</span>
                </button>
              </div>

              <div className="px-3 mb-4 space-y-0.5">
                <button
                  onClick={() => navigate('/classroom')}
                  className="flex items-center gap-3 w-full px-3 py-2 text-[13px] text-gray-600 dark:text-white/50 hover:text-gray-900 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-white/5 rounded-lg transition-all duration-200 group"
                >
                  <GraduationCap className="w-4 h-4 opacity-60 group-hover:opacity-100 transition-opacity" />
                  <span>Classroom</span>
                </button>
                <button
                  onClick={() => navigate('/courses')}
                  className="flex items-center gap-3 w-full px-3 py-2 text-[13px] text-gray-600 dark:text-white/50 hover:text-gray-900 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-white/5 rounded-lg transition-all duration-200 group"
                >
                  <BookOpen className="w-4 h-4 opacity-60 group-hover:opacity-100 transition-opacity" />
                  <span>Courses</span>
                </button>
                <button
                  onClick={() => navigate('/schedule')}
                  className="flex items-center gap-3 w-full px-3 py-2 text-[13px] text-gray-600 dark:text-white/50 hover:text-gray-900 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-white/5 rounded-lg transition-all duration-200 group"
                >
                  <Calendar className="w-4 h-4 opacity-60 group-hover:opacity-100 transition-opacity" />
                  <span>Schedule</span>
                </button>
                <button
                  onClick={() => navigate('/my-videos')}
                  className="flex items-center gap-3 w-full px-3 py-2 text-[13px] text-gray-600 dark:text-white/50 hover:text-gray-900 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-white/5 rounded-lg transition-all duration-200 group"
                >
                  <Video className="w-4 h-4 opacity-60 group-hover:opacity-100 transition-opacity" />
                  <span>My Videos</span>
                </button>
                <button className="flex items-center gap-3 w-full px-3 py-2 text-[13px] text-gray-600 dark:text-white/50 hover:text-gray-900 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-white/5 rounded-lg transition-all duration-200 group">
                  <Search className="w-4 h-4 opacity-60 group-hover:opacity-100 transition-opacity" />
                  <span>Explore</span>
                </button>
              </div>

              <div className="flex-1 overflow-y-auto px-3 pb-2 aesthetic-scrollbar">
                <div className="text-[10px] font-bold text-gray-400 dark:text-white/20 px-3 mb-2 uppercase tracking-widest">
                  History
                </div>
                <div className="space-y-0.5">
                  {conversations.map((conversation) => (
                    <div
                      key={conversation.id}
                      onClick={() => setActiveConversation(conversation.id)}
                      className={cn(
                        "group relative flex items-center gap-3 px-3 py-2.5 rounded-lg cursor-pointer transition-all duration-200 border border-transparent",
                        activeConversationId === conversation.id
                          ? "bg-gray-200 dark:bg-white/10 text-gray-900 dark:text-white border-gray-300 dark:border-white/5 shadow-inner"
                          : "text-gray-600 dark:text-white/40 hover:text-gray-900 dark:hover:text-white/80 hover:bg-gray-100 dark:hover:bg-white/[0.03]"
                      )}
                    >
                      <MessageSquare
                        className={cn(
                          "w-3.5 h-3.5 flex-shrink-0 transition-colors",
                          activeConversationId === conversation.id
                            ? "text-gray-900 dark:text-white/90"
                            : "opacity-50"
                        )}
                      />
                      <span className="text-[13px] truncate flex-1 relative z-10 min-w-0">
                        <TypewriterTitle
                          title={conversation.title || 'New Chat Session'}
                          speed={25}
                        />
                      </span>
                      <div className="absolute right-2 opacity-0 group-hover:opacity-100 transition-opacity z-20">
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            if (window.confirm('Delete this conversation?')) {
                              deleteConversation(conversation.id);
                            }
                          }}
                          className="p-1.5 hover:bg-red-500/20 rounded-md text-gray-400 dark:text-white/30 hover:text-red-600 dark:hover:text-red-300 transition-colors"
                        >
                          <Trash2 className="w-3 h-3" />
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="p-3 border-t border-gray-200 dark:border-white/5 bg-gray-100/50 dark:bg-black/20 backdrop-blur-md">
                <div className="relative" ref={profileRef}>
                  <button
                    onClick={() => setIsProfileDropdownOpen(!isProfileDropdownOpen)}
                    className={cn(
                      "flex items-center gap-3 w-full px-2 py-2 rounded-xl transition-all duration-200 group border border-transparent",
                      isProfileDropdownOpen ? "bg-gray-200 dark:bg-white/10 border-gray-300 dark:border-white/5" : "hover:bg-gray-200 dark:hover:bg-white/5"
                    )}
                  >
                    <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-gray-200 to-gray-100 dark:from-white/10 dark:to-white/5 p-[1px] ring-1 ring-gray-300 dark:ring-white/10 overflow-hidden">
                      {avatarUrl ? (
                        <img src={avatarUrl} alt="Profile" className="w-full h-full object-cover rounded-full" />
                      ) : (
                        <div className="w-full h-full rounded-full bg-white dark:bg-black/50 flex items-center justify-center backdrop-blur-sm">
                          <User className="w-4 h-4 text-gray-700 dark:text-white/80" />
                        </div>
                      )}
                    </div>
                    <div className="flex-1 text-left min-w-0">
                      <div className="text-xs font-medium text-gray-900 dark:text-white/90 truncate">
                        {displayName}
                      </div>
                      <div className="text-[10px] text-gray-500 dark:text-white/40 truncate">
                        Free Plan
                      </div>
                    </div>
                    <ChevronDown
                      className={cn(
                        "w-3.5 h-3.5 text-gray-500 dark:text-white/30 transition-transform duration-200",
                        isProfileDropdownOpen && "rotate-180"
                      )}
                    />
                  </button>

                  <AnimatePresence>
                    {isProfileDropdownOpen && (
                      <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0, y: 10 }}
                        className="absolute bottom-[calc(100%+8px)] left-0 right-0 p-1 bg-white dark:bg-[#0A0A0A] border border-gray-200 dark:border-white/10 rounded-xl shadow-2xl overflow-hidden backdrop-blur-xl ring-1 ring-gray-200 dark:ring-white/5 z-50"
                      >
                        <button
                          onClick={applyKuroTheme}
                          className="flex items-center gap-3 w-full px-3 py-2 hover:bg-gray-100 dark:hover:bg-white/10 rounded-lg transition-colors text-gray-700 dark:text-white/70 text-xs"
                        >
                          <Moon className="w-3.5 h-3.5" />
                          <span>Kuro Theme</span>
                        </button>
                        <button
                          onClick={() => {
                            setIsProfileDropdownOpen(false);
                            navigate('/settings');
                          }}
                          className="flex items-center gap-3 w-full px-3 py-2 hover:bg-gray-100 dark:hover:bg-white/10 rounded-lg transition-colors text-gray-700 dark:text-white/70 text-xs"
                        >
                          <Settings className="w-3.5 h-3.5" />
                          <span>Settings</span>
                        </button>
                        <div className="h-px bg-gray-200 dark:bg-white/5 my-1" />
                        <button
                          onClick={handleSignOut}
                          className="flex items-center gap-3 w-full px-3 py-2 hover:bg-red-100 dark:hover:bg-red-500/10 hover:text-red-600 dark:hover:text-red-300 rounded-lg transition-colors text-gray-700 dark:text-white/70 text-xs"
                        >
                          <LogOut className="w-3.5 h-3.5" />
                          <span>Sign out</span>
                        </button>
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>
              </div>
            </>
          ) : (
            <>
              {/* Mini Sidebar */}
              <div className="flex flex-col items-center py-4 gap-3 h-full">
                <button
                  onClick={() => setIsSidebarOpen(true)}
                  className="p-2 rounded-lg hover:bg-gray-200 dark:hover:bg-white/10 text-gray-500 dark:text-white/40 transition-colors"
                  title="Expand sidebar"
                >
                  <PanelLeftOpen className="w-5 h-5" />
                </button>

                <KuroLogoMini size={32} />

                <div className="flex-1 flex flex-col items-center gap-2">
                  <button
                    onClick={() => createNewConversation()}
                    className="p-2 rounded-lg hover:bg-gray-200 dark:hover:bg-white/10 text-gray-600 dark:text-white/50 transition-colors"
                    title="New Chat"
                  >
                    <Plus className="w-5 h-5" />
                  </button>

                  <button
                    onClick={() => navigate('/classroom')}
                    className="p-2 rounded-lg hover:bg-gray-200 dark:hover:bg-white/10 text-gray-600 dark:text-white/50 transition-colors"
                    title="Classroom"
                  >
                    <GraduationCap className="w-5 h-5" />
                  </button>

                  <button
                    onClick={() => navigate('/courses')}
                    className="p-2 rounded-lg hover:bg-gray-200 dark:hover:bg-white/10 text-gray-600 dark:text-white/50 transition-colors"
                    title="Courses"
                  >
                    <BookOpen className="w-5 h-5" />
                  </button>

                  <button
                    onClick={() => navigate('/my-videos')}
                    className="p-2 rounded-lg hover:bg-gray-200 dark:hover:bg-white/10 text-gray-600 dark:text-white/50 transition-colors"
                    title="My Videos"
                  >
                    <Video className="w-5 h-5" />
                  </button>

                  <button
                    className="p-2 rounded-lg hover:bg-gray-200 dark:hover:bg-white/10 text-gray-600 dark:text-white/50 transition-colors"
                    title="Explore"
                  >
                    <Search className="w-5 h-5" />
                  </button>
                </div>

                <div className="relative" ref={profileRef}>
                  <button
                    onClick={() => setIsProfileDropdownOpen(!isProfileDropdownOpen)}
                    className="p-2 rounded-lg hover:bg-gray-200 dark:hover:bg-white/10 text-gray-600 dark:text-white/50 transition-colors"
                    title="Profile"
                  >
                    {avatarUrl ? (
                      <div className="w-6 h-6 rounded-full overflow-hidden ring-1 ring-gray-300 dark:ring-white/10">
                        <img src={avatarUrl} alt="Profile" className="w-full h-full object-cover" />
                      </div>
                    ) : (
                      <User className="w-5 h-5" />
                    )}
                  </button>

                  <AnimatePresence>
                    {isProfileDropdownOpen && (
                      <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0, y: 10 }}
                        className="absolute bottom-[calc(100%+8px)] left-0 p-1 bg-white dark:bg-[#0A0A0A] border border-gray-200 dark:border-white/10 rounded-xl shadow-2xl overflow-hidden backdrop-blur-xl ring-1 ring-gray-200 dark:ring-white/5 z-50 min-w-[160px]"
                      >
                        <button
                          onClick={applyKuroTheme}
                          className="flex items-center gap-3 w-full px-3 py-2 hover:bg-gray-100 dark:hover:bg-white/10 rounded-lg transition-colors text-gray-700 dark:text-white/70 text-xs"
                        >
                          <Moon className="w-3.5 h-3.5" />
                          <span>Kuro Theme</span>
                        </button>
                        <button
                          onClick={() => {
                            setIsProfileDropdownOpen(false);
                            navigate('/settings');
                          }}
                          className="flex items-center gap-3 w-full px-3 py-2 hover:bg-gray-100 dark:hover:bg-white/10 rounded-lg transition-colors text-gray-700 dark:text-white/70 text-xs"
                        >
                          <Settings className="w-3.5 h-3.5" />
                          <span>Settings</span>
                        </button>
                        <div className="h-px bg-gray-200 dark:bg-white/5 my-1" />
                        <button
                          onClick={handleSignOut}
                          className="flex items-center gap-3 w-full px-3 py-2 hover:bg-red-100 dark:hover:bg-red-500/10 hover:text-red-600 dark:hover:text-red-300 rounded-lg transition-colors text-gray-700 dark:text-white/70 text-xs"
                        >
                          <LogOut className="w-3.5 h-3.5" />
                          <span>Sign out</span>
                        </button>
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>
              </div>
            </>
          )}
        </motion.aside>

        {/* Main Content Area - Conditional Layout for Code Mode */}
        <AgentModeProvider>
        {codeMode ? (
          /* Dedicated Code Mode: Split Layout */
          <div className="flex-1 flex h-full overflow-hidden">
            {/* Left Panel: Chat (35% width) */}
            <div
              className="flex flex-col h-full border-r border-gray-200 dark:border-white/10 transition-all duration-300"
              style={{ width: '35%', minWidth: '320px' }}
            >
              <div className="flex-1 overflow-y-auto aesthetic-scrollbar scroll-smooth relative flex flex-col">
                <AgentModeMiniViewerSlot />
                <div className="flex-1 flex flex-col">
                  <AnimatePresence mode="wait">
                    {showWelcome ? (
                      <motion.div
                        key="welcome-code"
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        transition={{ duration: 0.3 }}
                        className="flex-1 flex flex-col items-center justify-center px-4"
                      >
                        <div className="w-full text-center">
                          <motion.div
                            initial={{ opacity: 0, y: 20 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ duration: 0.5 }}
                          >
                            <h2 className="text-2xl font-medium tracking-tight mb-6">
                              <span className="shimmer-text">What should I code?</span>
                            </h2>
                          </motion.div>
                          <ChatInput />
                        </div>
                      </motion.div>
                    ) : (
                      <motion.div
                        key={activeConversationId || 'empty-code'}
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        transition={{ duration: 0.3 }}
                        ref={messagesScrollRef}
                        className="px-4 py-6 space-y-4 w-full"
                      >
                        {messages.map((message) => (
                          <MessageBubble key={message.id} message={message} />
                        ))}
                        {isLoading && <LoadingBubble />}
                        <div className="h-24" />
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>

                {!showWelcome && (
                  <div className="sticky bottom-0 w-full px-4 pb-4 z-40 bg-gradient-to-t from-white via-white/90 to-transparent dark:from-black dark:via-black/90 dark:to-transparent pt-4">
                    <ChatInput />
                  </div>
                )}
              </div>
            </div>

            {/* Right Panel: Code Sandbox (65% width) */}
            <div className="flex-1 h-full min-w-0">
              <CodeSandboxSidebar isInlineMode={true} />
            </div>
          </div>
        ) : (
          /* Normal Mode: Standard Layout */
          <>
            <main
              className="flex-1 flex flex-col min-w-0 relative z-10 h-full overflow-hidden transition-all duration-300 ease-out"
              style={{ marginRight: isStudySidebarOpen ? `${studySidebarWidth}px` : '0px' }}
            >

              <div className="flex-1 overflow-y-auto aesthetic-scrollbar scroll-smooth relative flex flex-col">
                <AgentModeMiniViewerSlot />
                {/* Study Room Button - shown when there are messages */}
                {messages.length > 0 && (
                  <div className="absolute top-4 right-4 z-20">
                    <button
                      onClick={() => setIsStudyRoomOpen(true)}
                      className="flex items-center gap-2 px-3 py-2 rounded-xl bg-white/80 dark:bg-white/10 hover:bg-white dark:hover:bg-white/15 border border-gray-200 dark:border-white/10 backdrop-blur-sm text-gray-700 dark:text-white text-sm font-medium shadow-lg transition-all hover:shadow-xl"
                      title="Open Study Room"
                    >
                      <Library className="w-4 h-4" />
                      <span className="hidden sm:inline">Study Room</span>
                    </button>
                  </div>
                )}

                <div className="flex-1 flex flex-col">
                  <AnimatePresence mode="wait">
                    {showWelcome ? (
                      <motion.div
                        key="welcome"
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        transition={{ duration: 0.3 }}
                        className="flex-1 flex flex-col items-center justify-center px-4 md:px-8"
                      >
                        <div className="max-w-3xl w-full mx-auto text-center">
                          <motion.div
                            initial={{ opacity: 0, y: 20 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ duration: 0.7 }}
                          >
                            <h1 className="text-4xl md:text-5xl font-medium tracking-tight mb-8">
                              <span className="shimmer-text">How can I help you today?</span>
                            </h1>
                          </motion.div>

                          <motion.div
                            initial={{ opacity: 0, y: 20 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ duration: 0.5, delay: 0.2 }}
                            className="w-full"
                          >
                            <ChatInput />
                          </motion.div>
                        </div>
                      </motion.div>
                    ) : (
                      <motion.div
                        key={activeConversationId || 'empty'}
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        transition={{ duration: 0.3 }}
                        ref={messagesScrollRef}
                        className="max-w-4xl mx-auto px-4 sm:px-6 py-10 space-y-6 w-full"
                      >
                        {messages.map((message) => (
                          <MessageBubble key={message.id} message={message} />
                        ))}
                        {isLoading && <LoadingBubble />}
                        <div className="h-32" /> {/* Spacer for floating input */}
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>

                {!showWelcome && (
                  <div className="sticky bottom-0 w-full px-4 md:px-8 pb-8 z-40 bg-gradient-to-t from-white via-white/90 to-transparent dark:from-black dark:via-black/90 dark:to-transparent pt-6">
                    <div className="w-full max-w-3xl mx-auto">
                      <ChatInput />
                    </div>
                  </div>
                )}
              </div>
            </main>

            {/* Right Study Sidebar - Only in normal mode */}
            <StudySidebar />

            {/* Code Sandbox Sidebar - Overlay mode when not in dedicated code mode */}
            <CodeSandboxSidebar isInlineMode={false} />
          </>
        )}
        </AgentModeProvider>

        {/* Certificate Modal */}
        {activeCertificate && (
          <Certificate
            userName={activeCertificate.userName}
            courseName={activeCertificate.courseName}
            date={activeCertificate.date}
            isOpen={isCertificateModalOpen}
            onClose={closeCertificate}
          />
        )}

        {/* Voice Assistant Modal */}
        <VoiceAssistantModal
          isOpen={isVoiceModalOpen}
          onClose={() => setIsVoiceModalOpen(false)}
        />

        {/* Study Room Panel */}
        <StudyRoomPanel
          isOpen={isStudyRoomOpen}
          onClose={() => setIsStudyRoomOpen(false)}
          messages={messages}
        />
      </div>
    </GraphBackground>
  );
}
