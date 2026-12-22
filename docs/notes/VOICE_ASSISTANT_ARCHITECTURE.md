# Voice Assistant System - Architecture & Data Flow

## System Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           FRONTEND (React/TypeScript)                        │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                               │
│  Voice Endpoints:                                                             │
│  1. POST /api/voice/session        → Create new voice session               │
│  2. GET  /api/voice/session/<id>/messages  → List messages [VULNERABLE]    │
│  3. DELETE /api/voice/session/<id> → Delete session [VULNERABLE]           │
│  4. POST /api/voice/message        → Send message & get response            │
│  5. POST /api/voice/chat           → Quick chat without session             │
│  6. GET  /api/voice/personality    → Get Ren personality                 │
│                                                                               │
└─────────────────────────────────────────────────────────────────────────────┘
                                    ↓ HTTP/JSON
┌─────────────────────────────────────────────────────────────────────────────┐
│                      BACKEND - Flask Application                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                               │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │ backend/new_backend/routes/voice.py (562 lines)                     │   │
│  ├──────────────────────────────────────────────────────────────────────┤   │
│  │                                                                       │   │
│  │  create_voice_session():                                             │   │
│  │    ├─ get_user_id()  [BROKEN: regenerates on cookie loss]           │   │
│  │    ├─ _create(user_id) → storage                                    │   │
│  │    └─ resp.set_cookie() [MAY FAIL: no fallback]                     │   │
│  │                                                                       │   │
│  │  list_voice_messages(session_id):                                    │   │
│  │    ├─ _list(session_id) [VULNERABLE: no auth check!]               │   │
│  │    └─ return messages                                                │   │
│  │                                                                       │   │
│  │  delete_voice_session(session_id):                                   │   │
│  │    ├─ get_user_id() [VULNERABLE: can be wrong user]                │   │
│  │    └─ _delete() [NO OWNERSHIP VALIDATION]                           │   │
│  │                                                                       │   │
│  │  create_voice_message():                                             │   │
│  │    ├─ get_user_id()                                                 │   │
│  │    ├─ _add(session_id, "user", content) [SAVED BEFORE VALIDATION!] │   │
│  │    ├─ Check mode (video/flashcard/etc)                              │   │
│  │    │  ├─ No mode: Call OpenRouter directly                          │   │
│  │    │  │  ├─ history = _list(session_id)  [12 message limit]        │   │
│  │    │  │  ├─ Call with image if provided                             │   │
│  │    │  │  └─ _add(session_id, "assistant", response)                │   │
│  │    │  │                                                               │   │
│  │    │  └─ Special mode: Delegate to /api/generate                    │   │
│  │    │     ├─ POST /api/generate with voice_session_id                │   │
│  │    │     └─ _add(session_id, "assistant", response)                │   │
│  │    │                                                                  │   │
│  │    └─ resp.set_cookie() [user_id NOT returned]                      │   │
│  │                                                                       │   │
│  │  Ren Personality System Prompt:                                    │   │
│  │    - _get_dr_luna_system_prompt()                                    │   │
│  │    - 80+ lines of personality definition                             │   │
│  │    - Used in both direct chat and delegation                         │   │
│  │                                                                       │   │
│  │  Helper Functions:                                                   │   │
│  │    - _limit_response_length(text, max_length=300)                   │   │
│  │    - _parse_data_url(url) [SILENT FAILURES]                         │   │
│  │    - _build_messages_with_image()                                    │   │
│  │    - _synthesize_tts_if_requested() [STORES IN /TMP!]               │   │
│  │                                                                       │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                                                                               │
│                                    ↓                                         │
│                                                                               │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │ backend/new_backend/routes/generate.py (5124 lines)                 │   │
│  ├──────────────────────────────────────────────────────────────────────┤   │
│  │                                                                       │   │
│  │  generate() endpoint:                                                │   │
│  │    ├─ get_user_id()                                                 │   │
│  │    ├─ Extract voice_session_id from payload [NEW PARAM]             │   │
│  │    │                                                                  │   │
│  │    ├─ _load_recent_history(limit=14):                               │   │
│  │    │  ├─ IF voice_session_id:                                       │   │
│  │    │  │  ├─ storage.list_voice_messages(voice_session_id)          │   │
│  │    │  │  └─ return last 14 messages                                 │   │
│  │    │  │                                                               │   │
│  │    │  └─ ELSE IF session_id:                                        │   │
│  │    │     ├─ supabase_service.get_chat_messages()                   │   │
│  │    │     └─ return last 14 messages                                 │   │
│  │    │                                                                  │   │
│  │    ├─ Process video/flashcard/exam/etc modes                        │   │
│  │    └─ return response                                                │   │
│  │                                                                       │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                                                                               │
│                                    ↓                                         │
│                                                                               │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │ backend/new_backend/utils.py                                        │   │
│  ├──────────────────────────────────────────────────────────────────────┤   │
│  │                                                                       │   │
│  │  get_user_id() [CRITICAL BUG]:                                       │   │
│  │    1. Check request.cookies.get("user_id")                          │   │
│  │    2. Check request.headers.get("X-User-ID")                        │   │
│  │    3. Check request.args.get("user_id")                             │   │
│  │    4. Generate NEW uuid.uuid4() [← PROBLEM: regenerated each call!] │   │
│  │                                                                       │   │
│  │  normalize_chat_latex(text): ✓ Working                              │   │
│  │  maybe_build_datetime_response(text): ✓ Working                     │   │
│  │                                                                       │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                                                                               │
└─────────────────────────────────────────────────────────────────────────────┘
                                    ↓
