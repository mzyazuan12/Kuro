# Backend Video Mode — Code Walkthrough

This doc explains how **video mode** works in your backend, with **file and line references** so you can jump to the exact code.

---

## 1. Entry point and mode flags

**Where:** `backend/new_backend/routes/generate.py`

- **Route:** `POST /api/generate`  
  - Blueprint: `generate_bp` registered at `/api` in `app.py` (see `backend/new_backend/app.py` ~59, 85).  
  - Handler: `generate()` at **line 2251** (`@generate_bp.post("/generate")`).

- **Mode flags** are read from the JSON body around **2291–2306**:

```text
2291  video_mode = bool(data.get("video_mode"))
2292  scroll_video_mode = bool(data.get("scroll_video_mode"))
2293  video_mode_3 = bool(data.get("video_mode_3"))
2294  teacher_mode = bool(data.get("teacher_mode"))
```

So the frontend sends e.g. `{ "prompt": "...", "video_mode": true }` to trigger standard video; `scroll_video_mode` for scroll-style; `video_mode_3` for Code2Video.

---

## 2. Three video variants (branching)

All video logic lives inside the same `generate()` function. The order of checks is:

1. **Video Mode 3** (Code2Video) — **3982–4151**
2. **Standard / scroll / teacher** — **4152** onward

### 2.1 Video Mode 3 (Code2Video)

- **Condition:** `if video_mode_3:` at **3984**.
- **Async:** If `async_video` is enabled and `session_id` is set, the handler:
  - Calls `progress_reset(session_id, "Queued Video Mode 3 render...")` (**3999**),
  - Builds `job_payload` with `video_mode_3=True`, `_internal_video_job=True`, `async_video=False` (**4005–4011**),
  - Starts a background thread that POSTs to `/api/generate` again with that payload (**4029–4030**),
  - Returns immediately with `status: "processing"` and `generation_path: "video_mode_3_async_queued"` (**4032–4040**).
- **Sync path:** **4044–4144** imports progress helpers, sets a 5-step plan (Outline, Storyboard, Generate code, Render sections, Merge video), then calls:
  - **4096:** `generate_video_mode_3(prompt=..., language=..., depth_level=...)` from `video_mode_3_service`.
- **Result:** Response includes `type: "video"`, `video_url` (e.g. `/api/video/file/<name>.mp4`), `title`, `model_used` (**4104–4114**). On success, an assistant message is persisted to Supabase (**4124–4135**).

### 2.2 Standard video / scroll / teacher

- **Condition:** `if video_mode or scroll_video_mode or teacher_mode:` at **4152**.
- **4153–4164:** Teacher mode forces `scroll_video_mode = False`; then async is decided (`KODISC_ASYNC_VIDEO` or `data["async_video"]`). Teacher mode forces sync (`async_enabled = False`).
- **4169–4216:** Async path: `progress_reset(..., "Queued video render...")`, same pattern as VM3 — background thread re-POSTs to `/api/generate` with `_internal_video_job=True`, returns `status: "processing"`, `generation_path: "async_queued"`.
- **4218 onward:** Sync path: language detection, `scroll_mode = scroll_video_mode and not teacher_mode` (**4221**), then the rest of the pipeline (LLM scenes → render → TTS → mux).

---

## 3. Video progress (polling)

**Where:** `backend/new_backend/routes/video_progress.py`

- **Endpoint:** `GET /api/progress/<session_id>` — **329–336** (`get_progress`).  
  (Blueprint is registered in `app.py`; typical full path is `/api/progress/<session_id>`.)

- **Storage:** In-memory dict `_store` keyed by `session_id`, plus disk cache at `cache/video_progress_by_session.json` (**23–27**, **42–59**, **62–89**). Load on import (**93**), save with debouncing (**62–89**).

- **Shape of a session:** **96–113** (`_ensure_session`): `header`, `active_scene`, `is_complete`, `scenes` (per-scene status), `planned`, `result`, `error`, `job_type`, `updated`.

- **Functions used by `generate.py`:**
  - **144–157:** `progress_reset(session_id, header, job_type)` — reset state for a new run.
  - **159–168:** `progress_set_result(session_id, result)` — set final payload (e.g. `{ type: "video", video_url: "..." }`).
  - **171–179:** `progress_set_error(session_id, error)`.
  - **203–215:** `progress_set_plan(session_id, planned)` — set list of `{ index, title, duration }`.
  - **218–232:** `progress_start_scene(session_id, scene_index, scene_title)` — mark scene as `"rendering"`.
  - **234–246:** `progress_set_script` / **249–261:** `progress_set_code` — attach script/code to a scene.
  - **264–275:** `progress_set_muxing` — mark scene as `"muxing"`.
  - **278–287:** `progress_mark_scene_rendered`; **290–301:** `progress_mark_scene_complete`; **304–314:** `progress_mark_scene_error`.
  - **317–323:** `progress_mark_complete(session_id)` — set `is_complete=True`, `header="Video ready"`.

