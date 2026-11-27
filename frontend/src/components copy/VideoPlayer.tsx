import React, { useState, useRef, useEffect, useCallback } from 'react';
import { Play, Pause, Volume2, VolumeX, Maximize, Minimize, Code, ChevronDown, ChevronUp, Gauge } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { cn } from '../utils/cn';

interface ScrollPanel {
  title: string;
  summary?: string;
  bullets?: string[];
  duration?: number;
  diagram_plan?: any;
}

interface VideoPlayerProps {
  src: string;
  title?: string;
  manimCode?: string;
  layout?: 'scroll' | 'normal';
  scrollPanels?: ScrollPanel[];
}

const SPEED_OPTIONS = [0.25, 0.5, 0.75, 1, 1.25, 1.5, 1.75, 2];

export function VideoPlayer({ src, title, manimCode, layout, scrollPanels }: VideoPlayerProps) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const progressRef = useRef<HTMLDivElement>(null);
  
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [volume, setVolume] = useState(1);
  const [isMuted, setIsMuted] = useState(false);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [showControls, setShowControls] = useState(true);
  const [showSpeedMenu, setShowSpeedMenu] = useState(false);
  const [playbackRate, setPlaybackRate] = useState(1);
  const [isDragging, setIsDragging] = useState(false);
  const [showCodeModal, setShowCodeModal] = useState(false);
  const [showPanels, setShowPanels] = useState(false);
  
  const isScrollMode = layout === 'scroll' && scrollPanels && scrollPanels.length > 0;
  const controlsTimeoutRef = useRef<NodeJS.Timeout | null>(null);
  const speedMenuRef = useRef<HTMLDivElement>(null);

  // Hide controls after 3 seconds of inactivity
  useEffect(() => {
    if (isPlaying && !isDragging) {
      if (controlsTimeoutRef.current) {
        clearTimeout(controlsTimeoutRef.current);
      }
      controlsTimeoutRef.current = setTimeout(() => {
        setShowControls(false);
      }, 3000);
    }
    return () => {
      if (controlsTimeoutRef.current) {
        clearTimeout(controlsTimeoutRef.current);
      }
    };
  }, [isPlaying, isDragging]);

  // Close speed menu when clicking outside
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (speedMenuRef.current && !speedMenuRef.current.contains(event.target as Node)) {
        setShowSpeedMenu(false);
      }
    };
    if (showSpeedMenu) {
      document.addEventListener('mousedown', handleClickOutside);
      return () => document.removeEventListener('mousedown', handleClickOutside);
    }
  }, [showSpeedMenu]);

  useEffect(() => {
    const video = videoRef.current;
    if (!video) return;

    const updateTime = () => setCurrentTime(video.currentTime);
    const updateDuration = () => setDuration(video.duration);
    const handlePlay = () => setIsPlaying(true);
    const handlePause = () => setIsPlaying(false);
    const handleVolumeChange = () => {
      setVolume(video.volume);
      setIsMuted(video.muted);
    };

    video.addEventListener('timeupdate', updateTime);
    video.addEventListener('loadedmetadata', updateDuration);
    video.addEventListener('play', handlePlay);
    video.addEventListener('pause', handlePause);
    video.addEventListener('volumechange', handleVolumeChange);

    return () => {
      video.removeEventListener('timeupdate', updateTime);
      video.removeEventListener('loadedmetadata', updateDuration);
      video.removeEventListener('play', handlePlay);
      video.removeEventListener('pause', handlePause);
      video.removeEventListener('volumechange', handleVolumeChange);
    };
  }, []);

  useEffect(() => {
    const handleFullscreenChange = () => {
      setIsFullscreen(!!document.fullscreenElement);
    };
    document.addEventListener('fullscreenchange', handleFullscreenChange);
    return () => document.removeEventListener('fullscreenchange', handleFullscreenChange);
  }, []);

  const togglePlay = () => {
    const video = videoRef.current;
    if (!video) return;
    if (isPlaying) {
      video.pause();
    } else {
      video.play();
    }
    setShowControls(true);
  };

  const updateProgress = useCallback((clientX: number) => {
    const video = videoRef.current;
    const progressBar = progressRef.current;
    if (!video || !progressBar || !duration) return;

    const rect = progressBar.getBoundingClientRect();
    const pos = Math.max(0, Math.min(1, (clientX - rect.left) / rect.width));
    video.currentTime = pos * duration;
    setShowControls(true);
  }, [duration]);

  const handleProgressClick = (e: React.MouseEvent<HTMLDivElement>) => {
    e.stopPropagation(); // Prevent video toggle
    updateProgress(e.clientX);
  };

  const handleProgressMouseDown = (e: React.MouseEvent<HTMLDivElement>) => {
    e.stopPropagation(); // Prevent video toggle
    e.preventDefault(); // Prevent text selection
    setIsDragging(true);
    updateProgress(e.clientX);
    setShowControls(true);
  };

  useEffect(() => {
    if (!isDragging) return;

    const handleMouseMove = (e: MouseEvent) => {
      updateProgress(e.clientX);
    };

    const handleMouseUp = () => {
      setIsDragging(false);
    };

    const handleTouchMove = (e: TouchEvent) => {
      if (e.touches.length > 0) {
        updateProgress(e.touches[0].clientX);
      }
    };

    const handleTouchEnd = () => {
      setIsDragging(false);
    };

    document.addEventListener('mousemove', handleMouseMove);
    document.addEventListener('mouseup', handleMouseUp);
    document.addEventListener('touchmove', handleTouchMove);
    document.addEventListener('touchend', handleTouchEnd);

    return () => {
      document.removeEventListener('mousemove', handleMouseMove);
      document.removeEventListener('mouseup', handleMouseUp);
      document.removeEventListener('touchmove', handleTouchMove);
      document.removeEventListener('touchend', handleTouchEnd);
    };
  }, [isDragging, updateProgress]);

  const toggleMute = () => {
    const video = videoRef.current;
    if (!video) return;
    video.muted = !video.muted;
    setShowControls(true);
  };

  const handleVolumeChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const video = videoRef.current;
    if (!video) return;
    const newVolume = parseFloat(e.target.value);
    video.volume = newVolume;
    video.muted = newVolume === 0;
    setShowControls(true);
  };

  const toggleFullscreen = () => {
    const container = containerRef.current;
    if (!container) return;

    if (!document.fullscreenElement) {
      container.requestFullscreen().catch((err) => {
        console.error('Error attempting to enable fullscreen:', err);
      });
    } else {
      document.exitFullscreen();
    }
    setShowControls(true);
  };

  const changeSpeed = (speed: number) => {
    const video = videoRef.current;
    if (!video) return;
    video.playbackRate = speed;
    setPlaybackRate(speed);
    setShowSpeedMenu(false);
    setShowControls(true);
  };

  const formatTime = (seconds: number): string => {
    if (isNaN(seconds)) return '0:00';
    const hrs = Math.floor(seconds / 3600);
    const mins = Math.floor((seconds % 3600) / 60);
    const secs = Math.floor(seconds % 60);
    if (hrs > 0) {
      return `${hrs}:${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
    }
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };
  
  if (!src) {
    return (
      <div className="bg-gray-50 dark:bg-white/[0.02] rounded-lg p-4 text-center border border-gray-200 dark:border-white/10">
        <p className="text-gray-600 dark:text-white/40">Video not available</p>
      </div>
    );
  }

  return (
    <div className="w-full">
      {title && (
        <h3 className="text-lg font-semibold mb-3 text-gray-900 dark:text-white/90">
          {title}
          {isScrollMode && (
            <span className="ml-2 text-sm font-normal text-gray-500 dark:text-white/40">
              (Scroll Video Mode)
            </span>
          )}
        </h3>
      )}
      
      <div
        ref={containerRef}
        className="relative w-full aspect-video bg-black rounded-lg overflow-hidden group border border-gray-200 dark:border-white/10"
        onMouseMove={(e) => {
          // Don't show controls if hovering over progress bar during drag
          if (!isDragging || !progressRef.current?.contains(e.target as Node)) {
            setShowControls(true);
            if (controlsTimeoutRef.current) {
              clearTimeout(controlsTimeoutRef.current);
            }
          }
        }}
        onMouseLeave={() => {
          if (isPlaying && !isDragging) {
            controlsTimeoutRef.current = setTimeout(() => {
              setShowControls(false);
            }, 1000);
          }
        }}
      >
        <video
          ref={videoRef}
          src={src}
          className="w-full h-full object-contain"
          preload="metadata"
          onClick={(e) => {
            // Don't toggle play if clicking on progress bar or controls
            const target = e.target as HTMLElement;
            if (target.closest('[data-progress-bar]') || target.closest('[data-video-controls]')) {
              return;
            }
            togglePlay();
          }}
        >
          <p className="text-white p-4">
            Your browser doesn't support HTML5 video. Here is a{' '}
            <a href={src} className="text-blue-400 underline">
              link to the video
            </a>{' '}
            instead.
          </p>
        </video>

        {/* Progress Bar */}
        <div
          ref={progressRef}
          data-progress-bar
          className="absolute bottom-16 left-0 right-0 py-2 z-30 cursor-pointer group/progress"
          onClick={handleProgressClick}
          onMouseDown={handleProgressMouseDown}
          onTouchStart={(e) => {
            e.stopPropagation();
            setIsDragging(true);
            if (e.touches.length > 0) {
              updateProgress(e.touches[0].clientX);
            }
            setShowControls(true);
          }}
          style={{ touchAction: 'none' }}
        >
          {/* Background track */}
          <div className="absolute bottom-2 left-0 right-0 h-1.5 bg-gray-200/20 dark:bg-white/5 rounded-full group-hover/progress:h-2 transition-all">
            {/* Progress fill */}
            <div
              className="h-full bg-white dark:bg-white/90 rounded-full transition-all group-hover/progress:bg-blue-500 relative"
              style={{ width: `${duration > 0 ? (currentTime / duration) * 100 : 0}%` }}
            >
              {/* Progress indicator dot */}
              <div className="absolute right-0 top-1/2 -translate-y-1/2 translate-x-1/2 w-3 h-3 rounded-full bg-white dark:bg-white shadow-lg opacity-0 group-hover/progress:opacity-100 transition-opacity border-2 border-gray-900/20 dark:border-white/20" />
            </div>
          </div>
        </div>

        {/* Controls */}
        <AnimatePresence>
          {showControls && (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: 10 }}
              data-video-controls
              className="absolute bottom-0 left-0 right-0 bg-gradient-to-t from-black/80 via-black/60 to-transparent p-4 z-20"
            >
              <div className="flex items-center gap-3">
                {/* Play/Pause */}
                <button
                  onClick={togglePlay}
                  className="p-2 rounded-lg hover:bg-white/10 text-white transition-colors"
                  aria-label={isPlaying ? 'Pause' : 'Play'}
                >
                  {isPlaying ? (
                    <Pause className="w-5 h-5" />
                  ) : (
                    <Play className="w-5 h-5" />
                  )}
                </button>

                {/* Volume Control */}
                <div className="flex items-center gap-2">
                  <button
                    onClick={toggleMute}
                    className="p-2 rounded-lg hover:bg-white/10 text-white transition-colors"
                    aria-label={isMuted ? 'Unmute' : 'Mute'}
                  >
                    {isMuted || volume === 0 ? (
                      <VolumeX className="w-5 h-5" />
                    ) : (
                      <Volume2 className="w-5 h-5" />
                    )}
                  </button>
                  <input
                    type="range"
                    min="0"
                    max="1"
                    step="0.01"
                    value={volume}
                    onChange={handleVolumeChange}
                    className="w-20 h-1 bg-white/20 rounded-lg appearance-none cursor-pointer accent-white"
                    style={{
                      background: `linear-gradient(to right, white 0%, white ${volume * 100}%, rgba(255,255,255,0.2) ${volume * 100}%, rgba(255,255,255,0.2) 100%)`,
                    }}
                  />
                </div>

                {/* Time Display */}
                <div className="text-white text-sm font-medium min-w-[100px]">
                  {formatTime(currentTime)} / {formatTime(duration)}
                </div>

                <div className="flex-1" />

                {/* Speed Control */}
                <div className="relative" ref={speedMenuRef}>
                  <button
                    onClick={() => {
                      setShowSpeedMenu(!showSpeedMenu);
                      setShowControls(true);
                    }}
                    className="flex items-center gap-1.5 px-3 py-2 rounded-lg hover:bg-white/10 text-white text-sm font-medium transition-colors"
                    aria-label="Playback speed"
                  >
                    <Gauge className="w-4 h-4" />
                    <span>{playbackRate}x</span>
                  </button>
                  <AnimatePresence>
                    {showSpeedMenu && (
                      <motion.div
                        initial={{ opacity: 0, y: 10, scale: 0.95 }}
                        animate={{ opacity: 1, y: 0, scale: 1 }}
                        exit={{ opacity: 0, y: 10, scale: 0.95 }}
                        className="absolute bottom-full right-0 mb-2 bg-white dark:bg-[#0A0A0A] border border-gray-200 dark:border-white/10 rounded-xl shadow-2xl overflow-hidden backdrop-blur-xl ring-1 ring-gray-200 dark:ring-white/5 z-50 min-w-[120px]"
                      >
                        {SPEED_OPTIONS.map((speed) => (
                          <button
                            key={speed}
                            onClick={() => changeSpeed(speed)}
                            className={cn(
                              "w-full px-4 py-2 text-left text-sm transition-colors",
                              playbackRate === speed
                                ? "bg-gray-100 dark:bg-white/10 text-gray-900 dark:text-white"
                                : "text-gray-700 dark:text-white/70 hover:bg-gray-100 dark:hover:bg-white/10"
                            )}
                          >
                            {speed}x
                          </button>
                        ))}
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>

                {/* Fullscreen */}
                <button
                  onClick={toggleFullscreen}
                  className="p-2 rounded-lg hover:bg-white/10 text-white transition-colors"
                  aria-label={isFullscreen ? 'Exit fullscreen' : 'Enter fullscreen'}
                >
                  {isFullscreen ? (
                    <Minimize className="w-5 h-5" />
                  ) : (
                    <Maximize className="w-5 h-5" />
                  )}
                </button>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
      
      {/* Action Buttons */}
      <div className="mt-4 flex items-center justify-between gap-3">
        {/* Scroll Panels Toggle */}
      {isScrollMode && (
          <button
            onClick={() => setShowPanels(!showPanels)}
            className="flex items-center gap-2 px-4 py-2 bg-gray-50 dark:bg-white/5 hover:bg-gray-100 dark:hover:bg-white/10 text-gray-700 dark:text-white/80 rounded-lg text-sm font-medium transition-colors duration-200 border border-gray-200 dark:border-white/10"
          >
            {showPanels ? (
              <ChevronUp className="w-4 h-4" />
            ) : (
              <ChevronDown className="w-4 h-4" />
            )}
            {showPanels ? 'Hide' : 'Show'} Scroll Panels ({scrollPanels.length})
          </button>
        )}
        
        {/* View Code Button */}
        {manimCode && (
          <button
            onClick={() => setShowCodeModal(true)}
            className="flex items-center gap-2 px-4 py-2 bg-gray-50 dark:bg-white/5 hover:bg-gray-100 dark:hover:bg-white/10 text-gray-700 dark:text-white/80 rounded-lg text-sm font-medium transition-colors duration-200 border border-gray-200 dark:border-white/10 ml-auto"
          >
            <Code className="w-4 h-4" />
            View Code
          </button>
        )}
      </div>

      {/* Scroll Panels Information */}
      {isScrollMode && showPanels && (
        <motion.div
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: 'auto' }}
          exit={{ opacity: 0, height: 0 }}
          className="mt-4 space-y-3 max-h-96 overflow-y-auto border border-gray-200 dark:border-white/10 rounded-lg p-4 bg-gray-50/50 dark:bg-white/[0.02] aesthetic-scrollbar"
        >
              {scrollPanels.map((panel, idx) => (
            <div key={idx} className="border-b border-gray-200 dark:border-white/10 pb-3 last:border-b-0 last:pb-0">
              <h4 className="font-semibold text-gray-900 dark:text-white/90 mb-1">
                    {idx + 1}. {panel.title}
                  </h4>
                  {panel.summary && (
                <p className="text-sm text-gray-600 dark:text-white/40 mb-2">
                      {panel.summary}
                    </p>
                  )}
                  {panel.bullets && panel.bullets.length > 0 && (
                <ul className="list-disc list-inside text-sm text-gray-600 dark:text-white/40 space-y-1 ml-2">
                      {panel.bullets.map((bullet, bulletIdx) => (
                        <li key={bulletIdx}>{bullet}</li>
                      ))}
                    </ul>
                  )}
                  {panel.duration && (
                <p className="text-xs text-gray-500 dark:text-white/30 mt-1">
                      Duration: ~{panel.duration}s
                    </p>
                  )}
                </div>
              ))}
        </motion.div>
      )}
      
      {/* Code Modal */}
      <AnimatePresence>
      {showCodeModal && manimCode && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4"
            onClick={() => setShowCodeModal(false)}
          >
            <motion.div
              initial={{ scale: 0.95, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.95, opacity: 0 }}
              onClick={(e) => e.stopPropagation()}
              className="bg-white dark:bg-[#0A0A0A] rounded-xl max-w-4xl w-full max-h-[80vh] overflow-hidden border border-gray-200 dark:border-white/10 shadow-2xl"
            >
              <div className="flex items-center justify-between p-4 border-b border-gray-200 dark:border-white/10">
                <h3 className="text-lg font-semibold text-gray-900 dark:text-white/90">
                Manim Code
              </h3>
              <button
                onClick={() => setShowCodeModal(false)}
                  className="p-1.5 rounded-lg hover:bg-gray-100 dark:hover:bg-white/10 text-gray-500 dark:text-white/40 transition-colors"
              >
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
              <div className="p-4 overflow-auto max-h-[60vh] aesthetic-scrollbar">
                <pre className="bg-gray-50 dark:bg-white/[0.02] rounded-lg p-4 overflow-x-auto text-sm border border-gray-200 dark:border-white/10">
                  <code className="text-gray-900 dark:text-white/80 font-mono">{manimCode}</code>
              </pre>
            </div>
              <div className="flex justify-end gap-2 p-4 border-t border-gray-200 dark:border-white/10">
              <button
                onClick={() => {
                  navigator.clipboard.writeText(manimCode);
                    setShowCodeModal(false);
                }}
                  className="px-4 py-2 bg-gray-100 dark:bg-white/10 hover:bg-gray-200 dark:hover:bg-white/20 text-gray-700 dark:text-white/80 rounded-lg text-sm font-medium transition-colors duration-200"
              >
                Copy Code
              </button>
              <button
                onClick={() => setShowCodeModal(false)}
                  className="px-4 py-2 bg-gray-900 dark:bg-white/10 hover:bg-gray-800 dark:hover:bg-white/20 text-white dark:text-white/90 rounded-lg text-sm font-medium transition-colors duration-200"
              >
                Close
              </button>
            </div>
            </motion.div>
          </motion.div>
      )}
      </AnimatePresence>
    </div>
  );
}