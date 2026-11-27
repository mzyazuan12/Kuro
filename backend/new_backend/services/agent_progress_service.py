"""
Agent Progress Service

Tracks real-time agent execution progress for chat/voice automation flows.
Designed for polling from the frontend while long-running agent tasks execute.
"""

from __future__ import annotations

import json
import logging
import threading
import time
from pathlib import Path
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

_lock = threading.RLock()
_store: Dict[str, Dict[str, Any]] = {}

# Emergency stop: set of session_ids that must abort immediately.
_stopped_sessions: set = set()

_cache_dir = Path(__file__).resolve().parents[3] / "cache"
_cache_file = _cache_dir / "agent_progress_by_session.json"
_cache_dir.mkdir(parents=True, exist_ok=True)

_MAX_AGE_SECONDS = 7 * 24 * 60 * 60
_MAX_STEP_ENTRIES = 64
_MAX_SCREENSHOTS = 8
_MAX_SCREENSHOT_DATA_CHARS = 1_400_000

_last_save_time = 0.0
_save_debounce_seconds = 1.5


def _now() -> float:
    return time.time()


def _new_state(
    session_id: str,
    goal: str = "",
    task_category: str = "general_automation",
    max_steps: int = 0,
    header: str = "Analyzing screen...",
) -> Dict[str, Any]:
    now = _now()
    return {
        "session_id": session_id,
        "goal": goal,
        "task_category": task_category,
        "header": header,
        "status": "running",
        "is_complete": False,
        "progress_percent": 1,
        "current_step": 0,
        "step_count": 0,
        "max_steps": int(max_steps or 0),
        "steps": [],
        "screenshots": [],
        "latest_action": None,
        "result": None,
        "error": None,
        "started_at": now,
        "updated": now,
    }


