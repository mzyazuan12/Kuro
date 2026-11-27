"""
Swarm Streaming Service - SSE event broadcasting for agent swarm.

This module provides real-time streaming of agent swarm events via Server-Sent Events (SSE).
Events include agent creation, agent progress, file chunks, and completion status.

Inspired by Kimi K2.5's Agent Swarm paradigm for real-time parallel agent visibility.
"""

import json
import logging
import threading
import time
from dataclasses import dataclass, field, asdict
from enum import Enum
from queue import Queue, Empty
from typing import Generator, Dict, Any, Optional, List
from datetime import datetime

logger = logging.getLogger(__name__)


class SwarmEventType(Enum):
    """Types of events emitted during swarm execution."""
    # Agent lifecycle events
    SWARM_STARTED = "swarm_started"
    AGENT_CREATED = "agent_created"
    AGENT_WORKING = "agent_working"
    AGENT_PROGRESS = "agent_progress"
    AGENT_COMPLETE = "agent_complete"
    AGENT_ERROR = "agent_error"
    
    # File generation events
    FILE_STARTED = "file_started"
    FILE_CHUNK = "file_chunk"
    FILE_COMPLETE = "file_complete"
    
    # Tool usage events (for toolkit integration)
    TOOL_INVOKED = "tool_invoked"
    TOOL_RESULT = "tool_result"
    
    # Overall swarm events
    SWARM_COMPLETE = "swarm_complete"
    SWARM_ERROR = "swarm_error"
    
    # Heartbeat for connection keep-alive
    HEARTBEAT = "heartbeat"


