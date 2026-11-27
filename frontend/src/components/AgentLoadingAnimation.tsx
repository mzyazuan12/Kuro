import { useMemo, useState, useCallback } from 'react';
import { AlertCircle, CheckCircle2, Eye, Loader2, Square, XCircle, ShieldAlert } from 'lucide-react';
import { useChatStore } from '../store/chat-store';
import { useUIStore } from '../store/ui-store';
import { useAgentMode } from '../contexts/AgentModeContext';
import { AgentMiniViewer } from './AgentMiniViewer';
import { useAgentProgressPolling } from '../hooks/useAgentProgressPolling';

type AgentLoadingAnimationProps = {
  sessionId?: string;
};

function clampPercent(value: unknown, fallback = 50): number {
  const n = Number(value);
  if (Number.isFinite(n)) {
    return Math.max(0, Math.min(100, n));
  }
  return fallback;
}

function titleFromStatus(status?: string): string {
  const s = String(status || '').toLowerCase();
  if (!s) return 'Analyzing screen...';
  if (s === 'completed') return 'Completed';
  if (s === 'stopped') return 'Stopped';
  if (s.includes('error') || s.includes('failed')) return 'Needs attention';
  if (s.includes('duplicate')) return 'Adjusting strategy';
  if (s.includes('waiting')) return 'Waiting for screen update';
  return 'Executing steps';
}

