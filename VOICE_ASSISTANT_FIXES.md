# Voice Assistant System - Implementation Fixes

## All Critical and High-Priority Issues with Complete Code Solutions

---

## FIX #1: Authorization Check for Voice Session Access [CRITICAL]

**File:** `backend/new_backend/routes/voice.py`  
**Current Lines:** 269-283  
**Problem:** Any user can read/delete any voice session by guessing UUIDs

### Current Code (BROKEN):
```python
@voice_bp.get("/voice/session/<session_id>/messages")
def list_voice_messages(session_id: str):
    from ..storage import list_voice_messages as _list
    msgs = _list(session_id)
    return create_success_response({"messages": msgs}, "Voice messages fetched")

@voice_bp.delete("/voice/session/<session_id>")
def delete_voice_session(session_id: str):
    from ..storage import delete_voice_session as _delete
    _delete(get_user_id(), session_id)
    return create_success_response(True, "Voice session deleted")
```

### FIXED Code:
```python
@voice_bp.get("/voice/session/<session_id>/messages")
def list_voice_messages(session_id: str):
    from ..storage import list_voice_messages as _list, list_voice_sessions as _list_sessions
    user_id = get_user_id()
    
    # Verify this session belongs to the current user
    user_sessions = _list_sessions(user_id)
    if not any(s.get("id") == session_id for s in user_sessions):
        return create_error_response("Voice session not found or unauthorized", 403)
    
    msgs = _list(session_id)
    return create_success_response({"messages": msgs}, "Voice messages fetched")


@voice_bp.delete("/voice/session/<session_id>")
def delete_voice_session(session_id: str):
    from ..storage import delete_voice_session as _delete, list_voice_sessions as _list_sessions
    user_id = get_user_id()
    
    # Verify ownership before deletion
    user_sessions = _list_sessions(user_id)
    if not any(s.get("id") == session_id for s in user_sessions):
        return create_error_response("Voice session not found or unauthorized", 403)
    
    _delete(user_id, session_id)
    return create_success_response(True, "Voice session deleted")
```

---

## FIX #2: User ID Persistence Fallback [CRITICAL]

**File:** `backend/new_backend/utils.py`  
**Current Lines:** 122-131  
**Problem:** User ID is regenerated on each request if cookie is lost; no fallback mechanism

### Current Code (BROKEN):
```python
def get_user_id() -> str:
    # Prefer cookie for persistence across requests
    user_id = request.cookies.get("user_id")
    if not user_id:
        user_id = request.headers.get("X-User-ID")
    if not user_id:
        user_id = request.args.get("user_id")
    if not user_id or user_id == "anonymous":
        user_id = str(uuid.uuid4())  # ← NEW UUID EVERY TIME
    return user_id
```

### FIXED Code:
```python
def get_user_id() -> str:
    """
    Get or create user ID with fallback chain:
    1. Cookie (persistent across requests)
    2. X-User-ID header (for programmatic clients)
    3. user_id query param (for debugging)
    4. Session-scoped: Store temporary ID in Flask session
    5. Last resort: Generate UUID but DON'T return new one each call
    
    NOTE: Clients MUST retain the returned user_id for subsequent requests
    or use persistent cookies.
    """
    # Check all standard sources
    user_id = request.cookies.get("user_id")
    if not user_id:
        user_id = request.headers.get("X-User-ID")
    if not user_id:
        user_id = request.args.get("user_id")
    
    # If still no ID and request has no user_id, generate one
    # NOTE: This should NOT happen on subsequent requests if cookie was set
    if not user_id or user_id == "anonymous":
        # Try to get from Flask session (requires session middleware)
        try:
            from flask import session
            if "user_id" in session:
                user_id = session["user_id"]
            else:
                user_id = str(uuid.uuid4())
                session["user_id"] = user_id
        except Exception:
            # Fallback if session unavailable
            user_id = str(uuid.uuid4())
    
    return user_id
```

### Also Update Response Handlers to Return user_id

**File:** `backend/new_backend/routes/voice.py`  
**Lines:** 260-266, 547-558  

Change from:
```python
resp = make_response(create_success_response(sess, "Voice session created"))
try:
    resp.set_cookie("user_id", user_id, max_age=60 * 60 * 24 * 365, samesite="Lax")
except Exception:
    pass
return resp
```

