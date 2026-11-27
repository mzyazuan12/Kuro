import { useEffect, useMemo, useState, useCallback, useRef } from 'react';
import { Check, ExternalLink, Play, Image as ImageIcon } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

interface WebSearchAnimationProps {
    onComplete?: () => void;
    duration?: number;
    prompt: string;
    intent?: string;
    queries?: string[];
    sources?: Array<{
        title?: string;
        url?: string;
        domain?: string;
        logo_url?: string | null;
    }>;
    maxQueries?: number;
    maxSources?: number;
    isStreaming?: boolean;
    streamingSources?: Array<{
        title?: string;
        url?: string;
        domain?: string;
        logo_url?: string | null;
    }>;
    enableStreaming?: boolean;
}

function safeHostname(url?: string): string | null {
    try {
        if (!url) return null;
        return new URL(url).hostname.replace(/^www\./, '');
    } catch {
        return null;
    }
}

function clampText(text: string, maxLen: number): string {
    const t = (text || '').trim().replace(/\s+/g, ' ');
    if (t.length <= maxLen) return t;
    return t.slice(0, Math.max(0, maxLen - 1)).trimEnd() + '…';
}

// ----------------------------------------------------------------------
// Redesigned 3D Wireframe Globe
// FIXED: Latitude lines stay within bounds
// FIXED: Faster spin speed
// ----------------------------------------------------------------------
function SpinningGlobe({ isComplete }: { isComplete: boolean }) {
    // Generate spherical coordinates
    const { latLines, longLines } = useMemo(() => {
        const lats = [];
        const longs = [];
        
        // Latitude (Horizontal rings)
        // BUG FIX: The translation range must be -50% to 50% (radius), not -100 to 100.
        const numLat = 7; 
        for (let i = 1; i < numLat; i++) {
            const angle = (i / numLat) * Math.PI; 
            const y = Math.cos(angle); 
            const scale = Math.sin(angle); 
            
            // We use 45 instead of 50 to leave a tiny bit of breathing room 
            // inside the container so borders don't get clipped.
            lats.push({ y: y * 45, scale });
        }

        // Longitude (Vertical meridians)
        const numLong = 6;
        for (let i = 0; i < numLong; i++) {
            const rotation = (i / numLong) * 180;
            longs.push({ rotation });
        }
        
        return { latLines: lats, longLines: longs };
    }, []);

    return (
        <div className="relative w-11 h-11 flex items-center justify-center">
            {/* CSS for the specific cyan neon glow look */}
            <style>{`
                @keyframes sphereSpin {
                    from { transform: rotateY(0deg) rotateZ(23.5deg); }
                    to { transform: rotateY(360deg) rotateZ(23.5deg); }
                }
                @keyframes pulseBlue {
                    0%, 100% { opacity: 0.8; filter: drop-shadow(0 0 8px rgba(34, 211, 238, 0.6)); }
                    50% { opacity: 1; filter: drop-shadow(0 0 12px rgba(34, 211, 238, 0.8)); }
                }
                .globe-perspective {
                    perspective: 400px;
                    transform-style: preserve-3d;
                }
                .globe-rotor {
                    width: 100%;
                    height: 100%;
                    position: relative;
                    transform-style: preserve-3d;
                    /* UPDATED: Changed from 8s to 3s for faster spin */
                    animation: sphereSpin 3s linear infinite; 
                }
                .paused .globe-rotor {
                    animation-play-state: paused;
                }
                /* Common wireframe styles */
                .wireframe-ring {
                    position: absolute;
                    top: 50%;
                    left: 50%;
                    border: 1px solid rgba(6, 182, 212, 0.6); /* Cyan-500 equivalent */
                    border-radius: 50%;
                    box-shadow: 0 0 4px rgba(6, 182, 212, 0.3);
                    transform-style: preserve-3d;
                    pointer-events: none;
                    box-sizing: border-box; /* Ensure border is included in dimensions */
                }
            `}</style>

            {/* Core Glow (Behind the wireframe) */}
            <div className="absolute inset-0 bg-cyan-500/20 blur-xl rounded-full" />
            
            {/* The 3D Scene */}
            <div className="globe-perspective w-full h-full">
                <div className="globe-rotor">
                    
                    {/* Longitude Lines (Vertical Circles) */}
                    {longLines.map((line, i) => (
                        <div
                            key={`long-${i}`}
                            className="wireframe-ring w-full h-full"
                            style={{
                                transform: `translate(-50%, -50%) rotateY(${line.rotation}deg)`,
                            }}
                        />
                    ))}

                    {/* Latitude Lines (Horizontal Rings at different heights) */}
                    {latLines.map((line, i) => (
                        <div
                            key={`lat-${i}`}
                            className="wireframe-ring w-full h-full"
                            style={{
                                // calculate the vertical offset properly
                                transform: `translate(-50%, -50%) translateY(${line.y}%) rotateX(90deg) scale(${line.scale})`,
                            }}
                        />
                    ))}
                    
                    {/* Outer glow aura attached to the sphere - always visible */}
                    <div className="absolute inset-[-10%] rounded-full border border-cyan-400/30 animate-[pulseBlue_2s_ease-in-out_infinite]" />
                </div>
            </div>
        </div>
    );
}

