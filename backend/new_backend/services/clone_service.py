import logging
import os
import re
import uuid
import json
import time
import hashlib
import mimetypes
import base64
from collections import deque
from typing import Dict, Any, List, Set, Optional, Tuple
from urllib.parse import urljoin, urlparse, urlunparse
import requests
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

logger = logging.getLogger(__name__)

# Asset types to download
ASSET_EXTENSIONS = {
    # Stylesheets
    'css': 'text/css',
    # Scripts
    'js': 'application/javascript',
    'mjs': 'application/javascript',
    # Images
    'png': 'image/png',
    'jpg': 'image/jpeg',
    'jpeg': 'image/jpeg',
    'gif': 'image/gif',
    'webp': 'image/webp',
    'svg': 'image/svg+xml',
    'ico': 'image/x-icon',
    'avif': 'image/avif',
    # Fonts
    'woff': 'font/woff',
    'woff2': 'font/woff2',
    'ttf': 'font/ttf',
    'otf': 'font/otf',
    'eot': 'application/vnd.ms-fontobject',
    # Audio
    'mp3': 'audio/mpeg',
    'wav': 'audio/wav',
    'ogg': 'audio/ogg',
    'aac': 'audio/aac',
    'm4a': 'audio/mp4',
    'flac': 'audio/flac',
    'webm': 'audio/webm',
    # Video
    'mp4': 'video/mp4',
    'webm': 'video/webm',
    'ogv': 'video/ogg',
    'mov': 'video/quicktime',
    # Data
    'json': 'application/json',
    'xml': 'application/xml',
    # Documents
    'pdf': 'application/pdf',
}

# Maximum file size to download (50MB)
MAX_FILE_SIZE = 50 * 1024 * 1024

# Maximum total clone size (200MB)
MAX_TOTAL_SIZE = 200 * 1024 * 1024

