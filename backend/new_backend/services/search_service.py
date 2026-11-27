from __future__ import annotations

from typing import List, Dict, Any, Iterator
from datetime import datetime
import re
import html
import requests
import os
import warnings
import logging
import threading

logger = logging.getLogger(__name__)


class MultiSourceSearch:
    """Aggregates results from multiple sources and normalizes shape."""

    def __init__(self) -> None:
        pass

    def search(self, query: str, max_results: int = 8) -> List[Dict[str, Any]]:
        logger.info(f"MultiSourceSearch starting for query: '{query}' (max_results={max_results})")
        results: List[Dict[str, Any]] = []
        
        # Prioritize general web results from DuckDuckGo (most relevant for recent topics)
        ddg_results = self._search_duckduckgo(query, limit=max_results * 2)
        logger.info(f"DuckDuckGo returned {len(ddg_results)} results")
        results.extend(ddg_results)
        
        # Add Wikipedia for encyclopedic context
        wiki_results = self._search_wikipedia(query, limit=max_results // 2)
        logger.info(f"Wikipedia returned {len(wiki_results)} results")
        results.extend(wiki_results)
        
        # Only add academic sources if the query seems academic in nature
        q_lower = query.lower()
        is_academic = any(k in q_lower for k in [
            "paper", "research", "study", "journal", "thesis", "algorithm",
            "scientific", "peer reviewed", "publication", "arxiv"
        ])
        
        if is_academic:
            crossref_results = self._search_crossref(query, limit=max_results // 2)
            arxiv_results = self._search_arxiv(query, limit=max_results // 2)
            logger.info(f"Academic sources: Crossref={len(crossref_results)}, Arxiv={len(arxiv_results)}")
            results.extend(crossref_results)
            results.extend(arxiv_results)
        
        logger.info(f"Total raw results before dedup: {len(results)}")
        
        # Deduplicate by URL/title
        seen = set()
        normalized: List[Dict[str, Any]] = []
        for r in results:
            key = (r.get("url") or r.get("title"))
            if not key or key in seen:
                continue
            seen.add(key)
            r["credibility"] = self._credibility_of_source(r.get("source") or r.get("url") or "")
            if not r.get("logo_url"):
                host = ""
                try:
                    host = (r.get("url") or "").split("/")[2]
                except Exception:
                    host = ""
                r["logo_url"] = f"https://www.google.com/s2/favicons?domain={host}" if host else None
            normalized.append(r)
        
        logger.info(f"Returning {min(len(normalized), max_results)} deduplicated results")
        return normalized[:max_results]

    def get_images(self, query: str, limit: int = 8) -> List[Dict[str, Any]]:
        # DDG image endpoint frequently 403s in production environments.
        # Keep this off by default to avoid noisy logs and false "errors".
        if str(os.getenv("ENABLE_WEB_IMAGE_SEARCH", "0")).strip() not in ("1", "true", "True", "yes", "YES"):
            return []
        out: List[Dict[str, Any]] = []
        try:
            # Prefer the renamed package `ddgs`; fall back only if needed.
            try:
                from ddgs import DDGS  # type: ignore
            except Exception:
                warnings.filterwarnings(
                    "ignore",
                    message=r".*duckduckgo_search.*renamed to `ddgs`.*",
                    category=RuntimeWarning,
                )
                from duckduckgo_search import DDGS  # type: ignore
            with DDGS() as ddgs:
                results = ddgs.images(query, max_results=limit)
                if results:
                    for r in results:
                        out.append({
                            "title": r.get("title"),
                            "image": r.get("image"),
                            "thumbnail": r.get("thumbnail"),
                            "url": r.get("url"),
                            "source": r.get("source"),
                            "width": r.get("width"),
                            "height": r.get("height")
                        })
        except Exception:
            pass
        return out

    def get_videos(self, query: str, limit: int = 6) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        try:
            try:
                from ddgs import DDGS  # type: ignore
                logger.debug("Using new ddgs package for video search")
            except ImportError:
                logger.debug("Falling back to duckduckgo_search package for video search")
                warnings.filterwarnings(
                    "ignore",
                    message=r".*duckduckgo_search.*renamed to `ddgs`.*",
                    category=RuntimeWarning,
                )
                from duckduckgo_search import DDGS  # type: ignore
            with DDGS() as ddgs:
                results = list(ddgs.videos(query, max_results=limit))
                logger.info(f"DuckDuckGo video search for '{query}' returned {len(results)} results")
                for r in results:
                    # Normalize DDG video response
                    out.append({
                        "title": r.get("title"),
                        "description": r.get("content") or r.get("description"),
                        "url": r.get("content") or r.get("url"), # DDG videos usually point to youtube/etc
                        "publisher": r.get("publisher"),
                        "duration": r.get("duration"),
                        "published": r.get("published"),
                        "thumbnail": r.get("images", {}).get("large") if isinstance(r.get("images"), dict) else None
                    })
        except Exception as e:
            logger.error(f"DuckDuckGo video search error for '{query}': {type(e).__name__}: {e}")
        return out

    def search_streaming(self, query: str, max_results: int = 14) -> Iterator[Dict[str, Any]]:
        """
        Stream search results as they are found, yielding results incrementally.
        Yields dictionaries with 'type' field indicating: 'source', 'video', or 'image'
        """
        logger.info(f"MultiSourceSearch streaming for query: '{query}' (max_results={max_results})")
        seen = set()
        
        # Stream DuckDuckGo results first (most relevant)
        try:
            ddg_results = self._search_duckduckgo(query, limit=max_results * 2)
            for r in ddg_results:
                key = (r.get("url") or r.get("title"))
                if not key or key in seen:
                    continue
                seen.add(key)
                r["credibility"] = self._credibility_of_source(r.get("source") or r.get("url") or "")
                if not r.get("logo_url"):
                    host = ""
                    try:
                        host = (r.get("url") or "").split("/")[2]
                    except Exception:
                        host = ""
                    r["logo_url"] = f"https://www.google.com/s2/favicons?domain={host}" if host else None
                yield {"type": "source", "data": r}
        except Exception as e:
            logger.error(f"Error streaming DuckDuckGo results: {e}")
        
        # Stream Wikipedia results
        try:
            wiki_results = self._search_wikipedia(query, limit=max_results // 2)
            for r in wiki_results:
                key = (r.get("url") or r.get("title"))
                if not key or key in seen:
                    continue
                seen.add(key)
                r["credibility"] = self._credibility_of_source(r.get("source") or r.get("url") or "")
                yield {"type": "source", "data": r}
        except Exception as e:
            logger.error(f"Error streaming Wikipedia results: {e}")
        
        # Stream videos in parallel
        def stream_videos():
            try:
                videos = self.get_videos(query, limit=6)
                for v in videos:
                    yield {"type": "video", "data": v}
            except Exception as e:
                logger.error(f"Error streaming videos: {e}")
        
        # Stream images in parallel
        def stream_images():
            try:
                images = self.get_images(query, limit=8)
                for img in images:
                    yield {"type": "image", "data": img}
            except Exception as e:
                logger.error(f"Error streaming images: {e}")
        
        # Yield videos and images as they're found
        for item in stream_videos():
            yield item
        for item in stream_images():
            yield item
        
        # Stream academic sources if applicable
        q_lower = query.lower()
        is_academic = any(k in q_lower for k in [
            "paper", "research", "study", "journal", "thesis", "algorithm",
            "scientific", "peer reviewed", "publication", "arxiv"
        ])
        
        if is_academic:
            try:
                crossref_results = self._search_crossref(query, limit=max_results // 2)
                for r in crossref_results:
                    key = (r.get("url") or r.get("title"))
                    if not key or key in seen:
                        continue
                    seen.add(key)
                    r["credibility"] = self._credibility_of_source(r.get("source") or r.get("url") or "")
                    yield {"type": "source", "data": r}
            except Exception as e:
                logger.error(f"Error streaming Crossref results: {e}")
            
            try:
                arxiv_results = self._search_arxiv(query, limit=max_results // 2)
                for r in arxiv_results:
                    key = (r.get("url") or r.get("title"))
                    if not key or key in seen:
                        continue
                    seen.add(key)
                    r["credibility"] = self._credibility_of_source(r.get("source") or r.get("url") or "")
                    yield {"type": "source", "data": r}
            except Exception as e:
                logger.error(f"Error streaming Arxiv results: {e}")


    def _search_duckduckgo(self, query: str, limit: int) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        try:
            # Import the ddgs package (preferred)
            try:
                from ddgs import DDGS  # type: ignore
                logger.debug("Using new ddgs package for search")
            except ImportError:
                logger.debug("Falling back to duckduckgo_search package")
                warnings.filterwarnings(
                    "ignore",
                    message=r".*duckduckgo_search.*renamed to `ddgs`.*",
                    category=RuntimeWarning,
                )
                from duckduckgo_search import DDGS  # type: ignore
            
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=limit))
                logger.info(f"DuckDuckGo search for '{query}' returned {len(results)} raw results")
                
                for r in results:
                    url = r.get("href") or r.get("url") or ""
                    source = ""
                    try:
                        source = url.split("/")[2]
                    except Exception:
                        source = ""
                    out.append({
                        "title": r.get("title"),
                        "url": url,
                        "snippet": r.get("body"),
                        "source": source,
                        "published_date": None,
                        "logo_url": f"https://www.google.com/s2/favicons?domain={source}" if source else None,
                        "credibility": "general"
                    })
        except Exception as e:
            logger.error(f"DuckDuckGo search error for '{query}': {type(e).__name__}: {e}")
            import traceback
            logger.debug(traceback.format_exc())
        
        logger.info(f"DuckDuckGo returning {len(out)} results for '{query}'")
        return out

    def _search_wikipedia(self, query: str, limit: int) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        try:
            params = {
                "action": "query",
                "list": "search",
                "srsearch": query,
                "utf8": 1,
                "format": "json",
                "srlimit": limit,
            }
            resp = requests.get("https://en.wikipedia.org/w/api.php", params=params, timeout=8)
            if resp.ok:
                data = resp.json()
                for item in data.get("query", {}).get("search", [])[:limit]:
                    title = item.get("title")
                    snippet = html.unescape(re.sub('<[^<]+?>', '', item.get("snippet") or ""))
                    url = f"https://en.wikipedia.org/wiki/{title.replace(' ', '_')}"
                    out.append({
                        "title": title,
                        "url": url,
                        "snippet": snippet,
                        "source": "wikipedia.org",
                        "published_date": None,
                        "logo_url": "https://www.wikipedia.org/static/favicon/wikipedia.ico",
                    })
        except Exception:
            pass
        return out

    def _search_crossref(self, query: str, limit: int) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        try:
            resp = requests.get("https://api.crossref.org/works", params={"query": query, "rows": limit}, timeout=8)
            if resp.ok:
                items = resp.json().get("message", {}).get("items", [])
                for it in items[:limit]:
                    title = (it.get("title") or [None])[0]
                    doi = it.get("DOI")
                    url = f"https://doi.org/{doi}" if doi else (it.get("URL") or None)
                    date_parts = (it.get("created", {}).get("date-time") or None)
                    out.append({
                        "title": title,
                        "url": url,
                        "snippet": (it.get("abstract") or "").strip()[:240],
                        "source": "crossref.org",
                        "published_date": date_parts,
                        "logo_url": "https://www.crossref.org/assets/favicon/favicon-32x32.png",
                    })
        except Exception:
            pass
        return out

    def _search_arxiv(self, query: str, limit: int) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        try:
            # Minimal Atom parsing
            feed = requests.get(
                "http://export.arxiv.org/api/query",
                params={"search_query": f"all:{query}", "start": 0, "max_results": limit},
                timeout=8,
            )
            if feed.ok:
                entries = re.findall(r"<entry>(.*?)</entry>", feed.text, flags=re.S)
                for e in entries[:limit]:
                    title_match = re.search(r"<title>(.*?)</title>", e, flags=re.S)
                    link_match = re.search(r"<link[^>]*href=\"([^\"]+)\"", e)
                    summary_match = re.search(r"<summary>(.*?)</summary>", e, flags=re.S)
                    title = html.unescape((title_match.group(1).strip() if title_match else "").replace("\n", " "))
                    url = link_match.group(1) if link_match else None
                    snippet = html.unescape((summary_match.group(1).strip() if summary_match else "")[:240])
                    out.append({
                        "title": title,
                        "url": url,
                        "snippet": snippet,
                        "source": "arxiv.org",
                        "published_date": None,
                        "logo_url": "https://static.arxiv.org/static/browse/0.3.5/images/icons/favicon-32x32.png",
                    })
        except Exception:
            pass
        return out

    def _credibility_of_source(self, src: str) -> str:
        s = str(src).lower()
        if any(t in s for t in ["doi.org", "crossref", "arxiv.org", "pubmed", ".gov", ".edu"]):
            return "high"
        if "wikipedia" in s:
            return "medium"
        return "general"

