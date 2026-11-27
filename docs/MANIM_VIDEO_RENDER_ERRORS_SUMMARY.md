# Manim Video Render Errors Summary

**Date:** 2026-02-03  
**Session/Job:** Video render for session `653bbc77-f655-4e5e-9933-da478dafcf06`  
**Backend:** `backend.kodisc_renderer`, `backend.new_backend.routes.generate`

This document summarizes all Manim render failures observed during the video generation run, with full log excerpts.

---

## Error Summary Table

| Scene | Error Type | Brief description |
|-------|------------|-------------------|
| **scene_5** | `IndexError: list index out of range` | During `Write(VGroup of 2 submobjects)` / `scene.render()` |
| **scene_6** | `TypeError: Unexpected argument SurroundingRectangle passed to Scene.play()` | `SurroundingRectangle` passed to `play()` instead of an animation |
| **scene_7** | `TypeError: Unexpected argument SurroundingRectangle passed to Scene.play()` | Same as scene_6 |
| **scene_8** | `IndexError: list index out of range` | During `scene.render()` |
| **scene_9** | `AttributeError: 'ThreeDCamera' object has no attribute 'frame'` | 3D scene using camera `.frame` (not on ThreeDCamera) |
| **scene_13** | `TypeError: Mobject.__init__() got an unexpected keyword argument` | Invalid keyword passed to Mobject constructor |
| **scene_15** | Error in `tex_file_writing.py:348` | LaTeX/tex writing context error |
| **scene_16** | `AttributeError: 'ThreeDCamera' object has no attribute 'frame'` | Same as scene_9 |

---

## 1. Scene 5 — IndexError: list index out of range

**Error:** `IndexError: list index out of range`  
**Location:** `manim/cli/render/commands.py:125` in `render` → `scene.render()`

### Log excerpt

```
 failed (attempt 2): returncode=1
ERROR:backend.kodisc_renderer:Manim failed (code 1) after 2 attempts. Last error: 
Animation 0: Write(VGroup of 2 submobjects):   0%|          | 0/1 [00:00<?, ?it/s]
                                                                                  
╭───────────────────────────── Traceback (most recent call last) ─────────────────────────────╮
│ /Users/mac/project6/venv/lib/python3.13/site-packages/manim/cli/render/commands.py:125 in   │
│ render                                                                                      │
│                                                                                             │
│   122 │   │   │   try:                                                                      │
│   123 │   │   │   │   with tempconfig({}):                                                  │
│   124 │   │   │   │   │   scene = SceneClass()                                              │
│ ❱ 125 │   │   │   │   │   scene.render()                                                    │
│   126 │   │   │   except Exception:                            
ERROR:backend.kodisc_renderer:Render failed for scene_5: Manim failed after 2 attempts: IndexError: list index out of range
WARNING:backend.new_backend.routes.generate:[video] Scene 5 render failed on attempt 1, retrying...
WARNING:backend.new_backend.routes.generate:[video] Scene 5 render error details: Manim failed after 2 attempts: IndexError: list index out of range
INFO:backend.new_backend.routes.generate:[video] Scene 5 retry attempt 1/2
INFO:backend.new_backend.routes.generate:[video] Scene 5 previous error: Manim failed after 2 attempts: IndexError: list index out of 
```

---

## 2. Scene 6 — TypeError: SurroundingRectangle passed to Scene.play()

**Error:** `TypeError: Unexpected argument SurroundingRectangle passed to Scene.play().`  
**Location:** `manim/scene/scene.py:907` in `compile_animations`

### Log excerpt

