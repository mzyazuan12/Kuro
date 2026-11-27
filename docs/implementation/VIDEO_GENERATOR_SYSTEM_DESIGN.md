# Video Generator System Design Map

## 🏗️ Architecture Overview

The video generation system is a multi-stage pipeline that transforms educational prompts into synchronized video + audio content using Manim (Mathematical Animation Engine) and various LLM services.

```mermaid
graph TB 
    A[Client Request] --> B[Flask API /generate]
    B --> C{Mode Detection}
    C -->|video_mode| D[Video Generation Pipeline]
    C -->|flashcard_mode| E[Flashcard Generator]
    C -->|web_search_mode| F[Web Search Service]
    C -->|practice_exam_mode| G[Exam Generator]
    C -->|think_mode| H[Think Mode]
    C -->|default| I[Chat Mode]
    
    D --> J[Scene Generation]
    J --> K[Scene Processing]
    K --> L[Video Rendering]
    K --> M[Audio Generation]
    L --> N[Media Muxing]
    M --> N
    N --> O[Final Video]
```

---

## 📋 Component Breakdown

### 1. **Entry Point: Flask API Route** (`/generate`)

**Location**: `backend/new_backend/routes/generate.py`

**Key Functions**:
- `generate()` - Main endpoint handler (line 705)
- Mode detection based on request flags
- Session management and persistence
- Response formatting

**Request Flow**:
```
POST /api/generate
{
  "prompt": "Explain derivatives",
  "video_mode": true,
  "language": "en",
  "session_id": "abc123",
  "target_duration_sec": 180
}
```

---

### 2. **Scene Generation Pipeline**

#### 2.1 LLM Scene Generator (`_llm_generate_scenes()`)

**Location**: Lines 1165-1276 in `generate.py`

**Process**:
1. **Model Selection**: 
   - Primary: `xiaomi/mimo-v2-flash` (via OPENROUTER_VIDEO_MODEL)
   - Fallback: Gemini 2.0 Flash via Google API

