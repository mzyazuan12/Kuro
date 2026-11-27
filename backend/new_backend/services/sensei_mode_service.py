"""
Sensei Mode Service
==================

Interactive video learning mode where users can ask doubts after each scene.
This module provides:
- Session management for multi-scene interactive flows
- Scene generation reusing video mode animation logic
- Doubt handling with scene extension
- Space management (scroll up or fade content to accommodate extensions)
"""

from __future__ import annotations

import json
import logging
import os
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)

# In-memory session store (for simplicity; use Redis in production)
_sessions: dict[str, "SenseiSession"] = {}
_sessions_lock = Lock()


@dataclass
class SceneResult:
    """Result of rendering a single scene."""
    scene_index: int
    video_path: str | None
    audio_path: str | None
    title: str
    script: str
    duration: float
    manim_code: str
    error: str | None = None


@dataclass
class DoubtExtension:
    """Result of processing a user doubt."""
    doubt_text: str
    extension_video_path: str | None
    extension_script: str
    error: str | None = None


@dataclass
class SenseiSession:
    """Tracks state for an interactive Sensei mode session."""
    session_id: str
    topic: str
    num_scenes: int = 5
    current_scene: int = 0
    scenes: list[dict] = field(default_factory=list)
    rendered_scenes: list[SceneResult] = field(default_factory=list)
    doubts: list[DoubtExtension] = field(default_factory=list)
    status: str = "initialized"  # initialized, generating, ready, playing, awaiting_doubt, extending, completed
    created_at: float = field(default_factory=time.time)
    last_updated: float = field(default_factory=time.time)
    render_output_dir: str = "/tmp/sensei_output"
    model_used: str | None = None
    language: str = "en"
    
    def to_dict(self) -> dict:
        """Serialize to JSON-safe dict."""
        return {
            "session_id": self.session_id,
            "topic": self.topic,
            "num_scenes": self.num_scenes,
            "current_scene": self.current_scene,
            "total_scenes": len(self.scenes),
            "rendered_count": len(self.rendered_scenes),
            "doubts_asked": len(self.doubts),
            "status": self.status,
            "created_at": self.created_at,
            "last_updated": self.last_updated,
        }


def create_session(topic: str, num_scenes: int = 5, language: str = "en") -> SenseiSession:
    """Create a new Sensei session."""
    session_id = uuid.uuid4().hex[:12]
    session = SenseiSession(
        session_id=session_id,
        topic=topic,
        num_scenes=num_scenes,
        language=language,
        render_output_dir=f"/tmp/sensei_output/{session_id}",
    )
    Path(session.render_output_dir).mkdir(parents=True, exist_ok=True)
    
    with _sessions_lock:
        _sessions[session_id] = session
    
    logger.info(f"[sensei] Created session {session_id} for topic: {topic}")
    return session


def get_session(session_id: str) -> Optional[SenseiSession]:
    """Retrieve an existing session."""
    with _sessions_lock:
        return _sessions.get(session_id)


def delete_session(session_id: str) -> bool:
    """Delete a session and clean up resources."""
    with _sessions_lock:
        if session_id in _sessions:
            del _sessions[session_id]
            return True
    return False