```
INFO:werkzeug:127.0.0.1 - - [03/Feb/2026 17:03:45] "GET /api/video/progress/653bbc77-f655-4e5e-9933-da478dafcf06 HTTP/1.1" 200 -
WARNING:backend.kodisc_renderer:Manim failed (attempt 2): returncode=1
ERROR:backend.kodisc_renderer:Manim failed (code 1) after 2 attempts. Last error: 
Animation 0: FadeIn(VGroup of 2 submobjects), etc.:   0%|          | 0/1 [00:00<?, ?it/s]
                                                                                         

Animation 1: Write(MathTex('Z = \\sum_{\\{S_i\\}} e^{-\\beta E(\\{S_i\\})}')), etc.:   0%|          | 0/1 [00:00<?, ?it/s]
                                                                                                                          
╭───────────────────────────── Traceback (most recent call last) ─────────────────────────────╮
│ /Users/mac/project6/venv/lib/python3.13/site-packages/manim/scene/scene.py:907 in           │
│ compile_animations                                                                          │
│                                                                                             │
│    904 │   │   # Allow passing a generator to self.play instead of comma separated argument │
│    905 │   │   for arg in arg_anims:                                                      
ERROR:backend.kodisc_renderer:Render failed for scene_6: Manim failed after 2 attempts: TypeError: Unexpected argument SurroundingRectangle passed to Scene.play().
WARNING:backend.new_backend.routes.generate:[video] Scene 6 render failed on attempt 1, retrying...
WARNING:backend.new_backend.routes.generate:[video] Scene 6 render error details: Manim failed after 2 attempts: TypeError: Unexpected argument SurroundingRectangle passed to Scene.play().
INFO:backend.new_backend.routes.generate:[video] Scene 6 retry attempt 1/2
INFO:backend.new_backend.routes.generate:[video] Scene 6 previous error: Manim failed after 2 attempts: TypeError: Unexpected argument SurroundingRectangle passed to Scene.play().
DEBUG:backend.new_backend.routes.generate:[video] Scene 6 retry 
```

---

## 3. Scene 7 — TypeError: SurroundingRectangle passed to Scene.play()

**Error:** `TypeError: Unexpected argument SurroundingRectangle passed to Scene.play().`  
**Context:** During `Create(ParametricFunction)` (animation 4 in progress).

### Log excerpt

```
00 -
INFO:werkzeug:127.0.0.1 - - [03/Feb/2026 17:04:00] "GET /api/video/progress/653bbc77-f655-4e5e-9933-da478dafcf06 HTTP/1.1" 200 -
INFO:werkzeug:127.0.0.1 - - [03/Feb/2026 17:04:01] "GET /api/video/progress/653bbc77-f655-4e5e-9933-da478dafcf06 HTTP/1.1" 200 -
INFO:werkzeug:127.0.0.1 - - [03/Feb/2026 17:04:02] "GET /api/video/progress/653bbc77-f655-4e5e-9933-da478dafcf06 HTTP/1.1" 200 -
WARNING:backend.kodisc_renderer:Manim failed (attempt 2): returncode=1
ERROR:backend.kodisc_renderer:Manim failed (code 1) after 2 attempts. Last error: 
Animation 0: Write(VGroup of 2 submobjects):   0%|          | 0/1 [00:00<?, ?it/s]
                                                                                  

Animation 1: Write(MathTex('\\frac{d}{d\\beta} \\ln Z = -\\langle E \\rangle')):   0%|          | 0/1 [00:00<?, ?it/s]
                                                                                      

Animation 3: Create(Axes of 2 submobjects):   0%|          | 0/1 [00:00<?, ?it/s]
                                                                                 

Animation 4: Create(ParametricFunction):   0%|          | 0/60 [00:00<?, ?it/s]
Animation 4: Create(ParametricFunction):  18%|█▊        | 11/60 [00:00<00:00, 104.94it/s]
Animation 4: Create(ParametricFunction):  37%|███▋      | 22/60 [00:00<00:00, 107.20it/s]
Animation 4: Create(ParametricFunction):  57%|█████▋    | 34/60 [00:00<00:00, 111.63it/s]
Animation 4: Create(ParametricFunction):  77%|███████▋  | 46/60 [00:00<00:00, 
ERROR:backend.kodisc_renderer:Render failed for scene_7: Manim failed after 2 attempts: TypeError: Unexpected argument SurroundingRectangle passed to Scene.play().
WARNING:backend.new_backend.routes.generate:[video] Scene 7 render failed on attempt 1, retrying...
WARNING:backend.new_backend.routes.generate:[video] Scene 7 render error details: Manim failed after 2 attempts: TypeError: Unexpected argument SurroundingRectangle passed to Scene.play().
INFO:backend.new_backend.routes.generate:[video] Scene 7 retry attempt 1/2
INFO:backend.new_backend.routes.generate:[video] Scene 7 previous error: Manim failed after 2 attempts: TypeError: Unexpected argum
```

---

## 4. Scene 8 — IndexError: list index out of range

