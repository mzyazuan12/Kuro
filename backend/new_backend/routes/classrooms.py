from flask import Blueprint, request
from ..utils import create_success_response, create_error_response, get_user_id
from backend.supabase_service import supabase_service

ALLOWED_ITEM_TYPES = {"video", "flashcard", "exam", "graph"}


def normalize_item_type(item_type: str) -> str:
    """Clamp classroom items to supported types for the frontend."""
    t = (item_type or "").strip().lower()
    return t if t in ALLOWED_ITEM_TYPES else "flashcard"


classrooms_bp = Blueprint("classrooms", __name__)

# In-memory store placeholder; replace with Supabase later
_classrooms_by_user: dict[str, list[dict]] = {}
_items_by_classroom: dict[str, list[dict]] = {}


@classrooms_bp.get("/classrooms")
def list_classrooms():
    try:
        user_id = get_user_id()
        raw = supabase_service.get_classrooms(user_id) or []
        # Normalize shape for frontend expectations
        classrooms = []
        for c in (raw if isinstance(raw, list) else []):
            cid = c.get("id") or c.get("classroom_id") or c.get("uuid") or c.get("title")
            class_id = str(cid) if cid is not None else ""

            # Fetch items for this classroom and normalize
            items_raw = supabase_service.get_classroom_items(class_id) or []
            items_norm: list[dict] = []
            for it in (items_raw if isinstance(items_raw, list) else []):
                data_blob = it.get("data") if isinstance(it, dict) else {}
                payload = data_blob if isinstance(data_blob, dict) else {}
                item_type = normalize_item_type(it.get("type") or it.get("item_type") or "flashcard")
                item = {
                    "id": str(it.get("id") or ""),
                    "title": it.get("title") or it.get("name") or "Item",
                    "type": item_type,
                    "description": it.get("description") or "",
                    "createdAt": it.get("created_at") or it.get("createdAt") or "",
                    "status": it.get("status") or "active",
                }
                # Merge known preview payload keys
                for key in ("video_url", "questions", "flashcards", "exam_title", "passing_score_percentage"):
                    if key in payload:
                        item[key] = payload.get(key)
                items_norm.append(item)

            classrooms.append({
                "id": class_id,
                "name": c.get("name") or c.get("title") or "Untitled",
                "description": c.get("description") or "",
                "studentCount": int(c.get("student_count") or 0),
                "items": items_norm,
            })
        return {"success": True, "classrooms": classrooms}
    except Exception as e:
        import traceback
        print(f"Error in list_classrooms: {e}")
        traceback.print_exc()
        return create_error_response(f"Failed to load classrooms: {str(e)}", 500)


@classrooms_bp.post("/classrooms")
def create_classroom():
    user_id = get_user_id()
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return create_error_response("Classroom title is required", 400)
    created = supabase_service.create_classroom(user_id, title) or {}
    cid = created.get("id") or created.get("classroom_id") or created.get("uuid") or title
    classroom = {
        "id": str(cid) if cid is not None else "",
        "name": created.get("name") or created.get("title") or title,
        "description": created.get("description") or "",
        "studentCount": int(created.get("student_count") or 0),
        "items": [],
    }
    return {"success": True, "classroom": classroom}


@classrooms_bp.get("/classrooms/<classroom_title>/items")
def get_items(classroom_title: str):
    # Accept title lookups for compatibility
    # ClassroomPage.tsx uses title to resolve ID, but API can accept title; resolve via Supabase
    classroom = supabase_service.get_classroom_by_name(classroom_title, get_user_id())
    if not classroom:
        return {"success": True, "items": []}
    items_raw = supabase_service.get_classroom_items(classroom["id"]) or []
    items_norm: list[dict] = []
    for it in (items_raw if isinstance(items_raw, list) else []):
        data_blob = it.get("data") if isinstance(it, dict) else {}
        payload = data_blob if isinstance(data_blob, dict) else {}
        item_type = normalize_item_type(it.get("type") or it.get("item_type") or "flashcard")
        item = {
            "id": str(it.get("id") or ""),
            "title": it.get("title") or it.get("name") or "Item",
            "type": item_type,
            "description": it.get("description") or "",
            "createdAt": it.get("created_at") or it.get("createdAt") or "",
            "status": it.get("status") or "active",
        }
        for key in ("video_url", "questions", "flashcards", "exam_title", "passing_score_percentage"):
            if key in payload:
                item[key] = payload.get(key)
        items_norm.append(item)
    return {"success": True, "items": items_norm}


