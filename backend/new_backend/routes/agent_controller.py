"""
Agent Controller Routes

Clean API for autonomous screen control.
Uses modular services for vision, task management, and action execution.
"""

from flask import Blueprint, request
from ..utils import create_success_response, create_error_response, get_user_id, get_openrouter_api_key
from ..services.agent_vision_service import get_vision_service
from ..services.agent_task_manager import get_task_manager, TaskState
from ..services.agent_action_executor import get_action_executor
from ..services.agent_verification_service import get_verification_service
from ..services.agent_progress_service import (
    progress_reset,
    progress_set_phase,
    progress_record_step,
    progress_add_screenshot,
    progress_mark_complete,
    progress_mark_error,
    progress_get,
    progress_clear,
    emergency_stop as _emergency_stop,
    emergency_stop_all as _emergency_stop_all,
    is_stopped as _is_stopped,
    clear_stop as _clear_stop,
)
import logging
import re
import time
from datetime import datetime
from typing import Dict, Any
from pathlib import Path

agent_bp = Blueprint("agent", __name__)
logger = logging.getLogger(__name__)


SYSTEM_ACTION_TYPES = {
    "terminal_command",
    "open_app",
    "open_url",
    "quit_app",
    "volume",
    "screenshot",
    "set_wallpaper",
    "say",
    "spotlight",
    "run_shell",
    "brightness",
    "clipboard",
    "mute",
    "unmute",
    "press_enter",
    "press_tab",
    "press_escape",
    "hotkey",
    "keystroke",
    "browser_back",
    "browser_forward",
    "refresh",
    "select_all",
    "copy",
    "paste",
    "cut",
    "undo",
    "redo",
}

_WALLPAPER_EXTENSIONS = ("png", "jpg", "jpeg", "heic", "heif", "webp", "bmp", "tiff")
_DEFAULT_WALLPAPER_PATHS = (
    "/System/Library/Desktop Pictures/Solar Gradients.heic",
    "/System/Library/Desktop Pictures/Sonoma Horizon.heic",
    "/System/Library/Desktop Pictures/Monterey Graphic.heic",
    "/System/Library/Desktop Pictures/Ventura Graphic.heic",
)


def _extract_url_from_text(text: str) -> str:
    if not text:
        return ""
    m = re.search(r"(https?://[^\s\"'<>]+)", text, flags=re.IGNORECASE)
    if m:
        return m.group(1).rstrip(".,)")
    d = re.search(
        r"\b([a-z0-9][a-z0-9-]*(?:\.[a-z0-9-]+)+(?:/[^\s\"'<>]*)?)\b",
        text,
        flags=re.IGNORECASE,
    )
    if d:
        candidate = d.group(1).rstrip(".,)")
        if "." in candidate and " " not in candidate:
            return f"https://{candidate}"
    return ""


def _normalize_open_url_target(target: str, fallback_text: str = "") -> str:
    t = (target or "").strip()
    fallback_url = _extract_url_from_text(fallback_text)
    if not t:
        return fallback_url
    lower = t.lower()
    if any(token in lower for token in (
        "enter url",
        "type url",
        "url",
        "website",
        "address bar",
        "search bar",
        "paste url",
    )):
        return fallback_url
    if t.startswith(("http://", "https://")):
        return t
    if "." in t and " " not in t and not t.startswith("/"):
        return f"https://{t}"
    return t


def _extract_wallpaper_path(text: str) -> str:
    if not text:
        return ""

    ext_pattern = "|".join(_WALLPAPER_EXTENSIONS)
    quoted = re.search(
        rf'["\']([^"\']+\.(?:{ext_pattern}))["\']',
        text,
        flags=re.IGNORECASE,
    )
    if quoted:
        return quoted.group(1).strip()

    # Match absolute paths and ~/ paths without requiring quotes.
    unquoted = re.search(
        rf"((?:~|/)[^\s\"']+\.(?:{ext_pattern}))",
        text,
        flags=re.IGNORECASE,
    )
    if unquoted:
        return unquoted.group(1).strip()
    return ""


def _resolve_wallpaper_target(target: str, fallback_text: str = "") -> str:
    candidates = []
    if target:
        candidates.append(target.strip())
        extracted = _extract_wallpaper_path(target)
        if extracted:
            candidates.append(extracted)
    extracted_from_prompt = _extract_wallpaper_path(fallback_text)
    if extracted_from_prompt:
        candidates.append(extracted_from_prompt)
    candidates.extend(_DEFAULT_WALLPAPER_PATHS)

    for raw in candidates:
        candidate = str(raw or "").strip()
        if not candidate:
            continue
        path = Path(candidate).expanduser()
        if path.exists() and path.is_file():
            return str(path)
    return ""


def _cmd_result_to_dict(cmd_result) -> dict:
    return {
        "success": bool(getattr(cmd_result, "success", False)),
        "output": getattr(cmd_result, "output", "") or "",
        "error": getattr(cmd_result, "error", None),
        "blocked": bool(getattr(cmd_result, "blocked", False)),
        "blocked_reason": getattr(cmd_result, "blocked_reason", None),
        "command_type": getattr(cmd_result, "command_type", ""),
    }


def _execute_agent_action(
    action_executor,
    action: Dict[str, Any],
    request_data: Dict[str, Any],
    fallback_text: str = "",
) -> tuple[bool, Dict[str, Any], str]:
    """
    Execute both system and screen actions using a unified path.
    Returns (executed, payload, category).
    """
    action_type = str(action.get("type") or action.get("action") or "").strip().lower()
    if action_type == "navigate":
        action_type = "open_url"
    action["type"] = action_type

    target = str(action.get("target") or action.get("target_element") or "").strip()
    text = str(action.get("text") or "").strip()
    command = str(action.get("command") or "").strip()

    if action_type == "wait":
        try:
            wait_seconds = float(action.get("wait_seconds", 0.6))
        except Exception:
            wait_seconds = 0.6
        wait_seconds = max(0.05, min(3.5, wait_seconds))
        time.sleep(wait_seconds)
        return True, {"success": True, "details": {"wait_seconds": wait_seconds}}, "screen"

    if action_type in SYSTEM_ACTION_TYPES:
        from ..services.mac_command_service import get_mac_command_service

        mac_service = get_mac_command_service()
        cmd_result = None

        if action_type == "open_app":
            if target:
                cmd_result = mac_service.open_app(target)
        elif action_type == "open_url":
            normalized_target = _normalize_open_url_target(target, fallback_text)
            if normalized_target:
                action["target"] = normalized_target
                cmd_result = mac_service.open_url(normalized_target)
        elif action_type == "quit_app":
            if target:
                cmd_result = mac_service.quit_app(target)
        elif action_type == "terminal_command":
            run_cmd = command or target or text
            if run_cmd:
                cmd_result = mac_service.terminal_run_command(run_cmd)
        elif action_type == "run_shell":
            run_cmd = command or target or text
            if run_cmd:
                cmd_result = mac_service.execute_command(run_cmd)
        elif action_type == "volume":
            try:
                level = int(text) if text else 50
                cmd_result = mac_service.set_volume(level)
            except ValueError:
                cmd_result = mac_service.mute() if "mute" in text.lower() else mac_service.set_volume(50)
        elif action_type == "mute":
            cmd_result = mac_service.mute()
        elif action_type == "unmute":
            cmd_result = mac_service.unmute()
        elif action_type == "screenshot":
            cmd_result = mac_service.take_screenshot()
        elif action_type == "set_wallpaper":
            wallpaper_path = _resolve_wallpaper_target(target, fallback_text)
            if wallpaper_path:
                action["target"] = wallpaper_path
                cmd_result = mac_service.set_wallpaper(wallpaper_path)
            else:
                return False, {
                    "success": False,
                    "output": "",
                    "error": "No valid wallpaper image path found",
                }, "system"
        elif action_type == "say":
            speech = text or target
            if speech:
                cmd_result = mac_service.say(speech)
        elif action_type == "spotlight":
            query = text or target
            if query:
                cmd_result = mac_service.spotlight_search(query)
        elif action_type == "brightness":
            try:
                level = float(text) / 100 if text else 0.5
                cmd_result = mac_service.set_brightness(level)
            except ValueError:
                cmd_result = mac_service.set_brightness(0.5)
        elif action_type == "clipboard":
            cmd_result = mac_service.set_clipboard(text) if text else mac_service.get_clipboard()
        elif action_type == "press_enter":
            cmd_result = mac_service.press_return()
        elif action_type == "press_tab":
            cmd_result = mac_service.press_tab()
        elif action_type == "press_escape":
            cmd_result = mac_service.press_escape()
        elif action_type == "keystroke":
            if text:
                cmd_result = mac_service.keystroke(text)
        elif action_type == "hotkey":
            key = str(action.get("key") or "").strip()
            modifiers = action.get("modifiers") or []
            if isinstance(modifiers, str):
                modifiers = [modifiers]
            mapped_modifiers = [
                str(m).strip().lower().replace("meta", "command").replace("ctrl", "control")
                for m in modifiers
                if str(m).strip()
            ]
            if key and mapped_modifiers:
                cmd_result = mac_service.keystroke_with_modifier(key, mapped_modifiers)
            elif text:
                cmd_result = mac_service.keystroke(text)
        elif action_type == "browser_back":
            cmd_result = mac_service.navigate_back()
        elif action_type == "browser_forward":
            cmd_result = mac_service.navigate_forward()
        elif action_type == "refresh":
            cmd_result = mac_service.refresh()
        elif action_type == "select_all":
            cmd_result = mac_service.select_all()
        elif action_type == "copy":
            cmd_result = mac_service.copy()
        elif action_type == "paste":
            cmd_result = mac_service.paste()
        elif action_type == "cut":
            cmd_result = mac_service.cut()
        elif action_type == "undo":
            cmd_result = mac_service.undo()
        elif action_type == "redo":
            cmd_result = mac_service.redo()

        if cmd_result is None:
            return False, {
                "success": False,
                "output": "",
                "error": f"Missing required target/text for '{action_type}'",
            }, "system"

        payload = _cmd_result_to_dict(cmd_result)
        return bool(payload.get("success")), payload, "system"

    # Use explicit screenshot dimensions when provided (or video_width/height from capture) for accurate percent->pixel mapping
    try:
        sw = request_data.get("screenshot_width") or request_data.get("video_width")
        sh = request_data.get("screenshot_height") or request_data.get("video_height")
        screenshot_width = int(sw) if sw is not None else None
        screenshot_height = int(sh) if sh is not None else None
    except (TypeError, ValueError):
        screenshot_width = None
        screenshot_height = None

    exec_result = action_executor.execute(
        action=action_type,
        x_percent=action.get("x_percent", 50),
        y_percent=action.get("y_percent", 50),
        text=text,
        scroll_direction=action.get("direction") or action.get("scroll_direction", "down"),
        scroll_amount=int(action.get("amount") or action.get("scroll_amount") or 3),
        video_width=request_data.get("video_width"),
        video_height=request_data.get("video_height"),
        window_title=request_data.get("window_title"),
        double_click=(action_type == "double_click"),
        to_x_percent=action.get("to_x_percent"),
        to_y_percent=action.get("to_y_percent"),
        screenshot_width=screenshot_width,
        screenshot_height=screenshot_height,
    )
    payload = {
        "success": bool(exec_result.success),
        "details": exec_result.details if exec_result.success else None,
        "error": exec_result.error if not exec_result.success else None,
    }
    return bool(exec_result.success), payload, "screen"


# =====================================================================
# AGENT ZERO MODE - Streamlined, near-zero latency agent control
# =====================================================================

