# Enhanced SVG System

## Overview

The Enhanced SVG System provides robust SVG fetching from multiple web sources with comprehensive fallbacks, caching, and sanitization. This system replaces the previous non-working SVG fetching implementation with a production-ready solution.

## Features

### 🔄 Multiple Web Sources
- **Wikimedia Commons**: High-quality educational SVGs
- **Iconify**: Modern icon library with extensive collection
- **Lucide**: Clean, customizable icons
- **Feather Icons**: Simple, elegant icons
- **Heroicons**: Beautiful hand-crafted icons

### 🛡️ Security & Sanitization
- Automatic removal of script tags and event handlers
- Content validation to ensure valid SVG
- Safe fallbacks when content is invalid

### ⚡ Performance
- Intelligent caching system
- MD5-based cache keys for efficient storage
- Automatic cache invalidation

### 🎯 Smart Search
- Direct URL support
- Query-based search across multiple sources
- Tag-based filtering
- Educational content mappings

## Architecture

### Core Components

1. **EnhancedSVGService** (`backend/new_backend/services/enhanced_svg_service.py`)
   - Main service class handling all SVG operations
   - Multiple source integration
   - Caching and sanitization

2. **EnhancedWebSVG** (`backend/enhanced_web_svg.py`)
   - Manim-compatible SVG class
   - Robust fallback system
   - Attribute delegation to underlying mobjects

3. **Integration Layer** (`backend/kodisc_renderer.py`)
   - Global function exposure
   - Manim prelude integration
   - Backward compatibility

## Usage

### Basic Usage

```python
from manim import *
from backend.enhanced_web_svg import WebSVG

class MyScene(Scene):
    def construct(self):
        # Load SVG by URL
        svg1 = WebSVG("https://upload.wikimedia.org/wikipedia/commons/3/3d/Atom.svg")
        
        # Load SVG by search query
        svg2 = WebSVG("calculator")
        
        # Load SVG with tags
        svg3 = WebSVG("molecule", tags=["chemistry", "science"])
        
        # Use in animations
        self.play(Create(svg1))
        self.play(svg2.animate.scale(2))
        self.play(svg3.animate.rotate(PI))
```

### Service-Level Usage

```python
from backend.new_backend.services.enhanced_svg_service import get_svg_service

# Get service instance
svg_service = get_svg_service()

# Fetch from URL
svg_path = svg_service.fetch_svg_from_url("https://example.com/icon.svg")

# Search and fetch
svg_path = svg_service.search_and_fetch_svg("atom", tags=["chemistry"])

# Create Manim mobject
mobject = svg_service.get_svg_mobject(svg_path)

# One-step fetch and create
mobject = svg_service.fetch_and_create_mobject("calculator")
```

### Safe Usage

```python
from backend.enhanced_web_svg import SafeWebSVG

# Safe loading that never raises exceptions
svg = SafeWebSVG("invalid_query")
if svg:
    # Use the SVG
    self.add(svg)
else:
    # Handle failure gracefully
    self.add(Circle(radius=0.5, color=BLUE))
```

## Educational Content Mappings

The system includes pre-mapped SVGs for common educational topics:

### Chemistry
- `atom` → Atom structure
- `molecule` → Molecular structure
- `beaker` → Laboratory beaker
- `test-tube` → Test tube
- `flask` → Erlenmeyer flask
- `microscope` → Microscope

### Physics
- `wave` → Wave pattern
- `lightning` → Lightning bolt
- `magnet` → Magnet
- `gear` → Mechanical gear
- `pulley` → Pulley system

### Mathematics
- `calculator` → Calculator
- `graph` → Graph/chart
- `function` → Mathematical function
- `geometry` → Geometric shapes
- `triangle` → Triangle

### Biology
- `dna` → DNA structure
- `cell` → Cell structure
- `plant` → Plant
- `animal` → Animal

### General
- `book` → Book
- `pencil` → Pencil
- `ruler` → Ruler
- `compass` → Compass
- `globe` → Globe
- `star` → Star

## Configuration

### Cache Directory
```python
# Default: /tmp/svg_cache
# Can be customized during service initialization
svg_service = EnhancedSVGService(cache_dir="/path/to/custom/cache")
```

### Environment Variables
```bash
# Cache directory (optional)
SVG_CACHE_DIR=/path/to/cache

# Timeout for web requests (default: 10.0 seconds)
SVG_TIMEOUT=15.0
```

## Integration with Video Generation

The enhanced SVG system is automatically integrated into the video generation pipeline:

1. **Topic Analysis**: System analyzes scene content to determine relevant SVG types
2. **Smart Search**: Searches for appropriate SVGs based on chemistry, physics, math, etc.
3. **Fallback Chain**: Multiple fallback sources ensure SVG availability
4. **Automatic Injection**: SVGs are automatically injected into generated scenes

### Scene Content Analysis

The system analyzes scene titles and scripts to determine appropriate SVG types:

```python
# Chemistry-related content
if "chemistry" in scene_title or "molecule" in scene_script:
    search_terms = ["atom", "molecule", "beaker", "flask"]

# Physics-related content  
elif "physics" in scene_title or "force" in scene_script:
    search_terms = ["wave", "magnet", "gear", "lightning"]

# Mathematics-related content
elif "math" in scene_title or "function" in scene_script:
    search_terms = ["calculator", "graph", "function", "triangle"]
```

## Error Handling

The system provides comprehensive error handling:

1. **Network Failures**: Graceful fallback to alternative sources
2. **Invalid Content**: Automatic sanitization and validation
3. **Missing Dependencies**: Fallback to simple geometric shapes
4. **Cache Issues**: Automatic cache recovery

## Performance Optimization

### Caching Strategy
- **MD5-based keys**: Efficient cache key generation
- **Content validation**: Ensures cached content is still valid
- **Automatic cleanup**: Prevents cache bloat

### Request Optimization
- **User-Agent headers**: Proper identification for web requests
- **Timeout management**: Prevents hanging requests
- **Connection pooling**: Efficient HTTP connections

## Testing

Run the test suite to verify system functionality:

```bash
python test_enhanced_svg_system.py
```

The test suite covers:
- Service initialization
- URL fetching
- Search functionality
- Mobject creation
- Caching
- Manim integration
- Error handling

## Migration from Old System

The enhanced system is backward compatible with the old WebSVG usage:

```python
# Old usage (still works)
from manim_kodisc import WebSVG
svg = WebSVG("https://example.com/icon.svg")

# New enhanced usage
from backend.enhanced_web_svg import WebSVG
svg = WebSVG("calculator")  # Now supports search queries
```

## Troubleshooting

### Common Issues

1. **SVG not loading**
   - Check network connectivity
   - Verify URL is accessible
   - Check cache directory permissions

2. **Invalid SVG content**
   - System automatically sanitizes content
   - Check source URL for valid SVG
   - Review sanitization logs

3. **Performance issues**
   - Clear cache directory
   - Check disk space
   - Monitor network requests

### Debug Mode

Enable debug logging to troubleshoot issues:

```python
import logging
logging.getLogger('backend.new_backend.services.enhanced_svg_service').setLevel(logging.DEBUG)
```

## Future Enhancements

Planned improvements:
- PNG fallback support
- Vector format conversion
- Advanced search algorithms
- Custom SVG source integration
- Real-time SVG generation
- Collaborative SVG sharing

## Contributing

To contribute to the enhanced SVG system:

1. Follow the existing code structure
2. Add comprehensive tests
3. Update documentation
4. Ensure backward compatibility
5. Test with multiple Manim versions

## License

This enhanced SVG system is part of the larger project and follows the same licensing terms.