export function AgentLoadingAnimation({ sessionId }: AgentLoadingAnimationProps) {
  const { progress, error } = useAgentProgressPolling(sessionId ?? null, 380);
  const toggleAgentMode = useChatStore((s) => s.toggleAgentMode);
  const { agentCursorPosition, agentCurrentAction } = useUIStore();
  const agent = useAgentMode();
  const [stopping, setStopping] = useState(false);

  const percent = clampPercent(progress?.progress_percent, 4);
  const header = String(progress?.header || 'Analyzing screen...');
  const statusTitle = titleFromStatus(progress?.status);
  const isStopped = progress?.status === 'stopped';

  const steps = useMemo(() => {
    const raw = Array.isArray(progress?.steps) ? progress.steps : [];
    return raw.slice(-7).reverse();
  }, [progress]);

  const screenshots = useMemo(() => {
    const raw = Array.isArray(progress?.screenshots) ? progress.screenshots : [];
    return raw.slice(-6);
  }, [progress]);

  const latestAction = useMemo(() => {
    if (progress?.latest_action && typeof progress.latest_action === 'object') {
      return progress.latest_action as any;
    }
    const latestStep = steps.find((step) => step?.action);
    return latestStep?.action || null;
  }, [progress?.latest_action, steps]);

  const cursorPosition = {
    x: clampPercent((latestAction as any)?.x_percent, agentCursorPosition.x),
    y: clampPercent((latestAction as any)?.y_percent, agentCursorPosition.y),
  };

  const currentAction = useMemo(() => {
    const latestStep = steps[0];
    if (!latestStep) return agentCurrentAction;
    return {
      type: String(latestStep.action?.type || latestStep.category || 'action'),
      description: String(latestStep.description || 'Executing action'),
      target: String(latestStep.action?.target || ''),
    };
  }, [steps, agentCurrentAction]);

  const showMiniViewer = Boolean(agent?.isScreenSharing && agent?.videoRef?.current);
  const latestScreenshot = screenshots.length > 0 ? screenshots[screenshots.length - 1] : null;

  // ----- Emergency Stop Handler -----
  const handleEmergencyStop = useCallback(async () => {
    if (stopping) return;
    setStopping(true);
    try {
      const body: Record<string, string> = {};
      if (sessionId) body.session_id = sessionId;
      await fetch('/api/agent/emergency-stop', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
    } catch {
      // fire-and-forget
    }
    // Small delay so UI reflects the stop
    setTimeout(() => setStopping(false), 1200);
  }, [sessionId, stopping]);

  return (
    <div className="w-full max-w-2xl rounded-2xl border border-white/20 bg-black text-white shadow-2xl overflow-hidden">
      {/* --- Inline shimmer keyframes --- */}
      <style>{`
        @keyframes agent-shimmer {
          0% { background-position: 200% center; }
          100% { background-position: -200% center; }
        }
        .agent-shimmer-text {
          background: linear-gradient(to right, rgb(156 163 175) 0%, rgb(255 255 255) 50%, rgb(156 163 175) 100%);
          background-size: 200% auto;
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
          animation: agent-shimmer 2.4s linear infinite;
        }
        @keyframes agent-shimmer-bar {
          0% { background-position: 200% 0; }
          100% { background-position: -200% 0; }
        }
        .agent-shimmer-bar {
          background: linear-gradient(90deg, rgba(255,255,255,0.15) 0%, rgba(255,255,255,0.55) 50%, rgba(255,255,255,0.15) 100%);
          background-size: 200% 100%;
          animation: agent-shimmer-bar 1.8s ease-in-out infinite;
        }
        @keyframes agent-pulse-ring {
          0%, 100% { opacity: 0.3; transform: scale(1); }
          50% { opacity: 0.7; transform: scale(1.08); }
        }
        .agent-pulse-ring { animation: agent-pulse-ring 2s ease-in-out infinite; }
      `}</style>

      {/* Header */}
      <div className="px-4 py-3 border-b border-white/10">
        <div className="flex items-start justify-between gap-3">
          <div className="space-y-1 flex-1 min-w-0">
            <p className="text-xs uppercase tracking-[0.14em] text-white/60">Agent Mode</p>
            <h3 className={`text-sm font-medium ${isStopped ? 'text-red-400' : progress?.is_complete ? 'text-white' : 'agent-shimmer-text'}`}>
              {statusTitle}
            </h3>
            <p className="text-xs text-white/70 truncate">{header}</p>
          </div>

          <div className="flex items-center gap-3">
            {/* Percentage */}
            <div className="text-right">
              <p className="text-lg font-light tabular-nums">
                {Math.round(percent)}
                <span className="text-xs text-white/60">%</span>
              </p>
            </div>

            {/* EMERGENCY STOP BUTTON */}
            {!progress?.is_complete && (
              <button
                onClick={handleEmergencyStop}
                disabled={stopping}
                className={`
                  relative flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium
                  transition-all duration-200 outline-none
                  ${stopping
                    ? 'bg-red-900/40 text-red-300/70 cursor-wait'
                    : 'bg-red-600/90 hover:bg-red-500 text-white cursor-pointer active:scale-95'
                  }
                `}
                title="Emergency stop – halt all agent actions immediately"
              >
                {stopping ? (
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                ) : (
                  <Square className="w-3.5 h-3.5" />
                )}
                {stopping ? 'Stopping...' : 'Stop'}
              </button>
            )}
          </div>
        </div>

        {/* Progress bar with shimmer */}
        <div className="mt-3 h-1.5 w-full rounded-full bg-white/10 overflow-hidden">
          {progress?.is_complete ? (
            <div
              className={`h-full rounded-full transition-all duration-500 ${isStopped ? 'bg-red-500/80' : 'bg-white'}`}
              style={{ width: `${Math.round(percent)}%` }}
            />
          ) : (
            <div className="h-full agent-shimmer-bar rounded-full" style={{ width: `${Math.max(8, Math.round(percent))}%` }} />
          )}
        </div>
      </div>

      <div className="p-3 space-y-3 bg-black">
        {/* Live screen or latest screenshot */}
        {showMiniViewer ? (
          <div className="overflow-x-auto pb-1">
            <AgentMiniViewer
              videoRef={agent!.videoRef as any}
              cursorPosition={cursorPosition}
              cursorAction={currentAction?.type}
              currentAction={currentAction}
              isVisible={true}
              isAnalyzing={true}
              verificationState="idle"
              verificationMessage=""
              onClose={toggleAgentMode}
              placement="inline"
            />
          </div>
        ) : latestScreenshot?.image_data ? (
          <div className="rounded-xl overflow-hidden border border-white/10 bg-neutral-950">
            <div className="px-2 py-1 border-b border-white/10 text-[11px] text-white/70 flex items-center gap-1.5">
              <Eye className="w-3 h-3" />
              Latest screenshot
            </div>
            <img
              src={latestScreenshot.image_data}
              alt={latestScreenshot.caption || 'Agent screenshot'}
              className="w-full max-h-56 object-contain bg-black"
            />
          </div>
        ) : (
          /* Shimmer placeholder while waiting for first screenshot */
          !progress?.is_complete && (
            <div className="rounded-xl overflow-hidden border border-white/10 bg-neutral-950 h-32 flex items-center justify-center">
              <div className="flex items-center gap-2 text-xs text-white/50">
                <div className="agent-pulse-ring">
                  <Eye className="w-4 h-4" />
                </div>
                <span className="agent-shimmer-text">Capturing screen...</span>
              </div>
            </div>
          )
        )}

        {/* Screenshots timeline */}
        {screenshots.length > 1 && (
          <div className="space-y-1.5">
            <p className="text-[11px] text-white/65">Screen timeline</p>
            <div className="flex gap-2 overflow-x-auto pb-1">
              {screenshots.map((shot) => (
                <div
                  key={shot.id}
                  className="shrink-0 w-24 h-16 rounded-md overflow-hidden border border-white/15 bg-neutral-900"
                  title={shot.caption || `Step ${shot.step}`}
                >
                  <img src={shot.image_data} alt={shot.caption || `Step ${shot.step}`} className="w-full h-full object-cover" />
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Step history */}
        <div className="space-y-1.5 max-h-52 overflow-y-auto pr-1">
          {steps.length === 0 && !progress?.is_complete ? (
            <div className="rounded-lg border border-white/10 bg-white/[0.03] px-3 py-2 text-xs text-white/70 flex items-center gap-2">
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
              <span className="agent-shimmer-text">Preparing first action...</span>
            </div>
          ) : (
            steps.map((step) => {
              const success = Boolean(step.executed);
              const isVerified = Boolean((step as any).verified);
              const isRecovery = Boolean(step.recovery);
              return (
                <div key={`${step.step}-${step.timestamp || 0}`} className="rounded-lg border border-white/10 bg-white/[0.03] px-3 py-2">
                  <div className="flex items-center gap-2 text-xs">
                    {success ? (
                      isVerified ? (
                        <CheckCircle2 className="w-3.5 h-3.5 text-green-400" />
                      ) : (
                        <CheckCircle2 className="w-3.5 h-3.5 text-white/70" />
                      )
                    ) : isRecovery ? (
                      <ShieldAlert className="w-3.5 h-3.5 text-yellow-400/80" />
                    ) : (
                      <XCircle className="w-3.5 h-3.5 text-red-400/80" />
                    )}
                    <span className="text-white/85 shrink-0">Step {step.step}</span>
                    <span className="text-white/55 truncate">
                      {step.description || step.action?.type || 'Executing'}
                    </span>
                    {isVerified && (
                      <span className="ml-auto text-[10px] text-green-400/70 shrink-0">verified</span>
                    )}
                  </div>
                </div>
              );
            })
          )}
        </div>

        {/* Stopped banner */}
        {isStopped && (
          <div className="rounded-lg border border-red-400/30 bg-red-500/10 px-3 py-2 text-xs text-red-200 flex items-center gap-2">
            <AlertCircle className="w-3.5 h-3.5 shrink-0" />
            Agent stopped – all pending actions have been cancelled.
          </div>
        )}

        {/* Error display */}
        {error && !isStopped && (
          <div className="rounded-lg border border-red-300/40 bg-red-500/10 px-3 py-2 text-xs text-red-200">
            Progress sync error: {error}
          </div>
        )}
      </div>
    </div>
  );
}
