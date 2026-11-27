import React from 'react';
import { ChatGPTLayout } from './ChatGPTLayout';

// Since ChatGPTLayout now handles the full layout (sidebar + main area + input),
// ChatContainer essentially just mounts that or wraps it if you have global providers here.
// Based on the request, I will alias this to return the ChatGPTLayout to ensure the full redesign is used.

export function ChatContainer() {
  return (
    <div className="h-full w-full bg-neutral-950 text-neutral-100">
       <ChatGPTLayout />
    </div>
  );
}
