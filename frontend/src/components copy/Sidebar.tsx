import React from 'react';
import { Trash2, X, Plus, MessageSquare, LogOut, BookOpen, Home, User, Settings } from 'lucide-react';
import { Link, useNavigate } from 'react-router-dom';
import { cn } from '../utils/cn';
import { useChatStore } from '../store/chat-store';
import { ConversationItem } from './ConversationItem';
import { useSupabaseClient, useUser } from '@supabase/auth-helpers-react';
import { KuroLogoMini } from './KuroLogo';

export function Sidebar() {
  const {
    conversations,
    activeConversationId,
    clearConversations,
    deleteAllConversations,
    isMobileSidebarOpen,
    toggleMobileSidebar,
    mainView,
    setMainView,
    createNewConversation
  } = useChatStore();
  const supabase = useSupabaseClient();
  const user = useUser();
  const navigate = useNavigate();

  const handleSignOut = async () => {
    await supabase.auth.signOut();
    localStorage.removeItem('supabaseUserId');
    window.location.href = '/';
  };

  const avatarUrl = user?.user_metadata?.avatar_url || user?.user_metadata?.picture;
  const displayName = user?.user_metadata?.full_name || user?.user_metadata?.name || user?.email?.split('@')[0] || 'User';

  return (
    <aside
      className={cn(
        "fixed inset-y-0 left-0 z-50 w-64 bg-dark-700 flex flex-col transition-transform duration-300 ease-in-out lg:relative lg:translate-x-0 border-r border-dark-700",
        isMobileSidebarOpen ? "translate-x-0" : "-translate-x-full"
      )}
    >
      {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-dark-700">
          <div className="flex items-center space-x-3">
            <KuroLogoMini size={32} />
            <Link to="/" className="flex items-center space-x-2 text-white hover:text-dark-300 transition-colors">
              <span className="text-sm font-semibold">Kuro</span>
            </Link>
          </div>
        <button
          onClick={toggleMobileSidebar}
          className="p-1.5 rounded-lg hover:bg-dark-700 lg:hidden transition-colors"
        >
          <X className="w-4 h-4 text-dark-400" />
        </button>
      </div>

      {/* New Chat Button */}
      <div className="p-4">
        <button
          onClick={createNewConversation}
          className="flex items-center gap-3 w-full px-4 py-3 text-sm font-medium text-white bg-dark-700 hover:bg-dark-700 rounded-lg transition-colors border border-dark-600 shadow-sm"
        >
          <Plus className="w-4 h-4" />
          <span>New chat</span>
        </button>
      </div>

      {/* Conversations List */}
      <div className="flex-1 overflow-y-auto px-4 bg-dark-700 aesthetic-scrollbar">
        <div className="space-y-2">
          {conversations.map((conversation) => (
            <ConversationItem
              key={conversation.id}
              conversation={conversation}
              isActive={conversation.id === activeConversationId}
            />
          ))}
        </div>
      </div>

      {/* Bottom Actions */}
      <div className="p-4 border-t border-dark-700 space-y-2">
        {/* Navigation Buttons */}
        <button
          onClick={() => setMainView(mainView === 'classroom' ? 'chat' : 'classroom')}
          className="flex items-center gap-3 w-full px-3 py-2 text-sm font-medium text-dark-300 hover:text-white hover:bg-dark-700 rounded-lg transition-colors"
        >
          {mainView === 'classroom' ? (
            <>
              <MessageSquare className="w-4 h-4" />
              <span>Back to Chat</span>
            </>
          ) : (
            <>
              <BookOpen className="w-4 h-4" />
              <span>My Classrooms</span>
            </>
          )}
        </button>

        {/* Delete All Conversations */}
        <button
          onClick={async () => {
            if (window.confirm('Are you sure you want to delete ALL conversations? This action cannot be undone.')) {
              await deleteAllConversations();
            }
          }}
          className="flex items-center gap-3 w-full px-3 py-2 text-sm font-medium text-dark-300 hover:text-white hover:bg-dark-700 rounded-lg transition-colors"
        >
          <Trash2 className="w-4 h-4" />
          <span>Delete all conversations</span>
        </button>
      </div>
    </aside>
  );
}