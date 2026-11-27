import React, { useEffect } from 'react';
import { useChatStore } from '../store/chat-store';
import { ThemeContext } from '../hooks/useTheme';

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const { theme, toggleTheme } = useChatStore();

  useEffect(() => {
    const root = window.document.documentElement;
    
    if (theme === 'dark') {
      root.classList.add('dark');
    } else {
      root.classList.remove('dark');
    }
  }, [theme]);

  return (
    <ThemeContext.Provider value={{ theme, toggleTheme }}>
      {children}
    </ThemeContext.Provider>
  );
}