┌─────────────────────────────────────────────────────────────────────────────┐
│                         STORAGE LAYER - JSON Files                           │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                               │
│  backend/new_backend/storage.py (183 lines)                                 │
│                                                                               │
│  ┌────────────────────────────────────────────────────────────────────┐    │
│  │ VOICE SESSION STORAGE                                              │    │
│  ├────────────────────────────────────────────────────────────────────┤    │
│  │                                                                    │    │
│  │ In-Memory Dict:                                                  │    │
│  │   voice_sessions_by_user[user_id] = [                           │    │
│  │     {                                                             │    │
│  │       "id": "uuid",                                              │    │
│  │       "user_id": "uuid",                                         │    │
│  │       "title": "Learning Session with Ren",                   │    │
│  │       "created_at": "iso-timestamp",                            │    │
│  │       "updated_at": "iso-timestamp" ← NEVER UPDATED!            │    │
│  │     }                                                             │    │
│  │   ]                                                               │    │
│  │                                                                    │    │
│  │   voice_messages_by_session[session_id] = [                     │    │
│  │     {                                                             │    │
│  │       "id": "uuid",                                              │    │
│  │       "role": "user" | "assistant",                             │    │
│  │       "content": "text",                                         │    │
│  │       "metadata": {...},                                         │    │
│  │       "created_at": "iso-timestamp"                             │    │
│  │     },                                                            │    │
│  │     ...                                                           │    │
│  │   ]  ← NO LIMIT! Unbounded growth!                              │    │
│  │                                                                    │    │
│  │ Persistence:                                                     │    │
│  │   _VOICE_SESSIONS_FILE = cache/voice_sessions_by_user.json     │    │
│  │   _VOICE_MESSAGES_FILE = cache/voice_messages_by_session.json  │    │
│  │                                                                    │    │
│  │ Locking:                                                         │    │
│  │   _lock = threading.Lock() [SHARED WITH MAIN CHAT]              │    │
│  │   ├─ _persist_voice()                                           │    │
│  │   │  ├─ _dump_json(_VOICE_SESSIONS_FILE, ...)                 │    │
│  │   │  └─ _dump_json(_VOICE_MESSAGES_FILE, ...)                 │    │
│  │                                                                    │    │
│  └────────────────────────────────────────────────────────────────────┘    │
│                                                                               │
└─────────────────────────────────────────────────────────────────────────────┘
                                    ↓
┌─────────────────────────────────────────────────────────────────────────────┐
│                       EXTERNAL SERVICES                                      │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                               │
│  OpenRouter API:                                                             │
│    - model: xiaomi/mimo-v2-flash [WRONG - should be google/gemini]       │
│    - endpoint: https://openrouter.ai/api/v1/chat/completions              │
│    - timeout: 90 seconds [TOO LONG]                                        │
│    - temperature: 0.8                                                        │
│                                                                               │
│  gTTS (Google Text-to-Speech):                                              │
│    - Language: Detected or specified by client                              │
│    - Output: /tmp/audio_output/va_read_*.mp3 [EPHEMERAL!]                  │
│                                                                               │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Data Flow Diagrams

### Flow 1: Voice Session Creation

