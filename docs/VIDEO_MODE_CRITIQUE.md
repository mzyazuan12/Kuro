# Video Mode Generator: Full Critique & Analysis

This document provides a structured critique of the entire video mode system: architecture, system prompting, accuracy, layout/structure, and recommendations for producing the best possible videos. It compares the system to 3Blue1Brown and Khan Academy quality and assesses whether the design is too complicated.

---

## 1. Architecture & Layout Overview

### 1.1 Pipeline Summary

The video generator is a **multi-stage pipeline**:

```
User prompt → Mode detection (video / scroll / video_mode_3)
    → LLM scene generation (JSON: scenes/sections with script + manim_code + duration)
    → Code sanitization (20+ fix functions)
    → Per-scene render (KodiscRenderer + Manim subprocess)
    → TTS per scene (script → audio)
    → Per-scene mux (video + audio) → pad to match audio
    → Concat all scenes → final MP4
```

- **Video mode**: 12–18 scenes, each with its own Manim code, script, and duration; scenes concatenated.
- **Scroll mode**: 4–8 sections in one “scroll lesson”; one continuous `ScrollVideoScene` with sections animated in sequence; single combined script for audio.
- **Video Mode 3**: Separate Code2Video-based pipeline (different codebase under `video-mode-3/`), not covered in depth here.

### 1.2 Layout & Structure

**Strengths**

- **Two-column layout is mandated** in the system prompt: left = text/formulas, right = visuals (graphs, shapes, diagrams). That matches good educational layout and is enforced in the prompt and in the prelude (`TwoColumnLayout`, `add_left`/`add_right`).
- **TitleBlock** for headers, **ContentColumn** for vertical lists, **ExplainerPanel** / **BulletedPanel** for callouts. The prelude and `kodisc_library` provide a consistent set of layout primitives.
- **Safe*** wrappers (SafeText, SafeMathTex, SafeTex, etc.) and **prelude injection** ensure that even when the LLM hallucinates imports or APIs, the executed code has fallbacks (e.g. LaTeX → plain text, invalid kwargs stripped).
- **Graph rules** are explicit in the prompt (axis ranges, `x_range` in `plot()`, `np.clip` for asymptotes), which reduces “line escaping axes” and nonsensical graphs.
- **Scene continuity** is requested (no repetition, progressive narrative, 12+ unique scenes), and there is deduplication and “add more unique scenes” logic when the LLM returns fewer than 12.

**Weaknesses**

- **Prelude is huge** (~1000+ lines in `_make_prelude`). It injects layout classes, Safe* wrappers, color constants, `manim_kodisc` patching, and more into every scene file. That increases payload size, parse time, and cognitive load when debugging. Some of the patching (e.g. `_EDU_EXPORTS` referencing `SVGPanel`, `HUDText`, `SlopeField`, etc.) assumes `backend.kodisc_library` is importable; if not, those names are undefined in the `try` block and the except swallows it—so behavior can differ by environment.
- **Hardcoded paths** in the prelude (e.g. `sys.path.append('/Users/mac/project6')`) make the renderer non-portable; they should be derived from config or the current project root.
- **Scroll vs standard** are two different code paths (sections vs scenes, one big scene vs many small ones). The scroll path uses a single generated “scroll code” that embeds section data (e.g. base64 JSON) and loops over sections—clever, but very different from the standard scene loop, so bugs and improvements don’t always apply to both.
- **Video Mode 3** is a separate world (Code2Video, different agent, different prompts). The “main” video quality discussion (below) applies to the **standard and scroll** modes; Video Mode 3 would need its own critique.

---

## 2. System Prompting: Critique

### 2.1 What’s Good

- **Role and style** are clear: “Elite Educational Content Architect”, “Khan Academy / 3Blue1Brown style”, “visual intuition first”, “minimal text”, “smooth transitions”.
- **Output format** is strict: JSON with `scenes` (or `sections` for scroll), each with `scene_title`, `script`, `manim_code`, `duration`. The prompt says “strictly valid JSON” and you use `response_format: { type: "json_object" }` and a second attempt with stricter instructions if parsing fails.
- **Concrete constraints** are spelled out:
  - No `manim_physics` / `manim_kodicourse`; use standard Manim + kodisc components.
  - Use `VGroup`, not `Group`; `SafeMathTex`/`SafeTex` with raw strings; no Unicode in LaTeX; `TwoColumnLayout` with `add_left`/`add_right`; `ProgramContainer(title=..., code=...)`; SlopeField `step_size` not `step`.
