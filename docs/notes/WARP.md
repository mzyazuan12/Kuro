# WARP.md

This file provides guidance to WARP (warp.dev) when working with code in this repository.

## Project Structure

This is a monorepo containing a Python/Flask backend and a React/Vite frontend.

- **backend/**: Core Flask application (`backend/new_backend/`) and legacy code.
  - Entry Point: `backend/app_new.py` (runs on port 5005).
  - Core Logic: `backend/new_backend/` (Blueprints for `voice`, `generate`, `session`, etc.).
  - Renderer: `backend/kodisc_renderer.py` (Manim-based video generation).
  - Storage: JSON-based local persistence in `backend/cache/`.
- **frontend/**: React application using Vite and Tailwind CSS.
  - Dev Server: Proxies `/api` requests to `http://127.0.0.1:5005`.
- **tests/**: Unit tests for backend logic (using `unittest`).

## Development Commands

### Backend
- **Start Server**:
  ```bash
  cd backend
  python app_new.py
  ```
- **Run Tests**:
  Tests are located in `tests/` and can be run individually:
  ```bash
  python tests/test_2d_rendering_optimizations.py
  # or generally
  python -m unittest discover tests
  ```
- **Dependencies**:
  Dependencies are managed via `pip`. Ensure your environment is active.

### Frontend
- **Install Dependencies**:
  ```bash
  cd frontend
  npm install
  ```
- **Start Dev Server**:
  ```bash
  cd frontend
  npm run dev
  ```
- **Build**:
  ```bash
  cd frontend
  npm run build
  ```

## Architecture Highlights

### Voice Assistant
- **Critical Context**: Refer to `VOICE_ASSISTANT_ANALYSIS.md` and `VOICE_ASSISTANT_ARCHITECTURE.md` before modifying voice features.
- **Issues**: There are known critical issues with authorization, user ID persistence, and message validation. Check `VOICE_ASSISTANT_FIXES.md` for approved solutions.

### Scene Generation (`generate.py`)
- **Logic**: `backend/new_backend/routes/generate.py` handles LLM-driven scene generation.
- **Strict Standards**: We enforce strict "Visual Architectures" (The Analyst, The Coder, etc.) and safe component usage (`SafeMathTex`, `SafeText`, `ContentColumn`).
- **Kodisc Renderer**: `backend/kodisc_renderer.py` injects a safety prelude into generated code. Ensure new components are registered there.

### Storage
- **Mechanism**: Data is persisted to JSON files in `backend/cache/`.
  - `sessions_by_user.json`
  - `messages_by_session.json`
  - `voice_sessions_by_user.json`
- **Concurrency**: File access uses a shared lock (currently shared between chat and voice, which is a known performance bottleneck).

## Rules & Best Practices

1. **Apply Full Solutions**: Never ask the user to "do this or that". Implement the full code changes yourself.
2. **Safety First**: When modifying `generate.py` or the renderer, ensure no unsanitized LaTeX or potentially unsafe Python code is executed. Use `Safe*` wrappers.
3. **Voice Priority**: If working on voice features, prioritize the Critical security fixes listed in `VOICE_ASSISTANT_SUMMARY.txt`.
4. **Environment**: Do not hardcode secrets. Use `os.getenv` for keys like `OPENROUTER_API_KEY`.