@agent_bp.post("/agent-zero/action")
def agent_zero_action():
    """
    Agent Zero Mode: Streamlined, fast, action-focused endpoint.
    
    When Agent Zero is ON, this replaces all other agent endpoints.
    - Near-zero latency with minimal prompt
    - Direct action execution or response
    - No parseIntent complexity
    - Strictly agent-only (no general chat)
    
    Body: {
        image_data: string (screenshot data URL),
        prompt: string (user command/question)
    }
    
    Returns:
        {
            "mode": "action" | "response",
            "action": {...} | null,
            "text": "..." | null,
            "executed": true/false
        }
    """
    data = request.get_json(silent=True) or {}

    image_data = data.get("image_data", "").strip()
    prompt = data.get("prompt", "").strip()
    action_history = data.get("action_history", []) or []
    session_id = str(
        data.get("session_id")
        or data.get("voice_session_id")
        or data.get("task_id")
        or "agent-zero"
    ).strip()
    try:
        step_index = int(data.get("step_index", 1))
    except Exception:
        step_index = 1

    if not image_data:
        return create_error_response("image_data is required", 400)
    if not prompt:
        return create_error_response("prompt is required", 400)

    if session_id:
        if bool(data.get("reset_progress", False)) or step_index <= 1:
            progress_reset(
                session_id,
                goal=prompt,
                task_category="agent_zero",
                max_steps=max(1, int(data.get("max_steps", 6) or 6)),
                header="Analyzing screen...",
            )
        progress_set_phase(
            session_id,
            status="running",
            header=f"Analyzing screen for step {step_index}",
            current_step=max(1, step_index),
        )
        progress_add_screenshot(
            session_id,
            image_data,
            caption=f"Observed screen before step {step_index}",
            step_index=max(1, step_index),
        )

    vision_service = get_vision_service()
    action_executor = get_action_executor()

    try:
        runtime_hints = [
            "Kuro shortest-path policy: prefer deterministic system actions over blind coordinate retries."
        ]
        if isinstance(action_history, list) and len(action_history) >= 4:
            runtime_hints.append(
                "Recent action history is long; avoid repeating the same action unless the screen clearly changed."
            )
        or_key = get_openrouter_api_key()
        result = vision_service.analyze_for_action_zero(
            image_data,
            prompt,
            action_history=action_history if isinstance(action_history, list) else None,
            step_index=step_index,
            runtime_hints=runtime_hints,
            task_category="agent_zero",
            api_key_override=or_key,
        )
        mode = str(result.get("mode", "response")).strip().lower()

        if mode == "response":
            text = result.get("text", "")
            if session_id:
                progress_mark_complete(
                    session_id,
                    message="Response generated",
                    result={"mode": "response", "text": text},
                )
            return create_success_response({
                "mode": "response",
                "text": text,
                "action": None,
                "executed": False,
                "session_id": session_id,
            }, "Response generated")

        if mode != "action":
            if session_id:
                progress_mark_error(session_id, f"Unknown mode: {mode}", "Agent output error")
            return create_error_response(f"Unknown mode: {mode}", 400)

        action = result.get("action", {}) if isinstance(result.get("action"), dict) else {}
        action_type = str(action.get("type") or action.get("action") or "").strip().lower()
        if action_type == "navigate":
            action_type = "open_url"
        action["type"] = action_type
        if action_type == "open_url":
            action["target"] = _normalize_open_url_target(action.get("target", ""), prompt)

        if action_type == "done":
            vision_service.reset_history()
            if session_id:
                progress_mark_complete(
                    session_id,
                    message="Task completed",
                    result={"mode": "action", "status": "completed", "action": action},
                )
            return create_success_response({
                "mode": "action",
                "action": action,
                "status": "completed",
                "executed": False,
                "session_id": session_id,
            }, "Task completed")

        is_duplicate, repeat_count = vision_service._check_action_duplicate(action)
        if is_duplicate and not (action_type in {"open_url", "open_app", "wait"} and repeat_count < 4):
            if session_id:
                progress_record_step(
                    session_id,
                    step_index=max(1, step_index),
                    description=f"Duplicate action blocked: {action_type}",
                    action=action,
                    category="duplicate_blocked",
                    executed=False,
                    exec_result={"success": False, "error": "duplicate_blocked"},
                )
                progress_set_phase(
                    session_id,
                    status="duplicate_blocked",
                    header=f"Duplicate action blocked for step {step_index}",
                )
            return create_success_response({
                "mode": "action",
                "action": action,
                "status": "duplicate_blocked",
                "executed": False,
                "repeat_count": repeat_count,
                "message": f"Action blocked - same action repeated {repeat_count} times. Try a different approach.",
                "session_id": session_id,
            }, "Duplicate action blocked - agent should try different approach")

        executed, exec_payload, action_category = _execute_agent_action(
            action_executor=action_executor,
            action=action,
            request_data=data,
            fallback_text=prompt,
        )

        if executed:
            vision_service.record_action(action)

        if session_id:
            progress_record_step(
                session_id,
                step_index=max(1, step_index),
                description=action.get("target") or action.get("text") or f"Execute {action_type}",
                action=action,
                category=action_category,
                executed=executed,
                exec_result=exec_payload,
            )
            progress_set_phase(
                session_id,
                status="running" if executed else "action_failed",
                header=(
                    f"Step {step_index} complete: {action_type}"
                    if executed
                    else f"Step {step_index} failed: {action_type}"
                ),
            )

        return create_success_response({
            "mode": "action",
            "action": action,
            "action_category": action_category,
            "executed": executed,
            "execution_details": exec_payload.get("details") if executed else None,
            "output": exec_payload.get("output", ""),
            "error": exec_payload.get("error") if not executed else None,
            "session_id": session_id,
        }, "Action executed" if executed else "Action failed")
    except Exception as e:
        logger.exception("Agent Zero action failed")
        if session_id:
            progress_mark_error(session_id, str(e), "Agent Zero action failed")
        return create_error_response(str(e), 500)


# =====================================================================
# VERIFICATION LOOP ENDPOINTS - Visual verification before execution
# =====================================================================

@agent_bp.post("/agent/propose")
def propose_action():
    """
    Step 1 of verification loop: Propose an action without executing.
    
    Analyzes the screen and returns a proposed action with element
    description for visual verification. High-confidence proposals
    (>0.92) may skip verification.
    
    Body: {
        image_data: string (screenshot data URL),
        goal: string (user's goal/command),
        action_history: string[] (optional, previous actions for context)
    }
    
    Returns: {
        proposal: {
            action_type: string,
            x_percent: number,
            y_percent: number,
            element_type: string,
            element_label: string,
            text: string | null,
            confidence: number,
            skip_verification: boolean
        }
    }
    """
    data = request.get_json(silent=True) or {}
    
    image_data = data.get("image_data", "").strip()
    goal = data.get("goal", "").strip()
    action_history = data.get("action_history", [])
    
    if not image_data:
        return create_error_response("image_data is required", 400)
    if not goal:
        return create_error_response("goal is required", 400)
    
    verification_service = get_verification_service()
    
    try:
        proposal = verification_service.propose_action(
            image_data=image_data,
            goal=goal,
            action_history=action_history
        )
        
        return create_success_response({
            "proposal": {
                "action_type": proposal.action_type,
                "x_percent": proposal.x_percent,
                "y_percent": proposal.y_percent,
                "element_type": proposal.element_type,
                "element_label": proposal.element_label,
                "text": proposal.text,
                "scroll_direction": proposal.scroll_direction,
                "confidence": proposal.confidence,
                "reasoning": proposal.reasoning,
                "skip_verification": proposal.skip_verification
            }
        }, "Action proposed")
        
    except Exception as e:
        logger.exception("Proposal failed")
        return create_error_response(str(e), 500)


@agent_bp.post("/agent/verify")
def verify_position():
    """
    Step 2 of verification loop: Verify the proposed position is correct.
    
    Checks if the expected element actually exists at the given coordinates.
    If verification fails, may suggest corrected coordinates.
    
    Body: {
        image_data: string (screenshot with cursor visible),
        x_percent: number (proposed X position),
        y_percent: number (proposed Y position),
        element_type: string (expected element type),
        element_label: string (expected element text/description)
    }
    
    Returns: {
        verified: boolean,
        element_found: boolean,
        element_description: string,
        corrected_x: number | null,
        corrected_y: number | null,
        confidence: number,
        reason: string
    }
    """
    data = request.get_json(silent=True) or {}
    
    image_data = data.get("image_data", "").strip()
    x_percent = data.get("x_percent", 50)
    y_percent = data.get("y_percent", 50)
    element_type = data.get("element_type", "button")
    element_label = data.get("element_label", "")
    
    if not image_data:
        return create_error_response("image_data is required", 400)
    
    verification_service = get_verification_service()
    
    try:
        result = verification_service.verify_target(
            image_data=image_data,
            x_percent=float(x_percent),
            y_percent=float(y_percent),
            expected_element_type=element_type,
            expected_label=element_label
        )
        
        return create_success_response({
            "verified": result.verified,
            "element_found": result.element_found,
            "element_description": result.element_description,
            "corrected_x": result.corrected_x,
            "corrected_y": result.corrected_y,
            "confidence": result.confidence,
            "reason": result.reason
        }, "Verified" if result.verified else "Verification failed")
        
    except Exception as e:
        logger.exception("Verification failed")
        return create_error_response(str(e), 500)


@agent_bp.post("/agent/verify-cropped")
def verify_with_crop():
    """
    Enhanced verification using image cropping for dense UIs.
    
    Crops a region around the target point before verification,
    allowing the vision model to see more detail. Useful for
    accurately clicking elements in crowded interfaces.
    
    Body: {
        image_data: string (full screenshot),
        x_percent: number (proposed X position),
        y_percent: number (proposed Y position),
        element_type: string (expected element type),
        element_label: string (expected element text/description),
        region_size_percent: number (optional, default 25)
    }
    
    Returns same as /agent/verify with corrected coordinates
    mapped back to the full image.
    """
    data = request.get_json(silent=True) or {}
    
    image_data = data.get("image_data", "").strip()
    x_percent = data.get("x_percent", 50)
    y_percent = data.get("y_percent", 50)
    element_type = data.get("element_type", "button")
    element_label = data.get("element_label", "")
    region_size = data.get("region_size_percent", 25)
    
    if not image_data:
        return create_error_response("image_data is required", 400)
    
    verification_service = get_verification_service()
    
    try:
        result = verification_service.verify_with_crop(
            image_data=image_data,
            x_percent=float(x_percent),
            y_percent=float(y_percent),
            expected_element_type=element_type,
            expected_label=element_label,
            region_size_percent=float(region_size)
        )
        
        return create_success_response({
            "verified": result.verified,
            "element_found": result.element_found,
            "element_description": result.element_description,
            "corrected_x": result.corrected_x,
            "corrected_y": result.corrected_y,
            "confidence": result.confidence,
            "reason": result.reason,
            "method": "cropped"
        }, "Verified with crop" if result.verified else "Verification failed")
        
    except Exception as e:
        logger.exception("Cropped verification failed")
        return create_error_response(str(e), 500)


@agent_bp.post("/agent/verify-tab")
def verify_tab_bar():
    """
    Specialized verification for browser tab bars.
    
    Tab bars are densely packed and at the top of the screen,
    making accurate clicking difficult. This endpoint uses
    specialized cropping optimized for tab bars.
    
    Body: {
        image_data: string (full screenshot),
        approximate_x_percent: number (rough X position of tab),
        tab_label: string (text on the tab)
    }
    """
    data = request.get_json(silent=True) or {}
    
    image_data = data.get("image_data", "").strip()
    x_percent = data.get("approximate_x_percent", 50)
    tab_label = data.get("tab_label", "")
    
    if not image_data:
        return create_error_response("image_data is required", 400)
    if not tab_label:
        return create_error_response("tab_label is required", 400)
    
    verification_service = get_verification_service()
    
    try:
        result = verification_service.verify_tab_bar(
            image_data=image_data,
            approximate_x_percent=float(x_percent),
            tab_label=tab_label
        )
        
        return create_success_response({
            "verified": result.verified,
            "element_found": result.element_found,
            "element_description": result.element_description,
            "corrected_x": result.corrected_x,
            "corrected_y": result.corrected_y,
            "confidence": result.confidence,
            "reason": result.reason,
            "method": "tab_bar"
        }, "Tab verified" if result.verified else "Tab not found")
        
    except Exception as e:
        logger.exception("Tab bar verification failed")
        return create_error_response(str(e), 500)


@agent_bp.post("/agent/execute-verified")
def execute_verified():
    """
    Step 3 of verification loop: Execute a verified action.
    
    Executes an action that has passed verification.
    Use /agent/verify first unless skip_verification was true.
    
    Body: {
        action_type: string (click, type, scroll),
        x_percent: number,
        y_percent: number,
        text: string (for type action),
        scroll_direction: string (for scroll action),
        video_width: number (optional),
        video_height: number (optional)
    }
    
    Returns execution result with details.
    """
    data = request.get_json(silent=True) or {}
    
    action_type = data.get("action_type", "").strip()
    if not action_type:
        return create_error_response("action_type is required", 400)
    
    # Handle done action
    if action_type == "done":
        return create_success_response({
            "executed": True,
            "action": "done",
            "status": "completed"
        }, "Task completed")
    
    action_executor = get_action_executor()
    
    try:
        result = action_executor.execute(
            action=action_type,
            x_percent=float(data.get("x_percent", 50)),
            y_percent=float(data.get("y_percent", 50)),
            text=data.get("text"),
            scroll_direction=data.get("scroll_direction", "down"),
            scroll_amount=data.get("scroll_amount", 3),
            video_width=data.get("video_width"),
            video_height=data.get("video_height"),
            window_title=data.get("window_title")
        )
        
        return create_success_response({
            "executed": result.success,
            "action": action_type,
            "details": result.details,
            "error": result.error
        }, "Action executed" if result.success else f"Execution failed: {result.error}")
        
    except Exception as e:
        logger.exception("Verified execution failed")
        return create_error_response(str(e), 500)


