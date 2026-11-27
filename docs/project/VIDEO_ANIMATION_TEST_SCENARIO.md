# Video Animation Test Scenario & Flow

## End-to-End Flow Example

### User Action
```
User clicks "Generate Video" button with prompt:
"Explain the concept of derivatives in calculus"
```

### Backend Processing

#### Phase 1: LLM Scene Generation (Backend → Frontend)
```
LLM generates JSON with scenes:
{
  "scenes": [
    {
      "scene_title": "Introduction to Derivatives",
      "script": "The derivative is a fundamental concept in calculus...",
      "manim_code": "class DerivativeScene(Scene): ..."
    },
    ...
  ]
}
```

#### Phase 2: Scene Rendering (Backend → Frontend via Chat Messages)
```
1. Start Scene 1 Rendering:
   Message: "Rendering scene 1: Introduction to Derivatives"
   Type: system
   Metadata: {type: "progress", stage: "rendering", scene_index: 1}

2. Scene 1 Script Display:
   Message: "Scene 1 script: The derivative is a fundamental..."
   Type: system
   Metadata: {type: "progress", stage: "script", scene_index: 1}

3. Start Scene 2 Rendering:
   Message: "Rendering scene 2: Derivative Rules"
   Type: system
   Metadata: {type: "progress", stage: "rendering", scene_index: 2}

4. Scene 2 Script Display:
   Message: "Scene 2 script: There are several rules for..."
   Type: system
   Metadata: {type: "progress", stage: "script", scene_index: 2}

... (repeat for scenes 3-10)
```

#### Phase 3: Audio Generation (Parallel)
```
gTTS generates audio for each scene:
/tmp/audio_output/narration_scene_1_xyz123.mp3
/tmp/audio_output/narration_scene_2_xyz456.mp3
... etc
```

#### Phase 4: Audio-Video Muxing (Backend → Frontend)
```
1. Mux Scene 1:
   Message: "Muxing scene 1"
   Type: system
   Metadata: {type: "progress", stage: "muxing", scene_index: 1}
   
2. Mux Scene 2:
   Message: "Muxing scene 2"
   Type: system
   Metadata: {type: "progress", stage: "muxing", scene_index: 2}

... (repeat for all scenes)
```

#### Phase 5: Concatenation & Final Message
```
All muxed videos concatenated:
/tmp/video_output/final_abc123def456.mp4

Final Message:
Message: "Displaying results"
Type: system
Metadata: {type: "progress", stage: "complete"}

Final Response:
{
  "type": "video",
  "title": "Video: Explain the concept of derivatives...",
  "scenes": [...],
  "total_duration": 120,
  "video_url": "/api/video/file/final_abc123def456.mp4",
  ...
}
```

### Frontend Polling & Display

#### LoadingBubble Polling Loop (every 500ms)
```javascript
// Poll cycle 1 (T=500ms)
messages = [
  {role: "system", content: "Rendering scene 1: Introduction to Derivatives"}
]
→ setVideoProgress(6, "Rendering scene 1: Introduction to Derivatives")

// Poll cycle 2 (T=1000ms)
messages = [
  {role: "system", content: "Rendering scene 1: Introduction to Derivatives"},
  {role: "system", content: "Scene 1 script: The derivative is a fundamental..."}
]
→ setVideoProgress(6, "Scene 1 script: The derivative is a fundamental...")

// Poll cycle 3 (T=1500ms)
messages = [
  ...,
  {role: "system", content: "Rendering scene 2: Derivative Rules"}
]
→ setVideoProgress(12, "Rendering scene 2: Derivative Rules")

// Poll cycle 10 (T=5000ms)
messages = [
  ...,
  {role: "system", content: "Rendering scene 10: Conclusion"}
]
→ setVideoProgress(60, "Rendering scene 10: Conclusion")

// Poll cycle 15 (T=7500ms)
messages = [
  ...,
  {role: "system", content: "Muxing scene 1"}
]
→ setVideoProgress(75, "Muxing scene 1")

// Poll cycle 25 (T=12500ms)
messages = [
  ...,
  {role: "system", content: "Muxing scene 10"}
]
→ setVideoProgress(93, "Muxing scene 10")

// Poll cycle 30 (T=15000ms)
messages = [
  ...,
  {role: "system", content: "Displaying results"}
]
→ setVideoProgress(98, "Displaying results")
```

### VideoLoadingAnimation UI Updates

#### Timeline of Visual Changes

**T=0s: Component Mounts**
```
Shows:
- Progress ring at 0%
- "0%" text
- "Rendering scenes..." label
- Scene list: empty
- Message: "Initializing scene pipeline..."
```

**T=0.5s: First Message Parsed**
```
Shows:
- Progress ring at ~6%
- "6%" text
- Scene list: [Scene 1 rendering (amber loader)]
- Scene 1 title visible
- Message: "Rendering scene 1: Introduction to Derivatives"
```

**T=1s: Script Added**
```
Shows:
- Progress ring at ~6% (unchanged)
- Scene list: [Scene 1 with expanding script card]
- Script card animates in (height: 0 → auto)
- Narration text displays: "The derivative is a fundamental..."
- Message: "Scene 1 script: The derivative is a..."
```

**T=1.5s: Scene 2 Starts Rendering**
```
Shows:
- Progress ring at ~12%
- "12%" text
- Scene list auto-scrolls to bottom
- Scene 1: ✓ Rendered (green checkmark, script collapsed)
- Scene 2: ⟳ Rendering (amber loader, no script yet)
- Current message: "Rendering scene 2: Derivative Rules"
```

