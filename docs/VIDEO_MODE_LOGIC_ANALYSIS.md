# Video Mode Logic Analysis

## Overview

This document provides a comprehensive analysis of all files handling video mode logic in the codebase. The system supports three distinct video modes:
1. **Video Mode** (`video_mode`) - Standard multi-scene video generation
2. **Scroll Video Mode** (`scroll_video_mode`) - Vertical scroll-style lesson format
3. **Video Mode 3** (`video_mode_3`) - Code2Video integration

---

## Scroll Video Mode — Definition

**Scroll Video Mode** is an educational video generation mode that produces a **scroll layout** instead of a single linear timeline:

- **Structure**: The LLM returns a `sections` array (not `scenes`). Each section becomes a **scroll panel** with `title`, `summary`, optional `bullets`, `duration`, and optional `diagram_plan`.
- **Layout**: The backend sets `layout: "scroll"` and `scroll_panels` in the response. The frontend renders the video with a panel list (e.g. section titles/summaries) and scroll-style navigation.
- **Use case**: Best for long-form, sectioned lessons (e.g. “Introduction”, “Main concept”, “Examples”, “Summary”) where the user can jump or scroll by section rather than watching one continuous scene sequence.
- **Mutually exclusive** with standard video mode, Video Mode 3, and teacher mode; when scroll video mode is on, teacher mode is forced off for the same request.

---

## Architecture Flow

```
Frontend (React/TypeScript)
    ↓
State Management (Zustand)
    ↓
API Request (/api/generate)
    ↓
Backend Route Handler (generate.py)
    ↓
Video Generation Pipeline
    ├─ Scene Generation (LLM)
    ├─ Code Validation
    ├─ Video Rendering (Manim)
    ├─ Audio Generation (TTS)
    └─ Media Muxing
    ↓
Progress Tracking (video_progress.py)
    ↓
Frontend Polling (useVideoProgressPolling)
    ↓
Video Display (VideoPlayer)
```

---

## File-by-File Analysis

### 1. Frontend State Management

#### `frontend/src/store/chat-store.ts`
**Purpose**: Central state management for all video mode flags and operations

**Key State Variables**:
- `videoMode: boolean` - Standard video mode flag
- `scrollVideoMode: boolean` - Scroll video mode flag
- `videoMode3: boolean` - Video Mode 3 flag
- `videoRenderType: 'manim' | 'whiteboard'` - Renderer selection (currently always 'manim')
- `videoProgress: number` - Progress percentage (0-100)
- `videoProgressMessage: string` - Current status message

**Key Functions**:
- `toggleVideoMode()` (lines 405-420): Toggles video mode, disables other modes
- `toggleScrollVideoMode()` (lines 156-171): Toggles scroll video mode
- `toggleVideoMode3()` (lines 422-437): Toggles Video Mode 3
- `setExclusiveMode()` (lines 324-346): Sets exactly one mode active (used by mode picker UI)
- `setVideoProgress()` (line 472): Updates progress and message
- `finalizeVideoFromProgress()` (lines 474-591): Pulls final result from progress endpoint and attaches to message

**Mode Exclusivity Logic**:
- All video modes are mutually exclusive
- Toggling any video mode disables: flashcard, practice exam, web search, MCP, and other video modes
- State is persisted to localStorage

**Request Payload Construction** (lines 832-854):
```typescript
{
  video_mode: get().videoMode,
  scroll_video_mode: get().scrollVideoMode,
  video_mode_3: get().videoMode3,
  // ... other flags
}
```

---

### 2. Frontend Components

#### `frontend/src/components/ChatInput.tsx`
**Purpose**: Input component that displays active video modes and sends requests

**Key Features**:
- Displays active mode chips (lines 119-134)
- Mode toggle buttons in "Focus" dropdown (lines 186-218)
- Sends video mode flags in request payload (via `addMessage`)

**Video Mode Tools** (lines 99-109):
- `video` - Standard video mode
- `scroll-video` - Scroll video mode  
- `video3` - Video Mode 3

#### `frontend/src/components/ChatGPTLayout.tsx`
**Purpose**: Main layout component with mode selection UI

**Key Features**:
- Welcome screen mode picker (lines 283-303)
- Mode button handlers (lines 105-115)
- Integrates with `setExclusiveMode` for clean mode switching

