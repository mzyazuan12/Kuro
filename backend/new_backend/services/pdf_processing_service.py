import io
import logging
from typing import Dict, Any, Optional, List, Tuple
import PyPDF2
import fitz  # PyMuPDF
import base64
import re
from datetime import datetime

logger = logging.getLogger(__name__)

class PDFProcessingService:
    """Service for processing PDF documents and extracting text content"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.max_pages_to_process = config.get('max_pages_to_process', 50)
        self.extract_images = config.get('extract_images', False)
        self.preserve_formatting = config.get('preserve_formatting', True)
    
    def extract_text_from_pdf(self, pdf_data: bytes) -> Dict[str, Any]:
        """Extract text content from PDF"""
        try:
            # Try PyMuPDF first (better text extraction)
            try:
                return self._extract_text_pymupdf(pdf_data)
            except Exception as e:
                logger.warning(f"PyMuPDF extraction failed: {str(e)}, trying PyPDF2")
                return self._extract_text_pypdf2(pdf_data)
        
        except Exception as e:
            logger.error(f"PDF text extraction error: {str(e)}")
            return {
                'text': '',
                'pages': [],
                'total_pages': 0,
                'error': str(e),
                'success': False
            }
    
    def _extract_text_pymupdf(self, pdf_data: bytes) -> Dict[str, Any]:
        """Extract text using PyMuPDF (fitz)"""
        try:
            # Open PDF from bytes
            pdf_document = fitz.open(stream=pdf_data, filetype="pdf")
            
            total_pages = len(pdf_document)
            pages_to_process = min(total_pages, self.max_pages_to_process)
            
            pages = []
            full_text = []
            
            for page_num in range(pages_to_process):
                page = pdf_document[page_num]
                
                # Extract text
                text = page.get_text()
                
                # Extract text blocks with formatting if requested
                if self.preserve_formatting:
                    blocks = page.get_text("dict")
                    formatted_text = self._format_text_blocks(blocks)
                else:
                    formatted_text = text
                
                page_info = {
                    'page_number': page_num + 1,
                    'text': text,
                    'formatted_text': formatted_text,
                    'character_count': len(text),
                    'word_count': len(text.split()),
                    'has_images': len(page.get_images()) > 0,
                    'has_tables': self._detect_tables(page),
                    'rotation': page.rotation
                }
                
                pages.append(page_info)
                full_text.append(text)
            
            pdf_document.close()
            
            # Combine all text
            combined_text = '\n\n'.join(full_text)
            
            return {
                'text': combined_text,
                'pages': pages,
                'total_pages': total_pages,
                'processed_pages': pages_to_process,
                'method': 'pymupdf',
                'success': True,
                'character_count': len(combined_text),
                'word_count': len(combined_text.split()),
                'has_images': any(page['has_images'] for page in pages),
                'has_tables': any(page['has_tables'] for page in pages)
            }
        
        except Exception as e:
            logger.error(f"PyMuPDF extraction error: {str(e)}")
            raise
    
    def _extract_text_pypdf2(self, pdf_data: bytes) -> Dict[str, Any]:
        """Extract text using PyPDF2 (fallback)"""
        try:
            pdf_reader = PyPDF2.PdfReader(io.BytesIO(pdf_data))
            
            total_pages = len(pdf_reader.pages)
            pages_to_process = min(total_pages, self.max_pages_to_process)
            
            pages = []
            full_text = []
            
            for page_num in range(pages_to_process):
                page = pdf_reader.pages[page_num]
                text = page.extract_text()
                
                page_info = {
                    'page_number': page_num + 1,
                    'text': text,
                    'formatted_text': text,  # PyPDF2 doesn't preserve formatting well
                    'character_count': len(text),
                    'word_count': len(text.split()),
                    'has_images': False,  # PyPDF2 doesn't easily detect images
                    'has_tables': False,  # PyPDF2 doesn't easily detect tables
                    'rotation': 0
                }
                
                pages.append(page_info)
                full_text.append(text)
            
            # Combine all text
            combined_text = '\n\n'.join(full_text)
            
            return {
                'text': combined_text,
                'pages': pages,
                'total_pages': total_pages,
                'processed_pages': pages_to_process,
                'method': 'pypdf2',
                'success': True,
                'character_count': len(combined_text),
                'word_count': len(combined_text.split()),
                'has_images': False,  # Unknown with PyPDF2
                'has_tables': False   # Unknown with PyPDF2
            }
        
        except Exception as e:
            logger.error(f"PyPDF2 extraction error: {str(e)}")
            raise
    
    def _format_text_blocks(self, blocks: Dict[str, Any]) -> str:
        """Format text blocks to preserve structure"""
        try:
            formatted_text = []
            
            for block in blocks.get('blocks', []):
                if 'lines' in block:
                    block_text = []
                    for line in block['lines']:
                        line_text = []
                        for span in line['spans']:
                            text = span['text']
                            # Preserve some formatting
                            if span.get('flags', 0) & 2**4:  # Bold
                                text = f"**{text}**"
                            if span.get('flags', 0) & 2**1:  # Italic
                                text = f"*{text}*"
                            line_text.append(text)
                        block_text.append(''.join(line_text))
                    formatted_text.append('\n'.join(block_text))
            
            return '\n\n'.join(formatted_text)
        
        except Exception as e:
            logger.error(f"Text formatting error: {str(e)}")
            return ""
    
    def _detect_tables(self, page) -> bool:
        """Detect if page contains tables (simple heuristic)"""
        try:
            # Look for table-like patterns in text
            text = page.get_text()
            
            # Simple heuristics for table detection
            table_indicators = [
                r'\|\s*\w+\s*\|',  # Pipe-separated values
                r'\s+\w+\s+\w+\s+\w+',  # Multiple words separated by spaces
                r'\t\w+\t\w+',  # Tab-separated values
                r'\s+\d+\s+\d+\s+\d+',  # Multiple numbers separated by spaces
            ]
            
            for pattern in table_indicators:
                if re.search(pattern, text):
                    return True
            
            return False
        
        except Exception as e:
            logger.error(f"Table detection error: {str(e)}")
            return False
    
    def extract_images_from_pdf(self, pdf_data: bytes) -> List[Dict[str, Any]]:
        """Extract images from PDF (if enabled)"""
        if not self.extract_images:
            return []
        
        try:
            pdf_document = fitz.open(stream=pdf_data, filetype="pdf")
            images = []
            
            for page_num in range(len(pdf_document)):
                page = pdf_document[page_num]
                page_images = page.get_images()
                
                for img_index, img in enumerate(page_images):
                    try:
                        # Get image data
                        xref = img[0]
                        pix = fitz.Pixmap(pdf_document, xref)
                        
                        if pix.n - pix.alpha < 4:  # GRAY or RGB
                            img_data = pix.tobytes("png")
                            
                            images.append({
                                'page_number': page_num + 1,
                                'image_index': img_index,
                                'width': pix.width,
                                'height': pix.height,
                                'data': base64.b64encode(img_data).decode('utf-8'),
                                'format': 'png'
                            })
                        
                        pix = None
                    
                    except Exception as e:
                        logger.warning(f"Failed to extract image {img_index} from page {page_num}: {str(e)}")
                        continue
            
            pdf_document.close()
            return images
        
        except Exception as e:
            logger.error(f"PDF image extraction error: {str(e)}")
            return []
    
    def analyze_pdf_content(self, pdf_data: bytes) -> Dict[str, Any]:
        """Analyze PDF content for structure and characteristics"""
        try:
            # Extract text first
            text_result = self.extract_text_from_pdf(pdf_data)
            
            if not text_result.get('success'):
                return {
                    'error': text_result.get('error'),
                    'success': False
                }
            
            text = text_result.get('text', '')
            
            # Analyze content structure
            analysis = {
                'total_pages': text_result.get('total_pages', 0),
                'processed_pages': text_result.get('processed_pages', 0),
                'character_count': len(text),
                'word_count': len(text.split()),
                'line_count': len(text.split('\n')),
                'paragraph_count': len([p for p in text.split('\n\n') if p.strip()]),
                'has_images': text_result.get('has_images', False),
                'has_tables': text_result.get('has_tables', False),
                'extraction_method': text_result.get('method', 'unknown')
            }
            
            # Detect document type
            analysis['document_type'] = self._detect_document_type(text)
            
            # Detect mathematical content
            analysis['math_analysis'] = self._detect_mathematical_content(text)
            
            # Detect language (simple heuristic)
            analysis['language'] = self._detect_language(text)
            
            # Content categories
            analysis['content_categories'] = self._categorize_content(text)
            
            return {
                'analysis': analysis,
                'success': True,
                'processing_timestamp': str(datetime.utcnow().isoformat())
            }
        
        except Exception as e:
            logger.error(f"PDF content analysis error: {str(e)}")
            return {
                'error': str(e),
                'success': False,
                'processing_timestamp': str(datetime.utcnow().isoformat())
            }
    
    def _detect_document_type(self, text: str) -> str:
        """Detect the type of document based on content"""
        try:
            text_lower = text.lower()
            
            # Academic/research indicators
            academic_indicators = ['abstract', 'introduction', 'methodology', 'results', 'conclusion', 'references', 'bibliography']
            if any(indicator in text_lower for indicator in academic_indicators):
                return 'academic_paper'
            
            # Technical documentation indicators
            tech_indicators = ['api', 'function', 'method', 'class', 'interface', 'configuration', 'installation']
            if any(indicator in text_lower for indicator in tech_indicators):
                return 'technical_documentation'
            
            # Legal document indicators
            legal_indicators = ['agreement', 'contract', 'terms', 'conditions', 'liability', 'jurisdiction']
            if any(indicator in text_lower for indicator in legal_indicators):
                return 'legal_document'
            
            # Financial document indicators
            financial_indicators = ['balance sheet', 'income statement', 'cash flow', 'revenue', 'expenses', 'profit']
            if any(indicator in text_lower for indicator in financial_indicators):
                return 'financial_document'
            
            # Educational material indicators
            educational_indicators = ['chapter', 'lesson', 'exercise', 'homework', 'quiz', 'test', 'assignment']
            if any(indicator in text_lower for indicator in educational_indicators):
                return 'educational_material'
            
            return 'general_document'
        
        except Exception as e:
            logger.error(f"Document type detection error: {str(e)}")
            return 'unknown'
    
    def _detect_mathematical_content(self, text: str) -> Dict[str, Any]:
        """Detect mathematical content in PDF text"""
        try:
            # Mathematical patterns
            math_patterns = [
                r'\b\d+\s*[+\-*/=]\s*\d+',  # Basic arithmetic
                r'\b\w+\s*[+\-*/=]\s*\w+',  # Variables
                r'\b\w+\s*\(\s*\w+\s*\)',  # Functions
                r'\b\w+\s*\^\s*\d+',  # Exponents
                r'\b\w+\s*_\s*\w+',  # Subscripts
                r'\b\w+\s*/\s*\w+',  # Fractions
                r'\b\w+\s*>\s*\w+',  # Greater than
                r'\b\w+\s*<\s*\w+',  # Less than
                r'\b\w+\s*>=\s*\w+',  # Greater than or equal
                r'\b\w+\s*<=\s*\w+',  # Less than or equal
                r'\b\w+\s*!=\s*\w+',  # Not equal
                r'\b\w+\s*==\s*\w+',  # Equal
                r'\b\w+\s*&&\s*\w+',  # Logical AND
                r'\b\w+\s*\|\|\s*\w+',  # Logical OR
            ]
            
            math_expressions = []
            for pattern in math_patterns:
                matches = re.findall(pattern, text, re.IGNORECASE)
                math_expressions.extend(matches)
            
            # Remove duplicates
            math_expressions = list(set(math_expressions))
            
            # Calculate confidence
            confidence = min(len(math_expressions) * 0.1, 1.0)
            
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
    
    def _detect_language(self, text: str) -> str:
        """Detect language of the text (simple heuristic)"""
        try:
            # Simple language detection based on common words
            english_words = ['the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by']
            spanish_words = ['el', 'la', 'de', 'que', 'y', 'a', 'en', 'un', 'es', 'se', 'no', 'te', 'lo', 'le']
            french_words = ['le', 'la', 'de', 'et', 'à', 'un', 'il', 'que', 'ne', 'se', 'ce', 'pas', 'son', 'avec']
            
            text_lower = text.lower()
            
            english_count = sum(1 for word in english_words if word in text_lower)
            spanish_count = sum(1 for word in spanish_words if word in text_lower)
            french_count = sum(1 for word in french_words if word in text_lower)
            
            if english_count > spanish_count and english_count > french_count:
                return 'english'
            elif spanish_count > french_count:
                return 'spanish'
            elif french_count > 0:
                return 'french'
            else:
                return 'unknown'
        
        except Exception as e:
            logger.error(f"Language detection error: {str(e)}")
            return 'unknown'
    
    def _categorize_content(self, text: str) -> List[str]:
        """Categorize content based on keywords"""
        try:
            categories = []
            text_lower = text.lower()
            
            # Define category keywords
            category_keywords = {
                'mathematics': ['equation', 'formula', 'theorem', 'proof', 'algebra', 'calculus', 'geometry', 'statistics'],
                'science': ['experiment', 'hypothesis', 'theory', 'research', 'data', 'analysis', 'results'],
                'technology': ['software', 'hardware', 'programming', 'code', 'algorithm', 'database', 'network'],
                'business': ['marketing', 'sales', 'revenue', 'profit', 'strategy', 'management', 'finance'],
                'education': ['learning', 'teaching', 'student', 'course', 'curriculum', 'assessment', 'knowledge'],
                'health': ['medical', 'health', 'treatment', 'diagnosis', 'patient', 'therapy', 'medicine'],
                'legal': ['law', 'legal', 'court', 'judge', 'attorney', 'contract', 'agreement', 'liability']
            }
            
            for category, keywords in category_keywords.items():
                if any(keyword in text_lower for keyword in keywords):
                    categories.append(category)
            
            return categories if categories else ['general']
        
        except Exception as e:
            logger.error(f"Content categorization error: {str(e)}")
            return ['general']
    
    def process_pdf_for_chat(self, pdf_data: bytes) -> Dict[str, Any]:
        """Comprehensive PDF processing for chat context"""
        try:
            # Extract text
            text_result = self.extract_text_from_pdf(pdf_data)
            
            # Analyze content
            analysis_result = self.analyze_pdf_content(pdf_data)
            
            # Extract images if enabled
            images = self.extract_images_from_pdf(pdf_data)
            
            # Combine results
            result = {
                'text_extraction': text_result,
                'content_analysis': analysis_result,
                'images': images,
                'processing_timestamp': str(datetime.utcnow().isoformat()),
                'success': True
            }
            
            # Generate context summary
            context_summary = self._generate_context_summary(result)
            result['context_summary'] = context_summary
            
            return result
        
        except Exception as e:
            logger.error(f"PDF processing error: {str(e)}")
            return {
                'error': str(e),
                'success': False,
                'processing_timestamp': str(datetime.utcnow().isoformat())
            }
    
    def _generate_context_summary(self, processing_result: Dict[str, Any]) -> str:
        """Generate a human-readable context summary"""
        try:
            text_result = processing_result.get('text_extraction', {})
            analysis = processing_result.get('content_analysis', {}).get('analysis', {})
            
            summary_parts = []
            
            # Add document info
            total_pages = analysis.get('total_pages', 0)
            if total_pages > 0:
                summary_parts.append(f"PDF document with {total_pages} pages")
            
            # Add content info
            word_count = analysis.get('word_count', 0)
            if word_count > 0:
                summary_parts.append(f"Contains {word_count} words")
            
            # Add document type
            doc_type = analysis.get('document_type', '')
            if doc_type and doc_type != 'general_document':
                summary_parts.append(f"Appears to be a {doc_type.replace('_', ' ')}")
            
            # Add content categories
            categories = analysis.get('content_categories', [])
            if categories and categories != ['general']:
                summary_parts.append(f"Content categories: {', '.join(categories)}")
            
            # Add special features
            if analysis.get('has_images'):
                summary_parts.append("Contains images")
            
            if analysis.get('has_tables'):
                summary_parts.append("Contains tables")
            
            if analysis.get('math_analysis', {}).get('contains_math'):
                summary_parts.append("Contains mathematical content")
            
            return "; ".join(summary_parts) if summary_parts else "PDF document uploaded"
        
        except Exception as e:
            logger.error(f"Context summary generation error: {str(e)}")
            return "PDF document uploaded"