def _load_from_disk() -> Dict[str, Dict[str, Any]]:
    if not _cache_file.exists():
        return {}
    try:
        raw = json.loads(_cache_file.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return {}
        current = _now()
        out: Dict[str, Dict[str, Any]] = {}
        for session_id, payload in raw.items():
            if not isinstance(payload, dict):
                continue
            updated = float(payload.get("updated") or 0.0)
            if (current - updated) <= _MAX_AGE_SECONDS:
                out[str(session_id)] = payload
        return out
    except Exception:
        return {}


def _save_to_disk(force: bool = False) -> None:
    global _last_save_time
    now = _now()
    if not force and (now - _last_save_time) < _save_debounce_seconds:
        return
    _last_save_time = now
    try:
        with _lock:
            snapshot = {sid: data.copy() for sid, data in _store.items()}
        tmp = _cache_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(_cache_file)
    except Exception:
        # Progress persistence must never block agent execution.
        pass


def _sanitize_action(action: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not isinstance(action, dict):
        return None
    return {
        "type": str(action.get("type") or action.get("action") or "").strip(),
        "target": str(action.get("target") or action.get("target_element") or "").strip(),
        "text": str(action.get("text") or "").strip(),
        "x_percent": action.get("x_percent"),
        "y_percent": action.get("y_percent"),
        "to_x_percent": action.get("to_x_percent"),
        "to_y_percent": action.get("to_y_percent"),
    }


def _sanitize_result(exec_result: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not isinstance(exec_result, dict):
        return None
    out: Dict[str, Any] = {}
    if "success" in exec_result:
        out["success"] = bool(exec_result.get("success"))
    if "error" in exec_result:
        out["error"] = exec_result.get("error")
    if "output" in exec_result:
        output = str(exec_result.get("output") or "")
        out["output"] = output[:2000]
    if "details" in exec_result and isinstance(exec_result.get("details"), dict):
        out["details"] = exec_result.get("details")
    if "wait_seconds" in exec_result:
        out["wait_seconds"] = exec_result.get("wait_seconds")
    return out


def _ensure_session(session_id: str) -> Dict[str, Any]:
    session_id = str(session_id or "").strip()
    if not session_id:
        raise ValueError("session_id is required")
    with _lock:
        if session_id not in _store:
            _store[session_id] = _new_state(session_id=session_id)
        return _store[session_id]


def progress_reset(
    session_id: str,
    goal: str = "",
    task_category: str = "general_automation",
    max_steps: int = 0,
    header: str = "Analyzing screen...",
) -> None:
    if not session_id:
        return
    with _lock:
        _store[session_id] = _new_state(
            session_id=session_id,
            goal=goal,
            task_category=task_category,
            max_steps=max_steps,
            header=header,
        )
    _save_to_disk()


def progress_set_phase(
    session_id: str,
    *,
    header: Optional[str] = None,
    status: Optional[str] = None,
    current_step: Optional[int] = None,
    max_steps: Optional[int] = None,
    progress_percent: Optional[int] = None,
) -> None:
    if not session_id:
        return
    with _lock:
        s = _ensure_session(session_id)
        if header is not None:
            s["header"] = str(header)
        if status is not None:
            s["status"] = str(status)
        if current_step is not None:
            try:
                s["current_step"] = max(0, int(current_step))
            except Exception:
                pass
        if max_steps is not None:
            try:
                s["max_steps"] = max(0, int(max_steps))
            except Exception:
                pass
        if progress_percent is not None:
            try:
                s["progress_percent"] = max(0, min(100, int(progress_percent)))
            except Exception:
                pass
        s["updated"] = _now()
    _save_to_disk()


def progress_add_screenshot(
    session_id: str,
    image_data: str,
    *,
    caption: str = "",
    step_index: Optional[int] = None,
) -> None:
    if not session_id or not isinstance(image_data, str):
        return
    image_data = image_data.strip()
    if not image_data.startswith("data:image/"):
        return
    if len(image_data) > _MAX_SCREENSHOT_DATA_CHARS:
        logger.debug(
            "Skipping oversized agent screenshot for session %s (size=%s)",
            session_id,
            len(image_data),
        )
        return

    shot = {
        "id": f"{int(_now() * 1000)}",
        "step": int(step_index or 0),
        "caption": str(caption or ""),
        "image_data": image_data,
        "timestamp": _now(),
    }

    with _lock:
        s = _ensure_session(session_id)
        shots = s.get("screenshots")
        if not isinstance(shots, list):
            shots = []
            s["screenshots"] = shots
        shots.append(shot)
        if len(shots) > _MAX_SCREENSHOTS:
            del shots[: len(shots) - _MAX_SCREENSHOTS]
        s["updated"] = _now()
    _save_to_disk()


def progress_record_step(
    session_id: str,
    *,
    step_index: int,
    description: str,
    action: Optional[Dict[str, Any]] = None,
    category: str = "screen",
    executed: bool = False,
    exec_result: Optional[Dict[str, Any]] = None,
    recovery: Optional[str] = None,
) -> None:
    if not session_id:
        return
    safe_step = max(1, int(step_index or 1))
    entry = {
        "step": safe_step,
        "description": str(description or ""),
        "action": _sanitize_action(action),
        "category": str(category or "screen"),
        "executed": bool(executed),
        "recovery": str(recovery or "") or None,
        "exec_result": _sanitize_result(exec_result),
        "timestamp": _now(),
    }
    with _lock:
        s = _ensure_session(session_id)
        step_list = s.get("steps")
        if not isinstance(step_list, list):
            step_list = []
            s["steps"] = step_list
        step_list.append(entry)
        if len(step_list) > _MAX_STEP_ENTRIES:
            del step_list[: len(step_list) - _MAX_STEP_ENTRIES]

        s["latest_action"] = entry.get("action")
        s["current_step"] = safe_step
        s["step_count"] = len(step_list)

        max_steps = int(s.get("max_steps") or 0)
        if max_steps > 0:
            progress = int(min(95, max(2, round((safe_step / max_steps) * 100))))
        else:
            progress = int(min(95, max(2, 8 + (len(step_list) * 8))))
        s["progress_percent"] = progress
        s["status"] = "running" if executed else "action_failed"
        s["header"] = f"Step {safe_step}: {str(description or '').strip()[:90] or 'Executing action'}"
        s["updated"] = _now()
    _save_to_disk()


def progress_mark_complete(
    session_id: str,
    *,
    message: str = "Task completed",
    result: Optional[Dict[str, Any]] = None,
) -> None:
    if not session_id:
        return
    with _lock:
        s = _ensure_session(session_id)
        s["is_complete"] = True
        s["status"] = "completed"
        s["progress_percent"] = 100
        s["header"] = str(message or "Task completed")
        if isinstance(result, dict):
            s["result"] = result
        s["updated"] = _now()
        s["completed_at"] = _now()
    _save_to_disk(force=True)


def progress_mark_error(session_id: str, error: str, header: Optional[str] = None) -> None:
    if not session_id:
        return
    with _lock:
        s = _ensure_session(session_id)
        s["status"] = "error"
        s["error"] = str(error or "Unknown agent error")
        s["header"] = str(header or "Agent task failed")
        s["is_complete"] = True
        s["updated"] = _now()
        s["completed_at"] = _now()
    _save_to_disk(force=True)


def progress_get(session_id: str) -> Dict[str, Any]:
    if not session_id:
        return {
            "session_id": "",
            "header": "No active session",
            "status": "idle",
            "is_complete": True,
            "progress_percent": 0,
            "steps": [],
            "screenshots": [],
            "updated": _now(),
        }
    with _lock:
        s = _store.get(session_id)
        if not isinstance(s, dict):
            return {
                "session_id": session_id,
                "header": "Waiting for agent task...",
                "status": "idle",
                "is_complete": False,
                "progress_percent": 0,
                "steps": [],
                "screenshots": [],
                "updated": _now(),
            }
        # Deep clone for safe external use.
        return json.loads(json.dumps(s))


def progress_clear(session_id: str) -> None:
    if not session_id:
        return
    with _lock:
        _store.pop(session_id, None)
    _save_to_disk(force=True)


# --------------- Emergency Stop API ---------------

def emergency_stop(session_id: str) -> None:
    """Signal an emergency stop for the given session.

    Any running agent loop that checks ``is_stopped()`` will abort immediately.
    Also marks the progress record so the frontend knows.
    """
    if not session_id:
        return
    with _lock:
        _stopped_sessions.add(session_id)
        s = _store.get(session_id)
        if isinstance(s, dict):
            s["status"] = "stopped"
            s["is_complete"] = True
            s["header"] = "Emergency stop – all actions halted"
            s["error"] = "User triggered emergency stop"
            s["updated"] = _now()
    _save_to_disk(force=True)
    logger.info("EMERGENCY STOP issued for session %s", session_id)


def emergency_stop_all() -> int:
    """Stop every active session. Returns count of sessions stopped."""
    with _lock:
        count = 0
        for sid, s in _store.items():
            if isinstance(s, dict) and not s.get("is_complete"):
                _stopped_sessions.add(sid)
                s["status"] = "stopped"
                s["is_complete"] = True
                s["header"] = "Emergency stop – all actions halted"
                s["error"] = "User triggered emergency stop"
                s["updated"] = _now()
                count += 1
    _save_to_disk(force=True)
    logger.info("EMERGENCY STOP ALL – stopped %d sessions", count)
    return count


def is_stopped(session_id: str) -> bool:
    """Check if the agent loop for *session_id* should abort."""
    if not session_id:
        return False
    with _lock:
        return session_id in _stopped_sessions


def clear_stop(session_id: str) -> None:
    """Remove the stop flag so a new task can run on this session."""
    if not session_id:
        return
    with _lock:
        _stopped_sessions.discard(session_id)


# Load persisted state once at import.
try:
    _store.update(_load_from_disk())
except Exception:
    pass
