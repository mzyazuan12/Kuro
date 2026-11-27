from flask import Blueprint, make_response
from ..utils import create_success_response, create_error_response, get_user_id
from backend.supabase_service import supabase_service


session_bp = Blueprint("session", __name__)


@session_bp.post("/session")
def create_session():
    try:
        user_id = get_user_id()
        # Reuse an existing very recent empty session if available to avoid duplicates
        try:
            existing = supabase_service.get_chat_sessions(user_id) or []
            if existing:
                # Find the most recent session that has no messages
                for s in existing:
                    sid = s.get("id")
                    if not sid:
                        continue
                    msgs = supabase_service.get_chat_messages(sid) or []
                    if not msgs:
                        session = s
                        break
                else:
                    session = supabase_service.create_chat_session(user_id, "New Chat Session")
            else:
                session = supabase_service.create_chat_session(user_id, "New Chat Session")
        except Exception:
            session = supabase_service.create_chat_session(user_id, "New Chat Session")
        payload = session or {
            "id": None,
            "user_id": user_id,
            "title": "New Chat Session",
            "created_at": None
        }
        resp = make_response(create_success_response(payload, "Session created successfully"))
        # Persist user_id for subsequent requests
        resp.set_cookie("user_id", user_id, max_age=60 * 60 * 24 * 365, samesite="Lax")
        return resp
    except Exception as e:
        return create_error_response(f"Failed to create session: {e}", 500)