#### `frontend/src/components/VideoPlayer.tsx`
**Purpose**: Displays generated videos

**Key Props**:
- `src: string` - Video URL
- `title: string` - Video title
- `manimCode?: string` - Source code (optional)
- `layout?: 'standard' | 'scroll'` - Layout type
- `scrollPanels?: ScrollPanel[]` - Scroll mode panels

**Features**:
- Handles both standard and scroll layouts
- Displays manim code viewer
- Video controls and playback

---

### 3. Frontend Hooks

#### `frontend/src/hooks/useVideoProgressPolling.ts`
**Purpose**: Polls video progress endpoint during generation

**Key Logic**:
- Polls `/api/video/progress/<sessionId>` every 900ms (default)
- Only polls when: `sessionId && (videoMode || scrollVideoMode) && isLoading`
- Computes progress percentage from scene statuses (lines 54-107)
- Updates store via `setVideoProgress()`

**Progress Calculation** (lines 40-52):
```typescript
STATUS_WEIGHTS = {
  pending: 0.05,
  script: 0.25,
  code: 0.3,
  rendering: 0.35,
  rendered: 0.65,
  muxing: 0.85,
  complete: 1.0,
  error: 0.35
}
```

**Scene Progress Formula**:
- Each scene contributes `100 / totalScenes` percent
- Scene contribution = `weightPerScene * statusWeight`
- Total progress = sum of all scene contributions (capped at 98% until complete)

---

### 4. Backend Route Handlers

#### `backend/new_backend/routes/generate.py`
**Purpose**: Main API endpoint for all generation modes including video

**Mode Detection** (lines 1031-1033):
```python
video_mode = bool(data.get("video_mode"))
scroll_video_mode = bool(data.get("scroll_video_mode"))
video_mode_3 = bool(data.get("video_mode_3"))
```

**Video Mode 3 Handler** (lines 1379-1542):
- Separate pipeline from main video modes
- Uses `generate_video_mode_3()` service
- Supports async execution (default)
- Progress tracking via `video_progress` module
- Returns video URL: `/api/video/file/{filename}`

**Main Video Mode Handler** (lines 1544-1600):
- Handles both `video_mode` and `scroll_video_mode`
- Async execution by default (configurable via `KODISC_ASYNC_VIDEO` env var)
- Queues background job if async enabled
- Returns immediately with `status: "processing"`

**Scene Generation** (lines 1713+):
- `_llm_generate_scenes()`: Generates scenes using LLM
- Different prompts for scroll vs standard mode
- Scroll mode: Returns `{"sections": [...]}` with bullets, code snippets
- Standard mode: Returns `{"scenes": [...]}` with manim_code, script, duration
- Model selection: `OPENROUTER_VIDEO_MODEL` → `OPENROUTER_CHAT_MODEL` → `DEFAULT_VIDEO_MODEL`

**Scene Processing Flow**:
1. Parse LLM JSON response (`_try_parse_llm_json`)
2. Validate and fix scene code
3. Render scenes via `/api/video/render`
4. Generate audio (TTS) for each scene
5. Mux video + audio
6. Update progress at each stage

**Scroll Mode Differences**:
- Uses `sections` instead of `scenes`
- Each section has: `title`, `script`, `bullets`, `code_snippet`, `duration`
- Final output includes `layout: "scroll"` and `scroll_panels` array
- Different UI rendering (scroll panels vs standard video player)

---

### 5. Backend Services

#### `backend/new_backend/services/video_mode_3_service.py`
**Purpose**: Video Mode 3 (Code2Video) generation service

**Key Function**: `generate_video_mode_3()` (lines 111-177)

**Process**:
1. Sets up Code2Video environment (symlinks assets/json_files)
2. Creates OpenRouter API callable wrapper
3. Initializes `TeachingVideoAgent` with prompt
4. Calls `agent.GENERATE_VIDEO()` to generate video
5. Copies output to `/tmp/video_output/`
6. Returns `VideoMode3Result` with output path and title

**Configuration**:
- Model: `OPENROUTER_VIDEO_MODEL` → `OPENROUTER_CHAT_MODEL` → `"xiaomi/mimo-v2-flash"`
- Temperature: 0.25
- Serial rendering: `CODE2VIDEO_SERIAL=1`
- No feedback/assets by default (for speed)