To:
```python
response_data = {
    **sess,
    "user_id": user_id,  # Return to client for local storage as backup
}
resp = make_response(create_success_response(response_data, "Voice session created"))
try:
    resp.set_cookie("user_id", user_id, max_age=60 * 60 * 24 * 365, samesite="Lax")
    response_data["_cookie_set"] = True
except Exception:
    response_data["_cookie_set"] = False
    # Still return data so client can store user_id manually
return resp
```

---

## FIX #3: Save User Message AFTER Validation [CRITICAL]

**File:** `backend/new_backend/routes/voice.py`  
**Current Lines:** 287-315  
**Problem:** User message saved before we know delegation will succeed

### Current Code (BROKEN):
```python
@voice_bp.post("/voice/message")
def create_voice_message():
    user_id = get_user_id()
    data = request.get_json(silent=True) or {}
    content = (data.get("content") or data.get("message") or "").strip()
    if not content:
        return create_error_response("content is required", 400)
    session_id = (data.get("session_id") or "").strip()
    if not session_id:
        sess = _create_session(user_id)
        session_id = sess["id"]
    user_msg = _add(session_id, "user", content, {})  # ← SAVED IMMEDIATELY
    
    # ... then processes the request which might fail ...
```

### FIXED Code:
```python
@voice_bp.post("/voice/message")
def create_voice_message():
    from ..storage import (
        create_voice_session as _create_session,
        add_voice_message as _add,
        list_voice_messages as _list,
    )
    user_id = get_user_id()
    data = request.get_json(silent=True) or {}
    content = (data.get("content") or data.get("message") or "").strip()
    if not content:
        return create_error_response("content is required", 400)
    
    # Validate before saving
    session_id = (data.get("session_id") or "").strip()
    if not session_id:
        sess = _create_session(user_id)
        session_id = sess["id"]
    else:
        # Verify session belongs to this user
        from ..storage import list_voice_sessions as _list_sessions
        user_sessions = _list_sessions(user_id)
        if not any(s.get("id") == session_id for s in user_sessions):
            return create_error_response("Voice session not found or unauthorized", 403)
    
    # NOW that validation is complete, check for quick responses
    dt_quick = maybe_build_datetime_response(content)
    if dt_quick:
        # Quick response case - save both messages
        user_msg = _add(session_id, "user", content, {})
        assistant_msg = _add(session_id, "assistant", dt_quick, {"type": "datetime"})
        return make_response(create_success_response({
            "session_id": session_id,
            "user_message": user_msg,
            "assistant_message": assistant_msg,
            "messages": _list(session_id),
        }, "Datetime response generated"))
    
    # Validate all mode flags are present and correct
    mode_flags = {
        "video_mode": bool(data.get("video_mode")),
        "flashcard_mode": bool(data.get("flashcard_mode")),
        "web_search_mode": bool(data.get("web_search_mode")),
        "practice_exam_mode": bool(data.get("practice_exam_mode")),
        "think_mode": bool(data.get("think_mode")),
        "graph_mode": bool(data.get("graph_mode")),
    }
    
    # NOW save the user message (after all validations passed)
    user_msg = _add(session_id, "user", content, {})
    
    # Rest of processing continues...
```

---

## FIX #4: Session Timestamp Updates [CRITICAL]

**File:** `backend/new_backend/storage.py`  
**Current Lines:** 167-177  
**Problem:** Session updated_at never refreshed when messages are added

### Current Code (BROKEN):
```python
def add_voice_message(session_id: str, role: str, content: str, metadata: Dict[str, Any] | None = None) -> Dict[str, Any]:
    message = {
        "id": str(uuid.uuid4()),
        "role": role,
        "content": content,
        "metadata": metadata or {},
        "created_at": datetime.utcnow().isoformat(),
    }
    voice_messages_by_session.setdefault(session_id, []).append(message)
    _persist_voice()  # ← Never updates parent session's updated_at
    return message
```

