from __future__ import annotations

import os
import random
from pathlib import Path
from typing import List, Optional


class SVGDataset:
    """Index and sample SVG files from a local dataset directory.

    - Root directory defaults to env SVG_DATASET_DIR, else '/data/svg_dataset'
    - Recursively collects all .svg files at first use and caches list
    - Tag filtering is based on case-insensitive substring matches against
      path segments and filenames
    """

    def __init__(self, root: Optional[str] = None) -> None:
        root_dir = root or os.environ.get("SVG_DATASET_DIR") or "/data/svg_dataset"
        self.root = Path(root_dir)
        self._indexed: bool = False
        self._svg_paths: List[Path] = []

    def _index(self) -> None:
        if self._indexed:
            return
        self._indexed = True
        if not self.root.exists() or not self.root.is_dir():
            return
        try:
            for p in self.root.rglob("*.svg"):
                # Skip extremely small files which are often invalid placeholders
                try:
                    if p.is_file() and p.stat().st_size > 200:
                        self._svg_paths.append(p)
                except Exception:
                    continue
        except Exception:
            # Non-fatal
            self._svg_paths = []

    def available(self) -> bool:
        self._index()
        return len(self._svg_paths) > 0

    def get_random_svg_path(self, tags: Optional[List[str]] = None) -> Optional[str]:
        """Return absolute path to a random SVG, optionally filtered by tags.

        Tags are matched as substrings in path parts or filename.
        """
        self._index()
        if not self._svg_paths:
            return None
        pool = self._svg_paths
        if tags:
            tags_l = [t.lower() for t in tags if t]
            if tags_l:
                sel: List[Path] = []
                for p in pool:
                    s = "/".join(p.parts).lower()
                    if any(t in s for t in tags_l):
                        sel.append(p)
                if sel:
                    pool = sel
        try:
            return str(random.choice(pool).resolve())
        except Exception:
            return str(self._svg_paths[random.randrange(len(self._svg_paths))].resolve())

    def sample_many(self, n: int, tags: Optional[List[str]] = None) -> List[str]:
        self._index()
        if n <= 0 or not self._svg_paths:
            return []
        if not tags:
            paths = random.sample(self._svg_paths, k=min(n, len(self._svg_paths)))
            return [str(p.resolve()) for p in paths]
        # Filtered
        pool = [p for p in self._svg_paths if any(t.lower() in "/".join(p.parts).lower() for t in (tags or []))]
        if not pool:
            pool = self._svg_paths
        paths = random.sample(pool, k=min(n, len(pool)))
        return [str(p.resolve()) for p in paths]