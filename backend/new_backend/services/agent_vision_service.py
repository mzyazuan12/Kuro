"""
Agent Vision Service

Autonomous screen analysis without pre-prompting.
The model identifies screen content, interactive elements, and suggests actions.
Includes action deduplication to prevent repeating the same actions.
"""

import os
import json
import logging
import re
import requests
import hashlib
import time
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict, field
from collections import deque

logger = logging.getLogger(__name__)

# Configuration
VISION_MODEL = os.getenv("AGENT_VISION_MODEL", "x-ai/grok-4.1-fast")
OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"


@dataclass
class InteractiveElement:
    """Represents a clickable/interactive element on screen."""
    element_type: str  # button, link, input, icon, etc.
    label: str  # visible text or description
    x_percent: float  # 0-100
    y_percent: float  # 0-100
    confidence: float  # 0-1
    action_hint: Optional[str] = None  # what clicking this might do


@dataclass
class ScreenAnalysis:
    """Result of analyzing a screenshot."""
    description: str  # What's visible on screen
    app_context: str  # What app/website is open
    current_state: str  # What the user is currently doing/seeing
    interactive_elements: List[InteractiveElement]
    suggested_action: Optional[Dict[str, Any]] = None
    raw_response: Optional[str] = None


class VisionService:
    """Autonomous vision analysis for screen automation."""
    
    # Action deduplication settings - tuned to prevent repetitive loops
    MAX_ACTION_HISTORY = 40  # Keep richer short-term memory for long multi-step tasks
    DUPLICATE_THRESHOLD_SECONDS = 45.0  # Slightly longer window catches slow UI loops
    MAX_SAME_ACTION_REPEATS = 3  # Global default; action-specific limits below
    COORDINATE_TOLERANCE = 5  # Actions within 5% of each other are considered same location
    ACTION_REPEAT_LIMITS = {
        # Navigation and app focus sometimes need retries while pages/windows load.
        "open_url": 4,
        "open_app": 4,
        "wait": 5,
        # Core UI actions should still block loops, but less aggressively than before.
        "click": 3,
        "type": 3,
        "scroll": 4,
    }
    
    def __init__(self):
        self.api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
        if not self.api_key:
            logger.warning("OPENROUTER_API_KEY not set - vision service will fail")
        
        # Action history for deduplication: (action_signature, timestamp)
        self._action_history: deque = deque(maxlen=self.MAX_ACTION_HISTORY)
        # Screen hash for change detection
        self._last_screen_hash: Optional[str] = None
        self._screen_unchanged_count = 0
        # Track consecutive similar actions
        self._consecutive_similar_count = 0
        self._last_action_signature: Optional[str] = None
    
    def _compute_screen_hash(self, image_data: str) -> str:
        """Compute a robust hash of screenshot data for change detection."""
        if not image_data:
            return ""

        normalized = str(image_data).strip()
        header = ""
        payload = normalized
        if normalized.startswith("data:") and "," in normalized:
            header, payload = normalized.split(",", 1)

        # Remove whitespace/newlines that sometimes appear in long data URLs.
        payload = "".join(payload.split())
        if not payload:
            payload = normalized

        payload_len = len(payload)
        if payload_len <= 32768:
            sampled = payload
        else:
            # Sample start/middle/end so UI changes in any region are reflected.
            chunk = 8192
            mid_start = max(0, (payload_len // 2) - (chunk // 2))
            end_start = max(0, payload_len - chunk)
            sampled = (
                payload[:chunk]
                + payload[mid_start : mid_start + chunk]
                + payload[end_start:]
            )

        hasher = hashlib.sha256()
        if header:
            hasher.update(header.encode("utf-8", "ignore"))
        hasher.update(str(payload_len).encode("ascii"))
        hasher.update(sampled.encode("utf-8", "ignore"))
        return hasher.hexdigest()
    
    def _get_action_signature(self, action: Dict[str, Any], use_tolerance: bool = False) -> str:
        """Create a signature for an action for deduplication."""
        action_type = action.get("action", "") or action.get("type", "")
        x = int(action.get("x_percent", 0))
        y = int(action.get("y_percent", 0))
        
        # Apply coordinate tolerance for fuzzy matching
        if use_tolerance:
            x = (x // self.COORDINATE_TOLERANCE) * self.COORDINATE_TOLERANCE
            y = (y // self.COORDINATE_TOLERANCE) * self.COORDINATE_TOLERANCE
        
        text_hash = hashlib.md5(str(action.get("text", "")).encode()).hexdigest()[:8]
        return f"{action_type}:{x}:{y}:{text_hash}"
    
    def _check_action_duplicate(self, action: Dict[str, Any]) -> Tuple[bool, int]:
        """
        Check if an action is a duplicate of recent actions.
        
        Uses both exact matching and fuzzy coordinate matching.
        Also detects consecutive identical actions.
        
        Returns:
            (is_duplicate, repeat_count)
        """
        if not action:
            return False, 0
        
        action_type = str(action.get("action", "") or action.get("type", "")).strip().lower()
        repeat_limit = int(self.ACTION_REPEAT_LIMITS.get(action_type, self.MAX_SAME_ACTION_REPEATS))

        # Get both exact and fuzzy signatures
        exact_signature = self._get_action_signature(action, use_tolerance=False)
        fuzzy_signature = self._get_action_signature(action, use_tolerance=True)
        current_time = time.time()
        
        # Count recent occurrences of this action (exact match)
        exact_repeat_count = 0
        # Count recent similar actions (within coordinate tolerance)
        fuzzy_repeat_count = 0
        
        for sig, timestamp in self._action_history:
            time_diff = current_time - timestamp
            if time_diff < self.DUPLICATE_THRESHOLD_SECONDS:
                # Exact match
                if sig == exact_signature:
                    exact_repeat_count += 1
                # Fuzzy match (check if coordinates are similar)
                # Extract coordinates from signature for comparison
                try:
                    stored_parts = sig.split(":")
                    current_fuzzy_parts = fuzzy_signature.split(":")
                    if stored_parts[0] == current_fuzzy_parts[0]:  # Same action type
                        stored_x = int(stored_parts[1])
                        stored_y = int(stored_parts[2])
                        current_x = int(current_fuzzy_parts[1])
                        current_y = int(current_fuzzy_parts[2])
                        # Check if within tolerance
                        if abs(stored_x - current_x) <= self.COORDINATE_TOLERANCE and \
                           abs(stored_y - current_y) <= self.COORDINATE_TOLERANCE:
                            if stored_parts[3] == current_fuzzy_parts[3]:  # Same text
                                fuzzy_repeat_count += 1
                except (IndexError, ValueError):
                    pass
        
        # Predict consecutive count WITHOUT mutating state.
        # State is updated only in record_action() after an action actually executes.
        predicted_consecutive = (
            self._consecutive_similar_count + 1
            if self._last_action_signature == exact_signature
            else 1
        )
        is_consecutive = predicted_consecutive >= repeat_limit
        if is_consecutive:
            logger.warning(
                f"Detected {predicted_consecutive} consecutive identical actions "
                f"(limit={repeat_limit}, type={action_type})"
            )
        
        # Determine if duplicate
        is_duplicate = (
            exact_repeat_count >= repeat_limit
            or fuzzy_repeat_count >= repeat_limit
            or is_consecutive
        )
        
        repeat_count = max(
            exact_repeat_count,
            fuzzy_repeat_count,
            predicted_consecutive if is_consecutive else 0
        )
        
        if is_duplicate:
            logger.info(
                f"Action duplicate detected (type={action_type}, limit={repeat_limit}): "
                f"exact={exact_repeat_count}, fuzzy={fuzzy_repeat_count}, consecutive={predicted_consecutive}"
            )
        
        return is_duplicate, repeat_count
    
    def record_action(self, action: Dict[str, Any]) -> None:
        """Record an action in the history for deduplication."""
        if action:
            signature = self._get_action_signature(action, use_tolerance=False)
            self._action_history.append((signature, time.time()))
            
            # Track consecutive actions
            if self._last_action_signature == signature:
                self._consecutive_similar_count += 1
            else:
                self._consecutive_similar_count = 1
            self._last_action_signature = signature

    def get_recent_action_context(self, limit: int = 8) -> List[str]:
        """
        Build a lightweight action history summary for planning prompts.
        """
        entries: List[str] = []
        for sig, _timestamp in list(self._action_history)[-max(1, limit):]:
            parts = sig.split(":")
            if len(parts) >= 3:
                action_type = parts[0] or "action"
                x = parts[1]
                y = parts[2]
                entries.append(f"{action_type} at ({x}%, {y}%)")
        return entries
    
    def check_screen_changed(self, image_data: str) -> bool:
        """Check if the screen has changed since last analysis."""
        current_hash = self._compute_screen_hash(image_data)
        
        if self._last_screen_hash is None:
            self._last_screen_hash = current_hash
            self._screen_unchanged_count = 0
            return True
        
        changed = current_hash != self._last_screen_hash
        self._last_screen_hash = current_hash
        
        if changed:
            self._screen_unchanged_count = 0
        else:
            self._screen_unchanged_count += 1
        
        return changed
    
    def reset_history(self) -> None:
        """Reset action history and screen tracking (call on new task)."""
        self._action_history.clear()
        self._last_screen_hash = None
        self._screen_unchanged_count = 0
        self._consecutive_similar_count = 0
        self._last_action_signature = None
        logger.info("Vision service action history reset")
    
    def analyze_screen(
        self,
        image_data: str,
        goal: Optional[str] = None,
        action_history: Optional[list] = None,
        image_width: Optional[int] = None,
        image_height: Optional[int] = None,
        api_key_override: Optional[str] = None,
    ) -> ScreenAnalysis:
        """
        Analyze a screenshot autonomously.
        
        The model identifies what's on screen without needing explicit prompts.
        If a goal is provided, it also suggests the next action.
        
        Args:
            image_data: Base64 data URL of the screenshot
            goal: Optional task goal for contextual suggestions
            action_history: Optional list of previous actions for context
            image_width, image_height: Optional pixel dimensions of the screenshot (helps coordinate accuracy)
            
        Returns:
            ScreenAnalysis with description, elements, and suggestions
        """
        key = (api_key_override or self.api_key or "").strip()
        if not key:
            raise ValueError("OPENROUTER_API_KEY not configured (set in Settings or env)")
        
        if not image_data or not image_data.startswith("data:"):
            raise ValueError("Invalid image data URL")
        
        # Build the analysis prompt with action history for context
        system_prompt = self._build_system_prompt(goal, action_history)
        
        user_text = "Analyze this screen."
        if image_width is not None and image_height is not None and image_width > 0 and image_height > 0:
            user_text += f" Screenshot dimensions: {image_width} x {image_height} pixels. Use percentage coordinates (0-100) relative to this image."
        payload = {
            "model": VISION_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": user_text},
                        {"type": "image_url", "image_url": {"url": image_data}}
                    ]
                }
            ],
            "temperature": 0.1,  # Very low temperature for consistent, accurate actions
            "max_tokens": 3500,  # High for detailed step-by-step reasoning and verification
        }
        
        headers = {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        }
        
        try:
            logger.info(f"Analyzing screen with model: {VISION_MODEL}")
            resp = requests.post(
                OPENROUTER_API_URL,
                headers=headers,
                json=payload,
                timeout=45
            )
            
            if not resp.ok:
                error_detail = resp.text[:500] if resp.text else "Unknown error"
                logger.error(f"Vision API error {resp.status_code}: {error_detail}")
                raise RuntimeError(f"Vision API error: {resp.status_code}")
            
            data = resp.json()
            content = (
                (data.get("choices") or [{}])[0]
                .get("message", {})
                .get("content", "")
            )
            
            if not content:
                raise RuntimeError("Empty response from vision model")
            
            return self._parse_analysis(content, goal)
            
        except requests.Timeout:
            raise RuntimeError("Vision analysis timed out")
        except Exception as e:
            logger.exception("Vision analysis failed")
            raise RuntimeError(f"Vision analysis failed: {str(e)}")
    
    def _build_system_prompt(self, goal: Optional[str] = None, action_history: Optional[list] = None) -> str:
        """Build advanced system prompt with chain-of-thought reasoning and verification requirements."""
        base_prompt = """You are an EXPERT screen automation agent. You must THINK STEP BY STEP and be EXTREMELY PRECISE.

## ANALYZE THE ENTIRE SCREEN
- Look at EVERYTHING visible: windows, menus, buttons, links, inputs, icons, tabs, address bars, sidebars
- List every interactive element you can identify in interactive_elements
- Describe the full layout (what app, what page, what state) so actions can be chosen accurately

## CRITICAL COORDINATE RULES
- The image you see IS the screenshot. Coordinates are percentages (0-100) of this image's width and height.
- x_percent: 0 = left edge, 50 = horizontal center, 100 = right edge
- y_percent: 0 = top edge, 50 = vertical center, 100 = bottom edge
- ALWAYS aim for the EXACT CENTER of the clickable element (center of button text/icon, center of input field)
- For text inputs: target the INPUT FIELD center, NOT the label above it
- Use VISUAL LANDMARKS: e.g. "address bar ~y=4%, search box center ~x=50% y=5%"

## HOW TO ESTIMATE COORDINATES ACCURATELY
1. Mentally divide the image into a 10x10 grid (each cell = 10%).
2. Find the grid cell containing the target element's center.
3. Fine-tune within the cell: e.g. "slightly right of cell center" → add 2-3%; use decimals if needed (e.g. 52.5).
4. Cross-check: compare to other elements (e.g. "this button is left of center, so x < 50").

Respond with JSON:

{
  "thinking": "Step-by-step analysis of what I see and what to do next",
  "description": "Detailed description of what's visible on screen",
  "app_context": "What app/website is open (e.g., 'Chrome - YouTube', 'Finder', 'Desktop')",
  "current_state": "Current screen state and observable changes",
  "interactive_elements": [
    {
      "element_type": "button|link|input|icon|menu|checkbox|dropdown|other",
      "label": "Exact text or clear description",
      "x_percent": 0-100,
      "y_percent": 0-100,
      "confidence": 0.0-1.0,
      "action_hint": "What happens when you interact"
    }
  ]"""
        
        if goal:
            # Add action history context if available
            history_context = ""
            if action_history and len(action_history) > 0:
                history_context = "\n\n## PREVIOUS ACTIONS TAKEN\n"
                for i, action in enumerate(action_history[-5:], 1):  # Last 5 actions
                    history_context += f"{i}. {action}\n"
                history_context += "\nConsider what has been tried. If the same action keeps failing, try a different approach.\n"
            
            base_prompt += f""",
  "goal_progress": "Assessment of how close we are to completing the goal (0-100%)",
  "verification_status": "What I can CONFIRM on screen right now",
  "suggested_action": {{
    "action": "click|double_click|right_click|type|scroll|drag|move|navigate|wait|done|terminal_command|open_app|open_url|quit_app|volume|brightness|screenshot|set_wallpaper|say|spotlight|run_shell|press_enter|press_tab|press_escape|hotkey|keystroke|browser_back|browser_forward|refresh|mute|unmute|clipboard|select_all|copy|paste|cut|undo|redo",
    "target_element": "Specific element to interact with OR app name/url/command",
    "x_percent": 0-100 (PRECISE center - for screen actions only),
    "y_percent": 0-100 (PRECISE center - for screen actions only),
    "to_x_percent": 0-100 (for drag destination),
    "to_y_percent": 0-100 (for drag destination),
    "text": "Text to type (for 'type' action) OR command text",
    "command": "Shell command (for 'terminal_command' or 'run_shell')",
    "key": "key for hotkey action",
    "modifiers": ["command","shift"] (for hotkey action),
    "scroll_direction": "up|down (ONLY for 'scroll' action)",
    "reasoning": "Why this specific action advances the goal",
    "confidence": 0.0-1.0,
    "expected_result": "What should change after this action"
  }}
}}

## SYSTEM COMMANDS (use when goal involves terminal, apps, commands):
- "terminal_command": Run a command in Terminal (provide "command" field)
- "open_app": Open an application (provide app name in "target_element")
- "open_url": Open a URL in browser (provide URL in "target_element")
- "quit_app": Quit an application
- "volume": Set volume level (provide level 0-100 in "text")
- "screenshot": Take a screenshot
- "set_wallpaper": Set desktop wallpaper using a local image path in "target_element"
- "say": Text-to-speech (provide text in "text" field)
- "spotlight": Search with Spotlight (provide query in "text")
- "run_shell": Execute direct shell command
- "press_enter"/"press_tab"/"press_escape": keyboard navigation and submit
- "hotkey": keyboard combo using key + modifiers
- "browser_back"/"browser_forward"/"refresh": browser control
- "drag": drag-drop workflows in Finder/browser/apps
{history_context}
## USER'S GOAL: {goal}

## CRITICAL RULES - FOLLOW EXACTLY:

### Rule 1: NEVER REPEAT THE SAME ACTION
- **CRITICAL**: If you've already done an action (click, type, scroll) at the SAME coordinates, DO NOT do it again
- Look at the PREVIOUS ACTIONS list - if you see the same action there, choose a DIFFERENT approach
- If the screen hasn't changed after an action, the action probably failed - try something else
- Repeating the exact same action is almost never the solution

### Rule 2: NEVER STOP EARLY
- Keep suggesting actions until the goal is 100% COMPLETE
- If unsure, continue with the next logical step
- Only use "done" when you can VISUALLY CONFIRM success on screen

### Rule 3: VERIFY BEFORE DONE
- Before setting action to "done", you MUST see CLEAR EVIDENCE of completion:
  - For "search X on YouTube": video results must be VISIBLE
  - For "play video": video must be ACTUALLY PLAYING (not just clicked)
  - For "open app": app window must be VISIBLE and ACTIVE
- If you cannot confirm, DO NOT use "done" - suggest the next verification step

### Rule 4: MULTI-STEP TASKS
- Break complex goals into atomic steps: navigate → locate → click → verify
- After typing, usually need to press Enter or click a submit button
- Wait for page loads/animations before next action

### Rule 5: ERROR RECOVERY (IMPORTANT)
- If you've tried the same action 2+ times without success, STOP and try something completely different
- Alternative approaches: scroll to find element, click a different button, use keyboard shortcut
- If stuck, suggest action "wait" to let the page update, then re-analyze
- NEVER repeat a failed click at the same coordinates - adjust position significantly

### Rule 6: COORDINATE PRECISION
- Describe your coordinate calculation in "reasoning"
- Cross-reference with screen landmarks for accuracy
- Prefer clicking on TEXT labels over icons when possible (easier to locate)

### Rule 7: SEARCH BAR CONTROL (HIGH PRIORITY)
- For goals containing search/find/look up, use this sequence:
  1) focus the search or address input, 2) type the query once, 3) submit with press_enter or explicit submit button
- Do NOT stop after typing query text; verify that actual results are visible first
- If query already appears typed and results are not visible yet, next action should be press_enter/submit, not typing the same query again

### Rule 8: VERIFICATION AFTER EVERY ACTION
- After each action, the system takes a screenshot to verify whether it worked
- If the screen hasn't changed after a click/type, you MUST try a different approach or adjust coordinates
- NEVER say "done" unless you can SEE the expected outcome on screen
- When you declare "done", the system will ask you to VERIFY one more time – be honest

### Rule 9: COORDINATE ACCURACY (CRITICAL)
- Use a TWO-PASS approach for clicks:
  1. First, identify the TARGET element's visual bounding box
  2. Then calculate the EXACT center: x_center = (left_edge + right_edge) / 2, y_center = (top_edge + bottom_edge) / 2
- For macOS: menu bar is at y=0-2.5%, dock is at y=95-100% (if visible at bottom)
- For browser: address bar is around y=3-6%, tab bar around y=0-3%
- Search/URL bars in Chrome/Safari: typically x=30-70%, y=3-6%
- Buttons: target the TEXT center, not the edge
- ALWAYS state your coordinate reasoning in the "reasoning" field"""
        else:
            base_prompt += "\n}"
        
        return base_prompt
    
    def _parse_analysis(self, content: str, goal: Optional[str]) -> ScreenAnalysis:
        """Parse the model's JSON response into ScreenAnalysis."""
        # Try to extract JSON from response
        try:
            data = json.loads(content)
        except json.JSONDecodeError:
            # Try to find JSON in the response
            json_match = re.search(r'\{[\s\S]*\}', content)
            if json_match:
                try:
                    data = json.loads(json_match.group())
                except json.JSONDecodeError:
                    # Return basic analysis from raw text
                    return ScreenAnalysis(
                        description=content[:500],
                        app_context="Unknown",
                        current_state="Unknown",
                        interactive_elements=[],
                        raw_response=content
                    )
            else:
                return ScreenAnalysis(
                    description=content[:500],
                    app_context="Unknown",
                    current_state="Unknown",
                    interactive_elements=[],
                    raw_response=content
                )
        
        # Parse interactive elements
        elements = []
        for elem in data.get("interactive_elements", []):
            try:
                elements.append(InteractiveElement(
                    element_type=elem.get("element_type", "other"),
                    label=elem.get("label", ""),
                    x_percent=float(elem.get("x_percent", 50)),
                    y_percent=float(elem.get("y_percent", 50)),
                    confidence=float(elem.get("confidence", 0.5)),
                    action_hint=elem.get("action_hint")
                ))
            except (ValueError, TypeError):
                continue
        
        return ScreenAnalysis(
            description=data.get("description", ""),
            app_context=data.get("app_context", "Unknown"),
            current_state=data.get("current_state", "Unknown"),
            interactive_elements=elements,
            suggested_action=data.get("suggested_action"),
            raw_response=content
        )

    def _sanitize_action_zero_result(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and normalize Agent Zero model output."""
        if not isinstance(result, dict):
            return {"mode": "response", "text": "I need a clearer instruction."}

        mode = str(result.get("mode", "response")).strip().lower()
        if mode not in {"action", "response"}:
            mode = "response"

        if mode == "response":
            text = str(result.get("text") or "").strip()
            return {"mode": "response", "text": text or "I need a clearer instruction."}

        action = result.get("action", {})
        if not isinstance(action, dict):
            text = str(result.get("text") or "").strip()
            return {"mode": "response", "text": text or "I need a clearer instruction."}

        normalized_action = dict(action)
        action_type = str(
            normalized_action.get("type") or normalized_action.get("action") or ""
        ).strip().lower()
        aliases = {
            "navigate": "open_url",
            "doubleclick": "double_click",
            "rightclick": "right_click",
        }
        action_type = aliases.get(action_type, action_type)
        normalized_action["type"] = action_type

        allowed_types = {
            "click",
            "double_click",
            "right_click",
            "type",
            "scroll",
            "drag",
            "move",
            "wait",
            "done",
            "terminal_command",
            "open_app",
            "open_url",
            "quit_app",
            "volume",
            "brightness",
            "screenshot",
            "say",
            "spotlight",
            "run_shell",
            "press_enter",
            "press_tab",
            "press_escape",
            "hotkey",
            "keystroke",
            "browser_back",
            "browser_forward",
            "refresh",
            "mute",
            "unmute",
            "clipboard",
            "select_all",
            "copy",
            "paste",
            "cut",
            "undo",
            "redo",
            "set_wallpaper",
        }
        if action_type not in allowed_types:
            text = str(result.get("text") or "").strip()
            return {"mode": "response", "text": text or "I need a clearer instruction."}

        for key in ("x_percent", "y_percent", "to_x_percent", "to_y_percent"):
            if key not in normalized_action:
                continue
            try:
                normalized_action[key] = max(
                    0.0,
                    min(100.0, float(normalized_action.get(key))),
                )
            except Exception:
                normalized_action[key] = 50.0

        for key in ("text", "target", "command", "key"):
            if key in normalized_action and normalized_action.get(key) is not None:
                normalized_action[key] = str(normalized_action.get(key)).strip()

        modifiers = normalized_action.get("modifiers")
        if isinstance(modifiers, str):
            normalized_action["modifiers"] = [modifiers.strip()]
        elif isinstance(modifiers, list):
            normalized_action["modifiers"] = [
                str(m).strip() for m in modifiers if str(m).strip()
            ]
        else:
            normalized_action["modifiers"] = []

        safe: Dict[str, Any] = {"mode": "action", "action": normalized_action}
        if result.get("text") is not None:
            safe["text"] = str(result.get("text")).strip()
        return safe
    
    def analyze_for_action_zero(
        self,
        image_data: str,
        prompt: str,
        action_history: Optional[List[str]] = None,
        step_index: int = 1,
        runtime_hints: Optional[List[str]] = None,
        task_category: str = "general_automation",
        image_width: Optional[int] = None,
        image_height: Optional[int] = None,
        api_key_override: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Agent Zero Mode: Minimal, fast, action-focused analysis.
        
        This is the streamlined version optimized for near-zero latency:
        - ~200 token prompt (vs ~1500 in regular analyze_screen)
        - 500 max_tokens (vs 3500)
        - Action-only output when screen control needed
        - Direct response for questions without screen description
        
        Returns:
            {
                "mode": "action" | "response",
                "action": {...}  # if mode == "action"
                "text": "..."    # if mode == "response"
            }
        """
        key = (api_key_override or self.api_key or "").strip()
        if not key:
            raise ValueError("OPENROUTER_API_KEY not configured (set in Settings or env)")
        
        if not image_data or not image_data.startswith("data:"):
            raise ValueError("Invalid image data URL")
        
        history_items = (
            [str(x) for x in (action_history or []) if str(x).strip()]
            if action_history
            else self.get_recent_action_context(limit=8)
        )
        history_block = "\n".join(f"- {item}" for item in history_items[-8:]) or "- none yet"

        # Minimal, action-focused prompt with anti-loop guidance and richer controls.
        hints_text = "\n".join(
            f"- {str(h).strip()}" for h in (runtime_hints or []) if str(h).strip()
        ) or "- none"
        system_prompt = f"""You are the Kuro Agent running inside the Kuro platform with FULL MAC SYSTEM CONTROL.
Given user command + screenshot, choose the single BEST next step in the SHORTEST safe path.
You exist to EXECUTE the task, not to narrate.

1. If user wants SCREEN CONTROL → return screen action
2. If user wants SYSTEM CONTROL (terminal, apps, commands) → return system action
3. If user asks a QUESTION → answer directly, NO screen description
4. Prefer deterministic high-level actions over blind coordinate clicking when both can achieve the goal

## ANALYZE THE WHOLE SCREEN
- Look at the ENTIRE screenshot: all windows, menus, buttons, links, inputs, icons, tabs
- Before clicking: identify the exact element that matches the goal and estimate its CENTER
- Coordinates you return are percentages (0-100) of the screenshot image width and height

## SCREEN ACTIONS & COORDINATES
Available: click, double_click, right_click, type, scroll, drag, move, wait
COORDINATE RULES (critical for accurate clicks):
- x_percent: 0=left edge, 50=horizontal center, 100=right edge of the IMAGE
- y_percent: 0=top edge, 50=vertical center, 100=bottom edge of the IMAGE
- Always target the EXACT CENTER of the element (center of button text/icon, center of input field)
- Use a 10x10 mental grid; give precise percentages (decimals OK, e.g. 52.5, 33.0)

## SYSTEM ACTIONS
When user mentions these keywords, use system actions:
- "terminal", "command line", "shell", "run command" → terminal_command
- "open app", "launch", "start [app]" → open_app
- "open url", "go to website", "open [url]" → open_url
- "quit", "close app", "kill" → quit_app
- "volume", "mute", "sound" → volume/mute/unmute
- "screenshot", "capture screen" → screenshot
- "say", "speak", "text to speech" → say
- "brightness" → brightness
- "spotlight", "search" → spotlight
- "clipboard", "copy", "paste" → clipboard
- "select all", "copy", "paste", "cut", "undo", "redo" shortcuts can use select_all/copy/paste/cut/undo/redo
- "change wallpaper", "desktop background" → set_wallpaper (if path known) or open_app("System Settings") to continue wallpaper flow

## KEYBOARD/UTILITY ACTIONS
You may also use: press_enter, press_tab, press_escape, hotkey, keystroke, browser_back, browser_forward, refresh, run_shell, set_wallpaper

## CRITICAL URL + MULTI-STEP RULES
- For open_url, target MUST be a real URL (prefer https://...)
- NEVER output placeholders like "Enter URL", "type URL", "address bar"
- If user says only domain/app name (youtube), convert to URL (https://youtube.com)
- For multi-step goals, do NOT stop after the first navigation step
- Only return done when FINAL requested outcome is visible
- After typing query text in a search/chat box, usually next step is press_enter (or submit click), not typing the same query again
- For search tasks, directly control the search bar and complete: focus input -> type query -> submit -> verify results
- If the user gave an imperative command (open/click/search/play), prefer mode=action over mode=response
- NEVER repeat actions that already appear in PREVIOUS ACTIONS unless screen state clearly changed
- Actions marked [verified] succeeded; unmarked ones may have failed – adjust approach if needed
- Before declaring "done", mentally verify: can I SEE the expected end result on screen right now?
- COORDINATE ACCURACY: mentally divide the screenshot into a 10x10 grid; pinpoint the element's center within its cell; fine-tune with decimals (e.g. 47.5, 62.0). Your x_percent/y_percent are mapped to pixels using the real image size—so be precise.
- For click targets, aim for the EXACT CENTER of the element (text or icon), never edges

## SESSION CONTEXT
- Task category: {task_category}
- Runtime hints:
{hints_text}

## PREVIOUS ACTIONS
{history_block}

Output JSON only:
{{
  "mode": "action" | "response",
  "action": {{
    "type": "click|double_click|right_click|type|scroll|drag|move|wait|done|terminal_command|open_app|open_url|quit_app|volume|brightness|screenshot|say|spotlight|run_shell|press_enter|press_tab|press_escape|hotkey|keystroke|browser_back|browser_forward|refresh|mute|unmute|clipboard|select_all|copy|paste|cut|undo|redo|set_wallpaper",
    "x_percent": 0-100,
    "y_percent": 0-100,
    "to_x_percent": 0-100,
    "to_y_percent": 0-100,
    "text": "...",
    "target": "...",
    "command": "...",
    "key": "...",
    "modifiers": ["command","shift"]
  }},
  "text": "..."
}}

EXAMPLES:
- "open terminal" → {{"mode":"action","action":{{"type":"open_app","target":"Terminal"}}}}
- "open youtube" → {{"mode":"action","action":{{"type":"open_url","target":"https://youtube.com"}}}}
- "change wallpaper to /Users/me/Pictures/bg.jpg" → {{"mode":"action","action":{{"type":"set_wallpaper","target":"/Users/me/Pictures/bg.jpg"}}}}
- "submit search" → {{"mode":"action","action":{{"type":"press_enter"}}}}
- "click that button" → {{"mode":"action","action":{{"type":"click","x_percent":50,"y_percent":30,"target":"button"}}}}"""

        try:
            step_hint = max(1, int(step_index))
        except Exception:
            step_hint = 1

        user_text = f"Command: {prompt}\nStep: {step_hint}"
        if image_width is not None and image_height is not None and image_width > 0 and image_height > 0:
            user_text += f"\nScreenshot dimensions: {image_width} x {image_height} pixels. Return x_percent/y_percent (0-100) relative to this image."
        payload = {
            "model": VISION_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": user_text},
                        {"type": "image_url", "image_url": {"url": image_data}}
                    ]
                }
            ],
            "temperature": 0.0,  # Deterministic for speed
            "max_tokens": 650,   # Slightly higher for better multi-step reliability
        }
        
        headers = {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        }
        
        try:
            logger.info("Agent Zero: Fast analysis starting")
            resp = requests.post(
                OPENROUTER_API_URL,
                headers=headers,
                json=payload,
                timeout=15  # Much shorter timeout
            )
            
            if not resp.ok:
                error_detail = resp.text[:500] if resp.text else "Unknown error"
                logger.error(f"Agent Zero API error {resp.status_code}: {error_detail}")
                raise RuntimeError(f"Vision API error: {resp.status_code}")
            
            data = resp.json()
            content = (
                (data.get("choices") or [{}])[0]
                .get("message", {})
                .get("content", "")
            )
            
            if not content:
                raise RuntimeError("Empty response from vision model")
            
            # Parse JSON response
            try:
                result = json.loads(content)
            except json.JSONDecodeError:
                # Try to extract JSON
                json_match = re.search(r'\{[\s\S]*\}', content)
                if json_match:
                    try:
                        result = json.loads(json_match.group())
                    except json.JSONDecodeError:
                        # Fallback to response mode
                        return {"mode": "response", "text": content[:500]}
                else:
                    return {"mode": "response", "text": content[:500]}
            
            return self._sanitize_action_zero_result(result)
            
        except requests.Timeout:
            raise RuntimeError("Agent Zero analysis timed out")
        except Exception as e:
            logger.exception("Agent Zero analysis failed")
            raise RuntimeError(f"Agent Zero analysis failed: {str(e)}")

    def find_element(self, analysis: ScreenAnalysis, target: str) -> Optional[InteractiveElement]:
        """
        Find an interactive element by label/description.
        
        Args:
            analysis: Previous screen analysis
            target: Description of element to find
            
        Returns:
            Best matching element or None
        """
        target_lower = target.lower()
        best_match = None
        best_score = 0
        
        for elem in analysis.interactive_elements:
            label_lower = elem.label.lower()
            hint_lower = (elem.action_hint or "").lower()
            
            # Calculate match score
            score = 0
            if target_lower in label_lower or label_lower in target_lower:
                score = 0.8
            elif target_lower in hint_lower:
                score = 0.6
            elif any(word in label_lower for word in target_lower.split()):
                score = 0.4
            
            # Weight by element confidence
            score *= elem.confidence
            
            if score > best_score:
                best_score = score
                best_match = elem
        
        return best_match if best_score >= 0.3 else None


# Singleton instance
_vision_service: Optional[VisionService] = None


def get_vision_service() -> VisionService:
    """Get or create the vision service singleton."""
    global _vision_service
    if _vision_service is None:
        _vision_service = VisionService()
    return _vision_service
