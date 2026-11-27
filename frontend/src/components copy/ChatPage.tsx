import React from 'react';
import { Link } from 'react-router-dom';
// Remove unused imports
import { ChatContainer } from './ChatContainer';
import { Sidebar } from './Sidebar';
import { cn } from '../utils/cn';
import { useChatStore } from '../store/chat-store';
import { useTheme } from '../hooks/useTheme';
import ClassroomPage from './ClassroomPage';

export function ChatPage() {
  const { isMobileSidebarOpen, mainView, loading } = useChatStore();
  const { theme } = useTheme();

  return (
    <div className="flex h-screen bg-white dark:bg-dark-700 overflow-hidden">
      {/* Sidebar */}
      <div className="relative">
        <Sidebar />
      </div>
      
      {/* Main content area */}
      <main className={cn(
        "flex-1 flex flex-col transition-all duration-300 ease-in-out",
        "min-w-0" // Prevent flex item from overflowing
      )}>
        {/* Loading spinner overlay */}
        {loading && (
          <div className="absolute inset-0 flex items-center justify-center bg-white/80 dark:bg-dark-700/80 z-50">
            <div className="flex flex-col items-center gap-2">
              <div className="w-8 h-8 border-4 border-dark-300 dark:border-dark-600 border-t-dark-600 dark:border-t-dark-300 rounded-full animate-spin" />
              <span className="text-dark-700 dark:text-dark-200 font-medium">Loading your conversations...</span>
            </div>
          </div>
        )}
        {mainView === 'chat' ? <ChatContainer /> : <ClassroomPage />}
      </main>
      
      {/* Mobile sidebar overlay */}
      {isMobileSidebarOpen && (
        <div 
          className="fixed inset-0 bg-dark-700/50 z-40 lg:hidden"
          onClick={() => useChatStore.getState().toggleMobileSidebar()}
        />
      )}
    </div>
  );
}