import { useState, useEffect } from 'react';
import { X } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { Message } from '../types';
import { WebSearchResults } from './WebSearchResults';

interface WebResultsPanelProps {
    isOpen: boolean;
    onClose: () => void;
    message: Message | null;
    isSearching?: boolean;
}

// 3D Wireframe Globe Component - matches reference image with cyan wireframe and warm glow
function SpinningGlobe() {
    // Create latitude lines (horizontal circles at different heights)
    const latitudeLines = [];
    const numLatitudes = 8;
    for (let i = 0; i <= numLatitudes; i++) {
        const angle = (i / numLatitudes) * Math.PI;
        const y = Math.cos(angle);
        const radius = Math.sin(angle);
        latitudeLines.push({ y: y * 50, radius: radius * 100 });
    }

    // Create longitude lines
    const longitudeLines = [];
    const numLongitudes = 12;
    for (let i = 0; i < numLongitudes; i++) {
        const angle = (i / numLongitudes) * 360;
        longitudeLines.push({ rotation: angle });
    }

    return (
        <div className="relative w-16 h-16">
            {/* CSS for globe animations */}
            <style>{`
                @keyframes globeRotate3d {
                    from { transform: rotateY(0deg); }
                    to { transform: rotateY(360deg); }
                }
                @keyframes glowPulsePanel {
                    0%, 100% { 
                        box-shadow: 
                            0 0 30px 12px rgba(255, 200, 100, 0.3),
                            0 0 60px 25px rgba(255, 180, 80, 0.2),
                            0 0 90px 40px rgba(255, 160, 60, 0.1);
                    }
                    50% { 
                        box-shadow: 
                            0 0 40px 15px rgba(255, 200, 100, 0.4),
                            0 0 80px 30px rgba(255, 180, 80, 0.25),
                            0 0 100px 50px rgba(255, 160, 60, 0.15);
                    }
                }
                .globe-container-panel {
                    perspective: 600px;
                    transform-style: preserve-3d;
                }
                .globe-sphere-panel {
                    transform-style: preserve-3d;
                    animation: globeRotate3d 4s linear infinite;
                }
                .latitude-line-panel {
                    position: absolute;
                    border: 1.5px solid;
                    border-color: rgba(100, 220, 255, 0.7);
                    border-radius: 50%;
                    left: 50%;
                    top: 50%;
                    transform-style: preserve-3d;
                }
                .longitude-line-panel {
                    position: absolute;
                    width: 100%;
                    height: 100%;
                    border: 1.5px solid;
                    border-color: rgba(100, 220, 255, 0.7);
                    border-radius: 50%;
                    transform-style: preserve-3d;
                    left: 0;
                    top: 0;
                }
                .glow-ring-panel {
                    position: absolute;
                    inset: -4px;
                    border-radius: 50%;
                    animation: glowPulsePanel 2s ease-in-out infinite;
                }
            `}</style>

            {/* Warm glow effect around the globe */}
            <div className="glow-ring-panel" />

            {/* Extra glow layers for more depth */}
            <div
                className="absolute inset-0 rounded-full pointer-events-none"
                style={{
                    background: 'radial-gradient(circle, transparent 40%, rgba(255, 180, 80, 0.15) 60%, transparent 80%)',
                }}
            />

            {/* Sweep glow from left to right */}
            <motion.div
                className="absolute inset-0 rounded-full pointer-events-none overflow-hidden"
                style={{
                    background: 'linear-gradient(90deg, transparent 0%, rgba(255, 220, 150, 0.4) 50%, transparent 100%)',
                    filter: 'blur(6px)',
                }}
                animate={{
                    x: ['-100%', '100%'],
                }}
                transition={{
                    duration: 2,
                    repeat: Infinity,
                    ease: "easeInOut",
                }}
            />

            {/* Globe container with 3D perspective */}
            <div className="globe-container-panel w-full h-full relative">
                {/* Main rotating sphere */}
                <div className="globe-sphere-panel absolute inset-0">
                    {/* Latitude lines (horizontal circles) */}
                    {latitudeLines.map((line, i) => (
                        <div
                            key={`lat-${i}`}
                            className="latitude-line-panel"
                            style={{
                                width: `${line.radius}%`,
                                height: `${line.radius}%`,
                                transform: `translate(-50%, -50%) translateY(${line.y}%) rotateX(90deg)`,
                            }}
                        />
                    ))}

                    {/* Longitude lines (vertical half-circles going around) */}
                    {longitudeLines.map((line, i) => (
                        <div
                            key={`long-${i}`}
                            className="longitude-line-panel"
                            style={{
                                transform: `rotateY(${line.rotation}deg)`,
                            }}
                        />
                    ))}
                </div>
            </div>
        </div>
    );
}

// Shimmer text component
function ShimmerText({ text }: { text: string }) {
    return (
        <span className="relative text-lg font-semibold">
            <span className="text-white/40">{text}</span>
            <motion.span
                className="absolute inset-0 bg-gradient-to-r from-transparent via-white/90 to-transparent bg-clip-text text-transparent"
                style={{ backgroundSize: '200% 100%' }}
                animate={{ backgroundPosition: ['200% 0', '-200% 0'] }}
                transition={{ duration: 2, repeat: Infinity, ease: "linear" }}
            >
                {text}
            </motion.span>
        </span>
    );
}

