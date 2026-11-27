"""
Sensei Mode API Routes
=====================

Interactive learning mode with doubt-handling after each scene.

Endpoints:
- POST /sensei/start - Start a new Sensei session
- GET /sensei/status/<session_id> - Get session status
- POST /sensei/next/<session_id> - Advance to next scene
- POST /sensei/doubt/<session_id> - Submit a doubt for the current scene
- DELETE /sensei/<session_id> - End a session
"""

from __future__ import annotations

import os
import logging
from flask import Blueprint, request

try:
    from ..utils import create_success_response, create_error_response
    from ..services.sensei_mode_service import (
        create_session,
        get_session,
        delete_session,
        generate_scenes_for_session,
        generate_doubt_extension,
        advance_to_next_scene,
        get_session_status,
        apply_space_management,
    )
except ImportError:
    # Fallback for test environments
    from backend.new_backend.utils import create_success_response, create_error_response
    from backend.new_backend.services.sensei_mode_service import (
        create_session,
        get_session,
        delete_session,
        generate_scenes_for_session,
        generate_doubt_extension,
        advance_to_next_scene,
        get_session_status,
        apply_space_management,
    )

logger = logging.getLogger(__name__)

sensei_bp = Blueprint("sensei", __name__)


def _get_call_openrouter():
    """Get the OpenRouter API call function from generate.py"""
    try:
        from .generate import call_openrouter
        return call_openrouter
    except ImportError:
        try:
            from backend.new_backend.routes.generate import call_openrouter
            return call_openrouter
        except ImportError:
            # Minimal fallback for testing
            def dummy_call(*args, **kwargs):
                return '{"scenes": []}'
            return dummy_call


@sensei_bp.post("/sensei/start")
def start_sensei_session():
    """
    Start a new Sensei mode session.
    
    Body (JSON):
        topic: str - The topic to teach
        num_scenes: int (optional, default 5) - Number of initial scenes
        language: str (optional, default "en") - Language for content
    
    Returns:
        session_id, scenes list, status
    """
    data = request.get_json(silent=True) or {}
    topic = data.get("topic", "").strip()
    
    if not topic:
        return create_error_response("topic is required", 400)
    
    num_scenes = int(data.get("num_scenes", 5))
    if num_scenes < 1 or num_scenes > 10:
        num_scenes = 5
    
    language = data.get("language", "en")
    
    try:
        # Create session
        session = create_session(topic=topic, num_scenes=num_scenes, language=language)
        
        # Generate scenes using video mode LLM pipeline
        call_openrouter = _get_call_openrouter()
        scenes = generate_scenes_for_session(session, call_openrouter)
        
        if not scenes:
            return create_error_response("Failed to generate scenes", 500)
        
        return create_success_response({
            "session_id": session.session_id,
            "topic": session.topic,
            "num_scenes": len(scenes),
            "scenes": [
                {
                    "index": i + 1,
                    "title": s.get("scene_title", f"Scene {i+1}"),
                    "duration": s.get("duration", 20),
                    "key_concept": s.get("key_concept", ""),
                }
                for i, s in enumerate(scenes)
            ],
            "status": session.status,
        }, "Sensei session started")
        
    except Exception as e:
        logger.exception(f"[sensei] Failed to start session: {e}")
        return create_error_response(f"Failed to start session: {e}", 500)


@sensei_bp.get("/sensei/status/<session_id>")
def get_status(session_id: str):
    """Get current status of a Sensei session."""
    status = get_session_status(session_id)
    if "error" in status:
        return create_error_response(status["error"], 404)
    return create_success_response(status, "Session status")


@sensei_bp.post("/sensei/next/<session_id>")
def next_scene(session_id: str):
    """
    Advance to the next scene in the session.
    
    Returns the next scene details including manim_code and script.
    After viewing, the frontend should call /sensei/doubt or /sensei/skip.
    """
    session = get_session(session_id)
    if not session:
        return create_error_response("Session not found", 404)
    
    result = advance_to_next_scene(session)
    
    if result.get("status") == "completed":
        return create_success_response({
            "status": "completed",
            "message": "All scenes completed! Great learning session.",
            "doubts_asked": len(session.doubts),
        }, "Session completed")
    
    scene = result.get("scene", {})
    return create_success_response({
        "status": "playing",
        "scene_index": result.get("scene_index"),
        "total_scenes": result.get("total_scenes"),
        "scene": {
            "title": scene.get("scene_title", ""),
            "script": scene.get("script", ""),
            "manim_code": scene.get("manim_code", ""),
            "duration": scene.get("duration", 20),
            "key_concept": scene.get("key_concept", ""),
        },
    }, "Next scene ready")


