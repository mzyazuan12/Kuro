import io
import logging
from typing import Dict, Any, Optional, List, Tuple
from PIL import Image
import cv2
import numpy as np
import base64
import requests
import json
import os

logger = logging.getLogger(__name__)

class ImageProcessingService:
    """Service for processing images including OCR and content analysis"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.google_vision_api_key = config.get('google_vision_api_key')
        self.tesseract_path = config.get('tesseract_path')
        self.use_google_vision = bool(self.google_vision_api_key)
        
        # Initialize Tesseract if available
        if not self.use_google_vision:
            try:
                import pytesseract
                if self.tesseract_path:
                    pytesseract.pytesseract.tesseract_cmd = self.tesseract_path
                self.pytesseract = pytesseract
                logger.info("Tesseract OCR initialized")
            except ImportError:
                logger.warning("Tesseract not available, OCR will be disabled")
                self.pytesseract = None
        else:
            logger.info("Google Vision API configured for OCR")
    
    def extract_text_from_image(self, image_data: bytes) -> Dict[str, Any]:
        """Extract text from image using OCR"""
        try:
            if self.use_google_vision:
                return self._extract_text_google_vision(image_data)
            elif self.pytesseract:
                return self._extract_text_tesseract(image_data)
            else:
                return {
                    'text': '',
                    'confidence': 0,
                    'error': 'No OCR service available'
                }
        except Exception as e:
            logger.error(f"OCR extraction error: {str(e)}")
            return {
                'text': '',
                'confidence': 0,
                'error': str(e)
            }
    
    def _extract_text_google_vision(self, image_data: bytes) -> Dict[str, Any]:
        """Extract text using Google Vision API"""
        try:
            # Encode image to base64
            image_base64 = base64.b64encode(image_data).decode('utf-8')
            
            # Prepare request
            url = f"https://vision.googleapis.com/v1/images:annotate?key={self.google_vision_api_key}"
            
            payload = {
                "requests": [
                    {
                        "image": {
                            "content": image_base64
                        },
                        "features": [
                            {
                                "type": "TEXT_DETECTION",
                                "maxResults": 1
                            }
                        ]
                    }
                ]
            }
            
            headers = {
                'Content-Type': 'application/json'
            }
            
            response = requests.post(url, headers=headers, json=payload)
            response.raise_for_status()
            
            result = response.json()
            
            if 'responses' in result and result['responses']:
                response_data = result['responses'][0]
                
                if 'textAnnotations' in response_data and response_data['textAnnotations']:
                    # Get the full text (first annotation contains all text)
                    full_text = response_data['textAnnotations'][0]['description']
                    
                    # Calculate average confidence
                    confidences = []
                    for annotation in response_data['textAnnotations'][1:]:  # Skip first (full text)
                        if 'score' in annotation:
                            confidences.append(annotation['score'])
                    
                    avg_confidence = sum(confidences) / len(confidences) if confidences else 0.8
                    
                    return {
                        'text': full_text,
                        'confidence': avg_confidence,
                        'method': 'google_vision',
                        'word_count': len(full_text.split()),
                        'character_count': len(full_text)
                    }
            
            return {
                'text': '',
                'confidence': 0,
                'method': 'google_vision',
                'error': 'No text detected'
            }
        
        except Exception as e:
            logger.error(f"Google Vision API error: {str(e)}")
            return {
                'text': '',
                'confidence': 0,
                'method': 'google_vision',
                'error': str(e)
            }
    
    def _extract_text_tesseract(self, image_data: bytes) -> Dict[str, Any]:
        """Extract text using Tesseract OCR"""
        try:
            # Load image
            image = Image.open(io.BytesIO(image_data))
            
            # Convert to RGB if necessary
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            # Preprocess image for better OCR
            processed_image = self._preprocess_image_for_ocr(image)
            
            # Extract text
            text = self.pytesseract.image_to_string(processed_image, lang='eng')
            
            # Get confidence data
            try:
                data = self.pytesseract.image_to_data(processed_image, output_type=self.pytesseract.Output.DICT)
                confidences = [int(conf) for conf in data['conf'] if int(conf) > 0]
                avg_confidence = sum(confidences) / len(confidences) if confidences else 0
            except:
                avg_confidence = 0.5  # Default confidence
            
            return {
                'text': text.strip(),
                'confidence': avg_confidence / 100,  # Convert to 0-1 scale
                'method': 'tesseract',
                'word_count': len(text.split()),
                'character_count': len(text)
            }
        
        except Exception as e:
            logger.error(f"Tesseract OCR error: {str(e)}")
            return {
                'text': '',
                'confidence': 0,
                'method': 'tesseract',
                'error': str(e)
            }
    
    def _preprocess_image_for_ocr(self, image: Image.Image) -> Image.Image:
        """Preprocess image to improve OCR accuracy"""
        try:
            # Convert PIL image to OpenCV format
            cv_image = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
            
            # Convert to grayscale
            gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
            
            # Apply Gaussian blur to reduce noise
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)
            
            # Apply threshold to get binary image
            _, thresh = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
            # Morphological operations to clean up the image
            kernel = np.ones((1, 1), np.uint8)
            cleaned = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
            
            # Convert back to PIL Image
            return Image.fromarray(cleaned)
        
        except Exception as e:
            logger.error(f"Image preprocessing error: {str(e)}")
            return image  # Return original if preprocessing fails
    
    def analyze_image_content(self, image_data: bytes) -> Dict[str, Any]:
        """Analyze image content for objects, scenes, etc."""
        try:
            # Load image
            image = Image.open(io.BytesIO(image_data))
            
            # Basic image analysis
            analysis = {
                'width': image.width,
                'height': image.height,
                'format': image.format,
                'mode': image.mode,
                'aspect_ratio': image.width / image.height,
                'total_pixels': image.width * image.height,
                'is_landscape': image.width > image.height,
                'is_portrait': image.height > image.width,
                'is_square': image.width == image.height
            }
            
            # Color analysis
            if image.mode == 'RGB':
                colors = image.getcolors(maxcolors=256*256*256)
                if colors:
                    # Get dominant colors
                    dominant_colors = sorted(colors, key=lambda x: x[0], reverse=True)[:5]
                    analysis['dominant_colors'] = [
                        {'color': color, 'count': count} 
                        for count, color in dominant_colors
                    ]
            
            # Detect if image contains text (simple heuristic)
            try:
                if self.pytesseract:
                    # Quick text detection
                    text = self.pytesseract.image_to_string(image, lang='eng')
                    analysis['contains_text'] = len(text.strip()) > 0
                    analysis['text_length'] = len(text.strip())
                else:
                    analysis['contains_text'] = None
                    analysis['text_length'] = 0
            except:
                analysis['contains_text'] = None
                analysis['text_length'] = 0
            
            # Image quality assessment (simple heuristics)
            analysis['quality_indicators'] = {
                'resolution': 'high' if image.width * image.height > 1000000 else 'medium' if image.width * image.height > 100000 else 'low',
                'likely_screenshot': image.width == image.height and image.width in [1080, 1440, 1920],  # Common screenshot sizes
                'likely_document': image.height > image.width * 1.2  # Tall aspect ratio suggests document
            }
            
            return analysis
        
        except Exception as e:
            logger.error(f"Image content analysis error: {str(e)}")
            return {
                'error': str(e),
                'width': 0,
                'height': 0,
                'format': 'unknown'
            }
    
    def detect_mathematical_content(self, image_data: bytes) -> Dict[str, Any]:
        """Detect if image contains mathematical content"""
        try:
            # Extract text first
            ocr_result = self.extract_text_from_image(image_data)
            text = ocr_result.get('text', '')
            
            if not text:
                return {
                    'contains_math': False,
                    'confidence': 0,
                    'math_expressions': [],
                    'error': 'No text detected'
                }
            
            # Look for mathematical patterns
            import re
            
            # Common mathematical patterns
            math_patterns = [
                r'\b\d+\s*[+\-*/=]\s*\d+',  # Basic arithmetic
                r'\b\d+\s*[+\-*/]\s*\d+\s*=\s*\d+',  # Equations
                r'\b\w+\s*[+\-*/=]\s*\w+',  # Variables
                r'\b\w+\s*=\s*\w+',  # Assignments
                r'\b\w+\s*\(\s*\w+\s*\)',  # Functions
                r'\b\w+\s*\^\s*\d+',  # Exponents
                r'\b\w+\s*_\s*\w+',  # Subscripts
                r'\b\w+\s*/\s*\w+',  # Fractions
                r'\b\w+\s*\*\s*\w+',  # Multiplication
                r'\b\w+\s*-\s*\w+',  # Subtraction
                r'\b\w+\s*\+\s*\w+',  # Addition
                r'\b\w+\s*>\s*\w+',  # Greater than
                r'\b\w+\s*<\s*\w+',  # Less than
                r'\b\w+\s*>=\s*\w+',  # Greater than or equal
                r'\b\w+\s*<=\s*\w+',  # Less than or equal
            ]
            
            math_expressions = []
            for pattern in math_patterns:
                matches = re.findall(pattern, text, re.IGNORECASE)
                math_expressions.extend(matches)
            
            # Remove duplicates
            math_expressions = list(set(math_expressions))
            
            # Calculate confidence based on number of math expressions found
            confidence = min(len(math_expressions) * 0.2, 1.0)
            
            return {
                'contains_math': len(math_expressions) > 0,
                'confidence': confidence,
                'math_expressions': math_expressions,
                'total_expressions': len(math_expressions)
            }
        
        except Exception as e:
            logger.error(f"Mathematical content detection error: {str(e)}")
            return {
                'contains_math': False,
                'confidence': 0,
                'math_expressions': [],
                'error': str(e)
            }
    
    def process_image_for_chat(self, image_data: bytes) -> Dict[str, Any]:
        """Comprehensive image processing for chat context"""
        try:
            # Extract text
            ocr_result = self.extract_text_from_image(image_data)
            
            # Analyze content
            content_analysis = self.analyze_image_content(image_data)
            
            # Detect mathematical content
            math_analysis = self.detect_mathematical_content(image_data)
            
            # Combine results
            result = {
                'ocr': ocr_result,
                'content_analysis': content_analysis,
                'math_analysis': math_analysis,
                'processing_timestamp': str(datetime.utcnow().isoformat()),
                'success': True
            }
            
            # Generate context summary
            context_summary = self._generate_context_summary(result)
            result['context_summary'] = context_summary
            
            return result
        
        except Exception as e:
            logger.error(f"Image processing error: {str(e)}")
            return {
                'error': str(e),
                'success': False,
                'processing_timestamp': str(datetime.utcnow().isoformat())
            }
    
    def _generate_context_summary(self, processing_result: Dict[str, Any]) -> str:
        """Generate a human-readable context summary"""
        try:
            ocr = processing_result.get('ocr', {})
            content = processing_result.get('content_analysis', {})
            math = processing_result.get('math_analysis', {})
            
            summary_parts = []
            
            # Add text content
            if ocr.get('text'):
                text_length = ocr.get('character_count', 0)
                if text_length > 100:
                    summary_parts.append(f"Contains {text_length} characters of text")
                else:
                    summary_parts.append("Contains text content")
            
            # Add mathematical content
            if math.get('contains_math'):
                expr_count = math.get('total_expressions', 0)
                summary_parts.append(f"Contains {expr_count} mathematical expressions")
            
            # Add image characteristics
            if content.get('width') and content.get('height'):
                summary_parts.append(f"Image dimensions: {content['width']}x{content['height']}")
            
            if content.get('quality_indicators', {}).get('likely_document'):
                summary_parts.append("Appears to be a document")
            elif content.get('quality_indicators', {}).get('likely_screenshot'):
                summary_parts.append("Appears to be a screenshot")
            
            return "; ".join(summary_parts) if summary_parts else "Image uploaded"
        
        except Exception as e:
            logger.error(f"Context summary generation error: {str(e)}")
            return "Image uploaded"