def generate_scenes_for_session(
    session: SenseiSession,
    call_openrouter_fn: Callable[..., str],
) -> list[dict]:
    """
    Generate initial scenes for a Sensei session.
    
    Reuses video mode prompt engineering but generates fewer, more focused scenes.
    
    Args:
        session: The Sensei session
        call_openrouter_fn: Function to call OpenRouter API (matches generate.py signature)
    
    Returns:
        List of scene dictionaries with title, script, manim_code, duration
    """
    session.status = "generating"
    session.last_updated = time.time()
    
    model = (
        os.getenv("OPENROUTER_VIDEO_MODEL")
        or os.getenv("OPENROUTER_CHAT_MODEL")
        or "xiaomi/mimo-v2-flash"
    )
    session.model_used = model
    
    # Sensei mode prompt: fewer scenes, more interactive focus
    system_prompt = r"""You are an elite Educational Content Architect creating interactive learning videos.
Output strictly valid JSON: {"scenes": [{"scene_title": str, "script": str, "manim_code": str, "duration": int, "key_concept": str}]}.

### SENSEI MODE REQUIREMENTS
- Generate EXACTLY the requested number of scenes (typically 5)
- Each scene should be self-contained but build on previous concepts
- Include a "key_concept" field summarizing the main idea (for doubt context)
- Make each scene substantial - students may ask follow-up questions

### SCENE STRUCTURE
- Each scene: 15-25 seconds
- Clear, focused explanation of ONE concept per scene
- Use engaging visuals that can be extended if user asks questions

### PRODUCTION STANDARDS (3Blue1Brown Level)
- Visual-first explanations with minimal text
- Use morphing, transforms, and smooth animations
- Emphasis via GlowHighlight, Circumscribe, Flash (NO pointer arrows)
- VGroup for grouping, never Group()
- LaTeX ONLY in SafeMathTex/SafeTex with raw strings r"..."

### COMPONENT SIGNATURES
- TitleBlock(text, subtitle=None) - scene header
- TwoColumnLayout(left_mobj=None, right_mobj=None) - use .left/.right properties
- ContentColumn(*items, align='center', max_width=7.5, buff=0.5)
- QuickTable(headers=['Col'], rows=[['a']]) - PLAIN STRINGS ONLY
- SafeText(text, font_size=28) - for regular text
- SafeMathTex(r"...") - for LaTeX math

### FORBIDDEN
- NEVER import manim_physics or external plugins
- NEVER use Group() (use VGroup instead)
- NEVER pass label= parameter to any component
- NEVER use pointer arrows for emphasis"""

    user_prompt = f"""Topic: {session.topic}
Language: {session.language}
Number of scenes to generate: {session.num_scenes}

Create {session.num_scenes} comprehensive, interactive-ready scenes on this topic.
Each scene should be self-contained but flow as part of a coherent lesson.
Include engaging Manim visualizations that could be extended if a student asks questions."""

    try:
        raw_response = call_openrouter_fn(
            model,
            user_prompt,
            system_prompt,
            temperature=0.3,
            max_tokens=16000,
            extra_payload={"response_format": {"type": "json_object"}},
        )
        
        if not raw_response:
            logger.error("[sensei] Empty response from LLM")
            session.status = "error"
            return []
        
        # Parse JSON
        data = json.loads(raw_response)
        scenes = data.get("scenes", [])
        
        if not scenes:
            logger.error("[sensei] No scenes in LLM response")
            session.status = "error"
            return []
        
        session.scenes = scenes
        session.status = "ready"
        session.last_updated = time.time()
        logger.info(f"[sensei] Generated {len(scenes)} scenes for session {session.session_id}")
        return scenes
        
    except json.JSONDecodeError as e:
        logger.error(f"[sensei] JSON parse error: {e}")
        session.status = "error"
        return []
    except Exception as e:
        logger.error(f"[sensei] Scene generation error: {e}")
        session.status = "error"
        return []


