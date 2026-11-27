# Master Prompt: Video Mode Pipeline Fixes & Improvements

**Purpose:** Use this prompt with another AI agent to fix all video mode issues, simplify the pipeline, and align output with 3Blue1Brown / Khan Academy–style educational videos. The agent must implement changes fully (no “ask the user to do X”); all solutions must be applied in code.

---

## 1. Context & Scope

- **Project:** Educational video generator (Manim-based). Modes: **video_mode** (multi-scene), **scroll_video_mode** (scroll lesson), **video_mode_3** (Code2Video).
- **Entry points:** `backend/new_backend/routes/generate.py` (main), `backend/new_backend/services/video_mode_3_service.py` (VM3), `backend/kodisc_renderer.py`, `backend/kodisc_library.py`.
- **Existing docs:** `docs/VIDEO_MODE_LOGIC_ANALYSIS.md`, `docs/VIDEO_MODE_CRITIQUE.md`, `docs/implementation/VIDEO_GENERATOR_SYSTEM_DESIGN.md`.

---

## 2. Bugs to Fix (Priority Order)

### 2.1 Layout & Overlap (Critical)

- **Text and diagram overlap:** Enforce strict no-overlap. Use/improve `_fix_layout_overlaps()` in `generate.py` and ensure all scenes use layout helpers (TwoColumnLayout, NoOverlapLayout, SceneLayoutManager) or relative positioning (e.g. `next_to(..., buff=...)`). No multiple `.move_to(ORIGIN)` or same position for text + diagram.
- **Text going out of borders:** All text/diagrams must stay in frame. Enforce `keep_in_frame()` (or equivalent) for tables, axes, and any positioned content. Add scaling/word-wrap for long text so nothing overflows the visible frame.
- **Flexible layout:** Layout must not be fixed to “text right, diagram left” (or vice versa). Support flexible arrangements (e.g. text left + diagram right, or stacked) but **never** allow text and diagram to overlap. If the agent generates overlapping layout, rewrite or reject and request non-overlapping layout.

**Files:** `backend/new_backend/routes/generate.py` (`_fix_layout_overlaps`, `_scene_quality_issues`, system prompts), `backend/kodisc_library.py` (TwoColumnLayout, NoOverlapLayout, SceneLayoutManager), `backend/kodisc_renderer.py` (prelude layout helpers).

### 2.2 Diagram Quality

- **Broken diagrams:** Improve validation and fallbacks so broken diagrams (e.g. malformed SVG, invalid Manim code for graphs) are either fixed (sanitization) or replaced with a simple safe visual (e.g. placeholder or simplified diagram) so the scene never shows a “broken” asset.
- **Too simple diagrams:** In prompts and quality checks, discourage trivial single-shape diagrams when the topic warrants richer visuals (e.g. slope field, graph, multi-step diagram). Add heuristics or prompt rules so diagrams match content depth.
- **Irrelevant diagrams:** Ensure diagram choice is tied to scene script/topic. In scene generation prompts, require “diagram must directly illustrate the script for this scene.” Add a lightweight check (or prompt rule) that rejects obviously irrelevant visuals.

**Files:** `backend/new_backend/routes/generate.py` (scene prompts, `_scene_quality_issues`, diagram_plan/SVG injection), `backend/kodisc_renderer.py` (scene validation/regeneration).

### 2.3 LaTeX Rendering

- **LaTeX not rendering properly:** Refactor the LaTeX pipeline so that:
  - All math/text that should be LaTeX uses `SafeMathTex` / `SafeTex` with **raw strings** `r"..."` and no Unicode in LaTeX.
  - Multiple **LaTeX fallbacks** are implemented: try primary engine (e.g. xelatex/pdflatex); on failure try alternate font or simpler subset; finally fall back to `_latex_fallback_to_text()` and render as `SafeText` so the user never sees raw LaTeX or a blank.
- **Font fallbacks:** Add support for multiple LaTeX font/config options (e.g. different math fonts) and document or auto-detect so at least one path works in the environment.

**Files:** `backend/kodisc_library.py` (SafeTex, SafeMathTex, `_latex_fallback_to_text`), `backend/kodisc_renderer.py` (`_detect_latex_toolchain`, `_regenerate_scene_with_fallbacks`, prelude Safe* definitions), `backend/new_backend/routes/generate.py` (`_fix_latex_in_text_calls`, sanitization).

### 2.4 Scene Length vs TTS (Sync)