2. **Prompt Engineering**:
   - System prompt with Manim CE 0.19 specifications
   - JSON output format requirement
   - Style guidelines (black bg, white text, accent #FFCC00)
   - Scene structure: 6-12 scenes, ≤180s total

3. **Output Parsing** (`_try_parse_llm_json()`):
   - Strips markdown fences
   - Normalizes field names (scene_title, script, manim_code, duration)
   - Validates structure

4. **Scene Expansion**:
   - Ensures 10-15 scenes minimum
   - Caps at 15 scenes maximum
   - Generates additional scenes if needed

**Output Structure**:
```json
{
  "scenes": [
    {
      "scene_title": "Introduction to Derivatives",
      "script": "Derivatives measure instantaneous rate of change...",
      "manim_code": "from manim import *\nclass Scene1(Scene):...",
      "duration": 12,
      "side_text": "",
      "diagram_plan": []
    }
  ]
}
```

---

### 3. **Code Sanitization & Validation**

#### 3.1 Code Sanitizers (Module-level functions)

**Location**: Lines 38-599 in `generate.py`

**Key Functions**:

1. **`_normalize_color_constants()`** (38-63)
   - Replaces non-standard colors (LIGHT_BLUE → '#ADD8E6')
   - Prevents NameError from missing constants

2. **`_expand_create_on_containers()`** (66-89)
   - Rewrites `Create(VGroup(...))` → `LaggedStart(*[Create(m) for m in VGroup], ...)`
   - Fixes container animation issues

3. **`_fix_duplicate_parameters()`** (200-448)
   - Removes duplicate kwargs in function calls
   - Fixes Surface constructor parameter placement
   - Handles numpy function parameter cleanup

4. **`_fix_assignment_in_condition()`** (468-529)
   - Converts `if a = b:` → `if a == b:`
   - Prevents syntax errors

5. **`_auto_balance_brackets()`** (532-599)
   - Balances parentheses/brackets/braces
   - Ignores strings and comments

6. **`_validate_scene_code_basic()`** (602-702)
   - AST parsing validation
   - Checks for Scene/ThreeDScene class
   - Verifies construct(self) method
   - Bracket balance checking

#### 3.2 Scene-Specific Fixes

**Location**: Lines 1757-1992 in `generate.py`

1. **`_fix_card_usage()`** (1757-1782)
   - Normalizes Card imports for Manim 0.19
   - `VGroup(Card(...))` → `Group(Card(...))`
   - `Create(Card(...))` → `FadeIn(Card(...))`

2. **`_fix_group_additions()`** (1784-1806)
   - Fixes adding Group to VGroup
   - Rewrites `.add(var)` → `.add(*var.submobjects)`

3. **`_rewrite_code_widgets()`** (1491-1520)
   - `Code(...)` → `ProgramContainer(...)`
   - Avoids API version mismatches

4. **`_optimize_3d_rendering()`** (1524-1609)
   - Reduces Surface resolution to (8,8)
   - Optimizes ParametricSurface
   - Speeds up camera rotations

5. **`_ensure_correct_3d_mode()`** (1309-1322)
   - Detects 3D usage and upgrades Scene → ThreeDScene
   - Downgrades ThreeDScene → Scene if no 3D elements

---

### 4. **Video Rendering Engine**

#### 4.1 KodiscRenderer Class

**Location**: `backend/kodisc_renderer.py`

**Core Responsibilities**:
- Manim subprocess execution
- Code prelude injection (safety wrappers)
- Media processing (concatenation, muxing, padding)
- Error handling and fallbacks

**Key Methods**:

1. **`render_scene()`** (100-121)
   ```
   Input: manim_code, scene_name, language, background
   Process:
     - Creates prelude with Safe* wrappers
     - Sanitizes code
     - Writes scene file
     - Calls _render_with_manim()
   Output: path to rendered .mp4 file
   ```

2. **`_render_with_manim()`** (230-319)
   ```
   Command: manim scene_file.py SceneClass -o scene_name --media_dir /tmp/video_output -r 1280,720 --fps 30
   Error Handling:
     - LaTeX failures → SafeTex fallbacks
     - 3D errors → Cairo renderer fallback
     - Max 2 retry attempts
   ```

3. **`_make_prelude()`** (571-1600)
   - **Massive safety prelude** (1000+ lines)
   - Provides SafeText, SafeMathTex, SafeTex wrappers
   - LaTeX fallback to plain text
   - 3D scene detection and optimization
   - Layout helpers (TitleCard, TwoColumn, Callout, etc.)
   - Auto-gap timing for narration sync
   - Color coercion (prevents black-on-black)

**Prelude Features**:
- LaTeX availability detection
- Safe* function wrappers with fallbacks
- 3D optimization helpers
- Layout management (SafeWrap, _ensure_safe_zone)
- Auto-pacing via KODISC_AUTOWAIT env var
- Text-to-2D-HUD conversion in 3D scenes

---

### 5. **Audio Generation Pipeline**

#### 5.1 AudioService

**Location**: `backend/services/audio_service.py`

**Workflow** (`generate_audio_with_timing()`):

1. **Script Segmentation** (`_split_script_into_segments()`)
   - Splits by paragraphs and sentences
   - Max 200 chars per segment
   - Logical grouping

2. **Per-Segment Audio Generation** (`_generate_segment_audio()`)
   - **Providers**:
     - Deepgram Aura-2 Helena (preferred for English)
     - ElevenLabs (if available)
     - gTTS (fallback)
   - Generates individual audio files per segment

3. **Timing Extraction** (`_get_audio_duration()`)
   - Uses `ffprobe` for precise duration
   - Creates AudioSegment objects with start/end times

4. **Segment Merging** (`_merge_audio_segments()`)
   - Concatenates segments using ffmpeg
   - Maintains timing metadata

**Output**: `AudioResult` with:
- `audio_file_path`: Final merged audio
- `total_duration`: Precise duration in seconds
- `segments`: List of AudioSegment with timing
- `sample_rate`, `channels`: Audio properties

---

### 6. **Scene Processing Loop**

**Location**: Lines 2161-2534 in `generate.py`

**Per-Scene Pipeline**:

```python
for idx, scene in enumerate(structured_scenes):
    # 1. Extract and validate code
    code = scene.get("manim_code")
    code = _fix_duplicate_parameters(code)
    code = _normalize_color_constants(code)
    code = _fix_tex_strings(code)
    code = _rewrite_code_widgets(code)
    code = _fix_card_usage(code)
    code = _optimize_3d_rendering(code)
    
    # 2. Validate
    ok, errs = _validate_scene_code_basic(code)
    
    # 3. Render with retry mechanism
    for retry_attempt in range(3):
        path = renderer.render_scene(code, f"scene_{idx}", ...)
        if path:
            break
        # Retry with simplified code on failure
    
    # 4. Generate audio
    audio = audio_service.generate_audio_with_timing(script)
    
    # 5. Mux video + audio
    muxed = renderer.mux_audio(video, audio, ...)
```

**Retry Strategy**:
- Attempt 1: Original code
- Attempt 2: Simplified fallback (`_build_scene_code_simple()`)
- Attempt 3: Basic placeholder
- On failure: Create placeholder video with error text

---

### 7. **Media Assembly Pipeline**

**Location**: Lines 2637-2690 in `generate.py`

#### 7.1 Per-Scene Muxing

```python
for (scene_idx, video_path) in rendered_scenes:
    audio_path = audio_map.get(scene_idx)
    
    # Pad video if audio is longer
    if audio_duration > video_duration:
        video_path = renderer.pad_video_to_duration(video_path, audio_duration)
    
    # Mux audio + video
    muxed_path = renderer.mux_audio(video_path, audio_path, ...)
    muxed_scene_paths.append(muxed_path)
```

#### 7.2 Final Concatenation

```python
final_video = renderer.concat_videos(muxed_scene_paths, "final.mp4")
```

**Video Ordering**:
- Critical: Scenes sorted by index before concatenation
- Missing scenes: Placeholders created to maintain order
- Ensures sequential playback

---

## 🔄 Complete Data Flow

```
User Prompt
    ↓
LLM Scene Generation (OpenRouter/Gemini)
    ↓
JSON Parsing → List[Scene]
    ↓
For each Scene:
    ├─ Code Sanitization (20+ fix functions)
    ├─ Validation (AST + structure checks)
    ├─ Code Injection (prelude, polish, side text)
    └─ Render (Manim subprocess)
         ├─ Success → Video file
         └─ Failure → Retry → Placeholder
    ↓
Audio Generation (Deepgram/gTTS)
    ├─ Script segmentation
    ├─ Per-segment TTS
    ├─ Timing extraction (ffprobe)
    └─ Merge segments
    ↓
Per-Scene Muxing
    ├─ Video duration check
    ├─ Padding if needed
    └─ Audio + Video mux (ffmpeg)
    ↓
Final Concatenation
    └─ Join all scenes sequentially
    ↓
Response: {video_url, audio_url, scenes[], total_duration}
```

---

## 🛠️ Key Technologies & Dependencies

### External Services:
- **OpenRouter API**: LLM scene generation (`xiaomi/mimo-v2-flash`)
- **Gemini API**: Fallback LLM
- **Deepgram API**: High-quality TTS (Aura-2 Helena)
- **gTTS**: Fallback TTS

### Command-Line Tools:
- **Manim**: Scene rendering (`manim scene.py SceneClass`)
- **FFmpeg**: Media processing (muxing, concatenation, padding)
- **FFprobe**: Duration/metadata extraction

### Python Libraries:
- **Manim CE 0.19**: Animation engine
- **Flask**: Web framework
- **Supabase**: Session/chat persistence
- **NumPy**: Mathematical operations

---

## ⚙️ Configuration & Environment Variables

### LLM Models:
- `OPENROUTER_VIDEO_MODEL`: Primary scene generation model
- `OPENROUTER_CHAT_MODEL`: Chat/flashcard generation
- `OPENROUTER_THINK_MODEL`: Think mode model
- `GEMINI_API_KEY`: Fallback LLM

### Audio:
- `DEEPGRAM_API_KEY`: High-quality TTS
- `KODISC_TTS_ATEMPO`: Audio tempo multiplier (default: 1.25)

### Rendering:
- `KODISC_COMPACT`: Enable compact mode (0/1)
- `KODISC_COMPACT_FACTOR`: Size scaling (default: 0.8)
- `KODISC_SPEED`: Animation speed multiplier (default: 1.8)
- `KODISC_AUTOWAIT`: Auto-gap between animations (0/1)
- `KODISC_AUTOWAIT_GAP`: Gap duration in seconds (default: 0.6)
- `KODISC_3D_QUALITY`: 3D rendering quality (low/medium/high)
- `KODISC_SURFACE_RES`: Surface resolution (default: 8)
- `KODISC_CROSSFADE_MS`: Scene transition crossfade (default: 0)

### Validation:
- `STRICT_VALIDATION`: Fail on validation errors (0/1)
- `VIDEO_DEBUG`: Include diagnostics in response (0/1)

---

## 📊 Error Handling & Resilience

### Retry Mechanisms:

1. **LLM Generation**:
   - Primary model fails → Fallback model
   - JSON parse fails → Stricter prompt retry
   - Still fails → Gemini direct API

2. **Scene Rendering**:
   - Manim fails → SafeTex fallbacks → Simplified code → Placeholder
   - LaTeX errors → Safe* wrappers
   - 3D errors → Cairo renderer

3. **Audio Generation**:
   - Deepgram fails → gTTS fallback
   - All fail → Silence audio with estimated duration

4. **Scene Completion**:
   - Missing scenes → Placeholders created
   - Maintains sequential order

### Fallback Scenes:

**`_build_scene_code_simple()`** (1666-1721):
- Minimal safe Manim code
- TitleCard + bullet points
- No overlapping elements
- Guaranteed to render

---

## 🎯 Design Patterns & Principles

### 1. **Audio-First Workflow**
- Generate audio before video
- Extract precise timing
- Pad video to match audio duration
- Ensures perfect synchronization

### 2. **Defensive Programming**
- Extensive code sanitization
- Multiple validation layers
- Graceful degradation (Safe* wrappers)
- Placeholder generation for failures

### 3. **Configuration-Driven**
- Environment variables control behavior
- No hardcoded limits
- Flexible quality/performance tradeoffs

### 4. **Separation of Concerns**
- Scene generation: LLM
- Code sanitization: Regex/parsing
- Rendering: KodiscRenderer
- Audio: AudioService
- Media ops: FFmpeg commands

### 5. **Extensibility**
- Easy to add new fix functions
- Pluggable audio providers
- Configurable prelude injection

---

## 🔍 Critical Code Paths

### Most Important Functions:

1. **`generate()`** (705): Main entry point
2. **`_llm_generate_scenes()`** (1165): Scene generation
3. **`render_scene()`** (100, kodisc_renderer.py): Video rendering
4. **`_make_prelude()`** (571, kodisc_renderer.py): Safety wrappers
5. **`generate_audio_with_timing()`** (97, audio_service.py): Audio generation
6. **`mux_audio()`** (462, kodisc_renderer.py): Media synchronization

### Most Complex Logic:

1. **Code Sanitization Chain** (20+ functions)
2. **Prelude Generation** (1000+ lines of injected code)
3. **Scene Retry Logic** (3 attempts with different strategies)
4. **Media Assembly** (per-scene muxing + final concatenation)

---

## 📈 Performance Characteristics

### Typical Timings (for 10 scenes):

- **LLM Scene Generation**: 10-30s
- **Code Sanitization**: <1s per scene
- **Video Rendering**: 5-15s per scene (depends on complexity)
- **Audio Generation**: 2-5s per scene
- **Media Muxing**: 1-2s per scene
- **Final Concatenation**: 2-5s

**Total Pipeline**: ~2-5 minutes for 10 scenes

### Bottlenecks:

1. **Manim Rendering**: Single-threaded, CPU-intensive
2. **LLM API Calls**: Network latency
3. **FFmpeg Operations**: Disk I/O for large videos

### Optimization Strategies:

- Parallel scene rendering (not currently implemented)
- Audio generation in parallel (already done)
- Caching rendered scenes (via KodiscRenderer)
- Compact mode for faster rendering

---

## 🐛 Known Issues & Limitations

1. **Sequential Rendering**: Scenes render one-by-one (could be parallelized)
2. **Large Prelude**: 1000+ lines injected into every scene (performance impact)
3. **Complex Retry Logic**: Multiple fallback layers can mask root causes
4. **Code Sanitization**: Regex-based fixes can have edge cases
5. **Memory Usage**: Multiple video files in memory during concatenation

---

## 🚀 Future Improvements

1. **Parallel Scene Rendering**: Use multiprocessing/threading
2. **Scene Caching**: Cache rendered scenes by code hash
3. **Incremental Generation**: Stream scenes as they're ready
4. **Better Error Reporting**: Detailed failure diagnostics
5. **Code Generation Improvements**: Fewer sanitization fixes needed
6. **3D Optimization**: More aggressive quality reduction options

---

## 📝 Summary

The video generator is a **sophisticated multi-stage pipeline** that:

1. Uses **LLMs** to generate structured scene content
2. **Sanitizes and validates** generated code with 20+ fix functions
3. **Renders** scenes using Manim with extensive safety wrappers
4. **Generates synchronized audio** using TTS services
5. **Assembles** final video through precise media muxing

The system prioritizes **reliability over performance**, with extensive error handling, fallbacks, and defensive programming to ensure videos are always produced, even if individual components fail.