@classrooms_bp.post("/classrooms/<classroom_title>/items")
def add_item(classroom_title: str):
    data = request.get_json(silent=True) or {}
    classroom = supabase_service.get_classroom_by_name(classroom_title, get_user_id())
    if not classroom:
        return {"success": False, "error": "Classroom not found"}, 404
    item_type = normalize_item_type(data.get("item_type") or data.get("type") or "flashcard")
    created = supabase_service.add_classroom_item(
        classroom_id=classroom["id"],
        user_id=get_user_id(),
        item_type=item_type,
        data=data.get("data") or {}
    )
    # normalize minimal item shape for frontend
    item = {
        "id": str((created or {}).get("id") or ""),
        "title": (data.get("title") or (created or {}).get("title") or (created or {}).get("name") or (data.get("data", {}) or {}).get("exam_title") or "Item"),
        "type": item_type,
        "description": (created or {}).get("description") or "",
        "createdAt": (created or {}).get("created_at") or (created or {}).get("createdAt") or "",
        "status": (created or {}).get("status") or "active",
    }
    return {"success": True, "item": item}


@classrooms_bp.post("/classrooms/by-id/<classroom_id>/items")
def add_item_by_id(classroom_id: str):
    """Add item directly by classroom id to avoid title collisions."""
    data = request.get_json(silent=True) or {}
    item_type = normalize_item_type(data.get("item_type") or data.get("type") or "flashcard")
    created = supabase_service.add_classroom_item(
        classroom_id=classroom_id,
        user_id=get_user_id(),
        item_type=item_type,
        data=data.get("data") or {}
    )
    item = {
        "id": str((created or {}).get("id") or ""),
        "title": (data.get("title") or (created or {}).get("title") or (created or {}).get("name") or (data.get("data", {}) or {}).get("exam_title") or "Item"),
        "type": item_type,
        "description": (created or {}).get("description") or "",
        "createdAt": (created or {}).get("created_at") or (created or {}).get("createdAt") or "",
        "status": (created or {}).get("status") or "active",
    }
    return {"success": True, "item": item}


@classrooms_bp.get("/classrooms/<classroom_id>")
def get_classroom_by_id(classroom_id: str):
    # For compatibility in ClassroomPage.tsx
    # Try to find the classroom in any user bucket
    for lst in _classrooms_by_user.values():
        for c in lst:
            if c["id"] == classroom_id:
                return {"success": True, **c}
    return {"success": False, "error": "Not found"}, 404


@classrooms_bp.put("/classrooms/<classroom_id>")
def edit_classroom(classroom_id: str):
    data = request.get_json(silent=True) or {}
    new_title = (data.get("title") or "").strip()
    for user_id, lst in _classrooms_by_user.items():
        for c in lst:
            if c["id"] == classroom_id:
                if new_title:
                    c["title"] = c["name"] = new_title
                return create_success_response(True, "Classroom updated")
    return create_error_response("Not found", 404)


@classrooms_bp.delete("/classrooms/<classroom_id>")
def delete_classroom(classroom_id: str):
    supabase_service.delete_classroom(classroom_id)
    return {"success": True}


@classrooms_bp.get("/classrooms/<classroom_id>/items/<item_id>")
def open_item(classroom_id: str, item_id: str):
    # best-effort lookup across all titles buckets too
    items = supabase_service.get_classroom_items(classroom_id)
    for it in items:
        if str(it.get("id")) == str(item_id):
            normalized = dict(it)
            normalized["type"] = normalize_item_type(it.get("type") or it.get("item_type") or "flashcard")
            return {"success": True, "item": normalized}
    return {"success": False, "error": "Not found"}, 404


@classrooms_bp.delete("/classrooms/<classroom_id>/items/<item_id>")
def delete_item(classroom_id: str, item_id: str):
    try:
        deleted = supabase_service.delete_classroom_item(item_id)
        if deleted:
            return {"success": True}
        return create_error_response("Item not found", 404)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return create_error_response(f"Failed to delete item: {str(e)}", 500)