So the frontend polls `GET /api/progress/<session_id>` to show “Queued…”, “Rendering scene N”, “Muxing”, and finally `result.video_url` when `is_complete` is true.

---

## 4. Video Mode 3 service (Code2Video)

**Where:** `backend/new_backend/services/video_mode_3_service.py`

- **Result type:** **14–20** — `VideoMode3Result`: `output_path`, `title`, `model_used`, `generation_path="video_mode_3/code2video"`.

- **Main function:** `generate_video_mode_3(prompt, language, depth_level)` — **111–176**.
  - **118–123:** Repo root = `backend/../video-mode-3`, temp root `/tmp/code2video_vm3`; **122–123** ensure symlinks for `assets` and `json_files` via `_ensure_code2video_symlinks`.
  - **125–129:** Adds Code2Video `src` to `sys.path` and imports `TeachingVideoAgent`, `RunConfig`.
  - **134–149:** Model from `OPENROUTER_VIDEO_MODEL` or `OPENROUTER_CHAT_MODEL` or `"xiaomi/mimo-v2-flash"`; builds an OpenRouter API callable (**46–107** `make_openrouter_api_callable`) and `RunConfig(use_feedback=False, use_assets=False, api=..., feedback_rounds=0)`.
  - **154–156:** Creates `TeachingVideoAgent` and calls `agent.GENERATE_VIDEO()`; **158–164** validate output file exists.
  - **165–170:** Copies the generated file to `/tmp/video_output` with a name like `vm3_<uuid>.mp4` and returns `VideoMode3Result`.

So Video Mode 3 is a separate pipeline (outline → storyboard → code → render → merge) inside the Code2Video repo; your backend only invokes it and then copies the result into `/tmp/video_output` for serving.

---

## 5. Main video pipeline (standard / scroll / teacher)

Still inside `generate()` in `generate.py`, after the async/sync and language logic.

### 5.1 Parsing LLM output (scenes/sections)

- **4238–4276:** `_try_parse_llm_json(txt)` — strips markdown code fences, parses JSON, normalizes to a list of scenes with `scene_title`, `script`, `manim_code`, `duration`, etc. Accepts keys `sections` (scroll) or `scenes` (video).

- **4278–4333:** `_create_simple_fallback_scene(title, script, duration)` — builds a safe Manim scene (e.g. `SafeScene` with `TitleBlock`, `SafeText`, `ContentColumn`) when the LLM fails or needs a fallback.

### 5.2 Teacher-mode helpers

- **4335–4383:** `_teacher_is_restart_request`, `_teacher_is_continue_request`, `_teacher_extract_scene_hint` — interpret user text for “restart”, “continue”, or “scene N”.
- **4580–4591:** `_teacher_next_prompt` — next-instruction text for the teacher UI.
- **4593–4600:** `_get_level_specific_prompts` — deprecated; returns empty (depth levels removed).

### 5.3 LLM scene generation

- **4602:** `_llm_generate_scenes()` — returns `(scenes_out, error, model_used)`.
  - **4606–4617:** Model selection: `OPENROUTER_VIDEO_MODEL` or voice/chat model, or `DEFAULT_VIDEO_MODEL` (**192** in same file: `xiaomi/mimo-v2-flash`).
  - **4621–4663:** If **scroll_mode**: system prompt for scroll-style lesson with `sections` and rich Manim rules (e.g. `TitleBlock`, `SafeText`, `AdaptiveLayout`, no overlap).
  - **4664–4829+:** Else (standard video): long system prompt for 12–18 scenes, 3Blue1Brown-style, with strict layout/LaTeX/vendor-component rules; output JSON `{"scenes": [...]}`.
- **4984+:** Actual call to the LLM with `user_video` and `system_video`; response is parsed with `_try_parse_llm_json`. Scroll mode may preprocess sections (**5045–5065**); then scene code is wrapped in a full Manim class (**5065–5214**), including `panel_center` and imports for kodisc components.

### 5.4 Render + TTS + mux

