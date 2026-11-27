import { useMemo } from 'react';
import { useChatStore } from '../store/chat-store';
import { VideoLoadingAnimation } from './VideoLoadingAnimation';
import { WebSearchAnimation } from './WebSearchAnimation';
import { ThinkModeAnimation } from './ThinkModeAnimation';
import { FlashcardLoadingAnimation } from './FlashcardLoadingAnimation';
import { ExamLoadingAnimation } from './ExamLoadingAnimation';
import { CourseLoadingAnimation } from './CourseLoadingAnimation';
import { ChatLoadingAnimation } from './ChatLoadingAnimation';
import { AgentLoadingAnimation } from './AgentLoadingAnimation';
import { KuroLogoAnimated } from './KuroLogo';
import '../index.css';

export function LoadingBubble() {
  const {
    conversations,
    isLoading,
    videoMode,
    teacherMode,
    scrollVideoMode,
    webSearchMode,
    deepResearchMode,
    flashcardMode,
    practiceExamMode,
    courseBuilderMode,
    setVideoProgress,
    finalizeVideoFromProgress,
    thinkMode,
    agentMode,
    activeConversationId,
  } = useChatStore();

  const hasInlineThinkingStub = useMemo(() => {
    try {
      if (!activeConversationId) return false;
      const conv = conversations.find((c) => String(c.id) === String(activeConversationId));
      const msgs = conv?.messages || [];
      if (!Array.isArray(msgs) || msgs.length === 0) return false;
      const last = msgs[msgs.length - 1] as any;
      return Boolean(last?.role === 'assistant' && last?.is_thinking);
    } catch {
      return false;
    }
  }, [conversations, activeConversationId]);

  const latestUserPrompt = useMemo(() => {
    try {
      if (!activeConversationId) return '';
      const conv = conversations.find((c) => String(c.id) === String(activeConversationId));
      if (!conv || !Array.isArray(conv.messages)) return '';
      // Find last user message (ignoring empty/whitespace)
      for (let i = conv.messages.length - 1; i >= 0; i--) {
        const m = conv.messages[i] as any;
        if (m?.role === 'user') {
          const content = String(m?.content || '').trim();
          if (content) return content;
        }
      }
      return '';
    } catch {
      return '';
    }
  }, [conversations, activeConversationId]);

  // In Think Mode we render an inline assistant "thinking" bubble; suppress the global loader
  // to avoid duplicate animations. This guard must come AFTER all hooks to preserve hook order.
  if (isLoading && thinkMode && hasInlineThinkingStub) {
    return null;
  }

  // Handler for when video loading animation completes
  const handleVideoComplete = () => {
    const sid = activeConversationId;
    if (sid) {
      // Pull final video_url from the progress endpoint (async video jobs)
      void finalizeVideoFromProgress(sid);
    } else {
      setVideoProgress(0, '');
    }
  };

  return (
    <div className="flex items-start space-x-3">
      <KuroLogoAnimated size={32} className="flex-shrink-0" />

      <div className="flex-1">
        {isLoading && (videoMode || teacherMode || scrollVideoMode) ? (
          <VideoLoadingAnimation
            onComplete={handleVideoComplete}
            sessionId={activeConversationId || undefined}
          />
        ) : isLoading && (webSearchMode || deepResearchMode) ? (
          <WebSearchAnimation
            prompt={latestUserPrompt}
            onComplete={() => { }}
            duration={4200}
          />
        ) : isLoading && thinkMode ? (
          <ThinkModeAnimation />
        ) : isLoading && flashcardMode ? (
          <FlashcardLoadingAnimation />
        ) : isLoading && practiceExamMode ? (
          <ExamLoadingAnimation />
        ) : isLoading && courseBuilderMode ? (
          <CourseLoadingAnimation
            sessionId={activeConversationId || undefined}
            onComplete={handleVideoComplete}
          />
        ) : isLoading && agentMode ? (
          <AgentLoadingAnimation sessionId={activeConversationId || undefined} />
        ) : isLoading ? (
          <ChatLoadingAnimation />
        ) : null}
      </div>
    </div>
  );
}