// Shimmer text component
function ShimmerText({ text, isActive }: { text: string; isActive: boolean }) {
    if (!isActive) {
        return <span className="text-sm font-medium text-white/70">{text}</span>;
    }

    return (
        <span className="relative text-sm font-medium">
            <span className="text-white/40">{text}</span>
            <motion.span
                className="absolute inset-0 bg-gradient-to-r from-transparent via-cyan-100/90 to-transparent bg-clip-text text-transparent"
                style={{
                    backgroundSize: '200% 100%',
                }}
                animate={{
                    backgroundPosition: ['200% 0', '-200% 0'],
                }}
                transition={{
                    duration: 2,
                    repeat: Infinity,
                    ease: "linear"
                }}
            >
                {text}
            </motion.span>
        </span>
    );
}

// Logo that appears and fades
function FadingLogo({
    source,
    delay,
    isVisible
}: {
    source: { domain?: string; logo_url?: string | null; url?: string };
    delay: number;
    isVisible: boolean;
}) {
    const [imgError, setImgError] = useState(false);
    const logoUrl = source.logo_url || (source.url ? `https://www.google.com/s2/favicons?domain=${safeHostname(source.url)}&sz=64` : null);

    if (!isVisible || !logoUrl || imgError) return null;

    return (
        <motion.div
            initial={{ opacity: 0, scale: 0.8 }}
            animate={{
                opacity: [0, 1, 1, 0],
                scale: [0.8, 1, 1, 0.9],
            }}
            transition={{
                duration: 2.5,
                delay,
                times: [0, 0.2, 0.7, 1],
                ease: "easeInOut"
            }}
            className="w-6 h-6 rounded-md bg-white/5 p-0.5 flex items-center justify-center border border-white/10"
        >
            <img
                src={logoUrl}
                alt=""
                className="w-full h-full rounded object-contain"
                loading="lazy"
                onError={() => setImgError(true)}
            />
        </motion.div>
    );
}

