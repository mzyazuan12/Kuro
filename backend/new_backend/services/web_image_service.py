"""
Web Image Service - Reliable image fetcher for Manim video scenes.

Uses the `duckduckgo_search` (DDGS) package to find and download real images
from the web. This is the same approach used by the web search mode which
is proven to work.

NEVER returns placeholders - either a real image path or None.
"""

import os
import logging
import tempfile
import hashlib
import time
from pathlib import Path
from typing import Optional, List

import requests

logger = logging.getLogger(__name__)

# Cache directory for downloaded images
_CACHE_DIR = Path(tempfile.gettempdir()) / "kodisc_web_images"
_CACHE_DIR.mkdir(parents=True, exist_ok=True)

_DOWNLOAD_TIMEOUT = 15
_MAX_CACHE_AGE_HOURS = 48


def _get_ddgs_class():
    """Import the DDGS class from whichever package is available.
    Prefer the newer `ddgs` package to avoid deprecation warnings."""
    try:
        from ddgs import DDGS  # type: ignore
        return DDGS
    except ImportError:
        pass
    try:
        import warnings
        warnings.filterwarnings("ignore", message=r".*duckduckgo_search.*renamed.*", category=RuntimeWarning)
        from duckduckgo_search import DDGS  # type: ignore
        return DDGS
    except ImportError:
        pass
    return None


