#!/usr/bin/env python3
"""
Web SVG Loader - Safe SVG fetching and sanitization for Manim

This module provides functionality to:
1. Fetch SVGs from web URLs safely
2. Sanitize SVG content by removing scripts and event handlers
3. Create Manim-compatible SVGMobject instances
4. Fallback to ImageMobject via PNG rasterization if needed
5. Cache downloads for performance
"""

import re
import os
import tempfile
import hashlib
from pathlib import Path
from typing import Optional, Union
import logging

try:
    import requests
except ImportError:
    requests = None

try:
    from manim import SVGMobject, ImageMobject, VGroup
except ImportError:
    # Fallback definitions if manim is not available
    class SVGMobject:
        def __init__(self, *args, **kwargs):
            pass
    
    class ImageMobject:
        def __init__(self, *args, **kwargs):
            pass
    
    class VGroup:
        def __init__(self, *args, **kwargs):
            pass

# Regex patterns for sanitization
SCRIPT_TAG = re.compile(r"<\s*script\b.*?</\s*script\s*>", re.I | re.S)
ON_ATTR = re.compile(r"\son\w+\s*=\s*['\"][^'\"]*['\"]?", re.I)
STYLE_LINK = re.compile(r"<\s*link\b[^>]*rel=['\"]?stylesheet['\"]?[^>]*>", re.I)
EXTERNAL_SCRIPT = re.compile(r"<\s*script\b[^>]*src\s*=\s*['\"][^'\"]*['\"][^>]*>", re.I)
DANGEROUS_ATTRS = re.compile(r"\s(href|xlink:href)\s*=\s*['\"]javascript:[^'\"]*['\"]?", re.I)

# Cache directory for downloaded SVGs
CACHE_DIR = Path(tempfile.gettempdir()) / "manim_svg_cache"
CACHE_DIR.mkdir(exist_ok=True)

