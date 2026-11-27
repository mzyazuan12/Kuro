#!/usr/bin/env python3
"""
SVG Integration Service for Advanced Video Visualizations

Fetches and integrates SVGs from the web for educational content,
converting them to Manim-compatible formats for video generation.
"""

import os
import re
import requests
import tempfile
import logging
from typing import Optional, Dict, Any, List
from urllib.parse import urljoin, urlparse
import xml.etree.ElementTree as ET
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class SVGResult:
    """Result of SVG processing"""
    success: bool
    svg_content: Optional[str] = None
    manim_code: Optional[str] = None
    error_message: Optional[str] = None
    source_url: Optional[str] = None

class SVGIntegrationService:
    """Service for fetching and integrating SVGs into Manim animations"""
    
    def __init__(self):
        self.temp_dir = tempfile.gettempdir()
        self.svg_cache = {}
        
        # Common SVG sources for educational content
        self.svg_sources = {
            'wikimedia': 'https://commons.wikimedia.org/wiki/Special:FilePath/',
            'openclipart': 'https://openclipart.org/image/800px/',
            'undraw': 'https://undraw.co/api/illustrations/',
            'iconify': 'https://api.iconify.design/'
        }
    
    def search_and_fetch_svg(self, topic: str, subject: str = "general") -> SVGResult:
        """Search for and fetch relevant SVG for a topic"""
        try:
            # Generate search terms based on topic and subject
            search_terms = self._generate_search_terms(topic, subject)
            
            # Try different sources
            for source_name, base_url in self.svg_sources.items():
                svg_result = self._fetch_from_source(search_terms, source_name, base_url)
                if svg_result.success:
                    return svg_result
            
            # If no SVG found, return graceful failure instead of raising error
            logger.info(f"No suitable SVG found for topic: {topic}. Continuing without SVG integration.")
            return SVGResult(success=False, error_message="No suitable SVG found for the topic")
            
        except Exception as e:
            logger.error(f"Error in SVG search and fetch: {e}")
            return SVGResult(
                success=False,
                error_message=f"SVG fetch failed: {str(e)}"
            )
    
    def _generate_search_terms(self, topic: str, subject: str) -> List[str]:
        """Generate relevant search terms for SVG lookup"""
        terms = []
        
        # Subject-specific terms
        if subject.lower() in ['physics', 'chemistry', 'biology']:
            terms.extend(['atom', 'molecule', 'wave', 'diagram', 'structure'])
        elif subject.lower() in ['mathematics', 'math']:
            terms.extend(['graph', 'function', 'geometry', 'equation', 'chart'])
        elif subject.lower() in ['computer science', 'programming']:
            terms.extend(['algorithm', 'network', 'tree', 'flowchart', 'binary'])
        elif subject.lower() in ['history', 'geography']:
            terms.extend(['map', 'timeline', 'world', 'country', 'historical'])
        
        # Topic-specific terms
        topic_words = re.findall(r'\b\w+\b', topic.lower())
        terms.extend(topic_words[:5])  # Limit to first 5 words
        
        return list(set(terms))  # Remove duplicates
    
    def _fetch_from_source(self, search_terms: List[str], source_name: str, base_url: str) -> SVGResult:
        """Fetch SVG from a specific source"""
        try:
            if source_name == 'wikimedia':
                return self._fetch_from_wikimedia(search_terms, base_url)
            elif source_name == 'iconify':
                return self._fetch_from_iconify(search_terms, base_url)
            else:
                # Generic fetch for other sources
                return self._generic_svg_fetch(search_terms, base_url)
                
        except Exception as e:
            logger.warning(f"Failed to fetch from {source_name}: {e}")
            return SVGResult(success=False, error_message=str(e))
    
    def _fetch_from_wikimedia(self, search_terms: List[str], base_url: str) -> SVGResult:
        """Fetch educational SVGs from Wikimedia Commons"""
        try:
            # Common educational SVG files on Wikimedia
            educational_svgs = {
                'atom': 'Stylised_atom_with_three_Bohr_model_orbits_and_stylised_nucleus.svg',
                'dna': 'DNA_simple2.svg',
                'brain': 'Brain_diagram.svg',
                'heart': 'Diagram_of_the_human_heart.svg',
                'solar': 'Solar_system.svg',
                'molecule': 'Caffeine_molecule.svg',
                'wave': 'Wave_interference.svg',
                'graph': 'Sine_cosine_plot.svg',
                'tree': 'Binary_tree.svg',
                'network': 'Network_topology.svg'
            }
            
            # Find matching SVG
            for term in search_terms:
                if term in educational_svgs:
                    svg_url = base_url + educational_svgs[term]
                    return self._download_and_process_svg(svg_url)
            
            return SVGResult(success=False, error_message="No matching educational SVG found")
            
        except Exception as e:
            return SVGResult(success=False, error_message=str(e))
    
    def _fetch_from_iconify(self, search_terms: List[str], base_url: str) -> SVGResult:
        """Fetch icons from Iconify API"""
        try:
            # Map terms to icon collections
            icon_mapping = {
                'atom': 'mdi:atom',
                'molecule': 'mdi:molecule',
                'brain': 'mdi:brain',
                'heart': 'mdi:heart',
                'computer': 'mdi:computer',
                'network': 'mdi:network',
                'graph': 'mdi:chart-line',
                'math': 'mdi:math-compass',
                'physics': 'mdi:atom-variant',
                'chemistry': 'mdi:flask',
                'biology': 'mdi:dna'
            }
            
            for term in search_terms:
                if term in icon_mapping:
                    icon_url = f"{base_url}{icon_mapping[term]}.svg"
                    return self._download_and_process_svg(icon_url)
            
            return SVGResult(success=False, error_message="No matching icon found")
            
        except Exception as e:
            return SVGResult(success=False, error_message=str(e))
    
    def _generic_svg_fetch(self, search_terms: List[str], base_url: str) -> SVGResult:
        """Generic SVG fetch method"""
        # This is a placeholder for other SVG sources
        return SVGResult(success=False, error_message="Generic fetch not implemented")
    
    def _download_and_process_svg(self, svg_url: str) -> SVGResult:
        """Download and process SVG content"""
        try:
            response = requests.get(svg_url, timeout=10)
            response.raise_for_status()
            
            svg_content = response.text
            
            # Validate SVG content
            if not self._is_valid_svg(svg_content):
                return SVGResult(success=False, error_message="Invalid SVG content")
            
            # Convert to Manim code
            manim_code = self._convert_svg_to_manim(svg_content)
            
            return SVGResult(
                success=True,
                svg_content=svg_content,
                manim_code=manim_code,
                source_url=svg_url
            )
            
        except Exception as e:
            return SVGResult(success=False, error_message=str(e))
    
    def _is_valid_svg(self, content: str) -> bool:
        """Validate SVG content"""
        try:
            # Check if it's valid XML and contains SVG elements
            root = ET.fromstring(content)
            return root.tag.endswith('svg') or 'svg' in root.tag.lower()
        except:
            return False
    
    def _convert_svg_to_manim(self, svg_content: str) -> str:
        """Convert SVG content to Manim code"""
        try:
            # Save SVG to temporary file
            temp_svg_path = os.path.join(self.temp_dir, f"temp_svg_{hash(svg_content)}.svg")
            with open(temp_svg_path, 'w', encoding='utf-8') as f:
                f.write(svg_content)
            
            # Generate Manim code to display the SVG
            manim_code = f'''
        # SVG Integration
        svg_object = SVGMobject("{temp_svg_path}")
        svg_object.scale(2)  # Adjust scale as needed
        svg_object.move_to(ORIGIN)
        
        # Display the SVG
        self.play(Create(svg_object))
        self.wait(1)
        
        # Optional: Add title
        title = Text("Educational Diagram", font_size=24, color=WHITE)
        title.to_edge(UP)
        self.play(Write(title))
        '''
            
            return manim_code
            
        except Exception as e:
            logger.error(f"Error converting SVG to Manim: {e}")
            raise RuntimeError(f"Error converting SVG to Manim: {e}")
    
    def _generate_fallback_svg(self, topic: str, subject: str) -> SVGResult:
        """Generate a simple fallback SVG when none found"""
        try:
            # Create a simple geometric SVG based on subject
            if subject.lower() in ['mathematics', 'math']:
                svg_content = self._create_math_svg(topic)
            elif subject.lower() in ['physics', 'chemistry']:
                svg_content = self._create_science_svg(topic)
            elif subject.lower() in ['computer science', 'programming']:
                svg_content = self._create_cs_svg(topic)
            else:
                svg_content = self._create_generic_svg(topic)
            
            manim_code = self._convert_svg_to_manim(svg_content)
            
            return SVGResult(
                success=True,
                svg_content=svg_content,
                manim_code=manim_code,
                source_url="generated_fallback"
            )
            
        except Exception as e:
            return SVGResult(success=False, error_message=str(e))
    
    def _create_math_svg(self, topic: str) -> str:
        """Create a mathematical SVG"""
        return '''
        <svg width="200" height="200" xmlns="http://www.w3.org/2000/svg">
            <circle cx="100" cy="100" r="80" fill="none" stroke="blue" stroke-width="2"/>
            <line x1="20" y1="100" x2="180" y2="100" stroke="blue" stroke-width="1"/>
            <line x1="100" y1="20" x2="100" y2="180" stroke="blue" stroke-width="1"/>
            <text x="100" y="50" text-anchor="middle" fill="blue" font-size="14">Math</text>
        </svg>
        '''
    
    def _create_science_svg(self, topic: str) -> str:
        """Create a science-related SVG"""
        return '''
        <svg width="200" height="200" xmlns="http://www.w3.org/2000/svg">
            <circle cx="100" cy="100" r="20" fill="red"/>
            <circle cx="100" cy="100" r="50" fill="none" stroke="blue" stroke-width="2"/>
            <circle cx="100" cy="100" r="80" fill="none" stroke="green" stroke-width="2"/>
            <text x="100" y="190" text-anchor="middle" fill="black" font-size="12">Atom</text>
        </svg>
        '''
    
    def _create_cs_svg(self, topic: str) -> str:
        """Create a computer science SVG"""
        return '''
        <svg width="200" height="200" xmlns="http://www.w3.org/2000/svg">
            <rect x="50" y="50" width="100" height="60" fill="none" stroke="blue" stroke-width="2"/>
            <rect x="70" y="130" width="60" height="40" fill="none" stroke="blue" stroke-width="2"/>
            <line x1="100" y1="110" x2="100" y2="130" stroke="blue" stroke-width="2"/>
            <text x="100" y="85" text-anchor="middle" fill="blue" font-size="12">Algorithm</text>
        </svg>
        '''
    
    def _create_generic_svg(self, topic: str) -> str:
        """Create a generic educational SVG"""
        return '''
        <svg width="200" height="200" xmlns="http://www.w3.org/2000/svg">
            <rect x="50" y="50" width="100" height="100" fill="none" stroke="purple" stroke-width="2"/>
            <circle cx="100" cy="100" r="30" fill="none" stroke="orange" stroke-width="2"/>
            <text x="100" y="180" text-anchor="middle" fill="purple" font-size="14">Education</text>
        </svg>
        '''
    


# Global instance
_svg_service = None

def get_svg_integration_service() -> SVGIntegrationService:
    """Get the global SVG integration service instance"""
    global _svg_service
    if _svg_service is None:
        _svg_service = SVGIntegrationService()
    return _svg_service