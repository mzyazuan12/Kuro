from __future__ import annotations

from flask import Blueprint, request
from typing import Dict, Any
import threading
import time
import json
import os
from pathlib import Path

try:
    # Use project response helpers if available
    from ..utils import create_success_response, create_error_response  # type: ignore
except Exception:  # pragma: no cover
    def create_success_response(data, message="ok", status_code: int = 200):
        return {"success": True, "message": message, "data": data}, status_code
    def create_error_response(message="error", status_code: int = 500):
        return {"success": False, "message": message}, status_code


# Persistent progress store: in-memory + disk cache
_lock = threading.RLock()
_store: Dict[str, Dict[str, Any]] = {}

# Cache directory for progress persistence
_cache_dir = Path(__file__).parent.parent.parent.parent / "cache"
_cache_file = _cache_dir / "video_progress_by_session.json"
_cache_dir.mkdir(parents=True, exist_ok=True)

# Maximum age for progress entries (7 days in seconds)
_MAX_PROGRESS_AGE = 7 * 24 * 60 * 60

# Debouncing for disk writes (save at most once per 2 seconds)
_last_save_time = 0.0
_save_debounce_seconds = 2.0
_save_pending = False


def _now() -> float:
    return time.time()


def _load_from_disk() -> Dict[str, Dict[str, Any]]:
    """Load progress state from disk cache."""
    if not _cache_file.exists():
        return {}
    try:
        with open(_cache_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        # Filter out stale entries (older than MAX_PROGRESS_AGE)
        current_time = _now()
        filtered = {}
        for session_id, session_data in data.items():
            updated = session_data.get("updated", 0)
            # Keep if recent, or if incomplete (might still be running)
            if (current_time - updated) < _MAX_PROGRESS_AGE or not session_data.get("is_complete", False):
                filtered[session_id] = session_data
        return filtered
    except Exception:
        return {}


def _save_to_disk(force: bool = False) -> None:
    """Save progress state to disk cache (best effort, non-blocking with debouncing)."""
    global _last_save_time, _save_pending
    
    current_time = _now()
    
    # Debounce: only save if enough time has passed or if forced
    if not force and (current_time - _last_save_time) < _save_debounce_seconds:
        _save_pending = True
        return
    
    _save_pending = False
    _last_save_time = current_time
    
    try:
        with _lock:
            # Create a copy to avoid holding lock during I/O
            store_copy = {k: v.copy() for k, v in _store.items()}
        
        # Write to temporary file first, then rename (atomic on most filesystems)
        temp_file = _cache_file.with_suffix('.tmp')
        with open(temp_file, 'w', encoding='utf-8') as f:
            json.dump(store_copy, f, indent=2, default=str)
        temp_file.replace(_cache_file)
    except Exception:
        # Silently fail - progress tracking should never break the main pipeline
        pass


# Load existing progress on module import
_store.update(_load_from_disk())


def _ensure_session(session_id: str) -> Dict[str, Any]:
    with _lock:
        if session_id not in _store:
            _store[session_id] = {
                "header": "Processing your request...",
                "active_scene": None,
                "is_complete": False,
                "scenes": {},   # {index: {scene_index, scene_title, status, script?, code?}}
                "planned": [],
                # Optional final payload (e.g. {type:"video", video_url:"...", ...} or {type:"course", course:...})
                "result": None,
                # Optional fatal error string for the overall job
                "error": None,
                # "video" | "course" so frontend can show the right progress UI
                "job_type": None,
                "updated": _now(),
            }
        return _store[session_id]


def _serialize(session_id: str) -> Dict[str, Any]:
    with _lock:
        s = _store.get(session_id) or _ensure_session(session_id)
        # Output scenes as a sorted array
        scenes_list = sorted(
            (
                {
                    **v,
                    "scene_index": int(v.get("scene_index", 0)),
                }
                for v in s.get("scenes", {}).values()
            ),
            key=lambda x: int(x.get("scene_index", 0)),
        )
        return {
            "session_id": session_id,
            "header": s.get("header"),
            "active_scene": s.get("active_scene"),
            "is_complete": s.get("is_complete", False),
            "scenes": scenes_list,
            "planned": s.get("planned", []),
            "result": s.get("result"),
            "error": s.get("error"),
            "job_type": s.get("job_type"),
            "updated": s.get("updated"),
        }


# Public helpers used by generate.py
def progress_reset(session_id: str, header: str | None = None, job_type: str | None = None) -> None:
    with _lock:
        _store[session_id] = {
            "header": header or "Processing your request...",
            "active_scene": None,
            "is_complete": False,
            "scenes": {},
            "planned": [],
            "result": None,
            "error": None,
            "job_type": job_type,
            "updated": _now(),
        }
    _save_to_disk()


def progress_set_result(session_id: str, result: Dict[str, Any] | None) -> None:
    """Attach a final result payload to a session (used for async video jobs)."""
    if not session_id:
        return
    with _lock:
        s = _ensure_session(session_id)
        s["result"] = result
        s["updated"] = _now()
    _save_to_disk(force=True)  # Force save when result is set


def progress_set_error(session_id: str, error: str | None) -> None:
    """Attach a fatal error to a session (used for async video jobs)."""
    if not session_id:
        return
    with _lock:
        s = _ensure_session(session_id)
        s["error"] = error
        s["updated"] = _now()
    _save_to_disk(force=True)  # Force save on errors


def _set_scene_state(session_id: str, state: dict) -> None:
    """Initialize or update planned scenes metadata."""
    with _lock:
        s = _ensure_session(session_id)
        planned = state.get("planned") or []
        s["planned"] = planned
        scenes = s["scenes"]
        for entry in planned:
            try:
                idx = int(entry.get("index") or entry.get("scene_index") or entry.get("id"))
            except Exception:
                continue
            info = scenes.get(idx, {"scene_index": idx})
            info.setdefault("scene_title", entry.get("title") or entry.get("scene_title") or f"Scene {idx}")
            info.setdefault("status", "pending")
            info.pop("error", None)
            scenes[idx] = info
        s["updated"] = _now()
    _save_to_disk()


def progress_set_plan(session_id: str, planned: list[dict]) -> None:
    """Public wrapper to update planned scene metadata for a session.

    This keeps the internal shape flexible while exposing a simple API
    for other modules (like generate.py) to broadcast the scene plan.
    """
    if not session_id:
        return
    try:
        _set_scene_state(session_id, {"planned": planned})
    except Exception:
        # Never allow progress bookkeeping to break the main pipeline
        pass


def progress_start_scene(session_id: str, scene_index: int, scene_title: str | None) -> None:
    with _lock:
        s = _ensure_session(session_id)
        scenes = s["scenes"]
        item = scenes.get(scene_index) or {"scene_index": scene_index}
        if scene_title:
            item["scene_title"] = scene_title
        item["status"] = "rendering"
        item.pop("error", None)
        item["started_at"] = _now()
        scenes[scene_index] = item
        s["active_scene"] = scene_index
        s["header"] = f"Rendering scene {scene_index}"
        s["updated"] = _now()
    _save_to_disk()


def progress_set_script(session_id: str, scene_index: int, script: str) -> None:
    with _lock:
        s = _ensure_session(session_id)
        scenes = s["scenes"]
        item = scenes.get(scene_index) or {"scene_index": scene_index}
        item["script"] = script
        item.setdefault("status", "rendering")
        scenes[scene_index] = item
        s["active_scene"] = scene_index
        s["header"] = f"Rendering scene {scene_index}"
        s["updated"] = _now()
    _save_to_disk()


def progress_set_code(session_id: str, scene_index: int, code: str) -> None:
    with _lock:
        s = _ensure_session(session_id)
        scenes = s["scenes"]
        item = scenes.get(scene_index) or {"scene_index": scene_index}
        item["code"] = code
        item.setdefault("status", "rendering")
        scenes[scene_index] = item
        s["active_scene"] = scene_index
        s["header"] = f"Rendering scene {scene_index}"
        s["updated"] = _now()
    _save_to_disk()


def progress_set_muxing(session_id: str, scene_index: int) -> None:
    with _lock:
        s = _ensure_session(session_id)
        scenes = s["scenes"]
        item = scenes.get(scene_index) or {"scene_index": scene_index}
        item["status"] = "muxing"
        item["mux_started_at"] = _now()
        scenes[scene_index] = item
        s["active_scene"] = scene_index
        s["header"] = f"Muxing scene {scene_index}"
        s["updated"] = _now()
    _save_to_disk()


def progress_mark_scene_rendered(session_id: str, scene_index: int) -> None:
    with _lock:
        s = _ensure_session(session_id)
        item = s["scenes"].get(scene_index) or {"scene_index": scene_index}
        item["status"] = "rendered"
        item["render_completed_at"] = _now()
        s["scenes"][scene_index] = item
        s["active_scene"] = scene_index
        s["updated"] = _now()
    _save_to_disk()


def progress_mark_scene_complete(session_id: str, scene_index: int) -> None:
    with _lock:
        s = _ensure_session(session_id)
        item = s["scenes"].get(scene_index) or {"scene_index": scene_index}
        item["status"] = "complete"
        item["completed_at"] = _now()
        s["scenes"][scene_index] = item
        s["active_scene"] = scene_index
        s["updated"] = _now()
    _save_to_disk()


def progress_mark_scene_error(session_id: str, scene_index: int, error: str) -> None:
    with _lock:
        s = _ensure_session(session_id)
        item = s["scenes"].get(scene_index) or {"scene_index": scene_index}
        item["status"] = "error"
        item["error"] = error
        item["completed_at"] = _now()
        s["scenes"][scene_index] = item
        s["active_scene"] = scene_index
        s["header"] = f"Issue on scene {scene_index}"
        s["updated"] = _now()
    _save_to_disk()


def progress_mark_complete(session_id: str) -> None:
    with _lock:
        s = _ensure_session(session_id)
        s["is_complete"] = True
        s["active_scene"] = None
        s["header"] = "Video ready"
        s["updated"] = _now()
    _save_to_disk(force=True)  # Force save on completion


# Blueprint for polling
video_progress_bp = Blueprint("video_progress", __name__)


@video_progress_bp.get("/progress/<session_id>")
def get_progress(session_id: str):
    try:
        payload = _serialize(session_id)
        return create_success_response(payload, "Progress fetched")
    except Exception as e:  # pragma: no cover
        return create_error_response(f"Failed to get progress: {e}", 500)