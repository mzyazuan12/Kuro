import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';
import { useChatStore } from '../store/chat-store';

type AgentModeContextValue = {
  videoRef: React.RefObject<HTMLVideoElement | null>;
  isScreenSharing: boolean;
  startScreenShare: () => Promise<void>;
  stopScreenShare: () => void;
  getScreenCapture: () => string | null;
};

const AgentModeContext = createContext<AgentModeContextValue | null>(null);

export function useAgentMode() {
  const ctx = useContext(AgentModeContext);
  return ctx;
}

export function AgentModeProvider({ children }: { children: React.ReactNode }) {
  const agentMode = useChatStore((s) => s.agentMode);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const [isScreenSharing, setIsScreenSharing] = useState(false);

  const stopScreenShare = useCallback(() => {
    streamRef.current?.getTracks?.().forEach((t) => t.stop());
    streamRef.current = null;
    if (videoRef.current) {
      try {
        (videoRef.current as any).srcObject = null;
      } catch {}
    }
    setIsScreenSharing(false);
  }, []);

  const startScreenShare = useCallback(async () => {
    if (isScreenSharing) return;
    try {
      const stream = await navigator.mediaDevices.getDisplayMedia({
        video: { cursor: 'always' } as MediaTrackConstraints,
        audio: false,
      } as DisplayMediaStreamOptions);
      streamRef.current = stream;
      stream.getVideoTracks()[0]?.addEventListener?.('ended', stopScreenShare);
      if (videoRef.current) {
        (videoRef.current as any).srcObject = stream;
        try {
          await videoRef.current.play();
        } catch {}
      }
      setIsScreenSharing(true);
    } catch (err) {
      console.warn('Agent mode screen share failed:', err);
    }
  }, [isScreenSharing, stopScreenShare]);

  const getScreenCapture = useCallback((): string | null => {
    const video = videoRef.current;
    if (!video || !isScreenSharing || video.readyState < 2) return null;
    try {
      const canvas = document.createElement('canvas');
      const w = video.videoWidth || 1280;
      const h = video.videoHeight || 720;
      canvas.width = w;
      canvas.height = h;
      const ctx = canvas.getContext('2d');
      if (!ctx) return null;
      ctx.drawImage(video, 0, 0, w, h);
      return canvas.toDataURL('image/jpeg', 0.85);
    } catch {
      return null;
    }
  }, [isScreenSharing]);

  // When agent mode turns on, prompt for screen share
  useEffect(() => {
    if (agentMode && !isScreenSharing) {
      startScreenShare();
    } else if (!agentMode && isScreenSharing) {
      stopScreenShare();
    }
  }, [agentMode]); // eslint-disable-line react-hooks/exhaustive-deps

  const value: AgentModeContextValue = {
    videoRef,
    isScreenSharing,
    startScreenShare,
    stopScreenShare,
    getScreenCapture,
  };

  return (
    <AgentModeContext.Provider value={value}>
      <video
        ref={videoRef}
        playsInline
        muted
        className="hidden"
        style={{ position: 'absolute', width: 0, height: 0, opacity: 0, pointerEvents: 'none' }}
      />
      {children}
    </AgentModeContext.Provider>
  );
}
