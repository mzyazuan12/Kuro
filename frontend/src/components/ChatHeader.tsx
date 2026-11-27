import { useState, useRef, useEffect } from 'react';
import { Menu, Plus, Sun, Moon, User, Settings, HelpCircle, LogOut, ChevronDown, BarChart3 } from 'lucide-react';
import { useChatStore } from '../store/chat-store';
import { useTheme } from '../hooks/useTheme';
import { useSupabaseClient, useUser } from '@supabase/auth-helpers-react';
import { useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';

export function ChatHeader() {
  const { createNewConversation, addMessage, toggleMobileSidebar, graphMode, toggleGraphMode } = useChatStore();
  const { theme, toggleTheme } = useTheme();
  const supabase = useSupabaseClient();
  const user = useUser();
  const navigate = useNavigate();
  const [isProfileOpen, setIsProfileOpen] = useState(false);
  const [isGraphOpen, setIsGraphOpen] = useState(false);
  const [graphInput, setGraphInput] = useState('x^2');
  const profileRef = useRef<HTMLDivElement>(null);

  const handleSignOut = async () => {
    await supabase.auth.signOut();
    window.location.href = '/';
  };

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (profileRef.current && !profileRef.current.contains(event.target as Node)) {
        setIsProfileOpen(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const avatarUrl = user?.user_metadata?.avatar_url || user?.user_metadata?.picture;

  return (
    <header className="bg-white dark:bg-dark-700 border-b border-dark-200 dark:border-dark-700 px-4 py-3 flex items-center justify-between">
      <div className="flex items-center gap-3">
        <button
          onClick={toggleMobileSidebar}
          className="p-2 rounded-lg hover:bg-dark-100 dark:hover:bg-dark-700 lg:hidden transition-colors"
        >
          <Menu className="w-5 h-5 text-dark-600 dark:text-dark-300" />
        </button>
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg overflow-hidden flex items-center justify-center bg-green-600">
            {avatarUrl ? (
              <img src={avatarUrl} alt="PFP" className="w-full h-full object-cover" />
            ) : (
              <span className="text-white font-bold text-sm">T</span>
            )}
          </div>
          <h1 className="text-lg font-semibold text-dark-700 dark:text-white truncate max-w-md">
            Kuro
          </h1>
        </div>
      </div>

      <div className="flex items-center gap-2">
        <button
          onClick={createNewConversation}
          className="flex items-center gap-2 px-3 py-2 text-sm font-medium text-dark-700 dark:text-dark-200 bg-white dark:bg-dark-700 rounded-lg border border-dark-300 dark:border-dark-600 hover:bg-dark-50 dark:hover:bg-dark-700 transition-colors"
        >
          <Plus className="w-4 h-4" />
          <span className="hidden sm:inline">New chat</span>
        </button>

        {/* Graph button */}
        <button
          onClick={() => setIsGraphOpen(true)}
          className="flex items-center gap-2 px-3 py-2 text-sm font-medium text-dark-700 dark:text-dark-200 bg-white dark:bg-dark-700 rounded-lg border border-dark-300 dark:border-dark-600 hover:bg-dark-50 dark:hover:bg-dark-700 transition-colors"
          title="Open Grapher"
        >
          <BarChart3 className="w-4 h-4" />
          <span className="hidden sm:inline">Graph</span>
        </button>

        <button
          onClick={toggleTheme}
          className="p-2 rounded-lg hover:bg-dark-100 dark:hover:bg-dark-700 transition-colors"
          title={`Switch to ${theme === 'light' ? 'dark' : 'light'} mode`}
        >
          {theme === 'light' ? (
            <Moon className="w-5 h-5 text-dark-600 dark:text-dark-300" />
          ) : (
            <Sun className="w-5 h-5 text-dark-600 dark:text-dark-300" />
          )}
        </button>

        {/* Profile Dropdown */}
        <div className="relative" ref={profileRef}>
          <button
            onClick={() => setIsProfileOpen(!isProfileOpen)}
            className="flex items-center space-x-2 p-1 rounded-lg hover:bg-dark-100 dark:hover:bg-dark-700 transition-colors"
          >
            <div className="w-8 h-8 rounded-full overflow-hidden flex items-center justify-center bg-dark-300 dark:bg-dark-600 border border-dark-200 dark:border-dark-500">
              {avatarUrl ? (
                <img src={avatarUrl} alt="PFP" className="w-full h-full object-cover" />
              ) : (
                <User className="w-4 h-4 text-dark-600 dark:text-dark-300" />
              )}
            </div>
            <ChevronDown className="w-4 h-4 text-dark-600 dark:text-dark-300" />
          </button>

          <AnimatePresence>
            {isProfileOpen && (
              <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: 10 }}
                className="absolute right-0 mt-2 w-48 bg-white dark:bg-dark-700 rounded-lg shadow-lg border border-dark-200 dark:border-dark-600 py-1 z-50"
              >
                <button
                  onClick={() => { navigate('/settings'); setIsProfileOpen(false); }}
                  className="w-full px-4 py-2 text-left text-sm text-dark-700 dark:text-dark-300 hover:bg-dark-100 dark:hover:bg-dark-600 flex items-center space-x-2"
                >
                  <Settings className="w-4 h-4" />
                  <span>Settings</span>
                </button>
                <button className="w-full px-4 py-2 text-left text-sm text-dark-700 dark:text-dark-300 hover:bg-dark-100 dark:hover:bg-dark-600 flex items-center space-x-2">
                  <HelpCircle className="w-4 h-4" />
                  <span>Help</span>
                </button>
                <hr className="my-1 border-dark-200 dark:border-dark-600" />
                <button
                  onClick={handleSignOut}
                  className="w-full px-4 py-2 text-left text-sm text-red-600 dark:text-red-400 hover:bg-dark-100 dark:hover:bg-dark-600 flex items-center space-x-2"
                >
                  <LogOut className="w-4 h-4" />
                  <span>Sign out</span>
                </button>
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>

      {/* Graph Modal */}
      <AnimatePresence>
        {isGraphOpen && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-dark/40 backdrop-blur-sm">
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.95 }}
              className="bg-white dark:bg-dark-700 rounded-xl shadow-xl border border-dark-200 dark:border-dark-700 w-full max-w-md p-4"
            >
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2">
                  <BarChart3 className="w-4 h-4" />
                  <span className="font-medium">Plot an equation</span>
                </div>
                <button onClick={() => setIsGraphOpen(false)} className="px-2 py-1 text-sm rounded bg-dark-100 dark:bg-dark-700">Close</button>
              </div>
              <div className="space-y-3">
                <input
                  value={graphInput}
                  onChange={(e) => setGraphInput(e.target.value)}
                  placeholder="e.g., x^2, sin(x), x^3 + 2*x - 1, y = cos(x)"
                  className="w-full px-3 py-2 rounded border border-dark-300 dark:border-dark-600 bg-white dark:bg-dark-700 text-dark-700 dark:text-dark-100"
                />
                <div className="flex justify-end gap-2">
                  <button onClick={() => setIsGraphOpen(false)} className="px-3 py-2 rounded bg-dark-100 dark:bg-dark-700">Cancel</button>
                  <button
                    onClick={async () => {
                      setIsGraphOpen(false);
                      const content = graphInput.trim();
                      if (!content) return;
                      // ensure graph mode is on for this message
                      if (!graphMode) toggleGraphMode();
                      await addMessage({ role: 'user', content, image_data: undefined, image_filename: undefined });
                      // turn off graph mode after sending
                      setTimeout(() => { toggleGraphMode(); }, 0);
                    }}
                    className="px-3 py-2 rounded bg-dark text-white dark:bg-white dark:text-dark hover:opacity-90"
                  >
                    Plot
                  </button>
                </div>
                <div className="text-xs text-dark-500 dark:text-dark-400">
                  Supported: powers (^), sin, cos, tan, log, sqrt, exp, abs, pi, e. Examples: x^2, sin(x), y = cos(x).
                </div>
              </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </header>
  );
}