@agent_bp.post("/agent/move-cursor")
def move_cursor():
    """
    Move cursor to position without clicking - for visual verification.
    
    Shows the "red dot" at the proposed position so the user/system
    can verify it's targeting the correct element.
    
    Body: {
        x_percent: number,
        y_percent: number,
        video_width: number (optional),
        video_height: number (optional)
    }
    """
    data = request.get_json(silent=True) or {}
    
    action_executor = get_action_executor()
    
    try:
        result = action_executor.execute(
            action="move_cursor_only",
            x_percent=float(data.get("x_percent", 50)),
            y_percent=float(data.get("y_percent", 50)),
            video_width=data.get("video_width"),
            video_height=data.get("video_height"),
            window_title=data.get("window_title")
        )
        
        return create_success_response({
            "moved": result.success,
            "x": result.details.get("x"),
            "y": result.details.get("y"),
            "error": result.error
        }, "Cursor moved" if result.success else "Move failed")
        
    except Exception as e:
        logger.exception("Cursor move failed")
        return create_error_response(str(e), 500)


# =====================================================================
# API ENDPOINTS
# =====================================================================

@agent_bp.post("/agent/task")
def create_task():
    """
    Create a new autonomous task.
    
    Body: {
        goal: string (what to accomplish)
    }
    
    Returns task ID and initial status.
    """
    user_id = get_user_id()
    data = request.get_json(silent=True) or {}
    
    goal = data.get("goal", "").strip()
    if not goal:
        return create_error_response("goal is required", 400)
    
    task_manager = get_task_manager()
    task = task_manager.create_task(goal, user_id)
    
    return create_success_response({
        "task_id": task.id,
        "goal": task.goal,
        "state": task.state.value
    }, "Task created")


@agent_bp.post("/agent/step")
def execute_step():
    """
    Execute the next step of a task.
    
    This is the main loop endpoint:
    1. Analyzes the provided screenshot
    2. Determines the best action
    3. Executes the action
    4. Returns the result
    
    Body: {
        task_id: string (optional, uses active task if not provided),
        image_data: string (data URL of current screen),
        goal: string (optional, creates task if no active task)
    }
    
    Returns analysis, action taken, and execution result.
    """
    user_id = get_user_id()
    data = request.get_json(silent=True) or {}

    image_data = data.get("image_data", "").strip()
    if not image_data:
        return create_error_response("image_data is required", 400)

    task_manager = get_task_manager()
    vision_service = get_vision_service()
    action_executor = get_action_executor()

    # Get or create task
    task_id = data.get("task_id", "").strip()
    goal = data.get("goal", "").strip()

    if task_id:
        task = task_manager.get_task(task_id)
        if not task:
            return create_error_response("Task not found", 404)
        if task.user_id != user_id:
            return create_error_response("Unauthorized", 403)
    else:
        task = task_manager.get_active_task(user_id)
        if not task and goal:
            task = task_manager.create_task(goal, user_id)
        elif not task:
            return create_error_response("No active task. Provide goal or task_id", 400)

    progress_session_id = str(data.get("session_id") or task.id).strip()
    if progress_session_id and int(task.action_count or 0) == 0:
        progress_reset(
            progress_session_id,
            goal=task.goal,
            task_category="agent_step",
            max_steps=int(task.max_actions or 50),
            header="Analyzing screen...",
        )
    if progress_session_id:
        progress_set_phase(
            progress_session_id,
            status="running",
            header=f"Analyzing screen for step {int(task.action_count or 0) + 1}",
            current_step=int(task.action_count or 0) + 1,
            max_steps=int(task.max_actions or 50),
        )
        progress_add_screenshot(
            progress_session_id,
            image_data,
            caption=f"Observed screen before step {int(task.action_count or 0) + 1}",
            step_index=int(task.action_count or 0) + 1,
        )

    # Check task state
    if task.state in (TaskState.COMPLETED, TaskState.FAILED, TaskState.STOPPED):
        if progress_session_id:
            if task.state == TaskState.COMPLETED:
                progress_mark_complete(progress_session_id, message="Task already completed")
            elif task.state in (TaskState.FAILED, TaskState.STOPPED):
                progress_mark_error(progress_session_id, task.error or task.state.value, f"Task {task.state.value}")
        return create_success_response({
            "task": task.to_dict(),
            "status": task.state.value,
            "session_id": progress_session_id,
        }, f"Task is {task.state.value}")

    # Analyze the screen with completed steps history
    try:
        task.state = TaskState.EXECUTING
        completed_steps_history = task_manager.get_completed_steps_history(task)
        or_key = get_openrouter_api_key()
        analysis = vision_service.analyze_screen(image_data, task.goal, completed_steps_history, api_key_override=or_key)
    except Exception as e:
        logger.exception("Vision analysis failed")
        if progress_session_id:
            progress_mark_error(progress_session_id, str(e), "Vision analysis failed")
        return create_error_response(f"Vision analysis failed: {str(e)}", 500)

    # Get the suggested action
    action = task_manager.plan_from_analysis(task, analysis.suggested_action)

    # Check if task completed
    if task.state == TaskState.COMPLETED:
        vision_service.reset_history()
        if progress_session_id:
            progress_mark_complete(progress_session_id, message="Goal completed")
        return create_success_response({
            "task": task.to_dict(),
            "status": "completed",
            "session_id": progress_session_id,
            "analysis": {
                "description": analysis.description,
                "app_context": analysis.app_context,
                "current_state": analysis.current_state,
            },
        }, "Goal completed!")

    # No action suggested
    if not action:
        if progress_session_id:
            progress_set_phase(
                progress_session_id,
                status="waiting",
                header="Waiting for a clearer on-screen state...",
            )
        return create_success_response({
            "task": task.to_dict(),
            "status": "waiting",
            "session_id": progress_session_id,
            "analysis": {
                "description": analysis.description,
                "app_context": analysis.app_context,
                "current_state": analysis.current_state,
            },
        }, "No action determined")

    action_dict = {
        "action": action.action_type.value,
        "x_percent": action.x_percent,
        "y_percent": action.y_percent,
        "text": action.text,
    }
    is_duplicate, repeat_count = vision_service._check_action_duplicate(action_dict)
    if is_duplicate:
        logger.warning(
            f"Agent Step: Blocking duplicate action (repeated {repeat_count} times): "
            f"{action.action_type.value}"
        )
        if progress_session_id:
            progress_record_step(
                progress_session_id,
                step_index=int(task.action_count or 0) + 1,
                description=f"Duplicate blocked: {action.action_type.value}",
                action={
                    "type": action.action_type.value,
                    "target": action.target_description,
                    "text": action.text,
                    "x_percent": action.x_percent,
                    "y_percent": action.y_percent,
                },
                category="duplicate_blocked",
                executed=False,
                exec_result={"success": False, "error": "duplicate_blocked"},
            )
            progress_set_phase(
                progress_session_id,
                status="duplicate_blocked",
                header=f"Duplicate action blocked at step {int(task.action_count or 0) + 1}",
            )
        return create_success_response({
            "task": task.to_dict(),
            "status": "duplicate_blocked",
            "session_id": progress_session_id,
            "repeat_count": repeat_count,
            "message": (
                f"Action blocked - same action repeated {repeat_count} times. "
                "The agent should try a different approach."
            ),
            "analysis": {
                "description": analysis.description,
                "app_context": analysis.app_context,
                "current_state": analysis.current_state,
            },
            "action": {
                "type": action.action_type.value,
                "target": action.target_description,
                "reasoning": action.reasoning,
                "x_percent": action.x_percent,
                "y_percent": action.y_percent,
                "text": action.text,
            },
        }, "Duplicate action blocked - agent should try different approach")

    unified_action = {
        "type": action.action_type.value,
        "target": action.target_description,
        "text": action.text,
        "command": action.command,
        "key": action.key,
        "modifiers": action.modifiers or [],
        "x_percent": action.x_percent,
        "y_percent": action.y_percent,
        "to_x_percent": action.to_x_percent,
        "to_y_percent": action.to_y_percent,
        "scroll_direction": action.scroll_direction or "down",
        "scroll_amount": action.scroll_amount,
    }

    executed, exec_payload, action_category = _execute_agent_action(
        action_executor=action_executor,
        action=unified_action,
        request_data=data,
        fallback_text=task.goal,
    )

    if executed:
        vision_service.record_action(action_dict)

    task_manager.record_action_result(task, executed, exec_payload.get("error"))

    if progress_session_id:
        progress_record_step(
            progress_session_id,
            step_index=int(task.action_count or 0),
            description=action.target_description or action.reasoning or f"Execute {action.action_type.value}",
            action=unified_action,
            category=action_category,
            executed=executed,
            exec_result=exec_payload,
        )
        progress_set_phase(
            progress_session_id,
            status="running" if executed else "action_failed",
            header=(
                f"Step {int(task.action_count or 0)} complete: {action.action_type.value}"
                if executed
                else f"Step {int(task.action_count or 0)} failed: {action.action_type.value}"
            ),
        )

    return create_success_response({
        "task": task.to_dict(),
        "session_id": progress_session_id,
        "status": "action_executed" if executed else "action_failed",
        "analysis": {
            "description": analysis.description,
            "app_context": analysis.app_context,
            "current_state": analysis.current_state,
        },
        "action": {
            "type": action.action_type.value,
            "target": action.target_description,
            "reasoning": action.reasoning,
            "x_percent": action.x_percent,
            "y_percent": action.y_percent,
            "text": action.text,
        },
        "execution": {
            "success": executed,
            "details": exec_payload.get("details"),
            "output": exec_payload.get("output"),
            "error": exec_payload.get("error"),
        },
    }, "Step executed" if executed else f"Action failed: {exec_payload.get('error')}")


@agent_bp.post("/agent/stop")
def stop_task():
    """
    Stop the current task or a specific task.
    
    When called without a task_id, this performs a COMPLETE RESET - 
    clearing all tasks from memory. This is called when the voice
    assistant window closes to ensure no state persists between sessions.
    
    Body: {
        task_id: string (optional, stops active task if not provided),
        reset: boolean (optional, if true forces complete memory clear)
    }
    """
    user_id = get_user_id()
    data = request.get_json(silent=True) or {}
    
    task_manager = get_task_manager()
    vision_service = get_vision_service()
    task_id = data.get("task_id", "").strip()
    session_id = data.get("session_id", "").strip()
    
    if task_id:
        # Stop specific task only
        success = task_manager.stop_task(task_id)
        if success:
            vision_service.reset_history()  # Reset deduplication history
            progress_clear(session_id or task_id)
            return create_success_response({"task_id": task_id}, "Task stopped")
        else:
            return create_error_response("Task not found or already stopped", 404)
    else:
        # No specific task_id = window closing = COMPLETE RESET
        # Clear ALL tasks from memory for this user
        count = task_manager.reset_all_user_tasks(user_id)
        vision_service.reset_history()  # Reset deduplication history
        if session_id:
            progress_clear(session_id)
        return create_success_response({
            "reset_count": count,
            "message": "All agent state cleared - fresh session"
        }, f"Reset complete - cleared {count} task(s) from memory")



@agent_bp.get("/agent/status")
def get_status():
    """
    Get the status of the active task.
    
    Query params:
        task_id: string (optional, gets active task if not provided)
    """
    user_id = get_user_id()
    
    task_manager = get_task_manager()
    task_id = request.args.get("task_id", "").strip()
    
    if task_id:
        task = task_manager.get_task(task_id)
        if not task:
            return create_error_response("Task not found", 404)
        if task.user_id != user_id:
            return create_error_response("Unauthorized", 403)
    else:
        task = task_manager.get_active_task(user_id)
        if not task:
            return create_success_response({"active_task": None}, "No active task")
    
    return create_success_response({
        "task": task.to_dict()
    }, "Task status retrieved")


@agent_bp.get("/agent/progress/<session_id>")
def get_agent_progress(session_id: str):
    """Get real-time agent execution progress for a session."""
    sid = str(session_id or "").strip()
    if not sid:
        return create_error_response("session_id is required", 400)
    return create_success_response(progress_get(sid), "Agent progress fetched")


@agent_bp.delete("/agent/progress/<session_id>")
def clear_agent_progress(session_id: str):
    """Clear agent progress cache for a session."""
    sid = str(session_id or "").strip()
    if not sid:
        return create_error_response("session_id is required", 400)
    progress_clear(sid)
    return create_success_response({"session_id": sid}, "Agent progress cleared")