**Error:** `IndexError: list index out of range`  
**Location:** `scene.render()` (commands.py:125 → scene.py:237)

### Log excerpt

```
er (attempt 2/2)...
INFO:backend.kodisc_renderer:Running (attempt 2/2): /Users/mac/project6/venv/bin/manim /tmp/video_output/scene_8.py MagnetizationScene -o scene_8 --media_dir /tmp/video_output -r 1280,720 --fps 30
INFO:werkzeug:127.0.0.1 - - [03/Feb/2026 17:04:14] "GET /api/video/progress/653bbc77-f655-4e5e-9933-da478dafcf06 HTTP/1.1" 200 -
INFO:werkzeug:127.0.0.1 - - [03/Feb/2026 17:04:15] "GET /api/video/progress/653bbc77-f655-4e5e-9933-da478dafcf06 HTTP/1.1" 200 -
WARNING:backend.kodisc_renderer:Manim failed (attempt 2): returncode=1
ERROR:backend.kodisc_renderer:Manim failed (code 1) after 2 attempts. Last error: 
Animation 0: Write(VGroup of 2 submobjects):   0%|          | 0/1 [00:00<?, ?it/s]
                                                                                  
╭───────── Traceback (most recent call last) ─────────╮
│ /Users/mac/project6/venv/lib/python3.13/site-packag │
│ es/manim/cli/render/commands.py:125 in render       │
│                                                     │
│   122 │   │   │   try:                              │
│   123 │   │   │   │   with tempconfig({}):          │
│   124 │   │   │   │   │   scene = SceneClass()      │
│ ❱ 125 │   │   │   │   │   scene.render()            │
│   126 │   │   except Exception:                 │
│   127 │   │   │   error_console.print_exception │
│   128 │   │   │   sys.exit(1)                   │
│                                                     │
│ /Users/mac/project6/venv/lib/python3.13/site-packag │
│ es/manim/scene/scene.py:237 in render               │
│                                                
ERROR:backend.kodisc_renderer:Render failed for scene_8: Manim failed after 2 attempts: IndexError: list index out of range
WARNING:backend.new_backend.routes.generate:[video] Scene 8 render failed on attempt 1, retrying...
WARNING:backend.new_backend.routes.generate:[video] Scene 8 render error details: Manim failed after 2 attempts: IndexError: list index out of range
INFO:backend.new_backend.routes.generate:[video] Scene 8 retry attempt 1/2
INFO:backend.new_backend.routes.generate:[video] Scene 8 previous error: Manim failed after 2 attempts: IndexError: list index out of range
DEBUG:backend.new_backend.routes.generate:[video] Scene 8 retry 1: using safe simple fallback scene
INFO:backend.kodisc_renderer:Running (attempt 1/2): /Users/mac/project6/venv/bin/manim /tmp/video_output/scene_8_retry1.py AutoScene -o scene_8_retry1 --media_dir /tmp/video_output -r 1280,720 --fps 30
INFO:werkzeug:127.0.0.1 - - [03/Feb/2026 17:04:16] "GET /api/video/progress/653bbc77-f655-4e5e-9933-da478dafcf06 HTTP/1.1" 200 -
INFO:werkzeug:127.0.0.1 - - [03/Feb/2026 17:04:16] "GET /api/video/progress/653bbc77-f655-4e5e-9933-da478dafcf06 HTTP/1.1" 200 -
```

---

## 5. Scene 9 — AttributeError: ThreeDCamera has no attribute 'frame'

**Error:** `AttributeError: 'ThreeDCamera' object has no attribute 'frame'`  
**Context:** During `Create(ThreeDAxes of 3 submobjects)` (3D scene).

### Log excerpt

