import { useRef, useEffect } from 'react';
import { X, MessageCircle, User, Bot } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { Message } from '../types';
import { MathMarkdown } from './MathMarkdown';
import { WebSearchResults } from './WebSearchResults';

interface VoiceConversationPanelProps {
    isOpen: boolean;
    onClose: () => void;
    messages: Message[];
}


export function VoiceConversationPanel({ isOpen, onClose, messages }: VoiceConversationPanelProps) {
    const scrollRef = useRef<HTMLDivElement>(null);

    useEffect(() => {
        if (isOpen && scrollRef.current) {
            scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
        }
    }, [isOpen, messages]);

    const hasWebSearchResults = (msg: Message) => 
        msg.sources || msg.images || msg.videos || msg.type === 'web_search';

    return (
        <AnimatePresence>
            {isOpen && (
                <motion.div
                    initial={{ opacity: 0, x: -20 }}
                    animate={{ opacity: 1, x: 0 }}
                    exit={{ opacity: 0, x: -20 }}
                    transition={{ duration: 0.25, ease: [0.4, 0, 0.2, 1] }}
                    className="absolute top-0 left-0 bottom-0 w-[360px] z-40 flex flex-col"
                    style={{
                        background: 'linear-gradient(135deg, rgba(17, 24, 39, 0.98) 0%, rgba(17, 24, 39, 0.95) 100%)',
                        backdropFilter: 'blur(40px) saturate(180%)',
                        WebkitBackdropFilter: 'blur(40px) saturate(180%)',
                    }}
                >
                    <div className="absolute inset-0 bg-gradient-to-br from-white/[0.04] via-transparent to-white/[0.01] pointer-events-none" />
                    <div className="absolute inset-0 border border-white/[0.06] rounded-r-2xl pointer-events-none" />
                    <div className="absolute inset-y-0 right-0 w-px bg-gradient-to-b from-transparent via-white/10 to-transparent" />
                    
                    <div className="relative flex items-center justify-between px-5 py-4 border-b border-white/[0.06]">
                        <div className="flex items-center gap-3">
                            <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-white/10 to-white/5 flex items-center justify-center ring-1 ring-white/10">
                                <MessageCircle className="w-4 h-4 text-white/70" />
                            </div>
                            <div>
                                <h3 className="text-sm font-semibold text-white/90">Conversation</h3>
                                <p className="text-[10px] text-white/40">{messages.length} messages</p>
                            </div>
                        </div>
                        <button
                            onClick={onClose}
                            className="p-2 rounded-xl hover:bg-white/10 text-white/40 hover:text-white/70 transition-all"
                        >
                            <X className="w-4 h-4" />
                        </button>
                    </div>

                    <div ref={scrollRef} className="relative flex-1 overflow-y-auto p-4 space-y-4 aesthetic-scrollbar">
                        {messages.length === 0 ? (
                            <div className="flex flex-col items-center justify-center h-full text-center px-6">
                                <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-white/10 to-white/5 flex items-center justify-center mb-4 ring-1 ring-white/10">
                                    <MessageCircle className="w-7 h-7 text-white/30" />
                                </div>
                                <p className="text-sm font-medium text-white/50">No messages yet</p>
                                <p className="text-xs text-white/30 mt-2 max-w-[200px]">
                                    Start speaking to begin a conversation with the assistant
                                </p>
                            </div>
                        ) : (
                            messages.map((msg, idx) => (
                                <motion.div
                                    key={msg.id}
                                    initial={{ opacity: 0, y: 10 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    transition={{ delay: idx * 0.02, duration: 0.2 }}
                                    className={`flex gap-3 ${msg.role === 'user' ? 'flex-row-reverse' : ''}`}
                                >
                                    <div className={`w-8 h-8 rounded-xl flex items-center justify-center flex-shrink-0 ring-1 ${
                                        msg.role === 'user'
                                            ? 'bg-gradient-to-br from-sky-500/20 to-blue-500/10 ring-sky-500/20'
                                            : 'bg-gradient-to-br from-white/10 to-white/5 ring-white/10'
                                    }`}>
                                        {msg.role === 'user' ? (
                                            <User className="w-3.5 h-3.5 text-sky-400" />
                                        ) : (
                                            <Bot className="w-3.5 h-3.5 text-white/60" />
                                        )}
                                    </div>
                                    <div 
                                        className={`flex-1 text-sm leading-relaxed ${
                                            msg.role === 'assistant' && (msg.type === 'web_search' || hasWebSearchResults(msg))
                                                ? '' // No extra styling for web search results - let WebSearchResults handle it
                                                : `p-3.5 rounded-2xl ${
                                                    msg.role === 'user'
                                                        ? 'bg-gradient-to-br from-sky-500/15 to-blue-500/10 text-white/90 ring-1 ring-sky-500/20'
                                                        : 'bg-white/[0.04] text-white/80 ring-1 ring-white/[0.06]'
                                                }`
                                        }`}
                                        style={msg.role === 'assistant' && (msg.type === 'web_search' || hasWebSearchResults(msg)) ? {} : {
                                            backdropFilter: 'blur(10px)',
                                        }}
                                    >
                                        {/* Render web search results exactly like normal chat mode */}
                                        {msg.role === 'assistant' && (msg.type === 'web_search' || hasWebSearchResults(msg)) ? (
                                            <WebSearchResults message={msg} />
                                        ) : (
                                            <MathMarkdown content={msg.content} />
                                        )}
                                    </div>
                                </motion.div>
                            ))
                        )}
                    </div>
                </motion.div>
            )}
        </AnimatePresence>
    );
}