@agent_bp.post("/agent/emergency-stop")
def emergency_stop_endpoint():
    """Emergency stop – immediately halt agent actions.

    Body (all optional):
        session_id: stop a specific session
        (omit session_id to stop ALL active sessions)
    """
    data = request.get_json(silent=True) or {}
    sid = str(data.get("session_id") or "").strip()
    if sid:
        _emergency_stop(sid)
        return create_success_response(
            {"session_id": sid, "stopped": True},
            "Emergency stop issued for session",
        )
    else:
        count = _emergency_stop_all()
        return create_success_response(
            {"stopped_count": count, "stopped": True},
            f"Emergency stop issued for {count} sessions",
        )


# =====================================================================
# LEGACY ENDPOINTS (for backwards compatibility)
# =====================================================================

@agent_bp.post("/agent/voice-action")
def voice_action():
    """
    Legacy endpoint for voice assistant integration.
    Redirects to the new step endpoint with auto-task creation.
    """
    user_id = get_user_id()
    data = request.get_json(silent=True) or {}

    goal = data.get("goal", "").strip()
    image_data = data.get("image_data", "").strip()
    action_history = data.get("action_history", [])
    requested_session_id = str(data.get("session_id") or "").strip()

    if not goal:
        return create_error_response("goal is required", 400)
    if not image_data:
        return create_error_response("image_data is required", 400)

    task_manager = get_task_manager()
    vision_service = get_vision_service()
    action_executor = get_action_executor()

    task = task_manager.get_active_task(user_id)
    created_new_task = False
    if not task or task.goal != goal:
        task = task_manager.create_task(goal, user_id)
        vision_service.reset_history()
        created_new_task = True

    progress_session_id = requested_session_id or task.id
    if progress_session_id:
        if created_new_task:
            progress_reset(
                progress_session_id,
                goal=goal,
                task_category="voice_agent",
                max_steps=int(task.max_actions or 50),
                header="Analyzing screen...",
            )
        progress_set_phase(
            progress_session_id,
            status="running",
            header=f"Analyzing screen for step {int(task.action_count or 0) + 1}",
            current_step=int(task.action_count or 0) + 1,
            max_steps=int(task.max_actions or 50),
        )
        progress_add_screenshot(
            progress_session_id,
            image_data,
            caption=f"Observed screen before step {int(task.action_count or 0) + 1}",
            step_index=int(task.action_count or 0) + 1,
        )

    try:
        completed_steps_history = task_manager.get_completed_steps_history(task)
        combined_history = completed_steps_history
        if action_history:
            for action in action_history:
                if action not in combined_history:
                    combined_history.append(action)
        or_key = get_openrouter_api_key()
        analysis = vision_service.analyze_screen(image_data, goal, combined_history, api_key_override=or_key)
    except Exception as e:
        logger.exception("Vision analysis failed")
        if progress_session_id:
            progress_mark_error(progress_session_id, str(e), "Vision analysis failed")
        return create_error_response(f"Vision analysis failed: {str(e)}", 500)

    if analysis.suggested_action and analysis.suggested_action.get("action") == "done":
        task.state = TaskState.COMPLETED
        task.progress_percent = 100
        vision_service.reset_history()
        if progress_session_id:
            progress_mark_complete(progress_session_id, message="Goal completed")
        return create_success_response({
            "status": "goal_completed",
            "session_id": progress_session_id,
            "analysis": {
                "screen_description": analysis.description,
                "goal_status": "completed",
            },
        }, "Goal completed!")

    action = task_manager.plan_from_analysis(task, analysis.suggested_action)

    if not action:
        if progress_session_id:
            progress_set_phase(
                progress_session_id,
                status="waiting",
                header="Waiting for a clearer on-screen state...",
            )
        return create_success_response({
            "status": "no_action_needed",
            "session_id": progress_session_id,
            "analysis": {
                "screen_description": analysis.description,
                "goal_status": "in_progress",
            },
        }, "No action needed")

    action_dict = {
        "action": action.action_type.value,
        "x_percent": action.x_percent,
        "y_percent": action.y_percent,
        "text": action.text,
    }
    is_duplicate, repeat_count = vision_service._check_action_duplicate(action_dict)
    if is_duplicate:
        logger.warning(
            f"Voice Action: Blocking duplicate action (repeated {repeat_count} times): "
            f"{action.action_type.value}"
        )
        if progress_session_id:
            progress_record_step(
                progress_session_id,
                step_index=int(task.action_count or 0) + 1,
                description=f"Duplicate blocked: {action.action_type.value}",
                action={
                    "type": action.action_type.value,
                    "target": action.target_description,
                    "text": action.text,
                    "x_percent": action.x_percent,
                    "y_percent": action.y_percent,
                },
                category="duplicate_blocked",
                executed=False,
                exec_result={"success": False, "error": "duplicate_blocked"},
            )
            progress_set_phase(
                progress_session_id,
                status="duplicate_blocked",
                header=f"Duplicate action blocked at step {int(task.action_count or 0) + 1}",
            )
        return create_success_response({
            "status": "duplicate_blocked",
            "session_id": progress_session_id,
            "repeat_count": repeat_count,
            "message": f"Action blocked - same action repeated {repeat_count} times. Try a different approach.",
            "analysis": {
                "screen_description": analysis.description,
                "goal_status": "in_progress",
            },
            "action": {
                "action": action.action_type.value,
                "target": {
                    "description": action.target_description,
                    "x_percent": action.x_percent,
                    "y_percent": action.y_percent,
                },
            },
        }, "Duplicate action blocked - agent should try different approach")

    unified_action = {
        "type": action.action_type.value,
        "target": action.target_description,
        "text": action.text,
        "command": action.command,
        "key": action.key,
        "modifiers": action.modifiers or [],
        "x_percent": action.x_percent,
        "y_percent": action.y_percent,
        "to_x_percent": action.to_x_percent,
        "to_y_percent": action.to_y_percent,
        "scroll_direction": action.scroll_direction or "down",
        "scroll_amount": action.scroll_amount,
    }

    executed, exec_payload, action_category = _execute_agent_action(
        action_executor=action_executor,
        action=unified_action,
        request_data=data,
        fallback_text=goal,
    )

    if executed:
        vision_service.record_action(action_dict)

    task_manager.record_action_result(task, executed, exec_payload.get("error"))

    if progress_session_id:
        progress_record_step(
            progress_session_id,
            step_index=int(task.action_count or 0),
            description=action.target_description or action.reasoning or f"Execute {action.action_type.value}",
            action=unified_action,
            category=action_category,
            executed=executed,
            exec_result=exec_payload,
        )
        progress_set_phase(
            progress_session_id,
            status="running" if executed else "action_failed",
            header=(
                f"Step {int(task.action_count or 0)} complete: {action.action_type.value}"
                if executed
                else f"Step {int(task.action_count or 0)} failed: {action.action_type.value}"
            ),
        )

    execution_instructions = {
        "type": action.action_type.value,
        "instruction": action.target_description or action.reasoning,
        "x_percent": action.x_percent,
        "y_percent": action.y_percent,
        "text": action.text,
        "direction": action.scroll_direction,
    }

    return create_success_response({
        "status": "action_executed" if executed else "action_failed",
        "session_id": progress_session_id,
        "action": {
            "action_id": task.steps[-1].id if task.steps else None,
            "action": action.action_type.value,
            "target": {
                "description": action.target_description,
                "x_percent": action.x_percent,
                "y_percent": action.y_percent,
            },
            "description": action.reasoning,
        },
        "analysis": {
            "screen_description": analysis.description,
            "goal_status": "in_progress",
            "reasoning": action.reasoning,
        },
        "execution_instructions": execution_instructions,
        "execution": {
            "success": executed,
            "details": exec_payload.get("details"),
            "output": exec_payload.get("output"),
            "error": exec_payload.get("error"),
        },
    }, "Action executed via voice command" if executed else "Action failed via voice command")


@agent_bp.post("/agent/system-action")
def system_action():
    """
    Execute a direct system action (legacy endpoint).
    """
    user_id = get_user_id()
    data = request.get_json(silent=True) or {}
    
    action = data.get("action", "").strip()
    if not action:
        return create_error_response("action is required", 400)
    
    action_executor = get_action_executor()
    
    result = action_executor.execute(
        action=action,
        x_percent=data.get("x_percent", 50),
        y_percent=data.get("y_percent", 50),
        text=data.get("text"),
        scroll_direction=data.get("direction", "down"),
        scroll_amount=data.get("amount", 3),
        video_width=data.get("video_width"),
        video_height=data.get("video_height"),
        window_title=data.get("window_title"),
        double_click=data.get("double_click", False)
    )
    
    if result.success:
        return create_success_response(result.details, f"Action '{action}' executed")
    else:
        return create_error_response(result.error or "Action failed", 500)


@agent_bp.post("/agent/analyze")
def analyze_screen():
    """
    Analyze a screenshot (legacy endpoint).
    """
    data = request.get_json(silent=True) or {}
    
    image_data = data.get("image_data", "").strip()
    goal = data.get("goal", "").strip()
    
    if not image_data:
        return create_error_response("image_data is required", 400)
    
    vision_service = get_vision_service()
    
    try:
        or_key = get_openrouter_api_key()
        analysis = vision_service.analyze_screen(image_data, goal if goal else None, api_key_override=or_key)
        
        return create_success_response({
            "analysis": {
                "screen_description": analysis.description,
                "app_context": analysis.app_context,
                "current_state": analysis.current_state,
                "suggested_action": analysis.suggested_action,
                "interactive_elements": [
                    {
                        "type": elem.element_type,
                        "label": elem.label,
                        "x_percent": elem.x_percent,
                        "y_percent": elem.y_percent,
                        "confidence": elem.confidence
                    }
                    for elem in analysis.interactive_elements
                ]
            },
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }, "Screen analyzed")
    except Exception as e:
        logger.exception("Vision analysis failed")
        return create_error_response(str(e), 500)


# Legacy session endpoints - redirect to new task system
@agent_bp.post("/agent/session/start")
def start_session():
    """Legacy endpoint - creates a task."""
    return create_task()


@agent_bp.post("/agent/session/stop")
def stop_session():
    """Legacy endpoint - stops the task."""
    return stop_task()


@agent_bp.get("/agent/session/status")
def session_status():
    """Legacy endpoint - gets task status."""
    return get_status()


# =====================================================================
# MAC COMMAND ENDPOINTS - Control macOS system
# =====================================================================

from ..services.mac_command_service import get_mac_command_service