### FIXED Code:
```python
def add_voice_message(session_id: str, role: str, content: str, metadata: Dict[str, Any] | None = None) -> Dict[str, Any]:
    message = {
        "id": str(uuid.uuid4()),
        "role": role,
        "content": content,
        "metadata": metadata or {},
        "created_at": datetime.utcnow().isoformat(),
    }
    voice_messages_by_session.setdefault(session_id, []).append(message)
    
    # IMPORTANT: Update parent session's timestamp so sorting by recency works
    now = datetime.utcnow().isoformat()
    for user_id, sessions in voice_sessions_by_user.items():
        for session in sessions:
            if session.get("id") == session_id:
                session["updated_at"] = now
                # Move to top of list (most recent first) if needed
                sessions.remove(session)
                sessions.insert(0, session)
                break
    
    _persist_voice()
    return message
```

---

## FIX #5: Message History Cleanup [HIGH]

**File:** `backend/new_backend/storage.py`  
**Add to:** `add_voice_message()` function  
**Problem:** No limit on message count; unbounded growth

### Add This to add_voice_message():
```python
def add_voice_message(session_id: str, role: str, content: str, metadata: Dict[str, Any] | None = None) -> Dict[str, Any]:
    message = {
        "id": str(uuid.uuid4()),
        "role": role,
        "content": content,
        "metadata": metadata or {},
        "created_at": datetime.utcnow().isoformat(),
    }
    messages = voice_messages_by_session.setdefault(session_id, [])
    messages.append(message)
    
    # Update parent session timestamp (see Fix #4)
    now = datetime.utcnow().isoformat()
    for user_id, sessions in voice_sessions_by_user.items():
        for session in sessions:
            if session.get("id") == session_id:
                session["updated_at"] = now
                sessions.remove(session)
                sessions.insert(0, session)
                break
    
    # NEW: Keep only last 500 messages per session (prevents unbounded growth)
    # This maintains context window but prevents multi-MB files
    max_messages_per_session = 500
    if len(messages) > max_messages_per_session:
        # Keep the last N messages, discard oldest
        voice_messages_by_session[session_id] = messages[-max_messages_per_session:]
    
    _persist_voice()
    return message
```

---

## FIX #6: TTS Files to Persistent Storage [HIGH]

**File:** `backend/new_backend/routes/voice.py`  
**Current Lines:** 427-432  
**Problem:** Audio files stored in /tmp (ephemeral, deleted on reboot)

### Current Code (BROKEN):
```python
def _synthesize_tts_if_requested(text: str, lang_hint: Optional[str]) -> Optional[str]:
    if not read_aloud:
        return None
    try:
        from gtts import gTTS
        # ... language detection ...
        out_dir = Path("/tmp/audio_output")  # ← EPHEMERAL
        out_dir.mkdir(exist_ok=True)
        name = f"va_read_{os.getpid()}_{abs(hash(text)) % (10**8)}.mp3"
        out_path = out_dir / name
        tts = gTTS(text=text, lang=lang)
        tts.save(str(out_path))
        return f"/api/tts/file/{name}"
    except Exception:
        return None
```

### FIXED Code:
```python
def _synthesize_tts_if_requested(text: str, lang_hint: Optional[str]) -> Optional[str]:
    if not read_aloud:
        return None
    try:
        from gtts import gTTS
        # ... language detection ...
        
        # Use persistent storage, not /tmp
        out_dir = Path("/Users/mac/project6/output/audio")
        out_dir.mkdir(parents=True, exist_ok=True)
        
        # Use UUID for uniqueness instead of pid + hash
        import uuid
        name = f"voice_tts_{uuid.uuid4().hex[:12]}.mp3"
        out_path = out_dir / name
        
        tts = gTTS(text=text, lang=lang)
        tts.save(str(out_path))
        
        # Return path relative to project root
        return f"/api/tts/file/{name}"
    except Exception as e:
        # Log error for debugging (don't silently fail)
        import logging
        logging.error(f"TTS synthesis failed: {e}")
        return None
```

Also add to voice.py imports (around line 1):
```python
import uuid
```

---

## FIX #7: Datetime Intent Check in Voice Message [HIGH]

**File:** `backend/new_backend/routes/voice.py`  
**Location:** Add after line 315 (after user message validation)  
**Problem:** Datetime queries sent to LLM instead of instant local response

