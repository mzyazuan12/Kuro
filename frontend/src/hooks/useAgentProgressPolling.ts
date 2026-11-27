import { useEffect, useRef, useState } from 'react';
import { useChatStore } from '../store/chat-store';

export interface AgentProgressAction {
  type?: string;
  target?: string;
  text?: string;
  x_percent?: number;
  y_percent?: number;
  to_x_percent?: number;
  to_y_percent?: number;
}

export interface AgentProgressStep {
  step: number;
  description?: string;
  action?: AgentProgressAction | null;
  category?: string;
  executed?: boolean;
  recovery?: string | null;
  exec_result?: {
    success?: boolean;
    error?: string;
    output?: string;
    details?: Record<string, unknown>;
    wait_seconds?: number;
    retry?: boolean;
  } | null;
  timestamp?: number;
}

export interface AgentProgressScreenshot {
  id: string;
  step: number;
  caption?: string;
  image_data: string;
  timestamp?: number;
}

export interface AgentProgressPayload {
  session_id?: string;
  goal?: string;
  task_category?: string;
  header?: string;
  status?: string;
  is_complete?: boolean;
  progress_percent?: number;
  current_step?: number;
  step_count?: number;
  max_steps?: number;
  steps?: AgentProgressStep[];
  screenshots?: AgentProgressScreenshot[];
  latest_action?: AgentProgressAction | null;
  error?: string | null;
  updated?: number;
  [key: string]: unknown;
}

export interface AgentProgressPollingResult {
  progress: AgentProgressPayload | null;
  error: string | null;
  isPolling: boolean;
}

export function useAgentProgressPolling(
  sessionId: string | null,
  intervalMs = 450
): AgentProgressPollingResult {
  const { isLoading, agentMode } = useChatStore();
  const [progress, setProgress] = useState<AgentProgressPayload | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isPolling, setIsPolling] = useState(false);
  const intervalRef = useRef<NodeJS.Timeout | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const mountedRef = useRef(false);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);

  useEffect(() => {
    const shouldPoll = Boolean(sessionId && agentMode && isLoading);

    const stop = () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
      if (abortRef.current) {
        abortRef.current.abort();
        abortRef.current = null;
      }
      setIsPolling(false);
    };

    if (!shouldPoll) {
      stop();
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
        const response = await fetch(`/api/agent/progress/${encodeURIComponent(sessionId)}`, {
          method: 'GET',
          headers: {
            'Cache-Control': 'no-cache, no-store, must-revalidate',
            Pragma: 'no-cache',
            Expires: '0',
          },
          signal: controller.signal,
        });
        if (!response.ok) {
          throw new Error(`Agent progress endpoint responded with status ${response.status}`);
        }

        const json = await response.json().catch(() => ({}));
        const payload: AgentProgressPayload | null =
          (json && typeof json === 'object' && ('data' in json ? (json as any).data : json)) || null;

        if (!mountedRef.current) return;
        setProgress(payload);
        setError(null);

        if (payload?.is_complete) {
          stop();
        }
      } catch (err) {
        if (!mountedRef.current) return;
        if (err instanceof DOMException && err.name === 'AbortError') {
          return;
        }
        setError(err instanceof Error ? err.message : 'Unknown agent progress error');
      }
    };

    setIsPolling(true);
    poll();
    intervalRef.current = setInterval(poll, Math.max(250, intervalMs));

    return () => {
      stop();
    };
  }, [sessionId, agentMode, isLoading, intervalMs]);

  return { progress, error, isPolling };
}

