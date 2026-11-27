# Enhanced Scene Generation Specification

## Overview
This specification outlines the improvements needed to enhance the Manim video generation system with increased scene count, optimized TTS scripts, and better content density management.

## Current State Analysis

### Current Limitations
1. **Scene Count**: Limited to 4-8 scenes (lines 1188, 1348-1349 in generate.py)
2. **TTS Script Length**: 5-7 full sentences per scene (line 1222) - too verbose
3. **Content Density**: Basic overlap prevention but no content replacement system
4. **Total Duration**: Capped at ≤240s (line 1188)

### Current System Prompt Constraints
- Script per scene: 5–7 full sentences with clear key points
- Target 15–25 seconds per scene
- 4–7 scenes total (≤ 240s)

## Required Improvements

### 1. Increase Scene Count to 10-15

#### Changes Required:
```python
# Current: 4-7 scenes total (≤ 240s)
# New: 10-15 scenes total (≤ 450s)

# Update system prompt constraints:
- 10–15 scenes total (≤ 450s)
- Target 10–15 seconds per scene for faster pacing
- Script per scene: 2–3 concise sentences with key points
```

#### Implementation:
- **File**: `backend/new_backend/routes/generate.py`
- **Lines to modify**: 1188, 1334-1354
- **New logic**:
  ```python
  # 1.1) Ensure 10–15 scenes. If <10, request additional scenes.
  if len(structured_scenes) < 10 and os.getenv("OPENROUTER_API_KEY"):
      # Request additional scenes
  # Cap to 15 scenes
  if len(structured_scenes) > 15:
      structured_scenes = structured_scenes[:15]
  # Ensure at least 10 scenes by duplicating/expanding if needed
  ```

### 2. Reduce TTS Script Length

#### Current Issues:
- 5-7 full sentences per scene creates long, verbose narration
- TTS tempo is already increased (1.25x) but scripts are still too long
- Target duration of 15-25 seconds per scene is too long for 10-15 scenes

#### New TTS Requirements:
```python
# Script per scene: 2–3 concise sentences with key points
# Target 10–15 seconds per scene for faster pacing
# Maximum 40 words per script
```

#### Implementation:
- **Script Sanitization Enhancement**:
  ```python
  def _sanitize_script_text_concise(txt: str) -> str:
      # Remove verbose phrases
      t = re.sub(r"here( is|'s) the|let me|now we will|as we can see", " ", t, flags=re.I)
      t = re.sub(r"in this scene|in this example|let's look at", " ", t, flags=re.I)
      # Truncate to max 40 words
      words = t.split()
      if len(words) > 40:
          t = " ".join(words[:40]) + "..."
      return t.strip()
  ```

### 3. Increase Content Density with Overlap Prevention

#### Enhanced Layout Management:
```python
def _enhanced_layout_management(code: str) -> str:
    """Advanced layout management with content density optimization"""
    
    # 1. Dynamic content zones
    zones = {
        'title': 'top 20%',
        'main_content': 'middle 60%', 
        'supporting': 'bottom 20%'
    }
    
    # 2. Content density scoring
    def calculate_content_density(code):
        # Count meaningful visual elements
        visuals = len(re.findall(r'(Axes|MathTex|Text|Graph|Surface|Card)', code))
        return visuals
    
    # 3. Smart positioning with buffering
    def optimize_positions(code):
        # Ensure minimum 0.3 units between all elements
        # Use grid-based positioning for multiple objects
        # Implement automatic content replacement if space insufficient
        pass
```

#### Content Replacement System:
```python
def _implement_content_replacement(code: str) -> str:
    """Replace less critical content when space is insufficient"""
    
    priority_order = [
        'title',           # Always keep
        'main_formula',    # Highest priority
        'key_visual',      # Primary diagram/plot
        'explanation_text', # Secondary text
        'decorative_elements' # Remove first if needed
    ]
    
    # If overlap detected, remove lowest priority content
    # Ensure minimum 3 meaningful elements per scene
```

### 4. System Prompt Updates