- **Anti-crash rules** are explicit: no `label=` on shapes, no `linestyle=`/`stroke=`; use `DashedLine`; graph axis ranges and `x_range` in `plot()`; layout management (“clear before add”, “sequential replacement”).
- **Examples** (quadratic scene, paraboloid 3D scene) are in the prompt. They show TwoColumnLayout, sequential text reveal, ValueTracker, camera moves—good for steering the model.
- **Language consistency** is enforced in the user block (all in `{lang}`).
- **Scene count**: “At least 12 scenes”, “12–18”, “no filler”, “each scene substantial and unique”.

### 2.2 What’s Problematic or Redundant

- **Length and repetition**: The main video system prompt is extremely long (hundreds of lines). Many rules are repeated (e.g. “use VGroup”, “no Group”, “TwoColumnLayout”, “no Unicode in LaTeX”) in several sections. Long prompts increase cost, latency, and the chance the model “forgets” a rule buried in the middle. A shorter, layered prompt (core rules + compact reference) would be easier to maintain and might perform better.
- **Conflicting pressure**: You ask for “3Blue1Brown level complexity” and “3–5 distinct animation techniques per scene” (ValueTracker, ReplacementTransform chains, LaggedStart, etc.). That’s ambitious for one LLM call per scene; many models will either ignore it and produce simple FadeIn-heavy code or produce code that then fails (e.g. complex LaTeX, 3D, or timing). So you get a mix of simple scenes that render and complex attempts that hit sanitization/fallbacks. The prompt doesn’t clearly separate “must have” (layout, safety, correctness) from “aspirational” (cinematic 3D, many techniques per scene).
- **Scroll prompt** is shorter and different (4–8 sections, `panel_center`, bullets, code_snippet). It doesn’t repeat the full “3B1B complexity” and graph/layout rules. So scroll mode is structurally simpler but also less aligned with the same “elite” bar as the main video prompt.
- **No explicit pacing/timing guidance**: You ask for `duration` per scene and you have TTS + pad-to-audio, but the prompt doesn’t say “one idea per 10–15 seconds” or “match wait() to narration beats”. So duration and `wait()` can be somewhat arbitrary relative to script length.
- **3D vs 2D**: The prompt explains 3D (ThreeDScene, camera, Safe3DSurface, etc.) in one block. Models often mix 2D and 3D in one scene or use 3D when 2D would suffice, and your sanitizer/fallbacks (e.g. “3D error → cairo renderer”) are good, but the prompt could more strongly say “prefer 2D unless the topic clearly needs 3D”.

### 2.3 Summary on Prompting

- **Strengths**: Clear role, format, constraints, examples, and safety rules; good graph and layout rules.
- **Weaknesses**: Too long and repetitive; “3B1B complexity” is underspecified and can encourage brittle code; scroll prompt is a different, lighter bar; timing/pacing and 2D-first could be clearer.

---

## 3. Is It “3 Blue 1 Brown / Khan Academy” Level?

### 3.1 Honest Assessment

**Short answer: not yet, but the system is aimed in that direction.**

- **3Blue1Brown** is characterized by: hand-crafted narrative, one idea per scene, very tight sync between voice and animation, custom visual metaphors, and minimal on-screen text. The **content** (script + visual design) is human-authored and highly deliberate.
- **Khan Academy** style is: clear structure, step-by-step, consistent layout (e.g. sidebar + main area), lots of diagrams and graphs, and a predictable “lesson” feel.

Your system:

- **Structure**: You get 12–18 scenes, two-column layout, and continuity instructions. That’s **structurally** in the right ballpark (progression, layout).
- **Content quality**: Fully LLM-generated scripts and Manim code. So:
  - **Narrative** is generic compared to 3B1B’s crafted storytelling.
  - **Visuals** are whatever the model emits—often correct but often simple (title + bullets + one graph) or broken and then “fixed” by sanitizers and fallbacks. You don’t get the kind of custom “one perfect animation per idea” that 3B1B does.
  - **Sync**: You force sync by TTS → pad video to audio length, so duration matches; but the **content** of the animation (what appears when) is not explicitly timed to sentence boundaries. So it’s “same length” rather than “same beat”.
- **Polish**: 3B1B has consistent color, typography, and pacing. You have layout and Safe* wrappers and color constants, but no high-level “style guide” that the LLM must follow (e.g. “one accent color per scene”, “titles in size X”). So polish is inconsistent.

