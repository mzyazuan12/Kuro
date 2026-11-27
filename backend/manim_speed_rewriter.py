#!/usr/bin/env python3
"""
Manim Speed Rewriter - AST-based code transformation for fast animations

This module automatically:
1. Clamps self.wait(...) calls to maximum duration
2. Adds run_time to self.play(...) calls when missing
3. Ensures ambient camera rotations are properly stopped
4. Optimizes animation timing for quick rendering
"""

import ast
import sys
from typing import Any, Optional

# Speed optimization constants
MAX_PLAY = 2
MAX_WAIT = 3
FAST_RT = 2
TURN_RT = 2

class SpeedClamp(ast.NodeTransformer):
    """AST transformer that optimizes Manim animation timing for speed."""
    
    def __init__(self):
        super().__init__()
        self.has_ambient_rotation = False
        self.ambient_rotation_stopped = False
    
    def visit_Call(self, node: ast.Call) -> ast.Call:
        """Transform function calls to optimize timing."""
        self.generic_visit(node)
        
        # Handle self.wait(...) calls
        if self._is_method_call(node, "wait"):
            self._clamp_wait_duration(node)
        
        # Handle self.play(...) calls
        elif self._is_method_call(node, "play"):
            self._ensure_play_run_time(node)
        
        # Track ambient camera rotation calls
        elif self._is_method_call(node, "begin_ambient_camera_rotation"):
            self.has_ambient_rotation = True
            self._optimize_ambient_rotation(node)
        
        elif self._is_method_call(node, "stop_ambient_camera_rotation"):
            self.ambient_rotation_stopped = True
        
        # Handle camera movement calls
        elif self._is_method_call(node, "move_camera") or self._is_method_call(node, "set_camera_orientation"):
            self._ensure_camera_run_time(node)
        
        return node
    
    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.FunctionDef:
        """Process function definitions, especially construct methods."""
        self.generic_visit(node)
        
        # If this is a construct method with ambient rotation, ensure it's stopped
        if node.name == "construct" and self.has_ambient_rotation and not self.ambient_rotation_stopped:
            self._add_stop_ambient_rotation(node)
        
        return node
    
    def _is_method_call(self, node: ast.Call, method_name: str) -> bool:
        """Check if a call is a method call with the given name."""
        return (
            isinstance(node.func, ast.Attribute) and 
            node.func.attr == method_name
        )
    
    def _clamp_wait_duration(self, node: ast.Call) -> None:
        """Clamp wait duration to maximum allowed time."""
        # Handle positional duration argument
        if node.args:
            original_duration = node.args[0]
            clamped_value = self._get_clamped_constant(original_duration, MAX_WAIT)
            node.args[0] = ast.copy_location(
                ast.Constant(value=clamped_value), 
                original_duration
            )
        
        # Handle keyword duration arguments
        for kw in node.keywords or []:
            if kw.arg in ("duration", "time"):
                clamped_value = self._get_clamped_constant(kw.value, MAX_WAIT)
                kw.value = ast.copy_location(
                    ast.Constant(value=clamped_value), 
                    kw.value
                )
    
    def _ensure_play_run_time(self, node: ast.Call) -> None:
        """Ensure play calls have appropriate run_time."""
        # Check if run_time is already specified
        has_run_time = any(kw.arg == "run_time" for kw in (node.keywords or []))
        has_slow_flag = any(kw.arg == "SLOW" for kw in (node.keywords or []))
        
        if not has_run_time and not has_slow_flag:
            # Add default run_time
            if node.keywords is None:
                node.keywords = []
            node.keywords.append(
                ast.keyword(arg="run_time", value=ast.Constant(value=FAST_RT))
            )
        elif has_run_time and not has_slow_flag:
            # Clamp existing run_time
            for kw in node.keywords:
                if kw.arg == "run_time":
                    clamped_value = self._get_clamped_constant(kw.value, MAX_PLAY)
                    kw.value = ast.Constant(value=clamped_value)
    
    def _ensure_camera_run_time(self, node: ast.Call) -> None:
        """Ensure camera movement calls have appropriate run_time."""
        has_run_time = any(kw.arg == "run_time" for kw in (node.keywords or []))
        
        if not has_run_time:
            if node.keywords is None:
                node.keywords = []
            node.keywords.append(
                ast.keyword(arg="run_time", value=ast.Constant(value=TURN_RT))
            )
    
    def _optimize_ambient_rotation(self, node: ast.Call) -> None:
        """Optimize ambient camera rotation settings."""
        # Ensure reasonable rotation rate
        has_rate = any(kw.arg == "rate" for kw in (node.keywords or []))
        
        if not has_rate:
            if node.keywords is None:
                node.keywords = []
            node.keywords.append(
                ast.keyword(arg="rate", value=ast.Constant(value=0.6))
            )
    
    def _add_stop_ambient_rotation(self, construct_node: ast.FunctionDef) -> None:
        """Add stop_ambient_camera_rotation call at the end of construct method."""
        # Create the stop call
        stop_call = ast.Expr(
            value=ast.Call(
                func=ast.Attribute(
                    value=ast.Name(id="self", ctx=ast.Load()),
                    attr="stop_ambient_camera_rotation",
                    ctx=ast.Load()
                ),
                args=[],
                keywords=[]
            )
        )
        
        # Add to the end of the function body
        construct_node.body.append(stop_call)
    
    def _get_clamped_constant(self, expr: ast.AST, max_value: float) -> float:
        """Extract and clamp a constant value from an AST expression."""
        if isinstance(expr, ast.Constant) and isinstance(expr.value, (int, float)):
            return min(float(expr.value), max_value)
        elif isinstance(expr, ast.Num):  # Python < 3.8 compatibility
            return min(float(expr.n), max_value)
        else:
            # For dynamic expressions, use the fast default
            return min(FAST_RT, max_value)

def rewrite_for_speed(source_code: str) -> str:
    """Rewrite Manim source code for optimized animation speed."""
    try:
        # Parse the source code
        tree = ast.parse(source_code)
        
        # Apply speed optimizations
        transformer = SpeedClamp()
        optimized_tree = transformer.visit(tree)
        
        # Fix missing locations
        ast.fix_missing_locations(optimized_tree)
        
        # Convert back to source code
        return ast.unparse(optimized_tree)
    
    except Exception as e:
        # If AST transformation fails, return original code
        print(f"Warning: Speed optimization failed: {e}", file=sys.stderr)
        return source_code

def main():
    """Command-line interface for the speed rewriter."""
    if len(sys.argv) > 1:
        # Read from file
        with open(sys.argv[1], 'r', encoding='utf-8') as f:
            source = f.read()
    else:
        # Read from stdin
        source = sys.stdin.read()
    
    # Apply speed optimizations
    optimized = rewrite_for_speed(source)
    
    # Output the result
    print(optimized)

if __name__ == "__main__":
    main()