# Backend Utilities

## Overview
This directory contains shared utilities used across the Manim code generation backend.

## Modules

### `code_sanitizers.py`
Clean up and fix common issues in LLM-generated Manim code.

**Usage**:
```python
from backend.new_backend.utils.code_sanitizers import (
    strip_code_fences,
    normalize_color_constants,
    fix_assignment_in_condition,
    auto_balance_brackets,
    fix_duplicate_parameters,
    fix_camera_animation_api
)

# Clean up code
code = strip_code_fences(llm_output)
code = normalize_color_constants(code)
code = fix_assignment_in_condition(code)
code = auto_balance_brackets(code)
code = fix_duplicate_parameters(code)
code = fix_camera_animation_api(code)
```

### `layout_manager.py`
Prevent layout issues in generated scenes (overlaps, out-of-bounds elements).

**Usage**:
```python
from backend.new_backend.utils.layout_manager import optimize_scene_layout

# Optimize layout automatically
optimized_code = optimize_scene_layout(scene_code)
```

**What it fixes**:
- Elements positioned outside the visible frame
- Multiple elements overlapping each other
- Overly large scales and shifts
- Insufficient spacing between elements

### `manim_prelude.py`
Generate minimal, efficient preludes for Manim scenes.

**Usage**:
```python
from backend.new_backend.utils.manim_prelude import build_minimal_prelude, build_component_stubs

# Generate prelude
prelude = build_minimal_prelude(
    bg_color="#FFFFFF",
    transparent=False,
    language="en",
    latex_available=True
)

# Add component stubs if needed
stubs = build_component_stubs()
full_prelude = prelude + stubs
```

## Integration Example

```python
from backend.new_backend.utils.code_sanitizers import (
    strip_code_fences, normalize_color_constants, auto_balance_brackets
)
from backend.new_backend.utils.layout_manager import optimize_scene_layout

def process_llm_output(raw_code: str) -> str:
    """Complete code processing pipeline."""
    # Strip markdown fences
    code = strip_code_fences(raw_code)
    
    # Fix color constants
    code = normalize_color_constants(code)
    
    # Balance brackets
    code = auto_balance_brackets(code)
    
    # Optimize layout
    code = optimize_scene_layout(code)
    
    return code
```

## Testing

Run tests for the utilities:
```bash
pytest backend/new_backend/tests/test_utils.py
```

## Benefits

- **Single Source of Truth**: No duplicate code across modules
- **Automatic Layout**: Prevents common positioning issues
- **Cleaner Code**: Simplified preludes and better organization
- **Easier Maintenance**: Updates in one place affect all consumers

