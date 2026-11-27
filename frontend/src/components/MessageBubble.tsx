import { useState, useEffect, useMemo, useRef } from 'react';
import { Message } from '../types';
import { VideoPlayer } from './VideoPlayer';
import { WebSearchResults } from './WebSearchResults';
import { User, Save, AlertCircle, ArrowRight, GraduationCap, FileText, ThumbsUp, ThumbsDown, Globe, ChevronDown, ChevronUp, ExternalLink } from 'lucide-react';
import { DesmosCalculator } from './DesmosCalculator';
import { CourseCompletion } from './CourseCompletion';
import { useChatStore } from '../store/chat-store';
import { useUIStore } from '../store/ui-store';
import '../index.css';
import { FilePreview } from './FilePreview';
import { MathMarkdown } from './MathMarkdown';
import { TypewriterMarkdown } from './TypewriterMarkdown';
import { ReasoningContainer } from './ReasoningContainer';
import { YouTubeEmbed, extractYouTubeUrls } from './YouTubeEmbed';
import { KuroLogoMini } from './KuroLogo';
import { useUser } from '@supabase/auth-helpers-react';
import { SaveToClassroomModal } from './SaveToClassroomModal';
import { CodeVersionArtifact } from './CodeVersionArtifact';

interface MessageBubbleProps {
  message: Message;
}

const CHAT_INPUT_INSERT_EVENT = 'kuro:insert-chat-input';