**T=2s: Scene 2 Script Added**
```
Shows:
- Scene 2 script card expands
- Text: "There are several rules for differentiating..."
- Scene 2 visual state: ⟳ Rendering, with script visible
```

**T=5s: Multiple Scenes Complete**
```
Shows:
- Progress ring at ~60%
- "60%" text
- Scene list contains scenes 1-10:
  - Scenes 1-5: ✓ Rendered (green)
  - Scene 6-7: ⟳ Rendering (amber)
  - Scenes 8-10: ○ Pending (gray)
- List scrolls to show Scene 6
```

**T=7.5s: Enter Muxing Phase**
```
Shows:
- Progress ring at ~75%
- "75%" text
- Phase label changes to: "Muxing audio & video..."
- Scene icons update: 
  - Completed scenes now show muxing icon
  - Current mux scene shows loader
```

**T=12.5s: End of Muxing**
```
Shows:
- Progress ring at ~93%
- "93%" text
- All scenes: ✓ Complete (all green)
- Final status bar: "Scene 10: ✓ Complete"
- Scene list shows all rendered/muxed scenes
```

**T=15s: Displaying Results**
```
Shows:
- Progress ring at ~98%
- "98%" text
- Phase label: "Finalizing..."
- Final message bar: ✓ Displaying results...
```

**T=15.5s: Video Ready**
```
Shows:
- Progress ring at 100%
- "100%" text
- Scene list hidden (max-height transition)
- Completion overlay fades in:
  ```
  ╭──────────────────────────╮
  │         ✓ 🎬           │
  │       Video Ready         │
  ╰──────────────────────────╯
  ```
```

**T=16s: Video Displays**
```
Shows:
- Completion overlay fades out
- Video player element appears in place of loading area
- <video> tag with controls
- autoPlay triggered
- Message sent to onComplete() callback
```

## Scene Status Transitions

```
Scene 1:
  ○ Pending
      ↓
  ⟳ Rendering...
      ↓
  ✓ Rendered (+ script card)
      ↓
  ✓ Muxing audio...
      ↓
  ✓ Complete (+ script card)

(All scenes follow same pattern)
```

## Progress Calculation Formula

```javascript
// During Rendering Phase
sceneIndex = 1
estimatedProgress = min(75, (1 / 10) * 60)
                  = min(75, 6)
                  = 6%

sceneIndex = 10
estimatedProgress = min(75, (10 / 10) * 60)
                  = min(75, 60)
                  = 60%

// During Muxing Phase
sceneIndex = 1
estimatedProgress = 60 + (1 / 10) * 30
                  = 60 + 3
                  = 63%

sceneIndex = 10
estimatedProgress = 60 + (10 / 10) * 30
                  = 60 + 30
                  = 90%
                  (then clamped to 95%)

// On Displaying Results
estimatedProgress = 98%

// On 100% in response
Complete!
```

## Error Handling Scenarios

### Scenario 1: Missing Scene
```
Expected: Scene 1-10 rendered
Actual: Scene 1-3, 5-10 rendered (Scene 4 missing)

Behavior:
- Scene 4 slot shows ○ Pending (gray)
- User sees gap but animation continues
- Fallback creates placeholder video if not rendered
```

### Scenario 2: Long Rendering Time
```
Backend slow processing (5+ minutes)

Behavior:
- Animation continues polling
- Progress advances smoothly
- LoadingBubble keeps polling (max 300 attempts = 5 min)
- If still not complete, auto-completes with last progress
```

### Scenario 3: Network Interruption
```
Polling fails for 1-2 cycles

Behavior:
- Poll catches exception silently
- Next poll attempts again
- No error shown to user
- Animation continues from last known state
```

## Expected Timings

| Phase | Duration | Scene Count | Notes |
|-------|----------|-------------|-------|
| LLM Generation | 5-10s | varies | Depends on model |
| Single Scene Render | 2-5s | 1 | Varies by complexity |
| 10 Scenes Render | 20-50s | 10 | Parallel if supported |
| Audio Generation | 5-10s | varies | Per-scene TTS |
| Single Scene Mux | 1-2s | 1 | Fast audio-video sync |
| 10 Scenes Mux | 10-20s | 10 | Linear concatenation |
| Total Video Gen | 50-90s | 10 scenes | Typical case |

## UI Responsiveness

- Polling: Non-blocking (500ms interval)
- Parse: Instant (regex on messages)
- Store update: Instant (Zustand)
- Component re-render: ~50ms (React batch)
- Animation frame: ~16ms (60fps)
- **Total perceived latency**: ~100-200ms from message to visual update

## Browser DevTools Debugging

### Console Checks
```javascript
// Check store state
> store.getState().videoProgress
> store.getState().videoProgressMessage

// Check conversation messages
> store.getState().conversations[0].messages.slice(-5)

// Manually trigger progress
> store.getState().setVideoProgress(50, "Test message")
```

### Network Inspector
```
POST /api/chat/messages
  payload: {"role": "system", "content": "Rendering scene 1..."}
  
GET /api/chat/session/{sessionId}/messages
  result: [{role: "system", content: "..."}]
```

### Performance
- Timeline shows 60fps animation
- No dropped frames during polling
- Memory stable (no leaks)
- Network: 1 request per 500ms (3 per 1.5s)

