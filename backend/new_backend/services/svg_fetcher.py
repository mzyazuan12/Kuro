from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Optional

import re

try:
    import requests  # type: ignore
except Exception:  # pragma: no cover
    requests = None  # type: ignore


class WebSVGFetcher:
    """Fetch and sanitize remote SVGs for safe local usage.

    - Validates content-type and basic SVG structure
    - Strips potentially unsafe tags/attributes with simple regex-based pass
    - Stores into cache_dir and returns local file path
    """

    def __init__(self, cache_dir: str = "/tmp/video_output/svgs") -> None:
        self.cache = Path(cache_dir)
        self.cache.mkdir(parents=True, exist_ok=True)

    def _sanitize_svg(self, text: str) -> str:
        # Very lightweight sanitizer: remove script/foKiragnObject and on* event attributes
        s = re.sub(r"<\s*script[\s\S]*?<\s*/\s*script\s*>", "", text, flags=re.IGNORECASE)
        s = re.sub(r"<\s*foKiragnObject[\s\S]*?<\s*/\s*foKiragnObject\s*>", "", s, flags=re.IGNORECASE)
        # Remove on*="..." event handlers
        s = re.sub(r"\son[a-zA-Z]+\s*=\s*\"[^\"]*\"", "", s)
        s = re.sub(r"\son[a-zA-Z]+\s*=\s*'[^']*'", "", s)
        return s

    def fetch(self, url: str, timeout: float = 10.0) -> Optional[str]:
        if not url or not isinstance(url, str):
            return None
        if not requests:
            return None
        try:
            r = requests.get(url, timeout=timeout)
            if not r.ok:
                return None
            ctype = r.headers.get("Content-Type", "").lower()
            if "image/svg" not in ctype and not url.lower().endswith(".svg"):
                return None
            raw = r.text or ""
            if "<svg" not in raw.lower():
                return None
            safe = self._sanitize_svg(raw)
            h = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
            path = self.cache / f"{h}.svg"
            path.write_text(safe, encoding="utf-8")
            return str(path.resolve())
        except Exception:
            return None