So: **layout and intent** are 3B1B/Khan-like; **actual output** is “educational video with correct structure and safe rendering”, but not yet at 3B1B/Khan **content and polish** level. The gap is mainly in **content authorship** (human vs LLM) and **animation design** (hand-tuned vs generated + sanitized).

### 3.2 What Would Move You Closer

- **Human-authored scripts** (or at least human-edited) with clear “beats” (e.g. “at 0:00 show title, at 0:05 show formula, at 0:12 draw graph”).
- **Tighter sync**: Segment script by sentences/phrases, generate or select animation per segment, and align `wait()` and animation length to those segments.
- **Simpler but reliable animations**: Fewer “fancy” techniques per scene, more “one clear visual per idea” that always renders. Then gradually add complexity where the pipeline is stable.
- **Style constraints**: One or two accent colors, fixed title size, consistent use of TwoColumnLayout so every video feels like the same “show”.

---

## 4. Accuracy

### 4.1 Mathematical / Factual Accuracy

- **Scripts**: As with any LLM, scripts can contain minor errors, oversimplifications, or wrong emphasis. There is **no separate verification step** (e.g. “check math”, “check definitions”). So **content accuracy is only as good as the base model**.
- **Code**: The generated Manim code is often **syntactically and API-correct** after sanitization (colors, imports, VGroup, TwoColumnLayout, graph ranges). So **rendering accuracy** (does the scene run and show something sensible?) is high relative to raw LLM output, thanks to the many fixers and fallbacks.
- **Graphs**: Prompt rules (axis range, `x_range`, `np.clip`) reduce obviously wrong graphs. You don’t have symbolic checks (e.g. “is this the graph of the stated function?”), so **semantic** accuracy of “right graph for the script” is not guaranteed.

**Summary**: Rendering and layout accuracy are strong; mathematical and narrative accuracy are unverified and model-dependent.

### 4.2 Consistency and Robustness

- **Scene-to-scene**: Deduplication and “add more unique scenes” help. Still, the model can repeat ideas or drift in level (e.g. first scenes simple, later ones suddenly too hard). No explicit “difficulty curve” or “prerequisite” check.
- **Scroll**: One long scene with many sections; if one section’s code is bad, the whole scroll can break unless the scroll runner is defensive (e.g. try/except per section). The scroll code does have try/except around `exec`, which is good.
- **Fallbacks**: You have `_build_scene_code_simple`, retries with simplified code, and placeholder on total failure. So **availability** (something always plays) is high; **quality** of that “something” varies.

---

## 5. Layout, Structure, and “Best Way to Get the Best Videos”

### 5.1 Layout (Already in Place)

- Two-column: text left, visuals right.
- Title at top; content in the middle; optional bottom area.
- Use of `TwoColumnLayout`, `TitleBlock`, `ContentColumn`, `ExplainerPanel`, etc., is good; keeping these in the prompt and prelude is important.

**Recommendation**: Don’t add more layout options; instead, **narrow** the prompt to “always use this layout” and perhaps one optional “full-width visual” scene type for big diagrams.

### 5.2 Structure (Scenes and Narrative)

- 12–18 scenes, progressive (intro → basics → intermediate → advanced → applications), no repetition.
- Good. To improve:
  - **Outline first**: Optional first LLM call that returns only scene titles + one-line script summary; then a second call “fill in manim_code and script for these scenes”. That can improve continuity and reduce duplication.
  - **Per-scene duration**: Either derive from script length (e.g. ~150 wpm) or ask the model to “set duration to roughly script length in seconds”. Right now duration can be disconnected from script length.

### 5.3 Best Way to Get the Best Videos (Practical List)

1. **Prompt design**: Short, clear “must” rules at the top; one compact “component reference”; 2–3 full-scene examples. Drop or shorten repeated blocks.
2. **Topic choice**: Narrow topics (“derivative of x²”, “what is a limit”) produce more coherent 12-scene videos than (“all of calculus”). Prefer one concept per video.
3. **Language**: You already enforce one language per run; keeping that is important.
4. **Quality over complexity**: In the prompt, favor “one clear idea per scene, one clear visual, correct graph” over “use 3–5 advanced techniques per scene”. Then add techniques only where you have robust patterns (e.g. “ValueTracker for one parameter”).
5. **2D first**: Instruct “use 3D only when the topic clearly requires it (e.g. surfaces, 3D geometry)”. Reduces 3D-related failures and keeps most videos fast and stable.
6. **Validation**: Where possible, add light checks: e.g. “if scene mentions a formula, does the scene’s Manim code include that formula in SafeMathTex?”. Catching mismatches early improves perceived accuracy.
7. **Audio–visual sync**: Optionally split script into segments, assign segments to “beats,” and generate or trim animations to match. Even without that, “one idea per scene” plus “duration ≈ script length” gets you most of the way.
8. **Rendering**: Keep your current retry and fallback strategy; consider **caching** rendered scenes by (topic, scene index, code hash) to reuse work when only one scene changes.

