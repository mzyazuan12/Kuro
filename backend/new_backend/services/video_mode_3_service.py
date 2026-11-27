from __future__ import annotations

import os
import shutil
import uuid
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable

import requests


@dataclass
class VideoMode3Result:
    output_path: str
    title: str
    model_used: str | None = None
    generation_path: str = "video_mode_3/code2video"


def _ensure_code2video_symlinks(root: Path, repo_root: Path) -> None:
    """Create /tmp root with symlinks to assets/json_files so Code2Video can run without copying."""
    root.mkdir(parents=True, exist_ok=True)
    (root / "CASES").mkdir(parents=True, exist_ok=True)

    src_assets = (repo_root / "assets").resolve()
    src_json = (repo_root / "json_files").resolve()

    dst_assets = root / "assets"
    dst_json = root / "json_files"

    # Best effort: symlink; if not supported, fallback to shallow copy for required files.
    if not dst_assets.exists():
        try:
            os.symlink(src_assets.as_posix(), dst_assets.as_posix())
        except Exception:
            shutil.copytree(src_assets, dst_assets, dirs_exist_ok=True)

    if not dst_json.exists():
        try:
            os.symlink(src_json.as_posix(), dst_json.as_posix())
        except Exception:
            shutil.copytree(src_json, dst_json, dirs_exist_ok=True)


def make_openrouter_api_callable(
    *,
    model: str,
    temperature: float = 0.3,
    connect_timeout_sec: float = 5.0,
    read_timeout_sec: float = 120.0,
) -> Callable[[str, int], tuple[Any, dict[str, int]]]:
    """Return a callable compatible with Code2Video's RunConfig.api signature.

    Signature: api(prompt: str, max_tokens: int) -> (response_obj, usage_dict)
    where response_obj has .choices[0].message.content.
    """

    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("OPENROUTER_API_KEY not set")
    if not model:
        raise RuntimeError("OpenRouter model not set")

    sess = requests.Session()

    def _call(prompt: str, max_tokens: int = 10000):
        payload: dict[str, Any] = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": temperature,
        }
        if max_tokens is not None:
            # Code2Video passes large values; keep them but allow env override upstream.
            payload["max_tokens"] = int(max_tokens)

        r = sess.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json=payload,
            timeout=(connect_timeout_sec, read_timeout_sec),
        )
        r.raise_for_status()
        data = r.json()

        content = (
            (data.get("choices") or [{}])[0]
            .get("message", {})
            .get("content")
        )
        if content is None:
            content = ""

        # Minimal OpenAI-like response surface used by Code2Video
        resp = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
        )

        usage_raw = data.get("usage") or {}
        usage = {
            "prompt_tokens": int(usage_raw.get("prompt_tokens") or 0),
            "completion_tokens": int(usage_raw.get("completion_tokens") or 0),
            "total_tokens": int(usage_raw.get("total_tokens") or 0),
        }
        return resp, usage

    return _call


def generate_video_mode_3(
    *,
    prompt: str,
    language: str | None = None,
    depth_level: str = "University Student",
) -> VideoMode3Result:
    """Run the Code2Video (Video Mode 3) generator and return a final mp4 path served by /api/video/file/*."""
    # Repo paths
    repo_root = Path(__file__).resolve().parents[2] / "video-mode-3"
    src_dir = (repo_root / "src").resolve()

    # Ensure Code2Video can find assets/json_files via a temp root that contains a CASES dir.
    tmp_root = Path("/tmp/code2video_vm3").resolve()
    _ensure_code2video_symlinks(tmp_root, repo_root)

    # Import Code2Video agent from its src directory
    import sys

    if src_dir.as_posix() not in sys.path:
        sys.path.insert(0, src_dir.as_posix())

    # Lazy import so normal backend startup doesn't pay the import cost.
    from agent import TeachingVideoAgent, RunConfig  # type: ignore

    # Use the same model defaults as the rest of the app (video/code => OPENROUTER_VIDEO_MODEL)
    model = os.getenv("OPENROUTER_VIDEO_MODEL") or os.getenv("OPENROUTER_CHAT_MODEL") or "xiaomi/mimo-v2-flash"

    # Keep feedback/assets off by default for speed + to avoid optional OpenAI/Azure deps.
    api_callable = make_openrouter_api_callable(
        model=model,
        temperature=0.25,
        connect_timeout_sec=float(os.getenv("OPENROUTER_CONNECT_TIMEOUT_SEC", "5")),
        read_timeout_sec=float(os.getenv("OPENROUTER_READ_TIMEOUT_SEC", "180")),
    )
    cfg = RunConfig(
        use_feedback=False,
        use_assets=False,
        api=api_callable,
        feedback_rounds=0,
    )

    # Prefer serial rendering in server context
    os.environ.setdefault("CODE2VIDEO_SERIAL", "1")

    # Output under /tmp/code2video_vm3/CASES/<idx-topic>
    topic = (prompt or "").strip() or "Untitled"
    agent = TeachingVideoAgent(idx=0, knowledge_point=topic, folder=str(tmp_root / "CASES"), cfg=cfg, depth_level=depth_level)
    final_video = agent.GENERATE_VIDEO()
    if not final_video:
        raise RuntimeError("Video Mode 3 failed to generate a video")

    final_path = Path(final_video)
    if not final_path.exists():
        raise RuntimeError(f"Video Mode 3 produced missing file: {final_path}")

    # Copy into the app's served video directory
    out_dir = Path("/tmp/video_output")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_name = f"vm3_{uuid.uuid4().hex[:10]}.mp4"
    out_path = out_dir / out_name
    shutil.copyfile(final_path, out_path)

    return VideoMode3Result(
        output_path=str(out_path),
        title=f"Video Mode 3: {topic[:60]}",
        model_used=model,
    )