**Output**:
- Video file: `/tmp/video_output/vm3_{uuid}.mp4`
- Served via: `/api/video/file/{filename}`

---

### 6. Backend Progress Tracking

#### `backend/new_backend/routes/video_progress.py`
**Purpose**: In-memory progress store for async video jobs

**Data Structure** (lines 27-42):
```python
{
  "header": str,           # Status message
  "active_scene": int,     # Currently processing scene index
  "is_complete": bool,     # Job completion flag
  "scenes": {              # Scene status map
    index: {
      "scene_index": int,
      "scene_title": str,
      "status": str,       # pending|rendering|rendered|muxing|complete|error
      "script": str,       # Optional
      "code": str,         # Optional
      "error": str         # Optional error message
    }
  },
  "planned": [            # Planned scenes metadata
    {"index": int, "title": str, "duration": int}
  ],
  "result": dict,          # Final result payload
  "error": str,            # Fatal error message
  "updated": float         # Timestamp
}
```

**Key Functions**:
- `progress_reset()`: Initialize new session
- `progress_set_plan()`: Set planned scenes
- `progress_start_scene()`: Mark scene as rendering
- `progress_set_script()`: Attach script to scene
- `progress_set_code()`: Attach code to scene
- `progress_mark_scene_rendered()`: Scene render complete
- `progress_mark_scene_complete()`: Scene fully complete
- `progress_mark_scene_error()`: Scene error
- `progress_mark_complete()`: Job complete
- `progress_set_result()`: Attach final result
- `progress_set_error()`: Set fatal error

**API Endpoint**: `GET /api/video/progress/<session_id>`
- Returns serialized progress state
- Used by frontend polling hook

**Thread Safety**: Uses `threading.RLock()` for concurrent access

---

### 7. Backend Video Rendering

#### `backend/new_backend/routes/video_render.py`
**Purpose**: Renders individual scenes to video files

**API Endpoint**: `POST /api/video/render`

**Input**:
```json
{
  "scenes": [
    {
      "title": str,
      "script": str,
      "manim_code": str
    }
  ],
  "add_random_model": bool,  # Optional: inject 3D model
  "model_tags": [str]        # Optional: filter models
}
```

**Process**:
1. Validates scene structure
2. Strips code fences and validates Python syntax
3. Checks for Scene/ThreeDScene class and construct() method
4. Optionally injects Objaverse 3D wireframe models
5. Renders each scene via `KodiscRenderer.render_scene()`
6. Returns list of rendered video paths

**Validation** (lines 64-80):
- Syntax check via `ast.parse()`
- Requires Scene/ThreeDScene class
- Requires `construct(self)` method
- Falls back to safe template on error

**3D Model Injection** (lines 121-161):
- Fetches random model from Objaverse
- Converts to wireframe edges
- Injects helper function and usage into scene code

**Output**: `{"rendered": ["/path/to/scene1.mp4", ...]}`

**File Serving**: `GET /api/video/file/<filename>`
- Serves from `/tmp/video_output/`
- No-cache headers to prevent stale videos
- ETag and Last-Modified headers for caching

---

## Data Flow Examples

### Example 1: Standard Video Mode

1. **User Action**: Toggle "Video" mode in ChatInput
2. **State Update**: `toggleVideoMode()` sets `videoMode: true`
3. **User Input**: "Explain derivatives"
4. **Request**: `POST /api/generate` with `video_mode: true`
5. **Backend**:
   - Detects `video_mode = True`
   - Generates scenes via LLM (6-12 scenes, ≤180s total)
   - Renders each scene via `/api/video/render`
   - Generates TTS audio
   - Muxes video + audio
   - Updates progress at each stage
6. **Frontend**: Polls `/api/video/progress/<sessionId>` every 900ms
7. **Completion**: `finalizeVideoFromProgress()` attaches video URL to message
8. **Display**: `VideoPlayer` component shows video

### Example 2: Scroll Video Mode

1. **User Action**: Toggle "Scroll Video" mode
2. **State Update**: `toggleScrollVideoMode()` sets `scrollVideoMode: true`
3. **User Input**: "Introduction to calculus"
4. **Request**: `POST /api/generate` with `scroll_video_mode: true`
5. **Backend**:
   - Uses scroll-specific LLM prompt
   - Generates `sections` instead of `scenes`
   - Each section has: title, script, bullets, code_snippet
   - Renders as scroll layout
