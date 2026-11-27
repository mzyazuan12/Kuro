from __future__ import annotations

from typing import Dict, List, Any
from datetime import datetime
from pathlib import Path
import threading
import json
import uuid
import os


# ---- Simple JSON-backed caches (shared between app restarts) ----
_CACHE_ROOT = Path(__file__).resolve().parents[2] / "cache"
_CACHE_ROOT.mkdir(exist_ok=True)

_SESSIONS_FILE = _CACHE_ROOT / "sessions_by_user.json"
_MESSAGES_FILE = _CACHE_ROOT / "messages_by_session.json"
_VIDEO_FILE = _CACHE_ROOT / "video_progress_by_session.json"
_VOICE_SESSIONS_FILE = _CACHE_ROOT / "voice_sessions_by_user.json"
_VOICE_MESSAGES_FILE = _CACHE_ROOT / "voice_messages_by_session.json"

# Separate locks for each concern so voice activity doesn't block main chat.
_core_lock = threading.Lock()
_voice_lock = threading.Lock()


def _utcnow_iso() -> str:
    try:
        return datetime.utcnow().isoformat()
    except Exception:
        return datetime.now().isoformat()


def _load_json(path: Path, default: Dict[str, Any]) -> Dict[str, Any]:
    """Best-effort JSON loader – never raises; returns default on any failure."""
    try:
        if not path.exists():
            return dict(default)
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    return dict(default)


def _dump_json(path: Path, data: Dict[str, Any]) -> None:
    """Persist dict to disk atomically; failures are logged but non-fatal."""
    try:
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(path)
    except Exception:
        # Cache persistence must never break the app; swallow errors.
        pass


def _persist_core() -> None:
    """Persist chat + video caches."""
    with _core_lock:
        _dump_json(_SESSIONS_FILE, sessions_by_user)
        _dump_json(_MESSAGES_FILE, messages_by_session)
        _dump_json(_VIDEO_FILE, video_progress_by_session)


def _persist_voice() -> None:
    """Persist voice assistant caches."""
    with _voice_lock:
        _dump_json(_VOICE_SESSIONS_FILE, voice_sessions_by_user)
        _dump_json(_VOICE_MESSAGES_FILE, voice_messages_by_session)


# In-memory views backed by JSON on disk
sessions_by_user: Dict[str, List[Dict[str, Any]]] = _load_json(_SESSIONS_FILE, {})
messages_by_session: Dict[str, List[Dict[str, Any]]] = _load_json(_MESSAGES_FILE, {})
video_progress_by_session: Dict[str, Dict[str, Any]] = _load_json(_VIDEO_FILE, {})

# Dedicated storage for Voice Assistant sessions/messages
voice_sessions_by_user: Dict[str, List[Dict[str, Any]]] = _load_json(_VOICE_SESSIONS_FILE, {})
voice_messages_by_session: Dict[str, List[Dict[str, Any]]] = _load_json(_VOICE_MESSAGES_FILE, {})


def create_session(user_id: str, title: str = "New Chat Session") -> Dict[str, Any]:
    session_id = str(uuid.uuid4())
    session = {
        "id": session_id,
        "user_id": user_id,
        "title": title,
        "created_at": _utcnow_iso(),
        "updated_at": _utcnow_iso(),
    }
    sessions_by_user.setdefault(user_id, []).insert(0, session)
    messages_by_session.setdefault(session_id, [])
    _persist_core()
    return session


def list_sessions(user_id: str) -> List[Dict[str, Any]]:
    return sessions_by_user.get(user_id, [])


def delete_session(user_id: str, session_id: str) -> None:
    sessions_by_user[user_id] = [s for s in sessions_by_user.get(user_id, []) if s.get("id") != session_id]
    messages_by_session.pop(session_id, None)
    _persist_core()


def clear_sessions(user_id: str) -> None:
    for s in list_sessions(user_id):
        messages_by_session.pop(s.get("id"), None)
    sessions_by_user[user_id] = []
    _persist_core()


