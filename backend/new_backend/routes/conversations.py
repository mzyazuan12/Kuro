import logging
from flask import Blueprint, request
from ..utils import create_success_response, create_error_response, get_user_id
from backend.supabase_service import supabase_service


conversations_bp = Blueprint("conversations", __name__)
logger = logging.getLogger(__name__)


@conversations_bp.get("/conversations")
def list_conversations():
    try:
        import datetime as _dt

        def _iso(v):
            if isinstance(v, (_dt.datetime, _dt.date)):
                try:
                    return v.isoformat()
                except Exception:
                    return str(v)
            return v

        def _sanitize_message_row(row: dict) -> dict:
            out = {}
            for k, v in (row or {}).items():
                if k in {"created_at", "updated_at", "timestamp"}:
                    out[k] = _iso(v)
                else:
                    out[k] = v
            # Ensure metadata is a dict
            meta = out.get("metadata")
            out["metadata"] = meta if isinstance(meta, dict) else ({} if meta is None else {"value": meta})
            return out

        user_id = get_user_id()
        # Auto-prune empty sessions older than a grace window to keep things tidy
        try:
            from backend.supabase_service import supabase_service as _svc
            # Keep very recent empties (e.g., user just tapped New Chat); prune older than 15 minutes
            _svc.prune_empty_sessions(user_id, older_than_minutes=15)
        except Exception:
            pass
        sessions = supabase_service.get_chat_sessions(user_id) or []
        conversations = []
        for s in (sessions if isinstance(sessions, list) else []):
            sid = s.get("id") if isinstance(s, dict) else None
            if not sid:
                continue
            try:
                messages_raw = supabase_service.get_chat_messages(sid) or []
                # Auto-delete sessions that have no messages at all (strict empty)
                if not messages_raw:
                    try:
                        supabase_service.delete_chat_session(sid)
                    except Exception:
                        pass
                    continue
            except Exception:
                messages_raw = []
            messages = [_sanitize_message_row(m) for m in (messages_raw if isinstance(messages_raw, list) else [])]
            conversations.append({
                "id": sid,
                "title": (s.get("title") if isinstance(s, dict) else None) or "New Chat",
                "created_at": _iso((s.get("created_at") if isinstance(s, dict) else None)),
                "updated_at": _iso(((s.get("updated_at") if isinstance(s, dict) else None) or (s.get("created_at") if isinstance(s, dict) else None))),
                "messages": messages,
            })
        return create_success_response(conversations, "Conversations retrieved successfully")
    except Exception as e:
        return create_error_response(f"Failed to list conversations: {e}", 500)


@conversations_bp.delete("/conversations")
def delete_all_conversations():
    user_id = get_user_id()
    # Delete all sessions for user
    for s in supabase_service.get_chat_sessions(user_id):
        supabase_service.delete_chat_session(s.get("id"))
    return create_success_response(True, "All conversations deleted")


@conversations_bp.delete("/conversations/<session_id>")
def delete_conversation(session_id: str):
    supabase_service.delete_chat_session(session_id)
    return create_success_response(True, "Conversation deleted")


# Persist Desmos graph state to a specific assistant message (metadata.graph_state)
@conversations_bp.post("/messages/<message_id>/graph-state")
def save_graph_state(message_id: str):
    try:
        data = request.get_json(silent=True) or {}
        state = data.get("state")
        if state is None:
            return create_error_response("state is required", 400)
        ok = supabase_service.update_chat_message_metadata(message_id, {"graph_state": state})
        if not ok:
            return create_error_response("Failed to save state", 500)
        return create_success_response(True, "Graph state saved")
    except Exception as e:
        return create_error_response(f"Failed to save graph state: {e}", 500)


# Update conversation title (chat name)
@conversations_bp.post("/conversations/<session_id>/title")
def set_conversation_title(session_id: str):
    try:
        data = request.get_json(silent=True) or {}
        title = (data.get("title") or "").strip()
        if not title:
            return create_error_response("title is required", 400)
        # Temp client-side IDs are expected during optimistic UI creation.
        # Ignore them to avoid noisy 500s in the browser console.
        if str(session_id).startswith("temp-"):
            return create_success_response(True, "Skipped title update for temporary session")

        session = supabase_service.get_chat_session(session_id)
        if not session:
            return create_success_response(True, "Skipped title update: session not found")

        ok = supabase_service.update_chat_session_title(session_id, title)
        if not ok:
            return create_success_response(True, "Skipped title update")
        return create_success_response(True, "Title updated")
    except Exception as e:
        logger.warning("Non-fatal title update error for %s: %s", session_id, e)
        return create_success_response(True, "Skipped title update")