@dataclass
class SwarmEvent:
    """Event emitted during swarm execution for real-time updates."""
    type: SwarmEventType
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    
    # Agent identification
    agent_id: Optional[str] = None
    agent_role: Optional[str] = None
    task_description: Optional[str] = None
    
    # File generation
    file_path: Optional[str] = None
    code_chunk: Optional[str] = None
    line_number: Optional[int] = None
    total_lines: Optional[int] = None
    
    # Progress tracking
    progress: float = 0.0
    status: Optional[str] = None
    
    # Tool usage
    tool_name: Optional[str] = None
    tool_input: Optional[Dict[str, Any]] = None
    tool_output: Optional[Any] = None
    
    # Error handling
    error_message: Optional[str] = None
    
    # General metadata
    metadata: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert event to dictionary for JSON serialization."""
        result = {
            "type": self.type.value if isinstance(self.type, SwarmEventType) else self.type,
            "timestamp": self.timestamp,
        }
        
        # Only include non-None fields
        optional_fields = [
            "agent_id", "agent_role", "task_description",
            "file_path", "code_chunk", "line_number", "total_lines",
            "progress", "status", "tool_name", "tool_input", "tool_output",
            "error_message", "metadata"
        ]
        
        for field_name in optional_fields:
            value = getattr(self, field_name, None)
            if value is not None:
                result[field_name] = value
        
        return result
    
    def to_sse(self) -> str:
        """Convert event to SSE format string."""
        data = json.dumps(self.to_dict())
        return f"event: {self.type.value if isinstance(self.type, SwarmEventType) else self.type}\ndata: {data}\n\n"


class SwarmStreamManager:
    """
    Manages SSE streams for swarm execution.
    
    Provides thread-safe event broadcasting to connected clients
    with automatic cleanup of stale connections.
    """
    
    def __init__(self, heartbeat_interval: float = 15.0, stream_timeout: float = 300.0):
        """
        Initialize the stream manager.
        
        Args:
            heartbeat_interval: Seconds between heartbeat events
            stream_timeout: Seconds before a stream is considered stale
        """
        self.active_streams: Dict[str, Queue] = {}
        self.stream_metadata: Dict[str, Dict[str, Any]] = {}
        self.heartbeat_interval = heartbeat_interval
        self.stream_timeout = stream_timeout
        self._lock = threading.Lock()
        self._heartbeat_thread: Optional[threading.Thread] = None
        self._running = False
    
    def start(self):
        """Start the heartbeat thread."""
        if self._running:
            return
        self._running = True
        self._heartbeat_thread = threading.Thread(target=self._heartbeat_loop, daemon=True)
        self._heartbeat_thread.start()
        logger.info("[SwarmStreamManager] Started heartbeat thread")
    
    def stop(self):
        """Stop the heartbeat thread."""
        self._running = False
        if self._heartbeat_thread:
            self._heartbeat_thread.join(timeout=2.0)
            self._heartbeat_thread = None
        logger.info("[SwarmStreamManager] Stopped heartbeat thread")
    
    def _heartbeat_loop(self):
        """Send periodic heartbeats to all active streams."""
        while self._running:
            time.sleep(self.heartbeat_interval)
            self._send_heartbeats()
            self._cleanup_stale_streams()
    
    def _send_heartbeats(self):
        """Send heartbeat to all active streams."""
        heartbeat = SwarmEvent(type=SwarmEventType.HEARTBEAT)
        with self._lock:
            for session_id in list(self.active_streams.keys()):
                try:
                    self.active_streams[session_id].put_nowait(heartbeat)
                except Exception:
                    pass
    
    def _cleanup_stale_streams(self):
        """Remove streams that have been inactive for too long."""
        now = time.time()
        with self._lock:
            stale = [
                sid for sid, meta in self.stream_metadata.items()
                if now - meta.get("last_activity", 0) > self.stream_timeout
            ]
            for sid in stale:
                logger.info(f"[SwarmStreamManager] Cleaning up stale stream: {sid}")
                self._close_stream_internal(sid)
    
    def create_stream(self, session_id: str) -> Queue:
        """
        Create a new stream for a session.
        
        Args:
            session_id: Unique identifier for the stream
            
        Returns:
            Queue for receiving events
        """
        with self._lock:
            if session_id in self.active_streams:
                logger.warning(f"[SwarmStreamManager] Stream already exists: {session_id}")
                return self.active_streams[session_id]
            
            q: Queue = Queue()
            self.active_streams[session_id] = q
            self.stream_metadata[session_id] = {
                "created_at": time.time(),
                "last_activity": time.time(),
                "event_count": 0,
            }
            logger.info(f"[SwarmStreamManager] Created stream: {session_id}")
            return q
    
    def emit(self, session_id: str, event: SwarmEvent):
        """
        Emit an event to a session's stream.
        
        Args:
            session_id: Target session
            event: Event to emit
        """
        with self._lock:
            if session_id not in self.active_streams:
                logger.warning(f"[SwarmStreamManager] No stream for session: {session_id}")
                return
            
            try:
                self.active_streams[session_id].put_nowait(event)
                self.stream_metadata[session_id]["last_activity"] = time.time()
                self.stream_metadata[session_id]["event_count"] += 1
            except Exception as e:
                logger.error(f"[SwarmStreamManager] Failed to emit event: {e}")
    
    def emit_dict(self, session_id: str, event_dict: Dict[str, Any]):
        """
        Emit an event from a dictionary.
        
        Args:
            session_id: Target session
            event_dict: Event data as dictionary
        """
        event_type_str = event_dict.get("type", "swarm_complete")
        try:
            event_type = SwarmEventType(event_type_str)
        except ValueError:
            event_type = SwarmEventType.SWARM_COMPLETE
        
        event = SwarmEvent(
            type=event_type,
            agent_id=event_dict.get("agent_id"),
            agent_role=event_dict.get("agent_role"),
            task_description=event_dict.get("task_description"),
            file_path=event_dict.get("file_path"),
            code_chunk=event_dict.get("code_chunk"),
            line_number=event_dict.get("line_number"),
            total_lines=event_dict.get("total_lines"),
            progress=event_dict.get("progress", 0.0),
            status=event_dict.get("status"),
            tool_name=event_dict.get("tool_name"),
            tool_input=event_dict.get("tool_input"),
            tool_output=event_dict.get("tool_output"),
            error_message=event_dict.get("error_message"),
            metadata=event_dict.get("metadata"),
        )
        self.emit(session_id, event)
    
    def close_stream(self, session_id: str):
        """
        Close and cleanup a stream.
        
        Args:
            session_id: Session to close
        """
        with self._lock:
            self._close_stream_internal(session_id)
    
    def _close_stream_internal(self, session_id: str):
        """Internal close without lock (called from locked context)."""
        if session_id in self.active_streams:
            # Send end signal
            try:
                self.active_streams[session_id].put_nowait(None)
            except Exception:
                pass
            del self.active_streams[session_id]
        
        if session_id in self.stream_metadata:
            del self.stream_metadata[session_id]
        
        logger.info(f"[SwarmStreamManager] Closed stream: {session_id}")
    
    def generate_sse(self, session_id: str, timeout: float = 1.0) -> Generator[str, None, None]:
        """
        Generate SSE events for a session.
        
        Args:
            session_id: Session to stream
            timeout: Queue get timeout in seconds
            
        Yields:
            SSE formatted event strings
        """
        q = self.active_streams.get(session_id)
        if not q:
            logger.warning(f"[SwarmStreamManager] No stream for SSE: {session_id}")
            return
        
        while True:
            try:
                event = q.get(timeout=timeout)
                
                if event is None:
                    # End signal
                    logger.info(f"[SwarmStreamManager] SSE stream ended: {session_id}")
                    break
                
                if isinstance(event, SwarmEvent):
                    yield event.to_sse()
                elif isinstance(event, dict):
                    # Handle raw dict events
                    yield f"data: {json.dumps(event)}\n\n"
                
            except Empty:
                # No event available, continue waiting
                continue
            except Exception as e:
                logger.error(f"[SwarmStreamManager] Error in SSE generator: {e}")
                break
    
    def get_stream_stats(self) -> Dict[str, Any]:
        """Get statistics about active streams."""
        with self._lock:
            return {
                "active_streams": len(self.active_streams),
                "streams": {
                    sid: {
                        "event_count": meta.get("event_count", 0),
                        "age_seconds": time.time() - meta.get("created_at", time.time()),
                    }
                    for sid, meta in self.stream_metadata.items()
                }
            }


# Global stream manager instance
stream_manager = SwarmStreamManager()

# Auto-start on import (for production use)
# In development, you may want to call stream_manager.start() explicitly
try:
    stream_manager.start()
except Exception as e:
    logger.warning(f"[SwarmStreamManager] Failed to auto-start: {e}")


def create_agent_created_event(
    agent_id: str,
    agent_role: str,
    task_description: str,
) -> SwarmEvent:
    """Helper to create an agent_created event."""
    return SwarmEvent(
        type=SwarmEventType.AGENT_CREATED,
        agent_id=agent_id,
        agent_role=agent_role,
        task_description=task_description,
        status="pending",
    )


def create_agent_working_event(
    agent_id: str,
    agent_role: str,
    file_path: Optional[str] = None,
) -> SwarmEvent:
    """Helper to create an agent_working event."""
    return SwarmEvent(
        type=SwarmEventType.AGENT_WORKING,
        agent_id=agent_id,
        agent_role=agent_role,
        file_path=file_path,
        status="working",
    )


def create_file_chunk_event(
    agent_id: str,
    file_path: str,
    code_chunk: str,
    line_number: int = 0,
    total_lines: Optional[int] = None,
) -> SwarmEvent:
    """Helper to create a file_chunk event."""
    return SwarmEvent(
        type=SwarmEventType.FILE_CHUNK,
        agent_id=agent_id,
        file_path=file_path,
        code_chunk=code_chunk,
        line_number=line_number,
        total_lines=total_lines,
    )


def create_file_complete_event(
    agent_id: str,
    file_path: str,
    total_lines: int,
) -> SwarmEvent:
    """Helper to create a file_complete event."""
    return SwarmEvent(
        type=SwarmEventType.FILE_COMPLETE,
        agent_id=agent_id,
        file_path=file_path,
        total_lines=total_lines,
        status="complete",
    )


def create_agent_complete_event(
    agent_id: str,
    agent_role: str,
    files_generated: List[str],
) -> SwarmEvent:
    """Helper to create an agent_complete event."""
    return SwarmEvent(
        type=SwarmEventType.AGENT_COMPLETE,
        agent_id=agent_id,
        agent_role=agent_role,
        status="complete",
        metadata={"files": files_generated},
    )


def create_swarm_complete_event(
    total_agents: int,
    total_files: int,
    execution_time: float,
) -> SwarmEvent:
    """Helper to create a swarm_complete event."""
    return SwarmEvent(
        type=SwarmEventType.SWARM_COMPLETE,
        status="complete",
        metadata={
            "total_agents": total_agents,
            "total_files": total_files,
            "execution_time_seconds": execution_time,
        },
    )


def create_tool_invoked_event(
    agent_id: str,
    tool_name: str,
    tool_input: Dict[str, Any],
) -> SwarmEvent:
    """Helper to create a tool_invoked event."""
    return SwarmEvent(
        type=SwarmEventType.TOOL_INVOKED,
        agent_id=agent_id,
        tool_name=tool_name,
        tool_input=tool_input,
        status="running",
    )


def create_tool_result_event(
    agent_id: str,
    tool_name: str,
    tool_output: Any,
    success: bool = True,
    error_message: Optional[str] = None,
) -> SwarmEvent:
    """Helper to create a tool_result event."""
    return SwarmEvent(
        type=SwarmEventType.TOOL_RESULT,
        agent_id=agent_id,
        tool_name=tool_name,
        tool_output=tool_output,
        status="complete" if success else "error",
        error_message=error_message,
    )