---

## 6. Is It Too Complicated?

### 6.1 Yes, in These Ways

- **generate.py** is very large (thousands of lines). Video logic, scroll logic, LLM calls, JSON parsing, sanitization, rendering orchestration, TTS, muxing, and progress are all in one place. Hard to onboard, test, and change one mode without touching others.
- **Prelude** is huge and encodes a lot of “if the LLM does X, we fix it by Y” in one giant string. Maintenance and debugging are costly; some of this could live in the library and be imported instead of injected.
- **Many fix functions** (_fix_duplicate_parameters, _normalize_color_constants, _fix_tex_strings, _expand_create_on_containers, bracket balancing, etc.) are regex/string or AST-based. They interact in subtle ways and can have edge cases. A single “code preparation” layer with clear stages (parse → fix → validate) would be easier to reason about.
- **Three video modes** (standard, scroll, video_mode_3) with different data shapes and flows. Unifying “scene list + script + code” into one internal representation and then branching only at “render” and “output format” would simplify the mental model.

### 6.2 No, in These Ways

- The **idea** of the pipeline (LLM → structured scenes → sanitize → render → TTS → mux) is not complicated; it’s standard for “generate video from prompt”.
- **KodiscRenderer** has a clear API (render_scene, concat, pad, mux, get_media_duration). The prelude is big but the **usage** of the renderer is simple.
- **Fallbacks** (simple scene, placeholder) are understandable: “if all else fails, show something.”
- **Progress and async** are reasonable: one job, per-scene status, poll until done.

### 6.3 Recommendation

- **Keep** the overall pipeline and the “safe rendering” philosophy.
- **Simplify** by:
  - **Splitting** generate.py: e.g. `video_scenes.py` (LLM + parsing + scene list), `video_sanitize.py` (all fixers), `video_pipeline.py` (orchestration: scenes → render → TTS → mux). Routes stay thin.
  - **Shortening the system prompt** and moving “API reference” to a separate doc or few-shot block.
  - **Shrinking the prelude**: Move Safe* and layout classes to `kodisc_library` and inject only a small “bootstrap” (imports + config). That reduces duplication and keeps fixes in one place.
  - **Unifying** standard and scroll around “list of scenes/sections with script + code + duration”; only the **rendering** step (one scene vs one big scroll scene) and **output shape** (scenes vs scroll_panels) differ.

---

## 7. Summary Table

| Dimension              | Assessment |
|------------------------|-----------|
| **Architecture**       | Solid pipeline; too much in one file; prelude too large. |
| **System prompting**   | Strong on format, safety, layout; too long; complexity ask can backfire. |
| **3B1B / Khan level**  | Structure and intent: yes; content and polish: not yet (LLM + no style/sync enforcement). |
| **Accuracy**           | Rendering/layout: high; math/narrative: unverified, model-dependent. |
| **Layout/structure**   | Two-column and scene continuity are good; scroll diverges; could add outline-first. |
| **Best videos**        | Narrow topic, simpler animations, 2D-first, shorter prompt, optional outline + sync. |
| **Too complicated?**  | Yes: one giant route file, huge prelude, many ad-hoc fixers, three modes. No: pipeline idea and renderer API are fine. |

---

## 8. Recommended Next Steps (Priority Order)

1. **Shorten and structure the main video system prompt** (must-have rules → reference → 2–3 examples; drop repetition).
2. **Emphasize “one clear idea per scene” and “correct graph/formula” over “many techniques per scene”.**
3. **Split generate.py** into scene generation, sanitization, and pipeline modules.
4. **Move prelude content into kodisc_library** and inject a minimal bootstrap (or import the library) so fixes live in one place.
5. **Optional: outline-first** (titles + one-line script) then fill scenes; optional **segment-based sync** (script segments → animation beats).
6. **Remove or parameterize hardcoded paths** in the prelude (project root from env or discovery).
7. **Add lightweight content checks** where easy (e.g. “formula in script appears in code”) to catch obvious mismatches.

This should give you a clearer path to “best possible videos” without making the system even more complicated, and a more honest baseline relative to 3Blue1Brown and Khan Academy.
