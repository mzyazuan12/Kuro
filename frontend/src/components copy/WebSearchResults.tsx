import { useMemo, useState, useEffect } from 'react';
import { Message } from '../types';
import {
  ExternalLink, Play,
  Copy, Check
} from 'lucide-react';
import { TypewriterMarkdown } from './TypewriterMarkdown';
import { MathMarkdown } from './MathMarkdown';
import { YouTubeEmbed, isYouTubeUrl } from './YouTubeEmbed';
import { motion, AnimatePresence } from 'framer-motion';

interface WebSearchResultsProps {
  message: Message;
  compact?: boolean;
}

interface Source {
  id: number;
  title: string;
  url: string;
  domain?: string;
  logo_url?: string;
  summary?: string;
  summary_llm?: string;
  type?: string;
}

// Persistent storage for seen messages - survives refresh
const getSeenMessages = (): Set<string> => {
  try {
    const stored = localStorage.getItem('web-search-seen-messages');
    return new Set(stored ? JSON.parse(stored) : []);
  } catch {
    return new Set();
  }
};

const markMessageAsSeen = (messageId: string) => {
  try {
    const seen = getSeenMessages();
    seen.add(messageId);
    // Keep only last 100 messages to prevent localStorage bloat
    const arr = Array.from(seen).slice(-100);
    localStorage.setItem('web-search-seen-messages', JSON.stringify(arr));
  } catch {
    // Silently fail
  }
};

// Image card for the grid
function ImageCard({ image, onClick }: { image: any; onClick: () => void }) {
  const [loaded, setLoaded] = useState(false);
  
  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: loaded ? 1 : 0.5 }}
      className="relative aspect-square rounded-lg overflow-hidden cursor-pointer group bg-white/[0.02]"
      onClick={onClick}
    >
      <img
        src={image.thumbnail || image.image}
        alt={image.title || ''}
        className="w-full h-full object-cover"
        loading="lazy"
        onLoad={() => setLoaded(true)}
      />
      <div className="absolute inset-0 bg-black/0 group-hover:bg-black/50 transition-colors flex items-center justify-center">
        <ExternalLink className="w-4 h-4 text-white opacity-0 group-hover:opacity-100 transition-opacity" />
      </div>
    </motion.div>
  );
}

// Video card for the grid
function VideoCard({ video }: { video: any }) {
  const isYT = video.url && isYouTubeUrl(video.url);

  if (isYT) {
    return (
      <div className="mb-2">
        <YouTubeEmbed
          url={video.url}
          title={video.title}
          thumbnail={video.thumbnail}
        />
      </div>
    );
  }

  return (
    <a
      href={video.url}
      target="_blank"
      rel="noreferrer"
      className="flex gap-2 p-2 rounded-lg hover:bg-white/[0.03] transition-colors group"
    >
      <div className="relative w-20 h-14 bg-black/40 rounded overflow-hidden flex-shrink-0">
        {video.thumbnail ? (
          <img src={video.thumbnail} className="w-full h-full object-cover" alt="" />
        ) : (
          <div className="w-full h-full flex items-center justify-center bg-white/[0.03]">
            <Play className="w-4 h-4 text-white/30" />
          </div>
        )}
        <div className="absolute inset-0 flex items-center justify-center">
          <div className="w-6 h-6 rounded-full bg-black/70 flex items-center justify-center group-hover:scale-110 transition-transform">
            <Play className="w-3 h-3 text-white ml-0.5" fill="white" />
          </div>
        </div>
      </div>
      <div className="flex-1 min-w-0 py-0.5">
        <h5 className="text-xs font-medium text-white/80 line-clamp-2 group-hover:text-white transition-colors">
          {video.title}
        </h5>
        {video.publisher && (
          <span className="text-[10px] text-white/40">{video.publisher}</span>
        )}
      </div>
    </a>
  );
}

