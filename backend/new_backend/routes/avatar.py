"""
Avatar Controller Routes

API for controlling VRM avatar animations and poses.
Integrated with voice assistant for natural conversational gestures.
"""

from flask import Blueprint, request
from ..utils import create_success_response, create_error_response
import logging

avatar_bp = Blueprint("avatar", __name__)
logger = logging.getLogger(__name__)

# Valid pose/gesture types
VALID_GESTURES = {
    "wave", "bow", "think", "point", "excited", "sad", "nod", "shake_head", "none"
}

VALID_ANIMATION_STATES = {
    "idle", "walking", "approaching", "retreating", "gesture"
}


@avatar_bp.post("/avatar/pose")
def set_avatar_pose():
    """
    Set avatar pose/gesture.
    
    Body: {
        gesture: string (wave, bow, think, point, excited, sad, nod, shake_head, none),
        animation_state: string (idle, walking, approaching, retreating),
        intensity: float (0-1, optional, default 1),
        duration: float (seconds, optional)
    }
    
    Returns: { gesture, animation_state, applied: true }
    """
    data = request.get_json(silent=True) or {}
    
    gesture = (data.get("gesture") or "none").strip().lower()
    animation_state = (data.get("animation_state") or "idle").strip().lower()
    intensity = float(data.get("intensity", 1.0))
    duration = data.get("duration")
    
    if gesture not in VALID_GESTURES:
        return create_error_response(f"Invalid gesture: {gesture}. Valid: {VALID_GESTURES}", 400)
    
    if animation_state not in VALID_ANIMATION_STATES:
        return create_error_response(f"Invalid animation_state: {animation_state}. Valid: {VALID_ANIMATION_STATES}", 400)
    
    intensity = max(0, min(1, intensity))
    
    return create_success_response({
        "gesture": gesture,
        "animation_state": animation_state,
        "intensity": intensity,
        "duration": duration,
        "applied": True
    }, f"Avatar pose set: {gesture}")


@avatar_bp.post("/avatar/approach")
def avatar_approach():
    """Make the avatar walk toward the camera."""
    return create_success_response({
        "animation_state": "approaching",
        "applied": True
    }, "Avatar approaching camera")


@avatar_bp.post("/avatar/retreat")
def avatar_retreat():
    """Make the avatar walk away from the camera."""
    return create_success_response({
        "animation_state": "retreating", 
        "applied": True
    }, "Avatar retreating from camera")


@avatar_bp.get("/avatar/gestures")
def list_gestures():
    """List all available gestures and animation states."""
    return create_success_response({
        "gestures": list(VALID_GESTURES),
        "animation_states": list(VALID_ANIMATION_STATES),
        "gesture_descriptions": {
            "wave": "Friendly wave with right hand",
            "bow": "Respectful bow forward",
            "think": "Thinking pose with hand on chin",
            "point": "Pointing forward with right hand",
            "excited": "Jump with arms raised",
            "sad": "Droopy posture looking down",
            "nod": "Nodding head up and down",
            "shake_head": "Shaking head side to side",
            "none": "No gesture (return to idle)"
        }
    }, "Available gestures")


def parse_pose_from_text(text: str) -> dict:
    """
    Parse natural language to extract pose/gesture commands.
    Used by voice assistant to detect when user asks avatar to do something.
    
    Returns: { gesture: str | None, animation_state: str | None }
    """
    text_lower = text.lower()
    
    result = {"gesture": None, "animation_state": None}
    
    # Gesture detection patterns
    if any(w in text_lower for w in ["wave", "hi", "hello", "hey", "greet"]):
        result["gesture"] = "wave"
    elif any(w in text_lower for w in ["bow", "respect", "thank"]):
        result["gesture"] = "bow"
    elif any(w in text_lower for w in ["think", "hmm", "ponder", "consider", "wondering"]):
        result["gesture"] = "think"
    elif any(w in text_lower for w in ["point", "look at", "there", "show me"]):
        result["gesture"] = "point"
    elif any(w in text_lower for w in ["excited", "yay", "hooray", "celebrate", "happy", "great"]):
        result["gesture"] = "excited"
    elif any(w in text_lower for w in ["sad", "sorry", "apolog", "unfortunate"]):
        result["gesture"] = "sad"
    elif any(w in text_lower for w in ["nod", "yes", "agree", "correct", "right"]):
        result["gesture"] = "nod"
    elif any(w in text_lower for w in ["shake", "no", "disagree", "wrong", "incorrect"]):
        result["gesture"] = "shake_head"
    
    # Animation state detection
    if any(w in text_lower for w in ["come closer", "approach", "come here", "closer"]):
        result["animation_state"] = "approaching"
    elif any(w in text_lower for w in ["step back", "retreat", "go away", "move back", "further"]):
        result["animation_state"] = "retreating"
    elif any(w in text_lower for w in ["walk", "walking", "move around"]):
        result["animation_state"] = "walking"
    
    return result