```
5e-9933-da478dafcf06 HTTP/1.1" 200 -
INFO:werkzeug:127.0.0.1 - - [03/Feb/2026 17:04:48] "GET /api/video/progress/653bbc77-f655-4e5e-9933-da478dafcf06 HTTP/1.1" 200 -
INFO:werkzeug:127.0.0.1 - - [03/Feb/2026 17:04:49] "GET /api/video/progress/653bbc77-f655-4e5e-9933-da478dafcf06 HTTP/1.1" 200 -
WARNING:backend.kodisc_renderer:Manim failed (attempt 2): returncode=1
ERROR:backend.kodisc_renderer:Manim failed (code 1) after 2 attempts. Last error: 
Waiting 0:   0%|          | 0/1 [00:00<?, ?it/s]
                                                

Animation 1: FadeIn(VGroup of 2 submobjects):   0%|          | 0/60 [00:00<?, ?it/s]
Animation 1: FadeIn(VGroup of 2 submobjects):  13%|█▎        | 8/60 [00:00<00:00, 72.68it/s]
Animation 1: FadeIn(VGroup of 2 submobjects):  27%|██▋       | 16/60 [00:00<00:00, 70.89it/s]
Animation 1: FadeIn(VGroup of 2 submobjects):  40%|████      | 24/60 [00:00<00:00, 70.95it/s]
Animation 1: FadeIn(VGroup of 2 submobjects):  53%|█████▎    | 32/60 [00:00<00:00, 70.21it/s]
Animation 1: FadeIn(VGroup of 2 submobjects):  67%|██████▋   | 40/60 [00:00<00:00, 70.38it/s]
Animation 1: FadeIn(VGroup of 2 submobjects):  80%|████████  | 48/60 [00:00<00:00, 71.06it/s]
Animation 1: FadeIn(VGroup of 2 submobjects):  93%|█████████▎| 56/60 [00:00<00:00, 71.44it/s]
                                                                                             

Animation 3: Create(ThreeDAxes of 3 submobjects):   0%|        
ERROR:backend.kodisc_renderer:Render failed for scene_9: Manim failed after 2 attempts: AttributeError: 'ThreeDCamera' object has no attribute 'frame'
WARNING:backend.new_backend.routes.generate:[video] Scene 9 render failed on attempt 1, retrying...
WARNING:backend.new_backend.routes.generate:[video] Scene 9 render error details: Manim failed after 2 attempts: AttributeError: 'ThreeDCamera' object has no attribute 'frame'
```

---

## 6. Scene 13 — TypeError: Mobject.__init__() unexpected keyword argument

**Error:** `TypeError: Mobject.__init__() got an unexpected keyword argument`  
**Context:** During `FadeIn(VGroup of 2 submobjects)` (animation 3).

### Log excerpt

```
1" 200 -
INFO:werkzeug:127.0.0.1 - - [03/Feb/2026 17:05:40] "GET /api/video/progress/653bbc77-f655-4e5e-9933-da478dafcf06 HTTP/1.1" 200 -
INFO:werkzeug:127.0.0.1 - - [03/Feb/2026 17:05:41] "GET /api/video/progress/653bbc77-f655-4e5e-9933-da478dafcf06 HTTP/1.1" 200 -
INFO:werkzeug:127.0.0.1 - - [03/Feb/2026 17:05:42] "GET /api/video/progress/653bbc77-f655-4e5e-9933-da478dafcf06 HTTP/1.1" 200 -
WARNING:backend.kodisc_renderer:Manim failed (attempt 2): returncode=1
ERROR:backend.kodisc_renderer:Manim failed (code 1) after 2 attempts. Last error: 
Waiting 0:   0%|          | 0/1 [00:00<?, ?it/s]
                                                

Animation 1: FadeIn(VGroup of 2 submobjects):   0%|          | 0/60 [00:00<?, ?it/s]
Animation 1: FadeIn(VGroup of 2 submobjects):  17%|█▋        | 10/60 [00:00<00:00, 92.16it/s]
Animation 1: FadeIn(VGroup of 2 submobjects):  33%|███▎      | 20/60 [00:00<00:00, 90.72it/s]
Animation 1: FadeIn(VGroup of 2 submobjects):  50%|█████     | 30/60 [00:00<00:00, 91.61it/s]
Animation 1: FadeIn(VGroup of 2 submobjects):  67%|██████▋   | 40/60 [00:00<00:00, 92.08it/s]
Animation 1: FadeIn(VGroup of 2 submobjects):  83%|████████▎ | 50/60 [00:00<00:00, 91.15it/s]
Animation 1: FadeIn(VGroup of 2 submobjects): 100%|██████████| 60/60 [00:00<00:00, 90.66it/s]
                                                                                             

Animation 3: FadeIn(VGroup of 2 submobjects):   0%|          | 0/60 [00:00<?, ?it/s]
Animation 3: FadeIn(VGroup of 2 submobjects):  12%|█▏        | 7/60 [00
ERROR:backend.kodisc_renderer:Render failed for scene_13: Manim failed after 2 attempts: TypeError: Mobject.__init__() got an unexpected keyword argument 
WARNING:backend.new_backend.routes.generate:[video] Scene 13 render failed on attempt 1, retrying...
WARNING:backend.new_backend.routes.generate:[video] Scene 13 render error details: Manim failed after 2 attempts: TypeError: Mobject.__init__() got an unexpected keyword argument 
INFO:backend.new_backend.routes.generate:[video] Scen
```