// Link card for the grid
function LinkCard({ source }: { source: Source }) {
  const favicon = source.logo_url ||
    (source.url ? `https://www.google.com/s2/favicons?domain=${new URL(source.url).hostname}&sz=64` : null);

  return (
    <a
      href={source.url}
      target="_blank"
      rel="noreferrer"
      className="flex items-start gap-2 p-2 rounded-lg hover:bg-white/[0.03] transition-colors group"
    >
      {favicon && (
        <img src={favicon} alt="" className="w-4 h-4 rounded mt-0.5 flex-shrink-0" loading="lazy" />
      )}
      <div className="flex-1 min-w-0">
        <h5 className="text-xs font-medium text-white/80 line-clamp-2 group-hover:text-white transition-colors">
          {source.title}
        </h5>
        <span className="text-[10px] text-white/40 truncate block">
          {source.domain || (source.url ? new URL(source.url).hostname : '')}
        </span>
      </div>
      <ExternalLink className="w-3 h-3 text-white/20 opacity-0 group-hover:opacity-100 transition-opacity flex-shrink-0 mt-0.5" />
    </a>
  );
}

export function WebSearchResults({ message, compact = false }: WebSearchResultsProps) {
  const { digest, sources, last_updated, images, videos, answer } = message;
  const [copied, setCopied] = useState(false);
  const [expandedImage, setExpandedImage] = useState<string | null>(null);

  // Track if this message has been seen before (persists across refresh)
  const messageId = message.id || '';
  const [alreadySeen, setAlreadySeen] = useState(() => {
    if (!messageId) return false;
    return getSeenMessages().has(messageId);
  });
  const [isTypewriterDone, setIsTypewriterDone] = useState(alreadySeen);

  // Mark message as seen when typewriter completes
  useEffect(() => {
    if (isTypewriterDone && messageId && !alreadySeen) {
      markMessageAsSeen(messageId);
      setAlreadySeen(true);
    }
  }, [isTypewriterDone, messageId, alreadySeen]);

  const hasImages = Array.isArray(images) && images.length > 0;
  const hasVideos = Array.isArray(videos) && videos.length > 0;
  const hasSources = Array.isArray(sources) && sources.length > 0;

  const answerContent = useMemo(() => {
    const a = (answer || '').trim();
    if (a) return a;

    const summaries = (sources || [])
      .slice(0, 6)
      .map((s: any) => {
        const summ = String(s.summary_llm || s.summary || '').trim();
        const sid = s.id;
        if (summ && summ.length > 30 && sid) {
          return `${summ} [${sid}]`;
        }
        return '';
      })
      .filter(Boolean);

    if (summaries.length > 0) {
      return summaries.join('\n\n');
    }

    const bullets = (digest?.bullets || [])
      .map((b: any) => {
        const text = b.text?.trim();
        const cites = (b.cite_ids || []).map((id: number) => `[${id}]`).join('');
        return text ? `• ${text}${cites ? ` ${cites}` : ''}` : '';
      })
      .filter(Boolean);

    return bullets.join('\n\n');
  }, [answer, digest, sources]);

  const handleCopy = () => {
    const text = answerContent + '\n\n---\nSources:\n' +
      (sources || []).map((s: any) => `[${s.id}] ${s.title} - ${s.url}`).join('\n');
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const youtubeVideos = useMemo(() => {
    if (!hasVideos) return [];
    return (videos || []).filter((v: any) => v.url && isYouTubeUrl(v.url));
  }, [videos, hasVideos]);

  const otherVideos = useMemo(() => {
    if (!hasVideos) return [];
    return (videos || []).filter((v: any) => v.url && !isYouTubeUrl(v.url));
  }, [videos, hasVideos]);

  const allVideos = [...youtubeVideos, ...otherVideos];

  // Determine how many columns to show
  const columnCount = [hasImages, hasVideos, hasSources].filter(Boolean).length;

  return (
    <div className={`w-full max-w-none ${compact ? 'space-y-4' : 'space-y-6'}`}>
      {/* Main answer content */}
      <div className="prose prose-invert max-w-none">
        {answerContent ? (
          <div className="text-[15px] leading-relaxed text-white/90">
            {!alreadySeen ? (
              <TypewriterMarkdown
                content={answerContent}
                enabled={!alreadySeen}
                onDone={() => {
                  setIsTypewriterDone(true);
                }}
              />
            ) : (
              <MathMarkdown content={answerContent} />
            )}
          </div>
        ) : (
          <p className="text-white/40 text-sm">
            No results found. Try a different query.
          </p>
        )}
      </div>

      {/* Results matrix table */}
      <AnimatePresence>
        {isTypewriterDone && (hasImages || hasVideos || hasSources) && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3 }}
          >
            {/* Copy button and timestamp */}
            <div className="flex items-center gap-3 flex-wrap mb-4">
              <button
                onClick={handleCopy}
                className="flex items-center gap-1.5 px-3 py-1.5 text-xs rounded-lg bg-white/[0.04] hover:bg-white/[0.08] text-white/70 transition-colors border border-white/[0.06]"
              >
                {copied ? <Check className="w-3.5 h-3.5 text-white/60" /> : <Copy className="w-3.5 h-3.5" />}
                {copied ? 'Copied' : 'Copy'}
              </button>

              {last_updated && (
                <span className="text-[10px] text-white/30">
                  Updated {new Date(last_updated).toLocaleTimeString()}
                </span>
              )}
            </div>

            {/* Matrix table layout - Images | Videos | Links */}
            <div 
              className="grid gap-0"
              style={{ 
                gridTemplateColumns: columnCount === 3 ? '1fr 1fr 1fr' : 
                                    columnCount === 2 ? '1fr 1fr' : '1fr'
              }}
            >
              {/* Images column */}
              {hasImages && (
                <div className={`${columnCount > 1 ? 'pr-4 border-r border-white/[0.06]' : ''}`}>
                  <h4 className="text-xs font-medium text-white/50 uppercase tracking-wider mb-3 pb-2 border-b border-white/[0.06]">
                    Images
                  </h4>
                  <div className={`grid ${compact ? 'grid-cols-2 gap-2' : 'grid-cols-3 gap-2'}`}>
                    {(images || []).slice(0, compact ? 6 : 9).map((img: any, i: number) => (
                      <ImageCard
                        key={i}
                        image={img}
                        onClick={() => setExpandedImage(img.url || img.image)}
                      />
                    ))}
                  </div>
                  {(images?.length || 0) > (compact ? 6 : 9) && (
                    <p className="text-[10px] text-white/30 mt-2 text-center">
                      +{(images?.length || 0) - (compact ? 6 : 9)} more
                    </p>
                  )}
                </div>
              )}

              {/* Videos column */}
              {hasVideos && allVideos.length > 0 && (
                <div className={`${hasImages ? 'px-4' : 'pr-4'} ${hasSources ? 'border-r border-white/[0.06]' : ''}`}>
                  <h4 className="text-xs font-medium text-white/50 uppercase tracking-wider mb-3 pb-2 border-b border-white/[0.06]">
                    Videos
                  </h4>
                  <div className="space-y-1">
                    {allVideos.slice(0, compact ? 3 : 5).map((vid: any, i: number) => (
                      <VideoCard key={i} video={vid} />
                    ))}
                  </div>
                  {allVideos.length > (compact ? 3 : 5) && (
                    <p className="text-[10px] text-white/30 mt-2 text-center">
                      +{allVideos.length - (compact ? 3 : 5)} more
                    </p>
                  )}
                </div>
              )}

              {/* Links column */}
              {hasSources && (
                <div className={`${(hasImages || hasVideos) ? 'pl-4' : ''}`}>
                  <h4 className="text-xs font-medium text-white/50 uppercase tracking-wider mb-3 pb-2 border-b border-white/[0.06]">
                    Sources
                  </h4>
                  <div className="space-y-0.5">
                    {(sources || []).slice(0, compact ? 6 : 10).map((s: any, i: number) => (
                      <LinkCard key={s.id || i} source={s} />
                    ))}
                  </div>
                  {(sources?.length || 0) > (compact ? 6 : 10) && (
                    <p className="text-[10px] text-white/30 mt-2 text-center">
                      +{(sources?.length || 0) - (compact ? 6 : 10)} more
                    </p>
                  )}
                </div>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Expanded image modal */}
      <AnimatePresence>
        {expandedImage && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-[100] bg-black/95 backdrop-blur-xl flex items-center justify-center p-8"
            onClick={() => setExpandedImage(null)}
          >
            <motion.img
              initial={{ scale: 0.9 }}
              animate={{ scale: 1 }}
              exit={{ scale: 0.9 }}
              src={expandedImage}
              alt=""
              className="max-w-full max-h-full object-contain rounded-xl"
            />
            <button
              className="absolute top-4 right-4 p-2 rounded-xl bg-white/10 hover:bg-white/20 text-white transition-colors"
              onClick={() => setExpandedImage(null)}
            >
              <ExternalLink className="w-5 h-5" />
            </button>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