6. **Response**: Includes `layout: "scroll"` and `scroll_panels` array
7. **Display**: `VideoPlayer` with `layout="scroll"` shows scroll panels

### Example 3: Video Mode 3 (Async)

1. **User Action**: Toggle "Video Mode 3"
2. **State Update**: `toggleVideoMode3()` sets `videoMode3: true`
3. **User Input**: "Quantum mechanics basics"
4. **Request**: `POST /api/generate` with `video_mode_3: true`
5. **Backend**:
   - Queues async job immediately
   - Returns `status: "processing"` response
   - Background thread runs `generate_video_mode_3()`
   - Updates progress via `video_progress` module
6. **Frontend**: Polls progress, shows loading animation
7. **Completion**: Progress endpoint returns final result
8. **Display**: Video appears when ready

---

## Key Design Patterns

### 1. Mode Exclusivity
- All video modes are mutually exclusive
- Toggling one disables others
- Implemented in state management layer

### 2. Async Execution
- Video generation runs in background threads
- Prevents API blocking
- Progress tracked via in-memory store
- Frontend polls for updates

### 3. Progress Tracking
- Scene-level granularity
- Status-based progress calculation
- Real-time updates via polling
- Error handling at scene and job level

### 4. Fallback Handling
- Invalid code → safe template scene
- LLM parse errors → fallback scenes
- Missing dependencies → graceful degradation

### 5. State Persistence
- Video mode flags persisted to localStorage
- Survives page refresh
- Restored on app initialization

---

## Configuration

### Environment Variables

**Model Selection**:
- `OPENROUTER_VIDEO_MODEL`: Primary model for video generation
- `OPENROUTER_CHAT_MODEL`: Fallback model
- Default: `"xiaomi/mimo-v2-flash"`

**Async Execution**:
- `KODISC_ASYNC_VIDEO`: Enable/disable async (default: "1")

**Code2Video**:
- `CODE2VIDEO_SERIAL`: Force serial rendering (default: "1")
- `OPENROUTER_CONNECT_TIMEOUT_SEC`: Connection timeout (default: 5)
- `OPENROUTER_READ_TIMEOUT_SEC`: Read timeout (default: 180)

**Validation**:
- `STRICT_VALIDATION`: Skip invalid scenes instead of fixing (default: off)

---

## Error Handling

### Frontend
- Network errors → Error message in chat
- Progress polling errors → Silent retry
- Video load errors → Error state in VideoPlayer

### Backend
- LLM failures → Fallback scenes
- Render failures → Error status in progress
- Validation errors → Safe template injection
- Fatal errors → Marked in progress store

---

## Performance Considerations

1. **Async Execution**: Prevents long-running renders from blocking API
2. **Progress Polling**: 900ms interval balances responsiveness vs server load
3. **Scene Batching**: Multiple scenes rendered sequentially
4. **Code Validation**: Early validation prevents render failures
5. **Caching**: Video files served with no-cache to prevent stale content

---

## Future Improvements

1. **WebSocket Progress**: Replace polling with WebSocket for real-time updates
2. **Scene Parallelization**: Render multiple scenes concurrently
3. **Progressive Loading**: Stream video chunks as they render
4. **Caching Strategy**: Cache rendered scenes for reuse
5. **Error Recovery**: Retry failed scenes automatically
6. **Progress Persistence**: Store progress in database for recovery

---

## Related Files

- `backend/kodisc_renderer.py`: Manim scene renderer
- `backend/new_backend/services/lang_tts.py`: TTS audio generation
- `frontend/src/components/VideoLoadingAnimation.tsx`: Loading UI
- `frontend/src/components/MessageBubble.tsx`: Message display with video support
- `docs/implementation/VIDEO_GENERATOR_SYSTEM_DESIGN.md`: System design docs

---

## Summary

The video mode system is a sophisticated multi-stage pipeline that:
- Supports three distinct video generation modes
- Handles async execution with progress tracking
- Provides real-time feedback to users
- Gracefully handles errors and fallbacks
- Maintains clean separation between frontend state and backend processing

All video modes share the same infrastructure (rendering, progress tracking, file serving) but differ in their scene generation logic and output format.