---

## 7. Scene 15 — tex_file_writing.py:348

**Error:** Context of error in `tex_file_writing.py:348` (full exception message truncated in logs).

### Log excerpt

```

INFO:werkzeug:127.0.0.1 - - [03/Feb/2026 17:06:15] "GET /api/video/progress/653bbc77-f655-4e5e-9933-da478dafcf06 HTTP/1.1" 200 -
WARNING:backend.kodisc_renderer:Manim failed (attempt 2): returncode=1
ERROR:backend.kodisc_renderer:Manim failed (code 1) after 2 attempts. Last error: 
Animation 0: Write(VGroup of 2 submobjects):   0%|          | 0/1 [00:00<?, ?it/s]
                                                                                  
╭────────────────────── Traceback (most recent call last) ──────────────────────╮
│ /Users/mac/project6/venv/lib/python3.13/site-packages/manim/cli/render/comman │
│ ds.py:125 in render                                                           │
│                                                                               │
│   122 │   │   │   try:                                                        │
│   123 │   │   │   │   with tempconfig({}):                                    │
│   124 │   │   │   │   │   scene = SceneClass()                                │
│ ❱ 125 │   │   │   │   │   scene.render()                                      │
│   126 │   │   except Exception:                                           │
│   127 │   │   │   error_console.print_exception()                         │
│   128 │   │
ERROR:backend.kodisc_renderer:Render failed for scene_15: Manim failed after 2 attempts:                     ERROR    Context of error:            tex_file_writing.py:348
WARNING:backend.new_backend.routes.generate:[video] Scene 15 render failed on attempt 1, retrying...
WARNING:backend.new_backend.routes.generate:[video] Scene 15 render error details: Manim failed after 2 attempts:                     ERROR    Context of error:            tex_file_writing.py:348
INFO:backend.new_backend.routes.generate:[video] Scene 15 retry attempt 1/2
INFO:backend.new_backend.routes.generate:[video] Scene 15 previous error: Manim failed after 2 attempts:                     ERROR    Context of error:            tex_file_writing.py:348
DEBUG:backend.new_backend.routes.generate:[video] Scene 15 retry 1: using safe simple fallback scene
INFO:backend.kodisc_renderer:Running (attempt 1/2): /Users/mac/project6/venv/bin/manim /tmp/video_output/scene_15_retry1.py AutoScene -o scene_15_retry1 --media_dir /tmp/video_output -r 1280,720 --fps 30
INFO:werkzeug:127.0.0.1 - - [03/Feb/2026 17:06:16] "GET /api/video/progress/653bbc77-f655-4e5e-9933-da478dafcf06 HTTP/1.1" 200 -
INFO:werkzeug:127.0.0.1 - - [03/Feb/2026 17:06:16] "GET /api/video/pr
```

---

## 8. Scene 16 — AttributeError: ThreeDCamera has no attribute 'frame'

**Error:** `AttributeError: 'ThreeDCamera' object has no attribute 'frame'`  
**Context:** During `FadeOut(VGroup of 2 submobjects)` (animation 3); 3D scene.

### Log excerpt