def generate_doubt_extension(
    session: SenseiSession,
    doubt_text: str,
    call_openrouter_fn: Callable[..., str],
) -> dict:
    """
    Generate an extension scene to answer a user's doubt.
    
    Args:
        session: The Sensei session
        doubt_text: The user's question/doubt
        call_openrouter_fn: Function to call OpenRouter API
    
    Returns:
        Dict with extension manim_code, script, and metadata
    """
    if session.current_scene < 1 or session.current_scene > len(session.scenes):
        return {"error": "Invalid scene index for doubt extension"}
    
    session.status = "extending"
    session.last_updated = time.time()
    
    current_scene = session.scenes[session.current_scene - 1]
    
    model = session.model_used or os.getenv("OPENROUTER_VIDEO_MODEL") or "xiaomi/mimo-v2-flash"
    
    system_prompt = r"""You are an expert tutor creating a visual explanation to answer a student's question.
Output strictly valid JSON: {"extension_script": str, "manim_code": str, "space_management": str}.

### REQUIREMENTS
- Address the student's doubt directly and thoroughly
- Create NEW visuals that extend/complement the previous scene
- Use the SAME visual style and components as the original scene
- Keep the extension focused (15-30 seconds)

### SPACE MANAGEMENT OPTIONS (choose one for "space_management"):
- "scroll_up": Scroll existing content upward to make room below (best for adding more detail)
- "fade_out": Fade out some existing content to replace with new (best for corrections/alternatives)
- "overlay": Add new content as overlay without modifying existing (for quick clarifications)

### COMPONENT SIGNATURES (SAME AS ORIGINAL)
- TitleBlock(text, subtitle=None)
- SafeText(text, font_size=28)
- SafeMathTex(r"...") for LaTeX
- ContentColumn(*items)
- TwoColumnLayout(left, right)

### FORBIDDEN
- NEVER import manim_physics
- NEVER use Group() (use VGroup)
- NEVER pass label= parameter"""

    user_prompt = f"""Original Topic: {session.topic}
Original Scene Title: {current_scene.get('scene_title', 'Unknown')}
Original Scene Script: {current_scene.get('script', '')}
Key Concept: {current_scene.get('key_concept', '')}
Original Manim Code: {current_scene.get('manim_code', '')[:500]}...

Student's Doubt/Question: {doubt_text}

Create an extension scene that:
1. Directly addresses the student's question
2. Uses compatible visuals with the original scene
3. Includes space management strategy to avoid overlap"""

    try:
        raw_response = call_openrouter_fn(
            model,
            user_prompt,
            system_prompt,
            temperature=0.3,
            max_tokens=8000,
            extra_payload={"response_format": {"type": "json_object"}},
        )
        
        if not raw_response:
            session.status = "awaiting_doubt"
            return {"error": "Empty response from LLM"}
        
        data = json.loads(raw_response)
        
        # Record the doubt extension
        extension = DoubtExtension(
            doubt_text=doubt_text,
            extension_video_path=None,  # Will be set after rendering
            extension_script=data.get("extension_script", ""),
        )
        session.doubts.append(extension)
        session.status = "awaiting_doubt"
        session.last_updated = time.time()
        
        return {
            "extension_script": data.get("extension_script", ""),
            "manim_code": data.get("manim_code", ""),
            "space_management": data.get("space_management", "fade_out"),
            "session_id": session.session_id,
            "scene_index": session.current_scene,
        }
        
    except json.JSONDecodeError as e:
        logger.error(f"[sensei] Doubt extension JSON parse error: {e}")
        session.status = "awaiting_doubt"
        return {"error": f"Failed to parse LLM response: {e}"}
    except Exception as e:
        logger.error(f"[sensei] Doubt extension error: {e}")
        session.status = "awaiting_doubt"
        return {"error": str(e)}


def advance_to_next_scene(session: SenseiSession) -> dict:
    """
    Advance session to the next scene.
    
    Returns status dict indicating what's next.
    """
    if session.current_scene >= len(session.scenes):
        session.status = "completed"
        return {"status": "completed", "message": "All scenes completed"}
    
    session.current_scene += 1
    session.status = "playing"
    session.last_updated = time.time()
    
    return {
        "status": "playing",
        "scene_index": session.current_scene,
        "total_scenes": len(session.scenes),
        "scene": session.scenes[session.current_scene - 1] if session.scenes else None,
    }


def get_session_status(session_id: str) -> dict:
    """Get current status of a session."""
    session = get_session(session_id)
    if not session:
        return {"error": "Session not found"}
    
    return session.to_dict()


def apply_space_management(base_code: str, extension_code: str, strategy: str) -> str:
    """
    Apply space management to combine base scene code with extension.
    
    Args:
        base_code: Original scene Manim code
        extension_code: Extension scene Manim code  
        strategy: "scroll_up", "fade_out", or "overlay"
    
    Returns:
        Combined Manim code with space management applied
    """
    # This helper generates the combined code that the renderer will execute
    if strategy == "scroll_up":
        combined = f'''
# === ORIGINAL SCENE ===
{base_code}

# === SPACE MANAGEMENT: SCROLL UP ===
try:
    # Shift all existing content up to make room
    for mob in self.mobjects:
        self.play(mob.animate.shift(UP * 2), run_time=0.5)
except Exception:
    pass

# === DOUBT EXTENSION ===
{extension_code}
'''
    elif strategy == "fade_out":
        combined = f'''
# === ORIGINAL SCENE ===
{base_code}

# === SPACE MANAGEMENT: FADE OUT OLD CONTENT ===
try:
    # Fade out non-essential content to make room
    to_fade = [m for m in self.mobjects if not getattr(m, '_kodisc_hud', False)]
    if to_fade:
        self.play(*[FadeOut(m) for m in to_fade[:3]], run_time=0.5)
except Exception:
    pass

# === DOUBT EXTENSION ===
{extension_code}
'''
    else:  # overlay
        combined = f'''
# === ORIGINAL SCENE ===
{base_code}

# === DOUBT EXTENSION (OVERLAY) ===
{extension_code}
'''
    
    return combined
