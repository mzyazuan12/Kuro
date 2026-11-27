import os
import logging
from pathlib import Path
from flask import Flask, send_from_directory
from flask_cors import CORS


def _load_env_files() -> None:
    """Load variables from .env files if not already present in process env.

    This avoids silent failures when the server is launched without env export.
    Does not overwrite existing environment variables.
    """
    try:
        repo_root = Path(__file__).resolve().parents[2]
    except Exception:
        repo_root = Path.cwd()
    candidates = [
        repo_root / ".env",
        repo_root / ".env.local",
        repo_root / "backend/.env",
        repo_root / "backend/new_backend/.env",
    ]

    def _parse_and_set(env_path: Path) -> None:
        try:
            if not env_path.exists():
                return
            for raw in env_path.read_text(encoding="utf-8").splitlines():
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" not in line:
                    continue
                key, val = line.split("=", 1)
                key = key.strip()
                val = val.strip().strip('"').strip("'")
                cur = os.environ.get(key)
                # Set if missing or empty/whitespace; do not overwrite non-empty values
                if key and (cur is None or not str(cur).strip()):
                    os.environ[key] = val
        except Exception:
            # Non-fatal
            pass

    for p in candidates:
        _parse_and_set(p)


def create_app() -> Flask:
    # Ensure env vars from .env are available for downstream services (OpenRouter, etc.)
    _load_env_files()
    app = Flask(__name__)
    CORS(app, origins=["*"], methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"]) 

    # Register blueprints
    from .routes.session import session_bp
    from .routes.conversations import conversations_bp
    from .routes.generate import generate_bp
    from .routes.classrooms import classrooms_bp
    
    from .routes.mcp import mcp_bp
    from .routes.voice import voice_bp
    from .routes.voice_stream import voice_stream_bp
    from .routes.tts import tts_bp
    from .routes.practice_exam import practice_exam_bp
    from .routes.translate import translate_bp
    from .routes.image import image_bp
    from .routes.asr import asr_bp
    from .routes.video_render import video_render_bp
    from .routes.video_progress import video_progress_bp
    from .routes.canvas import canvas_bp
    # Ensure language utils module is importable early (no-op import)
    try:
         import backend.language_utils  # type: ignore
    except Exception:
         try:
             import language_utils  # type: ignore
         except Exception:
             pass
    # MCP config removed

    app.register_blueprint(session_bp, url_prefix="/api")
    app.register_blueprint(conversations_bp, url_prefix="/api")
    app.register_blueprint(generate_bp, url_prefix="/api")
    app.register_blueprint(classrooms_bp, url_prefix="/api")
    app.register_blueprint(mcp_bp, url_prefix="/api")
    app.register_blueprint(voice_bp, url_prefix="/api")
    app.register_blueprint(voice_stream_bp, url_prefix="/api")
    app.register_blueprint(tts_bp, url_prefix="/api")
    app.register_blueprint(practice_exam_bp, url_prefix="/api")
    app.register_blueprint(translate_bp, url_prefix="/api")
    app.register_blueprint(video_render_bp, url_prefix="/api")
    app.register_blueprint(video_progress_bp, url_prefix="/api/video")
    app.register_blueprint(asr_bp, url_prefix="/api")
    app.register_blueprint(image_bp, url_prefix="/api")
    app.register_blueprint(canvas_bp, url_prefix="/api")
    
    # Agent controller for autonomous screen control
    from .routes.agent_controller import agent_bp
    app.register_blueprint(agent_bp, url_prefix="/api")

    # Debug controller
    from .routes.debug import debug_bp
    app.register_blueprint(debug_bp, url_prefix="/api")
    
    # Avatar controller for VRM gesture/pose control
    from .routes.avatar import avatar_bp
    app.register_blueprint(avatar_bp, url_prefix="/api")
    

    # Health check for ASR route presence
    @app.get("/api/debug/routes")
    def list_routes():
      try:
        return {
          "routes": sorted([str(r.rule) for r in app.url_map.iter_rules()])
        }
      except Exception:
        return {"routes": []}
    # MCP config blueprint removed

    # Suppress hpack debug logs
    try:
        logging.getLogger("hpack.hpack").setLevel(logging.WARNING)
        logging.getLogger("hpack").setLevel(logging.WARNING)
    except Exception:
        pass

    # Verbose video debugging (disabled by default). Set VIDEO_DEBUG=1 to enable.
    try:
        video_debug = os.getenv("VIDEO_DEBUG", "0").lower() in ("1", "true", "yes", "on")
        if video_debug:
            for name in (
                "backend.kodisc_renderer",
                "backend.new_backend.routes.generate",
                "backend.new_backend.routes.video_render",
            ):
                logging.getLogger(name).setLevel(logging.DEBUG)
            # Ensure root handler exists
            if not logging.getLogger().handlers:
                logging.basicConfig(level=logging.DEBUG)
    except Exception:
        pass

    @app.get("/api/health")
    def health():
        return {"success": True, "message": "ok", "data": {"version": "2.0"}}

    # Optional: serve frontend static files (enable with SERVE_FRONTEND=1 for single-service deploy)
    if os.getenv("SERVE_FRONTEND", "").lower() in ("1", "true", "yes", "on"):
        frontend_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
        if frontend_dist.exists():
            @app.route("/", defaults={"path": ""})
            @app.route("/<path:path>")
            def serve_frontend(path):
                if path and (frontend_dist / path).is_file():
                    return send_from_directory(frontend_dist, path)
                return send_from_directory(frontend_dist, "index.html")

    return app


if __name__ == "__main__":
    app = create_app()
    # Threaded server avoids a long-running request (e.g. video render) blocking all other endpoints.
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5005)), threaded=True)

