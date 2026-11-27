import { create } from 'zustand';
import { Conversation, Message, CodeVersion } from '../types';
import { getApiHeaders } from '../lib/api';
import { generateTitleFromMessage } from '../utils/titleGenerator';

function extractCloneUrl(input: string): string | null {
  const text = (input || '').trim();
  if (!text) return null;

  const urlMatch = text.match(/https?:\/\/[^\s<>)]+/i);
  if (urlMatch && urlMatch[0]) {
    return urlMatch[0].replace(/[),.]+$/, '');
  }

  const bareMatch = text.match(/\b(?:[a-z0-9-]+\.)+[a-z]{2,}(?:\/[^\s<>)]+)?/i);
  if (bareMatch && bareMatch[0]) {
    const cleaned = bareMatch[0].replace(/[),.]+$/, '');
    return cleaned.startsWith('http') ? cleaned : `https://${cleaned}`;
  }

  return null;
}

function inferCodeFramework(input: string): string | null {
  const text = (input || '').toLowerCase();
  if (!text) return null;
  if (text.includes('nextjs') || text.includes('next.js') || text.includes('next js')) {
    return 'nextjs';
  }
  return null;
}

interface ChatState {
  conversations: Conversation[];
  activeConversationId: string | null;
  /** Per-conversation loading: IDs of conversations currently fetching a response. Enables concurrent requests across conversations. */
  loadingConversationIds: string[];
  /** True if any conversation is loading. Kept in sync with loadingConversationIds for backward compat. */
  isLoading: boolean;
  theme: 'light' | 'dark';
  isMobileSidebarOpen: boolean;
  videoMode: boolean;
  scrollVideoMode: boolean;
  videoMode3: boolean;
  videoDepthLevel: string;
  videoRenderType: 'manim' | 'whiteboard';
  flashcardMode: boolean;
  practiceExamMode: boolean;
  courseBuilderMode: boolean;
  webSearchMode: boolean;
  deepResearchMode: boolean;
  deepResearchProgress: number;
  deepResearchStage: string;
  deepResearchMessage: string;
  mcpMode: boolean;
  selectedMcpTool: string | null;
  mcpParameters: string | null;
  language: string;
  videoProgress: number;
  videoProgressMessage: string;
  lastAddedMessageId: string | null;
  thinkMode: boolean;
  teacherMode: boolean;
  graphMode: boolean;
  codeMode: boolean;
  cloneMode: boolean;  // Clone mode - sub-mode of code mode for cloning websites
  agentMode: boolean;  // Agent mode - autonomous screen control using Grok LLM
  mainView: 'chat' | 'classroom';
  userId: string | null;
  thinkingTimeline: string[];
  thinkingModeState: 'none' | 'normal' | 'think';
  thinkingStartedAt: number | null;
  isStudyMaterialsSidebarOpen: boolean;
  studyMaterialsSidebarWidth: number;
  setUserId: (id: string | null) => void;
  loadConversationsFromBackend: (overwriteActive?: boolean) => Promise<void>;
  // Actions
  setActiveConversation: (id: string) => void;
  setIsStudyMaterialsSidebarOpen: (open: boolean) => void;
  setStudyMaterialsSidebarWidth: (width: number) => void;
  renameConversation: (id: string, newTitle: string) => void;
  createNewConversation: () => Promise<void>;
  /** Set exactly one mode active (or 'none'). This is used by the new "mode picker" UI. */
  setExclusiveMode: (mode:
    | 'none'
    | 'think'
    | 'web_search'
    | 'flashcard'
    | 'practice_exam'
    | 'course_builder'
    | 'video'
    | 'teacher'
    | 'scroll_video'
    | 'video_mode_3'
    | 'graph'
    | 'mcp'
    | 'deep_research'
    | 'code'
  ) => void;
  addMessage: (message: Omit<Message, 'id' | 'timestamp'>, retryCount?: number) => void;
  deleteConversation: (id: string) => void;
  clearConversations: () => void;
  deleteAllConversations: () => Promise<void>;
  toggleTheme: () => void;
  toggleMobileSidebar: () => void;
  toggleVideoMode: () => void;
  toggleScrollVideoMode: () => void;
  toggleVideoMode3: () => void;
  setVideoDepthLevel: (level: string) => void;
  setVideoRenderType: (type: 'manim' | 'whiteboard') => void;
  toggleFlashcardMode: () => void;
  togglePracticeExamMode: () => void;
  toggleCourseBuilderMode: () => void;
  toggleWebSearchMode: () => void;
  toggleDeepResearchMode: () => void;
  setDeepResearchProgress: (progress: number, stage: string, message: string) => void;
  toggleMcpMode: () => void;
  setSelectedMcpTool: (toolName: string | null) => void;
  setMcpParameters: (parameters: string | null) => void;
  setLanguage: (lang: string) => void;
  setVideoProgress: (progress: number, message: string) => void;
  /** For async video jobs: pull the final result from /api/video/progress/<sessionId> and attach it to the pending video message. */
  finalizeVideoFromProgress: (sessionId: string) => Promise<void>;
  toggleThinkMode: () => void;
  toggleTeacherMode: () => void;
  toggleGraphMode: () => void;
  toggleCodeMode: () => void;
  toggleCloneMode: () => void;
  toggleAgentMode: () => void;
  setMainView: (view: 'chat' | 'classroom') => void;
  startThinking: (mode: 'normal' | 'think') => void;
  appendThinking: (line: string) => void;
  setThinkingTimeline: (lines: string[]) => void;
  clearThinking: () => void;
  /** Edit a prior user message, truncate following messages, and resend from that point */
  editMessageAndResend: (messageId: string, newContent: string) => Promise<void>;
  /** Regenerate an assistant response by finding the previous user message and resending it */
  regenerateResponse: (assistantMessageId: string) => Promise<void>;
  /** Add a new code version to the current conversation */
  addCodeVersion: (
    title: string,
    code: string,
    language: string,
    messageId: string,
    files?: { [path: string]: { code: string; language: string } },
    previewHtml?: string | null,
    framework?: string
  ) => void;
  /** Branch the current code at a specific version to a new conversation */
  branchCodeConversation: (version: number) => void;
  /** Check if the current code chat has reached capacity */
  isCodeChatAtCapacity: () => boolean;
}

function generateId(): string {
  return crypto.randomUUID();
}

// Removed unused createEmptyConversation function