#### New System Prompt Structure:
```python
system_video = r"""You write clear, concise, 3Blue1Brown-style Manim lessons.

Return ONLY valid JSON: {"scenes": [{"scene_title": str, "script": str, "manim_code": str, "duration": int}]}
Hard rules:
- 10–15 scenes total (≤ 450s).
- Target 10–15 seconds per scene for faster pacing.
- Script per scene: 2–3 concise sentences, max 40 words.
- Exactly one Scene or ThreeDScene per scene.
- Code must run: correct imports, one construct(self), matched brackets/quotes.
- Prefer manim_kodisc components when helpful; avoid clutter and overlaps.
- CRITICAL: Write concise, punchy scripts with key points only.

Content Density Guidelines:
- Minimum 3 meaningful visual elements per scene
- Use dynamic positioning to prevent overlaps
- If space insufficient, prioritize: title > main_formula > key_visual > explanation
- Implement smart content replacement when needed

Layout Rules:
- Titles: Always use title.to_edge(UP, buff=0.3) for top positioning
- Main content: Use center positioning with smart spacing
- Multiple objects: Use VGroup().arrange(DOWN/RIGHT, buff=0.3)
- Minimum spacing: 0.3 units between all objects
- Use grid-based positioning for 4+ objects
"""
```

### 5. Performance Optimizations

#### Rendering Speed Improvements:
```python
# Enhanced speed settings for 10-15 scenes
os.environ.setdefault("KODISC_SPEED", "2.0")  # Increased from 1.8
os.environ.setdefault("KODISC_WAIT_SPEED", "2.0")
os.environ.setdefault("KODISC_MIN_RUN", "0.15")  # Reduced from 0.18
os.environ.setdefault("KODISC_MAX_RUN", "0.8")   # Reduced from 0.9

# TTS optimization
os.environ.setdefault("KODISC_TTS_ATEMPO", "1.4")  # Increased from 1.25
```

#### Memory Management:
```python
def _optimize_for_many_scenes():
    """Optimize memory usage for 10-15 scenes"""
    # Clear intermediate objects between scenes
    # Use lower resolution for non-critical elements
    # Implement scene-level caching
```

## Implementation Plan

### Phase 1: Core Changes
1. Update scene count limits (10-15 scenes)
2. Modify system prompts for concise scripts
3. Implement enhanced script sanitization

### Phase 2: Layout Enhancement  
1. Implement advanced layout management
2. Add content density scoring
3. Create content replacement system

### Phase 3: Performance Optimization
1. Optimize rendering settings for more scenes
2. Implement memory management improvements
3. Add scene-level caching

### Phase 4: Testing & Validation
1. Test with various topics and complexity levels
2. Validate TTS timing with shorter scripts
3. Ensure no content overlaps in 10-15 scene videos

## Expected Outcomes

### Benefits:
- **More comprehensive coverage**: 10-15 scenes allow deeper topic exploration
- **Better pacing**: Shorter, punchier scripts improve viewer engagement
- **Higher content density**: More meaningful visuals per minute
- **Professional quality**: Better layout management prevents amateur-looking overlaps

### Metrics:
- **Scene count**: 10-15 scenes (vs current 4-8)
- **Script length**: 2-3 sentences, max 40 words (vs current 5-7 sentences)
- **Scene duration**: 10-15 seconds (vs current 15-25 seconds)
- **Total duration**: Up to 450s (vs current 240s)
- **Content density**: Minimum 3 meaningful visuals per scene

## Risk Mitigation

### Potential Issues:
1. **Longer total duration**: Mitigated by faster pacing and concise scripts
2. **Memory usage**: Addressed by scene-level optimization
3. **TTS timing**: Resolved by shorter scripts and increased tempo
4. **Content quality**: Prevented by maintaining minimum visual requirements

### Fallback Strategies:
- If scene generation fails, fallback to 8-10 scenes
- If TTS fails, use silence with scene timing
- If layout fails, use simplified positioning
- If performance issues, reduce to 10 scenes maximum