```
00 -
INFO:werkzeug:127.0.0.1 - - [03/Feb/2026 17:07:12] "GET /api/video/progress/653bbc77-f655-4e5e-9933-da478dafcf06 HTTP/1.1" 200 -
WARNING:backend.kodisc_renderer:Manim failed (attempt 2): returncode=1
ERROR:backend.kodisc_renderer:Manim failed (code 1) after 2 attempts. Last error: 
Waiting 0:   0%|          | 0/1 [00:00<?, ?it/s]
                                                

Animation 1: FadeIn(VGroup of 2 submobjects):   0%|          | 0/60 [00:00<?, ?it/s]
Animation 1: FadeIn(VGroup of 2 submobjects):  25%|██▌       | 15/60 [00:00<00:00, 147.10it/s]
Animation 1: FadeIn(VGroup of 2 submobjects):  50%|█████     | 30/60 [00:00<00:00, 142.17it/s]
Animation 1: FadeIn(VGroup of 2 submobjects):  75%|███████▌  | 45/60 [00:00<00:00, 144.04it/s]
Animation 1: FadeIn(VGroup of 2 submobjects): 100%|██████████| 60/60 [00:00<00:00, 141.39it/s]
                                                                                              

Animation 3: FadeOut(VGroup of 2 submobjects):   0%|          | 0/60 [00:00<?, ?it/s]
Animation 3: FadeOut(VGroup of 2 submobjects):  20%|██        | 12/60 [00:00<00:00, 115.62it/s]
Animation 3: FadeOut(VGroup of 2 submobjects):  42%|████▏     | 25/60 [00:00<00:00, 122.63it/s]
Animation 3: FadeOut(VGroup of 2 submobjects):  65%|██████▌  
ERROR:backend.kodisc_renderer:Render failed for scene_16: Manim failed after 2 attempts: AttributeError: 'ThreeDCamera' object has no attribute 'frame'
WARNING:backend.new_backend.routes.generate:[video] Scene 16 render failed on attempt 1, retrying...
WARNING:backend.new_backend.routes.generate:[video] Scene 16 render error details: Manim failed after 2 attempts: AttributeError: 'ThreeDCamera' object has no attribute 'frame'
INFO:backend.new_backend.routes.generate:[video] Scene 16 retry attempt 1/2
INFO:backend.new_backend.routes.generate:[video] Scene 16 previous error: Manim failed after 2 attempts: AttributeError: 'ThreeDCamera' object has no attribute 'frame'
DEBUG:backend.new_backend.routes.generate:[video] Scene 16 retry 1: using safe simple fallback scene
INFO:backend.kodisc_renderer:Running (attempt 1/2): /Users/mac/project6/venv/bin/manim /tmp/video_output/scene_16_retry1.py AutoScene -o sc
```

---

## Root Cause Categories

1. **SurroundingRectangle in `play()`** (scenes 6, 7)  
   Generated code passes a `SurroundingRectangle` mobject to `Scene.play()`. It must be wrapped in an animation (e.g. `Create(surrounding_rect)` or `ShowPassingFlash`).

2. **IndexError in render** (scenes 5, 8)  
   Likely empty or mis-sized list when building/playing animations (e.g. `arg_anims` or similar in `compile_animations` / scene construction). Need to guard against empty VGroups or empty animation lists.

3. **ThreeDCamera.frame** (scenes 9, 16)  
   Code assumes `camera.frame` exists; `ThreeDCamera` does not have a `frame` attribute. Use camera API appropriate for 3D scenes (e.g. `camera.set_euler_angles` or equivalent) or avoid referencing `camera.frame` in 3D.

4. **Mobject constructor** (scene 13)  
   A Mobject subclass is instantiated with a keyword argument its `__init__` does not accept. Align generated constructor calls with the Manim version’s API.

5. **LaTeX / tex_file_writing** (scene 15)  
   Failure in `tex_file_writing.py:348` (e.g. invalid LaTeX or file write). Sanitize or simplify LaTeX in generated scenes and ensure writable temp directory for tex output.

---

## Recommendations

- **Code generation (kodisc / scene writer):**  
  - Never pass raw mobjects (e.g. `SurroundingRectangle`) to `play()`; always pass animations.  
  - For 3D scenes, avoid `camera.frame`; use ThreeDCamera’s documented API.  
  - Ensure all `play()` arguments are valid Animation types.  
  - Validate Mobject constructor calls against the installed Manim version.  
  - Validate/simplify LaTeX and ensure tex output path is writable.

- **Retries:**  
  The pipeline already retries failed scenes and falls back to `AutoScene` (e.g. scene_8, scene_15, scene_16); keep this behavior and optionally add more specific fallbacks per error type (e.g. strip 3D or SurroundingRectangle for certain errors).

- **Logging:**  
  Capture full tracebacks (e.g. from `error_console.print_exception()`) in backend logs so `tex_file_writing.py:348` and `IndexError` locations can be pinned down exactly.
