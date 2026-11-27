from __future__ import annotations

import hashlib
import os
import re
import subprocess
import tempfile
import threading
import urllib.parse
from pathlib import Path
from typing import Optional

import requests


class WebVideoService:
    """Best-effort video search/download service for scene examples.

    Primary use is fetching a usable thumbnail/still frame for a topic.
    """

    def __init__(self, cache_dir: str | None = None) -> None:
        default_dir = Path(tempfile.gettempdir()) / "kodisc_web_videos"
        self.cache_dir = Path(cache_dir) if cache_dir else default_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()

    def get_video_thumbnail(self, query: str, at_seconds: float = 1.0) -> Optional[str]:
        q = self._normalize_query(query)
        if not q:
            return None
        with self._lock:
            key = hashlib.md5(q.lower().encode("utf-8")).hexdigest()
            cached = self._find_cached_image(key)
            if cached:
                return str(cached)

            # Try dedicated thumbnail URL first (fastest/reliable).
            video_info = self._search_video_info(q)
            thumb_url = (video_info or {}).get("thumbnail")
            if thumb_url:
                thumb = self._download_image(thumb_url, key=key)
                if thumb:
                    return str(thumb)

            # Fallback: direct video URL -> extract frame with ffmpeg.
            video_url = (video_info or {}).get("url")
            if video_url and self._looks_like_direct_video(video_url):
                local_video = self._download_video(video_url, key=key)
                if local_video:
                    frame = self._extract_frame(local_video, key=key, at_seconds=at_seconds)
                    if frame:
                        return str(frame)

            # Final fallback: use web image search for a still-frame-like result.
            try:
                from backend.new_backend.services.web_image_service import get_web_image_service

                img = get_web_image_service().get_educational_image(f"{q} video still frame")
                if img:
                    return img
            except Exception:
                pass
        return None

    def _normalize_query(self, query: str) -> str:
        q = " ".join((query or "").strip().split())
        q = q.lstrip(" .:-")
        return q[:120]

    def _find_cached_image(self, key: str) -> Optional[Path]:
        for ext in (".png", ".jpg", ".jpeg", ".webp"):
            p = self.cache_dir / f"{key}{ext}"
            try:
                if p.exists() and p.stat().st_size > 1024:
                    return p
            except Exception:
                continue
        return None

    def _search_video_info(self, query: str) -> dict:
        # Try project service first to keep behavior aligned.
        if self._ddg_video_search_available():
            try:
                from backend.new_backend.services.search_service import MultiSourceSearch

                searcher = MultiSourceSearch()
                rows = searcher.get_videos(query, limit=5) or []
                for r in rows:
                    url = (r.get("url") or "").strip()
                    thumb = (r.get("thumbnail") or "").strip()
                    if url or thumb:
                        return {
                            "url": url,
                            "thumbnail": thumb,
                            "title": r.get("title"),
                        }
            except Exception:
                pass
        # Package-free fallback: scrape first YouTube video id from search HTML.
        try:
            yt = self._search_youtube_thumbnail(query)
            if yt:
                return yt
        except Exception:
            pass
        return {}

    def _search_youtube_thumbnail(self, query: str) -> dict:
        q = urllib.parse.quote_plus(query)
        url = f"https://www.youtube.com/results?search_query={q}"
        resp = requests.get(
            url,
            timeout=12,
            headers={"User-Agent": "Mozilla/5.0 (compatible; KodiscBot/1.0)"},
        )
        if not resp.ok or not resp.text:
            return {}
        # Match canonical 11-char video ids from embedded JSON in HTML.
        ids = re.findall(r'"videoId":"([A-Za-z0-9_-]{11})"', resp.text)
        if not ids:
            return {}
        vid = ids[0]
        return {
            "url": f"https://www.youtube.com/watch?v={vid}",
            "thumbnail": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
            "title": query,
        }

    def _ddg_video_search_available(self) -> bool:
        try:
            import ddgs  # type: ignore  # noqa: F401

            return True
        except Exception:
            try:
                import duckduckgo_search  # type: ignore  # noqa: F401

                return True
            except Exception:
                return False

    def _download_image(self, url: str, key: str) -> Optional[Path]:
        try:
            resp = requests.get(
                url,
                timeout=12,
                headers={"User-Agent": "Mozilla/5.0 (compatible; KodiscBot/1.0)"},
            )
            if not resp.ok or not resp.content or len(resp.content) < 1024:
                return None
            ext = ".jpg"
            ct = (resp.headers.get("content-type") or "").lower()
            if "png" in ct:
                ext = ".png"
            elif "webp" in ct:
                ext = ".webp"
            elif ".png" in (url or "").lower():
                ext = ".png"
            target = self.cache_dir / f"{key}{ext}"
            target.write_bytes(resp.content)
            return target if target.exists() else None
        except Exception:
            return None

    def _looks_like_direct_video(self, url: str) -> bool:
        u = (url or "").lower()
        return any(x in u for x in (".mp4", ".webm", ".mov", ".mkv", ".m4v"))

    def _download_video(self, url: str, key: str) -> Optional[Path]:
        target = self.cache_dir / f"{key}.mp4"
        if target.exists() and target.stat().st_size > 1024:
            return target
        try:
            # Keep downloads bounded to avoid huge files.
            max_bytes = int(os.getenv("KODISC_WEB_VIDEO_MAX_BYTES", str(25 * 1024 * 1024)))
            with requests.get(
                url,
                timeout=20,
                stream=True,
                headers={"User-Agent": "Mozilla/5.0 (compatible; KodiscBot/1.0)"},
            ) as resp:
                if not resp.ok:
                    return None
                written = 0
                with open(target, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=1024 * 256):
                        if not chunk:
                            continue
                        written += len(chunk)
                        if written > max_bytes:
                            break
                        f.write(chunk)
            if target.exists() and target.stat().st_size > 1024:
                return target
        except Exception:
            return None
        return None

    def _extract_frame(self, video_path: Path, key: str, at_seconds: float) -> Optional[Path]:
        out = self.cache_dir / f"{key}.jpg"
        ffmpeg_bin = os.getenv("FFMPEG_BIN", "ffmpeg")
        try:
            cmd = [
                ffmpeg_bin,
                "-y",
                "-ss",
                f"{max(0.0, float(at_seconds)):.2f}",
                "-i",
                str(video_path),
                "-frames:v",
                "1",
                str(out),
            ]
            subprocess.run(cmd, capture_output=True, text=True, timeout=25)
            if out.exists() and out.stat().st_size > 1024:
                return out
        except Exception:
            return None
        return None


_WEB_VIDEO_SERVICE: WebVideoService | None = None
_SERVICE_LOCK = threading.Lock()


def get_web_video_service() -> WebVideoService:
    global _WEB_VIDEO_SERVICE
    with _SERVICE_LOCK:
        if _WEB_VIDEO_SERVICE is None:
            cache_root = os.getenv("KODISC_WEB_VIDEO_CACHE_DIR")
            _WEB_VIDEO_SERVICE = WebVideoService(cache_dir=cache_root or None)
        return _WEB_VIDEO_SERVICE

