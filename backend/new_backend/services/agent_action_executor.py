"""
Agent Action Executor

Clean action execution interface for click, type, scroll, and navigate actions.
Uses pyautogui for system-level automation.
"""

import os
import time
import logging
import subprocess
from typing import Dict, Any, Optional, Tuple
from dataclasses import dataclass

from .code_formatter import get_code_formatter, InstructionType

logger = logging.getLogger(__name__)


@dataclass
class ExecutionResult:
    """Result of executing an action."""
    success: bool
    action: str
    details: Dict[str, Any]
    error: Optional[str] = None


class ActionExecutor:
    """Executes actions on the screen using pyautogui."""
    
    def __init__(self):
        self._pyautogui = None
        self._quartz_available = False
        self._init_pyautogui()
    
    def _init_pyautogui(self):
        """Initialize pyautogui with safety settings."""
        try:
            import pyautogui
            pyautogui.FAILSAFE = True  # Move to corner to abort
            pyautogui.PAUSE = 0.02
            self._pyautogui = pyautogui
            logger.info("pyautogui initialized successfully")
        except ImportError:
            logger.warning("pyautogui not available - actions will be simulated")
        
        # Check for macOS Quartz
        try:
            from Quartz import CGWindowListCopyWindowInfo
            self._quartz_available = True
        except ImportError:
            logger.debug("Quartz not available for window detection")
    
    def get_screen_region(
        self,
        video_width: Optional[int] = None,
        video_height: Optional[int] = None,
        window_title: Optional[str] = None
    ) -> Tuple[int, int, int, int]:
        """
        Get the screen region being shared.
        
        Returns:
            (x, y, width, height) of the target region
        """
        if not self._pyautogui:
            return (0, 0, 1920, 1080)  # Default fallback
        
        screen_width, screen_height = self._pyautogui.size()
        
        # Default to full screen
        target = (0, 0, screen_width, screen_height)
        
        if self._quartz_available and (window_title or (video_width and video_height)):
            target = self._find_window_region(
                screen_width, screen_height,
                window_title, video_width, video_height
            )
        
        return target
    
    def _find_window_region(
        self,
        screen_width: int,
        screen_height: int,
        window_title: Optional[str],
        video_width: Optional[int],
        video_height: Optional[int]
    ) -> Tuple[int, int, int, int]:
        """Find the window region using macOS Quartz."""
        try:
            from Quartz import (
                CGWindowListCopyWindowInfo,
                kCGWindowListOptionOnScreenOnly,
                kCGNullWindowID,
                kCGWindowListExcludeDesktopElements
            )
            
            window_list = CGWindowListCopyWindowInfo(
                kCGWindowListOptionOnScreenOnly | kCGWindowListExcludeDesktopElements,
                kCGNullWindowID
            )
            
            if not window_list:
                return (0, 0, screen_width, screen_height)
            
            # Search for matching window
            for win in window_list:
                name = win.get('kCGWindowName', '') or ''
                owner = win.get('kCGWindowOwnerName', '') or ''
                bounds = win.get('kCGWindowBounds', {})
                
                if not bounds:
                    continue
                
                w = int(bounds.get('Width', 0))
                h = int(bounds.get('Height', 0))
                
                # Skip tiny windows
                if w < 100 or h < 100:
                    continue
                
                # Match by title
                if window_title:
                    if window_title.lower() in name.lower() or window_title.lower() in owner.lower():
                        return (
                            int(bounds.get('X', 0)),
                            int(bounds.get('Y', 0)),
                            w, h
                        )
                
                # Match by dimensions
                if video_width and video_height:
                    tolerance = 50
                    if (abs(w - video_width) < tolerance and abs(h - video_height) < tolerance):
                        return (
                            int(bounds.get('X', 0)),
                            int(bounds.get('Y', 0)),
                            w, h
                        )
                    # Check 2x for Retina
                    if (abs(w - video_width * 2) < tolerance and abs(h - video_height * 2) < tolerance):
                        return (
                            int(bounds.get('X', 0)),
                            int(bounds.get('Y', 0)),
                            w, h
                        )
            
        except Exception as e:
            logger.debug(f"Window detection failed: {e}")
        
        return (0, 0, screen_width, screen_height)
    
    def _paste_text(self, text: str) -> None:
        """Paste text using clipboard (for non-ASCII or complex text)."""
        process = subprocess.Popen(['pbcopy'], stdin=subprocess.PIPE)
        process.communicate(text.encode('utf-8'))
        self._pyautogui.hotkey('command', 'v')
        time.sleep(0.1)
    
    def _type_code(self, code: str, x: int, y: int, details: dict) -> 'ExecutionResult':
        """
        Type code with proper formatting.
        
        Handles:
        - Multi-line code with Enter keys
        - Indentation with spaces or tabs
        - Special characters
        - Slower, more reliable typing for code
        """
        formatter = get_code_formatter()
        instructions = formatter.format_for_typing(code)
        
        typed_chars = 0
        lines_typed = 0
        
        for inst in instructions:
            if inst.type == InstructionType.TEXT:
                if inst.interval_ms < 0:
                    # Use clipboard paste
                    self._paste_text(inst.value)
                else:
                    # Type character by character
                    if inst.value.isascii():
                        self._pyautogui.typewrite(inst.value, interval=inst.interval_ms / 1000)
                    else:
                        self._paste_text(inst.value)
                typed_chars += len(inst.value)
                
            elif inst.type == InstructionType.KEY:
                self._pyautogui.press(inst.value)
                if inst.value == "return":
                    lines_typed += 1
                    
            elif inst.type == InstructionType.KEY_COMBO:
                keys = inst.value.split('+')
                if len(keys) >= 2:
                    self._pyautogui.hotkey(*keys)
            
            if inst.delay_after_ms > 0:
                time.sleep(inst.delay_after_ms / 1000)
        
        details["typed_text"] = code[:100] + ("..." if len(code) > 100 else "")
        details["is_code"] = True
        details["code_stats"] = {
            "total_chars": len(code),
            "lines": code.count('\n') + 1,
            "typed_chars": typed_chars,
            "lines_typed": lines_typed
        }
        logger.info(f"Typed code: {typed_chars} chars, {lines_typed + 1} lines")
        
        return ExecutionResult(
            success=True,
            action="type",
            details=details
        )
    
    def execute(
        self,
        action: str,
        x_percent: float = 50,
        y_percent: float = 50,
        text: Optional[str] = None,
        scroll_direction: str = "down",
        scroll_amount: int = 3,
        video_width: Optional[int] = None,
        video_height: Optional[int] = None,
        window_title: Optional[str] = None,
        double_click: bool = False,
        to_x_percent: Optional[float] = None,
        to_y_percent: Optional[float] = None,
        screenshot_width: Optional[int] = None,
        screenshot_height: Optional[int] = None,
    ) -> ExecutionResult:
        """
        Execute an action on the screen.
        
        Args:
            action: click, type, scroll, move, right_click
            x_percent, y_percent: Position as percentage of the screenshot the model saw (0-100)
            text: Text to type (for type action)
            scroll_direction: up/down/left/right
            scroll_amount: Scroll clicks
            video_width, video_height: Dimensions of captured content (for window matching)
            window_title: Title of window being controlled
            double_click: Whether to double-click
            screenshot_width, screenshot_height: Pixel dimensions of the screenshot image that was
                analyzed by the vision model. When provided, percent coordinates are mapped from
                image space to screen space so clicks land accurately even when screenshot
                resolution differs from display (e.g. Retina, or frontend-scaled capture).
            
        Returns:
            ExecutionResult with success status and details
        """
        if not self._pyautogui:
            return ExecutionResult(
                success=False,
                action=action,
                details={},
                error="pyautogui not available"
            )
        
        try:
            # Get screen region (where we're targeting: full screen or matched window)
            region_x, region_y, region_w, region_h = self.get_screen_region(
                video_width, video_height, window_title
            )
            screen_width, screen_height = self._pyautogui.size()
            
            # Map percent (in screenshot image space) to screen pixels.
            # If we have the actual screenshot dimensions, use them so coordinates match what
            # the vision model saw (handles Retina 2x, frontend-scaled captures, etc.).
            if (
                screenshot_width is not None
                and screenshot_height is not None
                and screenshot_width > 0
                and screenshot_height > 0
            ):
                # Percent -> pixel in the image the model saw
                img_px = (x_percent / 100.0) * screenshot_width
                img_py = (y_percent / 100.0) * screenshot_height
                # Scale from image space to region (screen/window) space
                x_raw = region_x + img_px * (region_w / screenshot_width)
                y_raw = region_y + img_py * (region_h / screenshot_height)
            else:
                # Fallback: assume percent is relative to region
                x_raw = region_x + (x_percent / 100.0) * region_w
                y_raw = region_y + (y_percent / 100.0) * region_h
            
            x = max(0, min(int(round(x_raw)), screen_width - 1))
            y = max(0, min(int(round(y_raw)), screen_height - 1))
            
            details = {
                "x": x,
                "y": y,
                "x_percent": x_percent,
                "y_percent": y_percent,
                "region": {"x": region_x, "y": region_y, "w": region_w, "h": region_h}
            }
            if screenshot_width and screenshot_height:
                details["screenshot_size"] = (screenshot_width, screenshot_height)
            
            if action in ("click", "double_click"):
                self._pyautogui.moveTo(x, y, duration=0.06)
                time.sleep(0.015)
                if double_click or action == "double_click":
                    self._pyautogui.doubleClick()
                    details["click_type"] = "double"
                else:
                    self._pyautogui.click()
                    details["click_type"] = "single"
                logger.info(f"Clicked at ({x}, {y}) [precision: {x_percent:.1f}%, {y_percent:.1f}%]")
                
            elif action == "right_click":
                self._pyautogui.moveTo(x, y, duration=0.06)
                time.sleep(0.015)
                self._pyautogui.rightClick()
                logger.info(f"Right-clicked at ({x}, {y})")
                
            elif action == "move":
                self._pyautogui.moveTo(x, y, duration=0.06)
                logger.info(f"Moved to ({x}, {y})")
            
            elif action == "move_cursor_only":
                # Move cursor without any click - for visual verification
                self._pyautogui.moveTo(x, y, duration=0.15)
                details["purpose"] = "verification_positioning"
                logger.info(f"Verification: moved cursor to ({x}, {y})")
                
            elif action == "type":
                if not text:
                    return ExecutionResult(
                        success=False,
                        action=action,
                        details=details,
                        error="No text provided for type action"
                    )
                
                # Click to focus first if we have coordinates
                if x_percent != 50 or y_percent != 50:
                    self._pyautogui.moveTo(x, y, duration=0.05)
                    self._pyautogui.click()
                    time.sleep(0.06)
                
                # Check if this is code (multi-line or has indentation)
                formatter = get_code_formatter()
                if formatter.is_code(text):
                    return self._type_code(text, x, y, details)
                
                # Regular text typing
                if text.isascii():
                    self._pyautogui.typewrite(text, interval=0.012)
                else:
                    # For non-ASCII, use clipboard paste
                    self._paste_text(text)
                
                details["typed_text"] = text
                details["is_code"] = False
                logger.info(f"Typed: {text[:50]}{'...' if len(text) > 50 else ''}")
                
            elif action == "scroll":
                # Move to position first
                self._pyautogui.moveTo(x, y, duration=0.05)
                
                amount = int(scroll_amount)
                if scroll_direction == "up":
                    self._pyautogui.scroll(amount)
                elif scroll_direction == "down":
                    self._pyautogui.scroll(-amount)
                elif scroll_direction == "left":
                    self._pyautogui.hscroll(-amount)
                elif scroll_direction == "right":
                    self._pyautogui.hscroll(amount)
                
                details["scroll_direction"] = scroll_direction
                details["scroll_amount"] = amount
                logger.info(f"Scrolled {scroll_direction} by {amount}")

            elif action == "drag":
                # Drag from current point to target point (percent-based).
                end_x_percent = to_x_percent if to_x_percent is not None else x_percent
                end_y_percent = to_y_percent if to_y_percent is not None else y_percent
                if (
                    screenshot_width is not None
                    and screenshot_height is not None
                    and screenshot_width > 0
                    and screenshot_height > 0
                ):
                    to_img_px = (end_x_percent / 100.0) * screenshot_width
                    to_img_py = (end_y_percent / 100.0) * screenshot_height
                    to_x = region_x + to_img_px * (region_w / screenshot_width)
                    to_y = region_y + to_img_py * (region_h / screenshot_height)
                else:
                    to_x = region_x + (end_x_percent / 100.0) * region_w
                    to_y = region_y + (end_y_percent / 100.0) * region_h
                to_x = max(0, min(int(round(to_x)), screen_width - 1))
                to_y = max(0, min(int(round(to_y)), screen_height - 1))

                self._pyautogui.moveTo(x, y, duration=0.06)
                time.sleep(0.02)
                self._pyautogui.dragTo(to_x, to_y, duration=0.12, button="left")

                details["to_x"] = to_x
                details["to_y"] = to_y
                details["to_x_percent"] = end_x_percent
                details["to_y_percent"] = end_y_percent
                logger.info(f"Dragged from ({x}, {y}) to ({to_x}, {to_y})")
                
            else:
                return ExecutionResult(
                    success=False,
                    action=action,
                    details=details,
                    error=f"Unknown action type: {action}"
                )
            
            return ExecutionResult(
                success=True,
                action=action,
                details=details
            )
            
        except Exception as e:
            error_msg = str(e)
            if "FailSafe" in type(e).__name__:
                error_msg = "Failsafe triggered - mouse moved to corner"
            logger.exception(f"Action execution failed: {error_msg}")
            return ExecutionResult(
                success=False,
                action=action,
                details={},
                error=error_msg
            )


# Singleton instance
_action_executor: Optional[ActionExecutor] = None


def get_action_executor() -> ActionExecutor:
    """Get or create the action executor singleton."""
    global _action_executor
    if _action_executor is None:
        _action_executor = ActionExecutor()
    return _action_executor
