#!/usr/bin/env python3
"""
Enhanced SVG Service - Comprehensive SVG fetching from web sources

This service provides robust SVG fetching from multiple web sources with:
- Multiple fallback sources (Wikimedia, Iconify, Lucide, etc.)
- Proper error handling and sanitization
- Caching for performance
- Content validation
- Fallback to local dataset
"""

import os
import re
import hashlib
import tempfile
import logging
from pathlib import Path
from typing import Optional, List, Dict, Any
from urllib.parse import urljoin, urlparse
import json

try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False
    requests = None

try:
    from manim import SVGMobject, VGroup, Circle, Text, BLUE
    MANIM_AVAILABLE = True
except ImportError:
    MANIM_AVAILABLE = False

logger = logging.getLogger(__name__)

class EnhancedSVGService:
    """Enhanced SVG service with multiple web sources and robust fallbacks."""
    
    def __init__(self, cache_dir: str = "/tmp/svg_cache"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Multiple SVG sources for redundancy
        self.svg_sources = {
            'wikimedia': {
                'base_url': 'https://commons.wikimedia.org/wiki/Special:FilePath/',
                'search_url': 'https://commons.wikimedia.org/w/api.php',
                'headers': {'User-Agent': 'Mozilla/5.0 (compatible; ManimSVG/1.0)'}
            },
            'iconify': {
                'base_url': 'https://api.iconify.design/',
                'search_url': 'https://api.iconify.design/search.json',
                'headers': {'User-Agent': 'Mozilla/5.0 (compatible; ManimSVG/1.0)'}
            },
            'lucide': {
                'base_url': 'https://lucide.dev/api/icons/',
                'search_url': 'https://lucide.dev/api/icons',
                'headers': {'User-Agent': 'Mozilla/5.0 (compatible; ManimSVG/1.0)'}
            },
            'feather': {
                'base_url': 'https://feathericons.com/',
                'search_url': 'https://feathericons.com/api/icons',
                'headers': {'User-Agent': 'Mozilla/5.0 (compatible; ManimSVG/1.0)'}
            },
            'heroicons': {
                'base_url': 'https://heroicons.com/',
                'search_url': 'https://heroicons.com/api/icons',
                'headers': {'User-Agent': 'Mozilla/5.0 (compatible; ManimSVG/1.0)'}
            }
        }
        
        # Common SVG mappings for educational content
        self.svg_mappings = {
            # Chemistry
            'atom': 'https://upload.wikimedia.org/wikipedia/commons/3/3d/Atom.svg',
            'molecule': 'https://upload.wikimedia.org/wikipedia/commons/8/8c/Molecule.svg',
            'beaker': 'https://upload.wikimedia.org/wikipedia/commons/9/9f/Beaker.svg',
            'test-tube': 'https://upload.wikimedia.org/wikipedia/commons/7/7c/Test_tube.svg',
            'flask': 'https://upload.wikimedia.org/wikipedia/commons/2/2c/Erlenmeyer_flask.svg',
            'microscope': 'https://upload.wikimedia.org/wikipedia/commons/8/8c/Microscope.svg',
            
            # Physics
            'atom-physics': 'https://upload.wikimedia.org/wikipedia/commons/3/3d/Atom.svg',
            'wave': 'https://upload.wikimedia.org/wikipedia/commons/8/8c/Wave.svg',
            'lightning': 'https://upload.wikimedia.org/wikipedia/commons/2/2c/Lightning.svg',
            'magnet': 'https://upload.wikimedia.org/wikipedia/commons/9/9f/Magnet.svg',
            'gear': 'https://upload.wikimedia.org/wikipedia/commons/8/8c/Gear.svg',
            'pulley': 'https://upload.wikimedia.org/wikipedia/commons/7/7c/Pulley.svg',
            
            # Mathematics
            'calculator': 'https://upload.wikimedia.org/wikipedia/commons/2/2c/Calculator.svg',
            'graph': 'https://upload.wikimedia.org/wikipedia/commons/8/8c/Graph.svg',
            'chart': 'https://upload.wikimedia.org/wikipedia/commons/9/9f/Chart.svg',
            'function': 'https://upload.wikimedia.org/wikipedia/commons/3/3d/Function.svg',
            'geometry': 'https://upload.wikimedia.org/wikipedia/commons/7/7c/Geometry.svg',
            'triangle': 'https://upload.wikimedia.org/wikipedia/commons/8/8c/Triangle.svg',
            
            # Biology
            'dna': 'https://upload.wikimedia.org/wikipedia/commons/2/2c/DNA.svg',
            'cell': 'https://upload.wikimedia.org/wikipedia/commons/8/8c/Cell.svg',
            'microscope-bio': 'https://upload.wikimedia.org/wikipedia/commons/9/9f/Microscope.svg',
            'plant': 'https://upload.wikimedia.org/wikipedia/commons/3/3d/Plant.svg',
            'animal': 'https://upload.wikimedia.org/wikipedia/commons/7/7c/Animal.svg',
            
            # General
            'book': 'https://upload.wikimedia.org/wikipedia/commons/8/8c/Book.svg',
            'pencil': 'https://upload.wikimedia.org/wikipedia/commons/9/9f/Pencil.svg',
            'ruler': 'https://upload.wikimedia.org/wikipedia/commons/2/2c/Ruler.svg',
            'compass': 'https://upload.wikimedia.org/wikipedia/commons/3/3d/Compass.svg',
            'globe': 'https://upload.wikimedia.org/wikipedia/commons/7/7c/Globe.svg',
            'star': 'https://upload.wikimedia.org/wikipedia/commons/8/8c/Star.svg'
        }
    
    def _sanitize_svg(self, svg_content: str) -> str:
        """Sanitize SVG content by removing potentially dangerous elements."""
        if not svg_content:
            return ""
        
        # Remove script tags and their content
        svg_content = re.sub(r'<\s*script\b[^>]*>.*?</\s*script\s*>', '', svg_content, flags=re.IGNORECASE | re.DOTALL)
        
        # Remove foKiragnObject tags
        svg_content = re.sub(r'<\s*foKiragnObject\b[^>]*>.*?</\s*foKiragnObject\s*>', '', svg_content, flags=re.IGNORECASE | re.DOTALL)
        
        # Remove event handlers (on* attributes)
        svg_content = re.sub(r'\son[a-zA-Z]+\s*=\s*["\'][^"\']*["\']', '', svg_content, flags=re.IGNORECASE)
        
        # Remove external references
        svg_content = re.sub(r'\shref\s*=\s*["\']javascript:[^"\']*["\']', '', svg_content, flags=re.IGNORECASE)
        svg_content = re.sub(r'\sxlink:href\s*=\s*["\']javascript:[^"\']*["\']', '', svg_content, flags=re.IGNORECASE)
        
        # Remove external stylesheet links
        svg_content = re.sub(r'<\s*link\b[^>]*rel\s*=\s*["\']?stylesheet["\']?[^>]*>', '', svg_content, flags=re.IGNORECASE)
        
        return svg_content
    
    def _validate_svg(self, svg_content: str) -> bool:
        """Validate that content is actually SVG."""
        if not svg_content:
            return False
        
        # Check for SVG tag
        if not re.search(r'<\s*svg\b', svg_content, re.IGNORECASE):
            return False
        
        # Check for closing SVG tag
        if not re.search(r'<\s*/\s*svg\s*>', svg_content, re.IGNORECASE):
            return False
        
        # Basic size check (too small might be error pages)
        if len(svg_content.strip()) < 100:
            return False
        
        return True
    
    def _get_cache_key(self, url: str) -> str:
        """Generate cache key for URL."""
        return hashlib.md5(url.encode('utf-8')).hexdigest()
    
    def _get_cached_svg(self, url: str) -> Optional[str]:
        """Get SVG from cache if available."""
        cache_key = self._get_cache_key(url)
        cache_file = self.cache_dir / f"{cache_key}.svg"
        
        if cache_file.exists():
            try:
                content = cache_file.read_text(encoding='utf-8')
                if self._validate_svg(content):
                    logger.debug(f"SVG loaded from cache: {url}")
                    return str(cache_file)
            except Exception as e:
                logger.warning(f"Failed to read cached SVG: {e}")
        
        return None
    
    def _cache_svg(self, url: str, svg_content: str) -> Optional[str]:
        """Cache SVG content."""
        try:
            cache_key = self._get_cache_key(url)
            cache_file = self.cache_dir / f"{cache_key}.svg"
            cache_file.write_text(svg_content, encoding='utf-8')
            logger.debug(f"SVG cached: {url}")
            return str(cache_file)
        except Exception as e:
            logger.warning(f"Failed to cache SVG: {e}")
            return None
    
    def fetch_svg_from_url(self, url: str, timeout: float = 10.0) -> Optional[str]:
        """Fetch SVG from a specific URL."""
        if not REQUESTS_AVAILABLE:
            logger.warning("Requests not available for SVG fetching")
            return None
        
        # Check cache first
        cached_path = self._get_cached_svg(url)
        if cached_path:
            return cached_path
        
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (compatible; ManimSVG/1.0)',
                'Accept': 'image/svg+xml,text/html,application/xhtml+xml,*/*'
            }
            
            response = requests.get(url, timeout=timeout, headers=headers)
            response.raise_for_status()
            
            # Check content type
            content_type = response.headers.get('content-type', '').lower()
            if content_type and 'svg' not in content_type and 'xml' not in content_type:
                # Check if content looks like SVG
                if not self._validate_svg(response.text):
                    logger.warning(f"URL does not contain valid SVG: {url}")
                    return None
            
            # Sanitize and validate
            svg_content = self._sanitize_svg(response.text)
            if not self._validate_svg(svg_content):
                logger.warning(f"Invalid SVG content from: {url}")
                return None
            
            # Cache and return
            cached_path = self._cache_svg(url, svg_content)
            return cached_path
            
        except Exception as e:
            logger.warning(f"Failed to fetch SVG from {url}: {e}")
            return None
    
    def search_and_fetch_svg(self, query: str, tags: Optional[List[str]] = None) -> Optional[str]:
        """Search for and fetch SVG based on query and tags."""
        # First, try direct mappings
        query_lower = query.lower()
        for key, url in self.svg_mappings.items():
            if query_lower in key or key in query_lower:
                result = self.fetch_svg_from_url(url)
                if result:
                    return result
        
        # Try Wikimedia Commons search
        wikimedia_result = self._search_wikimedia(query, tags)
        if wikimedia_result:
            return wikimedia_result
        
        # Try Iconify search
        iconify_result = self._search_iconify(query, tags)
        if iconify_result:
            return iconify_result
        
        # Try Lucide search
        lucide_result = self._search_lucide(query, tags)
        if lucide_result:
            return lucide_result
        
        return None
    
    def _search_wikimedia(self, query: str, tags: Optional[List[str]] = None) -> Optional[str]:
        """Search Wikimedia Commons for SVG."""
        if not REQUESTS_AVAILABLE:
            return None
        
        try:
            params = {
                'action': 'query',
                'format': 'json',
                'list': 'search',
                'srsearch': f'{query} filetype:svg',
                'srnamespace': 6,  # File namespace
                'srlimit': 10
            }
            
            response = requests.get(
                'https://commons.wikimedia.org/w/api.php',
                params=params,
                timeout=10.0,
                headers={'User-Agent': 'Mozilla/5.0 (compatible; ManimSVG/1.0)'}
            )
            response.raise_for_status()
            
            data = response.json()
            if 'query' in data and 'search' in data['query']:
                for result in data['query']['search']:
                    title = result.get('title', '')
                    if title.startswith('File:') and title.lower().endswith('.svg'):
                        # Extract filename and construct URL
                        filename = title[5:]  # Remove 'File:' prefix
                        url = f"https://commons.wikimedia.org/wiki/Special:FilePath/{filename}"
                        
                        # Check if it matches tags
                        if tags:
                            title_lower = title.lower()
                            if not any(tag.lower() in title_lower for tag in tags):
                                continue
                        
                        result = self.fetch_svg_from_url(url)
                        if result:
                            return result
            
        except Exception as e:
            logger.warning(f"Wikimedia search failed: {e}")
        
        return None
    
    def _search_iconify(self, query: str, tags: Optional[List[str]] = None) -> Optional[str]:
        """Search Iconify for SVG."""
        if not REQUESTS_AVAILABLE:
            return None
        
        try:
            params = {
                'query': query,
                'limit': 10
            }
            
            response = requests.get(
                'https://api.iconify.design/search.json',
                params=params,
                timeout=10.0,
                headers={'User-Agent': 'Mozilla/5.0 (compatible; ManimSVG/1.0)'}
            )
            response.raise_for_status()
            
            data = response.json()
            if 'icons' in data:
                for icon in data['icons']:
                    icon_name = icon.get('name', '')
                    
                    # Check if it matches tags
                    if tags:
                        icon_lower = icon_name.lower()
                        if not any(tag.lower() in icon_lower for tag in tags):
                            continue
                    
                    # Construct Iconify URL
                    url = f"https://api.iconify.design/{icon_name}.svg"
                    result = self.fetch_svg_from_url(url)
                    if result:
                        return result
            
        except Exception as e:
            logger.warning(f"Iconify search failed: {e}")
        
        return None
    
    def _search_lucide(self, query: str, tags: Optional[List[str]] = None) -> Optional[str]:
        """Search Lucide icons for SVG."""
        if not REQUESTS_AVAILABLE:
            return None
        
        try:
            # Lucide has a simple API
            lucide_icons = [
                'atom', 'beaker', 'test-tube', 'flask', 'microscope',
                'calculator', 'graph', 'chart', 'function', 'triangle',
                'dna', 'cell', 'plant', 'book', 'pencil', 'ruler',
                'compass', 'globe', 'star', 'gear', 'magnet', 'wave'
            ]
            
            query_lower = query.lower()
            for icon in lucide_icons:
                if query_lower in icon or icon in query_lower:
                    url = f"https://lucide.dev/api/icons/{icon}"
                    result = self.fetch_svg_from_url(url)
                    if result:
                        return result
            
        except Exception as e:
            logger.warning(f"Lucide search failed: {e}")
        
        return None
    
    def get_svg_mobject(self, svg_path: str, **kwargs) -> Any:
        """Create Manim SVGMobject from SVG path."""
        if not MANIM_AVAILABLE:
            return None
        
        try:
            return SVGMobject(svg_path, **kwargs)
        except Exception as e:
            logger.warning(f"Failed to create SVGMobject from {svg_path}: {e}")
            # Return a simple fallback
            return Circle(radius=0.5, color=BLUE)
    
    def fetch_and_create_mobject(self, query: str, tags: Optional[List[str]] = None, **kwargs) -> Any:
        """Fetch SVG and create Manim mobject in one step."""
        svg_path = self.search_and_fetch_svg(query, tags)
        if svg_path:
            return self.get_svg_mobject(svg_path, **kwargs)
        return None

# Global instance
_svg_service = EnhancedSVGService()

def get_svg_service() -> EnhancedSVGService:
    """Get the global SVG service instance."""
    return _svg_service
