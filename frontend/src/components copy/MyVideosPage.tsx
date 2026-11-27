import { useState, useEffect, useRef, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { 
  Video, Send, Play, ArrowLeft, Loader2, Plus, 
  MessageSquare, GraduationCap, BookOpen, Search, 
  User, Sun, Moon, Settings, LogOut, ChevronDown,
  PanelLeftClose, PanelLeftOpen, Trash2
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { useChatStore } from '../store/chat-store';
import { useTheme } from '../hooks/useTheme';
import { useSupabaseClient } from '@supabase/auth-helpers-react';
import { cn } from '../utils/cn';
import GraphBackground from './GraphBackground';
import { VideoPlayer } from './VideoPlayer';
import { TypewriterTitle } from './TypewriterTitle';

interface UserVideo {
    id: string;
    title: string;
    videoUrl: string;
    createdAt: Date;
    thumbnail?: string;
}

export function MyVideosPage() {
    const navigate = useNavigate();
    const { 
      createNewConversation, 
      setExclusiveMode, 
      addMessage, 
      conversations, 
      activeConversationId,
      setActiveConversation,
      deleteConversation
    } = useChatStore();
    const [inputValue, setInputValue] = useState('');
    const [isSubmitting, setIsSubmitting] = useState(false);
    const [selectedVideo, setSelectedVideo] = useState<string | null>(null);
    const [userVideos, setUserVideos] = useState<UserVideo[]>([]);
    const [isSidebarOpen, setIsSidebarOpen] = useState(true);
    const [isProfileDropdownOpen, setIsProfileDropdownOpen] = useState(false);
    const profileRef = useRef<HTMLDivElement>(null);
    const { theme, toggleTheme } = useTheme();
    const supabase = useSupabaseClient();

    // Extract videos from all conversations
    useEffect(() => {
        const videos: UserVideo[] = [];

        conversations.forEach((conv) => {
            conv.messages?.forEach((msg) => {
                const msgAny = msg as any;
                if (msgAny.video_url) {
                    videos.push({
                        id: `${conv.id}-${msg.id}`,
                        title: msgAny.video_title || conv.title || 'Generated Video',
                        videoUrl: msgAny.video_url,
                        createdAt: new Date(msg.timestamp || Date.now()),
                        thumbnail: msgAny.video_thumbnail,
                    });
                }
            });
        });

        // Sort by most recent first
        videos.sort((a, b) => b.createdAt.getTime() - a.createdAt.getTime());
        setUserVideos(videos);
    }, [conversations]);

    const handleSignOut = async () => {
        await supabase.auth.signOut();
        navigate('/');
    };

    useEffect(() => {
        const handleClickOutside = (event: MouseEvent) => {
            if (profileRef.current && !profileRef.current.contains(event.target as Node)) {
                setIsProfileDropdownOpen(false);
            }
        };
        document.addEventListener('mousedown', handleClickOutside);
        return () => document.removeEventListener('mousedown', handleClickOutside);
    }, []);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!inputValue.trim() || isSubmitting) return;

        setIsSubmitting(true);

        try {
            await createNewConversation();
            setExclusiveMode('video');
            navigate('/chat');
            setTimeout(async () => {
                await addMessage({
                    role: 'user',
                    content: inputValue.trim(),
                });
            }, 100);
        } catch (error) {
            console.error('Failed to create video chat:', error);
        } finally {
            setIsSubmitting(false);
        }
    };

    return (
        <GraphBackground className="min-h-screen font-sans dark:text-white text-gray-900 overflow-hidden">
            <div className="flex h-screen w-full bg-white dark:bg-[#050505] text-gray-900 dark:text-white font-sans overflow-hidden">
                
                {/* Sidebar (ChatGPT Style) */}
                <motion.aside
                    initial={false}
                    animate={{
                        width: isSidebarOpen ? 280 : 64,
                        opacity: 1,
                        x: 0,
                    }}
                    transition={{
                        duration: 0.2,
                        ease: "easeOut"
                    }}
                    className={cn(
                        "relative z-30 flex flex-col shrink-0 h-full border-r border-gray-200 dark:border-white/5 bg-gray-50/80 dark:bg-black/40 backdrop-blur-xl"
                    )}
                >
                    {isSidebarOpen ? (
                        <>
                            <div className="p-5 flex flex-col gap-4">
                                <div className="flex items-center justify-between pl-1">
                                    <div className="flex items-center gap-3">
                                        <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-gray-200 to-gray-100 dark:from-white/10 dark:to-white/5 ring-1 ring-gray-300 dark:ring-white/10 flex items-center justify-center shadow-lg">
                                            <Video className="w-4 h-4 text-gray-900 dark:text-white" />
                                        </div>
                                        <span className="font-medium text-lg tracking-tight text-gray-900 dark:text-white/90">
                                            My Videos
                                        </span>
                                    </div>
                                    <button
                                        onClick={() => setIsSidebarOpen(false)}
                                        className="p-1.5 rounded-md hover:bg-gray-200 dark:hover:bg-white/10 text-gray-500 dark:text-white/40 transition-colors"
                                    >
                                        <PanelLeftClose className="w-4 h-4" />
                                    </button>
                                </div>

                                <button
                                    onClick={() => navigate('/chat')}
                                    className="group flex items-center gap-2 w-full px-3 py-2.5 text-sm font-medium bg-gray-100 dark:bg-white/5 hover:bg-gray-200 dark:hover:bg-white/10 text-gray-900 dark:text-white/90 rounded-xl transition-all duration-200 border border-gray-200 dark:border-white/5 hover:border-gray-300 dark:hover:border-white/10 shadow-sm"
                                >
                                    <div className="p-0.5 rounded bg-gray-200 dark:bg-white/10 group-hover:scale-110 transition-transform duration-300">
                                        <Plus className="w-3.5 h-3.5" />
                                    </div>
                                    <span className="text-gray-700 dark:text-white/80 group-hover:text-gray-900 dark:group-hover:text-white">New Chat</span>
                                </button>
                            </div>

                            <div className="px-3 mb-4 space-y-0.5">
                                <button
                                    onClick={() => navigate('/classroom')}
                                    className="flex items-center gap-3 w-full px-3 py-2 text-[13px] text-gray-600 dark:text-white/50 hover:text-gray-900 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-white/5 rounded-lg transition-all duration-200 group"
                                >
                                    <GraduationCap className="w-4 h-4 opacity-60 group-hover:opacity-100 transition-opacity" />
                                    <span>Classroom</span>
                                </button>
                                <button
                                    onClick={() => navigate('/courses')}
                                    className="flex items-center gap-3 w-full px-3 py-2 text-[13px] text-gray-600 dark:text-white/50 hover:text-gray-900 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-white/5 rounded-lg transition-all duration-200 group"
                                >
                                    <BookOpen className="w-4 h-4 opacity-60 group-hover:opacity-100 transition-opacity" />
                                    <span>Courses</span>
                                </button>
                                <button
                                    onClick={() => navigate('/my-videos')}
                                    className="flex items-center gap-3 w-full px-3 py-2 text-[13px] bg-gray-200 dark:bg-white/10 text-gray-900 dark:text-white rounded-lg transition-all duration-200 group"
                                >
                                    <Video className="w-4 h-4 text-gray-900 dark:text-white" />
                                    <span>My Videos</span>
                                </button>
                            </div>

                            <div className="flex-1 overflow-y-auto px-3 pb-2 aesthetic-scrollbar">
                                <div className="text-[10px] font-bold text-gray-400 dark:text-white/20 px-3 mb-2 uppercase tracking-widest">
                                    History
                                </div>
                                <div className="space-y-0.5">
                                    {conversations.map((conversation) => (
                                        <div
                                            key={conversation.id}
                                            onClick={() => {
                                                setActiveConversation(conversation.id);
                                                navigate('/chat');
                                            }}
                                            className={cn(
                                                "group relative flex items-center gap-3 px-3 py-2.5 rounded-lg cursor-pointer transition-all duration-200 border border-transparent",
                                                activeConversationId === conversation.id
                                                    ? "bg-gray-200 dark:bg-white/10 text-gray-900 dark:text-white border-gray-300 dark:border-white/5 shadow-inner"
                                                    : "text-gray-600 dark:text-white/40 hover:text-gray-900 dark:hover:text-white/80 hover:bg-gray-100 dark:hover:bg-white/[0.03]"
                                            )}
                                        >
                                            <MessageSquare className="w-3.5 h-3.5 flex-shrink-0 opacity-50" />
                                            <span className="text-[13px] truncate flex-1">
                                                <TypewriterTitle title={conversation.title || 'New Chat Session'} speed={25} />
                                            </span>
                                            <div className="absolute right-2 opacity-0 group-hover:opacity-100 transition-opacity">
                                                <button
                                                    onClick={(e) => {
                                                        e.stopPropagation();
                                                        if (window.confirm('Delete this conversation?')) {
                                                            deleteConversation(conversation.id);
                                                        }
                                                    }}
                                                    className="p-1.5 hover:bg-red-500/20 rounded-md text-gray-400 dark:text-white/30 hover:text-red-600 dark:hover:text-red-300 transition-colors"
                                                >
                                                    <Trash2 className="w-3 h-3" />
                                                </button>
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            </div>

                            <div className="p-3 border-t border-gray-200 dark:border-white/5 bg-gray-100/50 dark:bg-black/20 backdrop-blur-md">
                                <div className="relative" ref={profileRef}>
                                    <button
                                        onClick={() => setIsProfileDropdownOpen(!isProfileDropdownOpen)}
                                        className={cn(
                                            "flex items-center gap-3 w-full px-2 py-2 rounded-xl transition-all duration-200 group border border-transparent",
                                            isProfileDropdownOpen ? "bg-gray-200 dark:bg-white/10 border-gray-300 dark:border-white/5" : "hover:bg-gray-200 dark:hover:bg-white/5"
                                        )}
                                    >
                                        <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-gray-200 to-gray-100 dark:from-white/10 dark:to-white/5 p-[1px] ring-1 ring-gray-300 dark:ring-white/10">
                                            <div className="w-full h-full rounded-full bg-white dark:bg-black/50 flex items-center justify-center backdrop-blur-sm">
                                                <User className="w-4 h-4 text-gray-700 dark:text-white/80" />
                                            </div>
                                        </div>
                                        <div className="flex-1 text-left min-w-0">
                                            <div className="text-xs font-medium text-gray-900 dark:text-white/90 truncate">User Account</div>
                                            <div className="text-[10px] text-gray-500 dark:text-white/40 truncate">Free Plan</div>
                                        </div>
                                        <ChevronDown className={cn("w-3.5 h-3.5 text-gray-500 dark:text-white/30 transition-transform duration-200", isProfileDropdownOpen && "rotate-180")} />
                                    </button>

                                    <AnimatePresence>
                                        {isProfileDropdownOpen && (
                                            <motion.div
                                                initial={{ opacity: 0, y: 10 }}
                                                animate={{ opacity: 1, y: 0 }}
                                                exit={{ opacity: 0, y: 10 }}
                                                className="absolute bottom-[calc(100%+8px)] left-0 right-0 p-1 bg-white dark:bg-[#0A0A0A] border border-gray-200 dark:border-white/10 rounded-xl shadow-2xl overflow-hidden backdrop-blur-xl ring-1 ring-gray-200 dark:ring-white/5 z-50"
                                            >
                                                <button onClick={toggleTheme} className="flex items-center gap-3 w-full px-3 py-2 hover:bg-gray-100 dark:hover:bg-white/10 rounded-lg transition-colors text-gray-700 dark:text-white/70 text-xs">
                                                    {theme === 'dark' ? <Sun className="w-3.5 h-3.5" /> : <Moon className="w-3.5 h-3.5" />}
                                                    <span>Appearance</span>
                                                </button>
                                                <button onClick={() => { setIsProfileDropdownOpen(false); navigate('/settings'); }} className="flex items-center gap-3 w-full px-3 py-2 hover:bg-gray-100 dark:hover:bg-white/10 rounded-lg transition-colors text-gray-700 dark:text-white/70 text-xs">
                                                    <Settings className="w-3.5 h-3.5" />
                                                    <span>Settings</span>
                                                </button>
                                                <div className="h-px bg-gray-200 dark:bg-white/5 my-1" />
                                                <button onClick={handleSignOut} className="flex items-center gap-3 w-full px-3 py-2 hover:bg-red-100 dark:hover:bg-red-500/10 hover:text-red-600 dark:hover:text-red-300 rounded-lg transition-colors text-gray-700 dark:text-white/70 text-xs">
                                                    <LogOut className="w-3.5 h-3.5" />
                                                    <span>Sign out</span>
                                                </button>
                                            </motion.div>
                                        )}
                                    </AnimatePresence>
                                </div>
                            </div>
                        </>
                    ) : (
                        <div className="flex flex-col items-center py-4 gap-3 h-full">
                            <button onClick={() => setIsSidebarOpen(true)} className="p-2 rounded-lg hover:bg-gray-200 dark:hover:bg-white/10 text-gray-500 dark:text-white/40 transition-colors">
                                <PanelLeftOpen className="w-5 h-5" />
                            </button>
                            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-gray-200 to-gray-100 dark:from-white/10 dark:to-white/5 ring-1 ring-gray-300 dark:ring-white/10 flex items-center justify-center shadow-lg">
                                <span className="text-gray-900 dark:text-white font-bold text-xs">T0</span>
                            </div>
                        </div>
                    )}
                </motion.aside>

                {/* Main Content */}
                <main className="flex-1 flex flex-col min-w-0 relative h-full overflow-hidden">
                    <div className="flex-1 overflow-y-auto aesthetic-scrollbar p-6">
                        <div className="max-w-5xl mx-auto space-y-8">
                            {/* Hero Section */}
                            <motion.div
                                initial={{ opacity: 0, y: 20 }}
                                animate={{ opacity: 1, y: 0 }}
                                className="text-center space-y-4"
                            >
                                <h1 className="text-4xl font-medium tracking-tight">
                                    <span className="shimmer-text">Generate Educational Videos</span>
                                </h1>
                                <p className="text-gray-500 dark:text-white/40 text-sm max-w-lg mx-auto">
                                    Transform your ideas into stunning educational animations instantly.
                                </p>
                            </motion.div>

                            {/* Video Creation Input */}
                            <motion.div
                                initial={{ opacity: 0, y: 20 }}
                                animate={{ opacity: 1, y: 0 }}
                                transition={{ delay: 0.1 }}
                                className="max-w-2xl mx-auto"
                            >
                                <form onSubmit={handleSubmit} className="relative group">
                                    <input
                                        type="text"
                                        value={inputValue}
                                        onChange={(e) => setInputValue(e.target.value)}
                                        placeholder="Explain quantum entanglement in 2D animation..."
                                        className="w-full px-6 py-4 pr-16 rounded-2xl border border-gray-200 dark:border-white/10 bg-white dark:bg-white/5 text-gray-900 dark:text-white placeholder-gray-400 dark:placeholder-white/30 focus:outline-none focus:ring-2 focus:ring-purple-500/50 dark:focus:ring-purple-400/50 transition-all shadow-xl text-base"
                                        disabled={isSubmitting}
                                    />
                                    <button
                                        type="submit"
                                        disabled={!inputValue.trim() || isSubmitting}
                                        className="absolute right-2 top-1/2 -translate-y-1/2 p-2.5 rounded-xl bg-gray-900 dark:bg-white text-white dark:text-black disabled:opacity-50 hover:opacity-90 transition-all shadow-md active:scale-95"
                                    >
                                        {isSubmitting ? <Loader2 className="w-5 h-5 animate-spin" /> : <Send className="w-5 h-5" />}
                                    </button>
                                </form>
                            </motion.div>

                            {/* Videos Section */}
                            <div className="space-y-4">
                                <div className="flex items-center justify-between">
                                    <h2 className="text-lg font-medium text-gray-900 dark:text-white/90 px-1">Your Library</h2>
                                    <span className="text-[10px] uppercase tracking-widest font-bold text-gray-400 dark:text-white/20">
                                        {userVideos.length} Items
                                    </span>
                                </div>

                                {userVideos.length === 0 ? (
                                    <div className="flex flex-col items-center justify-center py-20 bg-gray-50/50 dark:bg-white/[0.02] rounded-3xl border border-dashed border-gray-200 dark:border-white/10">
                                        <div className="w-16 h-16 rounded-full bg-gray-100 dark:bg-white/5 flex items-center justify-center mb-4">
                                            <Video className="w-8 h-8 text-gray-400 dark:text-white/20" />
                                        </div>
                                        <p className="text-gray-500 dark:text-white/40 text-sm">No videos generated yet.</p>
                                    </div>
                                ) : (
                                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                                        {userVideos.map((video, idx) => (
                                            <VideoCard key={video.id} video={video} onSelect={() => setSelectedVideo(video.videoUrl)} delay={idx * 0.05} />
                                        ))}
                                    </div>
                                )}
                            </div>
                        </div>
                    </div>
                </main>

                {/* Video Player Modal */}
                <AnimatePresence>
                    {selectedVideo && (
                        <motion.div
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            exit={{ opacity: 0 }}
                            className="fixed inset-0 bg-black/95 z-[100] flex items-center justify-center p-4 md:p-8 backdrop-blur-xl"
                            onClick={() => setSelectedVideo(null)}
                        >
                            <motion.div
                                initial={{ scale: 0.95, opacity: 0 }}
                                animate={{ scale: 1, opacity: 1 }}
                                exit={{ scale: 0.95, opacity: 0 }}
                                className="w-full max-w-5xl bg-black rounded-3xl overflow-hidden shadow-2xl ring-1 ring-white/10"
                                onClick={(e) => e.stopPropagation()}
                            >
                                <div className="absolute top-4 right-4 z-50">
                                    <button onClick={() => setSelectedVideo(null)} className="p-2 rounded-full bg-black/50 hover:bg-white/10 text-white/70 hover:text-white transition-colors backdrop-blur-md">
                                        <ArrowLeft className="w-5 h-5" />
                                    </button>
                                </div>
                                <VideoPlayer src={selectedVideo} />
                            </motion.div>
                        </motion.div>
                    )}
                </AnimatePresence>
            </div>
        </GraphBackground>
    );
}

function VideoCard({ video, onSelect, delay }: { video: UserVideo, onSelect: () => void, delay: number }) {
    const videoRef = useRef<HTMLVideoElement>(null);
    const [thumbnailReady, setThumbnailReady] = useState(false);
    
    // Set a random frame (between 0.5s and 2s) as the thumbnail
    const randomTime = useMemo(() => Math.random() * 1.5 + 0.5, []);

    return (
        <motion.button
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay }}
            onClick={onSelect}
            className="group relative aspect-video rounded-2xl overflow-hidden bg-gray-100 dark:bg-white/5 border border-gray-200 dark:border-white/10 hover:border-purple-500/50 dark:hover:border-purple-400/50 transition-all duration-300 shadow-sm hover:shadow-2xl hover:-translate-y-1"
        >
            {/* Dynamic Video Thumbnail */}
            <div className="absolute inset-0">
                <video
                    ref={videoRef}
                    src={`${video.videoUrl}#t=${randomTime}`}
                    className={cn(
                        "w-full h-full object-cover transition-opacity duration-500",
                        thumbnailReady ? "opacity-100" : "opacity-0"
                    )}
                    muted
                    playsInline
                    onLoadedData={() => setThumbnailReady(true)}
                />
                {!thumbnailReady && (
                    <div className="w-full h-full flex items-center justify-center bg-gray-50 dark:bg-white/[0.02]">
                        <Video className="w-8 h-8 text-gray-200 dark:text-white/5 animate-pulse" />
                    </div>
                )}
            </div>

            {/* Glass Overlays */}
            <div className="absolute inset-0 bg-black/0 group-hover:bg-black/40 transition-all duration-500 flex items-center justify-center">
                <div className="w-14 h-14 rounded-full bg-white/10 flex items-center justify-center opacity-0 group-hover:opacity-100 scale-75 group-hover:scale-100 transition-all duration-300 backdrop-blur-md border border-white/20 shadow-2xl">
                    <Play className="w-6 h-6 text-white ml-1 fill-white" />
                </div>
            </div>

            <div className="absolute bottom-0 left-0 right-0 p-4 bg-gradient-to-t from-black/90 via-black/40 to-transparent transform translate-y-2 group-hover:translate-y-0 transition-transform duration-300">
                <p className="text-sm font-medium text-white truncate text-left mb-1">{video.title}</p>
                <div className="flex items-center justify-between">
                    <span className="text-[10px] text-white/60 font-medium">
                        {video.createdAt.toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' })}
                    </span>
                    <span className="text-[10px] px-2 py-0.5 rounded-full bg-white/10 text-white/80 border border-white/10 backdrop-blur-md opacity-0 group-hover:opacity-100 transition-opacity">
                        Play Video
                    </span>
                </div>
            </div>
        </motion.button>
    );
}
