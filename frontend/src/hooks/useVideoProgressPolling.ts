import { useEffect, useRef, useState } from 'react';
import { useChatStore } from '../store/chat-store';

export interface VideoProgressScene {
  scene_index: number;
  scene_title?: string;
  status?: string;
  script?: string;
  code?: string;
  error?: string;
  [key: string]: unknown;
}

export interface VideoProgressPlannedScene {
  index: number;
  scene_title?: string;
  title?: string;
  duration?: number;
  [key: string]: unknown;
}

export interface VideoProgressPayload {
  session_id?: string;
  header?: string;
  active_scene?: number | null;
  is_complete?: boolean;
  scenes?: VideoProgressScene[];
  planned?: VideoProgressPlannedScene[];
  updated?: number;
  disabled?: boolean;
  [key: string]: unknown;
}

export interface VideoProgressPollingResult {
  progress: VideoProgressPayload | null;
  error: string | null;
  isPolling: boolean;
}

const STATUS_WEIGHTS: Record<string, number> = {
  pending: 0.05,
  queue: 0.05,
  queued: 0.05,
  script: 0.25,
  code: 0.3,
  rendering: 0.35,
  rendered: 0.65,
  muxing: 0.85,
  complete: 1,
  done: 1,
  error: 0.35,
};

function computeProgressPercent(payload: VideoProgressPayload | null): number {
  if (!payload) {
    return 0;
  }

  if (payload.disabled) {
    return payload.is_complete ? 100 : 0;
  }

  if (payload.is_complete) {
    return 100;
  }

  const scenes = payload.scenes ?? [];
  const planned = payload.planned ?? [];
  const totalScenes = planned.length || scenes.length;

  if (!totalScenes) {
    return 10;
  }

  const weightPerScene = 100 / totalScenes;
  let total = 0;

  const weightForStatus = (status: string | undefined) => {
    if (!status) return STATUS_WEIGHTS.pending;
    const key = status.toLowerCase();
    if (STATUS_WEIGHTS[key] !== undefined) {
      return STATUS_WEIGHTS[key];
    }
    return STATUS_WEIGHTS.pending;
  };

  const indexToScene = new Map<number, VideoProgressScene>();
  for (const scene of scenes) {
    indexToScene.set(scene.scene_index, scene);
  }

  if (planned.length) {
    for (const plan of planned) {
      const index = plan.index ?? 0;
      const scene = indexToScene.get(index);
      const statusWeight = weightForStatus(scene?.status as string | undefined);
      total += weightPerScene * statusWeight;
    }
  } else {
    for (const scene of scenes) {
      const statusWeight = weightForStatus(scene.status as string | undefined);
      total += weightPerScene * statusWeight;
    }
  }

  return Math.min(98, Math.max(5, total));
}

export function useVideoProgressPolling(sessionId: string | null, intervalMs = 900): VideoProgressPollingResult {
  const { isLoading, videoMode, teacherMode, scrollVideoMode, courseBuilderMode, setVideoProgress } = useChatStore();
  const [progress, setProgress] = useState<VideoProgressPayload | null>(null);
  const [error, setError] = useState<string | null>(null);
  const intervalRef = useRef<NodeJS.Timeout | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const isMountedRef = useRef<boolean>(false);
  const isPollingRef = useRef<boolean>(false);

  useEffect(() => {
    isMountedRef.current = true;
    return () => {
      isMountedRef.current = false;
    };
  }, []);

  useEffect(() => {
    const shouldPoll = Boolean(sessionId && (videoMode || teacherMode || scrollVideoMode || courseBuilderMode) && isLoading);

    const stopPolling = () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
      if (abortRef.current) {
        abortRef.current.abort();
        abortRef.current = null;
      }
      isPollingRef.current = false;
    };

    if (!shouldPoll) {
      stopPolling();
      setProgress(null);
      setError(null);
      return;
    }

    const poll = async () => {
      if (!sessionId) return;
      if (abortRef.current) {
        abortRef.current.abort();
      }

      const controller = new AbortController();
      abortRef.current = controller;

      try {
        const response = await fetch(`/api/video/progress/${encodeURIComponent(sessionId)}`, {
          method: 'GET',
          headers: {
            'Cache-Control': 'no-cache, no-store, must-revalidate',
            Pragma: 'no-cache',
            Expires: '0',
          },
          signal: controller.signal,
        });

        if (!response.ok) {
          throw new Error(`Progress endpoint responded with status ${response.status}`);
        }

        const json = await response.json().catch(() => ({}));
        const payload: VideoProgressPayload | null =
          (json && typeof json === 'object' && ('data' in json ? json.data : json)) || null;

        if (!isMountedRef.current) return;

        setProgress(payload);
        setError(null);

        const percent = computeProgressPercent(payload);
        const header = payload?.header || 'Processing your request...';

        setVideoProgress(payload?.is_complete ? 100 : percent, header);

        if (payload?.is_complete) {
          stopPolling();
        }
      } catch (err) {
        if (!isMountedRef.current) return;
        if (err instanceof DOMException && err.name === 'AbortError') {
          return;
        }
        setError(err instanceof Error ? err.message : 'Unknown progress error');
      }
    };

    poll();
    intervalRef.current = setInterval(poll, Math.max(500, intervalMs));
    isPollingRef.current = true;

    return () => {
      stopPolling();
    };
  }, [sessionId, videoMode, teacherMode, scrollVideoMode, courseBuilderMode, isLoading, intervalMs, setVideoProgress]);

  return {
    progress,
    error,
    isPolling: isPollingRef.current,
  };
}

