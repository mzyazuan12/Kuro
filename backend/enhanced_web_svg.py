#!/usr/bin/env python3
"""
Enhanced WebSVG - Robust SVG loading from web sources

This module provides an enhanced WebSVG class that integrates with the
EnhancedSVGService for reliable SVG fetching from multiple web sources.
"""

import logging
from typing import Optional, Any, Union
from pathlib import Path

try:
    from manim import SVGMobject, VGroup, Circle, Text, BLUE, WHITE
    MANIM_AVAILABLE = True
except ImportError:
    MANIM_AVAILABLE = False

try:
    from backend.new_backend.services.enhanced_svg_service import get_svg_service
    SVG_SERVICE_AVAILABLE = True
except ImportError:
    SVG_SERVICE_AVAILABLE = False

logger = logging.getLogger(__name__)

class EnhancedWebSVG:
    """Enhanced WebSVG class with robust fallbacks and multiple sources."""
    
    def __init__(self, 
                 url_or_query: str, 
                 fallback_shape: Optional[Any] = None,
                 tags: Optional[list] = None,
                 **kwargs):
        """
        Initialize EnhancedWebSVG.
        
        Args:
            url_or_query: URL or search query for SVG
            fallback_shape: Fallback shape if SVG loading fails
            tags: Tags for filtering search results
            **kwargs: Additional arguments for SVGMobject
        """
        self.url_or_query = url_or_query
        self.fallback_shape = fallback_shape
        self.tags = tags or []
        self.kwargs = kwargs
        self.svg_path = None
        self.mobject = None
        
        # Try to load SVG
        self._load_svg()
    
    def _load_svg(self):
        """Load SVG using the enhanced service."""
        if not SVG_SERVICE_AVAILABLE:
            logger.warning("SVG service not available, using fallback")
            self._create_fallback()
            return
        
        try:
            svg_service = get_svg_service()
            
            # Check if it's a direct URL
            if self.url_or_query.startswith(('http://', 'https://')):
                self.svg_path = svg_service.fetch_svg_from_url(self.url_or_query)
            else:
                # Treat as search query
                self.svg_path = svg_service.search_and_fetch_svg(self.url_or_query, self.tags)
            
            if self.svg_path:
                # Create SVGMobject
                self.mobject = svg_service.get_svg_mobject(self.svg_path, **self.kwargs)
                if self.mobject:
                    logger.debug(f"Successfully loaded SVG: {self.url_or_query}")
                    return
            
        except Exception as e:
            logger.warning(f"Failed to load SVG from {self.url_or_query}: {e}")
        
        # Fallback if loading failed
        self._create_fallback()
    
    def _create_fallback(self):
        """Create fallback shape."""
        if not MANIM_AVAILABLE:
            return
        
        if self.fallback_shape:
            self.mobject = self.fallback_shape
        else:
            # Create a simple informative fallback
            fallback_group = VGroup()
            
            # Add a circle
            circle = Circle(radius=0.5, color=BLUE, fill_opacity=0.3)
            fallback_group.add(circle)
            
            # Add text label
            try:
                label = Text(self.url_or_query[:10] + "...", font_size=12, color=WHITE)
                label.move_to(circle.get_center())
                fallback_group.add(label)
            except Exception:
                pass
            
            self.mobject = fallback_group
        
        logger.debug(f"Using fallback for: {self.url_or_query}")
    
    def __getattr__(self, name):
        """Delegate attribute access to the underlying mobject."""
        if self.mobject is not None:
            return getattr(self.mobject, name)
        raise AttributeError(f"'{self.__class__.__name__}' object has no attribute '{name}'")
    
    def __getitem__(self, key):
        """Delegate indexing to the underlying mobject."""
        if self.mobject is not None:
            return self.mobject[key]
        raise IndexError("No mobject available")
    
    def __len__(self):
        """Return length of underlying mobject."""
        if self.mobject is not None:
            return len(self.mobject)
        return 0
    
    def __iter__(self):
        """Iterate over underlying mobject."""
        if self.mobject is not None:
            return iter(self.mobject)
        return iter([])

# Convenience function for backward compatibility
def WebSVG(url_or_query: str, **kwargs) -> EnhancedWebSVG:
    """Convenience function to create EnhancedWebSVG."""
    return EnhancedWebSVG(url_or_query, **kwargs)

# Enhanced SVG loading function
def load_web_svg(url_or_query: str, 
                 fallback_to_png: bool = True, 
                 tags: Optional[list] = None,
                 **kwargs) -> Union[EnhancedWebSVG, Any]:
    """
    Load SVG from web with enhanced fallbacks.
    
    Args:
        url_or_query: URL or search query
        fallback_to_png: Whether to fallback to PNG (not implemented yet)
        tags: Tags for filtering search results
        **kwargs: Additional arguments for SVGMobject
    
    Returns:
        EnhancedWebSVG object or fallback shape
    """
    return EnhancedWebSVG(url_or_query, tags=tags, **kwargs)

# Safe SVG loading function
def SafeWebSVG(url_or_query: str, **kwargs) -> Any:
    """
    Safe SVG loading that never raises exceptions.
    
    Args:
        url_or_query: URL or search query
        **kwargs: Additional arguments
    
    Returns:
        SVG mobject or fallback shape
    """
    try:
        return EnhancedWebSVG(url_or_query, **kwargs)
    except Exception as e:
        logger.warning(f"SafeWebSVG failed for {url_or_query}: {e}")
        if MANIM_AVAILABLE:
            return Circle(radius=0.5, color=BLUE)
        return None
