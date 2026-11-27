# Architecture and Business Model

Single reference for backend/frontend maps, rate limiting, costs, API earnings, and subscription plans. Subscriptions, API billing, and developer API are **not implemented** in the codebase; this document records the specified business model and current technical state.

---

## 1. Backend map

**Entry:** `backend/new_backend/app.py` — `create_app()`, CORS, env loading from `.env`; all blueprints under `/api` except video progress under `/api/video`. Default port: 5005.

### Blueprint summary (prefix `/api` unless noted)

| Blueprint       | File | Purpose |
|----------------|------|--------|
| session        | `backend/new_backend/routes/session.py` | `POST /session` — create chat session, set user_id cookie |
| conversations  | `backend/new_backend/routes/conversations.py` | GET/DELETE conversations, POST title, POST message graph-state |
| generate       | `backend/new_backend/routes/generate.py` | `POST /generate`, `POST /generate/stream`, `POST /generate/web-search/stream` — core chat/code/video/flashcard/exam/agent |
| classrooms     | `backend/new_backend/routes/classrooms.py` | CRUD classrooms and items (video, flashcard, exam, graph) |
| voice          | `backend/new_backend/routes/voice.py` | voice/chat, voice/session, voice/message, voice/personality, etc. (rate-limited) |
| voice_stream   | `backend/new_backend/routes/voice_stream.py` | `POST /voice/stream` |
| tts            | `backend/new_backend/routes/tts.py` | /tts/elevenlabs, deepgram, voicevox, file |
| translate      | `backend/new_backend/routes/translate.py` | `POST /translate` |
| asr            | `backend/new_backend/routes/asr.py` | `POST /whisper` |
| video_render   | `backend/new_backend/routes/video_render.py` | `POST /video/render`, GET video file |
| video_progress | `backend/new_backend/routes/video_progress.py` | **Prefix `/api/video`** — `GET /progress/<session_id>` |
| image          | `backend/new_backend/routes/image.py` | upload, GET uploads |
| canvas         | `backend/new_backend/routes/canvas.py` | Canvas LMS: status, connect, courses, assignments, etc. |
| practice_exam  | `backend/new_backend/routes/practice_exam.py` | `POST /practice-exam/submit` |
| agent          | `backend/new_backend/routes/agent_controller.py` | agent-zero/action, agent/task, agent/step, propose, verify, execute, mac/*, etc. |
| avatar         | `backend/new_backend/routes/avatar.py` | pose, approach, retreat, gestures |
| mcp            | `backend/new_backend/routes/mcp.py` | MCP tools CRUD and execute |
| debug          | `backend/new_backend/routes/debug.py` | `POST /debug_code`, `GET /debug/routes` |

### Services

- `backend/new_backend/services/` — agent_vision_service, agent_task_manager, agent_action_executor, agent_verification_service, search_service, lang_tts, video_mode_3_service, swarm_service, etc.
- `backend/supabase_service.py` — persistence (chat_sessions, chat_messages, classrooms, classroom_items, file_attachments, video_files, animation_library).

### Persistence

- **Supabase:** chat_sessions, chat_messages, classrooms, classroom_items, file_attachments, video_files, animation_library.
- **Local:** `backend/new_backend/storage.py` (optional in-memory/JSON); teacher state in `cache/teacher_mode_state_by_session.json`.

### Backend architecture (Mermaid)

```mermaid
flowchart TB
  subgraph app [Flask App]
    createApp[create_app]
  end

  subgraph routes [Blueprints under /api]
    session_bp[session]
    conversations_bp[conversations]
    generate_bp[generate]
    classrooms_bp[classrooms]
    voice_bp[voice]
    voice_stream_bp[voice_stream]
    tts_bp[tts]
    translate_bp[translate]
    asr_bp[asr]
    video_render_bp[video_render]
    video_progress_bp["video_progress under /api/video"]
    image_bp[image]
    canvas_bp[canvas]
    practice_exam_bp[practice_exam]
    agent_bp[agent]
    avatar_bp[avatar]
    mcp_bp[mcp]
    debug_bp[debug]
  end

  subgraph services [Services]
    supabase_svc[supabase_service]
    agent_vision[agent_vision_service]
    agent_task[agent_task_manager]
    agent_exec[agent_action_executor]
    agent_verify[agent_verification_service]
    search_svc[search_service]
    lang_tts_svc[lang_tts]
    video_mode_3[video_mode_3_service]
    swarm_svc[swarm_service]
    storage_svc[storage]
  end

  subgraph external [External]
    OpenRouter[OpenRouter]
    Supabase[Supabase]
    Deepgram[Deepgram]
    Kodisc[KodiscRenderer]
  end

  createApp --> routes
  generate_bp --> agent_vision
  generate_bp --> search_svc
  generate_bp --> lang_tts_svc
  generate_bp --> video_mode_3
  generate_bp --> swarm_svc
  generate_bp --> supabase_svc
  generate_bp --> OpenRouter
  agent_bp --> agent_vision
  agent_bp --> agent_task
  agent_bp --> agent_exec
  agent_bp --> agent_verify
  agent_bp --> OpenRouter
  session_bp --> supabase_svc
  conversations_bp --> supabase_svc
  classrooms_bp --> supabase_svc
  voice_bp --> OpenRouter
  voice_bp --> storage_svc
  voice_stream_bp --> OpenRouter
  tts_bp --> Deepgram
  translate_bp --> OpenRouter
  video_render_bp --> Kodisc
  video_progress_bp --> storage_svc
  supabase_svc --> Supabase
```

---

## 2. Frontend map

**Stack:** React 19, Vite, React Router 7, Zustand, Framer Motion, Tailwind, Supabase Auth; Three.js/VRM and Live2D for avatars.

### Routes (`frontend/src/App.tsx`)

| Path | Component | Protected |
|------|-----------|-----------|
| `/` | HeroPage | No |
| `/chat` | ChatGPTLayout | Yes |
| `/classroom` | Classroom | Yes |
| `/courses` | CoursesPage | Yes |
| `/schedule` | SchedulePage | Yes |
| `/my-videos` | MyVideosPage | Yes |
| `/settings` | SettingsPage | Yes |
| `/sign-in` | SignInPage | No |
| `/sign-up` | SignUpPage | No |

Protected routes require a Supabase user; otherwise redirect to sign-in.

### Key areas

- **Chat:** ChatGPTLayout, ChatInput, MessageBubble — mode toggles (video, teacher, flashcard, exam, web search, think, graph, code, clone, agent); primary API call: `POST /api/generate`.
- **State:** `chat-store.ts` (conversations, modes, addMessage → `/api/generate`, video progress → `/api/video/progress/<id>`), `ui-store.ts`.
- **Voice:** VoiceAssistantModal — `/api/voice/stream`, `/api/voice/message`, `/api/tts/*`, `/api/agent/*`.
- **Agent:** AgentModeContext, AgentController — screen capture, agent-zero/action.
- **Code:** CodeSandboxSidebar, CodeSandbox.
- **Other:** Classroom, CoursesPage, SchedulePage, MyVideosPage, SettingsPage, Certificate; VRM/Live2D avatar components.

### API base

Frontend uses relative `/api`. Vite proxy in `frontend/vite.config.ts` forwards `/api` and `/stream/video` to `http://127.0.0.1:5005`.

---

## 3. Rate limiting scheme (current)

**Implementation:** Only in `backend/new_backend/routes/voice.py`. In-memory, per `user_id` (from `get_user_id()`), 1-hour window; decorator `@rate_limit(max_calls, time_window_sec)`.

### Endpoints and limits (per user per hour)

| Endpoint | Limit |
|----------|--------|
| `POST /api/voice/chat` | 30 |
| `POST /api/chat` (alias) | 30 (same handler) |
| `POST /api/voice/search` | 30 |
| `GET /api/voice/personality` | 60 |
| `POST /api/voice/session` | 20 |
| `GET /api/voice/session/<id>/messages` | 120 |
| `DELETE /api/voice/session/<id>` | 60 |
| `POST /api/voice/message` | 50 |

### Not rate-limited

The following are **not** rate-limited today: `POST /api/generate`, `POST /api/video/render`, `GET /api/video/progress/<id>`, all agent routes, TTS, ASR, conversations, session, classrooms, image, canvas, practice_exam, avatar, mcp, debug.

**Recommendations:** Consider applying limits by subscription plan and adding rate limits for `/api/generate` and `/api/video/render` (e.g. per user or per API key) when billing or abuse controls are implemented.

---

## 4. Cost structure

### LLM (OpenRouter)

| Model | Input (per 1M tokens) | Output (per 1M tokens) |
|-------|------------------------|------------------------|
| Xiaomi (e.g. mimo-v2-flash) | $0.09 | $0.29 |
| Grok 4.1 Fast | $0.20 | $0.50 |

### Video generation

- **Internal cost:** $0.0067 per video generation.
- **Developer API price (intended):** $0.10–$0.30 per video (see API earnings below).

---

## 5. API earnings (developer video API)

- **Product:** Developer-facing API for video generation.
- **Pricing:** $0.10–$0.30 per video (tier or usage-based to be defined).
- **Margin (illustrative):** Cost ~$0.0067 per video; at $0.10–$0.30 per video, gross margin before other costs is approximately 15–45x per video.
- **Implementation status:** No developer API, API keys, or usage billing exist in the repo. This section describes the **intended** model only; implementing a public API and billing would be separate work.

---

## 6. Subscription plans

| Plan | Price | Notes |
|------|--------|------|
| Free | $0 | Free tier. |
| Starter | $14.99/month | As specified. |
| Enterprise | $99/month | As specified. |

**Implementation status:** No Stripe, no subscription tables, and no tier checks exist in backend or frontend (only a “Free Plan” label appears in the UI). The three plans above are the product’s intended subscription offering; enforcing limits or features by plan would be future work.

---

## 7. Platform economics: mathematical model

Unified view of revenue, cost, and margin using the application's real parameters.

**Monthly recurring revenue (MRR) from subscriptions:**

$$
\mathcal{R}_{\text{MRR}} = 0 \cdot n_F + 14.99\, n_S + 99\, n_E
$$

where \( n_F \), \( n_S \), \( n_E \) denote the number of users on Free, Starter, and Enterprise plans respectively (all non-negative integers).

**Video API revenue and unit margin:**

$$
\mathcal{R}_v = n_v \cdot p_v, \qquad p_v \in [0.10,\, 0.30] \text{ (USD per video)}, \qquad \mathcal{C}_v = n_v \times 0.0067
$$

$$
\text{Margin ratio (video)} = \frac{\mathcal{R}_v - \mathcal{C}_v}{\mathcal{C}_v} = \frac{p_v}{0.0067} - 1 \approx 14.9\, p_v - 1 \in [0.49,\, 3.47]
$$

So at $0.10 per video the margin ratio is ~0.49 (49% margin); at $0.30 it is ~3.47 (≈347% margin over cost).

**LLM token cost per request (OpenRouter):**

$$
\mathcal{C}_{\text{LLM}} = \frac{\ell_{\text{in}}}{10^6} \cdot c_{\text{in}} + \frac{\ell_{\text{out}}}{10^6} \cdot c_{\text{out}}
$$

with \( \ell_{\text{in}}, \ell_{\text{out}} \) = input and output token counts, and price per million tokens:

| Model | \( c_{\text{in}} \) (USD/M) | \( c_{\text{out}} \) (USD/M) |
|-------|-----------------------------|------------------------------|
| Xiaomi (mimo-v2-flash) | 0.09 | 0.29 |
| Grok 4.1 Fast | 0.20 | 0.50 |

**Expected cost per "rich" session** (one that may include chat, video, and agent):

$$
\mathbb{E}[\mathcal{C}_{\text{session}}] = \mathbb{E}[\mathcal{C}_{\text{LLM}}] + \mathbb{E}[N_{\text{video}}] \cdot 0.0067 + \mathbb{E}[\mathcal{C}_{\text{TTS/ASR}}]
$$

where \( N_{\text{video}} \) is the number of videos generated in the session and the last term captures optional voice pipeline costs.

**Content-generation modes (weighted output value):**

The platform serves multiple output types from a single `/api/generate` pipeline. A simple aggregate of delivered content units:

$$
V_{\text{content}} = \sum_{m \in \mathcal{M}} w_m \cdot u_m, \qquad \mathcal{M} = \{ \text{chat},\, \text{video},\, \text{flashcard},\, \text{exam},\, \text{graph},\, \text{code},\, \text{agent} \}
$$

where \( u_m \) is usage in mode \( m \) and \( w_m \) are non-negative weights reflecting relative value or revenue potential per mode.

---

## 8. High-level flow

```mermaid
flowchart LR
  subgraph frontend [Frontend]
    UI[React SPA]
    Store[Zustand stores]
  end
  subgraph api [Backend API]
    Gen["/api/generate"]
    Voice["/api/voice/*"]
    Video["/api/video/*"]
    Agent["/api/agent/*"]
  end
  subgraph external [External]
    OpenRouter[OpenRouter]
    Supabase[Supabase]
  end
  UI --> Store
  Store --> Gen
  Store --> Voice
  Store --> Video
  Store --> Agent
  Gen --> OpenRouter
  Gen --> Supabase
  Voice --> OpenRouter
```