def add_message(session_id: str, role: str, content: str, metadata: Dict[str, Any] | None = None) -> Dict[str, Any]:
    message = {
        "id": str(uuid.uuid4()),
        "role": role,
        "content": content,
        "metadata": metadata or {},
        "created_at": _utcnow_iso(),
    }
    messages_by_session.setdefault(session_id, []).append(message)
    _persist_core()
    return message


def list_messages(session_id: str) -> List[Dict[str, Any]]:
    return messages_by_session.get(session_id, [])


def set_video_progress(session_id: str, progress: int, message: str, stage: str, completed: bool) -> None:
    video_progress_by_session[session_id] = {
        "progress": progress,
        "message": message,
        "stage": stage,
        "completed": completed,
    }
    _persist_core()


def get_video_progress(session_id: str) -> Dict[str, Any]:
    return video_progress_by_session.get(session_id, {
        "progress": 0,
        "message": "",
        "stage": "idle",
        "completed": False,
    })


# ===== Voice Assistant storage API =====
def create_voice_session(user_id: str, title: str = "Learning Session with Ren") -> Dict[str, Any]:
    session_id = str(uuid.uuid4())
    session = {
        "id": session_id,
        "user_id": user_id,
        "title": title,
        "created_at": _utcnow_iso(),
        "updated_at": _utcnow_iso(),
    }
    voice_sessions_by_user.setdefault(user_id, []).insert(0, session)
    voice_messages_by_session.setdefault(session_id, [])
    _persist_voice()
    return session


def list_voice_sessions(user_id: str) -> List[Dict[str, Any]]:
    return voice_sessions_by_user.get(user_id, [])


def get_voice_session_owner(session_id: str) -> str | None:
    """Return the user_id that owns a voice session, or None if not found."""
    try:
        sid = (session_id or "").strip()
        if not sid:
            return None
        for uid, sessions in (voice_sessions_by_user or {}).items():
            for s in (sessions or []):
                if s.get("id") == sid:
                    return uid
    except Exception:
        return None
    return None


def touch_voice_session(session_id: str) -> None:
    """Update voice session updated_at and promote it to most-recent for its owner."""
    try:
        owner = get_voice_session_owner(session_id)
        if not owner:
            return
        sessions = voice_sessions_by_user.get(owner) or []
        now = _utcnow_iso()
        for i, s in enumerate(list(sessions)):
            if s.get("id") == session_id:
                s["updated_at"] = now
                # Move to front (most recent first)
                try:
                    sessions.pop(i)
                except Exception:
                    pass
                sessions.insert(0, s)
                voice_sessions_by_user[owner] = sessions
                return
    except Exception:
        return


def delete_voice_session(user_id: str, session_id: str) -> None:
    """Delete a voice session only if it belongs to the provided user_id."""
    try:
        uid = (user_id or "").strip()
        sid = (session_id or "").strip()
        if not uid or not sid:
            return
        before = voice_sessions_by_user.get(uid, [])
        after = [s for s in before if s.get("id") != sid]
        removed = len(after) != len(before)
        voice_sessions_by_user[uid] = after
        if removed:
            voice_messages_by_session.pop(sid, None)
            _persist_voice()
    except Exception:
        return


def add_voice_message(session_id: str, role: str, content: str, metadata: Dict[str, Any] | None = None) -> Dict[str, Any]:
    message = {
        "id": str(uuid.uuid4()),
        "role": role,
        "content": content,
        "metadata": metadata or {},
        "created_at": _utcnow_iso(),
    }
    sid = (session_id or "").strip()
    messages = voice_messages_by_session.setdefault(sid, [])
    messages.append(message)

    # Keep only last N messages per session to prevent unbounded growth.
    try:
        max_messages_per_session = int(os.getenv("VOICE_MAX_MESSAGES_PER_SESSION", "500"))  # type: ignore[name-defined]
    except Exception:
        max_messages_per_session = 500
    if max_messages_per_session > 0 and len(messages) > max_messages_per_session:
        voice_messages_by_session[sid] = messages[-max_messages_per_session:]

    # Update session updated_at and promote to most-recent
    touch_voice_session(sid)

    _persist_voice()
    return message


def list_voice_messages(session_id: str) -> List[Dict[str, Any]]:
    return voice_messages_by_session.get(session_id, [])