class WebSVGLoader:
    """Safe web SVG loader with caching and sanitization."""
    
    def __init__(self, cache_enabled: bool = True, timeout: int = 15):
        self.cache_enabled = cache_enabled
        self.timeout = timeout
        self.logger = logging.getLogger(__name__)
    
    def _get_cache_path(self, url: str) -> Path:
        """Generate cache file path for a URL."""
        url_hash = hashlib.md5(url.encode()).hexdigest()
        return CACHE_DIR / f"{url_hash}.svg"
    
    def _fetch_svg_content(self, url: str) -> str:
        """Fetch SVG content from URL with caching."""
        if not requests:
            raise ImportError("requests library is required for web SVG loading")
        
        cache_path = self._get_cache_path(url)
        
        # Check cache first
        if self.cache_enabled and cache_path.exists():
            try:
                return cache_path.read_text(encoding='utf-8')
            except Exception as e:
                self.logger.warning(f"Failed to read cached SVG: {e}")
        
        # Fetch from web
        try:
            response = requests.get(url, timeout=self.timeout, headers={
                'User-Agent': 'Mozilla/5.0 (compatible; ManimSVGLoader/1.0)'
            })
            response.raise_for_status()
            
            content = response.text
            
            # Cache the content
            if self.cache_enabled:
                try:
                    cache_path.write_text(content, encoding='utf-8')
                except Exception as e:
                    self.logger.warning(f"Failed to cache SVG: {e}")
            
            return content
        
        except Exception as e:
            raise RuntimeError(f"Failed to fetch SVG from {url}: {e}")
    
    def _sanitize_svg(self, svg_content: str) -> str:
        """Sanitize SVG content by removing dangerous elements."""
        # Remove script tags
        svg_content = SCRIPT_TAG.sub("", svg_content)
        
        # Remove inline event handlers (onclick, onload, etc.)
        svg_content = ON_ATTR.sub("", svg_content)
        
        # Remove external stylesheet links
        svg_content = STYLE_LINK.sub("", svg_content)
        
        # Remove external script references
        svg_content = EXTERNAL_SCRIPT.sub("", svg_content)
        
        # Remove dangerous href attributes (javascript:)
        svg_content = DANGEROUS_ATTRS.sub("", svg_content)
        
        # Ensure SVG has proper XML declaration if missing
        if not svg_content.strip().startswith('<?xml'):
            if '<svg' in svg_content.lower():
                svg_content = '<?xml version="1.0" encoding="UTF-8"?>\n' + svg_content
        
        return svg_content
    
    def fetch_and_sanitize_svg(self, url: str) -> str:
        """Fetch SVG from URL and return path to sanitized temporary file."""
        # Fetch content
        svg_content = self._fetch_svg_content(url)
        
        # Sanitize content
        sanitized_content = self._sanitize_svg(svg_content)
        
        # Write to temporary file
        fd, temp_path = tempfile.mkstemp(suffix=".svg", prefix="manim_svg_")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(sanitized_content)
        except Exception:
            os.close(fd)
            raise
        
        return temp_path
    
    def load_web_svg(self, url: str, fallback_to_png: bool = True, **kwargs) -> Union[SVGMobject, ImageMobject, VGroup]:
        """Load SVG from web URL as Manim mobject."""
        try:
            # Get sanitized SVG file path
            svg_path = self.fetch_and_sanitize_svg(url)
            
            try:
                # Try to create SVGMobject
                svg_mobject = SVGMobject(svg_path, **kwargs)
                
                # Clean up temporary file
                try:
                    os.unlink(svg_path)
                except Exception:
                    pass
                
                return svg_mobject
            
            except Exception as svg_error:
                self.logger.warning(f"SVGMobject creation failed: {svg_error}")
                
                if fallback_to_png:
                    return self._fallback_to_png(svg_path, **kwargs)
                else:
                    raise svg_error
        
        except Exception as e:
            self.logger.error(f"Failed to load web SVG from {url}: {e}")
            # Return empty VGroup as final fallback
            return VGroup()
    
    def _fallback_to_png(self, svg_path: str, **kwargs) -> Union[ImageMobject, VGroup]:
        """Convert SVG to PNG and create ImageMobject."""
        try:
            # Try to import cairosvg for PNG conversion
            import cairosvg
            
            # Convert SVG to PNG
            png_path = svg_path.replace(".svg", ".png")
            cairosvg.svg2png(
                url=svg_path, 
                write_to=png_path, 
                output_width=1024,
                output_height=1024
            )
            
            # Create ImageMobject
            image_mobject = ImageMobject(png_path, **kwargs)
            
            # Clean up temporary files
            try:
                os.unlink(svg_path)
                os.unlink(png_path)
            except Exception:
                pass
            
            return image_mobject
        
        except ImportError:
            self.logger.warning("cairosvg not available for PNG fallback")
            # Clean up SVG file
            try:
                os.unlink(svg_path)
            except Exception:
                pass
            return VGroup()
        
        except Exception as e:
            self.logger.error(f"PNG fallback failed: {e}")
            # Clean up files
            try:
                os.unlink(svg_path)
            except Exception:
                pass
            return VGroup()

# Global loader instance
_default_loader = WebSVGLoader()

# Convenience functions
def fetch_and_sanitize_svg(url: str) -> str:
    """Fetch and sanitize SVG from URL, return temporary file path."""
    return _default_loader.fetch_and_sanitize_svg(url)

def load_web_svg(url: str, fallback_to_png: bool = True, **kwargs) -> Union[SVGMobject, ImageMobject, VGroup]:
    """Load SVG from web URL as Manim mobject."""
    return _default_loader.load_web_svg(url, fallback_to_png=fallback_to_png, **kwargs)

def clear_svg_cache():
    """Clear the SVG cache directory."""
    try:
        import shutil
        if CACHE_DIR.exists():
            shutil.rmtree(CACHE_DIR)
            CACHE_DIR.mkdir(exist_ok=True)
    except Exception as e:
        logging.warning(f"Failed to clear SVG cache: {e}")

# Example usage
if __name__ == "__main__":
    # Test the loader
    test_url = "https://upload.wikimedia.org/wikipedia/commons/0/02/Sine_wave.svg"
    
    try:
        loader = WebSVGLoader()
        svg_path = loader.fetch_and_sanitize_svg(test_url)
        print(f"SVG downloaded and sanitized: {svg_path}")
        
        # Clean up
        os.unlink(svg_path)
        
    except Exception as e:
        print(f"Test failed: {e}")