- **Scene length = max(TTS duration, animation duration):** For each scene, the **final scene length** must be the **maximum** of (1) TTS/audio duration and (2) rendered animation duration. Never cut off narration because the video ended early; never cut off animation because the audio ended early.
- **No speed adjustment for sync:** Do not slow down or speed up the animation to match TTS (or vice versa). Keep playback speed consistent; instead **pad or extend** the shorter medium (video or audio) so both run to the longer length (e.g. pad video with last frame, or extend audio with silence if needed—prefer padding video to audio when TTS is longer).
- **Edge cases:** Handle: (1) TTS much longer than animation (e.g. 6 min audio, 2 min animation → extend video to 6 min, e.g. hold last frame or loop last N seconds); (2) Animation longer than TTS → extend audio (e.g. silence at end) so scene length = animation length; (3) Same for every scene so no scene “cuts off” mid-sentence or mid-animation.

**Files:** `backend/new_backend/routes/generate.py` (mux loop ~5141–5185: currently “SIMPLIFIED: Just mux audio and video together, no duration adjustment”—replace with logic that sets scene duration to max(audio_duration, video_duration) and pads the shorter one), and any place that computes or uses `scene_audio_duration` / declared duration.

### 2.5 Adding Space When Scene Is Full

- When a scene doesn’t have enough space for all components (title + text + diagram):
  - **Option A – Scroll:** Use scrolling so all components are visible: e.g. push content up (including title), use `SceneLayoutManager.scroll_up()` or `stack_and_scroll` / `scroll_camera_to` so nothing is clipped.
  - **Option B – Fit:** Scale or arrange so everything fits in the current view (e.g. smaller font, smaller diagram, or use “fit in previous” layout).
- Ensure the pipeline and prompts prefer these two strategies instead of allowing overflow or overlap. Align with TTS: the visible content and scroll/fit behavior should match the script timing where possible.

**Files:** `backend/kodisc_library.py` (SceneLayoutManager, scroll_up, stack_and_scroll), `backend/kodisc_renderer.py` (prelude), `backend/new_backend/routes/generate.py` (prompts that mention layout and space).

---

## 3. Pipeline Simplification & Redundancy

- **Review the entire video pipeline** (from `/api/generate` with video_mode/scroll_video_mode through scene generation → sanitization → render → TTS → mux → concat) and **eliminate redundant code** (duplicate fixers, duplicate prompts, dead branches).
- **Single source of truth:** Consolidate sanitization (e.g. `_fix_kodisc_imports`, `_fix_latex_in_text_calls`, `_fix_layout_overlaps`) so each fix runs once in a clear order; remove duplicate logic from `generate_backup.py` if it mirrors `generate.py`.
- **Provide a short written analysis** (e.g. in `docs/VIDEO_PIPELINE_REFACTOR.md`) listing what was removed/merged and why, and a simple flow diagram of the pipeline after refactor.

**Files:** `backend/new_backend/routes/generate.py`, `backend/new_backend/routes/generate_backup.py`, `backend/kodisc_renderer.py`, `backend/kodisc_library.py`.

---

## 4. 3Blue1Brown / Khan Academy Bar & Spec

- **Thoroughly analyze** the current pipeline (prompts, layout, diagram use, pacing, LaTeX, TTS sync) and **critique** whether it can produce 3B1B/Khan-level educational videos. Use and extend `docs/VIDEO_MODE_CRITIQUE.md` if helpful.
- If the bar is **not** met: **create a spec** (`docs/VIDEO_IMPROVEMENT_SPEC.md`) with concrete improvements (e.g. one idea per scene, stricter layout rules, diagram relevance checks, pacing rules), then **implement** the spec items that are feasible in code (prompts, validation, layout, sync, LaTeX fallbacks). Do not leave the spec as “for later”; implement at least the high-impact items.

---

## 5. Image Injection & Media

- **Efficiency:** Review and optimize the image injection path that searches the web (e.g. `backend/new_backend/services/web_image_service.py`). Reduce redundant searches, cache results, and avoid blocking the main pipeline.
- **GIF and video import in the video generator:** Ensure the pipeline can **import and use GIFs and videos** inside Manim scenes (e.g. as ImageMobject from first frame or as a video clip in the scene). Add support in kodisc_library or renderer if missing (e.g. load GIF/video and place in scene), and expose this capability in prompts so the LLM can request “use this GIF/video when appropriate.”
- **Use images appropriately:** Images (and GIFs/videos) should be used **when they add value**, not in every scene. Prompts and logic should allow “no image” for a scene when the content is purely text/diagram. Ensure the generator can decide “use image here” vs “no image” per scene.
- **Manipulate images:** Support basic manipulation (scale, position, crop if needed) so injected images fit the layout and never overlap text/diagrams or go out of borders.

**Files:** `backend/new_backend/services/web_image_service.py`, `backend/kodisc_library.py` (WebImage/ImageMobject usage), `backend/new_backend/routes/generate.py` (diagram_plan, image injection, prompts).

