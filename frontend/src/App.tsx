import { useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate, useLocation } from 'react-router-dom';
import { ThemeProvider } from './components/ThemeProvider';
import { HeroPage } from './components/HeroPage';
import { ChatGPTLayout } from './components/ChatGPTLayout';
import { Classroom } from './components/Classroom';
import { CoursesPage } from './components/CoursesPage';
import { SchedulePage } from './components/SchedulePage';
import { MyVideosPage } from './components/MyVideosPage';
import { SignInPage } from './components/SignInPage';
import { SignUpPage } from './components/SignUpPage';
import { SettingsPage } from './components/SettingsPage';
import { useChatStore } from './store/chat-store';
import { useUser } from '@supabase/auth-helpers-react';
import { AnimatePresence, motion } from 'framer-motion';

function AnimatedRoutes() {
  const location = useLocation();
  const user = useUser();
  const setUserId = useChatStore((state) => state.setUserId);
  const loadConversationsFromBackend = useChatStore((state) => state.loadConversationsFromBackend);

  useEffect(() => {
    const initUser = async () => {
      const userId = user?.id || null;
      setUserId(userId);
      if (userId) {
        await loadConversationsFromBackend();
      }
    };
    initUser();
  }, [user, setUserId, loadConversationsFromBackend]);

  return (
    <AnimatePresence mode="wait">
      <motion.div
        key={location.pathname}
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        transition={{ duration: 0.3 }}
        className="flex-1 flex flex-col"
      >
        <Routes location={location}>
          <Route path="/" element={<HeroPage />} />
          <Route
            path="/chat"
            element={user ? <ChatGPTLayout /> : <Navigate to="/sign-in" replace />}
          />
          <Route
            path="/classroom"
            element={user ? <Classroom /> : <Navigate to="/sign-in" replace />}
          />
          <Route
            path="/courses"
            element={user ? <CoursesPage /> : <Navigate to="/sign-in" replace />}
          />
          <Route
            path="/schedule"
            element={user ? <SchedulePage /> : <Navigate to="/sign-in" replace />}
          />
          <Route
            path="/my-videos"
            element={user ? <MyVideosPage /> : <Navigate to="/sign-in" replace />}
          />
          <Route
            path="/settings"
            element={user ? <SettingsPage /> : <Navigate to="/sign-in" replace />}
          />
          <Route path="/sign-in/*" element={<SignInPage />} />
          <Route path="/sign-up/*" element={<SignUpPage />} />
        </Routes>
      </motion.div>
    </AnimatePresence>
  );
}

function App() {
  return (
    <div className="min-h-screen flex flex-col">
      <ThemeProvider>
        <Router>
          <AnimatedRoutes />
        </Router>
      </ThemeProvider>
    </div>
  );
}

export default App;