export const useChatStore = create<ChatState & { loading: boolean }>((set, get) => {
  // Load persistent state from localStorage
  const getPersistedState = () => {
    if (typeof window === 'undefined') return {};
    try {
      const stored = localStorage.getItem('chat-store-state');
      return stored ? JSON.parse(stored) : {};
    } catch {
      return {};
    }
  };

  const persistedState = getPersistedState();

  // Generate fallback userId for anonymous users
  const generateAnonymousUserId = () => {
    const stored = localStorage.getItem('anonymous-user-id');
    if (stored) return stored;
    const newId = crypto.randomUUID();
    localStorage.setItem('anonymous-user-id', newId);
    return newId;
  };

  // Initialize with empty state first, then create proper session
  const initialState = {
    conversations: [],
    activeConversationId: null,
    loadingConversationIds: [],
    theme: (persistedState.theme as 'light' | 'dark') || 'light',
    isMobileSidebarOpen: false,
    videoMode: persistedState.videoMode || false,
    scrollVideoMode: persistedState.scrollVideoMode || false,
    videoMode3: persistedState.videoMode3 || false,
    videoDepthLevel: persistedState.videoDepthLevel || 'Adult',
    videoRenderType: (persistedState.videoRenderType as 'manim' | 'whiteboard') || 'manim',
    flashcardMode: persistedState.flashcardMode || false,
    practiceExamMode: persistedState.practiceExamMode || false,
    courseBuilderMode: persistedState.courseBuilderMode || false,
    webSearchMode: persistedState.webSearchMode || false,
    deepResearchMode: persistedState.deepResearchMode || false,
    deepResearchProgress: 0,
    deepResearchStage: '',
    deepResearchMessage: '',
    // MCP removed from UI usage
    mcpMode: false,
    selectedMcpTool: null,
    mcpParameters: null,
    language: persistedState.language || 'en',
    videoProgress: 0,
    videoProgressMessage: '',
    lastAddedMessageId: null,
    thinkMode: persistedState.thinkMode || false,
    teacherMode: persistedState.teacherMode || false,
    graphMode: persistedState.graphMode || false,
    codeMode: persistedState.codeMode || false,
    cloneMode: false,  // Clone mode starts off, requires codeMode to be active
    agentMode: persistedState.agentMode || false,  // Agent mode - autonomous screen control
    mainView: (persistedState.mainView as 'chat' | 'classroom') || 'chat',
    userId: generateAnonymousUserId(), // Start with anonymous user ID
    thinkingTimeline: [],
    thinkingModeState: 'none' as 'none' | 'think' | 'normal',
    thinkingStartedAt: null,
    isStudyMaterialsSidebarOpen: false,
    studyMaterialsSidebarWidth: 400,
    setUserId: (id: string | null) => {
      const finalId = id || get().userId || generateAnonymousUserId();
      set({ userId: finalId });
      // No automatic call here; will be triggered by useEffect in App.tsx
    },

    toggleScrollVideoMode: () => {
      if (get().isLoading) return; // Prevent mode switches while processing
      set((state) => {
        const newState = {
          scrollVideoMode: !state.scrollVideoMode,
          videoMode: false,
          teacherMode: false,
          videoMode3: false,
          flashcardMode: false,
          practiceExamMode: false,
          webSearchMode: false,
          mcpMode: false
        };
        persistState({ ...state, ...newState });
        return newState;
      });
    },
  };

  // Persist state to localStorage
  const persistState = (state: Partial<ChatState>) => {
    if (typeof window === 'undefined') return;
    try {
      const stateToPersist = {
        theme: state.theme,
        videoMode: state.videoMode,
        scrollVideoMode: state.scrollVideoMode,
        videoMode3: (state as any).videoMode3,
        videoDepthLevel: state.videoDepthLevel,
        videoRenderType: state.videoRenderType,
        flashcardMode: state.flashcardMode,
        practiceExamMode: state.practiceExamMode,
        courseBuilderMode: state.courseBuilderMode,
        webSearchMode: state.webSearchMode,
        deepResearchMode: state.deepResearchMode,
        mcpMode: state.mcpMode,
        selectedMcpTool: state.selectedMcpTool,
        mcpParameters: state.mcpParameters,
        language: state.language,
        thinkMode: state.thinkMode,
        teacherMode: (state as any).teacherMode,
        graphMode: state.graphMode,
        codeMode: (state as any).codeMode,
        agentMode: (state as any).agentMode,
        mainView: state.mainView,
      };
      localStorage.setItem('chat-store-state', JSON.stringify(stateToPersist));
    } catch (e) {
      console.warn('Failed to persist state:', e);
    }
  };

  // New: Load conversations from backend on init
  const loadConversationsFromBackend = async (overwriteActive = true) => {
    set({ loading: true });
    let conversations: Conversation[] = [];
    try {
      const userId = get().userId;
      if (!userId) throw new Error('No userId set');
      let res = await fetch('/api/conversations', {
        headers: {
          ...(userId ? { 'X-User-ID': userId } : {}),
          'Cache-Control': 'no-cache, no-store, must-revalidate',
          'Pragma': 'no-cache',
          'Expires': '0'
        }
      });
      let data = await res.json();
      if (data.success && Array.isArray(data.data) && data.data.length > 0) {
        conversations = data.data.map((conv: any) => {
          const messages = (conv.messages || []).map((msg: any) => {
            // First spread metadata, then override with core fields to ensure they're not overwritten
            const messageWithMetadata = {
              ...(msg.metadata || {}),
              id: msg.id,
              role: msg.role,
              content: msg.content,
              timestamp: new Date(msg.created_at || msg.timestamp || new Date())
            };
            return messageWithMetadata;
          });

          // Generate title from first user message if title is missing or default
          let title = conv.title || null;
          if (!title || /^new chat$/i.test(title.trim())) {
            const firstUserMessage = messages.find((m: any) => m.role === 'user');
            if (firstUserMessage && firstUserMessage.content) {
              title = generateTitleFromMessage(firstUserMessage.content);
              // Persist generated title to backend asynchronously
              const convId = conv.id || conv.session_id;
              if (convId && title && title !== 'New Chat') {
                // Fire and forget - don't block UI
                setTimeout(() => {
                  try {
                    get().renameConversation(convId, title);
                  } catch (e) {
                    console.warn('Failed to persist generated title:', e);
                  }
                }, 100);
              }
            } else {
              title = title || 'New Chat';
            }
          }

          const derivedCodeVersions: CodeVersion[] = [];
          for (const m of messages as any[]) {
            const codeSandbox = (m as any)?.code_sandbox;
            const code = (codeSandbox?.code || '').toString();
            if (m.role !== 'assistant' || !code.trim()) continue;
            const language = (codeSandbox?.language || 'html').toString();
            const version = derivedCodeVersions.length + 1;
            const files = codeSandbox?.files || {
              'index.html': { code, language }
            };
            derivedCodeVersions.push({
              version,
              title: (m.content || `Code v${version}`).toString().slice(0, 80),
              code,
              language,
              timestamp: m.timestamp instanceof Date ? m.timestamp : new Date(m.timestamp || new Date()),
              messageId: (m.id || '').toString(),
              files,
              preview_html: codeSandbox?.preview_html,
              framework: codeSandbox?.framework
            });
            (m as any).code_version = version;
          }

          return {
            id: conv.id || conv.session_id,
            title: title,
            messages: messages,
            createdAt: conv.createdAt || conv.created_at || new Date().toISOString(),
            updatedAt: conv.updatedAt || conv.updated_at || new Date().toISOString(),
            codeVersions: derivedCodeVersions,
            codeRequestCount: derivedCodeVersions.length,
            maxCodeRequests: conv.maxCodeRequests || conv.max_code_requests || 7,
          };
        });
      }
      // Do not auto-create a conversation here; allow explicit user action to create a new chat
    } catch (err) {
      // ... error handling ...
    }
    set((state: ChatState) => {
      let newActive = state.activeConversationId;
      if (overwriteActive) {
        // If no active or not in list, set to first
        if (!conversations.find(c => c.id === state.activeConversationId)) {
          newActive = conversations.length > 0 ? conversations[0].id : null;
        }
      }
      return {
        conversations,
        activeConversationId: newActive,
        loading: false,
      };
    });

    // Check for ongoing tasks after loading conversations
    const activeId = get().activeConversationId;
    if (activeId) {
      // Check if there's ongoing progress for the active conversation
      checkForOngoingProgress(activeId);
    }
  };

  // Helper function to check for ongoing progress and restore loading state
  const checkForOngoingProgress = async (sessionId: string) => {
    if (!sessionId) return;
    try {
      const response = await fetch(`/api/video/progress/${encodeURIComponent(sessionId)}`, {
        method: 'GET',
        headers: {
          'Cache-Control': 'no-cache, no-store, must-revalidate',
          Pragma: 'no-cache',
          Expires: '0',
        },
      });

      if (!response.ok) return;

      const json = await response.json().catch(() => ({}));
      const payload: any = (json && typeof json === 'object' && ('data' in json ? json.data : json)) || null;

      if (!payload) return;

      const scenes = payload.scenes ?? [];
      const planned = payload.planned ?? [];

      // If there's ongoing progress (not complete), restore loading state
      if (!payload.is_complete && (scenes.length > 0 || planned.length > 0)) {
        const percent = planned.length
          ? Math.min(98, Math.max(5, (scenes.filter((s: any) => s.status === 'complete' || s.status === 'done').length / planned.length) * 100))
            : scenes.length > 0
            ? Math.min(98, Math.max(5, (scenes.filter((s: any) => s.status === 'complete' || s.status === 'rendered').length / scenes.length) * 100))
            : 5;
        const header = payload.header || 'Processing your request...';

        set({
          isLoading: true,
          videoProgress: percent,
          videoProgressMessage: header,
        });

        // Also check if we need to finalize (if complete but not yet finalized)
        if (payload.result) {
          await get().finalizeVideoFromProgress(sessionId);
        }
      } else if (payload.is_complete && payload.result) {
        // Job already complete (e.g. after refresh); finalize so message gets result
        await get().finalizeVideoFromProgress(sessionId);
      }
    } catch (e) {
      // Silently fail - this is just a check
    }
  };

  // Call on store init
  // loadConversationsFromBackend(); // Remove auto-call, must be called after userId is set

  // Handle Clerk sign-out: clear conversations and reset state
  const handleSignOut = () => {
    set({
      conversations: [],
      activeConversationId: null,
      loadingConversationIds: [],
      loading: false,
      userId: null,
    });
  };

  // Removed auto-load on init. It will be triggered by App.tsx

  return {
    ...initialState,
    loading: false,
    loadConversationsFromBackend,
    handleSignOut,

    setActiveConversation: (id) => {
      try {
        const userId = get().userId;
        const prevId = get().activeConversationId;
        const prev = get().conversations.find(c => c.id === prevId);
        // If leaving a previous empty conversation, delete it immediately
        if (prevId && prevId !== id && prev && (!prev.messages || prev.messages.length === 0)) {
          // Fire-and-forget backend delete
          fetch(`/api/conversations/${encodeURIComponent(prevId)}`, {
            method: 'DELETE',
            headers: {
              'Content-Type': 'application/json',
              ...(userId && { 'X-User-ID': userId }),
            },
          }).catch(() => { });
          // Remove locally
          set((state) => ({
            conversations: state.conversations.filter(c => c.id !== prevId),
            activeConversationId: id,
          }));
          // Check for ongoing progress in the new conversation
          if (id) {
            checkForOngoingProgress(id);
          }
          return;
        }
      } catch { }
      set({ activeConversationId: id });
      // Check for ongoing progress when switching conversations
      if (id) {
        checkForOngoingProgress(id);
      }
    },

    renameConversation: (id: string, newTitle: string) => {
      set((state) => ({
        conversations: state.conversations.map((c) => c.id === id ? { ...c, title: newTitle } : c)
      }));
      if (!id || id.startsWith('temp-')) return;
      // Persist to backend
      try {
        const userId = get().userId;
        fetch(`/api/conversations/${encodeURIComponent(id)}/title`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            ...(userId && { 'X-User-ID': userId })
          },
          body: JSON.stringify({ title: newTitle })
        }).catch(() => { });
      } catch { }
    },

    setExclusiveMode: (mode) => {
      if (get().isLoading) return; // Prevent mode switches while processing
      set((state) => {
        const next = {
          // Primary modes (exclusive)
          videoMode: mode === 'video',
          teacherMode: mode === 'teacher',
          scrollVideoMode: mode === 'scroll_video',
          videoMode3: mode === 'video_mode_3',
          flashcardMode: mode === 'flashcard',
          practiceExamMode: mode === 'practice_exam',
          courseBuilderMode: mode === 'course_builder',
          webSearchMode: mode === 'web_search',
          deepResearchMode: mode === 'deep_research',
          thinkMode: mode === 'think',
          graphMode: mode === 'graph',
          codeMode: mode === 'code',
          mcpMode: mode === 'mcp',
          // MCP config cleanup when leaving MCP mode
          selectedMcpTool: mode === 'mcp' ? state.selectedMcpTool : null,
          mcpParameters: mode === 'mcp' ? state.mcpParameters : null,
        } as Partial<ChatState>;
        persistState({ ...state, ...next });
        return next as any;
      });
    },

    createNewConversation: async () => {
      const { userId } = get();
      if (!userId) {
        console.error('Cannot create conversation without a user ID.');
        alert('Error: User not identified. Please refresh and try again.');
        return;
      }

      // Optimistically create the new conversation in the UI
      const tempId = `temp-${generateId()}`;
      const newConversation: Conversation = {
        id: tempId,
        title: 'New Chat',
        messages: [],
        createdAt: new Date(),
        updatedAt: new Date(),
      };

      set(state => ({
        conversations: [newConversation, ...state.conversations],
        activeConversationId: tempId,
        isMobileSidebarOpen: false,
      }));

      try {
        const response = await fetch('/api/session', {
          method: 'POST',
          headers: { 'X-User-ID': userId, 'Content-Type': 'application/json' }
        });
        const data = await response.json();

        if (data.success && data.data && data.data.id) {
          // Update the temporary conversation with the real one from the backend
          set(state => {
            const updatedConversations = state.conversations.map(c =>
              c.id === tempId ? { ...newConversation, id: data.data.id, createdAt: new Date(data.data.created_at), updatedAt: new Date(data.data.created_at) } : c
            );
            return {
              conversations: updatedConversations,
              activeConversationId: data.data.id,
            };
          });
        } else {
          throw new Error(data.message || 'Failed to create new chat session on the server.');
        }
      } catch (err: unknown) {
        const errorMessage = err instanceof Error ? err.message : 'An unknown error occurred.';
        console.error('Error creating new chat session:', err);
        alert(`Error: Could not create a new chat. ${errorMessage}`);
        // Revert the optimistic update
        set(state => ({
          conversations: state.conversations.filter(c => c.id !== tempId),
          activeConversationId: state.conversations.length > 1 ? state.conversations[1].id : null,
        }));
      }
    },

    toggleVideoMode: () => {
      if (get().isLoading) return; // Prevent mode switches while processing
      set((state) => {
        const newState = {
          videoMode: !state.videoMode,
          teacherMode: false,
          scrollVideoMode: false,
          videoMode3: false,
          flashcardMode: false, // Turn off flashcards when toggling video
          practiceExamMode: false, // Turn off practice exam when toggling video
          webSearchMode: false, // Turn off web search when toggling video
          mcpMode: false // Turn off MCP when toggling video
        };
        persistState({ ...state, ...newState });
        return newState;
      });
    },

    toggleVideoMode3: () => {
      if (get().isLoading) return; // Prevent mode switches while processing
      set((state) => {
        const newState = {
          videoMode3: !state.videoMode3,
          videoMode: false,
          teacherMode: false,
          scrollVideoMode: false,
          flashcardMode: false,
          practiceExamMode: false,
          webSearchMode: false,
          mcpMode: false,
        };
        persistState({ ...state, ...newState });
        return newState as any;
      });
    },

    setVideoDepthLevel: (level: string) => {
      set((state) => {
        const newState = { videoDepthLevel: level };
        persistState({ ...state, ...newState });
        return newState;
      });
    },

    setVideoRenderType: (type: 'manim' | 'whiteboard') => {
      set((state) => {
        const newState = { videoRenderType: type };
        persistState({ ...state, ...newState });
        return newState;
      });
    },

    toggleFlashcardMode: () => {
      if (get().isLoading) return; // Prevent mode switches while processing
      set((state) => {
        const newState = {
          flashcardMode: !state.flashcardMode,
          teacherMode: false,
          scrollVideoMode: false,
          videoMode: false, // Turn off video when toggling flashcards
          videoMode3: false,
          practiceExamMode: false, // Turn off practice exam when toggling flashcards
          courseBuilderMode: false, // Turn off course builder when toggling flashcards
          webSearchMode: false, // Turn off web search when toggling flashcards
          mcpMode: false // Turn off MCP when toggling flashcards
        };
        persistState({ ...state, ...newState });
        return newState;
      });
    },

    setLanguage: (lang) => {
      set((state) => {
        const newState = { language: lang };
        persistState({ ...state, ...newState });
        return newState;
      });
    },

    setVideoProgress: (progress, message) => set({ videoProgress: progress, videoProgressMessage: message }),

    finalizeVideoFromProgress: async (sessionId: string) => {
      if (!sessionId) return;
      try {
        const response = await fetch(`/api/video/progress/${encodeURIComponent(sessionId)}`, {
          method: 'GET',
          headers: {
            'Cache-Control': 'no-cache, no-store, must-revalidate',
            Pragma: 'no-cache',
            Expires: '0',
          },
        });
        const json = await response.json().catch(() => ({}));
        const payload: any =
          (json && typeof json === 'object' && ('data' in json ? (json as any).data : json)) || null;

        const result = payload?.result;
        const fatalError = payload?.error;

        set((state) => {
          const convId = sessionId;
          const targetConv = state.conversations.find((c) => c.id === convId);
          if (!targetConv) {
            const nextIds = (state.loadingConversationIds || []).filter((id) => id !== convId);
            return {
              loadingConversationIds: nextIds,
              isLoading: nextIds.length > 0,
              videoProgress: 0,
              videoProgressMessage: fatalError ? String(fatalError) : '',
            } as any;
          }

          const messages = [...(targetConv.messages || [])];
          let updated = false;

          // Course result: update or append course message
          if (result && typeof result === 'object' && result.type === 'course' && result.course) {
            const course = result.course;
            const courseTitle = course.course_title || 'Course';
            for (let i = messages.length - 1; i >= 0; i -= 1) {
              const m: any = messages[i];
              if (m?.role !== 'assistant') continue;
              if (m?.type === 'course' && m?.course) continue; // already has course
              // Last assistant message is the placeholder; attach course
              messages[i] = {
                ...m,
                type: 'course',
                content: `✅ Course created: **${courseTitle}**`,
                course,
              };
              updated = true;
              break;
            }
            if (!updated) {
              messages.push({
                id: generateId(),
                role: 'assistant',
                type: 'course',
                content: `✅ Course created: **${courseTitle}**`,
                timestamp: new Date().toISOString(),
                course,
              } as any);
            }
            const updatedConversation = {
              ...targetConv,
              messages: messages.map((msg: any) => ({
                ...msg,
                timestamp: new Date(msg.timestamp),
              })),
              updatedAt: new Date(),
            } as any;
            const nextIds = (state.loadingConversationIds || []).filter((id) => id !== convId);
            return {
              conversations: state.conversations.map((c) => (c.id === convId ? updatedConversation : c)),
              loadingConversationIds: nextIds,
              isLoading: nextIds.length > 0,
              videoProgress: 0,
              videoProgressMessage: '',
            } as any;
          }

          if (fatalError && payload?.job_type === 'course') {
            for (let i = messages.length - 1; i >= 0; i -= 1) {
              const m: any = messages[i];
              if (m?.role !== 'assistant') continue;
              messages[i] = { ...m, error: true, content: `Course generation failed: ${String(fatalError)}` };
              updated = true;
              break;
            }
            if (!updated) {
              messages.push({
                id: generateId(),
                role: 'assistant',
                error: true,
                content: `Course generation failed: ${String(fatalError)}`,
                timestamp: new Date().toISOString(),
              } as any);
            }
            const updatedConversation = {
              ...targetConv,
              messages: messages.map((msg: any) => ({ ...msg, timestamp: new Date(msg.timestamp) })),
              updatedAt: new Date(),
            } as any;
            const nextIds = (state.loadingConversationIds || []).filter((id) => id !== convId);
            return {
              conversations: state.conversations.map((c) => (c.id === convId ? updatedConversation : c)),
              loadingConversationIds: nextIds,
              isLoading: nextIds.length > 0,
              videoProgress: 0,
              videoProgressMessage: String(fatalError),
            } as any;
          }

          // Find the most recent assistant video message without a video_url
          for (let i = messages.length - 1; i >= 0; i -= 1) {
            const m: any = messages[i];
            if (m?.role !== 'assistant') continue;
            const isVideo = m?.type === 'video' || m?.video_url || m?.layout === 'scroll' || m?.scroll_panels;
            if (!isVideo) continue;
            if (m?.video_url) continue; // already finalized

            if (result && typeof result === 'object') {
              const title = (result.title || m.title || 'Generated Video').toString();
              messages[i] = {
                ...m,
                type: 'video',
                title,
                content: `**${title}**\n\nYour educational video is ready below.`,
                ...(result.video_url && { video_url: result.video_url }),
                ...(result.audio_url && { audio_url: result.audio_url }),
                ...(result.total_duration !== undefined && { duration: result.total_duration }),
                ...(result.layout && { layout: result.layout }),
                ...(result.scroll_panels && { scroll_panels: result.scroll_panels }),
                ...(result.scenes && { scenes: result.scenes }),
                ...(result.teacher_mode !== undefined && { teacher_mode: result.teacher_mode }),
                ...(result.teacher_followup !== undefined && { teacher_followup: result.teacher_followup }),
                ...(result.teacher_scene_checkpoints && { teacher_scene_checkpoints: result.teacher_scene_checkpoints }),
                ...(result.teacher_extended_scene_index !== undefined && { teacher_extended_scene_index: result.teacher_extended_scene_index }),
              };
            } else if (fatalError) {
              messages[i] = {
                ...m,
                error: true,
                content: `I couldn't finish rendering the video: ${String(fatalError)}`,
              };
            }
            updated = true;
            break;
          }

          // If we couldn't find a pending message, append a new assistant message
          if (!updated) {
            if (result && typeof result === 'object') {
              const title = (result.title || 'Generated Video').toString();
              messages.push({
                id: generateId(),
                role: 'assistant',
                type: 'video',
                title,
                content: `**${title}**\n\nYour educational video is ready below.`,
                timestamp: new Date().toISOString(),
                ...(result.video_url && { video_url: result.video_url }),
                ...(result.audio_url && { audio_url: result.audio_url }),
                ...(result.total_duration !== undefined && { duration: result.total_duration }),
                ...(result.layout && { layout: result.layout }),
                ...(result.scroll_panels && { scroll_panels: result.scroll_panels }),
                ...(result.scenes && { scenes: result.scenes }),
                ...(result.teacher_mode !== undefined && { teacher_mode: result.teacher_mode }),
                ...(result.teacher_followup !== undefined && { teacher_followup: result.teacher_followup }),
                ...(result.teacher_scene_checkpoints && { teacher_scene_checkpoints: result.teacher_scene_checkpoints }),
                ...(result.teacher_extended_scene_index !== undefined && { teacher_extended_scene_index: result.teacher_extended_scene_index }),
              } as any);
            } else if (fatalError) {
              messages.push({
                id: generateId(),
                role: 'assistant',
                error: true,
                content: `I couldn't finish rendering the video: ${String(fatalError)}`,
                timestamp: new Date().toISOString(),
              } as any);
            }
          }

          const updatedConversation = {
            ...targetConv,
            messages: messages.map((msg: any) => ({
              ...msg,
              timestamp: new Date(msg.timestamp),
            })),
            updatedAt: new Date(),
          } as any;

          const nextIds = (state.loadingConversationIds || []).filter((id) => id !== convId);
          return {
            conversations: state.conversations.map((c) => (c.id === convId ? updatedConversation : c)),
            loadingConversationIds: nextIds,
            isLoading: nextIds.length > 0,
            videoProgress: 0,
            videoProgressMessage: '',
          } as any;
        });
      } catch (e) {
        set((s) => {
          const nextIds = (s.loadingConversationIds || []).filter((id) => id !== convId);
          return {
            loadingConversationIds: nextIds,
            isLoading: nextIds.length > 0,
            videoProgress: 0,
            videoProgressMessage: '',
          } as any;
        });
      }
    },

    togglePracticeExamMode: () => {
      const { loadingConversationIds, activeConversationId } = get();
      if (activeConversationId && loadingConversationIds?.includes(activeConversationId)) return; // Prevent mode switches while processing
      set((state) => {
        const newState = {
          practiceExamMode: !state.practiceExamMode,
          teacherMode: false,
          scrollVideoMode: false,
          videoMode: false, // Turn off video when toggling practice exam
          videoMode3: false,
          flashcardMode: false, // Turn off flashcards when toggling practice exam
          courseBuilderMode: false, // Turn off course builder when toggling practice exam
          webSearchMode: false, // Turn off web search when toggling practice exam
          mcpMode: false // Turn off MCP when toggling practice exam
        };
        persistState({ ...state, ...newState });
        return newState;
      });
    },

    toggleCourseBuilderMode: () => {
      if (get().isLoading) return; // Prevent mode switches while processing
      set((state) => {
        const newState = {
          courseBuilderMode: !state.courseBuilderMode,
          teacherMode: false,
          scrollVideoMode: false,
          videoMode: false, // Turn off video when toggling course builder
          videoMode3: false,
          flashcardMode: false, // Turn off flashcards when toggling course builder
          practiceExamMode: false, // Turn off practice exam when toggling course builder
          webSearchMode: false, // Turn off web search when toggling course builder
          mcpMode: false // Turn off MCP when toggling course builder
        };
        persistState({ ...state, ...newState });
        return newState;
      });
    },

    toggleWebSearchMode: () => {
      if (get().isLoading) return; // Prevent mode switches while processing
      set((state) => {
        const newState = {
          webSearchMode: !state.webSearchMode,
          teacherMode: false,
          scrollVideoMode: false,
          videoMode: false, // Turn off video when toggling web search
          videoMode3: false,
          flashcardMode: false, // Turn off flashcards when toggling web search
          practiceExamMode: false, // Turn off practice exam when toggling web search
          mcpMode: false // Turn off MCP when toggling web search
        };
        persistState({ ...state, ...newState });
        return newState;
      });
    },

    toggleDeepResearchMode: () => {
      if (get().isLoading) return; // Prevent mode switches while processing
      set((state) => {
        const newState = {
          deepResearchMode: !state.deepResearchMode,
          teacherMode: false,
          scrollVideoMode: false,
          videoMode: false, // Turn off video when toggling deep research
          videoMode3: false,
          flashcardMode: false, // Turn off flashcards when toggling deep research
          practiceExamMode: false, // Turn off practice exam when toggling deep research
          webSearchMode: false, // Turn off web search when toggling deep research
          mcpMode: false // Turn off MCP when toggling deep research
        };
        persistState({ ...state, ...newState });
        return newState;
      });
    },

    setDeepResearchProgress: (progress: number, stage: string, message: string) => {
      set({ deepResearchProgress: progress, deepResearchStage: stage, deepResearchMessage: message });
    },

    toggleMcpMode: () => {
      if (get().isLoading) return; // Prevent mode switches while processing
      set((state) => {
        const newState = {
          mcpMode: !state.mcpMode,
          teacherMode: false,
          scrollVideoMode: false,
          videoMode: false, // Turn off video when toggling MCP
          videoMode3: false,
          flashcardMode: false, // Turn off flashcards when toggling MCP
          practiceExamMode: false, // Turn off practice exam when toggling MCP
          webSearchMode: false // Turn off web search when toggling MCP
        };
        persistState({ ...state, ...newState });
        return newState;
      });
    },

    setSelectedMcpTool: (toolName: string | null) => {
      set((state) => {
        const newState = { selectedMcpTool: toolName };
        persistState({ ...state, ...newState });
        return newState;
      });
    },

    setMcpParameters: (parameters: string | null) => {
      set((state) => {
        const newState = { mcpParameters: parameters };
        persistState({ ...state, ...newState });
        return newState;
      });
    },

    toggleTheme: () => {
      set((state) => {
        const newState = { theme: state.theme === 'light' ? 'dark' as const : 'light' as const };
        persistState({ ...state, ...newState });
        return newState;
      });
    },

    toggleThinkMode: () => {
      if (get().isLoading) return; // Prevent mode switches while processing
      set((state) => {
        const newState = { thinkMode: !state.thinkMode };
        persistState({ ...state, ...newState });
        return newState;
      });
    },

    toggleTeacherMode: () => {
      if (get().isLoading) return;
      set((state) => {
        const newTeacherMode = !state.teacherMode;
        const newState = {
          teacherMode: newTeacherMode,
          videoMode: false,
          scrollVideoMode: false,
          videoMode3: false,
          flashcardMode: false,
          practiceExamMode: false,
          courseBuilderMode: false,
          webSearchMode: false,
          deepResearchMode: false,
          graphMode: false,
          codeMode: false,
          cloneMode: false,
          mcpMode: false,
          agentMode: false,
        };
        persistState({ ...state, ...newState });
        return newState;
      });
    },

    toggleGraphMode: () => {
      if (get().isLoading) return; // Prevent mode switches while processing
      set((state) => {
        const newState = {
          graphMode: !state.graphMode,
          teacherMode: false,
          scrollVideoMode: false,
          codeMode: false
        };
        persistState({ ...state, ...newState });
        return newState;
      });
    },

    toggleCodeMode: () => {
      if (get().isLoading) return; // Prevent mode switches while processing
      set((state) => {
        const newState = {
          codeMode: !state.codeMode,
          teacherMode: false,
          cloneMode: false, // Turn off clone mode if code mode is toggled (whether on or off, safer to reset)
          videoMode: false,
          scrollVideoMode: false,
          videoMode3: false,
          flashcardMode: false,
          practiceExamMode: false,
          webSearchMode: false,
          graphMode: false,
          mcpMode: false
        };
        persistState({ ...state, ...newState });
        return newState;
      });
    },

    toggleCloneMode: () => {
      if (get().isLoading) return;
      set((state) => {
        // Clone mode can only be active if code mode is active
        // But for UX, if user clicks Clone Mode, we probably want to auto-enable Code Mode
        const newCloneMode = !state.cloneMode;

        const newState = {
          cloneMode: newCloneMode,
          teacherMode: false,
          codeMode: newCloneMode ? true : state.codeMode, // Auto-enable code mode if clone mode is turned on
          // Disable other major modes
          videoMode: false,
          scrollVideoMode: false,
          videoMode3: false,
          flashcardMode: false,
          practiceExamMode: false,
          webSearchMode: false,
          graphMode: false,
          mcpMode: false
        };
        persistState({ ...state, ...newState });
        return newState;
      });
    },

    toggleAgentMode: () => {
      if (get().isLoading) return;
      set((state) => {
        const newAgentMode = !state.agentMode;

        const newState = {
          agentMode: newAgentMode,
          teacherMode: false,
          // Disable conflicting modes when agent mode is activated
          videoMode: false,
          scrollVideoMode: false,
          videoMode3: false,
          flashcardMode: false,
          practiceExamMode: false,
          courseBuilderMode: false,
          codeMode: false,
          cloneMode: false,
          graphMode: false,
          mcpMode: false
        };
        persistState({ ...state, ...newState });
        return newState;
      });
    },

    startThinking: (mode: 'normal' | 'think') => {
      set({
        thinkingModeState: mode,
        thinkingTimeline: [],
        thinkingStartedAt: Date.now(),
      });
    },

    appendThinking: (line: string) => {
      if (!line) return;
      set((state) => ({ thinkingTimeline: [...state.thinkingTimeline, line] }));
    },

    setThinkingTimeline: (lines: string[]) => {
      set({
        thinkingTimeline: [...lines],
        thinkingModeState: lines.length ? 'think' : 'none',
      });
    },

    clearThinking: () => {
      set({ thinkingTimeline: [], thinkingModeState: 'none', thinkingStartedAt: null });
    },

    setMainView: (view: 'chat' | 'classroom') => {
      set((state) => {
        const newState = { mainView: view };
        persistState({ ...state, ...newState });
        return newState;
      });
    },

    addMessage: async (message: Omit<Message, 'id' | 'timestamp'>) => {
      const { userId, conversations, activeConversationId } = get();
      let activeConversation = conversations.find(conv => conv.id === activeConversationId);

      // If no active conversation exists, create one
      if (!activeConversation) {
        console.log('No active conversation found, creating new one...');
        try {
          await get().createNewConversation();
          // Get the updated state after creating new conversation
          const updatedState = get();
          activeConversation = updatedState.conversations.find(conv => conv.id === updatedState.activeConversationId);

          if (!activeConversation) {
            console.error('Failed to create new conversation');
            return;
          }
        } catch (error) {
          console.error('Error creating new conversation:', error);
          return;
        }
      }

      // Validate message content
      if (!message.content || message.content.trim() === '') {
        console.error('Cannot send empty message');
        return;
      }

      try {
        // Add user message immediately
        const userMessage = {
          ...message,
          id: generateId(),
          timestamp: new Date().toISOString(),
        };

        // Do not animate user messages (only assistant output uses typewriter reveal)

        const isThinkMode = Boolean(get().thinkMode);

        // In Think Mode, create an assistant "thinking" stub immediately so we can render:
        // - a sleek thinking animation
        // - a dedicated Thought process container underneath
        let assistantMessageId: string | null = null;
        let thinkingStub: any = null;
        if (isThinkMode) {
          assistantMessageId = generateId();
          thinkingStub = {
            id: assistantMessageId,
            role: 'assistant',
            type: 'chat',
            content: '',
            timestamp: new Date().toISOString(),
            think_mode: true,
            is_thinking: true,
          };
        }

        // Generate and persist title from first user message if title is still default
        let shouldUpdateTitle = false;
        let newTitle = '';
        try {
          const currentTitle = activeConversation.title || 'New Chat';
          const isDefault = !currentTitle || /^new chat$/i.test(currentTitle.trim());
          const isFirstUserMessage = activeConversation.messages.filter((m: Message) => m.role === 'user').length === 0;

          if (isDefault && isFirstUserMessage && message.content) {
            newTitle = generateTitleFromMessage(message.content);
            shouldUpdateTitle = Boolean(newTitle && newTitle !== 'New Chat' && newTitle !== currentTitle);

            // Update local state immediately for instant UI feedback
            if (shouldUpdateTitle) {
              activeConversation = { ...activeConversation, title: newTitle };
            }
          }
        } catch (e) {
          console.warn('Failed to generate title:', e);
        }

        const updatedConversation = {
          ...activeConversation,
          messages: [
            ...activeConversation.messages,
            userMessage,
            ...(thinkingStub ? [thinkingStub] : []),
          ],
        };

        set((state: ChatState & { loading: boolean }) => {
          const newState: Partial<ChatState & { loading: boolean }> = {
            conversations: state.conversations.map(conv =>
              conv.id === activeConversationId ? {
                ...updatedConversation,
                messages: updatedConversation.messages.map(msg => ({
                  ...msg,
                  timestamp: new Date(msg.timestamp) // Convert timestamp strings to Date objects
                }))
              } : conv
            ),
            loadingConversationIds: (() => {
              const next = activeConversationId
                ? [...new Set([...(state.loadingConversationIds || []), activeConversationId])]
                : (state.loadingConversationIds || []);
              return next;
            })(),
            isLoading: true,
            ...(assistantMessageId ? { lastAddedMessageId: assistantMessageId } : {}),
          };
          return newState;
        });

        // Persist title to backend asynchronously (don't block the UI)
        if (shouldUpdateTitle && newTitle && activeConversationId) {
          try {
            get().renameConversation(activeConversationId, newTitle);
          } catch (e) {
            console.warn('Failed to persist title to backend:', e);
          }
        }

        // Read UI-detected language (set by ChatGPTLayout) to drive backend behavior
        const detectedLanguage = (typeof window !== 'undefined' && localStorage.getItem('ui-detected-language')) || 'en';

        const inferredFramework = inferCodeFramework(message.content || '');
        const cloneUrl = get().cloneMode ? extractCloneUrl(message.content || '') : null;
        const codeFramework = get().cloneMode ? 'nextjs' : inferredFramework;

        // Prepare request payload (base)
        const payload = {
          message: message.content,  // Backend expects 'message' field
          language: detectedLanguage, // Send detected language to backend
          video_mode: (get().videoMode || get().teacherMode),
          teacher_mode: get().teacherMode,
          scroll_video_mode: get().scrollVideoMode,
          video_mode_3: get().videoMode3,
          depth_level: get().videoDepthLevel,
          flashcard_mode: get().flashcardMode,
          web_search_mode: get().webSearchMode,
          deep_research_mode: get().deepResearchMode,
          practice_exam_mode: get().practiceExamMode,
          course_builder_mode: get().courseBuilderMode,
          think_mode: isThinkMode,
          graph_mode: get().graphMode,
          code_mode: get().codeMode,
          agent_mode: get().agentMode,  // Autonomous screen control mode
          ...(codeFramework ? { code_framework: codeFramework } : {}),
          ...(cloneUrl ? {
            clone_url: cloneUrl,
            clone_exact_capture: true,
            clone_unrestricted: false, // Keep limits reasonable for speed
            clone_prefer_remote_assets: true,
            clone_inline_html: true,
            clone_framework: codeFramework || 'nextjs',
            clone_max_depth: 0,  // Single page only - no crawling
            clone_max_pages: 1,  // Just the target page
            clone_max_assets: 150,  // Essential assets only
            clone_max_total_bytes: 20 * 1024 * 1024,  // 20MB max
            clone_per_file_max_bytes: 5 * 1024 * 1024,  // 5MB per file
            clone_inline_binary_max_bytes: 500 * 1024,  // 500KB for inlined binaries
          } : {}),
          // If in code mode, include previous code for incremental updates
          // First check codeVersions (authoritative source), then fall back to messages
          ...(() => {
            if (get().codeMode && activeConversation) {
              // First, check the codeVersions array (most reliable source)
              const codeVersions = activeConversation.codeVersions || [];
              if (codeVersions.length > 0) {
                const latestVersion = codeVersions[codeVersions.length - 1];
                return {
                  previous_code: latestVersion.code,
                  previous_language: latestVersion.language,
                  previous_files: latestVersion.files
                };
              }

              // Fall back to checking messages for code_sandbox
              const msgs = activeConversation.messages || [];
              for (let i = msgs.length - 1; i >= 0; i--) {
                const m = msgs[i] as any;
                if (m.role === 'assistant' && m.code_sandbox?.code) {
                  return {
                    previous_code: m.code_sandbox.code,
                    previous_language: m.code_sandbox.language,
                    previous_files: m.code_sandbox.files
                  };
                }
              }
            }
            return {};
          })(),
          // Request OpenRouter reasoning tokens (when supported) for the "Thinking" UI.
          // We keep this opt-in to avoid extra token usage/cost on normal chats.
          ...(isThinkMode ? { reasoning: { enabled: true, exclude: false } } : {}),
          // Pass current app theme so backend can pick video background color
          app_theme: get().theme,
          ...(message.image_data && { image_data: message.image_data }),
          ...(message.image_filename && { image_filename: message.image_filename }),
          // Add generic file attachments if present
          ...(message.file_data_base64 && { file_data_base64: message.file_data_base64 }),
          ...(message.file_name && { file_name: message.file_name }),
          ...(message.file_mime && { file_mime: message.file_mime }),
          // Multi-attachment support
          ...(message.attachments && { attachments: message.attachments }),
          ...(message.student_name && { student_name: message.student_name }),
          ...((message as any).teacher_followup && { teacher_followup: true }),
          ...((message as any).teacher_scene_index !== undefined && {
            teacher_scene_index: (message as any).teacher_scene_index
          }),
          ...((message as any).teacher_doubt && { teacher_doubt: (message as any).teacher_doubt }),
          // Only include session_id if we have a valid conversation ID
          // Let backend create its own session if needed
          ...(activeConversationId && { session_id: activeConversationId }),
        };

        // If Think Mode is enabled, show a temporary assistant stub to animate thinking,
        // then fetch the final answer and replace the stub content. No separate 'thoughts' UI.
        let responseData: any = null;
        let content = 'I apologize, but I encountered an issue generating a response.';

        // Think Mode: Use SSE streaming for progressive reasoning display
        if (isThinkMode) {
          try {
            const response = await fetch('/api/generate/stream', {
              method: 'POST',
              headers: getApiHeaders(userId ? { 'X-User-ID': userId } : undefined),
              body: JSON.stringify(payload),
            });

            if (!response.ok) {
              const errorData = await response.json().catch(() => ({}));
              throw new Error(errorData.error || 'Streaming request failed');
            }

            const reader = response.body?.getReader();
            if (!reader) {
              throw new Error('Streaming not supported');
            }

            const decoder = new TextDecoder();
            let reasoningBuffer = '';
            let finalContent = '';
            let thinkingTime = 0;
            let modelUsed = '';

            // Read SSE stream
            while (true) {
              const { done, value } = await reader.read();
              if (done) break;

              const chunk = decoder.decode(value, { stream: true });
              const lines = chunk.split('\n');

              for (const line of lines) {
                if (!line.startsWith('data: ')) continue;
                const dataStr = line.slice(6).trim();
                if (dataStr === '[DONE]') continue;

                try {
                  const event = JSON.parse(dataStr);

                  if (event.type === 'reasoning_chunk') {
                    // Progressive reasoning update
                    reasoningBuffer += event.content;

                    // Update the thinking stub with new reasoning
                    if (assistantMessageId) {
                      set((state) => {
                        const conv = state.conversations.find(c => c.id === activeConversationId);
                        if (!conv) return state;

                        return {
                          ...state,
                          conversations: state.conversations.map(c =>
                            c.id === activeConversationId
                              ? {
                                ...c,
                                messages: c.messages.map(m =>
                                  m.id === assistantMessageId
                                    ? { ...m, reasoning: reasoningBuffer }
                                    : m
                                ),
                              }
                              : c
                          ),
                        };
                      });
                    }
                  } else if (event.type === 'complete') {
                    // Final response
                    finalContent = event.content || '';
                    thinkingTime = event.thinking_time || 0;
                    modelUsed = event.model_used || '';
                    // Final reasoning might have more
                    if (event.reasoning) {
                      reasoningBuffer = event.reasoning;
                    }
                  } else if (event.type === 'error') {
                    throw new Error(event.error || 'Stream error');
                  }
                } catch (parseError) {
                  // Ignore JSON parse errors for partial chunks
                }
              }
            }

            // Build responseData from streamed result
            responseData = {
              type: 'chat',
              content: finalContent,
              reasoning: reasoningBuffer,
              thinking_time: thinkingTime,
              model_used: modelUsed,
            };
            content = finalContent || 'Think mode response generated.';

            console.log('[Think Mode Stream] Complete:', {
              reasoningLength: reasoningBuffer.length,
              contentLength: finalContent.length,
              thinkingTime,
            });

          } catch (streamError) {
            console.warn('[Think Mode Stream] Falling back to non-streaming:', streamError);
            // Fall back to regular request if streaming fails
            const response = await fetch('/api/generate', {
              method: 'POST',
              headers: getApiHeaders(userId ? { 'X-User-ID': userId } : undefined),
              body: JSON.stringify(payload),
            });
            if (!response.ok) {
              const errorData = await response.json().catch(() => ({}));
              throw new Error(errorData.error || 'Request failed');
            }
            const data = await response.json();
            responseData = data.data || data;
            content = responseData.content || 'Think mode response generated.';
          }
        } else {
          // Non-Think Mode: Regular synchronous request
          const response = await fetch('/api/generate', {
            method: 'POST',
            headers: getApiHeaders(userId ? { 'X-User-ID': userId } : undefined),
            body: JSON.stringify(payload),
          });
          if (!response.ok) {
            // Handle different error types
            const errorData = await response.json().catch(() => ({}));
            let errorMessage = 'An error occurred while generating the response.';
            if (response.status === 429) errorMessage = 'Too many requests. Please wait a moment and try again.';
            else if (response.status === 500) errorMessage = 'Server error. Please try again later.';
            else if (response.status === 400) errorMessage = errorData.error || 'Invalid request. Please check your input.';
            else if (errorData.error) errorMessage = errorData.error;
            throw new Error(errorMessage);
          }
          const data = await response.json();
          responseData = data.data || data;
        }

        // Debug logging for think mode reasoning
        if (isThinkMode && responseData) {
          console.log('[Think Mode Debug] Response data:', {
            hasReasoning: !!responseData.reasoning,
            hasReasoningDetails: !!responseData.reasoning_details,
            reasoningLength: responseData.reasoning?.length || 0,
            reasoningPreview: responseData.reasoning?.substring(0, 100) || 'N/A',
            thinkingTime: responseData.thinking_time,
            reasoningTokens: responseData.reasoning_tokens,
          });
        }


        const isAsyncVideo =
          Boolean(
            responseData &&
            responseData.type === 'video' &&
            !responseData.video_url &&
            (responseData.status === 'processing' || responseData.generation_path === 'async_queued')
          );

        if (responseData && responseData.type === 'video') {
          const baseTitle = responseData.title || 'Generated Video';
          if (isAsyncVideo) {
            // Async: job queued/running; keep bubble lightweight and let the loader show live progress.
            content = `**${baseTitle}**\n\nRendering started — you can track progress above. The video will appear here when ready.`;
          } else if (responseData.layout === 'scroll') {
            const panels = Array.isArray(responseData.scroll_panels) ? responseData.scroll_panels : [];
            const preview = panels.slice(0, 4).map((panel: any, idx: number) => {
              const title = (panel?.title || `Section ${idx + 1}`).toString();
              const summary = (panel?.summary || '').toString();
              return summary ? `- ${title}: ${summary}` : `- ${title}`;
            }).join('\n');
            // Show a lightweight textual summary; detailed scripts/code stay inside the video UI
            content = `**${baseTitle} (Scroll Layout)**\n\nYour educational video is ready below.\n\n${preview || ''}`.trim();
          } else {
            // Non-scroll layout: keep assistant bubble concise and let VideoLoadingAnimation/VideoPlayer show details
            content = `**${baseTitle}**\n\nYour educational video is ready below.`;
          }
        } else if (responseData && responseData.type === 'chat') {
          // Handle chat response
          content = responseData.content || 'No response content received.';
        } else if (responseData.type === 'flashcard') {
          // Handle flashcard response
          const fc = responseData.flashcards;
          if (Array.isArray(fc)) {
            content = `**Flashcards for: ${responseData.topic || responseData.title || 'Topic'}**`;
          } else if (fc && Array.isArray(fc.cards)) {
            content = `**Flashcards for: ${responseData.topic || responseData.title || 'Topic'}**`;
          } else {
            content = 'Flashcards generated successfully!';
          }
        } else if (responseData && responseData.type === 'web_search') {
          // Handle web search response
          content = `**Web Search Results for: "${responseData.query}"**`;
          // Text fallback uses sources if present
          const src = responseData.sources;
          if (Array.isArray(src) && src.length > 0) {
            const top = src.slice(0, 5).map((s: any, i: number) => `${i + 1}. ${s.title || 'Untitled'} — ${s.domain || ''}`);
            content += top.length ? `\n\n${top.join('\n')}` : '';
          }
        } else if (responseData && responseData.type === 'practice_exam') {
          // Handle practice exam response: ensure practice_exam object is attached for UI
          const examPayload = {
            exam_title: responseData.exam_title || `Practice Exam: ${responseData.topic || ''}`.trim(),
            questions: Array.isArray(responseData.questions) ? responseData.questions : [],
            passing_score_percentage: responseData.passing_score_percentage ?? 70,
          };
          // Minimal textual content; UI renders rich exam via PracticeExamDisplay
          content = `**Practice Exam: ${examPayload.exam_title}**`;
          // Attach normalized practice_exam object onto responseData for downstream message creation
          (responseData as any).practice_exam = examPayload;
        } else if (responseData && responseData.type === 'course') {
          // Handle course builder response
          const course = responseData.course;
          if (course && course.course_title) {
            content = `✅ Course created: **${course.course_title}**`;
          } else {
            content = '✅ Course created successfully!';
          }
        } else if (responseData && responseData.type === 'graph') {
          // Handle graph response
          content = responseData.message || 'Graph generated successfully!';
        } else if (responseData && responseData.type === 'code') {
          // Handle code sandbox response
          content = responseData.content || 'Code generated successfully!';
          // Auto-track code version for artifact display
          if (responseData.code_sandbox && activeConversationId) {
            const title = message.content?.slice(0, 50) || 'Code Update';
            // Store in responseData for processing after message ID is assigned
            (responseData as any)._shouldTrackCodeVersion = true;
            (responseData as any)._codeVersionTitle = title;
            (responseData as any)._codeVersionFiles = responseData.code_sandbox.files;

            // Auto-open the code sandbox with the generated code
            // For clone mode, enable streaming to show typewriter animation as AI generates files
            try {
              const { useUIStore } = await import('./ui-store');
              const uiStore = useUIStore.getState();
              const hasFiles = responseData.code_sandbox.files && Object.keys(responseData.code_sandbox.files).length > 0;
              const isCloneResult = Boolean(responseData.code_sandbox.framework) && hasFiles;

              // Enable streaming animation for clone results to show file-by-file generation
              if (isCloneResult && hasFiles) {
                // Start with streaming enabled to animate file creation
                uiStore.setCodeSandboxStreaming(true);

                // Animate files appearing one by one
                const files = responseData.code_sandbox.files;
                const fileEntries = Object.entries(files);
                const animatedFiles: { [path: string]: { code: string; language: string } } = {};

                // Set initial empty state
                uiStore.setCodeSandboxFiles({});
                uiStore.setCodeSandboxCode('');
                uiStore.setCodeSandboxLanguage(responseData.code_sandbox.language || 'typescript');
                uiStore.setCodeSandboxPreviewHtml(null);

                // Animate each file appearing with typewriter effect
                for (let i = 0; i < fileEntries.length; i++) {
                  const [path, fileData] = fileEntries[i] as [string, { code: string; language: string }];

                  // Add file to the collection
                  animatedFiles[path] = fileData;

                  // Update the sandbox with current files
                  uiStore.setCodeSandboxFiles({ ...animatedFiles });

                  // Set current file as the main view
                  if (i === 0 || path === 'app/page.tsx') {
                    uiStore.setCodeSandboxCode(fileData.code);
                    uiStore.setCodeSandboxLanguage(fileData.language || 'typescript');
                  }

                  // Small delay between files for visual effect
                  await new Promise(resolve => setTimeout(resolve, 150));
                }

                // Set final preview HTML if available
                if (responseData.code_sandbox.preview_html) {
                  uiStore.setCodeSandboxPreviewHtml(responseData.code_sandbox.preview_html);
                }

                // Streaming complete
                uiStore.setCodeSandboxStreaming(false);
              } else {
                // Non-clone code: show immediately
                uiStore.setCodeSandboxCode(responseData.code_sandbox.code);
                uiStore.setCodeSandboxLanguage(responseData.code_sandbox.language || 'javascript');
                if (responseData.code_sandbox.files) {
                  uiStore.setCodeSandboxFiles(responseData.code_sandbox.files);
                }
                uiStore.setCodeSandboxPreviewHtml(responseData.code_sandbox.preview_html || null);
                uiStore.setCodeSandboxStreaming(false);
              }
            } catch (e) {
              console.warn('Failed to auto-open code sandbox:', e);
            }
          }
        } else if (responseData && responseData.type === 'think') {
          // Handle think mode response
          content = responseData.content || 'Think mode response generated.';
        } else if (responseData.content) {
          // Handle direct content field
          content = responseData.content;
        } else if (typeof responseData === 'string') {
          // Handle string response
          content = responseData;
        }

        // If we created an assistant stub earlier, fill it with the final content instead of adding a new bubble
        let finalConversation;
        if (assistantMessageId) {
          // In think mode: keep is_thinking true if we have reasoning to display first
          // Only set is_thinking to false after reasoning is complete (or if no reasoning)
          const hasReasoning = Boolean(
            responseData.reasoning ||
            (responseData.reasoning_details && (
              Array.isArray(responseData.reasoning_details) ?
                responseData.reasoning_details.length > 0 :
                Object.keys(responseData.reasoning_details || {}).length > 0
            ))
          );

          // Keep thinking state active if we have reasoning to show first
          // The content will be attached but hidden until reasoning completes
          const shouldKeepThinking = isThinkMode && hasReasoning;

          finalConversation = {
            ...updatedConversation,
            messages: updatedConversation.messages.map((m) =>
              m.id === assistantMessageId
                ? ({
                  ...m,
                  content: content,
                  // Keep is_thinking true if we have reasoning to display first
                  is_thinking: shouldKeepThinking,
                  // attach any rich fields to the same message
                  ...(responseData.type && { type: responseData.type }),
                  ...(responseData.video_url && { video_url: responseData.video_url }),
                  ...(responseData.title && { title: responseData.title }),
                  ...(responseData.manim_code && { manim_code: responseData.manim_code }),
                  ...(responseData.script && { script: responseData.script }),
                  ...(responseData.has_audio !== undefined && { has_audio: responseData.has_audio }),
                  ...(responseData.scenes && { scenes: responseData.scenes }),
                  ...(responseData.flashcards && { flashcards: Array.isArray(responseData.flashcards) ? responseData.flashcards : responseData.flashcards.cards }),
                  ...(responseData.questions && { questions: responseData.questions }),
                  ...(responseData.practice_exam && { practice_exam: responseData.practice_exam }),
                  ...(responseData.exam_title && { exam_title: responseData.exam_title }),
                  ...(responseData.course && { course: responseData.course }),
                  // Reasoning tokens/details (for "Thinking" UI)
                  ...(responseData.reasoning && { reasoning: responseData.reasoning }),
                  ...(responseData.reasoning_details && { reasoning_details: responseData.reasoning_details }),
                  ...(responseData.thinking_time !== undefined && { thinking_time: responseData.thinking_time }),
                  ...(responseData.reasoning_tokens !== undefined && { reasoning_tokens: responseData.reasoning_tokens }),
                  // web_search structured fields
                  ...(responseData.query && { query: responseData.query }),
                  ...(responseData.answer && { answer: responseData.answer }),
                  ...(responseData.digest && { digest: responseData.digest }),
                  ...(responseData.clusters && { clusters: responseData.clusters }),
                  ...(responseData.sources && { sources: responseData.sources }),
                  ...(responseData.images && { images: responseData.images }),
                  ...(responseData.videos && { videos: responseData.videos }),
                  ...(responseData.last_updated && { last_updated: responseData.last_updated }),
                  ...(responseData.graph_image && { graph_image: responseData.graph_image }),
                  ...(responseData.type === 'think' && { think_mode: true }),
                  // Scroll video mode fields
                  ...(responseData.layout && { layout: responseData.layout }),
                  ...(responseData.scroll_panels && { scroll_panels: responseData.scroll_panels }),
                  ...(responseData.teacher_mode !== undefined && { teacher_mode: responseData.teacher_mode }),
                  ...(responseData.teacher_followup !== undefined && { teacher_followup: responseData.teacher_followup }),
                  ...(responseData.teacher_scene_checkpoints && { teacher_scene_checkpoints: responseData.teacher_scene_checkpoints }),
                  ...(responseData.teacher_extended_scene_index !== undefined && { teacher_extended_scene_index: responseData.teacher_extended_scene_index }),
                  // Code sandbox fields
                  ...(responseData.code_sandbox && { code_sandbox: responseData.code_sandbox }),
                } as any)
                : m
            ),
          } as any;
          // Keep animation target as the stub
          set({ lastAddedMessageId: assistantMessageId });
        } else {
          // Create assistant message
          const assistantMessage: Message = {
            id: generateId(),
            role: 'assistant',
            content: content,
            timestamp: new Date().toISOString(),
            ...(responseData.type && { type: responseData.type }),
            ...(responseData.video_url && { video_url: responseData.video_url }),
            ...(responseData.title && { title: responseData.title }),
            ...(responseData.manim_code && { manim_code: responseData.manim_code }),
            ...(responseData.script && { script: responseData.script }),
            ...(responseData.has_audio !== undefined && { has_audio: responseData.has_audio }),
            ...(responseData.scenes && { scenes: responseData.scenes }),
            ...(responseData.flashcards && { flashcards: Array.isArray(responseData.flashcards) ? responseData.flashcards : responseData.flashcards.cards }),
            ...(responseData.questions && { questions: responseData.questions }),
            ...(responseData.practice_exam && { practice_exam: responseData.practice_exam }),
            ...(responseData.exam_title && { exam_title: responseData.exam_title }),
            ...(responseData.course && { course: responseData.course }),
            // Reasoning tokens/details (for "Thinking" UI)
            ...(responseData.reasoning && { reasoning: responseData.reasoning }),
            ...(responseData.reasoning_details && { reasoning_details: responseData.reasoning_details }),
            ...(responseData.thinking_time !== undefined && { thinking_time: responseData.thinking_time }),
            ...(responseData.reasoning_tokens !== undefined && { reasoning_tokens: responseData.reasoning_tokens }),
            // web_search structured fields
            ...(responseData.query && { query: responseData.query }),
            ...(responseData.answer && { answer: responseData.answer }),
            ...(responseData.digest && { digest: responseData.digest }),
            ...(responseData.clusters && { clusters: responseData.clusters }),
            ...(responseData.sources && { sources: responseData.sources }),
            ...(responseData.images && { images: responseData.images }),
            ...(responseData.videos && { videos: responseData.videos }),
            ...(responseData.last_updated && { last_updated: responseData.last_updated }),
            // graph image from graph responses
            ...(responseData.graph_image && { graph_image: responseData.graph_image }),
            ...(responseData.type === 'think' && { think_mode: true }),
            // Scroll video mode fields
            ...(responseData.layout && { layout: responseData.layout }),
            ...(responseData.scroll_panels && { scroll_panels: responseData.scroll_panels }),
            ...(responseData.teacher_mode !== undefined && { teacher_mode: responseData.teacher_mode }),
            ...(responseData.teacher_followup !== undefined && { teacher_followup: responseData.teacher_followup }),
            ...(responseData.teacher_scene_checkpoints && { teacher_scene_checkpoints: responseData.teacher_scene_checkpoints }),
            ...(responseData.teacher_extended_scene_index !== undefined && { teacher_extended_scene_index: responseData.teacher_extended_scene_index }),
            // Code sandbox fields
            ...(responseData.code_sandbox && { code_sandbox: responseData.code_sandbox }),
            // when graph, carry equation text for client-side parsing
            ...(responseData.type === 'graph' && responseData.message ? { content: responseData.message } : {}),
          };
          // If backend returned message_id for graph, swap the temporary id to the real one
          if ((responseData as any).message_id) {
            assistantMessage.id = String((responseData as any).message_id);
          }
          // Store last added message ID for animation
          set({ lastAddedMessageId: assistantMessage.id });
          // Add assistant message to conversation
          finalConversation = {
            ...updatedConversation,
            messages: [...updatedConversation.messages, assistantMessage],
          };
        }

        // Title was already generated and persisted when user message was added

        // If this was a video generation, let the VideoLoadingAnimation drive completion.
        // Do NOT force progress to 100% here; rely on backend /api/video-progress heartbeat or animation simulation.
        if (get().videoMode || get().teacherMode || get().scrollVideoMode || get().videoMode3) {
          set((state) => {
            // Find current conversation to preserve code versions
            const currentConv = state.conversations.find(c => c.id === activeConversationId);
            const newState: Partial<ChatState & { loading: boolean }> = {
              conversations: state.conversations.map(conv =>
                conv.id === activeConversationId ? {
                  ...finalConversation,
                  // Preserve codeVersions from state so they don't get overwritten
                  codeVersions: currentConv?.codeVersions || finalConversation.codeVersions || [],
                  codeRequestCount: currentConv?.codeRequestCount || finalConversation.codeRequestCount || 0,
                  messages: finalConversation.messages.map((msg: Message) => ({
                    ...msg,
                    timestamp: new Date(msg.timestamp)
                  }))
                } : conv
              ),
              // Async videos: keep loading until finalizeVideoFromProgress. Non-video: clear loading for this conv.
              ...(isAsyncVideo ? {} : (() => {
                const nextIds = (state.loadingConversationIds || []).filter((id) => id !== activeConversationId);
                return { loadingConversationIds: nextIds, isLoading: nextIds.length > 0 };
              })()),
            };
            return newState;
          });
        } else {
          // Non-video generation, update immediately
          set((state) => {
            // Find current conversation to preserve code versions
            const currentConv = state.conversations.find(c => c.id === activeConversationId);
            const newState: Partial<ChatState & { loading: boolean }> = {
              conversations: state.conversations.map(conv =>
                conv.id === activeConversationId ? {
                  ...finalConversation,
                  // Preserve codeVersions from state so they don't get overwritten
                  codeVersions: currentConv?.codeVersions || finalConversation.codeVersions || [],
                  codeRequestCount: currentConv?.codeRequestCount || finalConversation.codeRequestCount || 0,
                  messages: finalConversation.messages.map((msg: Message) => ({
                    ...msg,
                    timestamp: new Date(msg.timestamp)
                  }))
                } : conv
              ),
              loadingConversationIds: (() => {
                const next = (state.loadingConversationIds || []).filter((id) => id !== activeConversationId);
                return next;
              })(),
              isLoading: (() => {
                const next = (state.loadingConversationIds || []).filter((id) => id !== activeConversationId);
                return next.length > 0;
              })(),
              videoProgress: 0,
              videoProgressMessage: '',
            };
            return newState;
          });
        }

        // Auto-track code version for artifact display AFTER final state is set
        // This ensures the version is added and not overwritten
        if ((responseData as any)._shouldTrackCodeVersion && responseData.code_sandbox) {
          const messageId = assistantMessageId ||
            (finalConversation?.messages?.[finalConversation.messages.length - 1]?.id) ||
            generateId();
          const title = (responseData as any)._codeVersionTitle || 'Code Update';
          const files = (responseData as any)._codeVersionFiles || responseData.code_sandbox.files;
          get().addCodeVersion(
            title,
            responseData.code_sandbox.code,
            responseData.code_sandbox.language,
            messageId,
            files,
            responseData.code_sandbox.preview_html || null,
            responseData.code_sandbox.framework
          );
        }

      } catch (error) {
        console.error('Error in addMessage:', error);

        // Better error message extraction
        let errorMessage = 'Unknown error';
        if (error instanceof Error) {
          errorMessage = error.message;
        } else if (typeof error === 'string') {
          errorMessage = error;
        } else if (error && typeof error === 'object') {
          errorMessage = JSON.stringify(error);
        }

        // Create error message for user
        const errorMessageObj: Message = {
          id: generateId(),
          role: 'assistant',
          content: `I apologize, but I encountered an error: ${errorMessage}. Please try again.`,
          timestamp: new Date(),
          error: true,
        };

        // Store last added message ID for animation
        set({ lastAddedMessageId: errorMessageObj.id });

        // Add error message to conversation
        const currentConversation = get().conversations.find(conv => conv.id === activeConversationId);
        if (currentConversation) {
          const updatedConversation = {
            ...currentConversation,
            messages: [...currentConversation.messages, errorMessageObj],
          };

          set(state => {
            const nextIds = (state.loadingConversationIds || []).filter((id) => id !== activeConversationId);
            return {
              conversations: state.conversations.map(conv =>
                conv.id === activeConversationId ? updatedConversation : conv
              ),
              loadingConversationIds: nextIds,
              isLoading: nextIds.length > 0,
              videoProgress: 0,
              videoProgressMessage: 'Error occurred during generation',
            };
          });
        }
      }
    },

    editMessageAndResend: async (messageId: string, newContent: string) => {
      const { activeConversationId, conversations, userId } = get();
      if (!activeConversationId) return;
      if (!newContent || !newContent.trim()) return;

      // Locate conversation and target message
      const conv = conversations.find(c => c.id === activeConversationId);
      if (!conv) return;
      const idx = conv.messages.findIndex(m => String(m.id) === String(messageId));
      if (idx === -1) return;
      const target = conv.messages[idx];
      if (target.role !== 'user') return;

      // Update the message content and truncate following messages
      const updatedTarget: Message = {
        ...target,
        content: newContent.trim(),
      } as Message;
      const truncatedMessages = conv.messages.slice(0, idx + 1);
      truncatedMessages[idx] = updatedTarget;

      // Optimistically update UI and set loading
      set((state) => {
        const nextIds = [...new Set([...(state.loadingConversationIds || []), activeConversationId])];
        return {
          conversations: state.conversations.map(c => c.id === activeConversationId ? {
            ...c,
            messages: truncatedMessages,
          } : c),
          loadingConversationIds: nextIds,
          isLoading: true,
          videoProgress: 0,
          videoProgressMessage: '',
        };
      });

      // Build payload mirroring addMessage
      try {
        const detectedLanguage = (typeof window !== 'undefined' && localStorage.getItem('ui-detected-language')) || 'en';
        const payload: any = {
          message: newContent.trim(),
          language: detectedLanguage,
          video_mode: (get().videoMode || get().teacherMode),
          teacher_mode: get().teacherMode,
          video_mode_3: get().videoMode3,
          depth_level: get().videoDepthLevel,
          flashcard_mode: get().flashcardMode,
          web_search_mode: get().webSearchMode,
          deep_research_mode: get().deepResearchMode,
          practice_exam_mode: get().practiceExamMode,
          course_builder_mode: get().courseBuilderMode,
          think_mode: get().thinkMode,
          graph_mode: get().graphMode,
          ...(get().thinkMode ? { reasoning: { enabled: true, exclude: false } } : {}),
          app_theme: get().theme,
          session_id: activeConversationId,
        };
        // Preserve attachments from the original message if any
        if ((target as any).image_data) payload.image_data = (target as any).image_data;
        if ((target as any).image_filename) payload.image_filename = (target as any).image_filename;
        if ((target as any).file_data_base64) payload.file_data_base64 = (target as any).file_data_base64;
        if ((target as any).file_name) payload.file_name = (target as any).file_name;
        if ((target as any).file_mime) payload.file_mime = (target as any).file_mime;

        // Request generation from backend
        const response = await fetch('/api/generate', {
          method: 'POST',
          headers: getApiHeaders(userId ? { 'X-User-ID': userId } : undefined),
          body: JSON.stringify(payload),
        });
        if (!response.ok) {
          const errorData = await response.json().catch(() => ({}));
          let errorMessage = 'An error occurred while generating the response.';
          if (response.status === 429) errorMessage = 'Too many requests. Please wait a moment and try again.';
          else if (response.status === 500) errorMessage = 'Server error. Please try again later.';
          else if (response.status === 400) errorMessage = errorData.error || 'Invalid request. Please check your input.';
          else if (errorData.error) errorMessage = errorData.error;
          throw new Error(errorMessage);
        }
        const data = await response.json();
        const responseData = data.data || data;

        // Normalize assistant content (mirror logic from addMessage)
        let content = 'I apologize, but I encountered an issue generating a response.';
        if (responseData && responseData.type === 'video') {
          const baseTitle = responseData.title || 'Generated Video';
          if (responseData.layout === 'scroll') {
            const panels = Array.isArray(responseData.scroll_panels) ? responseData.scroll_panels : [];
            const preview = panels.slice(0, 4).map((panel: any, idx: number) => {
              const title = (panel?.title || `Section ${idx + 1}`).toString();
              const summary = (panel?.summary || '').toString();
              return summary ? `- ${title}: ${summary}` : `- ${title}`;
            }).join('\n');
            content = `**${baseTitle} (Scroll Layout)**\n\nYour educational video is ready below.\n\n${preview || ''}`.trim();
          } else {
            content = `**${baseTitle}**\n\nYour educational video is ready below.`;
          }
        } else if (responseData && responseData.type === 'chat') {
          content = responseData.content || 'No response content received.';
        } else if (responseData.type === 'flashcard') {
          const fc = responseData.flashcards;
          if (Array.isArray(fc)) {
            content = `**Flashcards for: ${responseData.topic || responseData.title || 'Topic'}**`;
          } else if (fc && Array.isArray(fc.cards)) {
            content = `**Flashcards for: ${responseData.topic || responseData.title || 'Topic'}**`;
          } else {
            content = 'Flashcards generated successfully!';
          }
        } else if (responseData && responseData.type === 'web_search') {
          content = `**Web Search Results for: "${responseData.query}"**`;
          const src = responseData.sources;
          if (Array.isArray(src) && src.length > 0) {
            const top = src.slice(0, 5).map((s: any, i: number) => `${i + 1}. ${s.title || 'Untitled'} — ${s.domain || ''}`);
            content += top.length ? `\n\n${top.join('\n')}` : '';
          }
        } else if (responseData && responseData.type === 'practice_exam') {
          const examPayload = {
            exam_title: responseData.exam_title || `Practice Exam: ${responseData.topic || ''}`.trim(),
            questions: Array.isArray(responseData.questions) ? responseData.questions : [],
            passing_score_percentage: responseData.passing_score_percentage ?? 70,
          };
          content = `**Practice Exam: ${examPayload.exam_title}**`;
          (responseData as any).practice_exam = examPayload;
        } else if (responseData && responseData.type === 'course') {
          // Handle course builder response
          const course = responseData.course;
          if (course && course.course_title) {
            content = `✅ Course created: **${course.course_title}**`;
          } else {
            content = '✅ Course created successfully!';
          }
        } else if (responseData && responseData.type === 'graph') {
          content = responseData.message || 'Graph generated successfully!';
        } else if (responseData && responseData.content) {
          content = responseData.content;
        } else if (typeof responseData === 'string') {
          content = responseData;
        }

        // Create assistant message
        const assistantMessage: Message = {
          id: generateId(),
          role: 'assistant',
          content,
          timestamp: new Date().toISOString(),
          ...(responseData.type && { type: responseData.type }),
          ...(responseData.video_url && { video_url: responseData.video_url }),
          ...(responseData.title && { title: responseData.title }),
          ...(responseData.manim_code && { manim_code: responseData.manim_code }),
          ...(responseData.script && { script: responseData.script }),
          ...(responseData.has_audio !== undefined && { has_audio: responseData.has_audio }),
          ...(responseData.scenes && { scenes: responseData.scenes }),
          ...(responseData.teacher_mode !== undefined && { teacher_mode: responseData.teacher_mode }),
          ...(responseData.teacher_followup !== undefined && { teacher_followup: responseData.teacher_followup }),
          ...(responseData.teacher_scene_checkpoints && { teacher_scene_checkpoints: responseData.teacher_scene_checkpoints }),
          ...(responseData.teacher_extended_scene_index !== undefined && { teacher_extended_scene_index: responseData.teacher_extended_scene_index }),
          ...(responseData.flashcards && { flashcards: Array.isArray(responseData.flashcards) ? responseData.flashcards : responseData.flashcards.cards }),
          ...(responseData.questions && { questions: responseData.questions }),
          ...(responseData.practice_exam && { practice_exam: responseData.practice_exam }),
          ...(responseData.exam_title && { exam_title: responseData.exam_title }),
          ...(responseData.course && { course: responseData.course }),
          ...(responseData.reasoning && { reasoning: responseData.reasoning }),
          ...(responseData.reasoning_details && { reasoning_details: responseData.reasoning_details }),
          ...(responseData.thinking_time !== undefined && { thinking_time: responseData.thinking_time }),
          ...(responseData.reasoning_tokens !== undefined && { reasoning_tokens: responseData.reasoning_tokens }),
          ...(responseData.digest && { digest: responseData.digest }),
          ...(responseData.clusters && { clusters: responseData.clusters }),
          ...(responseData.sources && { sources: responseData.sources }),
          ...(responseData.last_updated && { last_updated: responseData.last_updated }),
          ...(responseData.query && { query: responseData.query }),
          ...(responseData.answer && { answer: responseData.answer }),
          ...(responseData.images && { images: responseData.images }),
          ...(responseData.videos && { videos: responseData.videos }),
          ...(responseData.graph_image && { graph_image: responseData.graph_image }),
          ...(responseData.type === 'think' && { think_mode: true }),
          ...(responseData.type === 'graph' && responseData.message ? { content: responseData.message } : {}),
        } as any;

        // Append assistant message and finalize
        const finalMessages = [...truncatedMessages, assistantMessage];
        set((state) => {
          const nextIds = (state.loadingConversationIds || []).filter((id) => id !== activeConversationId);
          return {
            conversations: state.conversations.map(c => c.id === activeConversationId ? {
              ...c,
              messages: finalMessages.map(msg => ({
                ...msg,
                timestamp: new Date(msg.timestamp as any),
              })),
            } : c),
            loadingConversationIds: nextIds,
            isLoading: nextIds.length > 0,
            videoProgress: 0,
            videoProgressMessage: '',
            lastAddedMessageId: assistantMessage.id,
          };
        });
      } catch (error) {
        console.error('Error in editMessageAndResend:', error);
        const errorMessageObj: Message = {
          id: generateId(),
          role: 'assistant',
          content: `I apologize, but I encountered an error while regenerating. Please try again.`,
          timestamp: new Date(),
          error: true,
        } as any;
        set((state) => {
          const nextIds = (state.loadingConversationIds || []).filter((id) => id !== activeConversationId);
          return {
            conversations: state.conversations.map(c => c.id === activeConversationId ? {
              ...c,
              messages: [...(c.messages || []), errorMessageObj],
            } : c),
            loadingConversationIds: nextIds,
            isLoading: nextIds.length > 0,
            videoProgress: 0,
            videoProgressMessage: 'Error during regeneration',
            lastAddedMessageId: errorMessageObj.id,
          };
        });
      }
    },

    regenerateResponse: async (assistantMessageId: string) => {
      const { activeConversationId, conversations, userId } = get();
      if (!activeConversationId) return;

      // Locate conversation and target assistant message
      const conv = conversations.find(c => c.id === activeConversationId);
      if (!conv) return;
      const assistantIdx = conv.messages.findIndex(m => String(m.id) === String(assistantMessageId));
      if (assistantIdx === -1) return;
      const assistantMessage = conv.messages[assistantIdx];
      if (assistantMessage.role !== 'assistant') return;

      // Find the previous user message that prompted this assistant response
      let userMessage: Message | null = null;
      let userIdx = -1;
      for (let i = assistantIdx - 1; i >= 0; i--) {
        if (conv.messages[i].role === 'user') {
          userMessage = conv.messages[i];
          userIdx = i;
          break;
        }
      }

      if (!userMessage || userIdx === -1) {
        console.error('Cannot regenerate: no previous user message found');
        return;
      }

      // Truncate messages up to and including the assistant message (remove assistant and any messages after it)
      const truncatedMessages = conv.messages.slice(0, assistantIdx);

      // Optimistically update UI
      set((state) => ({
        conversations: state.conversations.map(c => c.id === activeConversationId ? {
          ...c,
          messages: truncatedMessages,
        } : c),
        isLoading: true,
        videoProgress: 0,
        videoProgressMessage: '',
      }));

      // Resend the user message to regenerate the assistant response
      try {
        const detectedLanguage = (typeof window !== 'undefined' && localStorage.getItem('ui-detected-language')) || 'en';

        // Prepare the payload with the user message content and current mode settings
        const payload: any = {
          message: userMessage.content.trim(),
          language: detectedLanguage,
          video_mode: (get().videoMode || get().teacherMode),
          teacher_mode: get().teacherMode,
          scroll_video_mode: get().scrollVideoMode,
          video_mode_3: get().videoMode3,
          depth_level: get().videoDepthLevel,
          flashcard_mode: get().flashcardMode,
          web_search_mode: get().webSearchMode,
          deep_research_mode: get().deepResearchMode,
          practice_exam_mode: get().practiceExamMode,
          course_builder_mode: get().courseBuilderMode,
          think_mode: get().thinkMode,
          graph_mode: get().graphMode,
          ...(get().thinkMode ? { reasoning: { enabled: true, exclude: false } } : {}),
          app_theme: get().theme,
          session_id: activeConversationId,
        };

        // Preserve attachments from the original user message if any
        if ((userMessage as any).image_data) payload.image_data = (userMessage as any).image_data;
        if ((userMessage as any).image_filename) payload.image_filename = (userMessage as any).image_filename;
        if ((userMessage as any).file_data_base64) payload.file_data_base64 = (userMessage as any).file_data_base64;
        if ((userMessage as any).file_name) payload.file_name = (userMessage as any).file_name;
        if ((userMessage as any).file_mime) payload.file_mime = (userMessage as any).file_mime;
        if ((userMessage as any).attachments) payload.attachments = (userMessage as any).attachments;

        // Request regeneration from backend
        const response = await fetch('/api/generate', {
          method: 'POST',
          headers: getApiHeaders(userId ? { 'X-User-ID': userId } : undefined),
          body: JSON.stringify(payload),
        });

        if (!response.ok) {
          const errorData = await response.json().catch(() => ({}));
          throw new Error(errorData.error || 'Failed to regenerate response');
        }

        const data = await response.json();
        const responseData = data.data || data;

        // Process response similar to addMessage
        const isThinkMode = Boolean(get().thinkMode);
        let newAssistantMessageId: string | null = null;
        let thinkingStub: any = null;
        if (isThinkMode) {
          newAssistantMessageId = generateId();
          thinkingStub = {
            id: newAssistantMessageId,
            role: 'assistant',
            type: 'chat',
            content: '',
            timestamp: new Date().toISOString(),
            think_mode: true,
            is_thinking: true,
          };
        }

        // Process response content (similar to addMessage logic)
        let content = 'I apologize, but I encountered an issue generating a response.';
        if (responseData && responseData.type === 'video') {
          const baseTitle = responseData.title || 'Generated Video';
          const isAsyncVideo = Boolean(
            responseData &&
            responseData.type === 'video' &&
            !responseData.video_url &&
            (responseData.status === 'processing' || responseData.generation_path === 'async_queued')
          );
          if (isAsyncVideo) {
            content = `**${baseTitle}**\n\nRendering started — you can track progress above. The video will appear here when ready.`;
          } else if (responseData.layout === 'scroll') {
            const panels = Array.isArray(responseData.scroll_panels) ? responseData.scroll_panels : [];
            const preview = panels.slice(0, 4).map((panel: any, idx: number) => {
              const title = (panel?.title || `Section ${idx + 1}`).toString();
              const summary = (panel?.summary || '').toString();
              return summary ? `- ${title}: ${summary}` : `- ${title}`;
            }).join('\n');
            content = `**${baseTitle} (Scroll Layout)**\n\nYour educational video is ready below.\n\n${preview || ''}`.trim();
          } else {
            content = `**${baseTitle}**\n\nYour educational video is ready below.`;
          }
        } else if (responseData && responseData.type === 'chat') {
          content = responseData.content || 'No response content received.';
        } else if (responseData.type === 'flashcard') {
          const fc = responseData.flashcards;
          if (Array.isArray(fc)) {
            content = `**Flashcards for: ${responseData.topic || responseData.title || 'Topic'}**`;
          } else if (fc && Array.isArray(fc.cards)) {
            content = `**Flashcards for: ${responseData.topic || responseData.title || 'Topic'}**`;
          } else {
            content = 'Flashcards generated successfully!';
          }
        } else if (responseData && responseData.type === 'web_search') {
          content = `**Web Search Results for: "${responseData.query}"**`;
          const src = responseData.sources;
          if (Array.isArray(src) && src.length > 0) {
            const top = src.slice(0, 5).map((s: any, i: number) => `${i + 1}. ${s.title || 'Untitled'} — ${s.domain || ''}`);
            content += top.length ? `\n\n${top.join('\n')}` : '';
          }
        } else if (responseData && responseData.type === 'practice_exam') {
          const examPayload = {
            exam_title: responseData.exam_title || `Practice Exam: ${responseData.topic || ''}`.trim(),
            questions: Array.isArray(responseData.questions) ? responseData.questions : [],
            passing_score_percentage: responseData.passing_score_percentage ?? 70,
          };
          content = `**Practice Exam: ${examPayload.exam_title}**`;
          (responseData as any).practice_exam = examPayload;
        } else if (responseData && responseData.type === 'course') {
          const course = responseData.course;
          if (course && course.course_title) {
            content = `✅ Course created: **${course.course_title}**`;
          } else {
            content = '✅ Course created successfully!';
          }
        } else if (responseData && responseData.type === 'graph') {
          content = responseData.message || 'Graph generated successfully!';
        } else if (responseData && responseData.type === 'think') {
          content = responseData.content || 'Think mode response generated.';
        } else if (responseData.content) {
          content = responseData.content;
        } else if (typeof responseData === 'string') {
          content = responseData;
        }

        // Create assistant message
        let finalAssistantMessageId: string;
        if (thinkingStub) {
          finalAssistantMessageId = newAssistantMessageId!;
        } else {
          finalAssistantMessageId = generateId();
        }
        const hasReasoning = Boolean(
          responseData.reasoning ||
          (responseData.reasoning_details && (
            Array.isArray(responseData.reasoning_details) ?
              responseData.reasoning_details.length > 0 :
              Object.keys(responseData.reasoning_details || {}).length > 0
          ))
        );
        const shouldKeepThinking = isThinkMode && hasReasoning;

        const assistantMessage: Message = {
          id: finalAssistantMessageId,
          role: 'assistant',
          content: content,
          timestamp: new Date(),
          type: responseData.type || 'chat',
          ...(responseData.video_url && { video_url: responseData.video_url }),
          ...(responseData.title && { title: responseData.title }),
          ...(responseData.manim_code && { manim_code: responseData.manim_code }),
          ...(responseData.layout && { layout: responseData.layout }),
          ...(responseData.scroll_panels && { scroll_panels: responseData.scroll_panels }),
          ...(responseData.teacher_mode !== undefined && { teacher_mode: responseData.teacher_mode }),
          ...(responseData.teacher_followup !== undefined && { teacher_followup: responseData.teacher_followup }),
          ...(responseData.teacher_scene_checkpoints && { teacher_scene_checkpoints: responseData.teacher_scene_checkpoints }),
          ...(responseData.teacher_extended_scene_index !== undefined && { teacher_extended_scene_index: responseData.teacher_extended_scene_index }),
          ...(responseData.flashcards && { flashcards: responseData.flashcards }),
          ...(responseData.exam_title && { exam_title: responseData.exam_title }),
          ...(responseData.questions && { questions: responseData.questions }),
          ...(responseData.practice_exam && { practice_exam: responseData.practice_exam }),
          ...(responseData.graph_image && { graph_image: responseData.graph_image }),
          ...(responseData.sources && { sources: responseData.sources }),
          ...(responseData.query && { query: responseData.query }),
          ...(responseData.answer && { answer: responseData.answer }),
          ...(isThinkMode && { think_mode: true }),
          ...(shouldKeepThinking && { is_thinking: true }),
          ...(responseData.reasoning && { reasoning: responseData.reasoning }),
          ...(responseData.reasoning_details && { reasoning_details: responseData.reasoning_details }),
          ...(responseData.thinking_time && { thinking_time: responseData.thinking_time }),
          ...(responseData.reasoning_tokens && { reasoning_tokens: responseData.reasoning_tokens }),
          metadata: responseData.metadata || {},
        } as any;

        // Update conversation with new assistant message
        // If we had a thinking stub, add it first, then update it
        let updatedMessages: Message[];
        if (thinkingStub) {
          // In think mode: add stub first, then replace with actual message
          updatedMessages = [...truncatedMessages, thinkingStub as Message];
          // Update the stub with actual content
          updatedMessages = updatedMessages.map(m =>
            m.id === finalAssistantMessageId ? assistantMessage : m
          );
        } else {
          updatedMessages = [...truncatedMessages, assistantMessage];
        }
        set((state) => {
          const nextIds = (state.loadingConversationIds || []).filter((id) => id !== activeConversationId);
          return {
            conversations: state.conversations.map(c => c.id === activeConversationId ? {
              ...c,
              messages: updatedMessages.map(msg => ({
                ...msg,
                timestamp: new Date(msg.timestamp as any),
              })),
            } : c),
            loadingConversationIds: nextIds,
            isLoading: nextIds.length > 0,
            videoProgress: 0,
            videoProgressMessage: '',
            lastAddedMessageId: finalAssistantMessageId,
          };
        });
      } catch (error) {
        console.error('Error in regenerateResponse:', error);
        const errorMessageObj: Message = {
          id: generateId(),
          role: 'assistant',
          content: `I apologize, but I encountered an error while regenerating. Please try again.`,
          timestamp: new Date(),
          error: true,
        } as any;
        set((state) => {
          const nextIds = (state.loadingConversationIds || []).filter((id) => id !== activeConversationId);
          return {
            conversations: state.conversations.map(c => c.id === activeConversationId ? {
              ...c,
              messages: [...truncatedMessages, errorMessageObj],
            } : c),
            loadingConversationIds: nextIds,
            isLoading: nextIds.length > 0,
            videoProgress: 0,
            videoProgressMessage: 'Error during regeneration',
            lastAddedMessageId: errorMessageObj.id,
          };
        });
      }
    },

    deleteConversation: async (id) => {
      // Delete from backend first
      try {
        const userId = get().userId;
        await fetch(`/api/conversations/${id}`, {
          method: 'DELETE',
          headers: {
            'Content-Type': 'application/json',
            'Cache-Control': 'no-cache, no-store, must-revalidate',
            'Pragma': 'no-cache',
            'Expires': '0',
            ...(userId && { 'X-User-ID': userId })
          }
        });

        // Force reload conversations from backend to ensure UI is updated
        await get().loadConversationsFromBackend(true);
        return; // Exit early since loadConversationsFromBackend handles state update
      } catch (error) {
        console.error('Failed to delete conversation from backend:', error);
      }

      set((state) => {
        const updatedConversations = state.conversations.filter((conv) => conv.id !== id);

        // If we deleted the active conversation, set the first available as active
        let activeId = state.activeConversationId;
        if (activeId === id) {
          activeId = updatedConversations.length > 0 ? updatedConversations[0].id : null;
        }

        // If no conversations left, do not auto-create; leave state empty until user creates a new chat
        if (updatedConversations.length === 0) {
          return {
            conversations: [],
            activeConversationId: null,
          };
        }

        return {
          conversations: updatedConversations,
          activeConversationId: activeId,
        };
      });
    },

    clearConversations: async () => {
      // Clear local state only; do not auto-create a new conversation
      set({
        conversations: [],
        activeConversationId: null,
      });
    },

    deleteAllConversations: async () => {
      try {
        const userId = get().userId;
        if (!userId) {
          console.error('No userId set for deleteAllConversations');
          return;
        }
        const response = await fetch('/api/conversations', {
          method: 'DELETE',
          headers: {
            'Content-Type': 'application/json',
            'Cache-Control': 'no-cache, no-store, must-revalidate',
            'Pragma': 'no-cache',
            'Expires': '0',
            ...(userId && { 'X-User-ID': userId })
          }
        });
        if (!response.ok) {
          const errorData = await response.json().catch(() => ({}));
          throw new Error(errorData.error || 'Failed to delete all conversations.');
        }
        await get().loadConversationsFromBackend(true);
      } catch (error) {
        console.error('Failed to delete all conversations from backend:', error);
      }
    },

    toggleMobileSidebar: () => {
      set((state) => ({
        isMobileSidebarOpen: !state.isMobileSidebarOpen,
      }));
    },

    setIsStudyMaterialsSidebarOpen: (open: boolean) => {
      set({ isStudyMaterialsSidebarOpen: open });
    },

    setStudyMaterialsSidebarWidth: (width: number) => {
      set({ studyMaterialsSidebarWidth: Math.max(300, Math.min(800, width)) });
    },

    // Code versioning and capacity functions
    addCodeVersion: (
      title: string,
      code: string,
      language: string,
      messageId: string,
      files?: { [path: string]: { code: string; language: string } },
      previewHtml?: string | null,
      framework?: string
    ) => {
      set((state) => {
        const convId = state.activeConversationId;
        if (!convId) return {};

        const targetConv = state.conversations.find(c => c.id === convId);
        if (!targetConv) return {};

        const existingVersions = targetConv.codeVersions || [];
        const newVersion: CodeVersion = {
          version: existingVersions.length + 1,
          title,
          code,
          language,
          timestamp: new Date(),
          messageId,
          files: files || { 'index.html': { code, language } },
          preview_html: previewHtml || undefined,
          framework: framework || undefined
        };

        const updatedConversation = {
          ...targetConv,
          codeVersions: [...existingVersions, newVersion],
          codeRequestCount: (targetConv.codeRequestCount || 0) + 1,
          maxCodeRequests: targetConv.maxCodeRequests || 7,
          updatedAt: new Date()
        };

        return {
          conversations: state.conversations.map(c =>
            c.id === convId ? updatedConversation : c
          )
        };
      });
    },

    branchCodeConversation: (version: number) => {
      const state = get();
      const convId = state.activeConversationId;
      if (!convId) return;

      const sourceConv = state.conversations.find(c => c.id === convId);
      if (!sourceConv || !sourceConv.codeVersions) return;

      const versionToBranch = sourceConv.codeVersions.find(v => v.version === version);
      if (!versionToBranch) return;

      // Create a new conversation with the branched code
      const tempId = `temp-${generateId()}`;
      const newConversation: Conversation = {
        id: tempId,
        title: `Branch: ${versionToBranch.title}`,
        messages: [],
        createdAt: new Date(),
        updatedAt: new Date(),
        codeVersions: [{
          ...versionToBranch,
          version: 1,
          timestamp: new Date(),
          messageId: generateId()
        }],
        codeRequestCount: 0,
        maxCodeRequests: 7
      };

      set({
        conversations: [newConversation, ...state.conversations],
        activeConversationId: tempId,
        codeMode: true
      });

      // Create the conversation on the backend
      const userId = state.userId;
      if (userId) {
        fetch('/api/session', {
          method: 'POST',
          headers: { 'X-User-ID': userId, 'Content-Type': 'application/json' }
        })
          .then(res => res.json())
          .then(data => {
            if (data.success && data.data && data.data.id) {
              set(state => ({
                conversations: state.conversations.map(c =>
                  c.id === tempId ? { ...c, id: data.data.id } : c
                ),
                activeConversationId: data.data.id
              }));
            }
          })
          .catch(err => console.error('Failed to create branched conversation:', err));
      }
    },

    isCodeChatAtCapacity: () => {
      const state = get();
      const convId = state.activeConversationId;
      if (!convId) return false;

      const conv = state.conversations.find(c => c.id === convId);
      if (!conv) return false;

      const maxRequests = conv.maxCodeRequests || 7;
      const currentCount = conv.codeRequestCount || 0;
      return currentCount >= maxRequests;
    },
  };
});
