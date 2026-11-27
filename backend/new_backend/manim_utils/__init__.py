"""
Backend utilities package.

This package contains shared utilities for Manim code generation and processing.
"""

# Import existing utilities from utils.py (avoiding circular import)
import sys
from pathlib import Path

# Add the parent directory to sys.path temporarily to import utils.py
parent_dir = Path(__file__).parent.parent
if str(parent_dir) not in sys.path:
    sys.path.insert(0, str(parent_dir))

from utils import (
    normalize_chat_latex,
    create_success_response,
    create_error_response,
    get_user_id,
    maybe_build_datetime_response
)

# Import new utilities from submodules
from .code_sanitizers import (
    strip_code_fences,
    normalize_color_constants,
    fix_assignment_in_condition,
    auto_balance_brackets,
    fix_duplicate_parameters,
    fix_camera_animation_api
)

from .layout_manager import optimize_scene_layout

from .manim_prelude import build_minimal_prelude, build_component_stubs

__all__ = [
    # Existing utilities (from utils.py)
    'normalize_chat_latex',
    'create_success_response',
    'create_error_response',
    'get_user_id',
    'maybe_build_datetime_response',
    
    # Code sanitizers
    'strip_code_fences',
    'normalize_color_constants', 
    'fix_assignment_in_condition',
    'auto_balance_brackets',
    'fix_duplicate_parameters',
    'fix_camera_animation_api',
    
    # Layout management
    'optimize_scene_layout',
    
    # Prelude generation
    'build_minimal_prelude',
    'build_component_stubs'
]