@sensei_bp.post("/sensei/doubt/<session_id>")
def submit_doubt(session_id: str):
    """
    Submit a doubt about the current scene.
    
    Body (JSON):
        doubt: str - The user's question or doubt
    
    Returns:
        Extension scene data including script and manim_code
    """
    session = get_session(session_id)
    if not session:
        return create_error_response("Session not found", 404)
    
    data = request.get_json(silent=True) or {}
    doubt_text = data.get("doubt", "").strip()
    
    if not doubt_text:
        return create_error_response("doubt text is required", 400)
    
    try:
        call_openrouter = _get_call_openrouter()
        extension = generate_doubt_extension(session, doubt_text, call_openrouter)
        
        if "error" in extension:
            return create_error_response(extension["error"], 500)
        
        # Get the original scene code for space management
        if session.current_scene > 0 and session.current_scene <= len(session.scenes):
            original_scene = session.scenes[session.current_scene - 1]
            original_code = original_scene.get("manim_code", "")
            
            # Combine with space management
            combined_code = apply_space_management(
                original_code,
                extension.get("manim_code", ""),
                extension.get("space_management", "fade_out"),
            )
            extension["combined_manim_code"] = combined_code
        
        return create_success_response({
            "session_id": session_id,
            "scene_index": session.current_scene,
            "doubt": doubt_text,
            "extension_script": extension.get("extension_script", ""),
            "manim_code": extension.get("manim_code", ""),
            "combined_manim_code": extension.get("combined_manim_code", ""),
            "space_management": extension.get("space_management", "fade_out"),
            "status": "awaiting_doubt",  # Can submit more doubts or continue
        }, "Doubt extension generated")
        
    except Exception as e:
        logger.exception(f"[sensei] Failed to process doubt: {e}")
        return create_error_response(f"Failed to process doubt: {e}", 500)


@sensei_bp.post("/sensei/skip/<session_id>")
def skip_doubt(session_id: str):
    """Skip doubt phase and move to the next scene."""
    session = get_session(session_id)
    if not session:
        return create_error_response("Session not found", 404)
    
    # Update status and advance
    session.status = "playing"
    return create_success_response({
        "session_id": session_id,
        "current_scene": session.current_scene,
        "message": "Doubt phase skipped. Use /sensei/next to get the next scene.",
    }, "Doubt skipped")


@sensei_bp.delete("/sensei/<session_id>")
def end_session(session_id: str):
    """End a Sensei session and clean up resources."""
    if delete_session(session_id):
        return create_success_response({
            "session_id": session_id,
            "deleted": True,
        }, "Session ended")
    return create_error_response("Session not found", 404)


@sensei_bp.get("/sensei/scene/<session_id>/<int:scene_index>")
def get_scene(session_id: str, scene_index: int):
    """
    Get a specific scene by index.
    
    Args:
        session_id: The session ID
        scene_index: 1-based scene index
    
    Returns:
        Scene details including manim_code
    """
    session = get_session(session_id)
    if not session:
        return create_error_response("Session not found", 404)
    
    if scene_index < 1 or scene_index > len(session.scenes):
        return create_error_response(f"Invalid scene index (1-{len(session.scenes)})", 400)
    
    scene = session.scenes[scene_index - 1]
    return create_success_response({
        "session_id": session_id,
        "scene_index": scene_index,
        "total_scenes": len(session.scenes),
        "scene": {
            "title": scene.get("scene_title", ""),
            "script": scene.get("script", ""),
            "manim_code": scene.get("manim_code", ""),
            "duration": scene.get("duration", 20),
            "key_concept": scene.get("key_concept", ""),
        },
    }, f"Scene {scene_index}")