class WebImageService:
    """Reliable image search and download service using DuckDuckGo image search.
    
    Uses the same DDGS library that powers the web search mode.
    NEVER returns placeholders - real images or nothing.
    """

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        })
        self._ddgs_cls = _get_ddgs_class()
        self._last_search_time = 0.0  # Rate limiting

    def search_images(self, query: str, max_results: int = 5) -> List[str]:
        """Search for image URLs using DuckDuckGo image search.
        
        This uses the exact same DDGS().images() method that the web search
        mode uses - proven reliable.
        
        Args:
            query: Search query (e.g. "Civil Rights March 1963")
            max_results: Max image URLs to return
            
        Returns:
            List of image URLs (direct links to images)
        """
        urls: List[str] = []

        # Rate limiting: wait at least 1.5s between searches to avoid 403
        elapsed = time.time() - self._last_search_time
        if elapsed < 1.5:
            time.sleep(1.5 - elapsed)
        self._last_search_time = time.time()

        if not self._ddgs_cls:
            logger.warning("No DDGS package available for image search")
            # Go straight to Wikimedia
            return self._search_wikimedia(query, max_results=max_results)

        try:
            with self._ddgs_cls() as ddgs:
                results = list(ddgs.images(query, max_results=max_results))
                logger.info(f"DDGS image search for '{query}' returned {len(results)} results")
                for r in results:
                    img_url = r.get("image")
                    if img_url and img_url.startswith("http"):
                        urls.append(img_url)
        except Exception as e:
            logger.warning(f"DDGS image search failed for '{query}': {e}")

        # Fallback: Wikimedia Commons if DDGS returned nothing
        if not urls:
            try:
                logger.info(f"Falling back to Wikimedia for '{query}'")
                urls = self._search_wikimedia(query, max_results=max_results)
            except Exception as e:
                logger.debug(f"Wikimedia fallback also failed: {e}")

        return urls[:max_results]

    def get_educational_image(self, topic: str, context: str = "") -> Optional[str]:
        """Get a single high-quality image for a topic.
        
        Tries multiple search strategies. NEVER returns a placeholder.
        Returns a local file path to a downloaded image, or None.
        """
        topic = (topic or "").strip()
        if not topic:
            return None

        # Strip leading scene numbers like "12 " or "14. "
        import re
        topic_clean = re.sub(r'^\d+[\.\s]+', '', topic).strip()
        if not topic_clean:
            topic_clean = topic

        # Build search queries - most specific first
        queries = []
        
        # Direct topic query (best for specific things like "Civil Rights March 1963")
        queries.append(topic_clean)
        
        # With "photo" suffix for historical/real topics
        queries.append(f"{topic_clean} photo")
        
        # With educational context
        if context:
            queries.append(f"{topic_clean} {context}")
        
        # With "illustration" for conceptual topics
        queries.append(f"{topic_clean} illustration")

        for query in queries:
            query = query.strip()
            if not query:
                continue
            
            logger.info(f"Searching images for: '{query}'")
            image_urls = self.search_images(query, max_results=3)
            
            for url in image_urls:
                local_path = self._download_image(url)
                if local_path:
                    logger.info(f"Successfully downloaded image for '{topic}': {local_path}")
                    return local_path
            
            logger.debug(f"No downloadable images found for query: '{query}'")

        logger.warning(f"Could not find any image for topic: '{topic}'")
        return None

    def _search_wikimedia(self, query: str, max_results: int = 3) -> List[str]:
        """Fallback: Search Wikimedia Commons for educational images."""
        urls = []
        try:
            resp = self.session.get(
                "https://commons.wikimedia.org/w/api.php",
                params={
                    "action": "query",
                    "list": "search",
                    "srsearch": f"{query} filetype:bitmap",
                    "srnamespace": "6",
                    "srlimit": max_results,
                    "format": "json",
                },
                timeout=_DOWNLOAD_TIMEOUT,
            )
            if resp.ok:
                data = resp.json()
                titles = [r["title"] for r in data.get("query", {}).get("search", [])]
                
                if titles:
                    info_resp = self.session.get(
                        "https://commons.wikimedia.org/w/api.php",
                        params={
                            "action": "query",
                            "titles": "|".join(titles[:max_results]),
                            "prop": "imageinfo",
                            "iiprop": "url",
                            "iiurlwidth": "800",
                            "format": "json",
                        },
                        timeout=_DOWNLOAD_TIMEOUT,
                    )
                    if info_resp.ok:
                        pages = info_resp.json().get("query", {}).get("pages", {})
                        for page in pages.values():
                            info = page.get("imageinfo", [{}])
                            if info:
                                thumb = info[0].get("thumburl") or info[0].get("url")
                                if thumb:
                                    urls.append(thumb)
        except Exception as e:
            logger.debug(f"Wikimedia search error: {e}")
        
        return urls[:max_results]

    def _download_image(self, url: str) -> Optional[str]:
        """Download an image and cache it locally.
        
        Validates the downloaded file is a real image.
        Returns the local file path or None on failure.
        """
        if not url:
            return None

        # Check cache first
        url_hash = hashlib.md5(url.encode()).hexdigest()
        
        for ext in [".png", ".jpg", ".jpeg", ".webp"]:
            cached = _CACHE_DIR / f"{url_hash}{ext}"
            if cached.exists() and cached.stat().st_size > 1000:
                # Verify it's still a valid image
                try:
                    from PIL import Image
                    with Image.open(str(cached)) as img:
                        img.verify()
                    return str(cached)
                except Exception:
                    cached.unlink(missing_ok=True)
        
        try:
            resp = self.session.get(url, timeout=_DOWNLOAD_TIMEOUT, stream=True)
            resp.raise_for_status()
            
            # Determine extension from content type
            content_type = resp.headers.get("content-type", "").lower()
            if "png" in content_type:
                ext = ".png"
            elif "jpeg" in content_type or "jpg" in content_type:
                ext = ".jpg"
            elif "webp" in content_type:
                ext = ".webp"
            elif "gif" in content_type:
                ext = ".gif"
            elif "svg" in content_type:
                # SVGs can't be used by Manim's ImageMobject, skip
                return None
            else:
                # Guess from URL
                url_lower = url.lower()
                if ".png" in url_lower:
                    ext = ".png"
                elif ".webp" in url_lower:
                    ext = ".webp"
                elif ".gif" in url_lower:
                    ext = ".gif"
                else:
                    ext = ".jpg"
            
            local_path = _CACHE_DIR / f"{url_hash}{ext}"
            
            # Download with size limit (10MB max)
            max_size = 10 * 1024 * 1024
            size = 0
            with open(local_path, "wb") as f:
                for chunk in resp.iter_content(chunk_size=8192):
                    size += len(chunk)
                    if size > max_size:
                        local_path.unlink(missing_ok=True)
                        return None
                    f.write(chunk)
            
            # Verify the file is a real image (not an error page or too small)
            if local_path.stat().st_size < 1000:
                local_path.unlink(missing_ok=True)
                return None
            
            # Validate with PIL
            try:
                from PIL import Image
                with Image.open(str(local_path)) as img:
                    img.verify()
                # Re-open after verify (verify() can make it unusable)
                with Image.open(str(local_path)) as img:
                    w, h = img.size
                    # Skip tiny images (likely icons/tracking pixels)
                    if w < 50 or h < 50:
                        local_path.unlink(missing_ok=True)
                        return None
                    # Convert webp/gif to png for Manim compatibility
                    if ext in (".webp", ".gif"):
                        png_path = local_path.with_suffix(".png")
                        img.convert("RGB").save(str(png_path), "PNG")
                        local_path.unlink(missing_ok=True)
                        return str(png_path)
            except Exception as e:
                logger.debug(f"Image validation failed for {url}: {e}")
                local_path.unlink(missing_ok=True)
                return None
            
            return str(local_path)
            
        except Exception as e:
            logger.debug(f"Download failed for {url}: {e}")
            return None

    def cleanup_cache(self, max_age_hours: int = _MAX_CACHE_AGE_HOURS):
        """Remove old cached images."""
        try:
            now = time.time()
            cutoff = now - (max_age_hours * 3600)
            for f in _CACHE_DIR.iterdir():
                try:
                    if f.stat().st_mtime < cutoff:
                        f.unlink()
                except Exception:
                    pass
        except Exception:
            pass


# Singleton instance
_web_image_service: Optional[WebImageService] = None


def get_web_image_service() -> WebImageService:
    """Get or create the singleton WebImageService."""
    global _web_image_service
    if _web_image_service is None:
        _web_image_service = WebImageService()
    return _web_image_service
