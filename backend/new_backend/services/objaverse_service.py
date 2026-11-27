from __future__ import annotations

import os
import random
from pathlib import Path
from typing import List, Optional


class ObjaverseFetcher:
    """Best-effort Objaverse fetcher with graceful fallbacks.

    - If the 'objaverse' lib is available, sample a random model UUID and download it.
    - Optionally filter by simple tag keywords (substring match on annotation fields).
    - Cache to a local directory and return a local path to a .glb/.obj file.
    - If any step fails, returns None. Caller should fallback to primitives.
    """

    def __init__(self, cache_dir: str = "/tmp/3d_cache/models") -> None:
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def get_random_model_path(self, tags: Optional[List[str]] = None) -> Optional[str]:
        tags = [t.lower() for t in (tags or [])]
        # First try real Objaverse SDK
        try:
            import objaverse  # type: ignore
            import pandas as pd  # type: ignore
            try:
                annotations = objaverse.load_annotations()
                if not isinstance(annotations, (pd.DataFrame,)):
                    raise RuntimeError("invalid annotations")
                pool = annotations
                if tags:
                    def matches(row) -> bool:
                        s = " ".join(str(row.get(k, "")) for k in ["name", "description", "tags", "categories"]).lower()
                        return any(tag in s for tag in tags)
                    pool = annotations[annotations.apply(matches, axis=1)]
                    if len(pool) == 0:
                        pool = annotations
                sample = pool.sample(min(5, len(pool)), random_state=random.randint(0, 2**32 - 1))
                uuids = list(sample["uid" if "uid" in sample.columns else sample.columns[0]].astype(str))
                if uuids:
                    out = objaverse.load_models(uuids, download_dir=str(self.cache_dir))
                    for _, p in out.items():
                        path = Path(p)
                        if path.exists() and path.suffix.lower() in {".glb", ".obj", ".stl"}:
                            return str(path)
                    for _, p in out.items():
                        if Path(p).exists():
                            return str(Path(p))
            except Exception:
                pass
        except Exception:
            pass

        # Fallback: download from public sample GLTF/GLB/OBJ URLs if SDK not available
        try:
            import requests
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            # Curated small, permissive samples
            samples = [
                # Suzanne (monkey) OBJ
                ("suzanne.obj", "https://raw.githubusercontent.com/alecjacobson/common-3d-test-models/master/data/obj/suzanne.obj"),
                # Stanford bunny OBJ
                ("bunny.obj", "https://raw.githubusercontent.com/alecjacobson/common-3d-test-models/master/data/obj/bunny.obj"),
                # Teapot OBJ
                ("teapot.obj", "https://raw.githubusercontent.com/alecjacobson/common-3d-test-models/master/data/obj/teapot.obj"),
            ]
            random.shuffle(samples)
            for name, url in samples:
                target = self.cache_dir / name
                if target.exists() and target.stat().st_size > 0:
                    return str(target)
                try:
                    r = requests.get(url, timeout=10)
                    if r.ok and r.content:
                        target.write_bytes(r.content)
                        return str(target)
                except Exception:
                    continue
        except Exception:
            return None
        return None

