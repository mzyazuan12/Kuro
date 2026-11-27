import { useAgentMode } from '../contexts/AgentModeContext';
import { useChatStore } from '../store/chat-store';
import { useUIStore } from '../store/ui-store';
import { AgentMiniViewer } from './AgentMiniViewer';

/**
 * Renders the Agent mini viewer when toolkit Agent mode is on and screen is shared.
 * Must be used inside AgentModeProvider.
 */
export function AgentModeMiniViewerSlot() {
  const agentMode = useChatStore((s) => s.agentMode);
  const isLoading = useChatStore((s) => s.isLoading);
  const toggleAgentMode = useChatStore((s) => s.toggleAgentMode);
  const agent = useAgentMode();
  const { agentCursorPosition, agentCurrentAction } = useUIStore();

  if (!agentMode || !agent) return null;
  const { videoRef, isScreenSharing } = agent;

  // During active execution we render the inline mini viewer in the loading bubble.
  if (isLoading) return null;
  if (!isScreenSharing) return null;

  return (
    <AgentMiniViewer
      videoRef={videoRef}
      cursorPosition={agentCursorPosition}
      cursorAction={agentCurrentAction?.type}
      currentAction={agentCurrentAction}
      isVisible={true}
      isAnalyzing={isLoading}
      verificationState="idle"
      verificationMessage=""
      onClose={toggleAgentMode}
    />
  );
}