```
Client
  │
  ├─ POST /api/voice/session { title?: string }
  │
  └─→ voice.py: create_voice_session()
      │
      ├─ get_user_id()
      │  ├─ Check cookies
      │  ├─ Check headers
      │  ├─ Check query params
      │  └─ Generate NEW uuid (if all missing) [BUG: can lose user ID]
      │
      ├─ storage.create_voice_session(user_id, title)
      │  │
      │  ├─ Generate session_id = uuid
      │  ├─ voice_sessions_by_user[user_id].insert(0, session)
      │  ├─ voice_messages_by_session[session_id] = []
      │  └─ _persist_voice()
      │     └─ Write to cache/voice_sessions_by_user.json
      │        Write to cache/voice_messages_by_session.json
      │
      ├─ resp.set_cookie("user_id", user_id) [MAY FAIL]
      │
      └─ return { id, user_id, title, created_at, updated_at }

Client stores session_id in state
Client continues with user_id (from cookie if set, else lost!)
```

### Flow 2: Send Voice Message (Direct Chat Mode)

```
Client
  │
  ├─ POST /api/voice/message { session_id, content, read_aloud?: bool }
  │
  └─→ voice.py: create_voice_message()
      │
      ├─ get_user_id() [← Can be different from session creator!]
      │
      ├─ Validate session_id exists [MISSING!] ← VULNERABILITY
      │
      ├─ storage.add_voice_message(session_id, "user", content)
      │  ├─ Create message object
      │  ├─ voice_messages_by_session[session_id].append(message)
      │  └─ _persist_voice()  [NOW SAVED EVEN IF REQUEST FAILS!]
      │
      ├─ NOT (video_mode OR flashcard_mode OR ...) → Direct chat
      │  │
      │  ├─ api_key = os.getenv("OPENROUTER_API_KEY")
      │  ├─ model = os.getenv("OPENROUTER_VOICE_MODEL", "xiaomi/mimo-v2-flash")
      │  │
      │  ├─ history = storage.list_voice_messages(session_id)
      │  │  └─ trimmed = history[-12:]  [12 message limit]
      │  │
      │  ├─ _build_messages_with_image(trimmed, content, image_data_url)
      │  │  ├─ System prompt = _get_dr_luna_system_prompt()
      │  │  ├─ Add history
      │  │  └─ Return: (base_messages, payload1, payload2)
      │  │
      │  ├─ requests.post(openrouter, payload1, timeout=90)
      │  │  │
      │  │  └─ IF response.status_code in (400, 415, 422):
      │  │     └─ Retry with payload2  [Different message format]
      │  │
      │  ├─ text_out = response.json().choices[0].message.content
      │  │
      │  ├─ text_out = normalize_chat_latex(text_out)
      │  │
      │  ├─ text_out = _limit_response_length(text_out, max_length=300)
      │  │
      │  ├─ IF read_aloud:
      │  │  ├─ _synthesize_tts_if_requested(text_out, language)
      │  │  │  ├─ Detect language [OR use provided]
      │  │  │  ├─ out_dir = Path("/tmp/audio_output") [EPHEMERAL!]
      │  │  │  ├─ Save TTS: gTTS(text_out).save()
      │  │  │  └─ Return: /api/tts/file/va_read_*.mp3
      │  │  │
      │  │  └─ meta["audio_url"] = audio_url
      │  │
      │  ├─ storage.add_voice_message(session_id, "assistant", text_out, meta)
      │  │  └─ _persist_voice()
      │  │
      │  └─ assistant_msg = returned message
      │
      ├─ resp.set_cookie("user_id", user_id)
      │
      └─ return {
           session_id,
           user_message,
           assistant_message,
           messages: [all messages in session]
         }

Client receives response
Client updates UI with messages
Audio file stored in /tmp (will be deleted on reboot!)
User ID cookie set (if not already)
```

### Flow 3: Send Voice Message (Special Mode - Delegation)

