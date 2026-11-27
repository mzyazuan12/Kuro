import React, { useState, useRef, useEffect } from 'react';
import { Video, Search, Zap, Loader2, ArrowUp, FileText, Brain, GraduationCap, X, BookOpen, Layers, ScrollText, BarChart3, Code2, Copy, Globe, AlertTriangle } from 'lucide-react';
import { useChatStore } from '../store/chat-store';
import { useUIStore } from '../store/ui-store';
import { useSpeechRecognition } from '../hooks/useSpeechRecognition';
import { cn } from '../utils/cn';
import { motion, AnimatePresence } from 'framer-motion';

interface AttachedFile {
  name: string;
  type: string;
  data: string; // Base64 or DataURL
  isImage: boolean;
}

export function ChatInput() {
  const getPersistedInput = () => {
    if (typeof window === 'undefined') return '';
    try { return localStorage.getItem('chat-input-draft') || ''; } catch { return ''; }
  };

  const [input, setInput] = useState(getPersistedInput());
  const [attachedFiles, setAttachedFiles] = useState<AttachedFile[]>([]);
  const [isToolsOpen, setIsToolsOpen] = useState(false);
  const [isDragging, setIsDragging] = useState(false);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const {
    addMessage, isLoading, activeConversationId, conversations,
    videoMode, flashcardMode, webSearchMode, deepResearchMode, practiceExamMode, courseBuilderMode, thinkMode,
    scrollVideoMode, videoMode3, graphMode, codeMode, cloneMode, isCodeChatAtCapacity,
    toggleVideoMode, toggleFlashcardMode, toggleWebSearchMode, toggleDeepResearchMode, togglePracticeExamMode, toggleCourseBuilderMode, toggleThinkMode,
    toggleScrollVideoMode, toggleVideoMode3, toggleGraphMode, toggleCodeMode, toggleCloneMode
  } = useChatStore();

  const { setIsVoiceModalOpen, openCodeSandbox } = useUIStore();

  const { transcript } = useSpeechRecognition();

  const activeConversation = conversations.find(conv => conv.id === activeConversationId);
  const hasMessages = activeConversation?.messages && activeConversation.messages.length > 0;

  // Code mode capacity check
  const codeChatAtCapacity = codeMode && isCodeChatAtCapacity();
  const codeRequestCount = codeMode ? (activeConversation?.codeRequestCount || 0) : 0;
  const maxCodeRequests = codeMode ? (activeConversation?.maxCodeRequests || 7) : 7;

  const handleDragEnter = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  };

  const handleDragLeave = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);

    const files = Array.from(e.dataTransfer.files);
    if (files.length > 0) {
      processFiles(files);
    }
  };

  const processFiles = (files: File[]) => {
    const currentCount = attachedFiles.length;
    const remaining = 15 - currentCount;
    const filesToAdd = files.slice(0, remaining);

    if (files.length > remaining) {
      alert(`Limit reached. You can only attach up to 15 files. Added ${remaining} files.`);
    }

    Promise.all(filesToAdd.map(file => new Promise<AttachedFile>((resolve) => {
      const reader = new FileReader();
      reader.onload = (e) => {
        const result = e.target?.result as string;
        resolve({
          name: file.name,
          type: file.type || 'application/octet-stream',
          data: result,
          isImage: file.type.startsWith('image/')
        });
      };
      reader.readAsDataURL(file);
    }))).then(newFiles => {
      setAttachedFiles(prev => [...prev, ...newFiles]);
    });
  };

  const persistInput = (value: string) => {
    try {
      if (value.trim()) localStorage.setItem('chat-input-draft', value);
      else localStorage.removeItem('chat-input-draft');
    } catch { }
  };

  const handleInputChange = (value: string) => {
    setInput(value);
    persistInput(value);
  };

  useEffect(() => {
    if (transcript) handleInputChange(transcript);
  }, [transcript]);

  // Auto-prefix input when Clone Mode is activated
  useEffect(() => {
    if (cloneMode && !input.startsWith("clone this URL:")) {
      setInput("clone this URL: ");
      if (textareaRef.current) {
        textareaRef.current.focus();
      }
    }
  }, [cloneMode]);

  const handleSubmit = async (e?: React.FormEvent) => {
    e?.preventDefault();
    if (!input.trim() && attachedFiles.length === 0 || isLoading) return;

    const messageContent = input.trim();
    setInput('');
    persistInput('');

    if (textareaRef.current) textareaRef.current.style.height = 'auto';

    // Open code sandbox sidebar when code mode is active
    // For clone mode, show an initial loading state with empty Next.js project structure
    if (codeMode) {
      if (cloneMode) {
        // For clone mode, immediately show file explorer with Next.js project skeleton
        openCodeSandbox(
          '// Loading cloned website...',
          'tsx',
          {
            'app/page.tsx': { code: '// Cloning website...', language: 'tsx' },
            'app/layout.tsx': { code: '// Loading...', language: 'tsx' },
            'app/globals.css': { code: '/* Loading styles... */', language: 'css' },
            'package.json': { code: '{}', language: 'json' },
          },
          false // Don't show streaming animation for clones
        );
      } else {
        openCodeSandbox('', 'javascript');
      }
    }

    const messagePayload: any = {
      role: 'user',
      content: messageContent || "Uploaded files",
    };

    // Auto-prefix for clone mode if user deleted it or if it's missing (though effect covers most cases)
    // Also handle "intelligent" clone requests where user just types "Netflix"
    if (cloneMode) {
      const clonePrefix = "clone this URL:";
      // If message doesn't start with prefix, check if it's a URL or just a name
      if (!messageContent.toLowerCase().startsWith(clonePrefix.toLowerCase())) {
        // If it looks like a direct URL or just a name, treat it as a clone target
        messagePayload.content = `${clonePrefix} ${messageContent}`;
      }
    }

    if (attachedFiles.length > 0) {
      // Compatibility: Backend might still expect single file fields
      // and we also send the new 'attachments' array.
      const firstImage = attachedFiles.find(f => f.isImage);
      const firstFile = attachedFiles.find(f => !f.isImage);

      if (firstImage) {
        messagePayload.image_data = firstImage.data;
        messagePayload.image_filename = firstImage.name;
      }
      if (firstFile) {
        const base64Data = firstFile.data.split(',')[1] || firstFile.data;
        messagePayload.file_data_base64 = base64Data;
        messagePayload.file_name = firstFile.name;
        messagePayload.file_mime = firstFile.type;
      }

      // New multi-attachment payload
      messagePayload.attachments = attachedFiles.map(f => ({
        name: f.name,
        type: f.type,
        data: f.data.split(',')[1] || f.data,
        isImage: f.isImage
      }));
    }

    await addMessage(messagePayload);

    setAttachedFiles([]);
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const adjustTextareaHeight = () => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 200)}px`;
    }
  };

  const handleFileUpload = (event: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(event.target.files || []);
    if (files.length === 0) return;
    processFiles(files);
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  // All tools for chips display (includes research mode)
  const allTools = [
    { id: 'think', label: 'Think', icon: Brain, active: thinkMode, toggle: toggleThinkMode, color: 'text-gray-700 dark:text-white/80', bg: 'bg-gray-100 dark:bg-white/10 border-gray-200 dark:border-white/10' },
    { id: 'web', label: 'Search', icon: Globe, active: webSearchMode, toggle: toggleWebSearchMode, color: 'text-gray-700 dark:text-white/80', bg: 'bg-gray-100 dark:bg-white/10 border-gray-200 dark:border-white/10' },
    { id: 'code', label: 'Code', icon: Code2, active: codeMode, toggle: toggleCodeMode, color: 'text-gray-700 dark:text-white/80', bg: 'bg-gray-100 dark:bg-white/10 border-gray-200 dark:border-white/10' },
    { id: 'clone', label: 'Clone', icon: Copy, active: cloneMode, toggle: toggleCloneMode, color: 'text-gray-700 dark:text-white/80', bg: 'bg-gray-100 dark:bg-white/10 border-gray-200 dark:border-white/10' },
    { id: 'video', label: 'Video', icon: Video, active: videoMode, toggle: toggleVideoMode, color: 'text-gray-700 dark:text-white/80', bg: 'bg-gray-100 dark:bg-white/10 border-gray-200 dark:border-white/10' },
    { id: 'scroll-video', label: 'Scroll Video', icon: ScrollText, active: scrollVideoMode, toggle: toggleScrollVideoMode, color: 'text-gray-700 dark:text-white/80', bg: 'bg-gray-100 dark:bg-white/10 border-gray-200 dark:border-white/10' },
    { id: 'video3', label: 'Video Mode 3', icon: Video, active: videoMode3, toggle: toggleVideoMode3, color: 'text-gray-700 dark:text-white/80', bg: 'bg-gray-100 dark:bg-white/10 border-gray-200 dark:border-white/10' },
    { id: 'graph', label: 'Graph', icon: BarChart3, active: graphMode, toggle: toggleGraphMode, color: 'text-gray-700 dark:text-white/80', bg: 'bg-gray-100 dark:bg-white/10 border-gray-200 dark:border-white/10' },
    { id: 'exam', label: 'Exam', icon: GraduationCap, active: practiceExamMode, toggle: togglePracticeExamMode, color: 'text-gray-700 dark:text-white/80', bg: 'bg-gray-100 dark:bg-white/10 border-gray-200 dark:border-white/10' },
    { id: 'flash', label: 'Cards', icon: Zap, active: flashcardMode, toggle: toggleFlashcardMode, color: 'text-gray-700 dark:text-white/80', bg: 'bg-gray-100 dark:bg-white/10 border-gray-200 dark:border-white/10' },
    { id: 'course', label: 'Course', icon: Layers, active: courseBuilderMode, toggle: toggleCourseBuilderMode, color: 'text-gray-700 dark:text-white/80', bg: 'bg-gray-100 dark:bg-white/10 border-gray-200 dark:border-white/10' },
    { id: 'deep', label: 'Research', icon: BookOpen, active: deepResearchMode, toggle: toggleDeepResearchMode, color: 'text-gray-700 dark:text-white/80', bg: 'bg-gray-100 dark:bg-white/10 border-gray-200 dark:border-white/10' },
  ];

  // Tools for Dropdown - excluding research mode
  const tools = allTools.filter(tool => tool.id !== 'deep');

  return (
    <div
      className="w-full px-4 pb-6 pt-2"
      onDragEnter={handleDragEnter}
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
    >
      <div className={cn("mx-auto transition-all duration-300 relative", hasMessages ? "max-w-4xl" : "max-w-3xl")}>

        {/* Drag & Drop Overlay */}
        {isDragging && (
          <div className="absolute inset-x-0 -top-24 bottom-0 z-50 flex flex-col items-center justify-center bg-white/60 dark:bg-black/60 backdrop-blur-md rounded-3xl border-2 border-dashed border-gray-400 dark:border-white/30 animate-in fade-in duration-200">
            <div className="flex flex-col items-center gap-3 text-gray-700 dark:text-white">
              <div className="p-4 rounded-full bg-gray-100 dark:bg-white/10">
                <img
                  src="/icons/attach-dark.png"
                  alt="Attach"
                  className="w-8 h-8 dark:hidden"
                />
                <img
                  src="/icons/attach-light.png"
                  alt="Attach"
                  className="w-8 h-8 hidden dark:block"
                />
              </div>
              <span className="font-medium">Drop files to attach</span>
              <span className="text-xs opacity-60">Images, PDFs, Documents and Code files</span>
            </div>
          </div>
        )}

        {/* File Preview Container - Now ABOVE the input */}
        {attachedFiles.length > 0 && (
          <div className="mb-3 flex flex-wrap gap-2 animate-in fade-in slide-in-from-bottom-2 duration-200">
            {attachedFiles.map((file, index) => (
              <div key={index} className="relative group">
                <div className="p-2 bg-gray-100 dark:bg-white/10 rounded-xl border border-gray-200 dark:border-white/10 shadow-sm flex items-center gap-3 pr-4">
                  {file.isImage ? (
                    <div className="relative w-10 h-10 rounded-lg overflow-hidden bg-gray-200 dark:bg-black/20">
                      <img src={file.data} alt="Preview" className="w-full h-full object-cover" />
                    </div>
                  ) : (
                    <div className="w-10 h-10 rounded-lg bg-red-100 dark:bg-red-500/20 flex items-center justify-center text-red-500 dark:text-red-400">
                      <FileText className="w-5 h-5" />
                    </div>
                  )}
                  <div className="flex flex-col max-w-[150px]">
                    <span className="text-xs font-medium text-gray-700 dark:text-white/90 truncate">{file.name}</span>
                    <span className="text-[10px] text-gray-500 dark:text-white/50 uppercase">{file.type.split('/')[1] || 'FILE'}</span>
                  </div>
                  <button
                    onClick={() => setAttachedFiles(prev => prev.filter((_, i) => i !== index))}
                    className="p-1 rounded-full hover:bg-gray-200 dark:hover:bg-white/20 text-gray-500 dark:text-white/40 transition-colors ml-1"
                  >
                    <X className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Input Container */}
        <div className={cn(
          "relative group rounded-3xl border bg-white/80 dark:bg-neutral-900/60 backdrop-blur-xl shadow-2xl transition-all duration-200",
          isLoading ? "rainbow-heartbeat-border border-transparent" : "border-gray-200 dark:border-white/10 hover:border-gray-300 dark:hover:border-white/20 hover:bg-gray-50 dark:hover:bg-neutral-900/80"
        )}>
          {/* Code Mode Capacity Warning */}
          {codeMode && (
            <div className={cn(
              "flex items-center justify-between px-4 py-2 text-sm border-b",
              codeChatAtCapacity
                ? "bg-amber-50 dark:bg-amber-500/10 border-amber-200 dark:border-amber-500/20 text-amber-700 dark:text-amber-400"
                : "bg-gray-50 dark:bg-white/5 border-gray-200 dark:border-white/10 text-gray-600 dark:text-white/50"
            )}>
              <span className="font-medium">
                {codeChatAtCapacity
                  ? "Chat capacity reached. Branch to continue."
                  : `Code Mode (${codeRequestCount}/${maxCodeRequests} requests)`}
              </span>
              {codeChatAtCapacity && (
                <span className="text-xs opacity-70">Select an artifact to branch</span>
              )}
            </div>
          )}

          {/* Text Area */}
          <textarea
            ref={textareaRef}
            value={input}
            onChange={(e) => handleInputChange(e.target.value)}
            onKeyDown={handleKeyPress}
            onInput={adjustTextareaHeight}
            placeholder={codeChatAtCapacity ? "Chat capacity reached..." : (isLoading ? "Kuro is thinking..." : "Ask anything...")}
            className="w-full px-5 py-4 bg-transparent border-none outline-none text-gray-900 dark:text-white placeholder-gray-500 dark:placeholder-white/30 resize-none min-h-[56px] max-h-[200px]"
            rows={1}
            disabled={(isLoading && !input) || codeChatAtCapacity}
          />

          {/* Toolbar Bottom */}
          <div className="flex items-center justify-between px-3 pb-3 pt-1">
            <div className="flex items-center gap-2 flex-wrap">
              {/* Attachment */}
              <button
                onClick={() => fileInputRef.current?.click()}
                className="p-2 rounded-full hover:bg-gray-100 dark:hover:bg-white/10 transition-all font-medium flex items-center gap-2 group"
                title="Attach file"
              >
                <img
                  src="/icons/attach-dark.png"
                  alt="Attach"
                  className="w-5 h-5 dark:hidden opacity-50 hover:opacity-80 transition-opacity"
                />
                <img
                  src="/icons/attach-light.png"
                  alt="Attach"
                  className="w-5 h-5 hidden dark:block opacity-50 hover:opacity-80 transition-opacity"
                />
              </button>

              {/* New Tools Button */}
              <div className="relative">
                <button
                  onClick={() => setIsToolsOpen(!isToolsOpen)}
                  className={cn(
                    "flex items-center gap-2 px-3 py-1.5 rounded-xl transition-all text-sm font-medium border",
                    isToolsOpen
                      ? "bg-gray-200 dark:bg-white/10 text-gray-900 dark:text-white border-gray-300 dark:border-white/5"
                      : "text-gray-600 dark:text-white/50 hover:text-gray-900 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-white/5 border-gray-200 dark:border-white/5"
                  )}
                >
                  <Layers className="w-4 h-4" />
                  <span>Toolkit</span>
                </button>

                <AnimatePresence>
                  {isToolsOpen && (
                    <motion.div
                      initial={{ opacity: 0, scale: 0.95, y: 10 }}
                      animate={{ opacity: 1, scale: 1, y: 0 }}
                      exit={{ opacity: 0, scale: 0.95, y: 10 }}
                      transition={{ duration: 0.2 }}
                      className="absolute bottom-full left-0 mb-3 w-48 p-1 bg-white dark:bg-[#0A0A0A] border border-gray-200 dark:border-white/10 rounded-xl shadow-2xl backdrop-blur-xl ring-1 ring-gray-200 dark:ring-white/5 z-50 origin-bottom-left"
                    >
                      <div className="text-[10px] uppercase font-semibold text-gray-500 dark:text-white/30 px-3 py-2">Available Tools</div>
                      {tools.map(tool => (
                        <button
                          key={tool.id}
                          onClick={() => { tool.toggle(); setIsToolsOpen(false); }}
                          className={cn(
                            "w-full flex items-center justify-between px-3 py-2 rounded-lg text-sm transition-colors text-left",
                            tool.active ? "bg-gray-100 dark:bg-white/10 text-gray-900 dark:text-white" : "text-gray-700 dark:text-white/60 hover:text-gray-900 dark:hover:text-white hover:bg-gray-50 dark:hover:bg-white/5"
                          )}
                        >
                          <div className="flex items-center gap-3">
                            <tool.icon className={cn("w-4 h-4", tool.active ? tool.color : "text-gray-500 dark:text-white/40")} />
                            {tool.label}
                            {(tool.id === 'scroll-video' || tool.id === 'video3') && (
                              <AlertTriangle className="w-3.5 h-3.5 text-amber-500 dark:text-amber-400" />
                            )}
                          </div>
                          {(tool.id === 'code' || tool.id === 'video' || tool.id === 'clone') && (
                            <span className="text-[10px] font-medium text-gray-500 dark:text-white/40 tracking-wide">ALPHA</span>
                          )}
                        </button>
                      ))}
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>

              {/* Active Mode Indicators - Beside Tools Button */}
              {allTools.filter(tool => tool.active).map((tool) => (
                <button
                  key={tool.id}
                  onClick={tool.toggle}
                  className={cn(
                    "flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-medium border transition-all duration-200",
                    "bg-gray-100 dark:bg-white/5 border-gray-200 dark:border-white/10",
                    "text-gray-900 dark:text-white/90",
                    "hover:bg-gray-200 dark:hover:bg-white/10 hover:border-gray-300 dark:hover:border-white/5"
                  )}
                >
                  <tool.icon className="w-3.5 h-3.5" />
                  {tool.label}
                  <X className="w-3 h-3 ml-1 opacity-50 hover:opacity-100 transition-opacity" />
                </button>
              ))}
            </div>

            <div className="flex items-center gap-2">
              {/* Voice */}
              <button
                onClick={() => setIsVoiceModalOpen(true)}
                className="p-2 rounded-full hover:bg-gray-100 dark:hover:bg-white/10 transition-all"
              >
                <img
                  src="/icons/voice-dark.png"
                  alt="Voice"
                  className="w-5 h-5 dark:hidden opacity-50 hover:opacity-80 transition-opacity"
                />
                <img
                  src="/icons/voice-light.png"
                  alt="Voice"
                  className="w-5 h-5 hidden dark:block opacity-50 hover:opacity-80 transition-opacity"
                />
              </button>

              {/* Send Button */}
              <button
                onClick={() => handleSubmit()}
                disabled={(!input.trim() && attachedFiles.length === 0) || isLoading}
                className={cn(
                  "flex items-center justify-center w-9 h-9 rounded-full transition-all duration-200",
                  (input.trim() || attachedFiles.length > 0) && !isLoading
                    ? "bg-gray-900 dark:bg-white text-white dark:text-black hover:scale-105 shadow-lg shadow-gray-900/10 dark:shadow-white/10"
                    : "bg-gray-200 dark:bg-white/10 text-gray-400 dark:text-white/20 cursor-not-allowed"
                )}
              >
                {isLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <ArrowUp className="w-4 h-4" />}
              </button>
            </div>
          </div>
        </div>

        <input
          ref={fileInputRef}
          type="file"
          onChange={handleFileUpload}
          className="hidden"
          multiple
          accept="image/*,.pdf,.doc,.docx,.txt,.py,.js,.ts,.tsx,.jsx,.html,.css,.json,.c,.cpp,.h,.java,.rb,.go,.rs,.php,.sql,.sh,.bat,.yaml,.yml,.toml,.xml"
        />

        <div className="text-center mt-3">
          <p className="text-[11px] text-gray-400 dark:text-white/20">
            AI can make mistakes. Please verify important information.
          </p>
        </div>
      </div>
    </div>
  );
}
