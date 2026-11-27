import { useEffect, useRef } from 'react';
import { X } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { useChatStore } from '../store/chat-store';
import { MessageBubble } from './MessageBubble';
import { LoadingBubble } from './LoadingBubble';
import { ChatInput } from './ChatInput';

interface MiniChatPanelProps {
  classroomId: string;
  classroomTitle: string;
  open: boolean;
  onClose: () => void;
}

export function MiniChatPanel({ classroomId, classroomTitle, open, onClose }: MiniChatPanelProps) {
  const {
    conversations,
    activeConversationId,
    setActiveConversation,
    createNewConversation,
    renameConversation,
    isLoading,
    lastAddedMessageId,
  } = useChatStore();

  const prevActiveRef = useRef<string | null>(null);

  // Ensure a dedicated conversation for this classroom and focus it while panel is open
  useEffect(() => {
    if (!open) return;
    prevActiveRef.current = activeConversationId ?? null;

    // Try to find an existing classroom conversation by title
    const desiredTitle = `Classroom: ${classroomTitle}`;
    let target = conversations.find(c => (c.title || '').toLowerCase() === desiredTitle.toLowerCase());

    const focusConversation = (id: string) => {
      setActiveConversation(id);
    };

    const makeAndFocus = async () => {
      await createNewConversation();
      // After creation, activeConversationId is set to new one
      const latest = useChatStore.getState().activeConversationId;
      if (latest) {
        renameConversation(latest, desiredTitle);
        focusConversation(latest);
      }
    };

    if (target) {
      focusConversation(target.id);
    } else {
      void makeAndFocus();
    }

    return () => {
      // Restore previous active conversation when the panel closes
      const prev = prevActiveRef.current;
      if (prev) setActiveConversation(prev);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, classroomId, classroomTitle]);

  const activeConversation = useChatStore.getState().conversations.find(c => c.id === useChatStore.getState().activeConversationId);
  const messages = activeConversation?.messages || [];

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          initial={{ x: '100%', opacity: 0 }}
          animate={{ x: 0, opacity: 1 }}
          exit={{ x: '100%', opacity: 0 }}
          transition={{ type: 'spring', damping: 25, stiffness: 200 }}
          className="fixed top-0 right-0 h-full w-full sm:w-[420px] bg-white dark:bg-[#1f1f1f] border-l border-dark-200 dark:border-dark-700 shadow-xl z-50 flex flex-col"
          role="dialog"
          aria-modal="true"
        >
          {/* Header */}
          <div className="flex items-center justify-between p-3 border-b border-dark-200 dark:border-dark-700">
            <div>
              <div className="text-sm text-dark-500 dark:text-dark-400">Mini Chat</div>
              <div className="text-base font-semibold text-dark-700 dark:text-white truncate">Classroom: {classroomTitle}</div>
            </div>
            <button onClick={onClose} className="p-1.5 rounded hover:bg-dark-100 dark:hover:bg-dark-700" aria-label="Close mini chat">
              <X className="w-4 h-4" />
            </button>
          </div>

          {/* Messages */}
          <div className="flex-1 overflow-y-auto px-3 py-4 aesthetic-scrollbar">
            <div className="space-y-4">
              {messages.map((m, i) => (
                <MessageBubble key={m.id || i} message={m as any} />
              ))}
              {isLoading ? <LoadingBubble /> : null}
            </div>
          </div>

          {/* Input pinned to bottom */}
          <div className="sticky bottom-0 border-t border-dark-200 dark:border-dark-700 bg-white dark:bg-[#1f1f1f]">
            <ChatInput />
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