```
Client
  │
  ├─ POST /api/voice/message { session_id, content, video_mode: true }
  │
  └─→ voice.py: create_voice_message()
      │
      ├─ ... [same as Flow 2 up to mode check] ...
      │
      ├─ (video_mode OR flashcard_mode OR ...) → Delegate
      │  │
      │  ├─ storage.add_voice_message(session_id, "user", content)
      │  │  └─ _persist_voice()  [USER MESSAGE ALREADY SAVED]
      │  │
      │  ├─ Build payload for /api/generate:
      │  │  ├─ "message": content
      │  │  ├─ "voice_session_id": session_id  [KEY: links context]
      │  │  ├─ "video_mode": true
      │  │  ├─ "language": lang
      │  │  ├─ "image_data": image_url (if provided)
      │  │  └─ "file_data_base64": file_data (if provided)
      │  │
      │  ├─ requests.post("/api/generate", payload, timeout=180)
      │  │  │
      │  │  └─→ generate.py: generate()
      │  │      │
      │  │      ├─ Extract voice_session_id from payload
      │  │      │
      │  │      ├─ _load_recent_history(limit=14):
      │  │      │  ├─ IF voice_session_id:
      │  │      │  │  ├─ storage.list_voice_messages(voice_session_id)
      │  │      │  │  └─ return last 14 messages
      │  │      │  │
      │  │      │  └─ ELSE IF session_id:
      │  │      │     └─ supabase.get_chat_messages()
      │  │      │
      │  │      ├─ Process video generation
      │  │      ├─ Call LLM with context
      │  │      └─ return { content, type, video_url, ... }
      │  │
      │  ├─ Extract response data
      │  │
      │  ├─ storage.add_voice_message(session_id, "assistant", content_text, meta)
      │  │  └─ _persist_voice()  [ASSISTANT MESSAGE SAVED]
      │  │
      │  └─ assistant_msg = returned message
      │
      ├─ resp.set_cookie("user_id", user_id)
      │
      └─ return {
           session_id,
           user_message,
           assistant_message,
           messages: [all messages]
         }
```

### Flow 4: Authorization Vulnerability

```
Attacker
  │
  ├─ Creates account A, gets user_id = "user-aaaaaa"
  │
  ├─ Creates voice session under account A
  │  └─ Receives session_id = "sess-1234567"
  │
  ├─ Logs into account B, gets user_id = "user-bbbbbb"
  │
  ├─ Makes request:
  │  └─ GET /api/voice/session/sess-1234567/messages
  │     └─ Headers: { "X-User-ID": "user-bbbbbb" }
  │
  └─→ voice.py: list_voice_messages()
      │
      ├─ session_id = "sess-1234567"
      │
      ├─ msgs = storage.list_voice_messages(session_id)
      │  └─ [NO CHECK that session belongs to user-bbbbbb!]
      │
      └─ Return messages from Account A's session!

Result: INFORMATION DISCLOSURE - Account A's private learning session visible to Account B!
```

---

## Cache File Structure

### File 1: cache/voice_sessions_by_user.json

```json
{
  "user-uuid-abc123": [
    {
      "id": "session-uuid-xyz789",
      "user_id": "user-uuid-abc123",
      "title": "Learning Session with Ren",
      "created_at": "2025-12-23T14:30:00.000000",
      "updated_at": "2025-12-23T14:30:00.000000"
    },
    {
      "id": "session-uuid-xyz790",
      "user_id": "user-uuid-abc123",
      "title": "Math Tutoring",
      "created_at": "2025-12-23T13:00:00.000000",
      "updated_at": "2025-12-23T13:00:00.000000"
    }
  ],
  "user-uuid-def456": [
    {
      "id": "session-uuid-xyz791",
      "user_id": "user-uuid-def456",
      "title": "Physics Study Group",
      "created_at": "2025-12-23T12:00:00.000000",
      "updated_at": "2025-12-23T12:00:00.000000"
    }
  ]
}
```

### File 2: cache/voice_messages_by_session.json

```json
{
  "session-uuid-xyz789": [
    {
      "id": "msg-001",
      "role": "user",
      "content": "What is the integral of x^2?",
      "metadata": {},
      "created_at": "2025-12-23T14:30:15.000000"
    },
    {
      "id": "msg-002",
      "role": "assistant",
      "content": "Ah, this is a classic calculus problem! The integral of $x^2$ is $\\frac{x^3}{3} + C$...",
      "metadata": {
        "type": "chat",
        "audio_url": "/api/tts/file/va_read_abcd1234.mp3"
      },
      "created_at": "2025-12-23T14:30:25.000000"
    },
    {
      "id": "msg-003",
      "role": "user",
      "content": "What about x^3?",
      "metadata": {},
      "created_at": "2025-12-23T14:31:00.000000"
    }
  ],
  "session-uuid-xyz790": [
    {
      "id": "msg-101",
      "role": "user",
      "content": "Create a video about derivatives",
      "metadata": {},
      "created_at": "2025-12-23T13:00:30.000000"
    },
    {
      "id": "msg-102",
      "role": "assistant",
      "content": "I've created a video about derivatives!",
      "metadata": {
        "type": "video",
        "video_url": "/media/videos/...",
        "manim_code": "class DerivativeScene(...)...",
        "title": "Understanding Derivatives"
      },
      "created_at": "2025-12-23T13:05:00.000000"
    }
  ]
}
```