---

## 6. Components: Vendors vs kodisc_components (No “Windows” UI)

- **Do not use “components in windows” in the video:** Ensure no window-style UI components (e.g. OS-style window frames, window chrome) appear in the rendered video. If any manual implementation currently introduces window-like elements, replace them with the standard layout/render components (TwoColumnLayout, panels, etc.).
- **Prefer pre-built render components:** Replace manual implementations that duplicate behavior of pre-built components (e.g. custom layout classes that reimplement TwoColumnLayout) with the actual pre-built components so the pipeline is consistent and maintainable.
- **Tool-like use of render components:** The AI (LLM) that generates scene code should be able to “call” render components like tools: import and use any of the available components (from the vendors/manim_kodisc and the registry) in the scene. Ensure prompts and prelude expose a clear list of components and usage patterns (e.g. SlopeField, PiChart, WebImage, TwoColumnLayout, SceneLayoutManager) so generated code imports and uses them correctly.
- **Vendors vs kodisc_components:**
  - **Vendors folder** = `archive/vendors/manim-kodisc-master/src/manim_kodisc/` (canonical; “much better” per user).
  - **kodisc_components folder** = `backend/kodisc_components/` (local copies).
  - **Task:** Identify components that exist in **both** (e.g. edu_components, polygon, slope_field, pi_chart, particle_simulation, card, rotating_function). **Remove from `backend/kodisc_components/`** any module that duplicates something already in `archive/vendors/manim-kodisc-master`. **Keep** in kodisc_components only components that are **new** (not present in vendors). After cleanup, ensure the pipeline **uses the vendors version** (manim_kodisc from vendors) for all overlapping components, and the registry/prelude resolve to vendors first.
- **Concrete steps:** (1) List every component in `backend/kodisc_components/` and map to `manim_kodisc` in vendors. (2) Delete or stub duplicate files in kodisc_components. (3) Update `backend/kodisc_components/registry.py` and any imports in `kodisc_library.py` / `kodisc_renderer.py` so that overlapping names come from `manim_kodisc` (vendors). (4) Ensure `sys.path` and prelude point at vendors’ manim_kodisc so generated scene code uses vendors.

**Files:** `backend/kodisc_components/` (all), `archive/vendors/manim-kodisc-master/src/manim_kodisc/`, `backend/kodisc_components/registry.py`, `backend/kodisc_library.py`, `backend/kodisc_renderer.py`.

---

## 7. Checklist for the Agent

- [ ] Fix text/diagram overlap and enforce no-overlap layout.
- [ ] Fix text/diagrams going out of borders (keep_in_frame, scaling, flexible layout).
- [ ] Fix broken / too simple / irrelevant diagrams (validation, prompts, fallbacks).
- [ ] Refactor LaTeX pipeline with multiple fallbacks and font options; no raw LaTeX or blank math on screen.
- [ ] Scene length = max(TTS duration, animation duration); pad the shorter one; no speed changes for sync.
- [ ] When scene is full, add space via scroll (push content up) or fit; align with TTS.
- [ ] Remove redundant code and document pipeline in a short refactor doc.
- [ ] Critique vs 3B1B/Khan; write improvement spec and implement high-impact items.
- [ ] Optimize web image service; add GIF/video import in video generator; use images only when appropriate; support image manipulation.
- [ ] Ensure no “window” UI components in video; use pre-built render components; make components available to LLM like tools.
- [ ] Deduplicate kodisc_components vs vendors: keep only new components in kodisc_components, use vendors for the rest.

---

## 8. Key File Reference

| Area | Primary files |
|------|----------------|
| API & flow | `backend/new_backend/routes/generate.py` |
| Backup (mirror) | `backend/new_backend/routes/generate_backup.py` |
| Renderer & prelude | `backend/kodisc_renderer.py` |
| Layout, Safe*, LaTeX fallback | `backend/kodisc_library.py` |
| VM3 | `backend/new_backend/services/video_mode_3_service.py` |
| Web images | `backend/new_backend/services/web_image_service.py` |
| Component registry | `backend/kodisc_components/registry.py`, `backend/kodisc_components/**` |
| Vendors | `archive/vendors/manim-kodisc-master/src/manim_kodisc/` |
| Docs | `docs/VIDEO_MODE_LOGIC_ANALYSIS.md`, `docs/VIDEO_MODE_CRITIQUE.md`, `docs/implementation/VIDEO_GENERATOR_SYSTEM_DESIGN.md` |

---

**End of master prompt.** The agent should work through sections 2–7 in order, implementing all fixes and improvements in code and adding or updating docs as specified.