export function WebSearchAnimation({
    onComplete,
    duration = 5000,
    prompt,
    sources,
    maxSources = 12,
    isStreaming = false,
    streamingSources,
    enableStreaming = true,
}: WebSearchAnimationProps) {
    const [phase, setPhase] = useState<'searching' | 'compiling' | 'complete'>('searching');
    const [visibleLogoIndices, setVisibleLogoIndices] = useState<number[]>([]);
    const [streamingResults, setStreamingResults] = useState<{
        sources: Array<{
            title?: string;
            url?: string;
            domain?: string;
            snippet?: string;
            logo_url?: string | null;
        }>;
        videos: Array<{
            title?: string;
            url?: string;
            thumbnail?: string;
            description?: string;
            publisher?: string;
            duration?: string;
        }>;
        images: Array<{
            title?: string;
            url?: string;
            thumbnail?: string;
            source?: string;
        }>;
    }>({ sources: [], videos: [], images: [] });
    const eventSourceRef = useRef<EventSource | null>(null);
    const hasCompletedRef = useRef(false);
    const streamStartedRef = useRef(false);

    // Connect to streaming endpoint if enabled
    useEffect(() => {
        // Reset state when prompt changes
        if (prompt) {
            hasCompletedRef.current = false;
            streamStartedRef.current = false;
            setPhase('searching');
            setStreamingResults({ sources: [], videos: [], images: [] });
        }
    }, [prompt]);

    useEffect(() => {
        if (!enableStreaming || hasCompletedRef.current || streamStartedRef.current || phase === 'complete') {
            return;
        }
        
        streamStartedRef.current = true;
        let reader: ReadableStreamDefaultReader<Uint8Array> | null = null;
        let abortController: AbortController | null = null;
        let completionTimeout: number | null = null;
        
        const connectStream = async () => {
            try {
                const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:5000';
                abortController = new AbortController();
                
                const response = await fetch(`${apiUrl}/api/generate/web-search/stream`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({ prompt }),
                    signal: abortController.signal,
                });
                
                if (!response.body) {
                    streamStartedRef.current = false;
                    return;
                }
                
                reader = response.body.getReader();
                const decoder = new TextDecoder();
                let buffer = '';
                
                const processStream = async () => {
                    try {
                        while (true) {
                            const { done, value } = await reader!.read();
                            if (done) break;
                            
                            buffer += decoder.decode(value, { stream: true });
                            const lines = buffer.split('\n');
                            buffer = lines.pop() || '';
                            
                            for (const line of lines) {
                                if (line.startsWith('data: ')) {
                                    const dataStr = line.slice(6);
                                    if (dataStr.trim() === '[DONE]') {
                                        if (!hasCompletedRef.current) {
                                            hasCompletedRef.current = true;
                                            setPhase('compiling');
                                            completionTimeout = window.setTimeout(() => {
                                                setPhase('complete');
                                                onComplete?.();
                                            }, 1000);
                                        }
                                        return;
                                    }
                                    
                                    try {
                                        const data = JSON.parse(dataStr);
                                        if (data.type === 'source') {
                                            setStreamingResults(prev => ({
                                                ...prev,
                                                sources: [...prev.sources, {
                                                    title: data.title,
                                                    url: data.url,
                                                    domain: data.domain,
                                                    snippet: data.snippet,
                                                    logo_url: data.logo_url,
                                                }],
                                            }));
                                        } else if (data.type === 'video') {
                                            setStreamingResults(prev => ({
                                                ...prev,
                                                videos: [...prev.videos, {
                                                    title: data.title,
                                                    url: data.url,
                                                    thumbnail: data.thumbnail,
                                                    description: data.description,
                                                    publisher: data.publisher,
                                                    duration: data.duration,
                                                }],
                                            }));
                                        } else if (data.type === 'image') {
                                            setStreamingResults(prev => ({
                                                ...prev,
                                                images: [...prev.images, {
                                                    title: data.title,
                                                    url: data.url,
                                                    thumbnail: data.thumbnail,
                                                    source: data.source,
                                                }],
                                            }));
                                        } else if (data.type === 'complete') {
                                            if (!hasCompletedRef.current) {
                                                hasCompletedRef.current = true;
                                                setPhase('compiling');
                                                completionTimeout = window.setTimeout(() => {
                                                    setPhase('complete');
                                                    onComplete?.();
                                                }, 1000);
                                            }
                                        } else if (data.type === 'error') {
                                            console.error('Streaming error:', data.error);
                                        }
                                    } catch (e) {
                                        // Ignore parse errors
                                    }
                                }
                            }
                        }
                    } catch (error: any) {
                        if (error.name !== 'AbortError') {
                            console.error('Streaming error:', error);
                        }
                    } finally {
                        streamStartedRef.current = false;
                    }
                };
                
                processStream();
            } catch (error: any) {
                if (error.name !== 'AbortError') {
                    console.error('Streaming connection error:', error);
                }
                streamStartedRef.current = false;
            }
        };
        
        connectStream();
        
        return () => {
            if (completionTimeout) {
                window.clearTimeout(completionTimeout);
            }
            if (abortController) {
                abortController.abort();
            }
            if (reader) {
                reader.cancel();
            }
            streamStartedRef.current = false;
        };
    }, [prompt, enableStreaming, onComplete]);

    const displaySources = useMemo(() => {
        // Use streaming results if available, otherwise fall back to props
        const sourcesToUse = streamingResults.sources.length > 0 
            ? streamingResults.sources 
            : (streamingSources || sources || []);
        if (Array.isArray(sourcesToUse) && sourcesToUse.length > 0) {
            return sourcesToUse.slice(0, maxSources).map((s) => ({
                ...s,
                domain: s.domain || safeHostname(s.url) || 'source',
                logo_url: s.logo_url || (s.url ? `https://www.google.com/s2/favicons?domain=${safeHostname(s.url)}&sz=64` : null),
            }));
        }
        return [];
    }, [sources, streamingSources, streamingResults.sources, maxSources]);

    // Handle streaming sources - show logos as they arrive
    useEffect(() => {
        if (isStreaming && streamingSources) {
            const newIndices = streamingSources.map((_, i) => i);
            setVisibleLogoIndices(newIndices);
        }
    }, [isStreaming, streamingSources]);

    // Phase timing (only when streaming is disabled)
    useEffect(() => {
        if (isStreaming || enableStreaming || hasCompletedRef.current) return;

        const timers: number[] = [];

        // Show logos progressively during searching phase
        const logoInterval = 200;
        displaySources.forEach((_, i) => {
            timers.push(window.setTimeout(() => {
                setVisibleLogoIndices(prev => [...prev, i]);
            }, 400 + (i * logoInterval)));
        });

        // Transition to compiling phase
        const compilingStart = Math.max(600 + displaySources.length * logoInterval, 2000);
        timers.push(window.setTimeout(() => {
            if (!hasCompletedRef.current) {
                setPhase('compiling');
            }
        }, compilingStart));

        // Complete
        timers.push(window.setTimeout(() => {
            if (!hasCompletedRef.current) {
                hasCompletedRef.current = true;
                setPhase('complete');
                onComplete?.();
            }
        }, duration));

        return () => timers.forEach(t => window.clearTimeout(t));
    }, [displaySources.length, duration, onComplete, isStreaming, enableStreaming]);

    const getStatusText = useCallback(() => {
        switch (phase) {
            case 'searching': return 'Searching the web';
            case 'compiling': return 'Compiling information';
            case 'complete': return 'Organizing Searches';
            default: return 'Searching';
        }
    }, [phase]);

    return (
        <div className="w-full">
            {/* Main search indicator */}
            <div className="flex items-center gap-3 mb-4">
                <SpinningGlobe isComplete={false} />

                <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                        <ShimmerText
                            text={getStatusText()}
                            isActive={true}
                        />
                    </div>
                    <p className="text-xs text-white/30 truncate mt-0.5">
                        {clampText(prompt, 50)}
                    </p>
                </div>
            </div>

            {/* ChatGPT-style streaming results container */}
            <AnimatePresence>
                {(phase === 'searching' || phase === 'compiling') && enableStreaming && (
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0 }}
                        transition={{ duration: 0.3 }}
                        className="mt-4 rounded-lg border border-white/10 bg-black/40 backdrop-blur-sm p-4 max-h-[400px] overflow-y-auto"
                        style={{
                            scrollbarWidth: 'thin',
                            scrollbarColor: 'rgba(255,255,255,0.2) transparent',
                        }}
                    >
                        {/* Sources Section */}
                        {streamingResults.sources.length > 0 && (
                            <div className="mb-4">
                                <h4 className="text-xs font-semibold text-white/60 mb-2 uppercase tracking-wide">
                                    Sources ({streamingResults.sources.length})
                                </h4>
                                <div className="space-y-2">
                                    {streamingResults.sources.slice(0, 8).map((source, idx) => (
                                        <motion.a
                                            key={idx}
                                            href={source.url}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            initial={{ opacity: 0, x: -10 }}
                                            animate={{ opacity: 1, x: 0 }}
                                            transition={{ delay: idx * 0.05 }}
                                            className="flex items-start gap-3 p-2 rounded-md hover:bg-white/5 transition-colors group"
                                        >
                                            {source.logo_url && (
                                                <img
                                                    src={source.logo_url}
                                                    alt=""
                                                    className="w-4 h-4 rounded mt-0.5 flex-shrink-0"
                                                    onError={(e) => {
                                                        (e.target as HTMLImageElement).style.display = 'none';
                                                    }}
                                                />
                                            )}
                                            <div className="flex-1 min-w-0">
                                                <div className="flex items-center gap-2">
                                                    <p className="text-sm text-white/90 group-hover:text-white font-medium line-clamp-1">
                                                        {source.title || 'Untitled'}
                                                    </p>
                                                    <ExternalLink className="w-3 h-3 text-white/40 group-hover:text-white/60 flex-shrink-0" />
                                                </div>
                                                {source.domain && (
                                                    <p className="text-xs text-white/50 mt-0.5">
                                                        {source.domain}
                                                    </p>
                                                )}
                                                {source.snippet && (
                                                    <p className="text-xs text-white/60 mt-1 line-clamp-2">
                                                        {source.snippet}
                                                    </p>
                                                )}
                                            </div>
                                        </motion.a>
                                    ))}
                                </div>
                            </div>
                        )}

                        {/* Videos Section */}
                        {streamingResults.videos.length > 0 && (
                            <div className="mb-4">
                                <h4 className="text-xs font-semibold text-white/60 mb-2 uppercase tracking-wide flex items-center gap-2">
                                    <Play className="w-3 h-3" />
                                    Videos ({streamingResults.videos.length})
                                </h4>
                                <div className="grid grid-cols-2 gap-2">
                                    {streamingResults.videos.slice(0, 4).map((video, idx) => (
                                        <motion.a
                                            key={idx}
                                            href={video.url}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            initial={{ opacity: 0, scale: 0.95 }}
                                            animate={{ opacity: 1, scale: 1 }}
                                            transition={{ delay: idx * 0.05 }}
                                            className="group relative rounded-md overflow-hidden bg-white/5 hover:bg-white/10 transition-colors"
                                        >
                                            {video.thumbnail && (
                                                <div className="relative aspect-video bg-white/5">
                                                    <img
                                                        src={video.thumbnail}
                                                        alt={video.title || 'Video'}
                                                        className="w-full h-full object-cover"
                                                        onError={(e) => {
                                                            (e.target as HTMLImageElement).style.display = 'none';
                                                        }}
                                                    />
                                                    <div className="absolute inset-0 flex items-center justify-center bg-black/40 group-hover:bg-black/20 transition-colors">
                                                        <Play className="w-6 h-6 text-white/90" fill="currentColor" />
                                                    </div>
                                                </div>
                                            )}
                                            <div className="p-2">
                                                <p className="text-xs text-white/90 font-medium line-clamp-2 mb-1">
                                                    {video.title || 'Video'}
                                                </p>
                                                {video.publisher && (
                                                    <p className="text-xs text-white/50">
                                                        {video.publisher}
                                                    </p>
                                                )}
                                            </div>
                                        </motion.a>
                                    ))}
                                </div>
                            </div>
                        )}

                        {/* Images Section */}
                        {streamingResults.images.length > 0 && (
                            <div>
                                <h4 className="text-xs font-semibold text-white/60 mb-2 uppercase tracking-wide flex items-center gap-2">
                                    <ImageIcon className="w-3 h-3" />
                                    Images ({streamingResults.images.length})
                                </h4>
                                <div className="grid grid-cols-4 gap-2">
                                    {streamingResults.images.slice(0, 8).map((image, idx) => (
                                        <motion.a
                                            key={idx}
                                            href={image.url}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            initial={{ opacity: 0, scale: 0.95 }}
                                            animate={{ opacity: 1, scale: 1 }}
                                            transition={{ delay: idx * 0.03 }}
                                            className="group relative aspect-square rounded-md overflow-hidden bg-white/5 hover:bg-white/10 transition-colors"
                                        >
                                            {image.thumbnail && (
                                                <img
                                                    src={image.thumbnail}
                                                    alt={image.title || 'Image'}
                                                    className="w-full h-full object-cover group-hover:scale-105 transition-transform"
                                                    onError={(e) => {
                                                        (e.target as HTMLImageElement).style.display = 'none';
                                                    }}
                                                />
                                            )}
                                        </motion.a>
                                    ))}
                                </div>
                            </div>
                        )}

                        {/* Empty state */}
                        {streamingResults.sources.length === 0 && 
                         streamingResults.videos.length === 0 && 
                         streamingResults.images.length === 0 && (
                            <div className="text-center py-8">
                                <div className="inline-flex items-center gap-2 text-white/40 text-sm">
                                    <motion.div
                                        className="w-1 h-1 rounded-full bg-white/40"
                                        animate={{ opacity: [0.3, 1, 0.3] }}
                                        transition={{ duration: 1.5, repeat: Infinity }}
                                    />
                                    <span>Searching the web...</span>
                                </div>
                            </div>
                        )}
                    </motion.div>
                )}
            </AnimatePresence>

            {/* Floating logos section */}
            <AnimatePresence>
                {phase !== 'complete' && displaySources.length > 0 && (
                    <motion.div
                        initial={{ opacity: 0, y: 8 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0 }}
                        transition={{ duration: 0.2 }}
                        className="space-y-3"
                    >
                        {/* Logos grid - appearing and fading */}
                        <div className="flex flex-wrap gap-2 min-h-[32px]">
                            {visibleLogoIndices.map((idx) => {
                                const src = displaySources[idx];
                                if (!src) return null;
                                return (
                                    <FadingLogo
                                        key={`${src.domain}-${idx}`}
                                        source={src}
                                        delay={0}
                                        isVisible={true}
                                    />
                                );
                            })}
                        </div>

                        {/* Status indicator */}
                        <motion.div
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            className="flex items-center gap-2 text-xs text-white/30"
                        >
                            <motion.div
                                className="w-1 h-1 rounded-full bg-cyan-400"
                                animate={{ opacity: [0.3, 1, 0.3] }}
                                transition={{ duration: 1.5, repeat: Infinity }}
                            />
                            <span>
                                {phase === 'searching'
                                    ? `Found ${visibleLogoIndices.length} sources`
                                    : `Processing ${visibleLogoIndices.length} sources`
                                }
                            </span>
                        </motion.div>
                    </motion.div>
                )}
            </AnimatePresence>

            {/* Complete state - show all source pills */}
            <AnimatePresence>
                {phase === 'complete' && displaySources.length > 0 && (
                    <motion.div
                        initial={{ opacity: 0, y: 8 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.3 }}
                        className="flex flex-wrap gap-2"
                    >
                        {displaySources.slice(0, 8).map((src, i) => (
                            <motion.div
                                key={i}
                                initial={{ opacity: 0, scale: 0.9 }}
                                animate={{ opacity: 1, scale: 1 }}
                                transition={{ duration: 0.2, delay: i * 0.03 }}
                                className="flex items-center gap-2 px-2.5 py-1.5 rounded-lg bg-white/[0.03] border border-white/[0.06]"
                            >
                                {src.logo_url && (
                                    <img
                                        src={src.logo_url}
                                        alt=""
                                        className="w-4 h-4 rounded object-contain"
                                        loading="lazy"
                                    />
                                )}
                                <span className="text-xs text-white/50 max-w-[80px] truncate">
                                    {src.domain}
                                </span>
                                <Check className="w-3 h-3 text-white/40" />
                            </motion.div>
                        ))}
                    </motion.div>
                )}
            </AnimatePresence>
        </div>
    );
}