- **5929–5931:** Import `KodiscRenderer` from `backend.kodisc_renderer`, create `renderer = KodiscRenderer(output_dir="/tmp/video_output")`.

- **5933–5960:** `_safe_silence(duration)` — generate silence WAV for TTS gaps (renderer or raw `wave`).

- **5966–6082+:** Script sanitization (`_sanitize_script_text`, `_sanitize_for_tts`) for narration and LaTeX→spoken conversion.

- **7126:** Log “Starting render pipeline” with `total_scenes`.

- **7918–7962:** Per-scene render loop (simplified):
  - **7922:** `path = renderer.render_scene(code, f"scene_{idx}", language=lang, background=bg_cfg)`.
  - Progress: `progress_start_scene`, `progress_set_script`, `progress_set_code`, `progress_set_muxing`, `progress_mark_scene_rendered` / `progress_mark_scene_complete` / `progress_mark_scene_error` (used at various points in the real loop).
  - **7941–7960:** If a scene fails, it’s skipped (no placeholder); `rendered_info` only includes successful scenes.

- **8033:** Build ordered list of rendered scene paths; **8084:** `renderer.mux_audio(vid, aud, ...)` per scene; **8105:** `renderer.concat_videos(muxed_scene_paths, f"final_<uuid>.mp4")` → final video.

- **8112+:** Final response includes `video_url` (served from `/tmp/video_output`), and `progress_set_result` + `progress_mark_complete` so the progress endpoint returns the same result.

So the pipeline is: **LLM (scenes JSON) → KodiscRenderer.render_scene (Manim) → TTS for each script → mux_audio → concat_videos → one MP4**.

---

## 6. Quick reference: important lines

| What | File | Line(s) |
|------|------|--------|
| POST /api/generate handler | `routes/generate.py` | 2251 |
| video_mode / scroll_video_mode / video_mode_3 flags | `routes/generate.py` | 2291–2294 |
| Video Mode 3 branch | `routes/generate.py` | 3982–4151 |
| Standard/scroll/teacher branch | `routes/generate.py` | 4152+ |
| Async video job (VM3) | `routes/generate.py` | 3987–4040 |
| Async video job (standard) | `routes/generate.py` | 4169–4216 |
| progress_reset / set_plan / start_scene / mark_complete | `routes/video_progress.py` | 144–323 |
| GET /api/progress/<session_id> | `routes/video_progress.py` | 329–336 |
| generate_video_mode_3() | `services/video_mode_3_service.py` | 111–176 |
| OpenRouter adapter for Code2Video | `services/video_mode_3_service.py` | 46–107 |
| Parse LLM JSON (scenes/sections) | `routes/generate.py` | 4238–4276 |
| Fallback scene (SafeScene) | `routes/generate.py` | 4278–4333 |
| Scroll vs video system prompts | `routes/generate.py` | 4621–4663, 4664–4829+ |
| KodiscRenderer + render_scene | `routes/generate.py` | 5929–5931, 7922 |
| TTS sanitization | `routes/generate.py` | 5984–6082+ |
| mux_audio + concat_videos | `routes/generate.py` | 8084, 8105 |
| DEFAULT_VIDEO_MODEL | `routes/generate.py` | 192 |

---

## 7. Data flow summary

1. **Frontend** sends `POST /api/generate` with `prompt`, `video_mode` (and/or `scroll_video_mode`, `video_mode_3`), `session_id`.
2. **generate.py** branches on `video_mode_3` vs `video_mode|scroll_video_mode|teacher_mode`; optionally queues a background job and returns `{ status: "processing", session_id }`.
3. **Frontend** polls `GET /api/progress/<session_id>`; **video_progress.py** returns `header`, `scenes`, `planned`, `is_complete`, `result`, `error`.
4. **Video Mode 3:** `video_mode_3_service.generate_video_mode_3()` runs Code2Video, writes MP4 to `/tmp/video_output`; generate.py sets `progress_set_result` / `progress_mark_complete` with `video_url`.
5. **Standard/scroll:** `_llm_generate_scenes()` → `_try_parse_llm_json` → structured scenes; **KodiscRenderer** renders each scene, TTS is generated and muxed, then concatenated; same progress and result pattern.
6. **Video file URL** is something like `/api/video/file/<filename>.mp4`; the actual file lives under `/tmp/video_output` (served by whatever route mounts that directory).

If you want to go deeper next, we can walk through `backend.kodisc_renderer` (KodiscRenderer) or the exact teacher-mode scene loop and checkpoint injection.
