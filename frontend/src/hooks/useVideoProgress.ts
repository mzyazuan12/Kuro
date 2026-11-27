import { useEffect } from 'react';
import { useChatStore } from '../store/chat-store';

export interface ProgressUpdate {
  progress: number;
  message: string;
  stage: string;
  completed: boolean;
  estimated_time_remaining?: number;
}

export function useVideoProgress() {
  const { isLoading, videoMode, setVideoProgress } = useChatStore();
  useEffect(() => {
    if (!isLoading || !videoMode) {
      setVideoProgress(0, '');
    }
  }, [isLoading, videoMode]);
  return { reset: () => setVideoProgress(0, '') };
}