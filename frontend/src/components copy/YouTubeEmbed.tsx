import React, { useState, useMemo } from 'react';
import { Play, ExternalLink } from 'lucide-react';

interface YouTubeEmbedProps {
    url: string;
    title?: string;
    thumbnail?: string;
    autoPlay?: boolean;
    className?: string;
}

/**
 * Extracts YouTube video ID from various URL formats:
 * - https://www.youtube.com/watch?v=VIDEO_ID
 * - https://youtu.be/VIDEO_ID
 * - https://www.youtube.com/embed/VIDEO_ID
 * - https://www.youtube.com/v/VIDEO_ID
 */
function extractYouTubeId(url: string): string | null {
    if (!url) return null;

    try {
        const urlObj = new URL(url);

        // youtube.com/watch?v=ID
        if (urlObj.hostname.includes('youtube.com') && urlObj.searchParams.has('v')) {
            return urlObj.searchParams.get('v');
        }

        // youtu.be/ID
        if (urlObj.hostname === 'youtu.be') {
            return urlObj.pathname.slice(1).split('?')[0];
        }

        // youtube.com/embed/ID or youtube.com/v/ID
        if (urlObj.hostname.includes('youtube.com')) {
            const match = urlObj.pathname.match(/\/(embed|v)\/([^/?]+)/);
            if (match) return match[2];
        }

        return null;
    } catch {
        // Fallback regex for malformed URLs
        const patterns = [
            /(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/|youtube\.com\/v\/)([a-zA-Z0-9_-]{11})/,
        ];
        for (const pattern of patterns) {
            const match = url.match(pattern);
            if (match) return match[1];
        }
        return null;
    }
}

export function YouTubeEmbed({
    url,
    title,
    thumbnail,
    autoPlay = false,
    className = ''
}: YouTubeEmbedProps) {
    const [isPlaying, setIsPlaying] = useState(autoPlay);
    const [error, setError] = useState(false);

    const videoId = useMemo(() => extractYouTubeId(url), [url]);

    if (!videoId) {
        return null;
    }

    const thumbnailUrl = thumbnail || `https://img.youtube.com/vi/${videoId}/maxresdefault.jpg`;
    const embedUrl = `https://www.youtube.com/embed/${videoId}?autoplay=1&rel=0`;
    const watchUrl = `https://www.youtube.com/watch?v=${videoId}`;

    if (error) {
        return (
            <a
                href={watchUrl}
                target="_blank"
                rel="noopener noreferrer"
                className={`block rounded-xl overflow-hidden bg-gray-100 dark:bg-white/5 border border-gray-200 dark:border-white/10 p-4 hover:bg-gray-200 dark:hover:bg-white/10 transition-colors ${className}`}
            >
                <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-lg bg-red-500 flex items-center justify-center">
                        <Play className="w-5 h-5 text-white" fill="white" />
                    </div>
                    <div className="flex-1 min-w-0">
                        <div className="text-sm font-medium text-gray-800 dark:text-white truncate">
                            {title || 'YouTube Video'}
                        </div>
                        <div className="text-xs text-gray-500 dark:text-gray-400 flex items-center gap-1">
                            <ExternalLink className="w-3 h-3" />
                            Watch on YouTube
                        </div>
                    </div>
                </div>
            </a>
        );
    }

    return (
        <div className={`relative rounded-xl overflow-hidden bg-black group ${className}`}>
            {isPlaying ? (
                <div className="relative w-full aspect-video">
                    <iframe
                        src={embedUrl}
                        title={title || 'YouTube Video'}
                        allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                        allowFullScreen
                        className="absolute inset-0 w-full h-full"
                        onError={() => setError(true)}
                    />
                </div>
            ) : (
                <button
                    onClick={() => setIsPlaying(true)}
                    className="relative w-full aspect-video cursor-pointer"
                >
                    {/* Thumbnail */}
                    <img
                        src={thumbnailUrl}
                        alt={title || 'Video thumbnail'}
                        className="w-full h-full object-cover"
                        onError={(e) => {
                            // Fallback to hqdefault if maxres doesn't exist
                            (e.target as HTMLImageElement).src = `https://img.youtube.com/vi/${videoId}/hqdefault.jpg`;
                        }}
                    />

                    {/* Gradient overlay */}
                    <div className="absolute inset-0 bg-gradient-to-t from-black/60 via-transparent to-transparent" />

                    {/* Play button */}
                    <div className="absolute inset-0 flex items-center justify-center">
                        <div className="w-16 h-16 sm:w-20 sm:h-20 rounded-full bg-red-600 flex items-center justify-center shadow-lg group-hover:scale-110 group-hover:bg-red-500 transition-all">
                            <Play className="w-7 h-7 sm:w-9 sm:h-9 text-white ml-1" fill="white" />
                        </div>
                    </div>

                    {/* Title bar at bottom */}
                    {title && (
                        <div className="absolute bottom-0 left-0 right-0 p-3 sm:p-4">
                            <div className="flex items-center gap-2">
                                <div className="w-8 h-8 rounded-md bg-red-600 flex items-center justify-center flex-shrink-0">
                                    <Play className="w-4 h-4 text-white" fill="white" />
                                </div>
                                <div className="flex-1 min-w-0">
                                    <div className="text-sm sm:text-base font-medium text-white truncate">
                                        {title}
                                    </div>
                                    <div className="text-xs text-white/70">
                                        YouTube
                                    </div>
                                </div>
                            </div>
                        </div>
                    )}
                </button>
            )}

            {/* External link button */}
            <a
                href={watchUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="absolute top-3 right-3 p-2 rounded-lg bg-black/50 hover:bg-black/70 text-white opacity-0 group-hover:opacity-100 transition-opacity"
                title="Open on YouTube"
                onClick={(e) => e.stopPropagation()}
            >
                <ExternalLink className="w-4 h-4" />
            </a>
        </div>
    );
}

// Utility to check if a URL is a YouTube URL
export function isYouTubeUrl(url: string): boolean {
    return extractYouTubeId(url) !== null;
}

// Utility to extract all YouTube URLs from text
export function extractYouTubeUrls(text: string): string[] {
    const urlPattern = /https?:\/\/(?:www\.)?(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)[a-zA-Z0-9_-]+(?:[?&][^\s)]*)?/g;
    const matches = text.match(urlPattern);
    return matches ? [...new Set(matches)] : [];
}