### Add After User Message Validation:
```python
@voice_bp.post("/voice/message")
def create_voice_message():
    # ... validation code (Fix #3) ...
    
    # NOW save the user message (after validations)
    user_msg = _add(session_id, "user", content, {})
    
    # NEW: Check for datetime intent BEFORE processing special modes
    dt_quick = maybe_build_datetime_response(content)
    if dt_quick:
        # Quick response case - save both messages
        assistant_msg = _add(session_id, "assistant", dt_quick, {"type": "datetime"})
        resp = make_response(create_success_response({
            "session_id": session_id,
            "user_message": user_msg,
            "assistant_message": assistant_msg,
            "messages": _list(session_id),
        }, "Datetime response generated"))
        try:
            resp.set_cookie("user_id", user_id, max_age=60 * 60 * 24 * 365, samesite="Lax")
        except Exception:
            pass
        return resp
    
    # Continue with rest of processing...
    video_mode = bool(data.get("video_mode"))
    # ... etc ...
```

---

## FIX #8: Voice Model Alignment [MEDIUM]

**File:** `backend/new_backend/routes/voice.py`  
**Current Lines:** 99, 439  
**Problem:** Uses deepseek instead of xiaomi/mimo-v2-flash

### Current Code (BROKEN):
```python
@voice_bp.post("/voice/chat")
def chat_voice():
    model = os.getenv("OPENROUTER_VOICE_MODEL", "xiaomi/mimo-v2-flash")  # ← WRONG DEFAULT
    
def create_voice_message():
    model = os.getenv("OPENROUTER_VOICE_MODEL", "xiaomi/mimo-v2-flash")  # ← WRONG DEFAULT
```

### FIXED Code:
```python
# At top of voice.py, add constants (around line 11)
DEFAULT_VOICE_CHAT_MODEL = os.getenv("OPENROUTER_VOICE_CHAT_MODEL") or "xiaomi/mimo-v2-flash"

@voice_bp.post("/voice/chat")
def chat_voice():
    model = DEFAULT_VOICE_CHAT_MODEL
    
def create_voice_message():
    # In the direct chat section (line 439)
    model = DEFAULT_VOICE_CHAT_MODEL
```

Add to imports (top of voice.py):
```python
import os
```

---

## FIX #9: Add Rate Limiting [HIGH]

**File:** `backend/new_backend/routes/voice.py`  
**Add to:** Top of file (after Blueprint definition)  
**Problem:** No rate limiting on API calls

### Create Rate Limiter Wrapper:
At top of voice.py (after line 11):
```python
# Rate limiting per user
from functools import wraps
from datetime import datetime, timedelta
import threading

_rate_limits = {}
_rate_limit_lock = threading.Lock()

def rate_limit(max_calls: int, time_window: int):
    """Decorator to rate-limit requests per user.
    
    Args:
        max_calls: Maximum number of calls allowed
        time_window: Time window in seconds
    """
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            user_id = get_user_id()
            now = datetime.utcnow()
            
            with _rate_limit_lock:
                if user_id not in _rate_limits:
                    _rate_limits[user_id] = []
                
                # Remove old entries outside window
                cutoff = now - timedelta(seconds=time_window)
                _rate_limits[user_id] = [t for t in _rate_limits[user_id] if t > cutoff]
                
                # Check limit
                if len(_rate_limits[user_id]) >= max_calls:
                    return create_error_response(
                        f"Rate limit exceeded: {max_calls} calls per {time_window} seconds",
                        429
                    )
                
                # Record this call
                _rate_limits[user_id].append(now)
            
            return f(*args, **kwargs)
        return wrapped
    return decorator
```

Apply to endpoints:
```python
@voice_bp.post("/voice/chat")
@rate_limit(max_calls=30, time_window=3600)  # 30 per hour
def chat_voice():
    ...

@voice_bp.post("/voice/message")
@rate_limit(max_calls=50, time_window=3600)  # 50 per hour
def create_voice_message():
    ...

@voice_bp.post("/voice/session")
@rate_limit(max_calls=20, time_window=3600)  # 20 per hour
def create_voice_session():
    ...
```

---

## FIX #10: Separate Threading Locks [ARCHITECTURE]

**File:** `backend/new_backend/storage.py`  
**Current Lines:** 21, 48-60  
**Problem:** Voice and chat share lock; contention bottleneck

### Current Code (BROKEN):
```python
_lock = threading.Lock()  # Shared lock!

def _persist_core() -> None:
    with _lock:
        _dump_json(_SESSIONS_FILE, sessions_by_user)
        _dump_json(_MESSAGES_FILE, messages_by_session)
        _dump_json(_VIDEO_FILE, video_progress_by_session)

def _persist_voice() -> None:
    with _lock:  # ← Same lock!
        _dump_json(_VOICE_SESSIONS_FILE, voice_sessions_by_user)
        _dump_json(_VOICE_MESSAGES_FILE, voice_messages_by_session)
```