class CloneService:
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': '*/*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)

    # ---------------------------
    # LLM-focused in-memory clone
    # ---------------------------
    def clone_website_for_llm(
        self,
        url: str,
        user_id: str = "anonymous",
        max_depth: int = 0,  # Default: single page only
        max_pages: int = 1,  # Default: just the target page
        max_assets: int = 100,  # Reasonable default
        max_total_bytes: int = 15 * 1024 * 1024,
        per_file_max_bytes: int = 3 * 1024 * 1024,
        inline_binary_max_bytes: int = 350 * 1024,
        prefer_playwright: bool = True,
        unrestricted: bool = False,
    ) -> Dict[str, Any]:
        """
        Build an in-memory "virtual bundle" of a site for LLM consumption.

        - Does NOT write any files to disk.
        - By default clones ONLY the single page (max_depth=0, max_pages=1).
        - Collects essential assets (css/js/images/fonts) and rewrites HTML/CSS URLs to local relpaths.
        - Returns a manifest containing file contents (text inline, binaries base64 up to limits).
        """
        # Ensure URL has schema
        if not url.startswith("http"):
            url = "https://" + url

        # Safety caps - keep reasonable even in unrestricted mode to prevent hangs
        ABS_MAX_TOTAL_BYTES = 100 * 1024 * 1024  # 100MB max
        ABS_MAX_PAGES = 10  # Max 10 pages
        ABS_MAX_ASSETS = 500  # Max 500 assets
        ABS_MAX_PER_FILE = 20 * 1024 * 1024  # 20MB per file
        ABS_MAX_INLINE_BINARY = 5 * 1024 * 1024  # 5MB inline binary

        if unrestricted:
            # Even unrestricted mode has sensible limits to prevent infinite loading
            max_depth = max(int(max_depth or 0), 1)
            max_pages = max(int(max_pages or 0), 5)
            max_assets = max(int(max_assets or 0), 300)
            max_total_bytes = max(int(max_total_bytes or 0), 50 * 1024 * 1024)
            per_file_max_bytes = max(int(per_file_max_bytes or 0), 10 * 1024 * 1024)
            inline_binary_max_bytes = max(int(inline_binary_max_bytes or 0), 2 * 1024 * 1024)

        # Clamp to absolute safety caps
        try:
            max_pages = int(max_pages)
        except Exception:
            max_pages = 5
        try:
            max_assets = int(max_assets)
        except Exception:
            max_assets = 200
        try:
            max_total_bytes = int(max_total_bytes)
        except Exception:
            max_total_bytes = 15 * 1024 * 1024
        try:
            per_file_max_bytes = int(per_file_max_bytes)
        except Exception:
            per_file_max_bytes = 3 * 1024 * 1024
        try:
            inline_binary_max_bytes = int(inline_binary_max_bytes)
        except Exception:
            inline_binary_max_bytes = 350 * 1024

        max_pages = max(1, min(max_pages, ABS_MAX_PAGES))
        max_assets = max(1, min(max_assets, ABS_MAX_ASSETS))
        max_total_bytes = max(1, min(max_total_bytes, ABS_MAX_TOTAL_BYTES))
        per_file_max_bytes = max(1, min(per_file_max_bytes, ABS_MAX_PER_FILE))
        inline_binary_max_bytes = max(1, min(inline_binary_max_bytes, ABS_MAX_INLINE_BINARY, per_file_max_bytes))

        bundle_id = str(uuid.uuid4())
        started_at = time.time()
        
        # Global timeout for entire clone operation (45 seconds max)
        MAX_CLONE_DURATION = 45

        stats: Dict[str, Any] = {
            "started_at": started_at,
            "pages": 0,
            "assets": 0,
            "total_bytes_collected": 0,
            "total_files": 0,
            "skipped": 0,
            "failed": 0,
            "duration_sec": None,
        }
        
        def _check_timeout() -> bool:
            """Returns True if we've exceeded the max clone duration."""
            return (time.time() - started_at) > MAX_CLONE_DURATION

        origin = urlparse(url)
        base_origin = f"{origin.scheme}://{origin.netloc}"

        # url -> relpath mapping
        url_to_relpath: Dict[str, str] = {}
        failures: List[Dict[str, str]] = []

        # relpath -> file entry (includes content)
        files: Dict[str, Dict[str, Any]] = {}

        visited_pages: Set[str] = set()
        visited_assets: Set[str] = set()

        def _is_text_content_type(ct: str) -> bool:
            ct = (ct or "").lower()
            return (
                ct.startswith("text/")
                or ct in ("application/javascript", "application/x-javascript", "application/json", "application/xml")
                or ct.endswith("+json")
                or ct.endswith("+xml")
            )

        def _should_collect_content_type(ct: str) -> bool:
            ct = (ct or "").split(";", 1)[0].strip().lower()
            if not ct:
                return False
            if _is_text_content_type(ct):
                return True
            if ct.startswith("image/") or ct.startswith("font/") or ct.startswith("audio/") or ct.startswith("video/"):
                return True
            # Some fonts come as application/*
            if ct in ("application/font-woff", "application/font-woff2", "application/octet-stream"):
                return True
            return False

        def _safe_slug(s: str) -> str:
            s = (s or "").strip().lower()
            s = re.sub(r"[^a-z0-9]+", "_", s)
            s = s.strip("_")
            return s or "page"

        def _virtual_path_for_url(asset_url: str, content_type: str) -> str:
            normalized = self._normalize_url(asset_url) or asset_url
            parsed = urlparse(normalized)
            basename = os.path.basename(parsed.path) or "asset"
            ct = (content_type or "").split(";", 1)[0].strip()
            ext = self._get_extension_from_url_or_content_type(normalized, ct)

            # Ensure it has an extension when it's an asset
            if not os.path.splitext(basename)[1]:
                basename = f"{basename}.{ext}"

            url_hash = hashlib.md5(normalized.encode()).hexdigest()[:12]
            local_filename = f"{url_hash}_{basename}"

            subdir = self._get_subdir_for_type("asset", ext)
            # Match GoClone-ish folder names a bit (imgs vs images), but keep backward compatibility
            if subdir == "images":
                subdir = "imgs"
            return os.path.join(subdir, local_filename)

        def _add_file(
            relpath: str,
            *,
            original_url: str,
            content_type: str,
            raw: bytes,
        ) -> None:
            nonlocal files, stats
            if relpath in files:
                return

            if stats["total_bytes_collected"] >= max_total_bytes:
                stats["skipped"] += 1
                return

            truncated = False
            if len(raw) > per_file_max_bytes:
                raw = raw[:per_file_max_bytes]
                truncated = True

            # Prefer text when safe; otherwise base64 (possibly truncated)
            is_text = _is_text_content_type(content_type)
            entry: Dict[str, Any] = {
                "original_url": original_url,
                "content_type": content_type,
                "size": len(raw),
                "truncated": truncated,
            }

            if is_text:
                try:
                    text = raw.decode("utf-8", errors="replace")
                except Exception:
                    text = raw.decode("latin-1", errors="replace")
                entry["text"] = text
            else:
                # Only inline smaller binaries for LLM; for large binaries keep metadata only.
                if len(raw) <= inline_binary_max_bytes:
                    entry["base64"] = base64.b64encode(raw).decode("ascii")
                else:
                    entry["omitted_base64"] = True
                    stats["skipped"] += 1

            files[relpath] = entry
            stats["total_bytes_collected"] += len(raw)
            stats["total_files"] = len(files)

        def _rewrite_css_text(css_text: str, css_url: str) -> str:
            def replace_url(match):
                url_value = match.group(1)
                if not url_value or url_value.startswith("data:") or url_value.startswith("blob:"):
                    return match.group(0)
                full_url = urljoin(css_url, url_value)
                normalized = self._normalize_url(full_url) or full_url
                if normalized in url_to_relpath:
                    return f'url("{url_to_relpath[normalized]}")'
                return match.group(0)

            try:
                out = re.sub(r'url\(["\']?([^"\')\s]+)["\']?\)', replace_url, css_text)
            except re.error:
                return css_text

            def replace_import(match):
                import_value = match.group(1)
                if not import_value:
                    return match.group(0)
                full_url = urljoin(css_url, import_value)
                normalized = self._normalize_url(full_url) or full_url
                if normalized in url_to_relpath:
                    return f'@import "{url_to_relpath[normalized]}"'
                return match.group(0)

            try:
                out = re.sub(r'@import\s+["\']([^"\']+)["\']', replace_import, out, flags=re.IGNORECASE)
            except re.error:
                return css_text
            return out

        def _rewrite_html_to_relpaths(html: str, page_url: str) -> str:
            soup = BeautifulSoup(html, "html.parser")

            def rewrite_attr(val: str) -> str:
                if not val or val.startswith("data:") or val.startswith("javascript:") or val.startswith("mailto:") or val.startswith("tel:"):
                    return val
                full_url = urljoin(page_url, val)
                normalized = self._normalize_url(full_url) or full_url
                if normalized in url_to_relpath:
                    return url_to_relpath[normalized]
                return val

            for link in soup.find_all("link", href=True):
                link["href"] = rewrite_attr(link["href"])
            for script in soup.find_all("script", src=True):
                script["src"] = rewrite_attr(script["src"])
            for img in soup.find_all("img"):
                if img.get("src"):
                    img["src"] = rewrite_attr(img["src"])
                if img.get("data-src"):
                    img["data-src"] = rewrite_attr(img["data-src"])
                if img.get("srcset"):
                    new_srcset = []
                    for item in img["srcset"].split(","):
                        parts = item.strip().split()
                        if parts:
                            parts[0] = rewrite_attr(parts[0])
                            new_srcset.append(" ".join(parts))
                    img["srcset"] = ", ".join(new_srcset)
            for source in soup.find_all("source"):
                if source.get("src"):
                    source["src"] = rewrite_attr(source["src"])
                if source.get("srcset"):
                    new_srcset = []
                    for item in source["srcset"].split(","):
                        parts = item.strip().split()
                        if parts:
                            parts[0] = rewrite_attr(parts[0])
                            new_srcset.append(" ".join(parts))
                    source["srcset"] = ", ".join(new_srcset)
            for media in soup.find_all(["audio", "video"]):
                if media.get("src"):
                    media["src"] = rewrite_attr(media["src"])
                if media.get("poster"):
                    media["poster"] = rewrite_attr(media["poster"])

            # Inline <style> url() rewriting
            for style in soup.find_all("style"):
                if style.string:
                    style.string = _rewrite_css_text(style.string, page_url)
            for elem in soup.find_all(style=True):
                elem["style"] = _rewrite_css_text(elem["style"], page_url)

            # Rewrite internal <a href> to local page paths
            for a in soup.find_all("a", href=True):
                a["href"] = rewrite_attr(a["href"])

            return str(soup)

        def _fetch_page_rendered(page_url: str) -> Tuple[Optional[str], Optional[str], str, Dict[str, Dict[str, Any]]]:
            """
            Returns (html, title, final_url, captured_assets)
            captured_assets: normalized_url -> {content_type, body(bytes)}
            """
            captured: Dict[str, Dict[str, Any]] = {}
            if not prefer_playwright:
                html, title = self._fetch_with_requests(page_url)
                return html, title, page_url, captured

            try:
                from playwright.sync_api import sync_playwright

                with sync_playwright() as p:
                    browser = p.chromium.launch(headless=True)
                    page = browser.new_page(
                        viewport={"width": 1440, "height": 900},
                        user_agent=self.headers.get("User-Agent"),
                    )
                    try:
                        page.set_extra_http_headers(
                            {
                                "Accept-Language": self.headers.get("Accept-Language", "en-US,en;q=0.9"),
                            }
                        )
                    except Exception:
                        pass

                    def on_response(resp):
                        try:
                            ct = (resp.headers.get("content-type") or "").split(";", 1)[0].strip()
                            if not _should_collect_content_type(ct):
                                return
                            # size gate via header if present
                            try:
                                cl = int(resp.headers.get("content-length") or "0")
                                if cl and cl > MAX_FILE_SIZE:
                                    return
                            except Exception:
                                pass
                            body = resp.body()
                            if not body:
                                return
                            if len(body) > MAX_FILE_SIZE:
                                return
                            u = self._normalize_url(resp.url) or resp.url
                            # keep first seen
                            if u not in captured:
                                captured[u] = {"content_type": ct, "body": body}
                        except Exception:
                            return

                    page.on("response", on_response)
                    page.goto(page_url, wait_until="domcontentloaded", timeout=20000)  # 20s max
                    try:
                        page.wait_for_load_state("networkidle", timeout=5000)  # 5s for network idle
                    except Exception:
                        pass
                    try:
                        page.wait_for_timeout(500)  # Brief wait for late assets
                    except Exception:
                        pass
                    final_url = page.url
                    html = page.content()
                    title = page.title()
                    browser.close()
                    return html, title, final_url, captured
            except Exception as e:
                logger.warning(f"[CloneService] Playwright bundle fetch failed: {e}. Falling back to requests.")
                html, title = self._fetch_with_requests(page_url)
                return html, title, page_url, captured

        # Crawl queue of pages (BFS)
        q: deque[Tuple[str, int]] = deque()
        q.append((url, 0))

        main_title: Optional[str] = None
        main_final_url = url

        # First pass: fetch pages, discover URLs, pre-register relpaths
        page_html_by_url: Dict[str, str] = {}
        page_title_by_url: Dict[str, Optional[str]] = {}

        while q and len(visited_pages) < max_pages:
            # Check global timeout
            if _check_timeout():
                logger.info(f"[CloneService] Global timeout reached ({MAX_CLONE_DURATION}s), stopping page crawl")
                break
                
            page_url, depth = q.popleft()
            normalized_page_url = self._normalize_url(page_url) or page_url
            if normalized_page_url in visited_pages:
                continue
            if depth > max_depth:
                continue

            try:
                html, title, final_url, captured_assets = _fetch_page_rendered(page_url)
                if not html:
                    stats["failed"] += 1
                    failures.append({"url": page_url, "reason": "empty HTML"})
                    continue

                if not main_title:
                    main_title = title
                    main_final_url = final_url or page_url

                visited_pages.add(normalized_page_url)
                stats["pages"] = len(visited_pages)

                page_html_by_url[normalized_page_url] = html
                page_title_by_url[normalized_page_url] = title

                # Assign relpath for this page
                if normalized_page_url not in url_to_relpath:
                    if depth == 0:
                        url_to_relpath[normalized_page_url] = "index.html"
                    else:
                        pu = urlparse(normalized_page_url)
                        slug = _safe_slug(pu.path.strip("/") or pu.netloc)
                        url_to_relpath[normalized_page_url] = os.path.join("pages", f"{hashlib.md5(normalized_page_url.encode()).hexdigest()[:8]}_{slug}.html")

                # Collect captured assets from Playwright first (higher fidelity)
                for asset_u, meta in captured_assets.items():
                    if len(visited_assets) >= max_assets:
                        break
                    au = self._normalize_url(asset_u) or asset_u
                    if au in visited_assets:
                        continue
                    ct = meta.get("content_type") or ""
                    if not _should_collect_content_type(ct):
                        continue
                    rel = _virtual_path_for_url(au, ct)
                    url_to_relpath.setdefault(au, rel)
                    visited_assets.add(au)
                    _add_file(rel, original_url=au, content_type=ct, raw=meta.get("body") or b"")

                # Discover links + assets from HTML
                soup = BeautifulSoup(html, "html.parser")

                # Internal links for crawling
                for a in soup.find_all("a", href=True):
                    href = a.get("href")
                    if not href:
                        continue
                    if href.startswith("#") or href.startswith("mailto:") or href.startswith("javascript:"):
                        continue
                    full = urljoin(normalized_page_url, href)
                    parsed = urlparse(full)
                    if parsed.scheme in ("http", "https") and parsed.netloc == origin.netloc:
                        norm = self._normalize_url(full) or full
                        if norm not in visited_pages and depth + 1 <= max_depth:
                            q.append((norm, depth + 1))

                # Asset references (same extraction style as your original, but per-page)
                discovered_assets: List[str] = []
                for link in soup.find_all("link", href=True):
                    discovered_assets.append(urljoin(normalized_page_url, link.get("href")))
                for script in soup.find_all("script", src=True):
                    discovered_assets.append(urljoin(normalized_page_url, script.get("src")))
                for img in soup.find_all("img"):
                    src = img.get("src") or img.get("data-src")
                    if src and not src.startswith("data:") and not src.startswith("blob:"):
                        discovered_assets.append(urljoin(normalized_page_url, src))
                    srcset = img.get("srcset", "")
                    if srcset:
                        for srcset_item in srcset.split(","):
                            parts = srcset_item.strip().split()
                            if parts:
                                if not parts[0].startswith("data:") and not parts[0].startswith("blob:"):
                                    discovered_assets.append(urljoin(normalized_page_url, parts[0]))
                for source in soup.find_all("source"):
                    src = source.get("src") or source.get("srcset")
                    if src:
                        for src_item in src.split(","):
                            parts = src_item.strip().split()
                            if parts:
                                if not parts[0].startswith("data:") and not parts[0].startswith("blob:"):
                                    discovered_assets.append(urljoin(normalized_page_url, parts[0]))

                # Inline CSS assets
                for style in soup.find_all("style"):
                    if style.string:
                        discovered_assets.extend(self._extract_urls_from_css(style.string, normalized_page_url))
                for elem in soup.find_all(style=True):
                    discovered_assets.extend(self._extract_urls_from_css(elem.get("style", ""), normalized_page_url))

                # Pre-register relpaths for discovered assets
                for asset_url in discovered_assets:
                    if len(visited_assets) >= max_assets:
                        break
                    au = self._normalize_url(asset_url) or asset_url
                    if not self._is_valid_asset_url(au):
                        continue
                    if au in url_to_relpath:
                        continue
                    # We don't know content-type yet; use URL-based guess
                    ext = os.path.splitext(urlparse(au).path)[1].lstrip(".").lower()
                    guessed_ct = ASSET_EXTENSIONS.get(ext, "application/octet-stream")
                    rel = _virtual_path_for_url(au, guessed_ct)
                    url_to_relpath[au] = rel
            except Exception as e:
                stats["failed"] += 1
                failures.append({"url": page_url, "reason": str(e)})

        # Second pass: fetch any missing assets (requests) and rewrite CSS/HTML
        # Limit total time spent on asset fetching
        asset_fetch_start = time.time()
        MAX_ASSET_FETCH_TIME = 15  # Maximum 15 seconds for all asset fetching
        
        for au, rel in list(url_to_relpath.items()):
            # Check global timeout first
            if _check_timeout():
                logger.info(f"[CloneService] Global timeout reached ({MAX_CLONE_DURATION}s), stopping asset fetch")
                break
            # Check asset-specific time limit
            if time.time() - asset_fetch_start > MAX_ASSET_FETCH_TIME:
                logger.info(f"[CloneService] Asset fetch time limit reached ({MAX_ASSET_FETCH_TIME}s)")
                break
            if rel in files:
                continue
            if rel.endswith(".html"):
                continue
            if not self._is_valid_asset_url(au):
                continue
            if len(visited_assets) >= max_assets:
                break
            try:
                resp = self.session.get(au, timeout=8)  # 8s timeout per asset
                resp.raise_for_status()
                ct = (resp.headers.get("content-type") or "").split(";", 1)[0].strip()
                if not _should_collect_content_type(ct):
                    continue
                visited_assets.add(au)
                _add_file(rel, original_url=au, content_type=ct, raw=resp.content or b"")
            except Exception as e:
                stats["failed"] += 1
                failures.append({"url": au, "reason": str(e)})

        # Rewrite CSS files now that url_to_relpath is mostly populated
        for relpath, entry in list(files.items()):
            ct = (entry.get("content_type") or "").split(";", 1)[0].strip().lower()
            if relpath.endswith(".css") or ct == "text/css":
                css_url = entry.get("original_url") or ""
                css_text = entry.get("text")
                if isinstance(css_text, str) and css_url:
                    entry["text"] = _rewrite_css_text(css_text, css_url)

        # Write rewritten pages into files[]
        for page_url, html in page_html_by_url.items():
            relpath = url_to_relpath.get(page_url) or ("index.html" if page_url == (self._normalize_url(url) or url) else None)
            if not relpath:
                continue
            rewritten = _rewrite_html_to_relpaths(html, page_url)
            _add_file(relpath, original_url=page_url, content_type="text/html", raw=rewritten.encode("utf-8"))

        stats["assets"] = len([p for p in files.keys() if not p.endswith(".html")])
        stats["duration_sec"] = round(time.time() - started_at, 3)

        manifest = {
            "url": url,
            "origin": base_origin,
            "title": main_title or url,
            "final_url": main_final_url,
            "method": "llm_bundle",
            "bundle_id": bundle_id,
            "entrypoint": "index.html",
            "url_to_relpath": url_to_relpath,
            "files": files,
            "failures": failures[:100],
            "stats": stats,
            "owner_user_id": user_id,
        }
        return manifest

    def extract_llm_bundle_context(
        self,
        bundle: Dict[str, Any],
        max_chars: int = 180_000,
        max_files: int = 25,
    ) -> str:
        """
        Turn a clone_website_for_llm() manifest into an LLM-friendly context string.
        Prioritizes index.html + CSS/JS. Binaries are included as data URLs only if base64 exists.
        """
        if not isinstance(bundle, dict) or "error" in bundle:
            return f"Clone Error: {bundle.get('error') if isinstance(bundle, dict) else 'unknown'}"

        files: Dict[str, Dict[str, Any]] = bundle.get("files") or {}
        url = bundle.get("url")
        title = bundle.get("title")
        stats = bundle.get("stats") or {}

        # Priority ordering: index.html, other html, css, js, then everything else
        def score(path: str) -> int:
            p = path.lower()
            if p == "index.html":
                return 0
            if p.endswith(".html"):
                return 1
            if p.endswith(".css"):
                return 2
            if p.endswith(".js") or p.endswith(".mjs"):
                return 3
            if p.startswith("imgs/") or p.startswith("images/"):
                return 4
            return 10

        selected = sorted(files.keys(), key=lambda p: (score(p), len(p)))[:max_files]

        lines: List[str] = []
        lines.append(f"TARGET WEBSITE URL: {url}")
        lines.append(f"TITLE: {title}")
        lines.append(f"STATS: pages={stats.get('pages')} assets={stats.get('assets')} total_files={stats.get('total_files')} collected_bytes={stats.get('total_bytes_collected')}")
        lines.append("")
        lines.append("VIRTUAL FILE BUNDLE (use these contents to recreate the site):")
        lines.append("")

        for path in selected:
            entry = files.get(path) or {}
            ct = entry.get("content_type") or ""
            lines.append(f"--- FILE: {path} ({ct}) ---")
            if "text" in entry and isinstance(entry["text"], str):
                lines.append(entry["text"])
            elif "base64" in entry and isinstance(entry["base64"], str):
                # Provide as data URL for easy inlining
                b64 = entry["base64"]
                mime = ct or "application/octet-stream"
                lines.append(f"data:{mime};base64,{b64}")
            else:
                lines.append(f"[omitted content] size={entry.get('size')} truncated={entry.get('truncated')} omitted_base64={entry.get('omitted_base64')}")
            lines.append("")

            if sum(len(x) + 1 for x in lines) > max_chars:
                lines.append("[context truncated]")
                break

        return "\n".join(lines)[:max_chars]

    def build_inlined_single_html(
        self,
        bundle: Dict[str, Any],
        *,
        entrypoint: str = "index.html",
        max_inline_chars: int = 300_000,
        base_url: Optional[str] = None,
        disable_scripts: bool = False,
        prefer_remote_fallbacks: bool = True,
    ) -> str:
        """
        Convert a bundle from clone_website_for_llm() into a SINGLE self-contained HTML string by:
        - inlining stylesheet <link rel="stylesheet"> into <style>
        - inlining <script src> into <script>
        - converting img/src + srcset + CSS url() refs to data: URLs when base64 is available

        This is useful as a high-fidelity reference for an LLM (and can be used as a direct preview).
        """
        if not isinstance(bundle, dict) or "error" in bundle:
            return ""
        files: Dict[str, Dict[str, Any]] = bundle.get("files") or {}
        entry = files.get(entrypoint) or {}
        html = entry.get("text") if isinstance(entry.get("text"), str) else None
        if not html:
            return ""

        url_to_relpath = bundle.get("url_to_relpath") or {}
        relpath_to_url: Dict[str, str] = {}
        if isinstance(url_to_relpath, dict):
            for orig, rel in url_to_relpath.items():
                if isinstance(orig, str) and isinstance(rel, str):
                    relpath_to_url[rel] = orig

        default_base_url = (
            base_url
            or (entry.get("original_url") if isinstance(entry.get("original_url"), str) else None)
            or (bundle.get("final_url") if isinstance(bundle.get("final_url"), str) else None)
            or (bundle.get("url") if isinstance(bundle.get("url"), str) else None)
        )

        def data_url_for_path(relpath: str) -> Optional[str]:
            f = files.get(relpath) or {}
            b64 = f.get("base64")
            if not isinstance(b64, str) or not b64:
                return None
            ct = f.get("content_type") or "application/octet-stream"
            ct = str(ct).split(";", 1)[0].strip() or "application/octet-stream"
            return f"data:{ct};base64,{b64}"

        def _is_special_url(u: str) -> bool:
            lu = u.strip().lower()
            return (
                lu.startswith("data:")
                or lu.startswith("blob:")
                or lu.startswith("javascript:")
                or lu.startswith("mailto:")
                or lu.startswith("tel:")
                or lu.startswith("#")
            )

        def _absolutize_url(u: str, base: Optional[str]) -> str:
            if not base:
                return u
            if u.startswith("//"):
                scheme = urlparse(base).scheme or "https"
                return f"{scheme}:{u}"
            return urljoin(base, u)

        def _resolve_asset_ref(u: str, base: Optional[str]) -> str:
            if not isinstance(u, str) or not u:
                return u
            u = u.strip()
            if _is_special_url(u):
                return u
            if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", u):
                return u
            du = data_url_for_path(u)
            if du:
                return du
            if prefer_remote_fallbacks:
                orig = relpath_to_url.get(u)
                if isinstance(orig, str) and orig:
                    return orig
                return _absolutize_url(u, base)
            return u

        def _resolve_css_ref(u: str, base: Optional[str]) -> str:
            if not isinstance(u, str) or not u:
                return u
            u = u.strip()
            if _is_special_url(u):
                return u
            if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", u):
                return u
            du = data_url_for_path(u)
            if du:
                return du
            if prefer_remote_fallbacks:
                orig = relpath_to_url.get(u)
                if isinstance(orig, str) and orig:
                    return orig
                return _absolutize_url(u, base)
            return u

        def inline_css_text(css_text: str, css_url: Optional[str]) -> str:
            def repl(m):
                u = m.group(1) or ""
                resolved = _resolve_css_ref(u, css_url or default_base_url)
                if resolved != u:
                    return f'url("{resolved}")'
                return m.group(0)

            try:
                out = re.sub(r'url\(["\']?([^"\')\s]+)["\']?\)', repl, css_text)
            except re.error:
                return css_text

            def repl_import(m):
                raw = m.group(0)
                imp = m.group(1) or ""
                resolved = _resolve_css_ref(imp, css_url or default_base_url)
                if resolved != imp:
                    return f'@import "{resolved}"'
                return raw

            try:
                out = re.sub(r'@import\s+(?:url\()?["\']?([^"\')\s]+["\']?\)?', repl_import, out, flags=re.IGNORECASE)
            except re.error:
                return css_text
            return out

        soup = BeautifulSoup(html, "html.parser")

        for meta in soup.find_all("meta", attrs={"http-equiv": True}):
            http_equiv = meta.get("http-equiv")
            if isinstance(http_equiv, str) and http_equiv.strip().lower() == "content-security-policy":
                meta.decompose()

        if prefer_remote_fallbacks and default_base_url:
            existing_base = soup.find("base")
            if existing_base:
                existing_base["href"] = default_base_url
            else:
                head = soup.find("head")
                if head:
                    base_tag = soup.new_tag("base", href=default_base_url)
                    head.insert(0, base_tag)

        # Inline CSS links
        for link in list(soup.find_all("link", rel=lambda v: v and ("stylesheet" in v if isinstance(v, list) else str(v).lower() == "stylesheet"), href=True)):
            href = link.get("href")
            if not isinstance(href, str) or not href:
                continue
            f = files.get(href) or {}
            css_text = f.get("text")
            if isinstance(css_text, str) and css_text:
                style_tag = soup.new_tag("style")
                css_url = f.get("original_url") if isinstance(f.get("original_url"), str) else relpath_to_url.get(href)
                style_tag.string = inline_css_text(css_text, css_url)
                link.insert_after(style_tag)
                link.decompose()
            elif prefer_remote_fallbacks:
                link["href"] = _resolve_asset_ref(href, default_base_url)

        # Normalize inline styles to preserve asset URLs after inlining
        for style in soup.find_all("style"):
            if style.string:
                style.string = inline_css_text(style.string, default_base_url)
        for elem in soup.find_all(style=True):
            elem["style"] = inline_css_text(elem.get("style", ""), default_base_url)

        # Update other <link> references to absolute/original URLs when needed
        if prefer_remote_fallbacks:
            for link in soup.find_all("link", href=True):
                href = link.get("href")
                if isinstance(href, str):
                    link["href"] = _resolve_asset_ref(href, default_base_url)

        # Inline JS src
        if disable_scripts:
            for script in list(soup.find_all("script")):
                script.decompose()
        else:
            for script in list(soup.find_all("script", src=True)):
                src = script.get("src")
                if not isinstance(src, str) or not src:
                    continue
                f = files.get(src) or {}
                js_text = f.get("text")
                if isinstance(js_text, str) and js_text:
                    script.attrs.pop("src", None)
                    script.string = js_text
                elif prefer_remote_fallbacks:
                    script["src"] = _resolve_asset_ref(src, default_base_url)

        # Inline images/media if base64 present
        for img in soup.find_all("img"):
            src = img.get("src")
            if isinstance(src, str):
                img["src"] = _resolve_asset_ref(src, default_base_url)
            data_src = img.get("data-src")
            if isinstance(data_src, str):
                img["data-src"] = _resolve_asset_ref(data_src, default_base_url)
            if img.get("srcset"):
                new_srcset = []
                for item in str(img["srcset"]).split(","):
                    parts = item.strip().split()
                    if not parts:
                        continue
                    if isinstance(parts[0], str):
                        parts[0] = _resolve_asset_ref(parts[0], default_base_url)
                    new_srcset.append(" ".join(parts))
                img["srcset"] = ", ".join(new_srcset)

        for source in soup.find_all("source"):
            if source.get("src"):
                src = source.get("src")
                if isinstance(src, str):
                    source["src"] = _resolve_asset_ref(src, default_base_url)
            if source.get("srcset"):
                new_srcset = []
                for item in str(source["srcset"]).split(","):
                    parts = item.strip().split()
                    if not parts:
                        continue
                    if isinstance(parts[0], str):
                        parts[0] = _resolve_asset_ref(parts[0], default_base_url)
                    new_srcset.append(" ".join(parts))
                source["srcset"] = ", ".join(new_srcset)

        for media in soup.find_all(["audio", "video"]):
            if media.get("src"):
                src = media.get("src")
                if isinstance(src, str):
                    media["src"] = _resolve_asset_ref(src, default_base_url)
            if media.get("poster"):
                poster = media.get("poster")
                if isinstance(poster, str):
                    media["poster"] = _resolve_asset_ref(poster, default_base_url)

        for a in soup.find_all("a", href=True):
            href = a.get("href")
            if isinstance(href, str):
                a["href"] = _resolve_asset_ref(href, default_base_url)

        for use in soup.find_all("use"):
            href = use.get("href") or use.get("xlink:href")
            if isinstance(href, str):
                resolved = _resolve_asset_ref(href, default_base_url)
                if resolved != href:
                    if use.get("href"):
                        use["href"] = resolved
                    if use.get("xlink:href"):
                        use["xlink:href"] = resolved

        out = str(soup)
        return out[:max_inline_chars]

    def analyze_website_for_ai_recreation(
        self,
        bundle: Dict[str, Any],
        max_context_chars: int = 100_000,
    ) -> Dict[str, Any]:
        """
        Analyze a cloned website bundle and extract structured design/layout information
        that an AI can use to RECREATE the website with its own clean code.
        
        This does NOT wrap or copy original scripts - it extracts:
        - Layout structure (semantic HTML elements)
        - Color palette (extracted from CSS)
        - Typography (fonts, sizes, weights)
        - Component patterns (buttons, cards, navigation, etc.)
        - Image URLs and their contexts
        - Responsive design patterns
        
        Returns a structured analysis dict that can be used to prompt the AI.
        """
        if not isinstance(bundle, dict) or "error" in bundle:
            return {"error": "Invalid bundle"}
        
        files = bundle.get("files") or {}
        entrypoint = bundle.get("entrypoint") or "index.html"
        entry = files.get(entrypoint) or {}
        html = entry.get("text") if isinstance(entry.get("text"), str) else ""
        base_url = bundle.get("final_url") or bundle.get("url") or ""
        title = bundle.get("title") or "Website"
        
        if not html:
            return {"error": "No HTML content found"}
        
        soup = BeautifulSoup(html, "html.parser")
        
        analysis = {
            "url": base_url,
            "title": title,
            "layout": {},
            "colors": [],
            "typography": {},
            "components": [],
            "images": [],
            "navigation": [],
            "sections": [],
            "meta": {},
        }
        
        # Extract meta information
        for meta in soup.find_all("meta"):
            name = meta.get("name") or meta.get("property") or ""
            content = meta.get("content") or ""
            if name and content:
                analysis["meta"][name] = content[:200]
        
        # Extract layout structure
        layout_elements = {
            "header": soup.find("header"),
            "nav": soup.find("nav"),
            "main": soup.find("main"),
            "footer": soup.find("footer"),
            "aside": soup.find("aside"),
        }
        
        for elem_name, elem in layout_elements.items():
            if elem:
                analysis["layout"][elem_name] = {
                    "exists": True,
                    "classes": elem.get("class", []),
                    "id": elem.get("id"),
                    "child_count": len(list(elem.children)) if elem else 0,
                }
        
        # Extract sections
        for section in soup.find_all(["section", "article", "div"]):
            classes = section.get("class", [])
            section_id = section.get("id")
            # Only include significant sections
            if classes or section_id:
                heading = section.find(["h1", "h2", "h3"])
                analysis["sections"].append({
                    "tag": section.name,
                    "id": section_id,
                    "classes": classes[:5] if classes else [],
                    "heading": heading.get_text(strip=True)[:100] if heading else None,
                })
                if len(analysis["sections"]) >= 20:
                    break
        
        # Extract navigation links
        nav = soup.find("nav")
        if nav:
            for link in nav.find_all("a", href=True)[:15]:
                analysis["navigation"].append({
                    "text": link.get_text(strip=True)[:50],
                    "href": link.get("href"),
                })
        
        # Extract color palette from inline styles and style tags
        colors = set()
        color_pattern = re.compile(r'(?:#[0-9a-fA-F]{3,8}|rgb\([^)]+\)|rgba\([^)]+\)|hsl\([^)]+\))')
        
        # From style tags
        for style in soup.find_all("style"):
            if style.string:
                found_colors = color_pattern.findall(style.string)
                colors.update(found_colors[:50])
        
        # From inline styles
        for elem in soup.find_all(style=True)[:100]:
            style_attr = elem.get("style", "")
            found_colors = color_pattern.findall(style_attr)
            colors.update(found_colors[:10])
        
        analysis["colors"] = list(colors)[:30]
        
        # Extract typography information
        fonts = set()
        font_pattern = re.compile(r'font-family:\s*([^;]+)')
        font_size_pattern = re.compile(r'font-size:\s*([^;]+)')
        
        for style in soup.find_all("style"):
            if style.string:
                found_fonts = font_pattern.findall(style.string)
                fonts.update(f.strip().strip('"\'') for f in found_fonts[:20])
        
        analysis["typography"]["fonts"] = list(fonts)[:10]
        
        # Extract headings structure
        headings = []
        for h in soup.find_all(["h1", "h2", "h3", "h4"])[:20]:
            headings.append({
                "level": h.name,
                "text": h.get_text(strip=True)[:100],
            })
        analysis["typography"]["headings"] = headings
        
        # Extract images with context
        for img in soup.find_all("img")[:30]:
            src = img.get("src") or img.get("data-src")
            if src and not src.startswith("data:"):
                if not src.startswith("http"):
                    src = urljoin(base_url, src)
                analysis["images"].append({
                    "src": src,
                    "alt": img.get("alt", "")[:100],
                    "classes": img.get("class", [])[:5],
                })
        
        # Identify UI component patterns
        components = []
        
        # Buttons
        buttons = soup.find_all(["button", "a"], class_=re.compile(r'btn|button|cta', re.I))[:10]
        for btn in buttons:
            components.append({
                "type": "button",
                "text": btn.get_text(strip=True)[:50],
                "classes": btn.get("class", [])[:5],
            })
        
        # Cards (common patterns)
        cards = soup.find_all(class_=re.compile(r'card|tile|item|product', re.I))[:10]
        for card in cards:
            heading = card.find(["h2", "h3", "h4"])
            components.append({
                "type": "card",
                "heading": heading.get_text(strip=True)[:50] if heading else None,
                "classes": card.get("class", [])[:5],
            })
        
        # Forms
        forms = soup.find_all("form")[:5]
        for form in forms:
            inputs = form.find_all(["input", "textarea", "select"])
            components.append({
                "type": "form",
                "fields": len(inputs),
                "classes": form.get("class", [])[:5],
            })
        
        analysis["components"] = components
        
        # Extract raw CSS (cleaned, no scripts)
        css_content = []
        for path, file_info in files.items():
            if path.endswith(".css") or (file_info.get("content_type") or "").startswith("text/css"):
                css_text = file_info.get("text")
                if css_text:
                    # Keep first portion of CSS for reference
                    css_content.append(f"/* From: {path} */\n{css_text[:5000]}")
        
        for style in soup.find_all("style"):
            if style.string:
                css_content.append(f"/* Inline style */\n{style.string[:3000]}")
        
        analysis["css_reference"] = "\n\n".join(css_content)[:30000]
        
        # Extract clean body content (text structure, no scripts)
        body = soup.find("body")
        if body:
            # Remove all scripts for clean content extraction
            for script in body.find_all("script"):
                script.decompose()
            for style in body.find_all("style"):
                style.decompose()
            
            # Get clean HTML structure
            analysis["body_html"] = str(body)[:max_context_chars]
        
        return analysis
    
    def generate_ai_clone_prompt(
        self,
        analysis: Dict[str, Any],
        framework: str = "nextjs",
    ) -> str:
        """
        Generate a detailed prompt for the AI to recreate the website with its own clean code.
        """
        if "error" in analysis:
            return f"Error analyzing website: {analysis.get('error')}"
        
        prompt_parts = []
        
        prompt_parts.append(f"""
WEBSITE RECREATION TASK
=======================
You must recreate this website by writing your own clean, readable code.
DO NOT copy/paste minified scripts. DO NOT wrap original code.
WRITE FRESH, CLEAN CODE that recreates the visual design and layout.

Target URL: {analysis.get('url', 'Unknown')}
Title: {analysis.get('title', 'Website')}
""")
        
        # Layout structure
        layout = analysis.get("layout", {})
        if layout:
            prompt_parts.append("\nLAYOUT STRUCTURE:")
            for elem, info in layout.items():
                if info.get("exists"):
                    prompt_parts.append(f"  - <{elem}> present (classes: {info.get('classes', [])})")
        
        # Navigation
        nav = analysis.get("navigation", [])
        if nav:
            prompt_parts.append("\nNAVIGATION LINKS:")
            for link in nav[:10]:
                prompt_parts.append(f"  - \"{link.get('text')}\" -> {link.get('href')}")
        
        # Sections
        sections = analysis.get("sections", [])
        if sections:
            prompt_parts.append("\nPAGE SECTIONS:")
            for sec in sections[:15]:
                heading = sec.get("heading") or "(no heading)"
                prompt_parts.append(f"  - {sec.get('tag')} #{sec.get('id') or 'unnamed'}: {heading}")
        
        # Color palette
        colors = analysis.get("colors", [])
        if colors:
            prompt_parts.append(f"\nCOLOR PALETTE: {', '.join(colors[:15])}")
        
        # Typography
        typography = analysis.get("typography", {})
        fonts = typography.get("fonts", [])
        if fonts:
            prompt_parts.append(f"\nFONTS: {', '.join(fonts[:5])}")
        
        headings = typography.get("headings", [])
        if headings:
            prompt_parts.append("\nHEADINGS:")
            for h in headings[:10]:
                prompt_parts.append(f"  - {h.get('level')}: {h.get('text')}")
        
        # Components
        components = analysis.get("components", [])
        if components:
            prompt_parts.append("\nUI COMPONENTS DETECTED:")
            for comp in components[:15]:
                prompt_parts.append(f"  - {comp.get('type')}: {comp}")
        
        # Images
        images = analysis.get("images", [])
        if images:
            prompt_parts.append("\nIMAGES (use these URLs):")
            for img in images[:20]:
                prompt_parts.append(f"  - {img.get('src')} (alt: {img.get('alt', 'none')})")
        
        # CSS reference
        css_ref = analysis.get("css_reference", "")
        if css_ref:
            prompt_parts.append(f"\nCSS REFERENCE (study this for styling):\n```css\n{css_ref[:15000]}\n```")
        
        # Body HTML structure
        body_html = analysis.get("body_html", "")
        if body_html:
            prompt_parts.append(f"\nHTML STRUCTURE (recreate this layout):\n```html\n{body_html[:20000]}\n```")
        
        # Framework-specific instructions
        if framework in ("next", "nextjs"):
            prompt_parts.append("""
INSTRUCTIONS FOR NEXT.JS RECREATION:
1. Create a complete Next.js App Router project with these files:
   - app/page.tsx - Main page component
   - app/layout.tsx - Root layout
   - app/globals.css - All CSS styles
   - components/*.tsx - Reusable components (Header, Footer, etc.)
   - package.json, next.config.js, tsconfig.json

2. CRITICAL: Write proper React components, NOT dangerouslySetInnerHTML
   - Convert HTML structure to JSX with className attributes
   - Use React state (useState) for interactive elements
   - Use useEffect for any initialization logic

3. For CSS:
   - Extract all styles into app/globals.css
   - Use proper CSS selectors matching your component classes
   - Preserve colors, typography, spacing, and layout from original

4. For images:
   - Use <img> tags with the absolute URLs provided above
   - Include alt text for accessibility

5. Make it look as close to the original as possible!
""")
        else:
            prompt_parts.append("""
INSTRUCTIONS FOR HTML RECREATION:
1. Create a single index.html file with:
   - All CSS in a <style> tag
   - Any JavaScript in a <script> tag (write your own, don't copy minified)
   - Proper semantic HTML structure

2. Recreate the visual design faithfully:
   - Use the colors, fonts, and layout from the analysis
   - Include all sections and components
   - Make interactive elements work with simple vanilla JS

3. For images:
   - Use <img> tags with the absolute URLs provided above
""")
        
        return "\n".join(prompt_parts)

    def build_nextjs_project_files(
        self,
        bundle: Dict[str, Any],
        *,
        project_name: Optional[str] = None,
        include_asset_map: bool = True,
    ) -> Dict[str, Dict[str, str]]:
        """
        DEPRECATED: This method wraps original scripts which is not useful.
        Use analyze_website_for_ai_recreation() + LLM generation instead.
        
        This is kept for backward compatibility but should not be used for new clones.
        """
        logger.warning("[CloneService] build_nextjs_project_files is deprecated - use AI recreation instead")
        if not isinstance(bundle, dict) or "error" in bundle:
            return {}

        files: Dict[str, Dict[str, Any]] = bundle.get("files") or {}
        entrypoint = bundle.get("entrypoint") or "index.html"
        entry = files.get(entrypoint) or {}
        html = entry.get("text") if isinstance(entry.get("text"), str) else ""
        title = (bundle.get("title") if isinstance(bundle.get("title"), str) else None) or project_name or "Cloned Site"

        def _safe_slug(name: str) -> str:
            s = (name or "").strip().lower()
            s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
            return s or "clone-site"

        url_to_relpath = bundle.get("url_to_relpath") or {}
        relpath_to_url: Dict[str, str] = {}
        if isinstance(url_to_relpath, dict):
            for orig, rel in url_to_relpath.items():
                if isinstance(orig, str) and isinstance(rel, str):
                    relpath_to_url[rel] = orig

        base_url = (
            bundle.get("final_url")
            if isinstance(bundle.get("final_url"), str)
            else bundle.get("url") if isinstance(bundle.get("url"), str) else None
        )

        def _is_special_url(u: str) -> bool:
            lu = u.strip().lower()
            return (
                lu.startswith("data:")
                or lu.startswith("blob:")
                or lu.startswith("javascript:")
                or lu.startswith("mailto:")
                or lu.startswith("tel:")
                or lu.startswith("#")
            )

        def _absolutize_url(u: str, base: Optional[str]) -> str:
            if not base:
                return u
            if u.startswith("//"):
                scheme = urlparse(base).scheme or "https"
                return f"{scheme}:{u}"
            return urljoin(base, u)

        def _resolve_asset_ref(u: str, base: Optional[str]) -> str:
            if not isinstance(u, str) or not u:
                return u
            u = u.strip()
            if _is_special_url(u):
                return u
            if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", u):
                return u
            orig = relpath_to_url.get(u)
            if isinstance(orig, str) and orig:
                return orig
            return _absolutize_url(u, base)

        def _rewrite_css_urls(css_text: str, css_url: Optional[str]) -> str:
            def repl(m):
                raw = m.group(1) or ""
                resolved = _resolve_asset_ref(raw, css_url or base_url)
                if resolved != raw:
                    return f'url("{resolved}")'
                return m.group(0)

            try:
                out = re.sub(r'url\(["\']?([^"\')\s]+)["\']?\)', repl, css_text)
            except re.error:
                return css_text

            def repl_import(m):
                raw = m.group(0)
                imp = m.group(1) or ""
                resolved = _resolve_asset_ref(imp, css_url or base_url)
                if resolved != imp:
                    return f'@import "{resolved}"'
                return raw

            try:
                out = re.sub(r'@import\s+(?:url\()?["\']?([^"\')\s]+["\']?\)?', repl_import, out, flags=re.IGNORECASE)
            except re.error:
                return css_text
            return out

        # Collect all CSS from files and inline styles
        css_chunks: list[str] = []
        for path, f in files.items():
            ct = (f.get("content_type") or "").split(";", 1)[0].strip().lower()
            if path.endswith(".css") or ct == "text/css":
                css_text = f.get("text")
                if isinstance(css_text, str) and css_text.strip():
                    css_url = f.get("original_url") if isinstance(f.get("original_url"), str) else relpath_to_url.get(path)
                    css_chunks.append(f"/* From: {path} */\n" + _rewrite_css_urls(css_text, css_url))

        # Collect all JavaScript from files
        js_chunks: list[str] = []
        for path, f in files.items():
            ct = (f.get("content_type") or "").split(";", 1)[0].strip().lower()
            if path.endswith(".js") or path.endswith(".mjs") or ct in ("application/javascript", "text/javascript"):
                js_text = f.get("text")
                if isinstance(js_text, str) and js_text.strip():
                    js_chunks.append(f"// From: {path}\n" + js_text)

        # Parse HTML to extract inline styles/scripts and structure
        soup = BeautifulSoup(html, "html.parser") if html else None
        
        stylesheet_links: list[str] = []
        external_scripts: list[str] = []
        inline_scripts: list[str] = []
        
        if soup:
            # Extract inline styles
            for style in soup.find_all("style"):
                if style.string and style.string.strip():
                    css_chunks.append("/* Inline style */\n" + _rewrite_css_urls(style.string, base_url))
            
            # Extract stylesheet links
            for link in soup.find_all("link", href=True):
                rel = link.get("rel")
                rel_str = " ".join(rel) if isinstance(rel, list) else str(rel or "")
                if "stylesheet" in rel_str.lower():
                    href = link.get("href")
                    if isinstance(href, str) and href.strip():
                        resolved = _resolve_asset_ref(href.strip(), base_url)
                        if resolved not in stylesheet_links:
                            stylesheet_links.append(resolved)
            
            # Extract scripts - both inline and external
            for script in soup.find_all("script"):
                src = script.get("src")
                if src:
                    # External script - check if we have it in bundle
                    resolved = _resolve_asset_ref(src, base_url)
                    # Look for the script content in our files
                    script_content = None
                    for path, f in files.items():
                        if path == src or (f.get("original_url") and f.get("original_url") == resolved):
                            script_content = f.get("text")
                            break
                    if script_content:
                        js_chunks.append(f"// External script: {src}\n" + script_content)
                    else:
                        external_scripts.append(resolved)
                elif script.string and script.string.strip():
                    inline_scripts.append(script.string.strip())

        # Build combined CSS with imports for external stylesheets
        import_block = "\n".join([f'@import url("{l}");' for l in stylesheet_links])
        combined_css = "\n\n".join([s for s in [import_block, "\n\n".join(css_chunks)] if s]).strip()
        if not combined_css:
            combined_css = "body { margin: 0; padding: 0; font-family: system-ui, sans-serif; }"

        # Build combined JS
        combined_js = "\n\n".join(js_chunks + inline_scripts).strip()

        # Extract body content, removing script tags (we'll handle them separately)
        body_html = ""
        if soup and soup.body:
            # Clone body and remove scripts
            body_copy = BeautifulSoup(str(soup.body), "html.parser").body
            if body_copy:
                for script in body_copy.find_all("script"):
                    script.decompose()
                for style in body_copy.find_all("style"):
                    style.decompose()
                body_html = "".join(str(x) for x in body_copy.contents).strip()

        # Escape the HTML for use in JSX
        body_js = json.dumps(body_html)

        # Build external script tags for scripts we couldn't inline
        external_script_tags = "\n".join([f'<Script src="{s}" strategy="afterInteractive" />' for s in external_scripts[:10]])  # Limit to avoid huge output
        needs_script_component = bool(external_scripts)

        slug = _safe_slug(project_name or title or "clone-site")

        # Create proper page component
        page_code = f'''{"'use client';" if combined_js or needs_script_component else ""}

{"import Script from 'next/script';" if needs_script_component else ""}
import {{ useEffect, useRef }} from 'react';

export default function Page() {{
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {{
    // Initialize any scripts after mount
    if (typeof window !== 'undefined' && containerRef.current) {{
      // Re-run inline scripts if needed
      const scripts = containerRef.current.querySelectorAll('script');
      scripts.forEach(oldScript => {{
        const newScript = document.createElement('script');
        Array.from(oldScript.attributes).forEach(attr => {{
          newScript.setAttribute(attr.name, attr.value);
        }});
        newScript.textContent = oldScript.textContent;
        oldScript.parentNode?.replaceChild(newScript, oldScript);
      }});
    }}
  }}, []);

  return (
    <>
      {external_script_tags}
      <main 
        ref={{containerRef}}
        className="cloned-content"
        dangerouslySetInnerHTML={{{{ __html: {body_js} }}}}
      />
    </>
  );
}}
'''

        # Create layout with proper head tags
        layout_code = f'''import "./globals.css";
import type {{ Metadata }} from "next";

export const metadata: Metadata = {{
  title: {json.dumps(title)},
  description: "Cloned website",
}};

export default function RootLayout({{
  children,
}}: {{
  children: React.ReactNode;
}}) {{
  return (
    <html lang="en">
      <head>
        {{/* External stylesheets */}}
        {chr(10).join([f'<link rel="stylesheet" href="{l}" />' for l in stylesheet_links[:5]])}
      </head>
      <body>{{children}}</body>
    </html>
  );
}}
'''

        # Create a client-side script component if we have JS to run
        client_script_code = ""
        if combined_js:
            # Escape the JS for embedding
            escaped_js = combined_js.replace("\\", "\\\\").replace("`", "\\`").replace("${", "\\${")
            client_script_code = f''''use client';

import {{ useEffect }} from 'react';

export function ClientScripts() {{
  useEffect(() => {{
    if (typeof window === 'undefined') return;
    
    try {{
      // Wrapped original scripts
      const scriptContent = `{escaped_js[:50000]}`;  // Truncated for safety
      
      const script = document.createElement('script');
      script.textContent = scriptContent;
      document.body.appendChild(script);
    }} catch (e) {{
      console.warn('Script execution error:', e);
    }}
  }}, []);

  return null;
}}
'''

        next_files: Dict[str, Dict[str, str]] = {
            "app/page.tsx": {
                "language": "tsx",
                "code": page_code,
            },
            "app/layout.tsx": {
                "language": "tsx",
                "code": layout_code,
            },
            "app/globals.css": {
                "language": "css", 
                "code": combined_css + "\n"
            },
            "next.config.js": {
                "language": "javascript",
                "code": '''/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  images: { unoptimized: true },
  // Allow external images
  images: {
    remotePatterns: [
      { protocol: 'https', hostname: '**' },
      { protocol: 'http', hostname: '**' },
    ],
  },
};

module.exports = nextConfig;
''',
            },
            "package.json": {
                "language": "json",
                "code": json.dumps(
                    {
                        "name": slug,
                        "version": "0.1.0",
                        "private": True,
                        "scripts": {
                            "dev": "next dev",
                            "build": "next build",
                            "start": "next start",
                            "lint": "next lint"
                        },
                        "dependencies": {
                            "next": "14.2.5",
                            "react": "18.3.1",
                            "react-dom": "18.3.1"
                        },
                        "devDependencies": {
                            "@types/node": "20.14.0",
                            "@types/react": "18.3.3",
                            "@types/react-dom": "18.3.0",
                            "typescript": "5.4.5"
                        }
                    },
                    indent=2,
                ),
            },
            "tsconfig.json": {
                "language": "json",
                "code": json.dumps(
                    {
                        "compilerOptions": {
                            "target": "ES2020",
                            "lib": ["dom", "dom.iterable", "esnext"],
                            "allowJs": True,
                            "skipLibCheck": True,
                            "strict": False,
                            "noEmit": True,
                            "esModuleInterop": True,
                            "module": "esnext",
                            "moduleResolution": "bundler",
                            "resolveJsonModule": True,
                            "isolatedModules": True,
                            "jsx": "preserve",
                            "incremental": True,
                            "plugins": [{"name": "next"}],
                            "paths": {"@/*": ["./*"]}
                        },
                        "include": ["next-env.d.ts", "**/*.ts", "**/*.tsx", ".next/types/**/*.ts"],
                        "exclude": ["node_modules"],
                    },
                    indent=2,
                ),
            },
            "README.md": {
                "language": "markdown",
                "code": f'''# {title}

Cloned from: {base_url or "unknown"}

## Installation

```bash
# Install dependencies
npm install

# Run development server
npm run dev
```

Then open [http://localhost:3000](http://localhost:3000) in your browser.

## Project Structure

- `app/page.tsx` - Main page component with cloned content
- `app/layout.tsx` - Root layout with metadata
- `app/globals.css` - All styles from the original site
- `package.json` - Dependencies and scripts

## Notes

This is an automated clone. Some interactive features may not work if they relied on:
- Server-side functionality
- External APIs with CORS restrictions
- Authentication systems
''',
            },
        }

        # Add client scripts component if we have JS
        if client_script_code:
            next_files["components/ClientScripts.tsx"] = {
                "language": "tsx",
                "code": client_script_code,
            }

        if include_asset_map:
            asset_map = {rel: orig for rel, orig in relpath_to_url.items()}
            next_files["public/assets-map.json"] = {
                "language": "json",
                "code": json.dumps(asset_map, indent=2),
            }

        return next_files

    def clone_website(self, url: str, user_id: str = "anonymous", max_depth: int = 2) -> Dict[str, Any]:
        """
        Deep clone a website by fetching HTML and ALL assets (CSS, JS, images, fonts, audio, video).
        Returns a manifest with file paths that can be served.
        """
        # Ensure URL has schema
        if not url.startswith('http'):
            url = 'https://' + url
        
        # Generate unique clone ID
        clone_id = str(uuid.uuid4())
        
        # Create output directory
        output_dir = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'output', 'clones', clone_id)
        os.makedirs(output_dir, exist_ok=True)
        
        # Track statistics
        stats = {
            'started_at': time.time(),
            'downloaded': 0,
            'failed': 0,
            'skipped': 0,
            'queued': 0,
            'pages': 0,
            'total_bytes': 0,
        }
        
        # Track visited URLs and URL to local path mapping
        visited: Set[str] = set()
        url_to_relpath: Dict[str, str] = {}
        failures: List[Dict[str, str]] = []
        files_written: Dict[str, Dict[str, Any]] = {}
        
        # Lock for thread-safe operations
        lock = threading.Lock()
        
        try:
            # Fetch main page first
            main_html, main_title = self._fetch_page(url)
            if not main_html:
                return {
                    "error": "Failed to fetch main page",
                    "url": url,
                    "clone_id": clone_id
                }
            
            stats['pages'] = 1
            visited.add(url)
            
            # Parse HTML and extract all asset URLs
            soup = BeautifulSoup(main_html, 'html.parser')
            origin = urlparse(url)
            base_url = f"{origin.scheme}://{origin.netloc}"
            
            # Collect all asset URLs
            asset_urls: List[Tuple[str, str]] = []  # (url, type)
            
            # CSS files from <link>
            for link in soup.find_all('link', rel='stylesheet'):
                href = link.get('href')
                if href:
                    asset_urls.append((urljoin(url, href), 'css'))
            
            # CSS from <link rel="preload">
            for link in soup.find_all('link', rel='preload'):
                href = link.get('href')
                as_type = link.get('as', '')
                if href:
                    asset_urls.append((urljoin(url, href), as_type or 'asset'))
            
            # JavaScript files
            for script in soup.find_all('script', src=True):
                src = script.get('src')
                if src:
                    asset_urls.append((urljoin(url, src), 'js'))
            
            # Images
            for img in soup.find_all('img'):
                src = img.get('src') or img.get('data-src')
                srcset = img.get('srcset', '')
                if src:
                    asset_urls.append((urljoin(url, src), 'image'))
                # Parse srcset
                if srcset:
                    for srcset_item in srcset.split(','):
                        parts = srcset_item.strip().split()
                        if parts:
                            asset_urls.append((urljoin(url, parts[0]), 'image'))
            
            # Picture sources
            for source in soup.find_all('source'):
                src = source.get('src') or source.get('srcset')
                if src:
                    for src_item in src.split(','):
                        parts = src_item.strip().split()
                        if parts:
                            asset_urls.append((urljoin(url, parts[0]), 'media'))
            
            # Audio files
            for audio in soup.find_all('audio'):
                src = audio.get('src')
                if src:
                    asset_urls.append((urljoin(url, src), 'audio'))
                for source in audio.find_all('source'):
                    src = source.get('src')
                    if src:
                        asset_urls.append((urljoin(url, src), 'audio'))
            
            # Video files
            for video in soup.find_all('video'):
                src = video.get('src') or video.get('poster')
                if src:
                    asset_urls.append((urljoin(url, src), 'video'))
                for source in video.find_all('source'):
                    src = source.get('src')
                    if src:
                        asset_urls.append((urljoin(url, src), 'video'))
            
            # Favicons and other icons
            for link in soup.find_all('link', rel=lambda x: x and ('icon' in x.lower() if isinstance(x, str) else any('icon' in r.lower() for r in x))):
                href = link.get('href')
                if href:
                    asset_urls.append((urljoin(url, href), 'icon'))
            
            # Inline styles with url()
            style_tags = soup.find_all('style')
            for style in style_tags:
                if style.string:
                    urls_in_css = self._extract_urls_from_css(style.string, url)
                    asset_urls.extend([(u, 'css_asset') for u in urls_in_css])
            
            # Elements with style attributes containing url()
            for elem in soup.find_all(style=True):
                style = elem.get('style', '')
                urls_in_style = self._extract_urls_from_css(style, url)
                asset_urls.extend([(u, 'css_asset') for u in urls_in_style])
            
            # Meta images (og:image, twitter:image)
            for meta in soup.find_all('meta', property=lambda x: x and ('image' in str(x).lower())):
                content = meta.get('content')
                if content and (content.startswith('http') or content.startswith('/')):
                    asset_urls.append((urljoin(url, content), 'image'))
            
            # Background images in data attributes
            for elem in soup.find_all(attrs={'data-background': True}):
                bg = elem.get('data-background')
                if bg:
                    asset_urls.append((urljoin(url, bg), 'image'))
            
            # Deduplicate and filter asset URLs
            seen_urls: Set[str] = set()
            unique_assets: List[Tuple[str, str]] = []
            for asset_url, asset_type in asset_urls:
                normalized = self._normalize_url(asset_url)
                if normalized and normalized not in seen_urls and self._is_valid_asset_url(normalized):
                    seen_urls.add(normalized)
                    unique_assets.append((normalized, asset_type))
            
            stats['queued'] = len(unique_assets)
            logger.info(f"[CloneService] Found {len(unique_assets)} assets to download for {url}")
            
            # Download assets in parallel
            def download_asset(asset_info: Tuple[str, str]) -> Optional[Dict[str, Any]]:
                asset_url, asset_type = asset_info
                try:
                    # Skip if already visited
                    with lock:
                        if asset_url in visited:
                            return None
                        visited.add(asset_url)
                    
                    # Check file size first with HEAD request
                    try:
                        head_resp = self.session.head(asset_url, timeout=5, allow_redirects=True)
                        content_length = int(head_resp.headers.get('content-length', 0))
                        if content_length > MAX_FILE_SIZE:
                            with lock:
                                stats['skipped'] += 1
                                failures.append({'url': asset_url, 'reason': f'File too large: {content_length} bytes'})
                            return None
                    except:
                        pass  # Continue anyway if HEAD fails
                    
                    # Download the asset
                    resp = self.session.get(asset_url, timeout=30, stream=True)
                    resp.raise_for_status()
                    
                    # Check total size limit
                    with lock:
                        if stats['total_bytes'] > MAX_TOTAL_SIZE:
                            stats['skipped'] += 1
                            return None
                    
                    # Determine file extension and path
                    content_type = resp.headers.get('content-type', '').split(';')[0].strip()
                    ext = self._get_extension_from_url_or_content_type(asset_url, content_type)
                    
                    # Generate local filename
                    url_hash = hashlib.md5(asset_url.encode()).hexdigest()[:12]
                    parsed = urlparse(asset_url)
                    original_name = os.path.basename(parsed.path) or 'asset'
                    if not os.path.splitext(original_name)[1]:
                        original_name = f"{original_name}.{ext}"
                    local_filename = f"{url_hash}_{original_name}"
                    
                    # Organize by type
                    subdir = self._get_subdir_for_type(asset_type, ext)
                    local_path = os.path.join(subdir, local_filename)
                    full_path = os.path.join(output_dir, local_path)
                    
                    # Create directory
                    os.makedirs(os.path.dirname(full_path), exist_ok=True)
                    
                    # Write content
                    content = resp.content
                    with open(full_path, 'wb') as f:
                        f.write(content)
                    
                    file_size = len(content)
                    
                    with lock:
                        stats['downloaded'] += 1
                        stats['total_bytes'] += file_size
                        url_to_relpath[asset_url] = local_path
                        files_written[local_path] = {
                            'original_url': asset_url,
                            'content_type': content_type,
                            'size': file_size,
                            'type': asset_type
                        }
                    
                    # If CSS, also download assets referenced within
                    if ext == 'css':
                        css_text = content.decode('utf-8', errors='ignore')
                        css_urls = self._extract_urls_from_css(css_text, asset_url)
                        for css_asset_url in css_urls:
                            with lock:
                                if css_asset_url not in visited:
                                    unique_assets.append((css_asset_url, 'css_asset'))
                    
                    return {'url': asset_url, 'local_path': local_path, 'size': file_size}
                    
                except Exception as e:
                    with lock:
                        stats['failed'] += 1
                        failures.append({'url': asset_url, 'reason': str(e)})
                    return None
            
            # Use thread pool for parallel downloads
            with ThreadPoolExecutor(max_workers=10) as executor:
                futures = [executor.submit(download_asset, asset) for asset in unique_assets]
                for future in as_completed(futures):
                    try:
                        future.result()
                    except Exception as e:
                        logger.warning(f"[CloneService] Asset download error: {e}")
            
            # Rewrite HTML with local paths
            modified_html = self._rewrite_html_urls(main_html, url, url_to_relpath, clone_id)
            
            # Save the modified HTML
            html_path = os.path.join(output_dir, 'index.html')
            with open(html_path, 'w', encoding='utf-8') as f:
                f.write(modified_html)
            
            url_to_relpath[url] = 'index.html'
            stats['duration_sec'] = round(time.time() - stats['started_at'], 3)
            stats['total_written'] = len(files_written) + 1  # +1 for index.html
            
            # Create manifest
            manifest = {
                "url": url,
                "origin": base_url,
                "title": main_title or soup.title.string if soup.title else url,
                "method": "deep_clone",
                "base_path": f"/api/clones/{clone_id}/",
                "files_root": output_dir,
                "entrypoint": "index.html",
                "url_to_relpath": url_to_relpath,
                "files": files_written,
                "failures": failures[:50],  # Limit failure list
                "stats": stats,
                "owner_user_id": user_id
            }
            
            # Save manifest
            manifest_path = os.path.join(output_dir, 'clone_manifest.json')
            with open(manifest_path, 'w', encoding='utf-8') as f:
                json.dump(manifest, f, indent=2)
            
            logger.info(f"[CloneService] Clone complete: {stats['downloaded']} assets, {stats['failed']} failed, {stats['total_bytes']} bytes")
            
            return manifest
            
        except Exception as e:
            logger.error(f"[CloneService] Clone failed for {url}: {e}")
            return {
                "error": str(e),
                "url": url,
                "clone_id": clone_id,
                "stats": stats
            }

    def _fetch_page(self, url: str) -> Tuple[Optional[str], Optional[str]]:
        """Fetch a page using Playwright (preferred) or requests."""
        try:
            return self._fetch_with_playwright(url)
        except Exception as e:
            logger.warning(f"[CloneService] Playwright failed: {e}. Falling back to requests.")
            return self._fetch_with_requests(url)

    def _fetch_with_playwright(self, url: str) -> Tuple[str, str]:
        """Fetch page with Playwright for JavaScript-rendered content."""
        from playwright.sync_api import sync_playwright
        
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(
                viewport={"width": 1440, "height": 900},
                user_agent=self.headers.get("User-Agent"),
            )
            try:
                page.set_extra_http_headers(
                    {
                        "Accept-Language": self.headers.get("Accept-Language", "en-US,en;q=0.9"),
                    }
                )
            except Exception:
                pass
            page.goto(url, wait_until="domcontentloaded", timeout=45000)
            try:
                page.wait_for_load_state("networkidle", timeout=10000)
            except Exception:
                pass
            try:
                page.wait_for_timeout(1200)
            except Exception:
                pass
            
            content = page.content()
            title = page.title()
            
            browser.close()
            return content, title

    def _fetch_with_requests(self, url: str) -> Tuple[Optional[str], Optional[str]]:
        """Fallback fetch with requests."""
        try:
            resp = self.session.get(url, timeout=15)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, 'html.parser')
            title = soup.title.string if soup.title else None
            return resp.text, title
        except Exception as e:
            logger.error(f"[CloneService] Request fetch failed: {e}")
            return None, None

    def _extract_urls_from_css(self, css_text: str, base_url: str) -> List[str]:
        """Extract URLs from CSS content (url() and @import)."""
        urls = []
        
        # Match url() patterns
        try:
            url_pattern = re.compile(r'url\(["\']?([^"\')\s]+)["\']?\)', re.IGNORECASE)
            for match in url_pattern.finditer(css_text):
                url_value = match.group(1)
                if not url_value.startswith('data:'):
                    full_url = urljoin(base_url, url_value)
                    urls.append(full_url)
        except re.error:
            return urls
        
        # Match @import patterns
        try:
            import_pattern = re.compile(r'@import\s+["\']([^"\']+)["\']', re.IGNORECASE)
            for match in import_pattern.finditer(css_text):
                import_url = match.group(1)
                full_url = urljoin(base_url, import_url)
                urls.append(full_url)
        except re.error:
            return urls
        
        return urls

    def _normalize_url(self, url: str) -> Optional[str]:
        """Normalize URL by removing fragments and query strings for caching."""
        try:
            parsed = urlparse(url)
            # Remove fragment
            normalized = urlunparse((parsed.scheme, parsed.netloc, parsed.path, '', parsed.query, ''))
            return normalized if normalized else None
        except:
            return None

    def _is_valid_asset_url(self, url: str) -> bool:
        """Check if URL is a valid downloadable asset."""
        if not url or url.startswith('data:') or url.startswith('javascript:') or url.startswith('mailto:'):
            return False
        parsed = urlparse(url)
        return parsed.scheme in ('http', 'https') and bool(parsed.netloc)

    def _get_extension_from_url_or_content_type(self, url: str, content_type: str) -> str:
        """Determine file extension from URL or content type."""
        # Try from URL first
        parsed = urlparse(url)
        path = parsed.path.lower()
        ext = os.path.splitext(path)[1].lstrip('.')
        if ext in ASSET_EXTENSIONS:
            return ext
        
        # Try from content type
        for ext, mime in ASSET_EXTENSIONS.items():
            if mime == content_type:
                return ext
        
        # Guess from mimetypes
        guessed = mimetypes.guess_extension(content_type)
        if guessed:
            return guessed.lstrip('.')
        
        return 'bin'

    def _get_subdir_for_type(self, asset_type: str, ext: str) -> str:
        """Get subdirectory based on asset type."""
        if ext in ('css',):
            return 'css'
        if ext in ('js', 'mjs'):
            return 'js'
        if ext in ('png', 'jpg', 'jpeg', 'gif', 'webp', 'svg', 'ico', 'avif'):
            return 'images'
        if ext in ('woff', 'woff2', 'ttf', 'otf', 'eot'):
            return 'fonts'
        if ext in ('mp3', 'wav', 'ogg', 'aac', 'm4a', 'flac'):
            return 'audio'
        if ext in ('mp4', 'webm', 'ogv', 'mov'):
            return 'video'
        return 'assets'

    def _rewrite_html_urls(self, html: str, original_url: str, url_mapping: Dict[str, str], clone_id: str) -> str:
        """Rewrite all URLs in HTML to point to local cloned assets."""
        soup = BeautifulSoup(html, 'html.parser')
        base_path = f"/api/clones/{clone_id}/"
        
        def rewrite_url(original: str) -> str:
            if not original or original.startswith('data:') or original.startswith('javascript:'):
                return original
            full_url = urljoin(original_url, original)
            normalized = self._normalize_url(full_url)
            if normalized and normalized in url_mapping:
                return base_path + url_mapping[normalized]
            return original
        
        # Rewrite link hrefs (stylesheets, icons)
        for link in soup.find_all('link', href=True):
            link['href'] = rewrite_url(link['href'])
        
        # Rewrite script srcs
        for script in soup.find_all('script', src=True):
            script['src'] = rewrite_url(script['src'])
        
        # Rewrite img srcs
        for img in soup.find_all('img'):
            if img.get('src'):
                img['src'] = rewrite_url(img['src'])
            if img.get('data-src'):
                img['data-src'] = rewrite_url(img['data-src'])
            if img.get('srcset'):
                new_srcset = []
                for item in img['srcset'].split(','):
                    parts = item.strip().split()
                    if parts:
                        parts[0] = rewrite_url(parts[0])
                        new_srcset.append(' '.join(parts))
                img['srcset'] = ', '.join(new_srcset)
        
        # Rewrite source srcs
        for source in soup.find_all('source'):
            if source.get('src'):
                source['src'] = rewrite_url(source['src'])
            if source.get('srcset'):
                new_srcset = []
                for item in source['srcset'].split(','):
                    parts = item.strip().split()
                    if parts:
                        parts[0] = rewrite_url(parts[0])
                        new_srcset.append(' '.join(parts))
                source['srcset'] = ', '.join(new_srcset)
        
        # Rewrite audio/video srcs
        for media in soup.find_all(['audio', 'video']):
            if media.get('src'):
                media['src'] = rewrite_url(media['src'])
            if media.get('poster'):
                media['poster'] = rewrite_url(media['poster'])
        
        # Rewrite inline style url()
        def rewrite_css_urls(css_text: str) -> str:
            def replace_url(match):
                url_value = match.group(1)
                if url_value.startswith('data:'):
                    return match.group(0)
                return f'url("{rewrite_url(url_value)}")'
            return re.sub(r'url\(["\']?([^"\')\s]+)["\']?\)', replace_url, css_text)
        
        for style in soup.find_all('style'):
            if style.string:
                style.string = rewrite_css_urls(style.string)
        
        for elem in soup.find_all(style=True):
            elem['style'] = rewrite_css_urls(elem['style'])
        
        # Add base tag to handle relative URLs
        if not soup.find('base'):
            head = soup.find('head')
            if head:
                base_tag = soup.new_tag('base', href=base_path)
                head.insert(0, base_tag)
        
        return str(soup)

    def extract_relevant_cloning_data(self, clone_data: Dict[str, Any]) -> str:
        """
        Process the raw cloned data into a prompt-friendly context for the LLM.
        """
        if "error" in clone_data:
            return f"Clone Error: {clone_data.get('error')}"
        
        summary = f"Website: {clone_data.get('url')}\n"
        summary += f"Title: {clone_data.get('title')}\n"
        summary += f"Clone Method: {clone_data.get('method')}\n"
        
        stats = clone_data.get('stats', {})
        summary += f"Assets Downloaded: {stats.get('downloaded', 0)}\n"
        summary += f"Total Size: {stats.get('total_bytes', 0)} bytes\n"
        
        files = clone_data.get('files', {})
        if files:
            by_type = {}
            for path, info in files.items():
                ftype = info.get('type', 'unknown')
                by_type[ftype] = by_type.get(ftype, 0) + 1
            summary += f"File Types: {dict(by_type)}\n"
        
        summary += f"\nBase Path: {clone_data.get('base_path')}\n"
        summary += f"Entry Point: {clone_data.get('entrypoint')}\n"
        
        return summary

    def _detect_frameworks(self, soup, html) -> str:
        """Detect frontend frameworks used."""
        frameworks = []
        html_lower = html.lower()
        
        if "react" in html_lower or "reactdom" in html_lower:
            frameworks.append("React")
        if "next" in html_lower or "_next" in html_lower:
            frameworks.append("Next.js")
        if "vue" in html_lower:
            frameworks.append("Vue.js")
        if "angular" in html_lower:
            frameworks.append("Angular")
        if "svelte" in html_lower:
            frameworks.append("Svelte")
        
        # CSS frameworks
        if "tailwind" in html_lower or soup.find(class_=re.compile(r'^(text-|bg-|p-|m-|flex|grid)')):
            frameworks.append("Tailwind CSS")
        if "bootstrap" in html_lower:
            frameworks.append("Bootstrap")
        if "bulma" in html_lower:
            frameworks.append("Bulma")
        
        if not frameworks:
            return "Custom HTML/CSS"
        return ", ".join(frameworks)