---

## Key Issues Mapped to Code

| Issue | File | Lines | Problem | Fix |
|-------|------|-------|---------|-----|
| No Authorization | voice.py | 269-283 | `session_id` parameter, no ownership check | Add validation against user_sessions |
| User ID Loss | utils.py | 122-131 | Regenerates UUID if cookie missing | Return user_id in response body |
| Message Pre-Save | voice.py | 315 | Saved before validation | Move after delegation succeeds |
| No Timestamp Update | storage.py | 167-177 | `updated_at` never refreshed | Update on message add |
| Unbounded Growth | storage.py | 175 | No history limit | Keep last 500 messages |
| TTS in /tmp | voice.py | 427-432 | Ephemeral storage | Move to /project6/output/audio |
| Missing Datetime Check | voice.py | 287-558 | Skips quick response path | Add check after message validation |
| Shared Lock | storage.py | 21 | Same lock for voice+chat | Separate `_core_lock` and `_voice_lock` |
| Wrong Model | voice.py | 99, 439 | Uses deepseek instead of google | Change to "xiaomi/mimo-v2-flash" |
| No Rate Limit | voice.py | All endpoints | Unbounded requests | Add @rate_limit decorator |

---

## Session Lifecycle

```
1. CREATE
   POST /api/voice/session
   └─ voice_sessions_by_user[user_id] += [session]
   └─ voice_messages_by_session[session_id] = []

2. USE
   POST /api/voice/message { session_id, content }
   └─ voice_messages_by_session[session_id] += [user_msg, assistant_msg]
   └─ (NO updated_at refresh) ← BUG
   └─ (NO validation that user owns session) ← SECURITY BUG

3. READ
   GET /api/voice/session/<session_id>/messages
   └─ (NO authorization check) ← SECURITY BUG
   └─ voice_messages_by_session[session_id]

4. DELETE
   DELETE /api/voice/session/<session_id>
   └─ (NO validation that user owns session) ← SECURITY BUG
   └─ voice_sessions_by_user[user_id].remove(session)
   └─ voice_messages_by_session.pop(session_id)

5. RECOVER (if cookie lost)
   └─ CANNOT - user_id regenerated, no way to find old session
   └─ FIX: Return user_id in response, require client to store
```

---

## Comparison: Voice vs Main Chat

| Aspect | Voice Assistant | Main Chat |
|--------|-----------------|-----------|
| Session Storage | JSON (local) | Supabase (cloud) |
| Message Storage | JSON (local) | Supabase (cloud) |
| Persistence | File I/O with lock | Database transactions |
| History Limit | None (UNBOUNDED) | None known |
| User Auth | None ← BUG | Supabase auth required |
| Model | xiaomi/mimo-v2-flash | xiaomi/mimo-v2-flash |
| Context Window | 12 messages | 14 messages |
| Rate Limiting | None ← BUG | Unknown |
| TTS Storage | /tmp (ephemeral) | N/A for chat |
| Separation | Isolated ✓ | Separate table ✓ |

---

## Deployment Checklist

### Before Production:
- [ ] Issue #1 - Authorization: FIXED
- [ ] Issue #2 - User ID tracking: FIXED
- [ ] Issue #3 - Message validation: FIXED
- [ ] Security audit: PASSED
- [ ] Load test (50+ concurrent): PASSED
- [ ] Authorization test: PASSED
- [ ] Cookie loss recovery: TESTED
- [ ] Rate limiting: IMPLEMENTED & TESTED

### Before Beta:
- [ ] Issue #4-10: FIXED
- [ ] Message history limit: TESTED
- [ ] TTS persistence: VERIFIED
- [ ] Model consistency: VERIFIED
- [ ] Monitoring: DEPLOYED
- [ ] Documentation: UPDATED

### Before General Availability:
- [ ] Issue A1-A3: FIXED
- [ ] Performance benchmarks: PASSED
- [ ] Integration tests: PASSED (>95% coverage)
- [ ] User feedback: POSITIVE
- [ ] SLAs: MET

