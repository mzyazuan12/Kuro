import React from 'react';
import { MessageSquare, Trash } from 'lucide-react';
import { cn } from '../utils/cn';
import { Conversation } from '../types';
import { useChatStore } from '../store/chat-store';
import { TypewriterTitle } from './TypewriterTitle';

interface ConversationItemProps {
  conversation: Conversation;
  isActive: boolean;
}

export function ConversationItem({ conversation, isActive }: ConversationItemProps) {
  const { setActiveConversation, deleteConversation } = useChatStore();
  
  const handleClick = () => {
    setActiveConversation(conversation.id);
  };
  
  const handleDelete = (e: React.MouseEvent) => {
    e.stopPropagation();
    deleteConversation(conversation.id);
  };
  
  return (
    <div
      onClick={handleClick}
      className={cn(
        "flex items-center justify-between px-3 py-2.5 rounded-lg cursor-pointer group transition-colors",
        isActive 
          ? "bg-dark-700 text-white" 
          : "text-dark-300 hover:bg-dark-700 hover:text-white"
      )}
    >
      <div className="flex items-center gap-3 overflow-hidden">
        <MessageSquare className="w-4 h-4 flex-shrink-0" />
        <span className="text-sm font-medium truncate min-w-0">
          <TypewriterTitle 
            title={conversation.title || 'New Chat Session'} 
            speed={25}
          />
        </span>
      </div>
      
      <button
        onClick={handleDelete}
        className="p-1.5 rounded-md opacity-0 group-hover:opacity-100 hover:bg-dark-600 dark:hover:bg-dark-500 hover:text-white transition-all"
      >
        <Trash className="w-3.5 h-3.5" />
      </button>
    </div>
  );
}