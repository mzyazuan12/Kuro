"""
Video Quality Settings for Manim Renderer

This module contains optimized settings to produce clean, non-overlapping
educational videos with proper LaTeX rendering.
"""

# Scene Layout Settings
SCENE_LAYOUT = {
    "title_position": "UP",
    "title_buff": 0.6,
    "title_font_size": 48,
    
    "content_position": "ORIGIN",
    "content_max_items": 3,
    "content_spacing": 0.5,
    
    "caption_position": "DOWN", 
    "caption_buff": 0.6,
    "caption_font_size": 28,
    
    "frame_margins": {
        "horizontal": 1.0,
        "vertical": 0.6
    }
}

# Animation Timing Settings  
ANIMATION_TIMING = {
    "default_run_time": 0.8,
    "fade_in_time": 0.5,
    "write_time": 1.0,
    "wait_between": 0.3,
    "scene_transition": 0.5,
    "max_simultaneous_objects": 3
}

# LaTeX Settings
LATEX_SETTINGS = {
    "preferred_engine": "xelatex",  # Better Unicode support
    "fallback_to_text": True,
    "default_font_size": 40,
    "math_font_size": 46,
    "always_use_raw_strings": True,
    "max_compile_time": 10  # seconds
}

# Color Settings (Force visibility)
COLOR_SETTINGS = {
    "text_color": "WHITE",
    "math_color": "WHITE", 
    "title_color": "WHITE",
    "caption_color": "GREY_A",
    "background_color": "#000000",
    "never_white_background": True
}

# Quality Control
QUALITY_CONTROL = {
    "max_scenes": 12,
    "min_scenes": 8,
    "max_objects_per_scene": 4,
    "enforce_positioning": True,
    "prevent_overlaps": True,
    "validate_before_render": True
}

# LLM Prompt Configuration
LLM_PROMPT_CONFIG = {
    "temperature": 0.3,
    "max_retries": 2,
    "prefer_simple_scenes": True,
    "enforce_layout_rules": True,
    "max_code_complexity": "medium"
}

# Renderer Optimization
RENDERER_OPTIMIZATION = {
    "cache_scenes": True,
    "parallel_audio_generation": True, 
    "optimize_3d_rendering": True,
    "surface_resolution": 8,
    "disable_complex_transforms": True,
    "prefer_2d_over_3d": True
}

def get_env_overrides():
    """Get environment variable overrides for video settings."""
    import os
    
    return {
        "KODISC_SPEED": os.getenv("KODISC_SPEED", "1.2"),
        "KODISC_WAIT_SPEED": os.getenv("KODISC_WAIT_SPEED", "1.2"),
        "KODISC_MIN_RUN": os.getenv("KODISC_MIN_RUN", "0.3"),
        "KODISC_MAX_RUN": os.getenv("KODISC_MAX_RUN", "1.2"),
        "KODISC_3D_QUALITY": "low",
        "KODISC_SURFACE_RES": "8",
        "KODISC_CROSSFADE_MS": "0",
        "KODISC_AUTOWAIT": "0",
        "KODISC_COMPACT": "0",
        "KODISC_GRID": "0"
    }

def apply_quality_settings():
    """Apply all quality settings to the environment."""
    import os
    
    env_overrides = get_env_overrides()
    for key, value in env_overrides.items():
        os.environ[key] = value
    
    return True
