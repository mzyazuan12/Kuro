import { useEffect, useRef, useState } from 'react';
import { useChatStore } from '../store/chat-store';
import { MessageBubble } from './MessageBubble';
import { LoadingBubble } from './LoadingBubble';
import { Lightbulb, Globe, FileText, GraduationCap, Video, ScrollText, BarChart3 } from 'lucide-react';

export function ChatMessages() {
  const { conversations, activeConversationId, isLoading, setExclusiveMode, createNewConversation } = useChatStore();
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const [welcomeDismissed, setWelcomeDismissed] = useState<Record<string, boolean>>({});
  const prevActiveIdRef = useRef<string | null>(null);
  const welcomeDismissedRef = useRef<Record<string, boolean>>({});
  
  const activeConversation = conversations.find(
    (conv) => conv.id === activeConversationId
  ) || conversations[0];
  
  // In Think Mode while loading, suppress rendering of a trailing assistant stub (since we removed it)
  const rawMessages = activeConversation?.messages || [];
  const messages = rawMessages;

  useEffect(() => {
    welcomeDismissedRef.current = welcomeDismissed;
  }, [welcomeDismissed]);

  useEffect(() => {
    const prev = prevActiveIdRef.current;
    const curr = activeConversationId;
    if (
      prev &&
      prev.startsWith('temp-') &&
      curr &&
      curr !== prev &&
      welcomeDismissedRef.current[prev] &&
      !welcomeDismissedRef.current[curr]
    ) {
      setWelcomeDismissed((m) => ({ ...m, [curr]: true }));
    }
    prevActiveIdRef.current = curr;
  }, [activeConversationId]);

  const showWelcome = messages.length === 0 && (!activeConversationId || !welcomeDismissed[activeConversationId]);

  const welcomeModes: Array<{
    id: 'think' | 'web_search' | 'flashcard' | 'practice_exam' | 'video' | 'scroll_video' | 'graph';
    title: string;
    description: string;
    Icon: any;
  }> = [
    { id: 'think', title: 'Think', description: 'Deeper reasoning for harder questions.', Icon: Lightbulb },
    { id: 'web_search', title: 'Web Search', description: 'Search the live web and cite sources.', Icon: Globe },
    { id: 'flashcard', title: 'Flashcards', description: 'Generate a flashcard set from your topic.', Icon: FileText },
    { id: 'practice_exam', title: 'Practice Exam', description: 'Create a graded exam with explanations.', Icon: GraduationCap },
    { id: 'video', title: 'Video', description: 'Generate an educational video (mp4).', Icon: Video },
    { id: 'scroll_video', title: 'Scroll Video', description: 'A single continuous scrolling lesson.', Icon: ScrollText },
    { id: 'graph', title: 'Graph', description: 'Plot equations and functions.', Icon: BarChart3 },
  ];

  const handleWelcomeModeSelect = async (mode: (typeof welcomeModes)[number]['id']) => {
    try {
      let convId = activeConversationId;
      if (!convId) {
        await createNewConversation();
        convId = useChatStore.getState().activeConversationId;
      }
      if (!convId) return;
      setExclusiveMode(mode);
      setWelcomeDismissed((m) => ({ ...m, [convId as string]: true }));
    } catch (e) {
      console.warn('Failed to select welcome mode', e);
    }
  };
  
  // Scroll to bottom when messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);
  
  if (showWelcome) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center p-8 text-center bg-white dark:bg-dark-700">
        <div className="w-16 h-16 bg-dark dark:bg-white rounded-full flex items-center justify-center mb-6">
          <span className="text-white dark:text-dark font-bold text-xl">T</span>
        </div>
        <h1 className="text-4xl font-semibold text-dark-700 dark:text-dark-100 mb-4">How can I help you today?</h1>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 mt-8 max-w-2xl w-full">
          {welcomeModes.map(({ id, title, description, Icon }) => (
            <button
              key={id}
              type="button"
              onClick={() => handleWelcomeModeSelect(id)}
              disabled={isLoading}
              className="p-4 border border-dark-200 dark:border-dark-600 rounded-lg hover:bg-dark-50 dark:hover:bg-dark-700 transition-colors text-left disabled:opacity-60 disabled:cursor-not-allowed"
            >
              <div className="flex items-start gap-3">
                <div className="w-9 h-9 rounded-lg bg-dark-50 dark:bg-dark-600 flex items-center justify-center">
                  <Icon className="w-5 h-5 text-dark-700 dark:text-dark-100" />
                </div>
                <div className="flex-1">
                  <div className="text-sm font-semibold text-dark-700 dark:text-dark-100">{title}</div>
                  <div className="text-xs text-dark-600 dark:text-dark-400 mt-1">{description}</div>
                </div>
              </div>
            </button>
          ))}
        </div>
      </div>
    );
  }
  
  return (
    <div className="flex-1 overflow-y-auto p-4 pb-10 bg-white dark:bg-dark-700">
      <div className="max-w-5xl mx-auto px-4 md:px-8 space-y-10">
        {messages.map((message) => (
          <MessageBubble key={message.id} message={message} />
        ))}
        
        {isLoading ? <LoadingBubble /> : null}
        <div ref={messagesEndRef} />
      </div>
    </div>
  );
}