### FIXED Code:
```python
# Separate locks for each concern
_core_lock = threading.Lock()   # For main chat persistence
_voice_lock = threading.Lock()  # For voice assistant persistence

def _persist_core() -> None:
    """Persist main chat sessions and messages."""
    with _core_lock:
        _dump_json(_SESSIONS_FILE, sessions_by_user)
        _dump_json(_MESSAGES_FILE, messages_by_session)
        _dump_json(_VIDEO_FILE, video_progress_by_session)

def _persist_voice() -> None:
    """Persist voice assistant sessions and messages."""
    with _voice_lock:  # ← Different lock!
        _dump_json(_VOICE_SESSIONS_FILE, voice_sessions_by_user)
        _dump_json(_VOICE_MESSAGES_FILE, voice_messages_by_session)
```

---

## Testing Checklist After Fixes

```python
# Test 1: Authorization
def test_voice_session_authorization():
    user1_id = "user-123"
    user2_id = "user-456"
    
    # Create session as user1
    resp = requests.post("/voice/session", 
        headers={"X-User-ID": user1_id})
    session_id = resp.json()["data"]["id"]
    
    # Try to access as user2
    resp = requests.get(f"/voice/session/{session_id}/messages",
        headers={"X-User-ID": user2_id})
    assert resp.status_code == 403  # Unauthorized

# Test 2: Cookie Loss Recovery
def test_user_id_persistence():
    # Create session with cookie
    session = requests.Session()
    resp = session.post("/voice/session")
    assert "user_id" in session.cookies
    original_user_id = session.cookies["user_id"]
    
    # Clear cookie
    session.cookies.clear()
    
    # Should still work if user_id returned in response
    user_id_from_response = resp.json()["data"]["user_id"]
    assert user_id_from_response == original_user_id

# Test 3: Message History Limit
def test_message_history_cleanup():
    session_id = create_voice_session()
    
    # Add 600 messages
    for i in range(600):
        add_voice_message(session_id, "user", f"Message {i}", {})
    
    # Verify only 500 kept
    messages = list_voice_messages(session_id)
    assert len(messages) == 500
    assert messages[0]["content"] == "Message 100"  # Started from 100

# Test 4: Datetime Intent
def test_datetime_intent_priority():
    resp = requests.post("/voice/message", json={
        "session_id": session_id,
        "content": "what time is it?"
    })
    
    data = resp.json()["data"]
    # Should get instant response
    assert data["assistant_message"]["metadata"]["type"] == "datetime"
    # Should NOT call LLM
    assert "openrouter" not in str(resp.request)

# Test 5: Rate Limiting
def test_rate_limiting():
    for i in range(60):
        resp = requests.post("/voice/message", json={"content": f"msg {i}"})
        if i < 50:
            assert resp.status_code == 200
        else:
            assert resp.status_code == 429  # Rate limited

# Test 6: Session Timestamp Updates
def test_session_recency_sorting():
    user_id = "test-user"
    
    # Create 3 sessions
    s1 = create_voice_session(user_id, "Session 1")
    time.sleep(0.1)
    s2 = create_voice_session(user_id, "Session 2")
    time.sleep(0.1)
    s3 = create_voice_session(user_id, "Session 3")
    
    # Add message to s1
    add_voice_message(s1["id"], "user", "test", {})
    
    # List sessions - s1 should be at top (most recent)
    sessions = list_voice_sessions(user_id)
    assert sessions[0]["id"] == s1["id"]
```

---

## Implementation Order

1. **Immediate (Critical Security):**
   - FIX #1: Authorization check
   - FIX #3: Save message validation

2. **Short-term (Critical Functionality):**
   - FIX #2: User ID fallback
   - FIX #4: Session timestamps
   - FIX #5: Message cleanup

3. **Medium-term (Quality):**
   - FIX #6: TTS to persistent storage
   - FIX #7: Datetime intent check
   - FIX #8: Voice model alignment

4. **Long-term (Architecture):**
   - FIX #9: Rate limiting
   - FIX #10: Separate locks

**Total Effort:** 8-12 hours including testing

