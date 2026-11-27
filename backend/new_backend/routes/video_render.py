from __future__ import annotations

from flask import Blueprint, request, send_from_directory, make_response
from ..utils import create_success_response, create_error_response
from backend.kodisc_renderer import KodiscRenderer
# Remove whiteboard renderer import - always use manim
import os
from pathlib import Path
from ..services.objaverse_service import ObjaverseFetcher
from ..services.mesh_to_manim import load_wireframe_edges


video_render_bp = Blueprint("video_render", __name__)


@video_render_bp.post("/video/render")
def render_video():
    data = request.get_json(silent=True) or {}
    scenes = data.get("scenes") or []
    add_random_model = bool(data.get("add_random_model"))
    model_tags = data.get("model_tags") or []
    # Always use manim rendering - remove render_type parameter
    render_type = "manim"  # Force manim rendering
    
    if not scenes:
        return create_error_response("scenes array is required", 400)

    # Validate scenes
    for i, scene in enumerate(scenes):
        if not isinstance(scene, dict):
            return create_error_response(f"Scene {i} must be an object", 400)
        if "title" not in scene:
            return create_error_response(f"Scene {i} missing title", 400)
        if "script" not in scene:
            return create_error_response(f"Scene {i} missing script", 400)
        # Only require manim_code for manim rendering
        if render_type == "manim" and "manim_code" not in scene:
            return create_error_response(f"Scene {i} missing manim_code", 400)

    # Always use KodiscRenderer for manim rendering
    renderer = KodiscRenderer(output_dir="/tmp/video_output")
        
    if data.get("clear_cache") or data.get("rebuild"):
        try:
            renderer.clear_cache()
        except Exception:
            pass
    rendered_paths = []
    # Lightweight validators (local to keep route self-contained)
    import re as _re
    import ast as _ast
    def _strip_code_fences(src: str) -> str:
        try:
            s = (src or "").strip()
            if s.startswith("```"):
                s = s.split("\n", 1)[1] if "\n" in s else s
                if s.endswith("```"):
                    s = s.rsplit("\n", 1)[0]
            if s.lower().startswith("python\n"):
                s = s.split("\n", 1)[1]
            return s.strip()
        except Exception:
            return src or ""
    def _validate_basic(code: str) -> tuple[bool, list[str]]:
        errs: list[str] = []
        if not code.strip():
            return False, ["empty code"]
        try:
            _ast.parse(code)
        except SyntaxError as e:
            errs.append(f"syntax error at line {getattr(e, 'lineno', '?')}: {getattr(e, 'msg', str(e))}")
            return False, errs
        except Exception as e:
            errs.append(f"parse error: {e}")
            return False, errs
        if not _re.search(r"class\s+[A-Za-z_][A-Za-z0-9_]*\s*\(\s*(?:ThreeDScene|Scene)\s*\)\s*:", code):
            errs.append("missing Scene/ThreeDScene class")
        if not _re.search(r"def\s+construct\s*\(\s*self\s*\)\s*:", code):
            errs.append("missing construct(self)")
        return (len(errs) == 0, errs)

    for idx, s in enumerate(scenes):
        # Always use manim rendering - remove whiteboard path
        # Manim rendering path
        code = s.get("manim_code") or s.get("script")
        if not code:
            continue
        # Clean minimal and validate
        code = _strip_code_fences(code)
        ok, errs = _validate_basic(code)
        if not ok:
            if os.getenv("STRICT_VALIDATION") in ("1","true","yes","on"):
                # Skip rendering this scene in strict mode
                continue
            # Use better educational template instead of just error message
            try:
                from backend.services.validation_service import UnifiedValidationService
                validator = UnifiedValidationService()
                code = validator._create_minimal_template()
            except Exception:
                # Fallback to simple scene if template fails
                err_line = ("; ".join((errs or [])[:1]) or "invalid")[:120]
                # Better sanitization for error messages with quotes
                safe_msg = (err_line
                    .replace('\\', '\\\\')  # Escape backslashes first
                    .replace('"', '\\"')  # Escape double quotes
                    .replace("'", "\\'")  # Escape single quotes
                    .replace('\n', ' ')   # Replace newlines
                    .replace('\r', ' ')   # Replace carriage returns
                    .replace('\t', ' ')   # Replace tabs
                )
                if len(safe_msg) > 100:
                    safe_msg = safe_msg[:97] + "..."
                code = (
                    "from manim import *\n\n"
                    "class SafeScene(Scene):\n"
                    "    def construct(self):\n"
                    f"        self.add(Text(\"Scene {idx+1}: {safe_msg}\", font_size=30))\n"
                    "        self.wait(1)\n"
                )
        if add_random_model and render_type == "manim":
            try:
                path = ObjaverseFetcher().get_random_model_path(tags=model_tags)
                edges = load_wireframe_edges(path) if path else None
                if edges:
                    # Inject helper and insert call inside construct(self)
                    wire = [
                        "from manim import Line, VGroup\n",
                        "def _objaverse_wireframe():\n",
                        "    g=VGroup()\n",
                    ]
                    for (x1,y1,z1),(x2,y2,z2) in edges[:2000]:
                        wire.append(f"    g.add(Line(start=[{x1},{y1},{z1}], end=[{x2},{y2},{z2}], stroke_opacity=0.8, stroke_width=2))\n")
                    wire.append("    g.scale(0.8)\n    return g\n")
                    code = code + "\n" + "".join(wire) + "\n"
                    # Insert usage into construct(self)
                    import re as _re
                    m = _re.search(r"def\s+construct\s*\(\s*self\s*\)\s*:\s*\n", code)
                    if m:
                        line_start = code.rfind("\n", 0, m.start()) + 1
                        indent = code[line_start:m.start()]
                        body_indent = indent + "    "
                        insert_block = (
                            f"{body_indent}# Objaverse wireframe injection\n"
                            f"{body_indent}try:\n"
                            f"{body_indent}    wf = _objaverse_wireframe()\n"
                            f"{body_indent}    try:\n"
                            f"{body_indent}        # Ensure 3D axes for better depth if using ThreeDScene\n"
                            f"{body_indent}        try:\n"
                            f"{body_indent}            _ = ThreeDAxes()\n"
                            f"{body_indent}        except Exception:\n"
                            f"{body_indent}            pass\n"
                            f"{body_indent}        self.add(wf)\n"
                            f"{body_indent}    except Exception:\n"
                            f"{body_indent}        pass\n"
                            f"{body_indent}except Exception:\n"
                            f"{body_indent}    pass\n"
                        )
                        code = code[:m.end()] + insert_block + code[m.end():]
            except Exception:
                pass
        
        # For manim rendering, pass the code to the renderer
        if render_type == "manim":
            path = renderer.render_scene(code, scene_name=f"scene_{idx+1}")
            if path:
                rendered_paths.append(path)

    return create_success_response({"rendered": rendered_paths}, "Rendered")


@video_render_bp.get("/video/file/<path:filename>")
def serve_rendered_video(filename: str):
    # Serve videos rendered into the configured output directory, with no-cache headers
    output_dir = Path("/tmp/video_output")
    safe_path = output_dir / filename
    if not safe_path.exists() or not safe_path.is_file():
        return create_error_response("file not found", 404)
    resp = make_response(send_from_directory(output_dir.as_posix(), filename, as_attachment=False))
    try:
        stat = safe_path.stat()
        etag = f"W/\"{int(stat.st_mtime)}-{stat.st_size}\""
        resp.headers["ETag"] = etag
        # Provide explicit last-modified for range clients
        import email.utils as _eutils, time as _time
        last_mod_http = _eutils.formatdate(stat.st_mtime, usegmt=True)
        resp.headers["Last-Modified"] = last_mod_http
        resp.headers["X-File-Size"] = str(stat.st_size)
    except Exception:
        pass
    # Strongly discourage client/proxy caching to avoid serving a previous render
    resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0, private"
    resp.headers["Pragma"] = "no-cache"
    resp.headers["Expires"] = "0"
    return resp