export function MessageBubble({ message }: MessageBubbleProps) {
  const isUser = message.role === 'user';
  const isError = message.error || false;
  const { conversations, activeConversationId, regenerateResponse } = useChatStore();
  const lastAddedMessageId = useChatStore((state) => state.lastAddedMessageId);
  const { openStudySidebar, closeStudySidebar, activeStudyMessage, isStudySidebarOpen } = useUIStore(); // UI Store Actions
  const isLoading = useChatStore((state) => state.isLoading);
  const user = useUser();
  const avatarUrl = user?.user_metadata?.avatar_url || user?.user_metadata?.picture;

  // Get feedback from message metadata
  const feedback = message.metadata?.feedback || null;
  const [localFeedback, setLocalFeedback] = useState<'like' | 'dislike' | null>(feedback || null);

  // Sync local feedback with message metadata when it changes
  useEffect(() => {
    if (message.metadata?.feedback) {
      setLocalFeedback(message.metadata.feedback);
    }
  }, [message.metadata?.feedback]);
  const [reasoningComplete, setReasoningComplete] = useState(false);

  const handleRegenerate = async () => {
    if (isLoading || !message.id) return;
    try {
      await regenerateResponse(message.id);
    } catch (error) {
      console.error('Error regenerating response:', error);
    }
  };

  const handleFeedback = async (feedbackType: 'like' | 'dislike') => {
    if (!message.id || !activeConversationId) return;

    // Toggle feedback if same type is clicked again
    const newFeedback = localFeedback === feedbackType ? null : feedbackType;
    setLocalFeedback(newFeedback);

    // Update message metadata in the store
    const conv = conversations.find(c => c.id === activeConversationId);
    if (conv) {
      const msgIndex = conv.messages.findIndex(m => String(m.id) === String(message.id));
      if (msgIndex >= 0) {
        const updatedMessages = [...conv.messages];
        updatedMessages[msgIndex] = {
          ...updatedMessages[msgIndex],
          metadata: {
            ...updatedMessages[msgIndex].metadata,
            feedback: newFeedback,
          },
        };
        useChatStore.setState((state) => ({
          conversations: state.conversations.map((c) =>
            c.id === activeConversationId
              ? { ...c, messages: updatedMessages }
              : c
          ),
        }));

        // Optionally persist to backend (if you have a feedback endpoint)
        // try {
        //   await fetch(`/api/messages/${message.id}/feedback`, {
        //     method: 'POST',
        //     headers: {
        //       'Content-Type': 'application/json',
        //       ...(userId && { 'X-User-ID': userId }),
        //     },
        //     body: JSON.stringify({ feedback: newFeedback }),
        //   });
        // } catch (error) {
        //   console.error('Failed to persist feedback:', error);
        // }
      }
    }
  };

  // For fade-in we don't need conditional animation; CSS handles it

  // Check if message contains flashcards
  const hasFlashcards = message.flashcards && Array.isArray(message.flashcards) && message.flashcards.length > 0;

  // State for showing auto-search sources (ChatGPT-style web search)
  const [showAutoSearchSources, setShowAutoSearchSources] = useState(false);
  const messageContentRef = useRef<HTMLDivElement | null>(null);
  const askButtonRef = useRef<HTMLButtonElement | null>(null);
  const [selectionIntent, setSelectionIntent] = useState<{
    text: string;
    x: number;
    y: number;
  } | null>(null);

  // Wide content flag for flashcards and graphs
  const isWideContent = message.type === 'graph' || hasFlashcards;

  // Check if message contains a practice exam
  const hasPracticeExam = (message.questions && Array.isArray(message.questions) && message.questions.length > 0) ||
    (message.practice_exam && message.practice_exam.questions && message.practice_exam.questions.length > 0);
  const hasCourse = message.type === 'course' && (message as any).course;

  // Check content types for sidebar
  const isChatLike = !message.type || message.type === 'chat';

  const shouldTypewriter =
    !isUser &&
    !isError &&
    isChatLike &&
    lastAddedMessageId !== null &&
    String(message.id) === String(lastAddedMessageId);

  const isThinkingStub =
    !isUser &&
    !isError &&
    Boolean((message as any).is_thinking);

  // Reset reasoningComplete when message changes or thinking starts
  useEffect(() => {
    if (isThinkingStub) {
      setReasoningComplete(false);
    }
  }, [message.id, isThinkingStub]);

  useEffect(() => {
    if (!selectionIntent) return;

    const dismissSelectionIntent = (event: MouseEvent) => {
      const target = event.target as Node | null;
      if (target && askButtonRef.current?.contains(target)) return;
      setSelectionIntent(null);
    };

    const dismissOnLayoutChange = () => {
      setSelectionIntent(null);
    };

    document.addEventListener('mousedown', dismissSelectionIntent);
    window.addEventListener('resize', dismissOnLayoutChange);
    window.addEventListener('scroll', dismissOnLayoutChange, true);

    return () => {
      document.removeEventListener('mousedown', dismissSelectionIntent);
      window.removeEventListener('resize', dismissOnLayoutChange);
      window.removeEventListener('scroll', dismissOnLayoutChange, true);
    };
  }, [selectionIntent]);

  // Auto-open study sidebar when new flashcards or exams are created
  const openTimerRef = useRef<NodeJS.Timeout | null>(null);
  useEffect(() => {
    const isNewMessage = lastAddedMessageId !== null && String(message.id) === String(lastAddedMessageId);
    if (isNewMessage && !isUser && (hasFlashcards || hasPracticeExam)) {
      // Small delay to let content render first
      const timer = setTimeout(() => {
        // If sidebar is already open with a different message, close it first
        // to ensure a fresh sidebar for the new exam/flashcard
        const isDifferentMessage = activeStudyMessage?.id !== message.id;
        if (isStudySidebarOpen && isDifferentMessage) {
          closeStudySidebar();
          // Open with new message after a brief delay to ensure clean state
          openTimerRef.current = setTimeout(() => {
            openStudySidebar(message);
            openTimerRef.current = null;
          }, 50);
        } else {
          openStudySidebar(message);
        }
      }, 300);
      return () => {
        clearTimeout(timer);
        if (openTimerRef.current) {
          clearTimeout(openTimerRef.current);
          openTimerRef.current = null;
        }
      };
    }
  }, [message.id, lastAddedMessageId, hasFlashcards, hasPracticeExam, isUser, openStudySidebar, closeStudySidebar, activeStudyMessage, isStudySidebarOpen, message]);

  const reasoningText = (() => {
    const direct = (message as any).reasoning;
    if (typeof direct === 'string' && direct.trim()) return direct.trim();

    const details = (message as any).reasoning_details;
    if (!details) return '';

    const pushIf = (arr: string[], v: any) => {
      if (typeof v === 'string' && v.trim()) arr.push(v.trim());
    };

    const summaries: string[] = [];
    const chunks: string[] = [];

    const walk = (node: any) => {
      if (!node) return;
      if (typeof node === 'string') {
        pushIf(chunks, node);
        return;
      }
      if (Array.isArray(node)) {
        for (const item of node) walk(item);
        return;
      }
      if (typeof node !== 'object') return;

      // Common OpenRouter-ish shapes:
      // - { type: 'reasoning.text'|'text'|'summary', text?: string, summary?: string }
      // - { type: 'reasoning.summary', summary: string }
      // - { content: string | [{type:'text', text:'...'}] }
      const t = String((node as any).type || '').toLowerCase();
      if (t.includes('summary')) pushIf(summaries, (node as any).summary ?? (node as any).text);
      else pushIf(chunks, (node as any).text);

      pushIf(summaries, (node as any).summary);
      pushIf(chunks, (node as any).reasoning);
      pushIf(chunks, (node as any).content);
      pushIf(chunks, (node as any).delta);

      // Nested content blocks
      if (Array.isArray((node as any).content)) walk((node as any).content);
      if (Array.isArray((node as any).parts)) walk((node as any).parts);
      if (Array.isArray((node as any).messages)) walk((node as any).messages);
    };

    walk(details);

    const out = (summaries.length ? summaries : chunks).join('\n\n').trim();
    return out;
  })();

  const shouldStreamReasoning =
    !isUser &&
    !isError &&
    Boolean(reasoningText) &&
    lastAddedMessageId !== null &&
    String(message.id) === String(lastAddedMessageId);

  const parsedUserChatInput = useMemo(() => {
    if (!isUser) return null;

    const rawContent = (message.content || '').trim();
    const match = rawContent.match(/^Chat input:\n"""\n([\s\S]*?)\n"""\s*(?:\n\n([\s\S]*))?$/);
    if (!match) return null;

    return {
      chatInput: (match[1] || '').trim(),
      prompt: (match[2] || '').trim(),
    };
  }, [isUser, message.content]);

  const displayMessageContent = parsedUserChatInput ? parsedUserChatInput.prompt : (message.content || '');

  const shouldAvoidTypewriterForMath = (text: string) => {
    if (!text) return false;
    if (text.includes('$$') || text.includes('\\(') || text.includes('\\[')) return true;
    if (/\\begin\{(?:align\*?|equation\*?|gather\*?|pmatrix|bmatrix|cases|matrix)\}/.test(text)) return true;
    // Paired inline math delimiters.
    if (/(^|[^\\$])\$(?!\$)(?:[^$\n\\]|\\.)+\$(?!\$)/m.test(text)) return true;
    return false;
  };

  const renderMarkdown = (text: string) => {
    const useTypewriter = shouldTypewriter && !shouldAvoidTypewriterForMath(text);
    return (
      <div className="break-words overflow-hidden">
        {useTypewriter ? (
          <TypewriterMarkdown content={text} enabled />
        ) : (
          <MathMarkdown content={text} />
        )}
      </div>
    );
  };

  // Detect YouTube URLs in message content
  const youtubeUrlsInContent = useMemo(() => {
    if (!message.content || isUser) return [];
    return extractYouTubeUrls(message.content);
  }, [message.content, isUser]);

  // Try to derive a LaTeX expression for Desmos from message text
  const getGraphLatex = (): string | undefined => {
    const raw = (message.content || '').trim();
    if (!raw) return undefined;
    // Prefer content wrapped in **...** if present (e.g., "Here's the graph of: **y=x^2**")
    const boldMatch = raw.match(/\*\*([^*]+)\*\*/);
    let expr = (boldMatch?.[1] || raw).trim();
    // Strip leading prose like "Here's the graph of:" if still present
    expr = expr.replace(/^here'?s the graph of\s*:\s*/i, '').trim();
    // If there's no equals/inequality and no 'y' variable, assume y=f(x)
    if (!/[=<>]/.test(expr) && !/\by\b/.test(expr)) {
      expr = `y=${expr}`;
    }
    // Normalize common inputs: allow spaces like 'y = x^2 + 78x'
    expr = expr.replace(/\s+/g, ' ').replace(/\s*=\s*/, '=').replace(/\s*\+\s*/g, ' + ').replace(/\s*-\s*/g, ' - ');
    return expr;
  };

  // Note: avoid early returns before hooks; render 'think' after hooks below

  const [showSaveModal, setShowSaveModal] = useState(false);
  const [saveItemType, setSaveItemType] = useState<'video' | 'flashcard' | 'exam' | 'graph'>('video');
  const [saveItemTitle, setSaveItemTitle] = useState('');
  const [saveItemData, setSaveItemData] = useState<any>({});

  const isSavable = Boolean(
    message.video_url ||
    (Array.isArray(message.flashcards) && message.flashcards.length > 0) ||
    (Array.isArray((message as any).questions) && (message as any).questions.length > 0) ||
    (message as any).practice_exam?.questions?.length ||
    message.type === 'graph'
  );

  const openSaveModal = (type?: 'video' | 'flashcard' | 'exam' | 'graph') => {
    // Determine item type and data
    let itemType: 'video' | 'flashcard' | 'exam' | 'graph' = type || 'video';
    let itemTitle = message.title || '';
    let itemData: any = {};

    if (type === 'graph' || message.type === 'graph') {
      itemType = 'graph';
      itemTitle = message.title || 'Graph';
      itemData = {
        graph_state: (message as any).graph_state,
        latex: message.content
      };
    } else if (message.video_url) {
      itemType = 'video';
      itemTitle = message.title || 'Video';
      itemData = { video_url: message.video_url };
    } else if (message.flashcards) {
      itemType = 'flashcard';
      itemTitle = message.title || 'Flashcards';
      itemData = { flashcards: message.flashcards };
    } else if ((message as any).questions || (message as any).practice_exam?.questions) {
      itemType = 'exam';
      itemTitle = message.exam_title || (message as any).practice_exam?.exam_title || 'Practice Exam';
      const qs = (message as any).questions || (message as any).practice_exam?.questions || [];
      const passing = (message as any).practice_exam?.passing_score_percentage;
      itemData = { questions: qs, exam_title: itemTitle, ...(passing ? { passing_score_percentage: passing } : {}) };
    }

    setSaveItemType(itemType);
    setSaveItemTitle(itemTitle);
    setSaveItemData(itemData);
    setShowSaveModal(true);
  };

  // Rendering for Practice Exam or Flashcards (Summary Card) - ChatGPT Style
  if (hasPracticeExam || hasFlashcards) {
    const isExam = hasPracticeExam;
    return (
      <>
        <div className={`flex items-start space-x-3 ${isUser ? 'flex-row-reverse space-x-reverse' : ''}`}>
          {isUser ? (
            <div className="w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 bg-black dark:bg-white overflow-hidden">
              {avatarUrl ? (
                <img src={avatarUrl} alt="User" className="w-full h-full object-cover" />
              ) : (
                <User className="w-5 h-5 text-white dark:text-black" />
              )}
            </div>
          ) : (
            <KuroLogoMini size={32} className="flex-shrink-0" />
          )}
          <div className="flex-1 max-w-full md:max-w-[720px]">
            {/* ChatGPT-style Minimal Card */}
            <div className="rounded-xl border border-gray-200 dark:border-white/10 bg-white dark:bg-transparent overflow-hidden">
              <div className="p-4">
                <div className="flex items-start gap-3 mb-3">
                  <div className="p-1.5 rounded-md flex-shrink-0 bg-gray-100 dark:bg-white/10 text-gray-700 dark:text-white/70">
                    {isExam ? <GraduationCap className="w-4 h-4" /> : <FileText className="w-4 h-4" />}
                  </div>
                  <div className="flex-1 min-w-0">
                    <h3 className="text-sm font-medium text-gray-900 dark:text-white mb-0.5">
                      {isExam ? 'Practice Exam' : 'Flashcards'}
                    </h3>
                    {message.title && (
                      <p className="text-xs text-gray-500 dark:text-white/50 truncate">
                        {message.title}
                      </p>
                    )}
                  </div>
                </div>
                <p className="text-sm text-gray-700 dark:text-white/70 mb-3 leading-relaxed">
                  {isExam
                    ? "I've prepared a practice exam. Open the study panel to take it."
                    : "I've created flashcards to help you study. Open the study panel to review them."}
                </p>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => openStudySidebar(message)}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-gray-900 dark:text-white hover:bg-gray-100 dark:hover:bg-white/10 rounded-lg transition-colors"
                  >
                    <span>Open Study Panel</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                  <button
                    onClick={() => openSaveModal(isExam ? 'exam' : 'flashcard')}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-gray-600 dark:text-white/70 hover:bg-gray-100 dark:hover:bg-white/10 rounded-lg transition-colors"
                  >
                    <Save className="w-3.5 h-3.5" />
                    <span>Save to Classroom</span>
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
        {/* Save to Classroom Modal */}
        <SaveToClassroomModal
          isOpen={showSaveModal}
          onClose={() => setShowSaveModal(false)}
          itemType={saveItemType}
          itemTitle={saveItemTitle}
          itemData={saveItemData}
        />
      </>
    );
  }


  // Render attached files (from backend metadata OR local optimistically added fields)
  // We unify them into a consistent structure for rendering
  const attachedFiles: any[] = [
    // Backend-provided attachments
    ...(message.metadata?.file_attachments || []),
  ];

  // Logic to prevent duplication:
  // - If `message.attachments` exists (new format), use it.
  // - ONLY if `message.attachments` is empty/missing, fall back to legacy `image_data` / `file_data_base64`.
  const hasNewAttachments = Array.isArray(message.attachments) && message.attachments.length > 0;

  if (hasNewAttachments) {
    attachedFiles.push(
      ...(message.attachments || []).map((att: any) => ({
        type: att.isImage ? 'image' : 'file',
        file_name: att.name,
        file_type: att.type,
        url: att.isImage ? (att.data.startsWith('data:') ? att.data : `data:${att.type};base64,${att.data}`) : undefined,
        content: !att.isImage ? att.data : undefined,
        is_local: true
      }))
    );
  } else {
    // Fallback to legacy single-file fields
    if (message.image_data) {
      attachedFiles.push({
        type: 'image',
        file_name: message.image_filename || 'Attached Image',
        url: message.image_data,
        is_local: true
      });
    } else if (message.file_data_base64) {
      attachedFiles.push({
        type: 'file',
        file_name: message.file_name || 'Attached File',
        file_type: message.file_mime || 'text/plain',
        content: message.file_data_base64,
        is_local: true
      });
    }
  }

  const renderAttachments = () => {
    if (attachedFiles.length === 0) return null;

    return (
      <div className="mb-4 flex flex-wrap gap-2">
        {attachedFiles.map((file: any, idx) => {
          if (file.type === 'image' || (file.file_type && file.file_type.startsWith('image/'))) {
            // It's an image
            return (
              <div key={idx} className="relative group overflow-hidden rounded-lg border border-neutral-200 dark:border-neutral-700 max-w-xs">
                <img
                  src={file.url || file.image_data}
                  alt={file.file_name}
                  className="max-h-60 object-contain bg-neutral-100 dark:bg-neutral-800"
                />
                <div className="absolute inset-x-0 bottom-0 bg-black/50 p-1 text-xs text-white truncate px-2">
                  {file.file_name}
                </div>
              </div>
            );
          } else {
            // It's a document
            return (
              <FilePreview
                key={idx}
                fileName={file.file_name}
                fileType={file.file_type}
                // content={file.content} // Content might be huge, FilePreview usually just shows the card
                onRemove={() => { }} // Read-only view in bubble
                readOnly={true}
              />
            );
          }
        })}
      </div>
    );
  };

  const updateSelectionIntent = () => {
    if (isUser || isError || !messageContentRef.current || typeof window === 'undefined') {
      setSelectionIntent(null);
      return;
    }

    const selection = window.getSelection();
    if (!selection || selection.rangeCount === 0 || selection.isCollapsed) {
      setSelectionIntent(null);
      return;
    }

    const selectedText = selection.toString().trim();
    if (!selectedText) {
      setSelectionIntent(null);
      return;
    }

    const range = selection.getRangeAt(0);
    if (!messageContentRef.current.contains(range.commonAncestorContainer)) {
      setSelectionIntent(null);
      return;
    }

    const rect = range.getBoundingClientRect();
    if (!rect.width && !rect.height) {
      setSelectionIntent(null);
      return;
    }

    const nextX = Math.min(Math.max(rect.left + rect.width / 2, 80), window.innerWidth - 80);
    const nextY = Math.max(rect.top - 42, 12);

    setSelectionIntent({
      text: selectedText.slice(0, 4000),
      x: nextX,
      y: nextY,
    });
  };

  const handleAskItChat = () => {
    if (!selectionIntent || typeof window === 'undefined') return;

    window.dispatchEvent(
      new CustomEvent(CHAT_INPUT_INSERT_EVENT, {
        detail: { text: selectionIntent.text },
      })
    );
    window.getSelection()?.removeAllRanges();
    setSelectionIntent(null);
  };

  return (
    <>
      <div className={`flex items-start space-x-3 ${isUser ? 'flex-row-reverse space-x-reverse' : ''}`}>
        {isError ? (
          <div className="w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 bg-red-100 dark:bg-red-900">
            <AlertCircle className="w-5 h-5 text-red-600 dark:text-red-400" />
          </div>
        ) : isUser ? (
          <div className="w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 bg-black dark:bg-white overflow-hidden">
            {avatarUrl ? (
              <img src={avatarUrl} alt="User" className="w-full h-full object-cover" />
            ) : (
              <User className="w-5 h-5 text-white dark:text-black" />
            )}
          </div>
        ) : (
          <KuroLogoMini size={32} className="flex-shrink-0" />
        )}

        <div className={`flex-1 ${isUser ? 'text-right' : ''}`}>
          <div className={`${isWideContent
            ? 'block w-full mx-auto max-w-[1200px]'
            : (isUser
              ? 'inline-block max-w-full md:max-w-[720px] lg:max-w-[760px]'
              : 'block w-full')
            } rounded-2xl px-4 py-3 ${isError
              ? 'bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800'
              : isUser
                ? 'bg-[#f4f4f4] dark:bg-[#2f2f2f] text-gray-900 dark:text-[#ececec] border border-gray-200 dark:border-white/5'
                : 'bg-transparent text-gray-900 dark:text-[#ececec]'
            }`}
            ref={messageContentRef}
            onMouseUp={updateSelectionIntent}
            onTouchEnd={updateSelectionIntent}
          >

            {/* Error header for error messages */}
            {isError && (
              <div className="flex items-center gap-2 mb-2 text-red-700 dark:text-red-300">
                <AlertCircle className="w-4 h-4" />
                <span className="font-medium text-sm">Error</span>
              </div>
            )}

            {/* Thoughts removed per requirements: single output only */}

            {/* Render Attachments (above text) */}
            {renderAttachments()}

            {/* "Thinking" / reasoning tokens (OpenRouter reasoning field) */}
            {!isUser && !isError && (reasoningText || isThinkingStub) ? (
              <ReasoningContainer
                reasoning={reasoningText}
                isStreaming={isThinkingStub || shouldStreamReasoning}
                thinkingTime={(message as any).thinking_time}
                reasoningTokens={(message as any).reasoning_tokens}
                hasContent={Boolean((message.content || '').trim())} // Pass hasContent to stop typewriter when content exists
                onComplete={() => {
                  // Mark reasoning as complete so content can be shown
                  setReasoningComplete(true);
                  // Update the message in store to set is_thinking: false
                  if (activeConversationId && message.id) {
                    const conv = conversations.find((c) => String(c.id) === String(activeConversationId));
                    if (conv) {
                      const msgIndex = conv.messages.findIndex((m) => String(m.id) === String(message.id));
                      if (msgIndex >= 0) {
                        const updatedMessages = [...conv.messages];
                        updatedMessages[msgIndex] = {
                          ...updatedMessages[msgIndex],
                          is_thinking: false,
                        } as any;
                        useChatStore.setState((state) => ({
                          conversations: state.conversations.map((c) =>
                            c.id === activeConversationId
                              ? { ...c, messages: updatedMessages }
                              : c
                          ),
                        }));
                      }
                    }
                  }
                }}
              />
            ) : null}

            {/* Message content - only show after thinking is complete */}
            {/* In think mode: hide content while is_thinking is true AND we have reasoning to show */}
            {/* If no reasoning exists, show content immediately */}
            {!isUser && !isError && isThinkingStub && reasoningText && !reasoningComplete ? null : (
              <div className={`${isError ? 'text-red-800 dark:text-red-200' : ''}`}>
                {/* Removed large thinking animation; minimal indicator moved to Thoughts above */}
                {message.type === 'code' && message.code_sandbox ? (
                    (() => {
                      // Always show artifact card for code messages - this provides a clickable entry point
                      // When clicked, it will either show inline (if in code mode) or open overlay
                      const { conversations: storeConversations, activeConversationId: storeActiveConvId } = useChatStore.getState();
                      const conv = storeConversations.find(c => c.id === storeActiveConvId);
                      const codeVersions = conv?.codeVersions || [];
                      const thisVersion = codeVersions.find(v => v.messageId === message.id);
                      const { activeCodeVersion } = useUIStore.getState();

                      const computedVersionNumber = (() => {
                        if (!conv?.messages || conv.messages.length === 0) return 1;
                        const idx = conv.messages.findIndex(m => String(m.id) === String(message.id));
                        const slice = idx >= 0 ? conv.messages.slice(0, idx + 1) : conv.messages;
                        const count = slice.filter(m => (m as any).role === 'assistant' && Boolean((m as any).code_sandbox?.code)).length;
                        return Math.max(1, count);
                      })();

                      const filesForMessage = message.code_sandbox.files || {
                        'index.html': { code: message.code_sandbox.code, language: message.code_sandbox.language }
                      };

                      // Create a version object for display
                      const displayVersion = thisVersion || {
                        version: computedVersionNumber,
                        title: (message.content?.slice(0, 50) || 'Code Update') as string,
                        code: message.code_sandbox.code,
                        language: message.code_sandbox.language,
                        timestamp: message.timestamp || new Date(),
                        messageId: message.id,
                        files: filesForMessage
                      };

                      return (
                        <CodeVersionArtifact
                          version={displayVersion}
                          isActive={activeCodeVersion === displayVersion.version || (!activeCodeVersion && displayVersion.version === Math.max(codeVersions.length, 1))}
                          requestTitle={message.content?.slice(0, 100) || 'Code Update'}
                        />
                      );
                    })()
                ) : message.type === 'web_search' ? (
                  <WebSearchResults message={message} />
                ) : message.type === 'deep_research' && (message.content || '').trim() ? (
                  <div className="chat-markdown max-w-none">
                    <div className="max-w-full overflow-hidden">
                      {renderMarkdown(message.content || '')}
                    </div>
                  </div>
                ) : hasPracticeExam ? null : hasCourse ? (
                  <CourseCompletion message={message} />
                ) : (message.content || '').trim() ? (
                  <div className="chat-markdown max-w-none">
                    {isUser && parsedUserChatInput?.chatInput && (
                      <div className="mb-3 inline-flex max-w-full items-center gap-2 rounded-xl border border-gray-200 bg-gray-100/80 px-2.5 py-1.5 text-xs text-gray-700 dark:border-white/10 dark:bg-white/10 dark:text-white/80">
                        <span className="rounded-md bg-white px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-gray-600 dark:bg-black/30 dark:text-white/70">
                          Chat input
                        </span>
                        <span className="max-w-[360px] truncate" title={parsedUserChatInput.chatInput}>
                          {parsedUserChatInput.chatInput.replace(/\s+/g, ' ').trim()}
                        </span>
                      </div>
                    )}
                    {/* ChatGPT-style "Searched the web" indicator */}
                    {(message as any).searched_web && (
                      <div className="mb-3 pb-3 border-b border-gray-200 dark:border-white/10">
                        <button
                          onClick={() => setShowAutoSearchSources(!showAutoSearchSources)}
                          className="flex items-center gap-1.5 text-xs text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-300 transition-colors"
                        >
                          <Globe className="w-3.5 h-3.5" />
                          <span>Searched the web</span>
                          {Array.isArray((message as any).sources) && (message as any).sources.length > 0 && (
                            <>
                              <span className="text-gray-400 dark:text-gray-500">·</span>
                              <span>{(message as any).sources.length} sources</span>
                              {showAutoSearchSources ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
                            </>
                          )}
                        </button>

                        {/* Collapsible sources */}
                        {showAutoSearchSources && Array.isArray((message as any).sources) && (
                          <div className="mt-3 grid grid-cols-1 sm:grid-cols-2 gap-2">
                            {(message as any).sources.map((src: any) => {
                              const favicon = src.logo_url ||
                                (src.url ? `https://www.google.com/s2/favicons?domain=${new URL(src.url).hostname}&sz=64` : null);
                              return (
                                <a
                                  key={src.id}
                                  href={src.url}
                                  target="_blank"
                                  rel="noreferrer"
                                  className="flex items-start gap-2 p-2 rounded-lg bg-gray-50 dark:bg-white/[0.03] hover:bg-gray-100 dark:hover:bg-white/[0.06] transition-colors group border border-gray-200 dark:border-white/5"
                                >
                                  <div className="flex-shrink-0 mt-0.5">
                                    {favicon ? (
                                      <img src={favicon} alt="" className="w-4 h-4 rounded-sm" loading="lazy" />
                                    ) : (
                                      <div className="w-4 h-4 rounded-sm bg-gray-300 dark:bg-gray-600" />
                                    )}
                                  </div>
                                  <div className="flex-1 min-w-0">
                                    <div className="flex items-start gap-1.5">
                                      <span className="text-[10px] font-mono px-1 py-0.5 rounded bg-gray-200 dark:bg-white/10 text-gray-500 dark:text-gray-400 flex-shrink-0">
                                        {src.id}
                                      </span>
                                      <h5 className="text-xs font-medium text-gray-800 dark:text-gray-200 line-clamp-2 group-hover:text-blue-600 dark:group-hover:text-blue-400 transition-colors">
                                        {src.title}
                                      </h5>
                                    </div>
                                    <p className="text-[10px] text-gray-500 dark:text-gray-400 mt-0.5 truncate">
                                      {src.domain}
                                    </p>
                                  </div>
                                  <ExternalLink className="w-3 h-3 text-gray-400 dark:text-gray-500 opacity-0 group-hover:opacity-100 transition-opacity flex-shrink-0 mt-1" />
                                </a>
                              );
                            })}
                          </div>
                        )}
                      </div>
                    )}

                    {displayMessageContent.trim() && (
                      <div className="max-w-full overflow-hidden">
                        {renderMarkdown(displayMessageContent)}
                      </div>
                    )}
                    {/* Render detected YouTube videos as embeds */}
                    {youtubeUrlsInContent.length > 0 && (
                      <div className="mt-4 space-y-3">
                        {youtubeUrlsInContent.map((url, idx) => (
                          <YouTubeEmbed key={idx} url={url} className="max-w-lg" />
                        ))}
                      </div>
                    )}
                  </div>
                ) : null}
                {/* Thoughts removed */}
              </div>
            )}

            {/* Old File Attachments section removed - unified above */}

            {/* Edit controls for user messages - removed */}

            {/* Action buttons for non-error messages */}
            {!isError && !isUser && (
              <div className={`flex items-center gap-2 ${hasFlashcards
                ? 'mt-8 pt-4 border-t border-neutral-600 dark:border-stone-700'
                : 'mt-3 pt-2 border-t border-transparent'
                }`}>
                {/* Save to Classroom for graphs */}
                {message.type === 'graph' && (
                  <button
                    onClick={(e) => { e.preventDefault(); openSaveModal('graph'); }}
                    className="flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-gray-600 dark:text-white/70 hover:bg-gray-100 dark:hover:bg-white/10 rounded-lg transition-colors"
                  >
                    <Save className="w-3.5 h-3.5" />
                    Save to Classroom
                  </button>
                )}
              </div>
            )}

            {/* Video Player */}
            {message.video_url && (
              <div className="mt-4">
                <VideoPlayer
                  src={message.video_url}
                  title={message.title}
                  manimCode={message.manim_code}
                  layout={message.layout}
                  scrollPanels={message.scroll_panels}
                  scenes={message.scenes}
                  teacherMode={Boolean(message.teacher_mode)}
                  messageId={String(message.id)}
                />
              </div>
            )}

            {/* Graph: interactive Desmos calculator if available, otherwise fallback image */}
            {message.type === 'graph' && (
              <div className="mt-4 -mx-4 sm:mx-0">
                <DesmosCalculator
                  latex={getGraphLatex()}
                  height={480}
                  options={{ keypad: true, expressions: true, zoomButtons: true, settingsMenu: true }}
                  messageId={String(message.id)}
                  initialState={(message as any).graph_state}
                  onStateChange={(state) => {
                    // mirror saved state into message instance so Save-to-Classroom can access it immediately
                    (message as any).graph_state = state;
                  }}
                />
                {message.graph_image && (
                  <div className="mt-2 text-xs text-neutral-600 dark:text-neutral-400">
                    Fallback image available. <button
                      onClick={() => { const a = document.createElement('a'); a.href = message.graph_image!; a.download = 'graph.png'; a.click(); }}
                      className="underline"
                    >Download PNG</button>
                  </div>
                )}
              </div>
            )}


            {/* Action Buttons for Assistant Messages */}
            {!isUser && (
              <div className={`flex items-center gap-2 ${hasFlashcards ? 'mt-8' : 'mt-4'}`}>
                <button
                  className="flex items-center justify-center w-6 h-6 rounded-lg bg-transparent hover:bg-transparent transition-colors"
                  title="Copy"
                  onClick={() => navigator.clipboard.writeText(message.content)}
                >
                  <svg className="w-4 h-4 text-neutral-600 dark:text-neutral-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
                  </svg>
                </button>
                <button
                  className="flex items-center justify-center w-6 h-6 rounded-lg bg-transparent hover:bg-neutral-100 dark:hover:bg-neutral-800 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                  title="Regenerate"
                  onClick={handleRegenerate}
                  disabled={isLoading}
                >
                  <svg className="w-4 h-4 text-neutral-600 dark:text-neutral-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                  </svg>
                </button>
                <button
                  className={`flex items-center justify-center w-6 h-6 rounded-lg bg-transparent transition-colors ${localFeedback === 'like'
                    ? 'text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-900/20'
                    : 'text-neutral-600 dark:text-neutral-400 hover:bg-neutral-100 dark:hover:bg-neutral-800'
                    }`}
                  title="Like"
                  onClick={() => handleFeedback('like')}
                >
                  <ThumbsUp className="w-4 h-4" />
                </button>
                <button
                  className={`flex items-center justify-center w-6 h-6 rounded-lg bg-transparent transition-colors ${localFeedback === 'dislike'
                    ? 'text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-900/20'
                    : 'text-neutral-600 dark:text-neutral-400 hover:bg-neutral-100 dark:hover:bg-neutral-800'
                    }`}
                  title="Dislike"
                  onClick={() => handleFeedback('dislike')}
                >
                  <ThumbsDown className="w-4 h-4" />
                </button>
                {isSavable && (
                  <button
                    onClick={() => openSaveModal()}
                    className="flex items-center gap-2 px-3 py-1.5 text-sm bg-transparent text-neutral-700 dark:text-neutral-300 rounded-lg hover:bg-transparent transition-colors ml-2"
                  >
                    <Save className="w-4 h-4" />
                    Save to Classroom
                  </button>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
      {selectionIntent && !isUser && !isError && (
        <button
          ref={askButtonRef}
          type="button"
          className="fixed z-[80] -translate-x-1/2 rounded-full border border-gray-300 bg-gray-900 px-3 py-1.5 text-xs font-medium text-white shadow-lg shadow-black/20 transition hover:bg-black dark:border-white/20 dark:bg-white dark:text-black dark:hover:bg-white/90"
          style={{ left: `${selectionIntent.x}px`, top: `${selectionIntent.y}px` }}
          onMouseDown={(event) => event.preventDefault()}
          onClick={handleAskItChat}
        >
          Ask it, chat
        </button>
      )}
      {/* Save to Classroom Modal */}
      <SaveToClassroomModal
        isOpen={showSaveModal}
        onClose={() => setShowSaveModal(false)}
        itemType={saveItemType}
        itemTitle={saveItemTitle}
        itemData={saveItemData}
      />
    </>
  );
}
