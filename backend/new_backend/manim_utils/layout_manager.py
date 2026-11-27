"""
Layout management utilities for Manim scene composition.

This module provides utilities to ensure mobjects are properly positioned
within the frame bounds and don't overlap with each other.
"""

import re
import logging

logger = logging.getLogger(__name__)


# Frame dimensions for standard Manim scenes
FRAME_WIDTH = 14.22
FRAME_HEIGHT = 8.0
SAFE_MARGIN = 0.5  # Keep this much distance from edges


def inject_layout_management(code: str) -> str:
    """
    Inject layout management helpers into scene code to prevent overlaps and out-of-bounds placement.
    
    This adds helper functions that automatically position elements in safe zones.
    """
    try:
        layout_helpers = '''
# Layout management helpers
def safe_position(mobject, target_pos=None, edge=None):
    """Position mobject safely within frame bounds."""
    try:
        if edge:
            mobject.to_edge(edge, buff=0.5)
        elif target_pos:
            # Ensure position is within safe bounds
            x, y, z = target_pos
            max_x = (14.22 / 2) - 1.0  # Safe X boundary
            max_y = (8.0 / 2) - 0.8    # Safe Y boundary
            x = max(-max_x, min(max_x, x))
            y = max(-max_y, min(max_y, y))
            mobject.move_to([x, y, z])
        return mobject
    except Exception:
        return mobject

def auto_arrange_mobjects(*mobjects, direction=DOWN, buff=0.5):
    """Arrange multiple mobjects with safe spacing."""
    try:
        group = VGroup(*mobjects)
        group.arrange(direction, buff=buff)
        # Scale down if too large for frame
        if group.height > 7.0:
            group.scale(7.0 / group.height)
        if group.width > 13.0:
            group.scale(13.0 / group.width)
        return group
    except Exception:
        return VGroup(*mobjects)

def create_two_column_layout(left_content, right_content, buff=1.0):
    """Create a safe two-column layout."""
    try:
        left_content.scale(0.8)
        right_content.scale(0.8)
        left_content.to_edge(LEFT, buff=0.8)
        right_content.to_edge(RIGHT, buff=0.8)
        return VGroup(left_content, right_content)
    except Exception:
        return VGroup(left_content, right_content)
'''
        
        # Inject after imports but before class definition
        lines = code.split('\n')
        insert_idx = 0
        for i, line in enumerate(lines):
            if line.strip().startswith('class ') and '(Scene)' in line or '(ThreeDScene)' in line:
                insert_idx = i
                break
        
        if insert_idx > 0:
            lines.insert(insert_idx, layout_helpers)
            return '\n'.join(lines)
        
        return code
    except Exception:
        logger.warning("Failed to inject layout management")
        return code


def fix_out_of_bounds_positioning(code: str) -> str:
    """
    Fix common patterns that cause elements to render outside the visible frame.
    """
    try:
        s = code
        
        # Fix overly large shift values
        s = re.sub(r'\.shift\((UP|DOWN|LEFT|RIGHT)\s*\*\s*([5-9]|\d{2,})\)', 
                   r'.shift(\1 * 2.5)', s)
        
        # Fix direct move_to with extreme coordinates
        def fix_moveto(match):
            try:
                coords = match.group(1)
                # Extract numeric values
                nums = re.findall(r'-?\d+\.?\d*', coords)
                if len(nums) >= 2:
                    x = float(nums[0])
                    y = float(nums[1])
                    z = float(nums[2]) if len(nums) > 2 else 0
                    
                    # Clamp to safe bounds
                    x = max(-6.0, min(6.0, x))
                    y = max(-3.5, min(3.5, y))
                    
                    return f'.move_to([{x}, {y}, {z}])'
            except Exception:
                pass
            return match.group(0)
        
        s = re.sub(r'\.move_to\(\[([^\]]+)\]\)', fix_moveto, s)
        
        # Fix overly large scales
        s = re.sub(r'\.scale\(([5-9]|\d{2,}\.?\d*)\)', r'.scale(2.0)', s)
        
        return s
    except Exception:
        return code


def ensure_no_overlap(code: str) -> str:
    """
    Analyze code for potential overlaps and add spacing where needed.
    """
    try:
        s = code
        
        # If multiple elements use .to_edge(UP), space them out
        up_edge_pattern = r'(\w+)\.to_edge\(UP\)'
        up_edge_vars = re.findall(up_edge_pattern, s)
        
        if len(up_edge_vars) > 1:
            # Add shift to subsequent items
            for i, var in enumerate(up_edge_vars[1:], 1):
                replacement = f'{var}.to_edge(UP).shift(DOWN * {i * 0.8})'
                s = s.replace(f'{var}.to_edge(UP)', replacement, 1)
        
        # Similar for other edges
        for edge in ['DOWN', 'LEFT', 'RIGHT']:
            edge_pattern = rf'(\w+)\.to_edge\({edge}\)'
            edge_vars = re.findall(edge_pattern, s)
            
            if len(edge_vars) > 1:
                shift_dir = {'DOWN': 'UP', 'LEFT': 'RIGHT', 'RIGHT': 'LEFT'}.get(edge, 'UP')
                for i, var in enumerate(edge_vars[1:], 1):
                    replacement = f'{var}.to_edge({edge}).shift({shift_dir} * {i * 0.8})'
                    s = s.replace(f'{var}.to_edge({edge})', replacement, 1)
        
        return s
    except Exception:
        return code


def optimize_scene_layout(code: str) -> str:
    """
    Apply all layout optimizations to ensure clean, visible scene composition.
    """
    code = inject_layout_management(code)
    code = fix_out_of_bounds_positioning(code)
    code = ensure_no_overlap(code)
    return code

