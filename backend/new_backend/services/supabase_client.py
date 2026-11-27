import os
from typing import Optional, List, Dict, Any

try:
    from supabase import create_client, Client
except Exception:  # library optional at runtime
    create_client = None
    Client = None


class SupabaseWrapper:
    def __init__(self) -> None:
        self.url = os.environ.get("SUPABASE_URL")
        self.key = os.environ.get("SUPABASE_ANON_KEY") or os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
        from typing import Any as _Any  # local alias to avoid linter confusion
        self.client: Optional[_Any] = None
        if self.url and self.key and create_client:
            try:
                self.client = create_client(self.url, self.key)
            except Exception:
                self.client = None

    def available(self) -> bool:
        return self.client is not None

    # Conversation/session helpers — shapes aligned to frontend
    def create_session(self, user_id: str, title: str) -> Dict[str, Any]:
        if not self.client:
            return {
                "id": user_id,  # dummy to keep shape; replaced by frontend on next fetch
                "user_id": user_id,
                "title": title,
                "created_at": None,
            }
        # Implement actual insert when schema known
        return {
            "id": user_id,
            "user_id": user_id,
            "title": title,
            "created_at": None,
        }

    def list_conversations(self, user_id: str) -> List[Dict[str, Any]]:
        if not self.client:
            return []
        return []

    def list_messages(self, session_id: str) -> List[Dict[str, Any]]:
        if not self.client:
            return []
        return []

    def add_message(self, session_id: str, user_id: str, role: str, content: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        if not self.client:
            return
        return