@agent_bp.post("/agent/mac/command")
def execute_mac_command():
    """
    Execute a shell command on macOS.
    
    SECURITY: File deletion commands (rm, rmdir, trash, etc.) are BLOCKED.
    
    Body: {
        command: string (the shell command to execute),
        timeout: number (optional, default 30 seconds)
    }
    
    Returns: {
        success: boolean,
        output: string,
        error: string | null,
        blocked: boolean,
        blocked_reason: string | null
    }
    """
    data = request.get_json(silent=True) or {}
    
    command = data.get("command", "").strip()
    timeout = data.get("timeout", 30)
    
    if not command:
        return create_error_response("command is required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.execute_command(command, timeout=timeout)
    
    if result.blocked:
        return create_error_response(result.blocked_reason or "Command blocked", 403)
    
    return create_success_response({
        "success": result.success,
        "output": result.output,
        "error": result.error,
        "blocked": result.blocked
    }, "Command executed" if result.success else f"Command failed: {result.error}")


@agent_bp.post("/agent/mac/applescript")
def execute_applescript():
    """
    Execute an AppleScript command.
    
    SECURITY: File deletion via AppleScript is BLOCKED.
    
    Body: {
        script: string (the AppleScript code to execute),
        timeout: number (optional, default 30 seconds)
    }
    
    Returns: {
        success: boolean,
        output: string,
        error: string | null
    }
    """
    data = request.get_json(silent=True) or {}
    
    script = data.get("script", "").strip()
    timeout = data.get("timeout", 30)
    
    if not script:
        return create_error_response("script is required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.run_applescript(script, timeout=timeout)
    
    if result.blocked:
        return create_error_response(result.blocked_reason or "Script blocked", 403)
    
    return create_success_response({
        "success": result.success,
        "output": result.output,
        "error": result.error
    }, "AppleScript executed" if result.success else f"AppleScript failed: {result.error}")


@agent_bp.post("/agent/mac/app/open")
def mac_open_app():
    """
    Open an application by name.
    
    Body: { app_name: string }
    """
    data = request.get_json(silent=True) or {}
    app_name = data.get("app_name", "").strip()
    
    if not app_name:
        return create_error_response("app_name is required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.open_app(app_name)
    
    return create_success_response({
        "success": result.success,
        "output": result.output,
        "error": result.error
    }, f"Opened {app_name}" if result.success else f"Failed to open {app_name}")


@agent_bp.post("/agent/mac/app/quit")
def mac_quit_app():
    """
    Quit an application.
    
    Body: { 
        app_name: string,
        force: boolean (optional, default false)
    }
    """
    data = request.get_json(silent=True) or {}
    app_name = data.get("app_name", "").strip()
    force = data.get("force", False)
    
    if not app_name:
        return create_error_response("app_name is required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.quit_app(app_name, force=force)
    
    return create_success_response({
        "success": result.success,
        "output": result.output,
        "error": result.error
    }, f"Quit {app_name}" if result.success else f"Failed to quit {app_name}")


@agent_bp.post("/agent/mac/app/activate")
def mac_activate_app():
    """
    Bring an application to the foreground.
    
    Body: { app_name: string }
    """
    data = request.get_json(silent=True) or {}
    app_name = data.get("app_name", "").strip()
    
    if not app_name:
        return create_error_response("app_name is required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.activate_app(app_name)
    
    return create_success_response({
        "success": result.success,
        "output": result.output,
        "error": result.error
    }, f"Activated {app_name}" if result.success else f"Failed to activate {app_name}")


@agent_bp.get("/agent/mac/app/running")
def mac_running_apps():
    """Get list of running applications."""
    mac_service = get_mac_command_service()
    result = mac_service.get_running_apps()
    
    return create_success_response({
        "success": result.success,
        "apps": result.output,
        "error": result.error
    }, "Retrieved running apps")


@agent_bp.get("/agent/mac/app/frontmost")
def mac_frontmost_app():
    """Get the frontmost application."""
    mac_service = get_mac_command_service()
    result = mac_service.get_frontmost_app()
    
    return create_success_response({
        "success": result.success,
        "app": result.output,
        "error": result.error
    }, "Retrieved frontmost app")


@agent_bp.post("/agent/mac/url/open")
def mac_open_url():
    """
    Open a URL in the default browser.
    
    Body: { url: string }
    """
    data = request.get_json(silent=True) or {}
    url = data.get("url", "").strip()
    
    if not url:
        return create_error_response("url is required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.open_url(url)
    
    return create_success_response({
        "success": result.success,
        "output": result.output,
        "error": result.error
    }, f"Opened URL" if result.success else f"Failed to open URL")


@agent_bp.post("/agent/mac/file/open")
def mac_open_file():
    """
    Open a file with its default application.
    
    Body: { file_path: string }
    """
    data = request.get_json(silent=True) or {}
    file_path = data.get("file_path", "").strip()
    
    if not file_path:
        return create_error_response("file_path is required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.open_file(file_path)
    
    return create_success_response({
        "success": result.success,
        "output": result.output,
        "error": result.error
    }, f"Opened file" if result.success else f"Failed to open file")


@agent_bp.post("/agent/mac/folder/open")
def mac_open_folder():
    """
    Open a folder in Finder.
    
    Body: { folder_path: string }
    """
    data = request.get_json(silent=True) or {}
    folder_path = data.get("folder_path", "").strip()
    
    if not folder_path:
        return create_error_response("folder_path is required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.open_folder(folder_path)
    
    return create_success_response({
        "success": result.success,
        "output": result.output,
        "error": result.error
    }, f"Opened folder" if result.success else f"Failed to open folder")


@agent_bp.post("/agent/mac/volume")
def mac_set_volume():
    """
    Set or get system volume.
    
    Body: { 
        level: number (0-100, optional),
        mute: boolean (optional),
        unmute: boolean (optional)
    }
    
    If no body provided, returns current volume.
    """
    data = request.get_json(silent=True) or {}
    mac_service = get_mac_command_service()
    
    if data.get("mute"):
        result = mac_service.mute()
        return create_success_response({
            "success": result.success,
            "muted": True
        }, "Muted" if result.success else "Failed to mute")
    
    if data.get("unmute"):
        result = mac_service.unmute()
        return create_success_response({
            "success": result.success,
            "muted": False
        }, "Unmuted" if result.success else "Failed to unmute")
    
    level = data.get("level")
    if level is not None:
        result = mac_service.set_volume(int(level))
        return create_success_response({
            "success": result.success,
            "level": level
        }, f"Volume set to {level}" if result.success else "Failed to set volume")
    
    # Get current volume
    result = mac_service.get_volume()
    return create_success_response({
        "success": result.success,
        "volume": result.output
    }, "Retrieved volume")


@agent_bp.post("/agent/mac/say")
def mac_say():
    """
    Speak text using text-to-speech.
    
    Body: { 
        text: string,
        voice: string (optional)
    }
    """
    data = request.get_json(silent=True) or {}
    text = data.get("text", "").strip()
    voice = data.get("voice")
    
    if not text:
        return create_error_response("text is required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.say(text, voice=voice)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Text spoken" if result.success else "Failed to speak")


@agent_bp.get("/agent/mac/clipboard")
def mac_get_clipboard():
    """Get clipboard contents."""
    mac_service = get_mac_command_service()
    result = mac_service.get_clipboard()
    
    return create_success_response({
        "success": result.success,
        "content": result.output,
        "error": result.error
    }, "Retrieved clipboard")


@agent_bp.post("/agent/mac/clipboard")
def mac_set_clipboard():
    """
    Set clipboard contents.
    
    Body: { text: string }
    """
    data = request.get_json(silent=True) or {}
    text = data.get("text", "")
    
    mac_service = get_mac_command_service()
    result = mac_service.set_clipboard(text)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Clipboard set" if result.success else "Failed to set clipboard")


@agent_bp.post("/agent/mac/notification")
def mac_notification():
    """
    Show a system notification.
    
    Body: { 
        title: string,
        message: string,
        sound: string (optional)
    }
    """
    data = request.get_json(silent=True) or {}
    title = data.get("title", "Agent")
    message = data.get("message", "").strip()
    sound = data.get("sound")
    
    if not message:
        return create_error_response("message is required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.show_notification(title, message, sound=sound)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Notification shown" if result.success else "Failed to show notification")


@agent_bp.post("/agent/mac/dialog")
def mac_dialog():
    """
    Show a dialog box.
    
    Body: { 
        message: string,
        title: string (optional, default "Agent"),
        buttons: string[] (optional, default ["OK"])
    }
    """
    data = request.get_json(silent=True) or {}
    message = data.get("message", "").strip()
    title = data.get("title", "Agent")
    buttons = data.get("buttons", ["OK"])
    
    if not message:
        return create_error_response("message is required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.show_dialog(message, title=title, buttons=buttons)
    
    return create_success_response({
        "success": result.success,
        "response": result.output,
        "error": result.error
    }, "Dialog shown" if result.success else "Failed to show dialog")


@agent_bp.post("/agent/mac/screenshot")
def mac_screenshot():
    """
    Take a screenshot.
    
    Body: { 
        file_path: string (optional, saves to clipboard if not provided),
        interactive: boolean (optional, allows user to select area)
    }
    """
    data = request.get_json(silent=True) or {}
    file_path = data.get("file_path")
    interactive = data.get("interactive", False)
    
    mac_service = get_mac_command_service()
    result = mac_service.take_screenshot(file_path=file_path, interactive=interactive)
    
    return create_success_response({
        "success": result.success,
        "file_path": file_path,
        "error": result.error
    }, "Screenshot taken" if result.success else "Failed to take screenshot")


@agent_bp.get("/agent/mac/system/info")
def mac_system_info():
    """Get basic system information."""
    mac_service = get_mac_command_service()
    result = mac_service.get_system_info()
    
    return create_success_response({
        "success": result.success,
        "info": result.output,
        "error": result.error
    }, "Retrieved system info")


@agent_bp.get("/agent/mac/system/version")
def mac_system_version():
    """Get macOS version."""
    mac_service = get_mac_command_service()
    result = mac_service.get_macos_version()
    
    return create_success_response({
        "success": result.success,
        "version": result.output,
        "error": result.error
    }, "Retrieved macOS version")


@agent_bp.get("/agent/mac/system/disk")
def mac_disk_usage():
    """Get disk usage information."""
    mac_service = get_mac_command_service()
    result = mac_service.get_disk_usage()
    
    return create_success_response({
        "success": result.success,
        "disk_usage": result.output,
        "error": result.error
    }, "Retrieved disk usage")


@agent_bp.get("/agent/mac/system/memory")
def mac_memory_usage():
    """Get memory usage information."""
    mac_service = get_mac_command_service()
    result = mac_service.get_memory_usage()
    
    return create_success_response({
        "success": result.success,
        "memory": result.output,
        "error": result.error
    }, "Retrieved memory usage")


@agent_bp.get("/agent/mac/system/cpu")
def mac_cpu_usage():
    """Get CPU usage information."""
    mac_service = get_mac_command_service()
    result = mac_service.get_cpu_usage()
    
    return create_success_response({
        "success": result.success,
        "cpu": result.output,
        "error": result.error
    }, "Retrieved CPU usage")


@agent_bp.get("/agent/mac/system/battery")
def mac_battery_info():
    """Get battery information."""
    mac_service = get_mac_command_service()
    result = mac_service.get_battery_info()
    
    return create_success_response({
        "success": result.success,
        "battery": result.output,
        "error": result.error
    }, "Retrieved battery info")


@agent_bp.get("/agent/mac/system/wifi")
def mac_wifi_info():
    """Get WiFi network information."""
    mac_service = get_mac_command_service()
    result = mac_service.get_wifi_info()
    
    return create_success_response({
        "success": result.success,
        "wifi": result.output,
        "error": result.error
    }, "Retrieved WiFi info")


@agent_bp.post("/agent/mac/file/list")
def mac_list_directory():
    """
    List directory contents.
    
    Body: { path: string (optional, default current directory) }
    """
    data = request.get_json(silent=True) or {}
    path = data.get("path", ".")
    
    mac_service = get_mac_command_service()
    result = mac_service.list_directory(path)
    
    return create_success_response({
        "success": result.success,
        "contents": result.output,
        "error": result.error
    }, "Listed directory")


@agent_bp.post("/agent/mac/file/create")
def mac_create_file():
    """
    Create a new file.
    
    Body: { 
        path: string,
        content: string (optional)
    }
    """
    data = request.get_json(silent=True) or {}
    path = data.get("path", "").strip()
    content = data.get("content", "")
    
    if not path:
        return create_error_response("path is required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.create_file(path, content=content)
    
    return create_success_response({
        "success": result.success,
        "path": path,
        "error": result.error
    }, f"Created file" if result.success else "Failed to create file")


@agent_bp.post("/agent/mac/file/read")
def mac_read_file():
    """
    Read file contents.
    
    Body: { path: string }
    """
    data = request.get_json(silent=True) or {}
    path = data.get("path", "").strip()
    
    if not path:
        return create_error_response("path is required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.read_file(path)
    
    return create_success_response({
        "success": result.success,
        "content": result.output,
        "error": result.error
    }, "File read" if result.success else "Failed to read file")


@agent_bp.post("/agent/mac/file/copy")
def mac_copy_file():
    """
    Copy a file or directory.
    
    Body: { 
        source: string,
        destination: string
    }
    """
    data = request.get_json(silent=True) or {}
    source = data.get("source", "").strip()
    destination = data.get("destination", "").strip()
    
    if not source or not destination:
        return create_error_response("source and destination are required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.copy_file(source, destination)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "File copied" if result.success else "Failed to copy file")


@agent_bp.post("/agent/mac/file/move")
def mac_move_file():
    """
    Move a file or directory.
    
    Body: { 
        source: string,
        destination: string
    }
    """
    data = request.get_json(silent=True) or {}
    source = data.get("source", "").strip()
    destination = data.get("destination", "").strip()
    
    if not source or not destination:
        return create_error_response("source and destination are required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.move_file(source, destination)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "File moved" if result.success else "Failed to move file")


@agent_bp.post("/agent/mac/directory/create")
def mac_create_directory():
    """
    Create a new directory.
    
    Body: { path: string }
    """
    data = request.get_json(silent=True) or {}
    path = data.get("path", "").strip()
    
    if not path:
        return create_error_response("path is required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.create_directory(path)
    
    return create_success_response({
        "success": result.success,
        "path": path,
        "error": result.error
    }, "Directory created" if result.success else "Failed to create directory")


@agent_bp.post("/agent/mac/search")
def mac_search_files():
    """
    Search for files using Spotlight.
    
    Body: { 
        query: string,
        path: string (optional, default home directory)
    }
    """
    data = request.get_json(silent=True) or {}
    query = data.get("query", "").strip()
    path = data.get("path", "~")
    
    if not query:
        return create_error_response("query is required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.search_files(query, path=path)
    
    return create_success_response({
        "success": result.success,
        "results": result.output,
        "error": result.error
    }, "Search completed")


@agent_bp.post("/agent/mac/keystroke")
def mac_keystroke():
    """
    Type a keystroke sequence.
    
    Body: { 
        text: string,
        modifiers: string[] (optional, e.g. ["command", "shift"])
    }
    """
    data = request.get_json(silent=True) or {}
    text = data.get("text", "").strip()
    modifiers = data.get("modifiers", [])
    
    if not text:
        return create_error_response("text is required", 400)
    
    mac_service = get_mac_command_service()
    
    if modifiers:
        result = mac_service.keystroke_with_modifier(text, modifiers)
    else:
        result = mac_service.keystroke(text)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Keystroke sent" if result.success else "Failed to send keystroke")


@agent_bp.post("/agent/mac/window/resize")
def mac_resize_window():
    """
    Resize and position a window.
    
    Body: { 
        app_name: string,
        width: number,
        height: number,
        x: number (optional, default 0),
        y: number (optional, default 0)
    }
    """
    data = request.get_json(silent=True) or {}
    app_name = data.get("app_name", "").strip()
    width = data.get("width")
    height = data.get("height")
    x = data.get("x", 0)
    y = data.get("y", 0)
    
    if not app_name or width is None or height is None:
        return create_error_response("app_name, width, and height are required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.resize_window(app_name, int(width), int(height), int(x), int(y))
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Window resized" if result.success else "Failed to resize window")


@agent_bp.get("/agent/mac/window/list")
def mac_window_list():
    """
    Get list of windows.
    
    Query params:
        app_name: string (optional, filter by app)
    """
    app_name = request.args.get("app_name", "").strip() or None
    
    mac_service = get_mac_command_service()
    result = mac_service.get_window_list(app_name)
    
    return create_success_response({
        "success": result.success,
        "windows": result.output,
        "error": result.error
    }, "Retrieved window list")


@agent_bp.post("/agent/mac/darkmode")
def mac_toggle_darkmode():
    """Toggle or get dark mode status."""
    data = request.get_json(silent=True) or {}
    toggle = data.get("toggle", False)
    
    mac_service = get_mac_command_service()
    
    if toggle:
        result = mac_service.toggle_dark_mode()
        return create_success_response({
            "success": result.success,
            "error": result.error
        }, "Dark mode toggled")
    else:
        result = mac_service.get_dark_mode()
        return create_success_response({
            "success": result.success,
            "dark_mode": result.output,
            "error": result.error
        }, "Retrieved dark mode status")


@agent_bp.post("/agent/mac/display/sleep")
def mac_sleep_display():
    """Put display to sleep."""
    mac_service = get_mac_command_service()
    result = mac_service.sleep_display()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Display sleeping" if result.success else "Failed to sleep display")


@agent_bp.post("/agent/mac/prevent-sleep")
def mac_prevent_sleep():
    """
    Prevent Mac from sleeping.
    
    Body: { duration_seconds: number (optional, default 3600) }
    """
    data = request.get_json(silent=True) or {}
    duration = data.get("duration_seconds", 3600)
    
    mac_service = get_mac_command_service()
    result = mac_service.prevent_sleep(duration_seconds=int(duration))
    
    return create_success_response({
        "success": result.success,
        "duration": duration,
        "error": result.error
    }, f"Preventing sleep for {duration}s" if result.success else "Failed to prevent sleep")


# =====================================================================
# WINDOW MANAGEMENT ENDPOINTS
# =====================================================================

@agent_bp.post("/agent/mac/window/minimize")
def mac_minimize_window():
    """
    Minimize a window.
    
    Body: { app_name: string (optional, uses frontmost if not provided) }
    """
    data = request.get_json(silent=True) or {}
    app_name = data.get("app_name")
    
    mac_service = get_mac_command_service()
    result = mac_service.minimize_window(app_name)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Window minimized" if result.success else "Failed to minimize window")


@agent_bp.post("/agent/mac/window/close")
def mac_close_window():
    """
    Close a window.
    
    Body: { app_name: string (optional, uses frontmost if not provided) }
    """
    data = request.get_json(silent=True) or {}
    app_name = data.get("app_name")
    
    mac_service = get_mac_command_service()
    result = mac_service.close_window(app_name)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Window closed" if result.success else "Failed to close window")


@agent_bp.post("/agent/mac/window/close-all")
def mac_close_all_windows():
    """
    Close all windows of an app.
    
    Body: { app_name: string }
    """
    data = request.get_json(silent=True) or {}
    app_name = data.get("app_name", "").strip()
    
    if not app_name:
        return create_error_response("app_name is required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.close_all_windows(app_name)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "All windows closed" if result.success else "Failed to close windows")


@agent_bp.post("/agent/mac/window/maximize")
def mac_maximize_window():
    """
    Maximize a window.
    
    Body: { app_name: string }
    """
    data = request.get_json(silent=True) or {}
    app_name = data.get("app_name", "").strip()
    
    if not app_name:
        return create_error_response("app_name is required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.maximize_window(app_name)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Window maximized" if result.success else "Failed to maximize window")


@agent_bp.post("/agent/mac/window/cycle")
def mac_cycle_windows():
    """Cycle through windows of current app (Cmd+`)."""
    mac_service = get_mac_command_service()
    result = mac_service.cycle_windows()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Cycled windows" if result.success else "Failed to cycle windows")


@agent_bp.post("/agent/mac/app/cycle")
def mac_cycle_apps():
    """Cycle through applications (Cmd+Tab)."""
    mac_service = get_mac_command_service()
    result = mac_service.cycle_apps()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Cycled apps" if result.success else "Failed to cycle apps")


# =====================================================================
# MISSION CONTROL & SPACES ENDPOINTS
# =====================================================================

@agent_bp.post("/agent/mac/mission-control")
def mac_mission_control():
    """Show or hide Mission Control."""
    data = request.get_json(silent=True) or {}
    hide = data.get("hide", False)
    
    mac_service = get_mac_command_service()
    if hide:
        result = mac_service.hide_mission_control()
    else:
        result = mac_service.show_mission_control()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Mission Control toggled")


@agent_bp.post("/agent/mac/show-desktop")
def mac_show_desktop():
    """Show Desktop."""
    mac_service = get_mac_command_service()
    result = mac_service.show_desktop()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Desktop shown" if result.success else "Failed to show desktop")


@agent_bp.post("/agent/mac/app-expose")
def mac_app_expose():
    """Show App Windows / App Exposé."""
    mac_service = get_mac_command_service()
    result = mac_service.show_app_windows()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "App windows shown" if result.success else "Failed to show app windows")


@agent_bp.post("/agent/mac/space/move")
def mac_move_space():
    """
    Move to a different Space.
    
    Body: { 
        direction: "left" | "right",
        space_number: number (optional, 1-9 to go to specific space)
    }
    """
    data = request.get_json(silent=True) or {}
    direction = data.get("direction")
    space_number = data.get("space_number")
    
    mac_service = get_mac_command_service()
    
    if space_number:
        result = mac_service.move_to_space(int(space_number))
    elif direction == "left":
        result = mac_service.move_to_space_left()
    elif direction == "right":
        result = mac_service.move_to_space_right()
    else:
        return create_error_response("direction or space_number is required", 400)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Moved to space" if result.success else "Failed to move to space")


# =====================================================================
# LAUNCHPAD & SPOTLIGHT ENDPOINTS
# =====================================================================

@agent_bp.post("/agent/mac/launchpad")
def mac_launchpad():
    """
    Open or close Launchpad.
    
    Body: { close: boolean (optional, default false) }
    """
    data = request.get_json(silent=True) or {}
    close = data.get("close", False)
    
    mac_service = get_mac_command_service()
    if close:
        result = mac_service.close_launchpad()
    else:
        result = mac_service.open_launchpad()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Launchpad toggled")


@agent_bp.post("/agent/mac/spotlight")
def mac_spotlight():
    """
    Open Spotlight or search for something.
    
    Body: { query: string (optional) }
    """
    data = request.get_json(silent=True) or {}
    query = data.get("query", "").strip()
    
    mac_service = get_mac_command_service()
    if query:
        result = mac_service.spotlight_search(query)
    else:
        result = mac_service.open_spotlight()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Spotlight opened")


# =====================================================================
# DOCK ENDPOINTS
# =====================================================================

@agent_bp.post("/agent/mac/dock/autohide")
def mac_dock_autohide():
    """Toggle or set Dock auto-hide."""
    data = request.get_json(silent=True) or {}
    show = data.get("show")
    
    mac_service = get_mac_command_service()
    if show is True:
        result = mac_service.show_dock()
    else:
        result = mac_service.toggle_dock_autohide()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Dock autohide toggled")


@agent_bp.post("/agent/mac/dock/restart")
def mac_dock_restart():
    """Restart the Dock."""
    mac_service = get_mac_command_service()
    result = mac_service.restart_dock()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Dock restarted")


@agent_bp.post("/agent/mac/dock/size")
def mac_dock_size():
    """
    Set Dock icon size.
    
    Body: { size: number (16-128) }
    """
    data = request.get_json(silent=True) or {}
    size = data.get("size")
    
    if size is None:
        return create_error_response("size is required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.set_dock_size(int(size))
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, f"Dock size set to {size}")


# =====================================================================
# FINDER ENDPOINTS
# =====================================================================

@agent_bp.post("/agent/mac/finder/new-window")
def mac_finder_new_window():
    """Open new Finder window."""
    mac_service = get_mac_command_service()
    result = mac_service.new_finder_window()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "New Finder window opened")


@agent_bp.post("/agent/mac/finder/go-to")
def mac_finder_go_to():
    """
    Go to folder in Finder.
    
    Body: { path: string }
    """
    data = request.get_json(silent=True) or {}
    path = data.get("path", "").strip()
    
    if not path:
        return create_error_response("path is required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.go_to_folder(path)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, f"Navigated to {path}")


@agent_bp.post("/agent/mac/finder/hidden-files")
def mac_finder_hidden_files():
    """
    Toggle hidden files in Finder.
    
    Body: { show: boolean }
    """
    data = request.get_json(silent=True) or {}
    show = data.get("show", True)
    
    mac_service = get_mac_command_service()
    result = mac_service.show_hidden_files(show)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Hidden files setting changed")


@agent_bp.post("/agent/mac/finder/restart")
def mac_finder_restart():
    """Restart Finder."""
    mac_service = get_mac_command_service()
    result = mac_service.restart_finder()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Finder restarted")


@agent_bp.get("/agent/mac/finder/selection")
def mac_finder_selection():
    """Get paths of selected items in Finder."""
    mac_service = get_mac_command_service()
    result = mac_service.get_selected_finder_items()
    
    return create_success_response({
        "success": result.success,
        "items": result.output,
        "error": result.error
    }, "Retrieved selection")


@agent_bp.post("/agent/mac/finder/reveal")
def mac_finder_reveal():
    """
    Reveal file in Finder.
    
    Body: { path: string }
    """
    data = request.get_json(silent=True) or {}
    path = data.get("path", "").strip()
    
    if not path:
        return create_error_response("path is required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.reveal_in_finder(path)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, f"Revealed {path}")


@agent_bp.post("/agent/mac/finder/quicklook")
def mac_finder_quicklook():
    """
    Quick Look a file.
    
    Body: { path: string (optional, uses selection if not provided) }
    """
    data = request.get_json(silent=True) or {}
    path = data.get("path")
    
    mac_service = get_mac_command_service()
    result = mac_service.quick_look(path)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Quick Look opened")


@agent_bp.post("/agent/mac/finder/eject")
def mac_finder_eject():
    """
    Eject a disk.
    
    Body: { disk_name: string }
    """
    data = request.get_json(silent=True) or {}
    disk_name = data.get("disk_name", "").strip()
    
    if not disk_name:
        return create_error_response("disk_name is required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.eject_disk(disk_name)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, f"Ejected {disk_name}")


@agent_bp.post("/agent/mac/finder/empty-trash")
def mac_finder_empty_trash():
    """Empty the Trash."""
    data = request.get_json(silent=True) or {}
    secure = data.get("secure", False)
    
    mac_service = get_mac_command_service()
    result = mac_service.empty_trash(secure=secure)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Trash emptied")


# =====================================================================
# TERMINAL ENDPOINTS
# =====================================================================

@agent_bp.post("/agent/mac/terminal/open")
def mac_terminal_open():
    """
    Open Terminal.
    
    Body: { path: string (optional) }
    """
    data = request.get_json(silent=True) or {}
    path = data.get("path")
    
    mac_service = get_mac_command_service()
    result = mac_service.open_terminal(path)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Terminal opened")


@agent_bp.post("/agent/mac/terminal/run")
def mac_terminal_run():
    """
    Run command in Terminal.
    
    Body: { 
        command: string,
        new_window: boolean (optional, default true)
    }
    """
    data = request.get_json(silent=True) or {}
    command = data.get("command", "").strip()
    new_window = data.get("new_window", True)
    
    if not command:
        return create_error_response("command is required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.terminal_run_command(command, new_window=new_window)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Command sent to Terminal")


@agent_bp.post("/agent/mac/terminal/new-tab")
def mac_terminal_new_tab():
    """Open new Terminal tab."""
    mac_service = get_mac_command_service()
    result = mac_service.new_terminal_tab()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "New tab opened")


@agent_bp.post("/agent/mac/terminal/clear")
def mac_terminal_clear():
    """Clear Terminal screen."""
    mac_service = get_mac_command_service()
    result = mac_service.clear_terminal()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Terminal cleared")


# =====================================================================
# PROCESS MANAGEMENT ENDPOINTS
# =====================================================================

@agent_bp.get("/agent/mac/process/list")
def mac_process_list():
    """
    List running processes.
    
    Query params: { filter: string (optional) }
    """
    filter_str = request.args.get("filter")
    
    mac_service = get_mac_command_service()
    result = mac_service.list_processes(filter_str)
    
    return create_success_response({
        "success": result.success,
        "processes": result.output,
        "error": result.error
    }, "Retrieved processes")


@agent_bp.post("/agent/mac/process/kill")
def mac_process_kill():
    """
    Kill a process.
    
    Body: { 
        pid: number (optional),
        name: string (optional),
        force: boolean (optional)
    }
    """
    data = request.get_json(silent=True) or {}
    pid = data.get("pid")
    name = data.get("name", "").strip()
    force = data.get("force", False)
    
    mac_service = get_mac_command_service()
    
    if pid:
        result = mac_service.kill_process_by_pid(int(pid), force=force)
    elif name:
        result = mac_service.kill_process_by_name(name, force=force)
    else:
        return create_error_response("pid or name is required", 400)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Process killed" if result.success else "Failed to kill process")


@agent_bp.get("/agent/mac/process/apps")
def mac_process_apps():
    """Get list of app processes with memory usage."""
    mac_service = get_mac_command_service()
    result = mac_service.get_app_processes()
    
    return create_success_response({
        "success": result.success,
        "apps": result.output,
        "error": result.error
    }, "Retrieved app processes")


@agent_bp.post("/agent/mac/app/force-quit")
def mac_app_force_quit():
    """
    Force quit an application.
    
    Body: { app_name: string }
    """
    data = request.get_json(silent=True) or {}
    app_name = data.get("app_name", "").strip()
    
    if not app_name:
        return create_error_response("app_name is required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.force_quit_app(app_name)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, f"Force quit {app_name}")


@agent_bp.post("/agent/mac/activity-monitor")
def mac_activity_monitor():
    """Open Activity Monitor."""
    mac_service = get_mac_command_service()
    result = mac_service.open_activity_monitor()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Activity Monitor opened")


# =====================================================================
# KEYBOARD SHORTCUT ENDPOINTS
# =====================================================================

@agent_bp.post("/agent/mac/key/press")
def mac_key_press():
    """
    Press a special key.
    
    Body: { 
        key: "return" | "escape" | "tab" | "space" | "delete" | 
             "up" | "down" | "left" | "right" | "f1"-"f12"
    }
    """
    data = request.get_json(silent=True) or {}
    key = data.get("key", "").lower().strip()
    
    mac_service = get_mac_command_service()
    
    key_map = {
        "return": mac_service.press_return,
        "enter": mac_service.press_return,
        "escape": mac_service.press_escape,
        "esc": mac_service.press_escape,
        "tab": mac_service.press_tab,
        "space": mac_service.press_space,
        "delete": mac_service.press_delete,
        "backspace": mac_service.press_delete,
        "up": mac_service.press_arrow_up,
        "down": mac_service.press_arrow_down,
        "left": mac_service.press_arrow_left,
        "right": mac_service.press_arrow_right,
    }
    
    if key in key_map:
        result = key_map[key]()
    elif key.startswith("f") and key[1:].isdigit():
        fn_num = int(key[1:])
        result = mac_service.press_function_key(fn_num)
    else:
        return create_error_response(f"Unknown key: {key}", 400)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, f"Pressed {key}")


@agent_bp.post("/agent/mac/shortcut")
def mac_shortcut():
    """
    Execute a keyboard shortcut.
    
    Body: { 
        shortcut: "copy" | "paste" | "cut" | "undo" | "redo" |
                  "select-all" | "save" | "save-as" | "new" | 
                  "open" | "print" | "find" | "find-replace" |
                  "zoom-in" | "zoom-out" | "zoom-reset" |
                  "refresh" | "force-refresh"
    }
    """
    data = request.get_json(silent=True) or {}
    shortcut = data.get("shortcut", "").lower().strip()
    
    mac_service = get_mac_command_service()
    
    shortcut_map = {
        "copy": mac_service.copy,
        "paste": mac_service.paste,
        "cut": mac_service.cut,
        "undo": mac_service.undo,
        "redo": mac_service.redo,
        "select-all": mac_service.select_all,
        "save": mac_service.save,
        "save-as": mac_service.save_as,
        "new": mac_service.new_file,
        "open": mac_service.open_file_dialog,
        "print": mac_service.print_dialog,
        "find": mac_service.find,
        "find-replace": mac_service.find_and_replace,
        "zoom-in": mac_service.zoom_in,
        "zoom-out": mac_service.zoom_out,
        "zoom-reset": mac_service.zoom_reset,
        "refresh": mac_service.refresh,
        "force-refresh": mac_service.force_refresh,
    }
    
    if shortcut not in shortcut_map:
        return create_error_response(f"Unknown shortcut: {shortcut}", 400)
    
    result = shortcut_map[shortcut]()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, f"Executed {shortcut}")


# =====================================================================
# WIFI ENDPOINTS
# =====================================================================

@agent_bp.post("/agent/mac/wifi/toggle")
def mac_wifi_toggle():
    """Toggle WiFi on/off."""
    mac_service = get_mac_command_service()
    result = mac_service.toggle_wifi()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "WiFi toggled")


@agent_bp.post("/agent/mac/wifi/on")
def mac_wifi_on():
    """Turn WiFi on."""
    mac_service = get_mac_command_service()
    result = mac_service.turn_wifi_on()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "WiFi turned on")


@agent_bp.post("/agent/mac/wifi/off")
def mac_wifi_off():
    """Turn WiFi off."""
    mac_service = get_mac_command_service()
    result = mac_service.turn_wifi_off()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "WiFi turned off")


@agent_bp.get("/agent/mac/wifi/current")
def mac_wifi_current():
    """Get current WiFi network name."""
    mac_service = get_mac_command_service()
    result = mac_service.get_current_wifi()
    
    return create_success_response({
        "success": result.success,
        "network": result.output,
        "error": result.error
    }, "Retrieved current WiFi")


@agent_bp.get("/agent/mac/wifi/networks")
def mac_wifi_networks():
    """List available WiFi networks."""
    mac_service = get_mac_command_service()
    result = mac_service.list_wifi_networks()
    
    return create_success_response({
        "success": result.success,
        "networks": result.output,
        "error": result.error
    }, "Retrieved WiFi networks")


@agent_bp.post("/agent/mac/wifi/connect")
def mac_wifi_connect():
    """
    Connect to WiFi network.
    
    Body: { 
        network: string,
        password: string (optional)
    }
    """
    data = request.get_json(silent=True) or {}
    network = data.get("network", "").strip()
    password = data.get("password")
    
    if not network:
        return create_error_response("network is required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.connect_wifi(network, password)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, f"Connected to {network}" if result.success else f"Failed to connect")


# =====================================================================
# POWER MANAGEMENT ENDPOINTS
# =====================================================================

@agent_bp.post("/agent/mac/power/shutdown")
def mac_power_shutdown():
    """Shutdown the Mac."""
    data = request.get_json(silent=True) or {}
    force = data.get("force", False)
    
    mac_service = get_mac_command_service()
    result = mac_service.shutdown(force=force)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Shutting down...")


@agent_bp.post("/agent/mac/power/restart")
def mac_power_restart():
    """Restart the Mac."""
    data = request.get_json(silent=True) or {}
    force = data.get("force", False)
    
    mac_service = get_mac_command_service()
    result = mac_service.restart(force=force)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Restarting...")


@agent_bp.post("/agent/mac/power/sleep")
def mac_power_sleep():
    """Put the Mac to sleep."""
    mac_service = get_mac_command_service()
    result = mac_service.sleep()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Going to sleep...")


@agent_bp.post("/agent/mac/power/logout")
def mac_power_logout():
    """Log out current user."""
    mac_service = get_mac_command_service()
    result = mac_service.logout()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Logging out...")


@agent_bp.post("/agent/mac/power/lock")
def mac_power_lock():
    """Lock the screen."""
    mac_service = get_mac_command_service()
    result = mac_service.lock_screen()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Screen locked")


@agent_bp.post("/agent/mac/screensaver")
def mac_screensaver():
    """Start screensaver."""
    mac_service = get_mac_command_service()
    result = mac_service.screensaver()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Screensaver started")


# =====================================================================
# ACCESSIBILITY ENDPOINTS
# =====================================================================

@agent_bp.post("/agent/mac/accessibility/zoom")
def mac_accessibility_zoom():
    """
    Toggle or control accessibility zoom.
    
    Body: { 
        action: "toggle" | "in" | "out"
    }
    """
    data = request.get_json(silent=True) or {}
    action = data.get("action", "toggle").lower()
    
    mac_service = get_mac_command_service()
    
    if action == "toggle":
        result = mac_service.toggle_zoom()
    elif action == "in":
        result = mac_service.zoom_in_accessibility()
    elif action == "out":
        result = mac_service.zoom_out_accessibility()
    else:
        return create_error_response(f"Unknown action: {action}", 400)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, f"Zoom {action}")


@agent_bp.post("/agent/mac/accessibility/invert-colors")
def mac_accessibility_invert():
    """Invert colors."""
    mac_service = get_mac_command_service()
    result = mac_service.invert_colors()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Colors inverted")


# =====================================================================
# SYSTEM PREFERENCES ENDPOINTS
# =====================================================================

@agent_bp.post("/agent/mac/settings")
def mac_open_settings():
    """
    Open System Preferences/Settings.
    
    Body: { 
        pane: string (optional) - "general", "security", "network", 
              "bluetooth", "sound", "keyboard", "trackpad", "displays",
              "notifications", "accessibility", "siri", etc.
    }
    """
    data = request.get_json(silent=True) or {}
    pane = data.get("pane")
    
    mac_service = get_mac_command_service()
    result = mac_service.open_system_preferences(pane)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "System Preferences opened")


# =====================================================================
# SCREENSHOT ENDPOINTS
# =====================================================================

@agent_bp.post("/agent/mac/screenshot/fullscreen")
def mac_screenshot_fullscreen():
    """
    Take fullscreen screenshot.
    
    Body: { file_path: string (optional) }
    """
    data = request.get_json(silent=True) or {}
    file_path = data.get("file_path")
    
    mac_service = get_mac_command_service()
    result = mac_service.screenshot_fullscreen(file_path)
    
    return create_success_response({
        "success": result.success,
        "file_path": file_path,
        "error": result.error
    }, "Screenshot taken")


@agent_bp.post("/agent/mac/screenshot/selection")
def mac_screenshot_selection():
    """
    Take screenshot of selection.
    
    Body: { file_path: string (optional) }
    """
    data = request.get_json(silent=True) or {}
    file_path = data.get("file_path")
    
    mac_service = get_mac_command_service()
    result = mac_service.screenshot_selection(file_path)
    
    return create_success_response({
        "success": result.success,
        "file_path": file_path,
        "error": result.error
    }, "Screenshot taken")


@agent_bp.post("/agent/mac/screenshot/clipboard")
def mac_screenshot_clipboard():
    """Take screenshot to clipboard."""
    mac_service = get_mac_command_service()
    result = mac_service.screenshot_to_clipboard()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Screenshot copied to clipboard")


@agent_bp.post("/agent/mac/screenshot/tool")
def mac_screenshot_tool():
    """Open screenshot/recording tool (Cmd+Shift+5)."""
    mac_service = get_mac_command_service()
    result = mac_service.open_screenshot_tool()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Screenshot tool opened")


# =====================================================================
# DATE & TIME ENDPOINTS
# =====================================================================

@agent_bp.get("/agent/mac/datetime")
def mac_datetime():
    """Get current date and time."""
    mac_service = get_mac_command_service()
    result = mac_service.get_datetime()
    
    return create_success_response({
        "success": result.success,
        "datetime": result.output,
        "error": result.error
    }, "Retrieved datetime")


@agent_bp.get("/agent/mac/uptime")
def mac_uptime():
    """Get system uptime."""
    mac_service = get_mac_command_service()
    result = mac_service.get_uptime()
    
    return create_success_response({
        "success": result.success,
        "uptime": result.output,
        "error": result.error
    }, "Retrieved uptime")


# =====================================================================
# USER INFO ENDPOINTS
# =====================================================================

@agent_bp.get("/agent/mac/user")
def mac_user_info():
    """Get current user info."""
    mac_service = get_mac_command_service()
    
    user_result = mac_service.get_current_user()
    home_result = mac_service.get_home_directory()
    hostname_result = mac_service.get_hostname()
    
    return create_success_response({
        "username": user_result.output,
        "home": home_result.output,
        "hostname": hostname_result.output
    }, "Retrieved user info")


# =====================================================================
# BROWSER CONTROL ENDPOINTS
# =====================================================================

@agent_bp.post("/agent/mac/browser/open")
def mac_browser_open():
    """
    Open a browser.
    
    Body: { 
        browser: "safari" | "chrome" | "firefox",
        url: string (optional)
    }
    """
    data = request.get_json(silent=True) or {}
    browser = data.get("browser", "safari").lower()
    url = data.get("url")
    
    mac_service = get_mac_command_service()
    
    browser_map = {
        "safari": mac_service.open_safari,
        "chrome": mac_service.open_chrome,
        "firefox": mac_service.open_firefox,
    }
    
    if browser not in browser_map:
        return create_error_response(f"Unknown browser: {browser}", 400)
    
    result = browser_map[browser](url)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, f"Opened {browser}")


@agent_bp.post("/agent/mac/browser/new-tab")
def mac_browser_new_tab():
    """Open new browser tab."""
    mac_service = get_mac_command_service()
    result = mac_service.new_browser_tab()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "New tab opened")


@agent_bp.post("/agent/mac/browser/close-tab")
def mac_browser_close_tab():
    """Close current browser tab."""
    mac_service = get_mac_command_service()
    result = mac_service.close_browser_tab()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Tab closed")


@agent_bp.post("/agent/mac/browser/back")
def mac_browser_back():
    """Navigate back in browser."""
    mac_service = get_mac_command_service()
    result = mac_service.navigate_back()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Navigated back")


@agent_bp.post("/agent/mac/browser/forward")
def mac_browser_forward():
    """Navigate forward in browser."""
    mac_service = get_mac_command_service()
    result = mac_service.navigate_forward()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Navigated forward")


@agent_bp.post("/agent/mac/browser/devtools")
def mac_browser_devtools():
    """Open developer tools."""
    mac_service = get_mac_command_service()
    result = mac_service.open_developer_tools()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Developer tools opened")


# =====================================================================
# GIT ENDPOINTS
# =====================================================================

@agent_bp.get("/agent/mac/git/status")
def mac_git_status():
    """
    Get git status.
    
    Query params: { path: string (optional) }
    """
    path = request.args.get("path", ".")
    
    mac_service = get_mac_command_service()
    result = mac_service.git_status(path)
    
    return create_success_response({
        "success": result.success,
        "status": result.output,
        "error": result.error
    }, "Retrieved git status")


@agent_bp.get("/agent/mac/git/log")
def mac_git_log():
    """
    Get git log.
    
    Query params: { 
        path: string (optional),
        count: number (optional, default 10)
    }
    """
    path = request.args.get("path", ".")
    count = int(request.args.get("count", 10))
    
    mac_service = get_mac_command_service()
    result = mac_service.git_log(path, count)
    
    return create_success_response({
        "success": result.success,
        "log": result.output,
        "error": result.error
    }, "Retrieved git log")


@agent_bp.get("/agent/mac/git/branch")
def mac_git_branch():
    """
    Get git branches.
    
    Query params: { path: string (optional) }
    """
    path = request.args.get("path", ".")
    
    mac_service = get_mac_command_service()
    result = mac_service.git_branch(path)
    
    return create_success_response({
        "success": result.success,
        "branches": result.output,
        "error": result.error
    }, "Retrieved git branches")


@agent_bp.post("/agent/mac/git/pull")
def mac_git_pull():
    """
    Git pull.
    
    Body: { path: string (optional) }
    """
    data = request.get_json(silent=True) or {}
    path = data.get("path", ".")
    
    mac_service = get_mac_command_service()
    result = mac_service.git_pull(path)
    
    return create_success_response({
        "success": result.success,
        "output": result.output,
        "error": result.error
    }, "Git pull completed")


@agent_bp.post("/agent/mac/git/push")
def mac_git_push():
    """
    Git push.
    
    Body: { path: string (optional) }
    """
    data = request.get_json(silent=True) or {}
    path = data.get("path", ".")
    
    mac_service = get_mac_command_service()
    result = mac_service.git_push(path)
    
    return create_success_response({
        "success": result.success,
        "output": result.output,
        "error": result.error
    }, "Git push completed")


# =====================================================================
# TEXT INPUT ENDPOINTS
# =====================================================================

@agent_bp.post("/agent/mac/type")
def mac_type_text():
    """
    Type text.
    
    Body: { 
        text: string,
        delay: number (optional, delay between characters in seconds),
        use_paste: boolean (optional, use clipboard paste for special chars)
    }
    """
    data = request.get_json(silent=True) or {}
    text = data.get("text", "")
    delay = data.get("delay", 0)
    use_paste = data.get("use_paste", False)
    
    if not text:
        return create_error_response("text is required", 400)
    
    mac_service = get_mac_command_service()
    
    if use_paste:
        result = mac_service.type_with_paste(text)
    else:
        result = mac_service.type_text(text, delay=float(delay))
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Text typed")


# =====================================================================
# MOUSE CONTROL ENDPOINTS (requires cliclick)
# =====================================================================

@agent_bp.post("/agent/mac/mouse/click")
def mac_mouse_click():
    """
    Click at coordinates (requires cliclick: brew install cliclick).
    
    Body: { 
        x: number,
        y: number,
        double: boolean (optional),
        right: boolean (optional)
    }
    """
    data = request.get_json(silent=True) or {}
    x = data.get("x")
    y = data.get("y")
    double = data.get("double", False)
    right = data.get("right", False)
    
    if x is None or y is None:
        return create_error_response("x and y are required", 400)
    
    mac_service = get_mac_command_service()
    
    if double:
        result = mac_service.mouse_double_click(int(x), int(y))
    elif right:
        result = mac_service.mouse_right_click(int(x), int(y))
    else:
        result = mac_service.mouse_click(int(x), int(y))
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, f"Clicked at {x}, {y}")


@agent_bp.post("/agent/mac/mouse/move")
def mac_mouse_move():
    """
    Move mouse to coordinates (requires cliclick).
    
    Body: { x: number, y: number }
    """
    data = request.get_json(silent=True) or {}
    x = data.get("x")
    y = data.get("y")
    
    if x is None or y is None:
        return create_error_response("x and y are required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.mouse_move(int(x), int(y))
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, f"Moved to {x}, {y}")


@agent_bp.post("/agent/mac/mouse/drag")
def mac_mouse_drag():
    """
    Drag from one point to another (requires cliclick).
    
    Body: { x1: number, y1: number, x2: number, y2: number }
    """
    data = request.get_json(silent=True) or {}
    x1 = data.get("x1")
    y1 = data.get("y1")
    x2 = data.get("x2")
    y2 = data.get("y2")
    
    if None in (x1, y1, x2, y2):
        return create_error_response("x1, y1, x2, y2 are required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.mouse_drag(int(x1), int(y1), int(x2), int(y2))
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, f"Dragged from {x1},{y1} to {x2},{y2}")


@agent_bp.get("/agent/mac/mouse/position")
def mac_mouse_position():
    """Get current mouse position (requires cliclick)."""
    mac_service = get_mac_command_service()
    result = mac_service.get_mouse_position()
    
    return create_success_response({
        "success": result.success,
        "position": result.output,
        "error": result.error
    }, "Retrieved mouse position")


# =====================================================================
# APP-SPECIFIC ENDPOINTS
# =====================================================================

@agent_bp.post("/agent/mac/app/vscode")
def mac_open_vscode():
    """
    Open VS Code.
    
    Body: { path: string (optional) }
    """
    data = request.get_json(silent=True) or {}
    path = data.get("path")
    
    mac_service = get_mac_command_service()
    result = mac_service.open_vscode(path)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "VS Code opened")


@agent_bp.post("/agent/mac/app/xcode")
def mac_open_xcode():
    """
    Open Xcode.
    
    Body: { path: string (optional) }
    """
    data = request.get_json(silent=True) or {}
    path = data.get("path")
    
    mac_service = get_mac_command_service()
    result = mac_service.open_xcode(path)
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Xcode opened")


@agent_bp.post("/agent/mac/app/notes")
def mac_open_notes():
    """Open Notes app."""
    mac_service = get_mac_command_service()
    result = mac_service.open_notes()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Notes opened")


@agent_bp.post("/agent/mac/app/calendar")
def mac_open_calendar():
    """Open Calendar app."""
    mac_service = get_mac_command_service()
    result = mac_service.open_calendar()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Calendar opened")


@agent_bp.post("/agent/mac/app/messages")
def mac_open_messages():
    """Open Messages app."""
    mac_service = get_mac_command_service()
    result = mac_service.open_messages()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Messages opened")


# =====================================================================
# MUSIC CONTROL ENDPOINTS
# =====================================================================

@agent_bp.post("/agent/mac/music/play-pause")
def mac_music_play_pause():
    """Toggle play/pause in Music app."""
    mac_service = get_mac_command_service()
    result = mac_service.music_play_pause()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Play/pause toggled")


@agent_bp.post("/agent/mac/music/next")
def mac_music_next():
    """Skip to next track."""
    mac_service = get_mac_command_service()
    result = mac_service.music_next_track()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Skipped to next track")


@agent_bp.post("/agent/mac/music/previous")
def mac_music_previous():
    """Go to previous track."""
    mac_service = get_mac_command_service()
    result = mac_service.music_previous_track()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Went to previous track")


@agent_bp.get("/agent/mac/music/current")
def mac_music_current():
    """Get current track info."""
    mac_service = get_mac_command_service()
    result = mac_service.music_get_current_track()
    
    return create_success_response({
        "success": result.success,
        "track": result.output,
        "error": result.error
    }, "Retrieved current track")


@agent_bp.post("/agent/mac/music/volume")
def mac_music_volume():
    """
    Set Music app volume.
    
    Body: { level: number (0-100) }
    """
    data = request.get_json(silent=True) or {}
    level = data.get("level")
    
    if level is None:
        return create_error_response("level is required", 400)
    
    mac_service = get_mac_command_service()
    result = mac_service.music_set_volume(int(level))
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, f"Music volume set to {level}")


# =====================================================================
# MEDIA KEYS ENDPOINTS
# =====================================================================

@agent_bp.post("/agent/mac/media/volume-up")
def mac_media_volume_up():
    """Press Volume Up key."""
    mac_service = get_mac_command_service()
    result = mac_service.media_volume_up()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Volume increased")


@agent_bp.post("/agent/mac/media/volume-down")
def mac_media_volume_down():
    """Press Volume Down key."""
    mac_service = get_mac_command_service()
    result = mac_service.media_volume_down()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Volume decreased")


@agent_bp.post("/agent/mac/brightness/up")
def mac_brightness_up():
    """Increase brightness."""
    mac_service = get_mac_command_service()
    result = mac_service.brightness_up()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Brightness increased")


@agent_bp.post("/agent/mac/brightness/down")
def mac_brightness_down():
    """Decrease brightness."""
    mac_service = get_mac_command_service()
    result = mac_service.brightness_down()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Brightness decreased")


# =====================================================================
# SIRI ENDPOINT
# =====================================================================

@agent_bp.post("/agent/mac/siri")
def mac_siri():
    """Activate Siri."""
    mac_service = get_mac_command_service()
    result = mac_service.activate_siri()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Siri activated")


# =====================================================================
# DO NOT DISTURB ENDPOINT
# =====================================================================

@agent_bp.post("/agent/mac/do-not-disturb")
def mac_do_not_disturb():
    """Toggle Do Not Disturb."""
    mac_service = get_mac_command_service()
    result = mac_service.toggle_do_not_disturb()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Do Not Disturb toggled")


# =====================================================================
# BLUETOOTH ENDPOINT
# =====================================================================

@agent_bp.get("/agent/mac/bluetooth/status")
def mac_bluetooth_status():
    """Get Bluetooth status."""
    mac_service = get_mac_command_service()
    result = mac_service.get_bluetooth_status()
    
    return create_success_response({
        "success": result.success,
        "status": result.output,
        "error": result.error
    }, "Retrieved Bluetooth status")


@agent_bp.post("/agent/mac/bluetooth/toggle")
def mac_bluetooth_toggle():
    """Toggle Bluetooth."""
    mac_service = get_mac_command_service()
    result = mac_service.toggle_bluetooth()
    
    return create_success_response({
        "success": result.success,
        "error": result.error
    }, "Bluetooth toggled")