function SearchingAnimation({ query }: { query?: string }) {
    const [dots, setDots] = useState('');

    useEffect(() => {
        const dotInterval = setInterval(() => {
            setDots(prev => prev.length >= 3 ? '' : prev + '.');
        }, 400);
        return () => clearInterval(dotInterval);
    }, []);

    return (
        <div className="flex flex-col items-center justify-center py-16 px-6">
            {/* Animated Globe */}
            <div className="mb-8">
                <SpinningGlobe />
            </div>

            {/* Status Text with shimmer */}
            <div className="text-center mb-6">
                <div className="mb-2">
                    <ShimmerText text={`Searching the web${dots}`} />
                </div>
                {query && (
                    <p className="text-sm text-white/40 max-w-[280px] truncate">
                        "{query}"
                    </p>
                )}
            </div>

            {/* Minimal progress indicator */}
            <div className="flex items-center gap-2">
                {[0, 1, 2].map((i) => (
                    <motion.div
                        key={i}
                        className="w-1.5 h-1.5 rounded-full bg-white/30"
                        animate={{ opacity: [0.3, 1, 0.3] }}
                        transition={{
                            duration: 1.2,
                            repeat: Infinity,
                            delay: i * 0.2
                        }}
                    />
                ))}
            </div>
        </div>
    );
}

export function WebResultsPanel({ isOpen, onClose, message, isSearching = false }: WebResultsPanelProps) {
    const hasResults = message && (message.sources || message.digest || message.answer);

    return (
        <AnimatePresence>
            {isOpen && (
                <motion.div
                    initial={{ opacity: 0, x: 20 }}
                    animate={{ opacity: 1, x: 0 }}
                    exit={{ opacity: 0, x: 20 }}
                    transition={{ duration: 0.25, ease: [0.4, 0, 0.2, 1] }}
                    className="absolute top-0 right-0 bottom-0 w-[440px] z-40 flex flex-col overflow-hidden rounded-l-2xl"
                    style={{
                        background: 'linear-gradient(135deg, rgba(10, 10, 10, 0.98) 0%, rgba(5, 5, 5, 0.95) 100%)',
                        backdropFilter: 'blur(40px) saturate(180%)',
                        WebkitBackdropFilter: 'blur(40px) saturate(180%)',
                    }}
                >
                    {/* Glass overlay effects */}
                    <div className="absolute inset-0 bg-gradient-to-br from-white/[0.02] via-transparent to-white/[0.01] pointer-events-none" />
                    <div className="absolute inset-0 border border-white/[0.06] rounded-l-2xl pointer-events-none" />
                    <div className="absolute inset-y-0 left-0 w-px bg-gradient-to-b from-transparent via-white/10 to-transparent" />

                    {/* Header */}
                    <div className="relative flex items-center justify-between px-5 py-4 border-b border-white/[0.06]">
                        <div className="flex items-center gap-3">
                            {/* Mini spinning globe for header */}
                            <div className="w-10 h-10 rounded-xl bg-white/[0.03] flex items-center justify-center ring-1 ring-white/10">
                                <div className="relative w-5 h-5">
                                    <motion.div
                                        className="absolute inset-0 rounded-full border border-white/20"
                                        animate={isSearching ? { rotateY: [0, 360] } : {}}
                                        transition={{ duration: 2, repeat: Infinity, ease: "linear" }}
                                    />
                                    <div className="absolute inset-0.5 rounded-full bg-white/5" />
                                    <div className="absolute inset-0 flex items-center justify-center">
                                        <div className="w-1 h-1 rounded-full bg-white/40" />
                                    </div>
                                </div>
                            </div>
                            <div>
                                <h3 className="text-sm font-semibold text-white/90">Web Search</h3>
                                <p className="text-[11px] text-white/40">
                                    {isSearching ? (
                                        <span className="flex items-center gap-1">
                                            <motion.span
                                                animate={{ opacity: [0.5, 1, 0.5] }}
                                                transition={{ duration: 1.5, repeat: Infinity }}
                                            >
                                                Searching...
                                            </motion.span>
                                        </span>
                                    ) : hasResults ? (
                                        `${message?.sources?.length || 0} sources found`
                                    ) : (
                                        'No results'
                                    )}
                                </p>
                            </div>
                        </div>
                        <button
                            onClick={onClose}
                            className="p-2 rounded-xl hover:bg-white/10 text-white/40 hover:text-white/70 transition-all"
                        >
                            <X className="w-4 h-4" />
                        </button>
                    </div>

                    {/* Content */}
                    <div className="relative flex-1 overflow-y-auto aesthetic-scrollbar">
                        {isSearching ? (
                            <SearchingAnimation query={message?.content} />
                        ) : hasResults ? (
                            <div className="p-5">
                                <WebSearchResults message={message!} compact />
                            </div>
                        ) : (
                            <div className="flex flex-col items-center justify-center h-full text-center px-6">
                                <div className="w-20 h-20 rounded-2xl bg-white/[0.03] flex items-center justify-center mb-6 ring-1 ring-white/10">
                                    <div className="relative w-10 h-10">
                                        <div className="absolute inset-0 rounded-full border border-white/20" />
                                        <div className="absolute inset-1 rounded-full bg-white/5" />
                                        <div className="absolute inset-0 flex items-center justify-center">
                                            <div className="w-2 h-2 rounded-full bg-white/30" />
                                        </div>
                                    </div>
                                </div>
                                <p className="text-sm font-medium text-white/50 mb-2">No search results</p>
                                <p className="text-xs text-white/30 max-w-[240px]">
                                    Ask me to search for something to see results here
                                </p>
                            </div>
                        )}
                    </div>
                </motion.div>
            )}
        </AnimatePresence>
    );
}
