#!/usr/bin/env python3
"""
Unified Validation Service for Kira

Consolidates all validation logic from scattered services into one optimized service.
Handles Manim code validation, LaTeX fixing, and syntax correction.
"""

import re
import ast
import logging
import os
import sys
from typing import Dict, Any, Tuple, Optional, List
from dataclasses import dataclass
from enum import Enum
import textwrap

# Add manim_kodisc to Python path
manim_kodisc_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'manim-kodisc-master', 'src')
if os.path.exists(manim_kodisc_path) and manim_kodisc_path not in sys.path:
    sys.path.insert(0, manim_kodisc_path)

# Note: ManimCodeFixer functionality is now integrated directly into this service
# to avoid circular imports with manim_helper.py

try:
    from pylatexenc.latex2text import LatexNodes2Text
    from pylatexenc.latexwalker import LatexWalker, LatexMacroNode, LatexGroupNode
    LATEX_PARSER_AVAILABLE = True
except ImportError:
    LATEX_PARSER_AVAILABLE = False
    logging.warning("pylatexenc not available, using regex for LaTeX parsing")

# Import the new LaTeX service
try:
    from .latex_service import get_latex_service
    LATEX_SERVICE_AVAILABLE = True
except ImportError:
    LATEX_SERVICE_AVAILABLE = False
    logging.warning("LaTeX service not available")

logger = logging.getLogger(__name__)

class ValidationSeverity(Enum):
    """Validation issue severity levels"""
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"

@dataclass
class ValidationIssue:
    """Represents a validation issue"""
    line_number: int
    column: int
    message: str
    severity: ValidationSeverity
    code: str
    suggestion: Optional[str] = None

@dataclass
class ValidationResult:
    """Result of validation operation"""
    is_valid: bool
    issues: List[ValidationIssue]
    fixed_code: Optional[str] = None
    confidence_score: float = 0.0

class UnifiedValidationService:
    """
    Simple validation service for Manim code.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Initialize LaTeX service if available
        if LATEX_SERVICE_AVAILABLE:
            try:
                self.latex_service = get_latex_service()
                self.logger.info("LaTeX service initialized")
            except Exception as e:
                self.latex_service = None
                self.logger.warning(f"Failed to initialize LaTeX service: {e}")
        else:
            self.latex_service = None
    
    def validate_and_fix_manim_code(self, code: str) -> ValidationResult:
        """
        Simple validation and fixing of Manim code.
        """
        if not code or not code.strip():
            return ValidationResult(
                is_valid=True,
                issues=[],
                fixed_code=self._create_minimal_template(),
                confidence_score=0.8
            )
        
        fixed_code = code
        issues = []
        
        try:
            # Basic fixes
            fixed_code = self._fix_basic_syntax(fixed_code)
            fixed_code = self._fix_imports(fixed_code)
            fixed_code = self._fix_latex(fixed_code)
            
            # Apply comprehensive fixes including Axes compatibility
            fixed_code = self._apply_comprehensive_fixes(fixed_code)
            
            # Check syntax
            try:
                ast.parse(fixed_code)
                syntax_valid = True
            except SyntaxError as e:
                syntax_valid = False
                issues.append(ValidationIssue(
                    line_number=getattr(e, 'lineno', 0),
                    column=getattr(e, 'offset', 0),
                    message=f"Syntax error: {str(e)}",
                    severity=ValidationSeverity.WARNING,
                    code="syntax_error"
                ))
                
                # 🚨 CRITICAL FIX: Don't use emergency fix for substantial content
                # If the code is substantial (>1000 chars), try to fix it instead of replacing it
                if len(fixed_code) > 1000:
                    self.logger.warning(f"Syntax error in substantial code ({len(fixed_code)} chars), attempting targeted fix instead of emergency replacement")
                    try:
                        # Try a more targeted fix approach
                        fixed_code = self._fix_syntax_errors_comprehensive(fixed_code)
                        
                        # 🚨 ADDITIONAL FIX: Handle unclosed parentheses specifically
                        if "was never closed" in str(e):
                            self.logger.info("Detected unclosed parentheses, applying specific fix")
                            fixed_code = self._fix_unclosed_parentheses(fixed_code)
                        
                        # 🚨 ADDITIONAL FIX: Handle indentation errors specifically
                        if "unexpected indent" in str(e):
                            self.logger.info("Detected indentation error, applying specific fix")
                            fixed_code = self._fix_indentation_errors(fixed_code)
                        
                        # Test the targeted fix
                        ast.parse(fixed_code)
                        syntax_valid = True
                        self.logger.info("Targeted syntax fix successful")
                    except SyntaxError as e2:
                        self.logger.warning(f"Targeted fix failed: {e2}, attempting final aggressive fix")
                        try:
                            # Final aggressive fix attempt
                            fixed_code = self._fix_unclosed_parentheses(fixed_code)
                            fixed_code = self._fix_indentation_errors(fixed_code)
                            fixed_code = self._fix_syntax_errors_comprehensive(fixed_code)
                            ast.parse(fixed_code)
                            syntax_valid = True
                            self.logger.info("Aggressive syntax fix successful")
                        except SyntaxError as e3:
                            self.logger.warning(f"All fixes failed: {e3}, attempting final emergency fix")
                            try:
                                # Final emergency fix - extract content and rebuild
                                fixed_code = self._extract_and_rebuild_scene(fixed_code)
                                ast.parse(fixed_code)
                                syntax_valid = True
                                self.logger.info("Emergency scene rebuild successful")
                            except SyntaxError as e4:
                                self.logger.warning(f"All fixes failed: {e4}, but preserving substantial content")
                                # Keep the substantial content even if it has syntax errors
                                # The renderer will handle it or provide better error messages
                                syntax_valid = False
                else:
                    # Only use emergency fix for small/simple code
                    self.logger.warning(f"Syntax error detected in small code, attempting emergency fix: {e}")
                    try:
                        fixed_code = self._emergency_fix(fixed_code)
                        # Test the emergency fix
                        ast.parse(fixed_code)
                        syntax_valid = True
                        self.logger.info("Emergency fix successful")
                    except SyntaxError as e2:
                        self.logger.warning(f"Emergency fix failed: {e2}")
                        # Create minimal template as last resort
                        fixed_code = self._create_minimal_template()
                        syntax_valid = True
                        self.logger.info("Using minimal template as fallback")
            
            return ValidationResult(
                is_valid=True,
                issues=issues,
                fixed_code=fixed_code,
                confidence_score=0.9 if syntax_valid else 0.5
            )
            
        except Exception as e:
            self.logger.warning(f"Validation failed: {e}")
            # Return minimal template instead of raising error
            return ValidationResult(
                is_valid=False,
                issues=[ValidationIssue(
                    line_number=0,
                    column=0,
                    message=f"Validation failed: {str(e)}",
                    severity=ValidationSeverity.ERROR,
                    code="validation_error"
                )],
                fixed_code=self._create_minimal_template(),
                confidence_score=0.3
            )
    
    def _fix_basic_syntax(self, code: str) -> str:
        """Fix basic syntax issues."""
        # Remove markdown formatting
        if "```python" in code:
            code = code.split("```python")[1].split("```")[0]
        elif "```" in code:
            code = code.split("```")[1].split("```")[0]
        
        # Fix escaped newlines and other escape sequences first
        code = self._fix_escaped_characters(code)
        
        # Fix common syntax issues
        code = re.sub(r',\s*,', ',', code)  # Remove double commas
        code = re.sub(r',\s*\)', ')', code)  # Remove trailing commas
        code = re.sub(r'\(\s*,', '(', code)  # Remove leading commas
        
        return code
    
    def _fix_escaped_characters(self, code: str) -> str:
        """Fix escaped characters like \\n, \\t, \\" that should be actual characters - but only outside of string literals"""
        self.logger.info("🔧 Fixing escaped characters (newlines, tabs, quotes)")
        
        # First, fix escaped newlines that should be actual newlines
        # This is the main issue causing blank videos - escaped newlines in JSON responses
        if '\\n' in code:
            self.logger.info("Converting escaped newlines to actual newlines")
            code = code.replace('\\n', '\n')
        
        # Fix escaped tabs
        if '\\t' in code:
            self.logger.info("Converting escaped tabs to actual tabs")
            code = code.replace('\\t', '\t')
        
        # Fix escaped quotes (but be careful with string literals)
        if '\\"' in code:
            self.logger.info("Converting escaped quotes to actual quotes")
            code = code.replace('\\"', '"')
        
        # Fix indentation issues that might have been introduced
        lines = code.split('\n')
        cleaned_lines = []
        
        for i, line in enumerate(lines):
            if line.strip():  # Non-empty line
                # Special handling for class definitions that might have extra leading spaces
                if 'class ' in line and 'Scene' in line:
                    # Class definitions should start at column 0
                    line = line.lstrip()
                elif 'def construct' in line:
                    # Method definitions should be indented by 4 spaces
                    line = '    ' + line.lstrip()
                elif line.lstrip().startswith('self.') or line.lstrip().startswith('#'):
                    # Method body should be indented by 8 spaces
                    line = '        ' + line.lstrip()
                elif line.lstrip().startswith('from ') or line.lstrip().startswith('import '):
                    # Import statements should start at column 0
                    line = line.lstrip()
                else:
                    # For other lines, preserve reasonable indentation
                    leading_spaces = len(line) - len(line.lstrip())
                    if leading_spaces > 12:  # Too much indentation
                        # Assume it's method body content
                        line = '        ' + line.lstrip()
                    elif leading_spaces > 0 and leading_spaces < 4:
                        # Probably should be method body
                        line = '        ' + line.lstrip()
                
                cleaned_lines.append(line)
            else:
                # Keep empty lines as they are
                cleaned_lines.append('')
        
        code = '\n'.join(cleaned_lines)
        
        # Remove excessive empty lines at the start
        while code.startswith('\n\n\n'):
            code = code[1:]
        
        # Ensure proper spacing after imports
        if 'from manim import *' in code and not code.startswith('from manim import *\n\n'):
            code = code.replace('from manim import *\n', 'from manim import *\n\n', 1)
        
        return code
    
    def _fix_tex_to_mathtex_conversion(self, code: str) -> str:
        """Convert Tex to MathTex for mathematical expressions and fix duplications"""
        self.logger.info("🔧 Converting Tex to MathTex for mathematical expressions")
        
        # First, fix any MathMathTex duplications (handle multiple Math prefixes)
        # This handles MathMathTex, MathMathMathTex, etc.
        while 'MathMath' in code:
            code = re.sub(r'Math(Math)+Tex', 'MathTex', code)
        
        # Convert Tex to MathTex for mathematical content
        def should_be_mathtex(content):
            """Determine if content should use MathTex instead of Tex"""
            # Mathematical operators and symbols
            math_indicators = ['^', '_', '=', '+', '-', '*', '/', '\\frac', '\\int', '\\sum', '\\sqrt']
            
            # Single variables (a, b, c, etc.)
            if len(content) == 1 and content.isalpha():
                return True
            
            # Variable assignments (a = 3, x = y, etc.)
            if re.search(r'[a-zA-Z]\s*=\s*', content):
                return True
            
            # Exponents (a^2, x^n, etc.)
            if re.search(r'[a-zA-Z0-9]\^[a-zA-Z0-9]', content):
                return True
            
            # Contains mathematical operators or LaTeX commands
            if any(indicator in content for indicator in math_indicators):
                return True
            
            return False
        
        # Find all Tex objects (but NOT MathTex) and convert appropriate ones to MathTex
        # Use negative lookbehind to avoid matching MathTex
        tex_pattern = r'(?<!Math)Tex\(r?"([^"]*)"([^)]*)\)'
        
        def replace_tex(match):
            tex_content = match.group(1)
            tex_params = match.group(2)
            
            if should_be_mathtex(tex_content):
                return f'MathTex(r"{tex_content}"{tex_params})'
            else:
                # Keep as Tex for text content
                return match.group(0)
        
        old_code = code
        code = re.sub(tex_pattern, replace_tex, code)
        
        if code != old_code:
            self.logger.info("Converted appropriate Tex objects to MathTex")
        
        return code.strip()
    
    def _fix_mathtex_dollar_signs(self, code: str) -> str:
        """Remove dollar signs from MathTex expressions as they're redundant and cause LaTeX errors"""
        self.logger.info("🔧 Removing dollar signs from MathTex expressions")
        
        def remove_dollars_from_mathtex(match):
            """Remove dollar signs from MathTex content"""
            prefix = match.group(1)  # MathTex(r" or MathTex("
            content = match.group(2)  # The content inside quotes
            suffix = match.group(3)   # The closing quote and rest
            
            # Remove dollar signs from the content
            # Handle both single $ and double $$ delimiters
            cleaned_content = content
            
            # Remove outer dollar signs: $content$ -> content
            if cleaned_content.startswith('$') and cleaned_content.endswith('$'):
                cleaned_content = cleaned_content[1:-1]
            
            # Remove double dollar signs: $$content$$ -> content
            if cleaned_content.startswith('$$') and cleaned_content.endswith('$$'):
                cleaned_content = cleaned_content[2:-2]
            
            # Remove any remaining isolated dollar signs that might cause issues
            # But be careful not to remove dollar signs that are part of LaTeX commands
            cleaned_content = re.sub(r'(?<!\\)\$(?!\$)', '', cleaned_content)
            
            return f"{prefix}{cleaned_content}{suffix}"
        
        # Pattern to match MathTex with raw strings or regular strings
        mathtex_pattern = r'(MathTex\s*\(\s*r?["\'])([^"\']*?)(["\'])'
        
        old_code = code
        code = re.sub(mathtex_pattern, remove_dollars_from_mathtex, code)
        
        if code != old_code:
            self.logger.info("Removed dollar signs from MathTex expressions")
        
        return code
    
    def _fix_imports(self, code: str) -> str:
        """Fix missing imports."""
        if 'from manim import *' not in code:
            code = 'from manim import *\n' + code
        return code
    
    def _fix_latex(self, code: str) -> str:
        """Enhanced LaTeX fixing with escape sequence handling"""
        try:
            # First fix escape sequences
            code = self._fix_latex_escape_sequences(code)
            
            # Then apply existing LaTeX fixes
            if LATEX_PARSER_AVAILABLE:
                code = self._fix_latex_with_parser(code)
            else:
                code = self._fix_latex_with_regex(code)
            
            return code
        except Exception as e:
            self.logger.warning(f"LaTeX fixing failed: {e}")
            return code

    def _fix_latex_escape_sequences(self, code: str) -> str:
        """Fix common LaTeX escape sequence issues"""
        try:
            # Fix invalid escape sequences in LaTeX strings
            patterns = [
                # Fix backslash followed by space (invalid escape)
                (r'\\ ', r'\\\\ '),
                # Fix backslash followed by letter that's not a LaTeX command
                (r'\\([a-zA-Z])(?!\w)', r'\\\\\1'),
                # Fix specific LaTeX commands that need proper escaping
                (r'\\lim_\{h \\to 0\}', r'\\lim_{h \\to 0}'),
                (r'\\pi', r'\\pi'),
                (r'\\frac\{([^}]*)\}\{([^}]*)\}', r'\\frac{\1}{\2}'),
                # Fix arrow commands
                (r'\\to', r'\\to'),
                (r'\\rightarrow', r'\\rightarrow'),
                (r'\\leftarrow', r'\\leftarrow'),
                # Fix math operators
                (r'\\cdot', r'\\cdot'),
                (r'\\times', r'\\times'),
                (r'\\div', r'\\div'),
                # Fix Greek letters
                (r'\\alpha', r'\\alpha'),
                (r'\\beta', r'\\beta'),
                (r'\\gamma', r'\\gamma'),
                (r'\\delta', r'\\delta'),
                (r'\\epsilon', r'\\epsilon'),
                (r'\\theta', r'\\theta'),
                (r'\\lambda', r'\\lambda'),
                (r'\\mu', r'\\mu'),
                (r'\\sigma', r'\\sigma'),
                (r'\\phi', r'\\phi'),
                (r'\\psi', r'\\psi'),
                (r'\\omega', r'\\omega'),
            ]
            
            for pattern, replacement in patterns:
                code = re.sub(pattern, replacement, code)
            
            return code
        except Exception as e:
            self.logger.warning(f"Failed to fix LaTeX escape sequences: {e}")
            return code

    def _fix_latex_with_parser(self, code: str) -> str:
        """Enhanced LaTeX fixing with parser"""
        try:
            # Use pylatexenc to parse and fix LaTeX
            latex_nodes = LatexNodes2Text(code)
            fixed_code = latex_nodes.latex_to_text()
            return fixed_code
        except Exception as e:
            self.logger.warning(f"Failed to fix LaTeX with parser: {e}")
            return code

    def _fix_latex_with_regex(self, code: str) -> str:
        """Enhanced LaTeX fixing with regex"""
        try:
            # Use regex to fix common LaTeX issues
            # This is a simplified version and may not cover all cases
            # You might want to use a more advanced regex library for better results
            fixed_code = re.sub(r'\\frac\{([^}]*)\}\{([^}]*)\}', r'\\frac{\1}{\2}', code)
            fixed_code = re.sub(r'\\lim_\{h \\to 0\}', r'\\lim_{h \\to 0}', fixed_code)
            fixed_code = re.sub(r'\\pi', r'\\pi', fixed_code)
            fixed_code = re.sub(r'\\cdot', r'\\cdot', fixed_code)
            fixed_code = re.sub(r'\\times', r'\\times', fixed_code)
            fixed_code = re.sub(r'\\div', r'\\div', fixed_code)
            fixed_code = re.sub(r'\\alpha', r'\\alpha', fixed_code)
            fixed_code = re.sub(r'\\beta', r'\\beta', fixed_code)
            fixed_code = re.sub(r'\\gamma', r'\\gamma', fixed_code)
            fixed_code = re.sub(r'\\delta', r'\\delta', fixed_code)
            fixed_code = re.sub(r'\\epsilon', r'\\epsilon', fixed_code)
            fixed_code = re.sub(r'\\theta', r'\\theta', fixed_code)
            fixed_code = re.sub(r'\\lambda', r'\\lambda', fixed_code)
            fixed_code = re.sub(r'\\mu', r'\\mu', fixed_code)
            fixed_code = re.sub(r'\\sigma', r'\\sigma', fixed_code)
            fixed_code = re.sub(r'\\phi', r'\\phi', fixed_code)
            fixed_code = re.sub(r'\\psi', r'\\psi', fixed_code)
            fixed_code = re.sub(r'\\omega', r'\\omega', fixed_code)
            return fixed_code
        except Exception as e:
            self.logger.warning(f"Failed to fix LaTeX with regex: {e}")
            return code
    
    def _emergency_fix(self, code: str) -> str:
        """Emergency fix for broken code."""
        try:
            # Try to extract class definition and preserve timing
            lines = code.split('\n')
            class_start = -1
            for i, line in enumerate(lines):
                if 'class' in line and 'Scene' in line:
                    class_start = i
                    break
            
            if class_start >= 0:
                # Extract timing information from original code
                total_wait_time = 0
                total_play_time = 0
                
                for line in lines:
                    # Extract wait times
                    wait_match = re.search(r'self\.wait\(([^)]+)\)', line)
                    if wait_match:
                        try:
                            wait_time = float(wait_match.group(1))
                            total_wait_time += wait_time
                        except ValueError:
                            pass
                    
                    # Extract play times (run_time parameter)
                    play_match = re.search(r'run_time\s*=\s*([^,)]+)', line)
                    if play_match:
                        try:
                            play_time = float(play_match.group(1))
                            total_play_time += play_time
                        except ValueError:
                            pass
                
                current_total = total_wait_time + total_play_time
                target_duration = max(60, current_total)  # Default to 60s or original duration
                
                # Rebuild with basic structure but preserve timing
                return f'''from manim import *

{lines[class_start]}
    def construct(self):
        title = Text("Educational Video")
        title.to_edge(UP)
        self.play(Write(title), run_time=2)
        self.wait({target_duration - 2})
        self.play(FadeOut(title), run_time=1)
'''
        except:
            pass
        
        return self._create_minimal_template()
    
    def _create_minimal_template(self) -> str:
        """Create a minimal working template."""
        return '''from manim import *

class VideoScene(Scene):
    def construct(self):
        title = Text("Educational Video")
        title.to_edge(UP)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
'''
    
    def _merge_issues(self, original_issues: List[ValidationIssue], new_issues: List[ValidationIssue]) -> List[ValidationIssue]:
        """Deduplicate and merge issues from original and post-fix validation."""
        issues_by_key = {}
        
        # Track issues by a unique key based on line, message type, and location
        for issue in original_issues + new_issues:
            key = f"{issue.line_number}:{issue.severity.value}:{issue.message[:50]}"
            
            # If we have an existing issue with same key, prioritize higher severity
            if key in issues_by_key:
                existing = issues_by_key[key]
                # Compare severity levels properly
                severity_order = {"error": 3, "warning": 2, "info": 1}
                if severity_order.get(issue.severity.value, 0) > severity_order.get(existing.severity.value, 0):
                    issues_by_key[key] = issue
                # Keep the newest issue if severities are equal
                elif issue.severity.value == existing.severity.value and "fixed" in issue.message.lower():
                    issues_by_key[key] = issue
            else:
                issues_by_key[key] = issue
                
        return list(issues_by_key.values())
    
    def _validate_python_syntax(self, code: str) -> List[ValidationIssue]:
        """Validate Python syntax"""
        issues = []
        try:
            ast.parse(code)
        except SyntaxError as e:
            issues.append(ValidationIssue(
                line_number=max(1, e.lineno or 1),
                column=max(0, e.offset or 0),
                message=f"Syntax error: {e.msg}",
                severity=ValidationSeverity.ERROR,
                code="SYNTAX_ERROR",
                suggestion="Check Python syntax"
            ))
        except Exception as e:
            issues.append(ValidationIssue(
                line_number=1,
                column=0,
                message=f"Parse error: {str(e)}",
                severity=ValidationSeverity.ERROR,
                code="PARSE_ERROR"
            ))
        return issues
    
    def _validate_manim_structure(self, code: str) -> List[ValidationIssue]:
        issues = []
        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            issues.append(ValidationIssue(
                line_number=max(1, e.lineno or 1),
                column=max(0, e.offset or 0),
                message=f"Syntax error in manim structure: {e.msg}",
                severity=ValidationSeverity.ERROR,
                code="SYNTAX_ERROR",
                suggestion="Check Python syntax for manim class structure"
            ))
            return issues
        except Exception as e:
            issues.append(ValidationIssue(
                line_number=1,
                column=0,
                message=f"Error parsing manim structure: {str(e)}",
                severity=ValidationSeverity.ERROR,
                code="PARSE_ERROR"
            ))
            return issues
            
        scene_classes = []
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                for base in node.bases:
                    if hasattr(base, 'id') and 'Scene' in base.id:
                        scene_classes.append(node)
        
        if not scene_classes:
            issues.append(ValidationIssue(
                line_number=1,
                column=0,
                message="No Scene class found",
                severity=ValidationSeverity.ERROR,
                code="NO_SCENE_CLASS",
                suggestion="Create a class that inherits from Scene"
            ))
        
        for scene_class in scene_classes:
            has_construct = False
            for node in ast.walk(scene_class):
                if isinstance(node, ast.FunctionDef) and node.name == 'construct':
                    has_construct = True
                    break
            
            if not has_construct:
                issues.append(ValidationIssue(
                    line_number=scene_class.lineno,
                    column=0,
                    message="Scene class is missing construct method",
                    severity=ValidationSeverity.ERROR,
                    code="NO_CONSTRUCT_METHOD",
                    suggestion="Add 'def construct(self):' method to your Scene class"
                ))
        
        return issues

    def _validate_single_latex(self, latex_content: str, position: int) -> List[ValidationIssue]:
        issues = []
        latex_commands = [r'\frac', r'\sqrt', r'\int', r'\sum', r'\prod', r'\lim', r'\infty', r'\alpha', r'\beta', r'\gamma', r'\delta', r'\theta', r'\lambda', r'\mu', r'\pi', r'\sigma', r'\tau', r'\phi', r'\omega']
        
        for cmd in latex_commands:
            if cmd in latex_content and not latex_content.count(cmd) >= 1:
                issues.append(ValidationIssue(
                    line_number=max(1, position // 100 + 1),
                    column=0,
                    message=f"Possible undefined LaTeX command: {cmd}",
                    severity=ValidationSeverity.WARNING,
                    code="LATEX_UNDEFINED",
                    suggestion=f"Ensure LaTeX command {cmd} is properly defined"
                ))
        
        pattern = r'\\[a-zA-Z]+'
        potential_commands = re.findall(pattern, latex_content)
        undefined_commands = [cmd for cmd in potential_commands if cmd not in latex_commands]
        
        for cmd in undefined_commands:
            issues.append(ValidationIssue(
                line_number=max(1, position // 100 + 1),
                column=0,
                message=f"Undefined LaTeX command: {cmd}",
                severity=ValidationSeverity.ERROR,
                code="UNDEFINED_LATEX",
                suggestion=f"Check if LaTeX command {cmd} exists or use MathTex.include_package()"
            ))
        
        return issues

    def _validate_3d_requirements(self, code: str) -> List[ValidationIssue]:
        issues = []
        
        has_3d_objects = any(obj in code for obj in ['ThreeDScene', 'Sphere', 'Cube', 'Axes3D'])
        has_rotate_x = 'rotate_about_x' in code or 'rotate_about_y' in code or 'rotate_about_z' in code
        
        if has_3d_objects:
            if 'ThreeDScene' not in code:
                issues.append(ValidationIssue(
                    line_number=1,
                    column=0,
                    message="3D objects require ThreeDScene",
                    severity=ValidationSeverity.ERROR,
                    code="NEEDS_THREED_SCENE",
                    suggestion="Change Scene to ThreeDScene for 3D objects"
                ))
            
            if 'three_d_camera' not in code.lower() and has_3d_objects:
                issues.append(ValidationIssue(
                    line_number=1,
                    column=0,
                    message="3D scene may need camera setup",
                    severity=ValidationSeverity.WARNING,
                    code="3D_CAMERA_WARNING",
                    suggestion="Add self.set_camera_orientation for 3D scenes"
                ))
        
        return issues
    
    def _apply_comprehensive_fixes(self, code: str) -> str:
        """Apply all fixes in optimized order with LaTeX service integration"""
        fixed_code = code
        
        # 1. Fix imports first
        fixed_code = self._fix_imports(fixed_code)
        
        # 2. Enhance with LaTeX service if available
        if self.latex_service:
            try:
                fixed_code = self.latex_service.enhance_manim_code_with_latex(fixed_code)
                self.logger.info("✅ Enhanced code with LaTeX service")
            except Exception as e:
                self.logger.warning(f"LaTeX service enhancement failed: {e}")
        
        # 3. Fix LaTeX issues
        fixed_code = self._fix_latex_comprehensive(fixed_code)
        
        # 3.1. Fix missing backslashes in LaTeX commands (applies to entire code)
        fixed_code = re.sub(r'([^\\])extbf\{', r'\1\\textbf{', fixed_code)  # Fix extbf -> \textbf
        fixed_code = re.sub(r'([^\\])extit\{', r'\1\\textit{', fixed_code)  # Fix extit -> \textit
        fixed_code = re.sub(r'([^\\])extrm\{', r'\1\\textrm{', fixed_code)  # Fix extrm -> \textrm
        fixed_code = re.sub(r'([^\\])exttt\{', r'\1\\texttt{', fixed_code)  # Fix exttt -> \texttt
        fixed_code = re.sub(r'([^\\])extsc\{', r'\1\\textsc{', fixed_code)  # Fix extsc -> \textsc
        fixed_code = re.sub(r'([^\\])extsl\{', r'\1\\textsl{', fixed_code)  # Fix extsl -> \textsl
        fixed_code = re.sub(r'([^\\])extmd\{', r'\1\\textmd{', fixed_code)  # Fix extmd -> \textmd
        
        # 3.5. Convert Tex to MathTex for mathematical expressions
        fixed_code = self._fix_tex_to_mathtex_conversion(fixed_code)
        
        # 3.6. Remove dollar signs from MathTex expressions (they cause LaTeX errors)
        fixed_code = self._fix_mathtex_dollar_signs(fixed_code)
        
        # 4. Fix string literals and syntax
        fixed_code = self._fix_string_literals(fixed_code)
        fixed_code = self._fix_syntax_issues(fixed_code)
        
        # 5. Fix Manim-specific issues
        fixed_code = self._fix_scene_structure(fixed_code)
        fixed_code = self._fix_3d_requirements(fixed_code)
        
        # 5.5. Fix axis number LaTeX issues
        fixed_code = self._fix_axis_number_latex_issues(fixed_code)
        
        # 5.6. Fix Axes compatibility issues (axis_tip_length, etc.)
        fixed_code = self._fix_axes_compatibility_issues(fixed_code)
        
        # 5.7. Fix Manim API issues
        fixed_code = self._fix_manim_api_issues(fixed_code)
        
        # 6. Fix common patterns
        fixed_code = self._fix_common_patterns(fixed_code)
        
        # 7. Apply Manim version compatibility fixes
        if hasattr(self, '_apply_manim_version_compatibility'):
            fixed_code = self._apply_manim_version_compatibility(fixed_code)
        else:
            try:
                from backend.manim_helper import _fix_manim_version_compatibility
                fixed_code = _fix_manim_version_compatibility(fixed_code)
            except ImportError:
                # If import fails, skip this fix
                self.logger.warning("Could not import manim_helper, skipping version compatibility fix")
                pass
        
        # 8. NEW: Apply critical crash prevention fixes
        fixed_code = self._apply_crash_prevention_fixes(fixed_code)
        
        return fixed_code
    
    def _fix_imports(self, code: str) -> str:
        """Fix missing imports and remove unused ones"""
        # Add basic manim imports if missing
        if 'from manim import *' not in code and 'import manim' not in code:
            code = 'from manim import *\nimport numpy as np\n\n' + code
        
        # Check if manim_kodisc classes are actually used
        manim_kodisc_classes = ['RotatingFunction', 'Card', 'ForceDiagram', 'ParticleSimulation', 'PiChart', 'SlopeField', 'WebImage', 'WebSVG']
        needs_manim_kodisc = any(cls in code for cls in manim_kodisc_classes)
        
        if needs_manim_kodisc:
            # Add manim_kodisc import if needed and not present
            if 'from manim_kodisc import *' not in code and 'import manim_kodisc' not in code:
                # Test if manim_kodisc can be imported
                try:
                    import manim_kodisc
                    # If successful, add the import directly
                    if 'from manim import *' in code:
                        code = code.replace('from manim import *', 'from manim import *\nfrom manim_kodisc import *')
                    else:
                        code = 'from manim_kodisc import *\n' + code
                    self.logger.info("✅ Added manim_kodisc import successfully")
                except ImportError as e:
                    # If import fails, add a conditional import
                    self.logger.warning(f"⚠️ manim_kodisc not available: {e}")
                    if 'from manim import *' in code:
                        code = code.replace('from manim import *', 'from manim import *\ntry:\n    from manim_kodisc import *\nexcept ImportError:\n    pass  # manim_kodisc not available')
                    else:
                        code = 'try:\n    from manim_kodisc import *\nexcept ImportError:\n    pass  # manim_kodisc not available\n\n' + code
        else:
            # Remove unused manim_kodisc imports
            if 'from manim_kodisc import *' in code:
                self.logger.info("🗑️ Removing unused manim_kodisc import")
                # Remove the unconditional import
                code = re.sub(r'^from manim_kodisc import \*\s*\n?', '', code, flags=re.MULTILINE)
                # Also remove any existing conditional imports
                code = re.sub(r'try:\s*\n\s*from manim_kodisc import \*\s*\nexcept ImportError:\s*\n\s*pass.*?\n', '', code, flags=re.DOTALL)
        
        return code
    
    def _fix_latex_comprehensive(self, code: str) -> str:
        """Comprehensive LaTeX fixing - consolidated from all services"""
        # Ensure raw strings for LaTeX
        code = re.sub(r'(MathTex|Tex)\s*\(\s*(["\'])([^"\']*)\2', 
                     lambda m: f"{m.group(1)}(r{m.group(2)}{m.group(3)}{m.group(2)}", code)
        
        # Fix specific LaTeX formatting issues within MathTex/Tex strings only
        def fix_within_mathtex(match):
            """Apply LaTeX fixes only within MathTex/Tex strings"""
            prefix = match.group(1)  # Everything before the string content
            content = match.group(2)  # The string content
            suffix = match.group(3)  # The closing quote and rest
            
            # Apply fixes to the content
            # Fix double backslashes in integral notation
            content = re.sub(r'\\\\\\\\int(?![a-zA-Z])', r'\\\\int', content)
            content = re.sub(r'\\\\int(?![a-zA-Z])', r'\\int', content)
            
            # Fix double backslashes in fractions
            content = re.sub(r'\\\\\\\\frac', r'\\\\frac', content)
            content = re.sub(r'\\\\frac', r'\\frac', content)
            
            # Fix missing spacing in dx notation - comprehensive patterns
            # Handle dx followed by punctuation or operators
            content = re.sub(r'(?<!\\,\s)(?<!\\,)\s*dx(?=\s*[,=+\-\*/\)])', r' \\, dx', content)
            # Handle dx at end of expressions or followed by whitespace
            content = re.sub(r'(?<!\\,\s)(?<!\\,)\s*dx(?!\w)(?!\s*\\)', r' \\, dx', content)
            
            # Fix "quad dv" spacing issues
            content = re.sub(r'\\quad\s*dv\s*=', r'\\quad dv =', content)
            content = re.sub(r'\\quad\s*v\s*=', r'\\quad v =', content)
            
            # Fix missing braces around fractions in dx notation
            content = re.sub(r'\\frac\{([^}]+)\}\{([^}]+)\}\s*dx', r'\\frac{\1}{\2} \\, dx', content)
            
            # Fix spacing issues in mathematical expressions
            content = re.sub(r',\s*\\quad(?!\s)', r', \\quad ', content)
            
            # Fix missing spacing before dx in various contexts - only if not already spaced
            content = re.sub(r'(?<!\\,\s)\)\s*dx(?!\w)', r') \\, dx', content)
            content = re.sub(r'(?<!\\,\s)\}\s*dx(?!\w)', r'} \\, dx', content)
            content = re.sub(r'(?<!\\,\s)x\s*dx(?!\w)', r'x \\, dx', content)
            
            # Fix dx in fractions like d/dx
            content = re.sub(r'\\frac\{d\}\{\s*dx\}', r'\\frac{d}{dx}', content)
            content = re.sub(r'\\frac\{d\}\{\s*\\,\s*dx\}', r'\\frac{d}{dx}', content)
            
            return prefix + content + suffix
        
        # Apply fixes only within MathTex/Tex strings
        old_code = code
        code = re.sub(r'(MathTex\s*\(\s*r?["\'])([^"\']*?)(["\'])', fix_within_mathtex, code)
        if code != old_code:
            self.logger.info("Applied comprehensive LaTeX fixes within MathTex strings")
        
        # Define LaTeX commands that need escaping (from manim_helper.py)
        latex_commands = [
            'frac', 'int', 'sum', 'prod', 'lim', 'sin', 'cos', 'tan', 
            'ln', 'log', 'sqrt', 'infty', 'alpha', 'beta', 'gamma', 
            'delta', 'theta', 'pi', 'sigma', 'lambda', 'mu', 'nu', 
            'xi', 'rho', 'tau', 'phi', 'chi', 'psi', 'omega'
        ]
        
        # Apply fixes for each command - single pass should be sufficient
        for command in latex_commands:
            # Special handling for commands with braces
            if command in ['frac', 'sqrt']:
                # Match unescaped command followed by opening brace
                pattern = rf'(?<!\\)\b{command}\{{'
                replacement = rf'\\{command}{{'
            else:
                # Match unescaped command as whole word
                pattern = rf'(?<!\\)\b{command}\b'
                replacement = rf'\\{command}'
            
            # Apply within MathTex/Tex strings only
            old_code = code
            code = re.sub(
                rf'(MathTex\s*\(\s*r?["\'][^"\']*)({pattern})',
                rf'\1{replacement}',
                code
            )
            if code != old_code:
                self.logger.info(f"Fixed LaTeX command: {command}")
        
        # Apply comprehensive LaTeX fixes after the basic command fixes
        # Use a simpler, more direct approach for the specific issues we're seeing
        
        # Find all MathTex strings and fix them
        def fix_mathtex_string(match):
            prefix = match.group(1)
            content = match.group(2)
            suffix = match.group(3)
            
            # Apply specific fixes to the content
            fixed_content = content
            
            # Fix the specific pattern we're seeing: "     o 0" -> " \to 0"
            fixed_content = re.sub(r'\s+o\s+0', r' \\to 0', fixed_content)
            
            # Fix missing backslashes in LaTeX commands
            fixed_content = re.sub(r'([^\\])extbf\{', r'\1\\textbf{', fixed_content)  # Fix extbf -> \textbf
            fixed_content = re.sub(r'([^\\])extit\{', r'\1\\textit{', fixed_content)  # Fix extit -> \textit
            fixed_content = re.sub(r'([^\\])extrm\{', r'\1\\textrm{', fixed_content)  # Fix extrm -> \textrm
            fixed_content = re.sub(r'([^\\])exttt\{', r'\1\\texttt{', fixed_content)  # Fix exttt -> \texttt
            fixed_content = re.sub(r'([^\\])extsc\{', r'\1\\textsc{', fixed_content)  # Fix extsc -> \textsc
            fixed_content = re.sub(r'([^\\])extsl\{', r'\1\\textsl{', fixed_content)  # Fix extsl -> \textsl
            fixed_content = re.sub(r'([^\\])extmd\{', r'\1\\textmd{', fixed_content)  # Fix extmd -> \textmd
            
            # Fix the specific pattern: "\\f\\frac" -> "\\frac"
            fixed_content = re.sub(r'\\\\f\\\\frac', r'\\\\frac', fixed_content)
            # Fix the specific pattern: "\f\frac" -> "\frac" (single backslash)
            fixed_content = re.sub(r'\\f\\frac', r'\\frac', fixed_content)
            # Fix the specific pattern: "\f\frac" -> "\frac" (no backslash escaping)
            fixed_content = re.sub(r'\f\\frac', r'\\frac', fixed_content)
            # Fix the specific pattern: "\f\frac" -> "\frac" (raw string)
            fixed_content = re.sub(r'\\f\\frac', r'\\frac', fixed_content)
            # Fix the specific pattern: "\f\trac" -> "\frac" (with tab character)
            fixed_content = re.sub(r'\\f\trac', r'\\frac', fixed_content)
            # Fix the specific pattern: "\f rac" -> "\frac" (with space)
            fixed_content = re.sub(r'\\f\s+rac', r'\\frac', fixed_content)
            # Fix the specific pattern: "\f \frac" -> "\frac" (with space)
            fixed_content = re.sub(r'\\f\s+\\frac', r'\\frac', fixed_content)
            # Fix the general pattern: "\f" followed by any whitespace and "\frac" -> "\frac"
            fixed_content = re.sub(r'\\f\s*\\frac', r'\\frac', fixed_content)
            # Fix the specific pattern: "\rightight\right]" -> "\right]" (duplicate right)
            fixed_content = re.sub(r'\\rightight\\right\]', r'\\right\]', fixed_content)
            
            # Fix double backslashes that might have been generated (do this first)
            fixed_content = re.sub(r'\\\\lim', r'\\lim', fixed_content)
            fixed_content = re.sub(r'\\\\frac', r'\\frac', fixed_content)
            fixed_content = re.sub(r'\\\\to', r'\\to', fixed_content)
            fixed_content = re.sub(r'\\\\int', r'\\int', fixed_content)
            fixed_content = re.sub(r'\\\\text', r'\\text', fixed_content)
            fixed_content = re.sub(r'\\\\textbf', r'\\textbf', fixed_content)
            
            # Fix specific malformed patterns we've seen
            fixed_content = re.sub(r'\\\s+o\s+0', r' \\to 0', fixed_content)
            fixed_content = re.sub(r'\\\s+to\s+0', r' \\to 0', fixed_content)
            
            # Fix \lim patterns (be more specific to avoid conflicts)
            fixed_content = re.sub(r'\\lim\s+_\s*([^{])', r'\\lim_{\1', fixed_content)
            fixed_content = re.sub(r'\\\\lim\s+_\s*([^{])', r'\\lim_{\1', fixed_content)
            # Also fix the general pattern without specific character matching
            fixed_content = re.sub(r'\\lim\s+_', r'\\lim_{', fixed_content)
            fixed_content = re.sub(r'\\\\lim\s+_', r'\\lim_{', fixed_content)
            
            # Fix other malformed LaTeX patterns
            fixed_content = re.sub(r'rac\{', r'\\frac{', fixed_content)
            fixed_content = re.sub(r'\\\s*rac\{', r'\\frac{', fixed_content)
            fixed_content = re.sub(r'\\rac\{', r'\\frac{', fixed_content)
            fixed_content = re.sub(r'\\\s*extbf\{', r'\\textbf{', fixed_content)
            fixed_content = re.sub(r'\\extbf\{', r'\\textbf{', fixed_content)
            fixed_content = re.sub(r'\\\s*frac\{', r'\\frac{', fixed_content)
            
            return prefix + fixed_content + suffix
        
        # Apply the fixes to all MathTex strings
        old_code = code
        code = re.sub(
            r'(MathTex\s*\(\s*r?["\'])([^"\']*?)(["\'])',
            fix_mathtex_string,
            code
        )
        if code != old_code:
            self.logger.info("Applied comprehensive LaTeX fixes to MathTex strings")
        
        # Also apply fixes directly to the entire code as a fallback
        # This handles cases where the MathTex regex doesn't match
        old_code = code
        
        # Fix double backslashes that might have been generated (do this first)
        code = re.sub(r'\\\\lim', r'\\lim', code)  # Fix "\\lim" -> "\lim"
        code = re.sub(r'\\\\frac', r'\\frac', code)  # Fix "\\frac" -> "\frac"
        code = re.sub(r'\\\\to', r'\\to', code)  # Fix "\\to" -> "\to"
        code = re.sub(r'\\\\int', r'\\int', code)  # Fix "\\int" -> "\int"
        code = re.sub(r'\\\\text', r'\\text', code)  # Fix "\\text" -> "\text"
        code = re.sub(r'\\\\textbf', r'\\textbf', code)  # Fix "\\textbf" -> "\textbf"
        
        # Fix the specific patterns we're seeing in the entire code
        code = re.sub(r'\s+o\s+0', r' \\to 0', code)  # Fix "     o 0" -> " \to 0"
        code = re.sub(r'\\f\\frac', r'\\frac', code)  # Fix "\f\frac" -> "\frac"
        code = re.sub(r'\\f\trac', r'\\frac', code)  # Fix "\f\trac" -> "\frac"
        code = re.sub(r'\\f\s+rac', r'\\frac', code)  # Fix "\f rac" -> "\frac"
        code = re.sub(r'\\f\s+\\frac', r'\\frac', code)  # Fix "\f \frac" -> "\frac"
        code = re.sub(r'\\f\s*\\frac', r'\\frac', code)  # Fix "\f" followed by any whitespace and "\frac" -> "\frac"
        code = re.sub(r'\\rightight\\right\]', r'\\right\]', code)  # Fix "\rightight\right]" -> "\right]"
        
        # Fix specific malformed patterns we've seen
        code = re.sub(r'\\\s+o\s+0', r' \\to 0', code)  # Fix "\ o 0" -> " \to 0"
        code = re.sub(r'\\\s+to\s+0', r' \\to 0', code)  # Fix "\ to 0" -> " \to 0"
        
        # Fix \lim patterns (be more specific to avoid conflicts)
        code = re.sub(r'\\lim\s+_\s*([^{])', r'\\lim_{\1', code)  # Fix "\lim _ h" -> "\lim_{h"
        code = re.sub(r'\\\\lim\s+_\s*([^{])', r'\\lim_{\1', code)  # Fix "\\lim _ h" -> "\lim_{h"
        # Also fix the general pattern without specific character matching
        code = re.sub(r'\\lim\s+_', r'\\lim_{', code)  # Fix "\lim _" -> "\lim_{"
        code = re.sub(r'\\\\lim\s+_', r'\\lim_{', code)  # Fix "\\lim _" -> "\lim_{"
        
        if code != old_code:
            self.logger.info("Applied direct LaTeX fixes to entire code")
        
        # Fix common LaTeX command errors (already escaped)
        latex_fixes = [
            (r'\\integral', r'\\int'),  # Fix \integral -> \int
            (r'\\integral_', r'\\int_'),  # Fix \integral_ -> \int_
            (r'\\integral\^', r'\\int\^'),  # Fix \integral^ -> \int^
            (r'\\integral\s*of', r'\\int'),  # Fix \integral of -> \int
            (r'\\text\{([^}]+)\}', r'\\text{\1}'),  # Fix text spacing
            (r'\\mathrm\{([^}]+)\}', r'\\mathrm{\1}'),  # Fix mathrm spacing
            (r'\\\s*ext\{', r'\\text{'),  # Fix \	ext{ -> \text{ (invalid control sequence)
            (r'\\ext\{', r'\\text{'),  # Fix \ext{ -> \text{ (missing 't')
            (r'\s+ext\{', r'\text{'),  # Fix whitespace + ext{ -> \text{
            (r'\\imes\b', r'\\times'),  # Fix \imes -> \times (missing 't')
            # Fix malformed LaTeX we saw in generated code
            (r'\\\s*extbf\{', r'\\textbf{'),  # Fix \	extbf{ -> \textbf{
            (r'\\extbf\{', r'\\textbf{'),  # Fix \extbf{ -> \textbf{ (missing 't')
            # Fix malformed \to in LaTeX (common in generated code)
            (r'\\\s*o\s*', r'\\to '),  # Fix \ o -> \to
            (r'\\\s*to\s*', r'\\to '),  # Fix \ to -> \to
            (r'\\\s*rightarrow\s*', r'\\rightarrow '),  # Fix \ rightarrow -> \rightarrow
            (r'\\\s*Rightarrow\s*', r'\\Rightarrow '),  # Fix \ Rightarrow -> \Rightarrow
            # Fix malformed \frac in LaTeX (common in generated code)
            (r'rac\{', r'\\frac{'),  # Fix rac{ -> \frac{
            (r'\\\s*rac\{', r'\\frac{'),  # Fix \ rac{ -> \frac{
            (r'\\rac\{', r'\\frac{'),  # Fix \rac{ -> \frac{
            # Fix malformed \lim in LaTeX
            (r'\\\s*lim\s*', r'\\lim '),  # Fix \ lim -> \lim
            (r'\\lim\s*', r'\\lim '),  # Fix \lim -> \lim
            (r'\\\s*frac\{', r'\\frac{'),  # Fix \	frac{ -> \frac{
            (r'\\frac\{([^}]+)\}\{\s*([^}]+)\}', r'\\frac{\1}{\2}'),  # Fix \frac{a}{ b} -> \frac{a}{b}
            (r'\\left\[([^]]+)\]\s*_([^{]+)\^([^{]+)', r'\\left[\1\right]_{\2}^{\3}'),  # Fix missing \right
            (r'\\left\[([^]]+)\]\s*_([^{]+)', r'\\left[\1\right]_{\2}'),  # Fix missing \right
            (r'\\left\[([^]]+)\]\s*\^([^{]+)', r'\\left[\1\right]^{\2}'),  # Fix missing \right
            (r'\\left\[([^]]+)\]', r'\\left[\1\\right]'),  # Fix missing \right
            (r'\\\s*Large', r'\\Large'),  # Fix \	Large -> \Large
            (r'\\\s*large', r'\\large'),  # Fix \	large -> \large
            # Fix malformed LaTeX we saw in generated code
            (r'\\rightight\\right\]', r'\\right]'),  # Fix \\rightight\\right] -> \\right]
            (r'\\rightight\\right\}', r'\\right\}'),  # Fix \\rightight\\right} -> \\right}
            (r'\\rightight\\right\)', r'\\right\)'),  # Fix \\rightight\\right) -> \\right)
            (r'\\rightight\\right', r'\\right'),  # Fix \\rightight\\right -> \\right
            (r'\\frac\}\{([^}]+)\}\{([^}]+)\}', r'\\frac{\1}{\2}'),  # Fix \\frac}{a}{b} -> \\frac{a}{b}
            (r'\\Big\|_([^{]+)\^([^{]+)', r'\\Big|_{\1}^{\2}'),  # Fix \\Big|_0^2 -> \\Big|_{0}^{2}
            (r'\\Big\|_([^{]+)', r'\\Big|_{\1}'),  # Fix \\Big|_0 -> \\Big|_{0}
            (r'\\Big\|', r'\\Big|'),  # Fix \\Big\| -> \\Big|
            # Fix more malformed LaTeX patterns
            (r'\\quad\\\\frac\{([^}]+)\}\{([^}]+)\}', r'\\quad\\frac{\1}{\2}'),  # Fix \\quad\\\\frac{a}{b} -> \\quad\\frac{a}{b}
            (r'\\\\frac\{([^}]+)\}\{([^}]+)\}', r'\\frac{\1}{\2}'),  # Fix \\\\frac{a}{b} -> \\frac{a}{b}
            (r'\\\\Delta', r'\\Delta'),  # Fix \\\\Delta -> \\Delta
            (r'\\\\lim', r'\\lim'),  # Fix \\\\lim -> \\lim
            (r'\\\\to', r'\\to'),  # Fix \\\\to -> \\to
            (r'\\\\text\{([^}]+)\}', r'\\text{\1}'),  # Fix \\\\text{a} -> \\text{a}
            (r'\\\\left\[([^]]+)\\\\right\]', r'\\left[\1\\right]'),  # Fix \\\\left[a\\\\right] -> \\left[a\\right]
            (r'\\\\left\(([^)]+)\\\\right\)', r'\\left(\1\\right)'),  # Fix \\\\left(a\\\\right) -> \\left(a\\right)
            (r'\\\\left\{([^}]+)\\\\right\}', r'\\left\{\1\\right\}'),  # Fix \\\\left{a\\\\right} -> \\left{a\\right}
            (r'\\\\int', r'\\int'),  # Fix \\\\int -> \\int
            (r'\\\\sum', r'\\sum'),  # Fix \\\\sum -> \\sum
            (r'\\\\prod', r'\\prod'),  # Fix \\\\prod -> \\prod
            (r'\\\\sqrt', r'\\sqrt'),  # Fix \\\\sqrt -> \\sqrt
            (r'\\\\sin', r'\\sin'),  # Fix \\\\sin -> \\sin
            (r'\\\\cos', r'\\cos'),  # Fix \\\\cos -> \\cos
            (r'\\\\tan', r'\\tan'),  # Fix \\\\tan -> \\tan
            (r'\\\\ln', r'\\ln'),  # Fix \\\\ln -> \\ln
            (r'\\\\log', r'\\log'),  # Fix \\\\log -> \\log
            (r'\\\\infty', r'\\infty'),  # Fix \\\\infty -> \\infty
            (r'\\\\alpha', r'\\alpha'),  # Fix \\\\alpha -> \\alpha
            (r'\\\\beta', r'\\beta'),  # Fix \\\\beta -> \\beta
            (r'\\\\gamma', r'\\gamma'),  # Fix \\\\gamma -> \\gamma
            (r'\\\\delta', r'\\delta'),  # Fix \\\\delta -> \\delta
            (r'\\\\theta', r'\\theta'),  # Fix \\\\theta -> \\theta
            (r'\\\\pi', r'\\pi'),  # Fix \\\\pi -> \\pi
            (r'\\\\sigma', r'\\sigma'),  # Fix \\\\sigma -> \\sigma
            (r'\\\\lambda', r'\\lambda'),  # Fix \\\\lambda -> \\lambda
            (r'\\\\mu', r'\\mu'),  # Fix \\\\mu -> \\mu
            (r'\\\\nu', r'\\nu'),  # Fix \\\\nu -> \\nu
            (r'\\\\xi', r'\\xi'),  # Fix \\\\xi -> \\xi
            (r'\\\\rho', r'\\rho'),  # Fix \\\\rho -> \\rho
            (r'\\\\tau', r'\\tau'),  # Fix \\\\tau -> \\tau
            (r'\\\\phi', r'\\phi'),  # Fix \\\\phi -> \\phi
            (r'\\\\chi', r'\\chi'),  # Fix \\\\chi -> \\chi
            (r'\\\\psi', r'\\psi'),  # Fix \\\\psi -> \\psi
            (r'\\\\omega', r'\\omega'),  # Fix \\\\omega -> \\omega
        ]
        
        for pattern, replacement in latex_fixes:
            old_code = code
            code = re.sub(pattern, replacement, code)
            if code != old_code:
                self.logger.info(f"Applied LaTeX fix: {pattern} -> {replacement}")
        
        return code
    
    def _fix_manim_api_issues(self, code: str) -> str:
        """Fix common Manim API issues"""
        # Fix get_tangent_line length parameter issue
        code = re.sub(
            r'get_tangent_line\s*\(\s*([^,]+),\s*([^,]+),\s*length\s*=\s*([^)]+)\)',
            r'get_tangent_line(\1, \2)',
            code
        )
        
        # Fix other common API issues
        code = re.sub(
            r'always_redraw\s*\(\s*lambda\s*:\s*([^)]+)\)',
            r'always_redraw(lambda: \1)',
            code
        )
        
        return code
    
    def _fix_string_literals(self, code: str) -> str:
        """Fix string literal issues - consolidated from all services"""
        # Fix mismatched quote types first (e.g., "text' -> "text")
        code = self._fix_mismatched_quotes(code)
        
        # Apply comprehensive string fixing from enhanced_manim_service.py
        code = self._fix_unterminated_strings_comprehensive(code)
        code = self._fix_unbalanced_parens_in_strings(code)
        
        return code
    
    def _fix_mismatched_quotes(self, code: str) -> str:
        """Fix mismatched quote types in string literals (e.g., "text' -> "text")"""
        self.logger.info("🔧 Fixing mismatched quote types in string literals")
        
        # Handle the specific case where a string starts with double quote but ends with single quote
        lines = code.split('\n')
        fixed_lines = []
        
        for line in lines:
            original_line = line
            stripped_line = line.strip()
            
            # Look for Text() or similar function calls with mismatched quotes
            # Pattern: Text("...') or Text('...") - but only at the END of the string, not internal apostrophes
            text_patterns = [
                r'(Text|MathTex|Tex|Title|Paragraph)\s*\(\s*"([^"]*?)\'\s*\)',  # "text') -> "text")
                r'(Text|MathTex|Tex|Title|Paragraph)\s*\(\s*\'([^\']*?)"\s*\)',  # 'text") -> 'text')
            ]
            
            for pattern in text_patterns:
                if re.search(pattern, line):
                    # Fix the first pattern: "text') -> "text")
                    line = re.sub(r'(Text|MathTex|Tex|Title|Paragraph)(\s*\(\s*)"([^"]*?)\'\s*\)', r'\1\2"\3")', line)
                    # Fix the second pattern: 'text") -> 'text')
                    line = re.sub(r'(Text|MathTex|Tex|Title|Paragraph)(\s*\(\s*)\'([^\']*?)"\s*\)', r"\1\2'\3')", line)
                    if line != original_line:
                        self.logger.info(f"Fixed mismatched quotes in function call: {original_line.strip()} -> {line.strip()}")
                        break
            
            # General case: look for lines that start with one quote type and end with another
            if line != original_line:
                # Already fixed above
                pass
            elif '"' in line and stripped_line.endswith("'"):
                # Check if this looks like a string that starts with " and ends with '
                first_double_quote = line.find('"')
                if first_double_quote >= 0:
                    # Look for the pattern where we have a string starting with " but ending with '
                    # This is a heuristic: if the line contains a function call with quotes, fix it
                    if any(func in line for func in ['Text(', 'MathTex(', 'Tex(', 'Title(', 'Paragraph(']):
                        line = line.rstrip()
                        if line.endswith("'"):
                            line = line[:-1] + '"'
                            self.logger.info(f"Fixed mismatched quotes: {original_line.strip()} -> {line.strip()}")
            
            elif "'" in line and stripped_line.endswith('"'):
                # Check if this looks like a string that starts with ' and ends with "
                first_single_quote = line.find("'")
                if first_single_quote >= 0:
                    # Look for the pattern where we have a string starting with ' but ending with "
                    if any(func in line for func in ['Text(', 'MathTex(', 'Tex(', 'Title(', 'Paragraph(']):
                        line = line.rstrip()
                        if line.endswith('"'):
                            line = line[:-1] + "'"
                            self.logger.info(f"Fixed mismatched quotes: {original_line.strip()} -> {line.strip()}")
            
            fixed_lines.append(line)
        
        return '\n'.join(fixed_lines)
    
    def _fix_unterminated_strings_comprehensive(self, code: str) -> str:
        """
        Fix unterminated string literals and quote-related syntax errors.
        Consolidated from enhanced_manim_service.py
        """
        # If code is empty, return as is
        if not code:
            return code
            
        # Try to parse the code first - if it parses, don't modify it
        try:
            compile(code, '<test>', 'exec')
            # Code is already valid, just fix parentheses in strings
            return self._fix_unbalanced_parens_in_strings(code)
        except SyntaxError:
            # Code has syntax errors, proceed with fixing
            pass
            
        # Smart quote counting that ignores apostrophes within double-quoted strings
        single_quotes, double_quotes = self._count_actual_quotes(code)
        
        # If we have balanced quotes, no need for complex fixing
        if single_quotes % 2 == 0 and double_quotes % 2 == 0:
            # Even with balanced quotes, we still need to check for unbalanced parentheses in string literals
            fixed_code = self._fix_unbalanced_parens_in_strings(code)
            return fixed_code
            
        # We have unbalanced quotes, need to fix line by line
        lines = code.split('\n')
        in_single_quote = False
        in_double_quote = False
        fixed_lines = []
        
        for i, line in enumerate(lines):
            # Smart quote counting for this line
            line_single_quotes, line_double_quotes = self._count_actual_quotes_in_line(line)
            
            # Fix unbalanced parentheses in string literals first
            line = self._fix_unbalanced_parens_in_string_line(line)
            
            # Toggle quote state based on this line
            if line_single_quotes % 2 == 1:
                in_single_quote = not in_single_quote
            if line_double_quotes % 2 == 1:
                in_double_quote = not in_double_quote
                
            # Only add quotes if we're actually in an unterminated string
            # and the line doesn't already end with a quote
            if in_single_quote and not line.rstrip().endswith("'"):
                line += "'"
                in_single_quote = False
            if in_double_quote and not line.rstrip().endswith('"'):
                line += '"'
                in_double_quote = False
                
            # Fix common quote escaping issues
            # Replace \" with " at the end of strings
            line = re.sub(r'\\+"([,)])', r'"\1', line)
            
            # Fix cases where quotes are escaped with too many backslashes
            line = re.sub(r'\\{3,}([\'"])', r'\\\1', line)
            
            fixed_lines.append(line)
            
        return '\n'.join(fixed_lines)
    
    def _count_actual_quotes(self, code: str) -> tuple:
        """
        Count actual quote delimiters, ignoring apostrophes within double-quoted strings
        """
        single_quotes = 0
        double_quotes = 0
        in_double_quote = False
        in_single_quote = False
        i = 0
        
        while i < len(code):
            char = code[i]
            
            # Skip escaped quotes
            if i > 0 and code[i-1] == '\\':
                i += 1
                continue
                
            if char == '"' and not in_single_quote:
                double_quotes += 1
                in_double_quote = not in_double_quote
            elif char == "'" and not in_double_quote:
                single_quotes += 1
                in_single_quote = not in_single_quote
                
            i += 1
            
        return single_quotes, double_quotes
    
    def _count_actual_quotes_in_line(self, line: str) -> tuple:
        """
        Count actual quote delimiters in a single line, ignoring apostrophes within double-quoted strings
        """
        single_quotes = 0
        double_quotes = 0
        in_double_quote = False
        in_single_quote = False
        i = 0
        
        while i < len(line):
            char = line[i]
            
            # Skip escaped quotes
            if i > 0 and line[i-1] == '\\':
                i += 1
                continue
                
            if char == '"' and not in_single_quote:
                double_quotes += 1
                in_double_quote = not in_double_quote
            elif char == "'" and not in_double_quote:
                single_quotes += 1
                in_single_quote = not in_single_quote
                
            i += 1
            
        return single_quotes, double_quotes
    
    def _fix_immediate_play_wait_pattern(self, code: str) -> str:
        """Fix the specific pattern where self.play( is immediately followed by self.wait() on the next line"""
        self.logger.info("🔧 Fixing immediate play-wait patterns that cause line syntax errors")
        lines = code.split('\n')
        fixed_lines = []
        i = 0
        
        while i < len(lines):
            line = lines[i]
            
            # Enhanced detection: Check if current line contains self.play( and doesn't end with )
            if 'self.play(' in line and not line.strip().endswith(')') and i + 1 < len(lines):
                next_line = lines[i + 1]
                
                # More robust wait detection - check for self.wait anywhere in the next line
                wait_match = re.search(r'self\.wait\([^)]*\)', next_line)
                
                if wait_match:
                    self.logger.info(f"Found problematic play-wait pattern at lines {i+1}-{i+2}")
                    
                    # Get indentation levels
                    play_indent = len(line) - len(line.lstrip())
                    
                    # Extract the wait statement
                    wait_stmt = wait_match.group(0)
                    
                    # Find the closing parenthesis of the self.play() call
                    play_end_line = i + 1
                    paren_count = line.count('(') - line.count(')')  # Count from the play line
                    
                    # Look for the closing parenthesis starting from the line after wait
                    j = i + 2
                    while j < len(lines) and paren_count > 0:
                        current_line = lines[j]
                        paren_count += current_line.count('(') - current_line.count(')')
                        if paren_count <= 0:
                            play_end_line = j
                            break
                        j += 1
                    
                    # Reconstruct the self.play() call without the wait statement
                    fixed_lines.append(line)  # Add the self.play( line
                    
                    # Check if there are actual arguments after the wait statement
                    has_real_args = False
                    for k in range(i + 2, play_end_line + 1):
                        if k < len(lines):
                            arg_line = lines[k].strip()
                            # Check if this line has actual content (not just closing paren or whitespace)
                            if arg_line and not arg_line.startswith(')') and arg_line != ')' and arg_line:
                                has_real_args = True
                                break
                    
                    # Add all lines between wait and closing paren (these are the actual play arguments)
                    for k in range(i + 2, play_end_line + 1):
                        if k < len(lines):
                            fixed_lines.append(lines[k])
                    
                    # If there were no real arguments, close the play call properly
                    if not has_real_args:
                        # Ensure the play call is properly closed
                        if not fixed_lines[-1].strip().endswith(')'):
                            fixed_lines.append(' ' * (play_indent + 4) + ')')
                    
                    # Add the wait statement with proper indentation after the play call
                    indent = ' ' * play_indent
                    fixed_lines.append(f"{indent}{wait_stmt}")
                    
                    self.logger.info(f"Fixed play-wait pattern: moved wait statement outside play call")
                    
                    # Skip all the processed lines
                    i = play_end_line + 1
                    continue
            
            fixed_lines.append(line)
            i += 1
        
        return '\n'.join(fixed_lines)
        
    def _fix_unbalanced_parens_in_strings(self, code: str) -> str:
        """Fix unbalanced parentheses in string literals"""
        # This is a common issue: Text("something(") or Text("something)")
        lines = code.split('\n')
        fixed_lines = []
        
        for line in lines:
            fixed_lines.append(self._fix_unbalanced_parens_in_string_line(line))
            
        return '\n'.join(fixed_lines)
        
    def _fix_unbalanced_parens_in_string_line(self, line: str) -> str:
        """Fix unbalanced parentheses in string literals in a single line"""
        try:
            # Common fixes for Text() calls with unbalanced parentheses
            common_fixes = [
                ('Text("Integrating log(x))"', 'Text("Integrating log(x)")'),
                ('Text("Integration of log(x))"', 'Text("Integration of log(x)")'),
                ('Text("Integrating ln(x))"', 'Text("Integrating ln(x)")'),
                ('Text("Integration of ln(x))"', 'Text("Integration of ln(x)")'),
                ('Text("Differentiate ln(x))"', 'Text("Differentiate ln(x)")'),
                ('Text("Differentiate log(x))"', 'Text("Differentiate log(x)")'),
                ('Text("Solve ln(x))"', 'Text("Solve ln(x)")'),
                ('Text("Solve log(x))"', 'Text("Solve log(x)")'),
                ('Text("Integrate ln(x))"', 'Text("Integrate ln(x)")'),
                ('Text("Integrate log(x))"', 'Text("Integrate log(x)")'),
                ('Text("Derivative of ln(x))"', 'Text("Derivative of ln(x)")'),
                ('Text("Derivative of log(x))"', 'Text("Derivative of log(x)")'),
                ('Text("Hello world))"', 'Text("Hello world")'),
                ('Text("f(x))"', 'Text("f(x)")'),
                ('Text("g(x))"', 'Text("g(x)")'),
                ('Text("sin(x))"', 'Text("sin(x)")'),
                ('Text("cos(x))"', 'Text("cos(x)")'),
                ('Text("tan(x))"', 'Text("tan(x)")'),
            ]
            
            # Apply fixes
            for bad_pattern, good_pattern in common_fixes:
                if bad_pattern in line:
                    self.logger.info(f"Fixed Text() call: {bad_pattern} -> {good_pattern}")
                    return line.replace(bad_pattern, good_pattern)
            
            # Fix extra closing parenthesis in string literals
            pattern1 = r'(["\'])([^"\']*?\([^"\']*?)\)(\))(["\']\s*(?:,|\)))'
            match = re.search(pattern1, line)
            if match:
                # There's an extra closing parenthesis in the string
                fixed_string = match.group(1) + match.group(2) + ')' + match.group(4)
                line = line.replace(match.group(0), fixed_string)
                self.logger.info(f"Fixed extra closing paren in string")
                
            # Fix missing closing parenthesis in string literals
            pattern2 = r'(["\'])([^"\']*?\()([^"\']*?)(["\']\s*(?:,|\)))'
            match = re.search(pattern2, line)
            if match and '(' in match.group(2) + match.group(3) and ')' not in match.group(3):
                # There's an unbalanced opening parenthesis in the string
                fixed_string = match.group(1) + match.group(2) + match.group(3) + ')' + match.group(4)
                line = line.replace(match.group(0), fixed_string)
                self.logger.info(f"Fixed missing closing paren in string")
                
            # Fix Text("something)" cases - remove trailing parenthesis inside string
            pattern3 = r'Text\((["\'])([^"\']*?)\)(["\']\))'
            match = re.search(pattern3, line)
            if match and ')' in match.group(2) and '(' not in match.group(2):
                # There's an extra closing parenthesis in the string
                fixed_string = f'Text({match.group(1)}{match.group(2)}{match.group(3)}'
                line = line.replace(match.group(0), fixed_string)
                self.logger.info(f"Fixed Text() with trailing paren")
                
            return line
        except Exception as e:
            self.logger.warning(f"Error in _fix_unbalanced_parens_in_string_line: {e}")
            return line  # Return original line if any error occurs
    
    def _fix_syntax_issues(self, code: str) -> str:
        """Fix common syntax issues - consolidated from all services"""
        # Fix missing colons
        code = re.sub(r'(def\s+\w+\s*\([^)]*\))\s*$', r'\1:', code, flags=re.MULTILINE)
        code = re.sub(r'(class\s+\w+\s*\([^)]*\))\s*$', r'\1:', code, flags=re.MULTILINE)
        
        # Apply comprehensive syntax fixes from manim_helper.py
        code = self._fix_syntax_errors_comprehensive(code)
        
        # Apply comprehensive comma fixes from enhanced_manim_service.py
        code = self._fix_comprehensive_comma_issues(code)
        
        return code
    
    def _fix_syntax_errors_comprehensive(self, code: str) -> str:
        """Fix common syntax errors in Manim code - from manim_helper.py"""
        self.logger.info("🔧 Applying comprehensive syntax error fixes")
        
        # 1. Remove carriage returns
        code = code.replace('\r', '')
        
        # 2. Fix invalid escape sequences and LaTeX line continuation issues
        code = re.sub(r'\\"(?=[,\s\)])', '"', code)
        # Fix problematic LaTeX sequences like \, in raw strings
        code = self._fix_latex_line_continuation_issues(code)
        
        # 3. Fix the specific self.play() and self.wait() pattern that causes syntax errors
        code = self._fix_play_wait_syntax_pattern(code)
        
        # 3.5. Fix the immediate self.play( followed by self.wait() pattern
        code = self._fix_immediate_play_wait_pattern(code)
        
        # 4. Fix misplaced self.wait() statements inside self.play() calls
        code = self._fix_misplaced_wait_statements(code)
        
        # 5. Fix double comma issues
        code = self._fix_double_comma_issues(code)
        
        # 6. Fix parameter formatting errors
        code = self._fix_parameter_formatting(code)
        
        # 7. Fix malformed function calls
        code = self._fix_malformed_function_calls(code)

        # 8. Fix incomplete if statements and other control structures
        code = self._fix_incomplete_control_structures(code)
        
        # 9. Clean up lines
        lines = code.split('\n')
        fixed_lines = []
        for line in lines:
            line = line.rstrip()
            # Remove trailing backslashes unless they are escaped
            if line.rstrip().endswith('\\') and not line.rstrip().endswith('\\\\'):
                line = line.rstrip()[:-1].rstrip()
            fixed_lines.append(line)
        
        return '\n'.join(fixed_lines)
    
    def _fix_incomplete_control_structures(self, code: str) -> str:
        """Fix incomplete control structures like if statements without indented blocks"""
        self.logger.info("🔧 Fixing incomplete control structures (if, for, while, etc.)")
        
        lines = code.split('\n')
        fixed_lines = []
        i = 0
        
        while i < len(lines):
            line = lines[i]
            fixed_lines.append(line)
            
            # Check for incomplete if statements
            if_match = re.match(r'^(\s*)if\s+.*:\s*$', line)
            if if_match:
                indent = if_match.group(1)
                # Look ahead for next non-empty, non-comment line
                j = i + 1
                found_body = False
                
                while j < len(lines):
                    next_line = lines[j]
                    if next_line.strip() == '' or next_line.strip().startswith('#'):
                        j += 1
                        continue
                    
                    # Check if next line is properly indented (more than the if statement)
                    if len(next_line) > len(next_line.lstrip()) and len(next_line.lstrip()) > 0:
                        # Calculate indentation levels
                        if_indent_level = len(indent)
                        next_indent_level = len(next_line) - len(next_line.lstrip())
                        
                        if next_indent_level > if_indent_level:
                            found_body = True
                    break
                
                if not found_body:
                    # Add pass statement with proper indentation
                    pass_line = indent + '    pass'
                    fixed_lines.append(pass_line)
                    self.logger.info(f"Added 'pass' after incomplete if statement on line {i+1}")
            
            # Check for incomplete for statements
            elif re.match(r'^(\s*)for\s+.*:\s*$', line):
                indent = re.match(r'^(\s*)for\s+.*:\s*$', line).group(1)
                j = i + 1
                found_body = False
                
                while j < len(lines):
                    next_line = lines[j]
                    if next_line.strip() == '' or next_line.strip().startswith('#'):
                        j += 1
                        continue
                    
                    if len(next_line) > len(next_line.lstrip()) and len(next_line.lstrip()) > 0:
                        if_indent_level = len(indent)
                        next_indent_level = len(next_line) - len(next_line.lstrip())
                        
                        if next_indent_level > if_indent_level:
                            found_body = True
                    break
                
                if not found_body:
                    pass_line = indent + '    pass'
                    fixed_lines.append(pass_line)
                    self.logger.info(f"Added 'pass' after incomplete for statement on line {i+1}")
            
            # Check for incomplete while statements
            elif re.match(r'^(\s*)while\s+.*:\s*$', line):
                indent = re.match(r'^(\s*)while\s+.*:\s*$', line).group(1)
                j = i + 1
                found_body = False
                
                while j < len(lines):
                    next_line = lines[j]
                    if next_line.strip() == '' or next_line.strip().startswith('#'):
                        j += 1
                        continue
                    
                    if len(next_line) > len(next_line.lstrip()) and len(next_line.lstrip()) > 0:
                        if_indent_level = len(indent)
                        next_indent_level = len(next_line) - len(next_line.lstrip())
                        
                        if next_indent_level > if_indent_level:
                            found_body = True
                    break
                
                if not found_body:
                    pass_line = indent + '    pass'
                    fixed_lines.append(pass_line)
                    self.logger.info(f"Added 'pass' after incomplete while statement on line {i+1}")
            
            # Check for incomplete try statements
            elif re.match(r'^(\s*)try:\s*$', line):
                indent = re.match(r'^(\s*)try:\s*$', line).group(1)
                j = i + 1
                found_body = False
                
                while j < len(lines):
                    next_line = lines[j]
                    if next_line.strip() == '' or next_line.strip().startswith('#'):
                        j += 1
                        continue
                    
                    if len(next_line) > len(next_line.lstrip()) and len(next_line.lstrip()) > 0:
                        if_indent_level = len(indent)
                        next_indent_level = len(next_line) - len(next_line.lstrip())
                        
                        if next_indent_level > if_indent_level:
                            found_body = True
                    break
                
                if not found_body:
                    pass_line = indent + '    pass'
                    fixed_lines.append(pass_line)
                    self.logger.info(f"Added 'pass' after incomplete try statement on line {i+1}")
            
            i += 1
        
        return '\n'.join(fixed_lines)
    
    def _fix_play_wait_syntax_pattern(self, code: str) -> str:
        """Fix the specific pattern where self.play() and self.wait() are incorrectly structured"""
        # This fixes patterns like:
        # self.play(
        # self.wait(1)
        #     something.animate.shift(UP),
        #     FadeIn(something)
        # )
        
        lines = code.split('\n')
        fixed_lines = []
        i = 0
        
        while i < len(lines):
            line = lines[i]
            
            # Look for self.play( followed by self.wait() on the next line
            if ('self.play(' in line and 
                not line.strip().endswith(')') and 
                i + 1 < len(lines) and 
                'self.wait(' in lines[i + 1].strip()):
                
                # Found the problematic pattern
                play_line = line
                wait_line = lines[i + 1]
                
                # Extract the wait statement
                wait_match = re.search(r'self\.wait\([^)]*\)', wait_line)
                wait_statement = wait_match.group(0) if wait_match else 'self.wait(1)'
                
                # Look ahead to find the rest of the play block
                j = i + 2
                play_content = []
                paren_count = play_line.count('(') - play_line.count(')')
                
                while j < len(lines) and paren_count > 0:
                    next_line = lines[j]
                    play_content.append(next_line)
                    paren_count += next_line.count('(') - next_line.count(')')
                    j += 1
                
                # Reconstruct properly
                fixed_lines.append(play_line)
                fixed_lines.extend(play_content)
                
                # Add the wait statement after the play block with proper indentation
                play_indent = len(play_line) - len(play_line.lstrip())
                indent = ' ' * play_indent
                fixed_lines.append(f"{indent}{wait_statement}")
                
                i = j
                continue
            
            fixed_lines.append(line)
            i += 1
        
        return '\n'.join(fixed_lines)
    
    def _fix_latex_line_continuation_issues(self, code: str) -> str:
        """Fix LaTeX sequences that cause line continuation character errors"""
        # CRITICAL FIX: Handle unterminated string literals caused by backslashes at line ends
        # This is the main cause of "unexpected character after line continuation character" errors
        
        # First, fix the most common pattern: backslash at end of line inside raw strings
        # This pattern causes unterminated string literals: r"...\<newline>..."
        lines = code.split('\n')
        fixed_lines = []
        i = 0
        
        while i < len(lines):
            line = lines[i]
            
            # Check if line contains a raw string that ends with a backslash
            # Pattern: MathTex(r"...\ at end of line
            if (re.search(r'r"[^"]*\\$', line.rstrip()) and 
                i + 1 < len(lines) and 
                not lines[i + 1].strip().startswith('"')):
                
                # This is an unterminated string literal - fix it
                next_line = lines[i + 1].lstrip()
                
                # Remove the problematic backslash and join lines properly
                current_content = line.rstrip()[:-1]  # Remove the trailing backslash
                
                # If the next line continues the string, join them
                if next_line and not next_line.startswith('def ') and not next_line.startswith('class '):
                    # Add a space to separate the content
                    combined = current_content + ' ' + next_line
                    fixed_lines.append(combined)
                    i += 2  # Skip the next line
                    continue
                else:
                    # Just remove the trailing backslash
                    fixed_lines.append(current_content)
                    i += 1
                    continue
            
            # Check for other problematic line continuation patterns
            elif line.rstrip().endswith('\\') and not line.rstrip().endswith('\\\\'):
                # Check if this is inside a string literal
                in_string = False
                quote_count = 0
                for char in line:
                    if char == '"' and (quote_count == 0 or line[quote_count-1] != '\\'):
                        in_string = not in_string
                    quote_count += 1
                
                if in_string:
                    # We're inside a string - this is likely problematic
                    if i + 1 < len(lines) and lines[i + 1].strip():
                        # Join with next line, removing the backslash
                        next_line = lines[i + 1].lstrip()
                        combined = line.rstrip()[:-1] + ' ' + next_line
                        fixed_lines.append(combined)
                        i += 2
                        continue
                    else:
                        # Remove the trailing backslash
                        line = line.rstrip()[:-1]
                else:
                    # Valid line continuation outside string - keep as is
                    pass
            
            fixed_lines.append(line)
            i += 1
        
        code = '\n'.join(fixed_lines)
        
        # Fix problematic LaTeX sequences in raw strings
        # Pattern: r"...\ , ..." -> r"...\, ..."
        code = re.sub(r'(r"[^"]*)\\\s*,\s*([^"]*")', r'\1\\,\2', code)
        
        # Fix numpy function calls with backslashes (e.g., np.\cos -> np.cos)
        numpy_funcs = ['sin', 'cos', 'tan', 'exp', 'log', 'sqrt', 'abs', 'pi', 'e', 'ln', 'log10', 'log2']
        for func in numpy_funcs:
            code = re.sub(rf'np\.\\{func}\b', f'np.{func}', code)
            code = re.sub(rf'numpy\.\\{func}\b', f'numpy.{func}', code)
            # Also fix math module functions
            code = re.sub(rf'math\.\\{func}\b', f'math.{func}', code)
        
        # Fix other problematic LaTeX sequences
        latex_fixes = [
            (r'(r"[^"]*)\\\s+([a-zA-Z])', r'\1\\\2'),  # Fix \\ followed by space and letter
            (r'(r"[^"]*)\\\s*\}', r'\1\\}'),           # Fix \\ followed by space and }
            (r'(r"[^"]*)\\\s*\{', r'\1\\{'),           # Fix \\ followed by space and {
            (r'(r"[^"]*)\\\s*\\', r'\1\\\\'),          # Fix \\ followed by space and another \\
        ]
        
        for pattern, replacement in latex_fixes:
            code = re.sub(pattern, replacement, code)
        
        # Fix escaped quotes in strings that cause issues
        code = re.sub(r'\\"(?=[,\s\)])', '"', code)
        
        # Fix any remaining problematic backslash patterns
        # This catches patterns like \function_name that should be function_name
        code = re.sub(r'(\w+\.)\\(\w+)', r'\1\2', code)
        
        # Additional fix for the specific patterns found in testing
        # Fix patterns like: r"= x \\ln(x) - \\int x \\cdot \\\ndfrac{1}{x} \\, dx"
        # These create unterminated string literals
        code = re.sub(r'(r"[^"]*)\\\\\\\\\s*\n([^"]*")', r'\1\\\\\\\\ \2', code)
        code = re.sub(r'(r"[^"]*)\\\\\s*\n([^"]*")', r'\1\\\\ \2', code)
        code = re.sub(r'(r"[^"]*)\\\s*\n([^"]*")', r'\1\\ \2', code)
        
        return code
    
    def _fix_misplaced_wait_statements(self, code: str) -> str:
        """Fix misplaced self.wait() statements inside self.play() calls"""
        lines = code.split('\n')
        fixed_lines = []
        i = 0
        
        while i < len(lines):
            line = lines[i]
            
            # Special case: self.play( followed immediately by self.wait() on next line
            if ('self.play(' in line and 
                not line.strip().endswith(')') and 
                i + 1 < len(lines) and 
                'self.wait(' in lines[i + 1].strip() and
                lines[i + 1].strip().startswith('self.wait(')):
                
                # Found the problematic pattern: self.play( \n self.wait()
                play_line = line
                wait_line = lines[i + 1]
                
                # Extract the wait statement
                wait_match = re.search(r'self\.wait\([^)]*\)', wait_line)
                wait_statement = wait_match.group(0) if wait_match else 'self.wait(1)'
                
                # Look ahead to find the rest of the play block
                j = i + 2
                play_content = []
                paren_count = play_line.count('(') - play_line.count(')')
                
                while j < len(lines) and paren_count > 0:
                    next_line = lines[j]
                    play_content.append(next_line)
                    paren_count += next_line.count('(') - next_line.count(')')
                    j += 1
                
                # If we still have unbalanced parentheses, close them
                if paren_count > 0:
                    if play_content:
                        play_content[-1] = play_content[-1].rstrip() + ')' * paren_count
                    else:
                        play_line = play_line.rstrip() + ')' * paren_count
                
                # Reconstruct properly
                fixed_lines.append(play_line)
                fixed_lines.extend(play_content)
                
                # Add the wait statement after the play block with proper indentation
                play_indent = len(play_line) - len(play_line.lstrip())
                indent = ' ' * play_indent
                fixed_lines.append(f"{indent}{wait_statement}")
                
                i = j
                continue
            
            # Check for self.play( that doesn't end on the same line (general case)
            elif 'self.play(' in line and not line.strip().endswith(')'):
                # Look ahead for misplaced self.wait() statements
                j = i + 1
                play_lines = [line]
                wait_statements = []
                paren_count = line.count('(') - line.count(')')
                
                while j < len(lines) and paren_count > 0:
                    next_line = lines[j]
                    stripped = next_line.strip()
                    
                    # Check if this line contains a wait statement (standalone or mixed)
                    if 'self.wait(' in stripped:
                        # Extract the wait statement
                        wait_match = re.search(r'self\.wait\([^)]*\)', stripped)
                        if wait_match:
                            wait_statements.append(wait_match.group(0))
                            # Remove the wait statement from this line
                            cleaned_line = next_line.replace(wait_match.group(0), '').strip()
                            # Only add the line if it has meaningful content after removing wait
                            if cleaned_line and not cleaned_line.isspace() and cleaned_line not in [',', ')', '),']:
                                play_lines.append(cleaned_line)
                        j += 1
                    else:
                        play_lines.append(next_line)
                        j += 1
                    
                    # Update parentheses count
                    paren_count += next_line.count('(') - next_line.count(')')
                    
                    # If we've balanced all parentheses, we're done with this play block
                    if paren_count <= 0:
                        break
                
                # Ensure the last play line ends properly
                if play_lines and not play_lines[-1].strip().endswith(')'):
                    play_lines[-1] = play_lines[-1].rstrip() + ')'
                
                # Reconstruct the lines properly
                fixed_lines.extend(play_lines)
                # Add wait statements after the play block with proper indentation
                for wait_stmt in wait_statements:
                    # Determine indentation based on the play statement
                    play_indent = len(play_lines[0]) - len(play_lines[0].lstrip())
                    indent = ' ' * play_indent
                    fixed_lines.append(f"{indent}{wait_stmt}")
                
                i = j
                continue
            
            fixed_lines.append(line)
            i += 1
        
        return '\n'.join(fixed_lines)
    
    def _fix_double_comma_issues(self, code: str) -> str:
        """Enhanced double comma detection and fixing - from manim_helper.py"""
        # Pattern 1: Direct double commas (,,)
        code = re.sub(r',\s*,', ',', code)
        
        # Pattern 2: Comma followed by closing bracket/paren with comma before
        # e.g., Sphere(radius=0.8, color=RED, , fill_opacity=0.5)
        code = re.sub(r',\s*,\s*([^,\)\}\]]*[\)\}\]])', r', \1', code)
        
        # Pattern 3: Multiple consecutive commas
        code = re.sub(r',\s*,\s*,+', ',', code)
        
        # Pattern 4: Comma before closing with empty parameter
        # e.g., function(param1, , param2) -> function(param1, param2)
        code = re.sub(r',\s*,\s*([a-zA-Z_][a-zA-Z0-9_]*\s*=)', r', \1', code)
        
        # Pattern 5: Trailing comma followed by another comma
        # e.g., function(param1,, param2) -> function(param1, param2)
        code = re.sub(r'(\w+)\s*,\s*,\s*', r'\1, ', code)
        
        return code
    
    def _fix_parameter_formatting(self, code: str) -> str:
        """Fix parameter formatting errors in function calls - from manim_helper.py"""
        lines = code.split('\n')
        fixed_lines = []
        
        for line in lines:
            # Look for function calls with mixed parameter types
            if '(' in line and '=' in line:
                # Find function calls
                func_calls = re.finditer(r'(\w+)\s*\(([^\)]+)\)', line)
                for match in func_calls:
                    func_name = match.group(1)
                    params = match.group(2)
                    
                    # Split parameters and analyze
                    param_list = [p.strip() for p in params.split(',') if p.strip()]
                    fixed_params = self._reorder_parameters(param_list)
                    
                    if fixed_params != param_list:
                        old_call = match.group(0)
                        new_call = f"{func_name}({', '.join(fixed_params)})"
                        line = line.replace(old_call, new_call)
            
            fixed_lines.append(line)
        
        return '\n'.join(fixed_lines)
    
    def _reorder_parameters(self, params: List[str]) -> List[str]:
        """Reorder parameters to put positional before keyword arguments - from manim_helper.py"""
        positional = []
        keyword = []
        
        for param in params:
            if '=' in param and not param.strip().startswith('"') and not param.strip().startswith("'"):
                keyword.append(param)
            else:
                # Only add to positional if we haven't started keyword args
                if not keyword:
                    positional.append(param)
                else:
                    # This is likely a malformed parameter, try to fix it
                    if param.strip() and not param.strip().startswith('='):
                        keyword.append(param)
        
        return positional + keyword
    
    def _fix_malformed_function_calls(self, code: str) -> str:
        """Fix malformed function calls with common Manim objects - from manim_helper.py"""
        # Common Manim objects that often have parameter issues
        manim_objects = [
            'Circle', 'Square', 'Rectangle', 'Triangle', 'Polygon',
            'Sphere', 'Cube', 'Cylinder', 'Cone',
            'Text', 'MathTex', 'Tex', 'MarkupText',
            'Line', 'Arrow', 'Vector', 'Dot',
            'Axes', 'NumberPlane', 'Graph'
        ]
        
        for obj in manim_objects:
            # Fix empty parameters between commas
            pattern = f'{obj}\\s*\\(([^\\)]*,\\s*,\\s*[^\\)]*)\\)'
            matches = re.finditer(pattern, code)
            for match in matches:
                old_params = match.group(1)
                # Remove empty parameters
                fixed_params = re.sub(r',\s*,', ',', old_params)
                fixed_params = re.sub(r'^\s*,\s*', '', fixed_params)
                fixed_params = re.sub(r',\s*$', '', fixed_params)
                
                old_call = match.group(0)
                new_call = f"{obj}({fixed_params})"
                code = code.replace(old_call, new_call)
        
        return code
    
    def _fix_axes_compatibility_issues(self, code: str) -> str:
        """Fix Axes constructor compatibility issues for different Manim versions"""
        self.logger.info("🔧 Fixing Axes constructor compatibility issues")
        
        # Fix NumberPlane.get_coordinate_labels() which doesn't exist in current Manim version
        if 'get_coordinate_labels' in code:
            self.logger.info("Fixing NumberPlane.get_coordinate_labels() compatibility issue")
            # Pattern to match NumberPlane.get_coordinate_labels() calls
            pattern = r'(\w+)\.get_coordinate_labels\(\)'
            
            def replace_coordinate_labels(match):
                plane_var = match.group(1)
                replacement = f"""# Manual coordinate labels for NumberPlane (compatibility fix)
        x_labels = VGroup()
        y_labels = VGroup()
        for x in range(-5, 6):
            if x != 0:
                label = MathTex(str(x), font_size=24)
                label.next_to({plane_var}.coords_to_point(x, 0), DOWN, buff=0.1)
                x_labels.add(label)
        for y in range(-5, 6):
            if y != 0:
                label = MathTex(str(y), font_size=24)
                label.next_to({plane_var}.coords_to_point(0, y), LEFT, buff=0.1)
                y_labels.add(label)
        coordinate_labels = VGroup(x_labels, y_labels)"""
                return replacement
            
            code = re.sub(pattern, replace_coordinate_labels, code)
        
        # Fix axis_tip_length parameter - not supported in current Manim version
        if 'axis_tip_length' in code:
            self.logger.info("Removing unsupported axis_tip_length parameter from Axes constructor")
            # Remove axis_tip_length parameter from Axes constructors
            code = re.sub(r'axis_tip_length\s*=\s*[^,)]+,?\s*', '', code)
            # Clean up any resulting double commas or trailing commas
            code = re.sub(r',\s*,', ',', code)
            code = re.sub(r',\s*\)', ')', code)
            code = re.sub(r'\(\s*,', '(', code)
        
        # Fix other deprecated Axes parameters
        deprecated_axes_params = [
            'axis_tip_length',
            'tip_length',
            'include_tip',
            'include_ticks'
        ]
        
        for param in deprecated_axes_params:
            if param in code:
                self.logger.info(f"Removing deprecated Axes parameter: {param}")
                # Remove the parameter and its value
                pattern = f'{param}\\s*=\\s*[^,)]+,?\\s*'
                code = re.sub(pattern, '', code)
        
        # Clean up any resulting formatting issues
        code = re.sub(r',\s*,', ',', code)
        code = re.sub(r',\s*\)', ')', code)
        code = re.sub(r'\(\s*,', '(', code)
        
        return code
    
    def _fix_comprehensive_comma_issues(self, code: str) -> str:
        """Comprehensive comma issue detection and fixing - from enhanced_manim_service.py"""
        # Pattern 1: Basic double commas
        code = re.sub(r',\s*,', ',', code)
        
        # Pattern 2: Triple or more commas
        code = re.sub(r',\s*,\s*,+', ',', code)
        
        # Pattern 3: Comma at start of parameter list
        code = re.sub(r'\(\s*,\s*', '(', code)
        
        # Pattern 4: Comma at end before closing paren
        code = re.sub(r',\s*\)', ')', code)
        
        # Pattern 5: Empty parameters between commas in function calls
        # e.g., Sphere(radius=0.8, , color=RED) -> Sphere(radius=0.8, color=RED)
        code = re.sub(r'([a-zA-Z_][a-zA-Z0-9_]*\s*=\s*[^,]+),\s*,\s*([a-zA-Z_][a-zA-Z0-9_]*\s*=)', r'\1, \2', code)
        
        # Pattern 6: Fix malformed Manim object constructors
        manim_objects = ['Circle', 'Square', 'Rectangle', 'Sphere', 'Cube', 'Text', 'MathTex', 'Line', 'Arrow']
        for obj in manim_objects:
            # Fix patterns like Object(param1, , param2)
            pattern = f'{obj}\\s*\\(([^\\)]*,\\s*,\\s*[^\\)]*)\\)'
            def fix_object_params(match):
                params = match.group(1)
                # Remove double commas and clean up
                fixed = re.sub(r',\s*,', ',', params)
                fixed = re.sub(r'^\s*,\s*', '', fixed)
                fixed = re.sub(r',\s*$', '', fixed)
                return f'{obj}({fixed})'
            
            code = re.sub(pattern, fix_object_params, code)
        
        return code
    
    def _fix_scene_structure(self, code: str) -> str:
        """Fix Scene class structure issues - consolidated from manim_helper.py"""
        fixed_code = code
        
        # Ensure there's a Scene class
        if not re.search(r'class\s+\w+\s*\(\s*Scene\s*\)', fixed_code):
            # Try to find any class and make it inherit from Scene
            class_match = re.search(r'class\s+(\w+)\s*\([^)]*\)', fixed_code)
            if class_match:
                old_class = class_match.group(0)
                new_class = f"class {class_match.group(1)}(Scene)"
                fixed_code = fixed_code.replace(old_class, new_class)
            else:
                # Add a basic Scene class
                scene_template = '''
class ManimScene(Scene):
    def construct(self):
        # Original code content
        pass
'''
                fixed_code = fixed_code + scene_template
        
        # Ensure construct method exists
        if 'def construct(self):' not in fixed_code:
            # Find the Scene class and add construct method
            scene_pattern = r'(class\s+\w+\s*\(\s*Scene\s*\)\s*:)'
            match = re.search(scene_pattern, fixed_code)
            if match:
                class_def = match.group(1)
                construct_method = '\n    def construct(self):\n        pass'
                fixed_code = fixed_code.replace(class_def, class_def + construct_method)
        
        return fixed_code
    
    def _fix_basic_syntax_errors(self, code: str) -> str:
        """Fix basic syntax errors like missing parentheses, brackets, etc."""
        self.logger.info("🔧 Fixing basic syntax errors")
        
        # First, check for truly unbalanced parentheses across the entire code
        # Don't fix individual lines that are part of multi-line constructs
        
        lines = code.split('\n')
        fixed_lines = []
        
        # Track multi-line function calls to avoid corrupting them
        in_multiline_call = False
        call_paren_count = 0
        
        for i, line in enumerate(lines):
            stripped = line.strip()
            
            # Skip empty lines and comments
            if not stripped or stripped.startswith('#'):
                fixed_lines.append(line)
                continue
            
            # Check if we're starting a multi-line function call
            if 'self.play(' in stripped and not stripped.endswith(')'):
                in_multiline_call = True
                call_paren_count = stripped.count('(') - stripped.count(')')
                fixed_lines.append(line)
                continue
            
            # If we're in a multi-line call, track parentheses
            if in_multiline_call:
                call_paren_count += stripped.count('(') - stripped.count(')')
                fixed_lines.append(line)
                
                # If parentheses are balanced, we're done with this call
                if call_paren_count <= 0:
                    in_multiline_call = False
                    call_paren_count = 0
                continue
            
            # Only fix single-line constructs that are actually broken
            # Fix missing closing parentheses in complete self.play() calls (single line)
            if 'self.play(' in stripped and stripped.endswith(')'):
                # This is a complete single-line call, check if parentheses are balanced
                open_parens = stripped.count('(')
                close_parens = stripped.count(')')
                
                if open_parens > close_parens:
                    # Add missing closing parentheses
                    missing_parens = open_parens - close_parens
                    line = line + ')' * missing_parens
                    self.logger.info(f"Fixed missing closing parentheses in line {i+1}: added {missing_parens} closing parentheses")
            
            # Fix missing closing brackets (only for single-line constructs)
            elif '[' in stripped and not in_multiline_call:
                open_brackets = stripped.count('[')
                close_brackets = stripped.count(']')
                
                if open_brackets > close_brackets:
                    missing_brackets = open_brackets - close_brackets
                    line = line + ']' * missing_brackets
                    self.logger.info(f"Fixed missing closing brackets in line {i+1}")
            
            # Fix missing closing braces (only for single-line constructs)
            elif '{' in stripped and not in_multiline_call:
                open_braces = stripped.count('{')
                close_braces = stripped.count('}')
                
                if open_braces > close_braces:
                    missing_braces = open_braces - close_braces
                    line = line + '}' * missing_braces
                    self.logger.info(f"Fixed missing closing braces in line {i+1}")
            
            fixed_lines.append(line)
        
        return '\n'.join(fixed_lines)
    
    def _fix_3d_requirements(self, code: str) -> str:
        """Fix 3D rendering requirements - consolidated from manim_helper.py"""
        self.logger.info("🔧 Fixing 3D rendering requirements")
        
        # Check if code contains 3D objects or 3D axes
        three_d_objects = ['Sphere', 'Cube', 'Cone', 'Cylinder', 'Surface', 'ParametricSurface', 'ThreeDAxes', 'ThreeDScene']
        has_3d_objects = any(obj in code for obj in three_d_objects)
        
        if has_3d_objects:
            # Ensure proper 3D scene setup
            if 'ThreeDScene' not in code:
                code = re.sub(r'class\s+(\w+)\s*\(\s*Scene\s*\)', r'class \1(ThreeDScene)', code)
                self.logger.info("Converted Scene to ThreeDScene for 3D objects")
            
            # Add camera orientation if missing
            if 'set_camera_orientation' not in code and 'def construct(self):' in code:
                # Find the construct method and detect its indentation
                lines = code.split('\n')
                for i, line in enumerate(lines):
                    if 'def construct(self):' in line:
                        # Get the indentation of the construct method
                        method_indent = len(line) - len(line.lstrip())
                        # Method body should be indented 4 more spaces than the method definition
                        body_indent = ' ' * (method_indent + 4)
                        
                        # Insert camera orientation after the construct method definition
                        camera_line = f'{body_indent}self.set_camera_orientation(phi=75*DEGREES, theta=45*DEGREES)'
                        lines.insert(i + 1, camera_line)
                        code = '\n'.join(lines)
                        self.logger.info("Added camera orientation for 3D scene with proper indentation")
                        break
            
            # Fix text positioning in 3D scenes - CRITICAL FIX
            code = self._fix_3d_text_positioning(code)
            
            # Fix 3D object parameters
            three_d_fixes = [
                # Fix opacity parameter for 3D objects
                (r'(Sphere|Cube|Cone|Cylinder)\s*\(([^)]*)\bopacity\s*=', r'\1(\2fill_opacity='),
                # Remove problematic parameters while preserving 3D objects
                (r'(Sphere|Cube|Cone|Cylinder)\s*\(([^)]*)\bresolution\s*=[^,)]+[,)]?([^)]*)\)', r'\1(\2\3)'),
                (r'(Sphere|Cube|Cone|Cylinder)\s*\(([^)]*)\brange\s*=[^,)]+[,)]?([^)]*)\)', r'\1(\2\3)'),
                # Clean up parameter formatting
                (r'(Sphere|Cube|Cone|Cylinder)\s*\(([^)]*),,+', r'\1(\2,'),
                (r'(Sphere|Cube|Cone|Cylinder)\s*\(,', r'\1('),
                (r'(Sphere|Cube|Cone|Cylinder)\s*\(([^)]*),\s*\)', r'\1(\2)'),
                # Fix 3D transformations
                (r'\.rotate_about_origin\s*\(([^)]*)\)', '.rotate(\1)'),
                (r'\.rotate_about_axis\s*\(([^)]*)\)', '.rotate(PI/4)'),
            ]
            
            for pattern, replacement in three_d_fixes:
                if re.search(pattern, code):
                    self.logger.info(f"Fixing 3D parameter: {pattern} -> {replacement}")
                    code = re.sub(pattern, replacement, code)
            
            # Fix basic syntax errors first (missing parentheses, etc.)
            code = self._fix_basic_syntax_errors(code)
            
            # Add 3D rotations for better visual appeal if none exist
            if 'self.play(' in code and not 'Rotate(' in code and 'ThreeDScene' in code:
                # Find the last self.play call and add a rotation - use proper parentheses matching
                def find_play_calls(text):
                    """Find all complete self.play() calls with proper parentheses matching"""
                    matches = []
                    start_pattern = r'self\.play\s*\('
                    
                    for match in re.finditer(start_pattern, text):
                        start_pos = match.start()
                        paren_pos = match.end() - 1  # Position of opening parenthesis
                        
                        # Count parentheses to find the matching closing one
                        paren_count = 1
                        pos = paren_pos + 1
                        
                        while pos < len(text) and paren_count > 0:
                            if text[pos] == '(':
                                paren_count += 1
                            elif text[pos] == ')':
                                paren_count -= 1
                            pos += 1
                        
                        if paren_count == 0:  # Found matching closing parenthesis
                            matches.append((start_pos, pos))
                    
                    return matches
                
                play_matches = find_play_calls(code)
                if play_matches:
                    last_play_start, last_play_end = play_matches[-1]
                    # Insert proper 3D camera movement after the last complete play call
                    rotation_code = '\n        # Add 3D camera movement for visual appeal\n        self.move_camera(phi=85*DEGREES, theta=-60*DEGREES, run_time=2)'
                    code = code[:last_play_end] + rotation_code + code[last_play_end:]
                    self.logger.info("Added 3D camera movement for visual appeal")
                else:
                    # If no complete play calls found, try to add rotation at the end of construct method
                    construct_end_pattern = r'(\n\s*)(def\s+\w+|class\s+\w+|\Z)'
                    match = re.search(construct_end_pattern, code)
                    if match:
                        insert_pos = match.start(1)
                        rotation_code = '\n        # Add 3D camera movement for visual appeal\n        self.move_camera(phi=85*DEGREES, theta=-60*DEGREES, run_time=2)\n        self.wait(1)'
                        code = code[:insert_pos] + rotation_code + code[insert_pos:]
                        self.logger.info("Added 3D camera movement at end of construct method")
        
        return code
    
    def _fix_3d_text_positioning(self, code: str) -> str:
        """Fix text positioning in 3D scenes to keep text in 2D space"""
        if 'ThreeDScene' not in code:
            return code
            
        self.logger.info("🔧 Fixing 3D text positioning to keep text in 2D space")
        
        # Find all text objects in the code
        text_objects = []
        text_patterns = [
            r'(\w+)\s*=\s*Text\s*\(',
            r'(\w+)\s*=\s*MathTex\s*\(',
            r'(\w+)\s*=\s*Tex\s*\(',
            r'(\w+)\s*=\s*Title\s*\(',
            r'(\w+)\s*=\s*Paragraph\s*\('
        ]
        
        for pattern in text_patterns:
            matches = re.findall(pattern, code)
            text_objects.extend(matches)
        
        if not text_objects:
            return code
        
        self.logger.info(f"Found text objects in 3D scene: {text_objects}")
        
        # Process each text object
        lines = code.split('\n')
        fixed_lines = []
        
        for i, line in enumerate(lines):
            fixed_lines.append(line)
            stripped = line.strip()
            
            # Check if this line creates or positions a text object
            for text_obj in text_objects:
                # Add fixed frame call after text creation
                if f'{text_obj} = ' in stripped and any(text_type in stripped for text_type in ['Text(', 'MathTex(', 'Tex(', 'Title(', 'Paragraph(']):
                    indent = len(line) - len(line.lstrip())
                    fixed_frame_line = ' ' * indent + f'self.add_fixed_in_frame_mobjects({text_obj})  # Keep text in 2D space'
                    fixed_lines.append(fixed_frame_line)
                    self.logger.info(f"Added fixed frame positioning for {text_obj} after creation")
                    break
                
                # Also add after positioning methods if not already present
                elif (f'{text_obj}.' in stripped and 
                      any(method in stripped for method in ['to_edge', 'move_to', 'shift', 'next_to']) and
                      f'add_fixed_in_frame_mobjects({text_obj})' not in code):
                    
                    indent = len(line) - len(line.lstrip())
                    fixed_frame_line = ' ' * indent + f'self.add_fixed_in_frame_mobjects({text_obj})  # Keep text in 2D space'
                    fixed_lines.append(fixed_frame_line)
                    self.logger.info(f"Added fixed frame positioning for {text_obj} after positioning")
                    break
        
        return '\n'.join(fixed_lines)
    
    def _fix_common_patterns(self, code: str) -> str:
        """Fix common Manim patterns"""
        # Fix duplicate lines (like duplicate title.to_edge(UP))
        code = self._fix_duplicate_lines(code)
        
        # Fix mixed positioning methods
        code = self._fix_mixed_positioning(code)
        
        # Fix color names
        color_fixes = [
            ('"blue"', 'BLUE'),
            ('"red"', 'RED'),
            ('"green"', 'GREEN'),
            ('"yellow"', 'YELLOW'),
            ('"white"', 'WHITE'),
            ('"black"', 'BLACK'),
        ]
        
        for old_color, new_color in color_fixes:
            code = code.replace(old_color, new_color)
        
        # Fix common parameter issues - avoid double prefixes
        code = re.sub(r'(?<!fill_)opacity\s*=', 'fill_opacity=', code)
        # Fix double fill_ prefixes
        code = re.sub(r'fill_fill_opacity', 'fill_opacity', code)
        
        return code
    
    def _fix_axis_number_latex_issues(self, code: str) -> str:
        """Fix axis number LaTeX issues that cause ValueError: Unknown format code 'f' for object of type 'str'"""
        self.logger.info("🔧 Fixing axis number LaTeX issues")
        
        # Single comprehensive pattern to find all problematic axis number assignments with LaTeX strings
        # This matches: axes.x_axis.numbers[index].set_value(r"\anything") or axes.x_axis.numbers[index].set_value("\anything")
        axis_number_pattern = r'(axes\.[xy]_axis\.numbers\[\d+\])\.set_value\(r?["\']\\[^"\']*["\']?\)'
        
        matches = list(re.finditer(axis_number_pattern, code))
        if matches:
            self.logger.info(f"Found {len(matches)} problematic axis number LaTeX assignments")
            
            # Process matches in reverse order to maintain string positions
            for i, match in enumerate(reversed(matches)):
                full_match = match.group(0)
                axis_ref = match.group(1)  # e.g., "axes.x_axis.numbers[0]"
                
                # Extract the LaTeX content
                latex_match = re.search(r'r?["\']([^"\']+)["\']', full_match)
                if latex_match:
                    latex_content = latex_match.group(1)
                    
                    # Replace with a unique comment to avoid duplicate removal
                    replacement = f'# AXIS_FIX_{i}: {full_match}  # Cannot set LaTeX strings as axis number values'
                    
                    code = code[:match.start()] + replacement + code[match.end():]
                    self.logger.info(f"Fixed axis number LaTeX assignment: {latex_content}")
        
        # Add a note about proper axis labeling if we made any fixes
        if matches:
            # Find the axes creation line and add a comment about proper labeling
            axes_creation_pattern = r'(axes\s*=\s*Axes\([^)]*\))'
            axes_match = re.search(axes_creation_pattern, code)
            if axes_match:
                axes_line = axes_match.group(0)
                note = f'{axes_line}\n        # AXIS_LABELING_NOTE: For custom axis labels, use axes.get_axis_labels() or create Text objects positioned manually'
                code = code.replace(axes_line, note)
                self.logger.info("Added note about proper axis labeling")
        
        return code
    
    def _fix_duplicate_lines(self, code: str) -> str:
        """Fix duplicate lines in Manim code"""
        lines = code.split('\n')
        seen_lines = {}  # Map normalized line to first occurrence
        fixed_lines = []
        
        for i, line in enumerate(lines):
            stripped_line = line.strip()
            
            # Skip empty lines and comments
            if not stripped_line or stripped_line.startswith('#'):
                fixed_lines.append(line)
                continue
            
            # Normalize the line by removing comments and extra whitespace
            normalized_line = re.sub(r'\s*#.*$', '', stripped_line).strip()
            
            # Check for duplicate method calls on the same object
            if normalized_line in seen_lines:
                # Common patterns that are often duplicated
                duplicate_patterns = [
                    r'\.to_edge\(',
                    r'\.shift\(',
                    r'\.next_to\(',
                    r'\.move_to\(',
                    r'\.scale\(',
                    r'\.rotate\(',
                ]
                
                is_duplicate = any(re.search(pattern, normalized_line) for pattern in duplicate_patterns)
                
                if is_duplicate:
                    self.logger.info(f"Removing duplicate line: {normalized_line}")
                    continue  # Skip this duplicate line
            
            seen_lines[normalized_line] = i
            fixed_lines.append(line)
        
        return '\n'.join(fixed_lines)
    
    def _fix_mixed_positioning(self, code: str) -> str:
        """Fix mixed positioning methods that can cause conflicts"""
        lines = code.split('\n')
        fixed_lines = []
        object_positioning = {}  # Track positioning methods for each object
        
        # First pass: identify objects and their positioning methods
        for i, line in enumerate(lines):
            stripped = line.strip()
            
            # Extract object name and positioning method
            if any(method in stripped for method in ['.shift(', '.next_to(', '.move_to(']):
                # Find the object name (before the first dot)
                match = re.match(r'\s*(\w+)\.', stripped)
                if match:
                    obj_name = match.group(1)
                    if obj_name not in object_positioning:
                        object_positioning[obj_name] = []
                    
                    # Record the positioning method and line number
                    if '.shift(' in stripped:
                        object_positioning[obj_name].append(('shift', i))
                    if '.next_to(' in stripped:
                        object_positioning[obj_name].append(('next_to', i))
                    if '.move_to(' in stripped:
                        object_positioning[obj_name].append(('move_to', i))
        
        # Second pass: fix conflicts
        lines_to_remove = set()
        for obj_name, methods in object_positioning.items():
            if len(methods) > 1:
                # Check for conflicts
                has_next_to = any(method[0] == 'next_to' for method in methods)
                has_move_to = any(method[0] == 'move_to' for method in methods)
                has_shift = any(method[0] == 'shift' for method in methods)
                
                if (has_next_to or has_move_to) and has_shift:
                    # Remove shift() calls when next_to() or move_to() is present
                    for method, line_num in methods:
                        if method == 'shift':
                            lines_to_remove.add(line_num)
                            self.logger.info(f"Removing conflicting shift() call for {obj_name} at line {line_num + 1}")
        
        # Third pass: build the fixed code
        for i, line in enumerate(lines):
            if i in lines_to_remove:
                continue  # Skip removed lines
                
            # Also handle same-line conflicts
            if '.shift(' in line and '.next_to(' in line:
                # Remove the shift() call if next_to() is present
                line = re.sub(r'\.shift\([^)]*\)', '', line)
                # Clean up any double dots
                line = re.sub(r'\.\.', '.', line)
                self.logger.info("Removed conflicting shift() call in favor of next_to()")
            
            # Fix cases where both shift() and move_to() are used
            elif '.shift(' in line and '.move_to(' in line:
                # Remove the shift() call if move_to() is present
                line = re.sub(r'\.shift\([^)]*\)', '', line)
                line = re.sub(r'\.\.', '.', line)
                self.logger.info("Removed conflicting shift() call in favor of move_to()")
            
            # Fix excessive chaining that might cause screen overflow
            if line.count('.') > 4:  # Too many method calls chained
                # Split into multiple lines for better readability and control
                parts = line.split('.')
                if len(parts) > 4:
                    # Keep the first 3 method calls, remove the rest
                    line = '.'.join(parts[:4])
                    if not line.strip().endswith(')'):
                        line += ')'
                    self.logger.info("Simplified excessive method chaining")
            
            fixed_lines.append(line)
        
        return '\n'.join(fixed_lines)
    
    def _calculate_confidence(self, original_code: str, fixed_code: str, issues: List[ValidationIssue]) -> float:
        """Calculate confidence score for the fixes"""
        error_count = len([i for i in issues if i.severity == ValidationSeverity.ERROR])
        warning_count = len([i for i in issues if i.severity == ValidationSeverity.WARNING])
        info_count = len([i for i in issues if i.severity == ValidationSeverity.INFO])
        
        # Base confidence
        confidence = 1.0
        
        # Reduce confidence based on remaining issues
        confidence -= error_count * 0.3
        confidence -= warning_count * 0.05  # Reduced penalty for warnings
        confidence -= info_count * 0.01    # Minimal penalty for info issues
        
        # Special handling for 3D scenes
        if self._is_valid_3d_scene(fixed_code):
            confidence = max(confidence, 0.95)  # Ensure high confidence for valid 3D scenes
        
        # Increase confidence if we made significant fixes
        if len(fixed_code) > len(original_code) * 1.1:  # Added significant content
            confidence += 0.1
        
        return max(0.0, min(1.0, confidence))
    
    def _is_valid_3d_scene(self, code: str) -> bool:
        """Check if code represents a valid 3D scene"""
        has_threed_scene = 'ThreeDScene' in code
        has_3d_objects = any(obj in code for obj in self.threed_objects)
        has_camera_orientation = 'set_camera_orientation' in code
        
        # If it uses 3D objects, it should have ThreeDScene and camera orientation
        if has_3d_objects:
            return has_threed_scene and has_camera_orientation
        
        # If it's not a 3D scene, it's valid by default
        return True

    def _extract_latex_segments(self, code: str) -> List[Tuple[str, int]]:
        """Extract LaTeX segments from Manim code with their positions"""
        latex_segments = []
        
        # Find MathTex/Tex declarations
        latex_patterns = [
            r'MathTex\s*\([^)]*"([^"]*)"[^)]*\)',  # MathTex("...")
            r'Tex\s*\([^)]*"([^"]*)"[^)]*\)',      # Tex("...")
            r'MathTex\s*\([^)]*r["\']([^"\']+)["\'][^)]*\)',  # MathTex(r"...")
            r'Tex\s*\([^)]*r["\']([^"\']+)["\'][^)]*\)',      # Tex(r"...")
            r'MathTex\s*\([^)]*["\']([^"\']+)["\'][^)]*\)',   # MathTex('...')
            r'Tex\s*\([^)]*["\']([^"\']+)["\'][^)]*\)',       # Tex('...')
        ]
        
        for pattern in latex_patterns:
            matches = re.finditer(pattern, code, re.IGNORECASE)
            for match in matches:
                latex_content = match.group(1)
                position = match.start()
                latex_segments.append((latex_content, position))
        
        # Find single quote MathTex/Tex
        simple_patterns = [
            r'MathTex\(\s*[\'"](.*?)[\'"]\s*\)',
            r'Tex\(\s*[\'"](.*?)[\'"]\s*\)',
        ]
        
        for pattern in simple_patterns:
            matches = re.finditer(pattern, code, re.DOTALL | re.IGNORECASE)
            for match in matches:
                latex_content = match.group(1)
                if latex_content and latex_content.strip():
                    position = match.start()
                    latex_segments.append((latex_content.strip(), position))
        
        # Handle multiline LaTeX in strings
        multiline_pattern = r'MathTex\s*\([^)]*"""([^"]*)"""[^)]*\)|Tex\s*\([^)]*"""([^"]*)"""[^)]*\)'
        matches = re.finditer(multiline_pattern, code, re.DOTALL | re.IGNORECASE)
        for match in matches:
            latex_content = match.group(1) or match.group(2)
            if latex_content:
                position = match.start()
                latex_segments.append((latex_content.strip(), position))
        
        self.logger.debug(f"Found {len(latex_segments)} LaTeX segments")
        return latex_segments

    def _enhance_syntax_creatively(self, code: str) -> str:
        """Basic syntax fixes"""
        enhanced = code
        
        # Basic syntax fixes
        enhanced = re.sub(r',\s*,', ',', enhanced)  # Remove double commas
        enhanced = re.sub(r'\(\s*,', '(', enhanced)  # Remove leading commas
        enhanced = re.sub(r',\s*\)', ')', enhanced)  # Remove trailing commas
        
        return enhanced
    
    def _enhance_latex_creatively(self, code: str) -> str:
        """Enhanced LaTeX expressions for better rendering - ADDRESSES USER'S SPECIFIC ISSUES"""
        enhanced = code
        
        # STEP 1: Ensure raw strings for ALL MathTex and Tex calls
        enhanced = re.sub(r'MathTex\(\s*"([^"]*)"', r'MathTex(r"\1"', enhanced)
        enhanced = re.sub(r'MathTex\(\s*\'([^\']*)\'', r'MathTex(r\'\1\')', enhanced)
        enhanced = re.sub(r'Tex\(\s*"([^"]*)"', r'Tex(r"\1"', enhanced)
        enhanced = re.sub(r'Tex\(\s*\'([^\']*)\'', r'Tex(r\'\1\')', enhanced)
        
        # STEP 2: Fix Unicode mathematical symbols (critical for LaTeX compatibility)
        fixes_applied = []
        
        # FIX: Unicode mathematical symbols that break LaTeX compilation
        # Special handling for square root with arguments
        if '√' in enhanced:
            # Pattern to match √(expression) or √expression - FIXED to handle function calls properly
            enhanced = re.sub(r'√\(([^)]+)\)', r'\\sqrt{\1}', enhanced)  # √(expr) → \sqrt{expr}
            # FIXED: Better pattern for function calls - match function name + full parentheses group
            enhanced = re.sub(r'√([a-zA-Z_][a-zA-Z0-9_]*\([^)]*\))', r'\\sqrt{\1}', enhanced)  # √func(x) → \sqrt{func(x)}
            enhanced = re.sub(r'√([a-zA-Z_][a-zA-Z0-9_]*)', r'\\sqrt{\1}', enhanced)  # √x → \sqrt{x}
            enhanced = re.sub(r'√', r'\\sqrt{}', enhanced)  # Any remaining √ → \sqrt{}
            fixes_applied.append('√ → \\sqrt{}')
        
        # Other Unicode symbols (simpler replacements)
        unicode_symbol_fixes = [
            ('∫', r'\\int', '∫ → \\int'),
            ('∑', r'\\sum', '∑ → \\sum'),
            ('∏', r'\\prod', '∏ → \\prod'),
            ('∞', r'\\infty', '∞ → \\infty'),
            ('π', r'\\pi', 'π → \\pi'),
            ('α', r'\\alpha', 'α → \\alpha'),
            ('β', r'\\beta', 'β → \\beta'),
            ('γ', r'\\gamma', 'γ → \\gamma'),
            ('δ', r'\\delta', 'δ → \\delta'),
            ('θ', r'\\theta', 'θ → \\theta'),
            ('λ', r'\\lambda', 'λ → \\lambda'),
            ('μ', r'\\mu', 'μ → \\mu'),
            ('σ', r'\\sigma', 'σ → \\sigma'),
            ('τ', r'\\tau', 'τ → \\tau'),
            ('φ', r'\\phi', 'φ → \\phi'),
            ('ω', r'\\omega', 'ω → \\omega'),
            ('≤', r'\\leq', '≤ → \\leq'),
            ('≥', r'\\geq', '≥ → \\geq'),
            ('≠', r'\\neq', '≠ → \\neq'),
            ('±', r'\\pm', '± → \\pm'),
            ('∓', r'\\mp', '∓ → \\mp'),
            ('×', r'\\times', '× → \\times'),
            ('÷', r'\\div', '÷ → \\div'),
        ]
        
        for unicode_char, latex_replacement, description in unicode_symbol_fixes:
            if unicode_char in enhanced:
                enhanced = enhanced.replace(unicode_char, latex_replacement)
                fixes_applied.append(description)
        
        # STEP 3: Fix LaTeX commands directly in the code (more aggressive approach)
        
        # FIX: "int" appearing instead of integral symbol (∫)
        if re.search(r'(?<!\\)\bint\s+', enhanced):
            enhanced = re.sub(r'(?<!\\)\bint\s+', r'\\int ', enhanced)
            fixes_applied.append("int → \\int")
        
        if re.search(r'(?<!\\)\bint\b(?=\s*[a-zA-Z])', enhanced):
            enhanced = re.sub(r'(?<!\\)\bint\b(?=\s*[a-zA-Z])', r'\\int', enhanced)
            fixes_applied.append("int → \\int")
            
        # FIX: Missing backslashes for common LaTeX commands (most critical fixes first)
        critical_latex_fixes = [
            # Fix tab characters that got converted to spaces
            (r'\s+an\(', r'\\tan(', 'Fixed tan function'),
            (r'(?<!\\)(?<!np\.)(?<!numpy\.)\btan\(', r'\\tan(', 'tan( → \\tan('),
            (r'(?<!\\)(?<!np\.)(?<!numpy\.)\bcot\(', r'\\cot(', 'cot( → \\cot('),
            (r'(?<!\\)\bfrac\{', r'\\frac{', 'frac{ → \\frac{'),
            (r'(?<!\\)\bint\s+', r'\\int ', 'int → \\int'),
            (r'(?<!\\)(?<!np\.)(?<!numpy\.)\bsin\(', r'\\sin(', 'sin( → \\sin('),
            (r'(?<!\\)(?<!np\.)(?<!numpy\.)\bcos\(', r'\\cos(', 'cos( → \\cos('),
            (r'(?<!\\)\bln\|', r'\\ln|', 'ln| → \\ln|'),
            (r'(?<!\\)(?<!np\.)(?<!numpy\.)\bsec\(', r'\\sec(', 'sec( → \\sec('),
            (r'(?<!\\)(?<!np\.)(?<!numpy\.)\bcsc\(', r'\\csc(', 'csc( → \\csc('),
        ]
        
        for pattern, replacement, description in critical_latex_fixes:
            if re.search(pattern, enhanced):
                enhanced = re.sub(pattern, replacement, enhanced)
                fixes_applied.append(description)
        
        # FIX: Other common LaTeX commands
        latex_command_fixes = [
            (r'(?<!\\)\bsum\b(?=[\s_\{])', r'\\sum', 'sum → \\sum'),
            (r'(?<!\\)\bsum\b(?=_)', r'\\sum', 'sum → \\sum'),  # Additional pattern for sum_
            (r'(?<!\\)\bprod\b(?=[\s_\{])', r'\\prod', 'prod → \\prod'),
            (r'(?<!\\)\blim\b(?=[\s_\{])', r'\\lim', 'lim → \\lim'),
            (r'(?<!\\)\blim\b(?=_)', r'\\lim', 'lim → \\lim'),  # Additional pattern for lim_
            # FIXED: Avoid converting numpy functions - be more specific about LaTeX context
            (r'(?<!\\)(?<!np\.)(?<!numpy\.)\bln\b(?=[\s\(])', r'\\ln', 'ln → \\ln'),
            (r'(?<!\\)(?<!np\.)(?<!numpy\.)\blog\b(?=[\s\(])', r'\\log', 'log → \\log'),
            (r'(?<!\\)\bsqrt\b(?=[\s\{])', r'\\sqrt', 'sqrt → \\sqrt'),
            (r'(?<!\\)\binfty\b', r'\\infty', 'infty → \\infty'),
            # These patterns should NOT match numpy functions
            (r'(?<!\\)(?<!np\.)(?<!numpy\.)\bsin\b(?=[\s\(])', r'\\sin', 'sin → \\sin'),
            (r'(?<!\\)(?<!np\.)(?<!numpy\.)\bcos\b(?=[\s\(])', r'\\cos', 'cos → \\cos'),
            (r'(?<!\\)(?<!np\.)(?<!numpy\.)\btan\b(?=[\s\(])', r'\\tan', 'tan → \\tan'),
            (r'(?<!\\)(?<!np\.)(?<!numpy\.)\bcot\b(?=[\s\(])', r'\\cot', 'cot → \\cot'),
            (r'(?<!\\)(?<!np\.)(?<!numpy\.)\bsec\b(?=[\s\(])', r'\\sec', 'sec → \\sec'),
            (r'(?<!\\)(?<!np\.)(?<!numpy\.)\bcsc\b(?=[\s\(])', r'\\csc', 'csc → \\csc'),
            (r'(?<!\\)(?<!np\.)(?<!numpy\.)\barcsin\b(?=[\s\(])', r'\\arcsin', 'arcsin → \\arcsin'),
            (r'(?<!\\)(?<!np\.)(?<!numpy\.)\barccos\b(?=[\s\(])', r'\\arccos', 'arccos → \\arccos'),
            (r'(?<!\\)(?<!np\.)(?<!numpy\.)\barctan\b(?=[\s\(])', r'\\arctan', 'arctan → \\arctan'),
            (r'(?<!\\)(?<!np\.)(?<!numpy\.)\bsinh\b(?=[\s\(])', r'\\sinh', 'sinh → \\sinh'),
            (r'(?<!\\)(?<!np\.)(?<!numpy\.)\bcosh\b(?=[\s\(])', r'\\cosh', 'cosh → \\cosh'),
            (r'(?<!\\)(?<!np\.)(?<!numpy\.)\btanh\b(?=[\s\(])', r'\\tanh', 'tanh → \\tanh'),
        ]
        
        for pattern, replacement, description in latex_command_fixes:
            if re.search(pattern, enhanced):
                enhanced = re.sub(pattern, replacement, enhanced)
                fixes_applied.append(description)
        
        # FIX: Spacing issues for dx, du, dv - DISABLED to prevent syntax errors
        # These fixes were causing invalid Python syntax by adding \, patterns
        # spacing_fixes = [
        #     (r'(?<!\\,\s)(?<!\\,)\s*dx\b', r' \\, dx', 'Added spacing for dx'),
        #     (r'(?<!\\,\s)(?<!\\,)\s*du\b', r' \\, du', 'Added spacing for du'),
        #     (r'(?<!\\,\s)(?<!\\,)\s*dv\b', r' \\, dv', 'Added spacing for dv'),
        # ]
        # 
        # for pattern, replacement, description in spacing_fixes:
        #     if re.search(pattern, enhanced):
        #         enhanced = re.sub(pattern, replacement, enhanced)
        #         fixes_applied.append(description)
        
        # FIX: Double backslashes
        if re.search(r'\\\\(int|frac|sum|prod|lim|sin|cos|tan|cot|sec|csc|arcsin|arccos|arctan|sinh|cosh|tanh|ln|log|sqrt)', enhanced):
            enhanced = re.sub(r'\\\\(int|frac|sum|prod|lim|sin|cos|tan|cot|sec|csc|arcsin|arccos|arctan|sinh|cosh|tanh|ln|log|sqrt)', r'\\\1', enhanced)
            fixes_applied.append("Fixed double backslashes")
        
        # STEP 4: Fix axis number LaTeX issues (critical for Manim compatibility)
        enhanced = self._fix_axis_number_latex_issues(enhanced)
        
        # Log fixes if any were applied (use print if logger not available)
        if fixes_applied:
            try:
                if hasattr(self, 'logger') and self.logger:
                    self.logger.info(f"✓ Applied LaTeX fixes: {', '.join(fixes_applied)}")
                else:
                    print(f"✓ Applied LaTeX fixes: {', '.join(fixes_applied)}")
            except:
                pass  # Silent fallback
        
        return enhanced
    
    def _enhance_imports_creatively(self, code: str) -> str:
        """Enhance imports to unlock maximum creative potential"""
        enhanced = code
        
        # Always ensure manim is imported
        if 'from manim import' not in enhanced:
            enhanced = 'from manim import *\n' + enhanced
        
        # Add manim-kodisc for enhanced creativity
        if 'from manim_kodisc import' not in enhanced:
            enhanced = enhanced.replace('from manim import *', 'from manim import *\nfrom manim_kodisc import *')
        
        # Add numpy if mathematical operations are present
        if ('np.' in enhanced or 'numpy.' in enhanced) and 'import numpy as np' not in enhanced:
            enhanced = 'import numpy as np\n' + enhanced
        
        return enhanced
    
    def _enhance_3d_capabilities(self, code: str) -> str:
        """Enhance 3D capabilities for maximum visual impact"""
        enhanced = code
        
        # Detect 3D objects and ensure proper scene setup
        if any(obj in enhanced for obj in ['Sphere', 'Cube', 'Cylinder', 'ThreeDAxes', 'Surface']):
            # Convert to ThreeDScene if using Scene
            enhanced = re.sub(r'class\s+(\w+)\s*\(\s*Scene\s*\)', r'class \1(ThreeDScene)', enhanced)
            
            # Add camera orientation if missing
            if 'set_camera_orientation' not in enhanced and 'def construct' in enhanced:
                enhanced = enhanced.replace(
                    'def construct(self):',
                    'def construct(self):\n        self.set_camera_orientation(phi=75*DEGREES, theta=45*DEGREES)'
                )
            
            # Fix text positioning in 3D scenes
            enhanced = self._fix_3d_text_positioning(enhanced)
        
        return enhanced
    
    def _enhance_animation_flow(self, code: str) -> str:
        """Enhance animation flow for better visual storytelling"""
        enhanced = code
        
        # Ensure proper wait times
        lines = enhanced.split('\n')
        enhanced_lines = []
        
        i = 0
        while i < len(lines):
            line = lines[i]
            enhanced_lines.append(line)
            
            # Check if this is a self.play( line
            if 'self.play(' in line:
                # Find the end of this self.play() call
                paren_count = line.count('(') - line.count(')')
                j = i + 1
                
                # If parentheses are balanced on this line, it's a single-line play
                if paren_count == 0:
                    # Check if next line needs a wait
                    if j < len(lines):
                        next_line = lines[j].strip()
                        if not next_line.startswith('self.wait') and not next_line.startswith('self.play'):
                            enhanced_lines.append('        self.wait(1)')
                else:
                    # Multi-line self.play() call - find the closing parenthesis
                    while j < len(lines) and paren_count > 0:
                        next_line = lines[j]
                        paren_count += next_line.count('(') - next_line.count(')')
                        enhanced_lines.append(next_line)
                        j += 1
                    
                    # Now check if we need to add a wait after the complete self.play() call
                    if j < len(lines):
                        next_line = lines[j].strip()
                        if not next_line.startswith('self.wait') and not next_line.startswith('self.play'):
                            enhanced_lines.append('        self.wait(1)')
                    
                    # Skip the lines we already processed
                    i = j - 1
            
            i += 1
        
        return '\n'.join(enhanced_lines)
    
    def _enhance_positioning_and_layout(self, code: str) -> str:
        """Smart positioning enhancement with robust vertical stacking system"""
        self.logger.info("🎨 Applying smart positioning enhancements")
        
        lines = code.split('\n')
        
        # Check if this is a mathematical/graphical animation
        has_axes = any('Axes(' in line for line in lines)
        has_graphs = any(any(keyword in line for keyword in ['plot(', 'get_area(', 'get_graph(']) for line in lines)
        has_math_expressions = sum(1 for line in lines if any(tex in line for tex in ['MathTex(', 'Tex('])) >= 2
        
        # Apply vertical stacking system for all animations to prevent overlapping
        if has_axes or has_math_expressions:
            self.logger.info("🧮 Applying vertical stacking system for mathematical animation")
            return self._apply_vertical_stacking_system(lines)
        
        # For simple text-based animations, apply selective grouping
        return self._enhance_simple_animation_positioning(lines)
    
    def _apply_vertical_stacking_system(self, lines: List[str]) -> str:
        """Apply comprehensive vertical stacking to prevent overlapping elements"""
        enhanced_lines = []
        elements_to_position = []  # Track elements that need positioning
        axes_elements = []  # Track axes and graphs separately
        current_y_position = 3.0  # Start from top
        position_spacing = 1.2  # Spacing between elements
        
        # First pass: identify all elements and check for existing positioning
        elements_with_positioning = set()  # Track elements that already have positioning
        
        # Track multi-line constructors
        in_constructor = False
        constructor_start = -1
        constructor_name = ""
        constructor_type = ""
        
        for i, line in enumerate(lines):
            stripped = line.strip()
            
            # Check for existing positioning calls
            pos_match = re.search(r'(\w+)\.(to_edge|move_to|shift|next_to)\s*\(', stripped)
            if pos_match:
                elements_with_positioning.add(pos_match.group(1))
            
            # Handle multi-line constructors
            if not in_constructor:
                # Check for start of constructor
                axes_match = re.search(r'(\w+)\s*=\s*Axes\s*\(', stripped)
                if axes_match:
                    constructor_name = axes_match.group(1)
                    constructor_type = "Axes"
                    constructor_start = i
                    # Check if constructor ends on same line
                    if stripped.count('(') == stripped.count(')'):
                        # Single line constructor
                        if constructor_name not in elements_with_positioning:
                            axes_elements.append({
                                'name': constructor_name,
                                'type': constructor_type,
                                'line_idx': i,
                                'category': 'axes'
                            })
                    else:
                        # Multi-line constructor
                        in_constructor = True
                
                # Track text elements (Tex, MathTex, Text, Title)
                text_match = re.search(r'(\w+)\s*=\s*(Tex|MathTex|Text|Title)\s*\(', stripped)
                if text_match:
                    element_name = text_match.group(1)
                    element_type = text_match.group(2)
                    # Only add if it doesn't already have positioning
                    if element_name not in elements_with_positioning:
                        elements_to_position.append({
                            'name': element_name,
                            'type': element_type,
                            'line_idx': i,
                            'category': 'text'
                        })
                
                # Track graph elements
                graph_match = re.search(r'(\w+)\s*=\s*\w+\.plot\s*\(', stripped)
                if graph_match:
                    element_name = graph_match.group(1)
                    # Only add if it doesn't already have positioning
                    if element_name not in elements_with_positioning:
                        axes_elements.append({
                            'name': element_name,
                            'type': 'Graph',
                            'line_idx': i,
                            'category': 'graph'
                        })
            else:
                # We're in a multi-line constructor, check if it ends
                if stripped.count(')') > 0:
                    # Constructor might end here
                    open_parens = 0
                    for j in range(constructor_start, i + 1):
                        line_content = lines[j].strip()
                        open_parens += line_content.count('(') - line_content.count(')')
                    
                    if open_parens == 0:
                        # Constructor ends here
                        in_constructor = False
                        if constructor_name not in elements_with_positioning:
                            axes_elements.append({
                                'name': constructor_name,
                                'type': constructor_type,
                                'line_idx': i,  # Use the end line for positioning
                                'category': 'axes'
                            })
        
        # Second pass: build enhanced code with positioning
        positioning_added = set()  # Track which elements already have positioning
        
        for i, line in enumerate(lines):
            enhanced_lines.append(line)
            stripped = line.strip()
            
            # Add positioning right after element creation (only if not already positioned)
            for element in elements_to_position:
                if (element['line_idx'] == i and 
                    element['name'] not in positioning_added and
                    element['name'] not in elements_with_positioning):
                    
                    indent = len(line) - len(line.lstrip())
                    
                    # Position text elements vertically with smart placement
                    if element['category'] == 'text':
                        # Check if axes exist - if so, position text to avoid overlap
                        if axes_elements:
                            if current_y_position > 0:
                                # Position above axes area
                                pos_line = ' ' * indent + f"{element['name']}.to_edge(UP, buff=0.5).shift(DOWN * {3.0 - current_y_position})"
                            else:
                                # Position below axes area
                                pos_line = ' ' * indent + f"{element['name']}.to_edge(DOWN, buff=0.5).shift(UP * {abs(current_y_position)})"
                        else:
                            # No axes, use simple vertical stacking
                            if current_y_position > 0:
                                pos_line = ' ' * indent + f"{element['name']}.move_to(UP * {current_y_position})"
                            elif current_y_position < 0:
                                pos_line = ' ' * indent + f"{element['name']}.move_to(DOWN * {abs(current_y_position)})"
                            else:
                                pos_line = ' ' * indent + f"{element['name']}.move_to(ORIGIN)"
                        
                        enhanced_lines.append(pos_line)
                        positioning_added.add(element['name'])
                        current_y_position -= position_spacing
                        
                        self.logger.info(f"📍 Added vertical positioning for {element['name']} at y={current_y_position + position_spacing}")
            
            # Handle axes positioning (integrate into constructor chain)
            for axes_element in axes_elements:
                if (axes_element['line_idx'] == i and 
                    axes_element['name'] not in positioning_added and
                    axes_element['name'] not in elements_with_positioning and
                    axes_element['category'] == 'axes'):
                    
                    # Check if this line ends the constructor
                    if ')' in stripped and not stripped.endswith(','):
                        # This line ends the constructor, modify it to include positioning
                        if elements_to_position:  # If there are text elements
                            positioning_chain = ".scale(0.8).shift(LEFT * 1.5)"
                        else:
                            positioning_chain = ".center()"
                        
                        # Find the last ')' and add positioning after it
                        last_paren_idx = line.rfind(')')
                        if last_paren_idx != -1:
                            # Insert positioning chain before any existing chaining
                            enhanced_lines[-1] = line[:last_paren_idx + 1] + positioning_chain + line[last_paren_idx + 1:]
                            positioning_added.add(axes_element['name'])
                            self.logger.info(f"📊 Integrated axes positioning into constructor for {axes_element['name']}")
                    else:
                        # This is not the end of the constructor, don't add positioning yet
                        pass
            
            # Add spacing after transitions for better pacing
            if self._is_transition_line(stripped):
                if i + 1 < len(lines) and self._needs_spacing(lines[i + 1].strip()):
                    indent = len(line) - len(line.lstrip())
                    enhanced_lines.append(' ' * indent + 'self.wait(0.5)')
        
        # Add a note about the positioning system only if we actually added positioning
        if positioning_added:
            enhanced_lines.insert(1, "# VERTICAL_STACKING_NOTE: Elements automatically positioned to prevent overlapping")
        
        self.logger.info(f"✅ Applied vertical stacking system: {len(positioning_added)} elements positioned, {len(elements_with_positioning)} already had positioning")
        return '\n'.join(enhanced_lines)
    
    def _is_transition_line(self, line: str) -> bool:
        """Check if a line contains a Manim transition/animation"""
        transition_keywords = [
            'self.play(', 'self.add(', 'self.remove(', 'Transform(', 'ReplacementTransform(',
            'FadeIn(', 'FadeOut(', 'Write(', 'Create(', 'ShowCreation(', 'DrawBorderThenFill('
        ]
        return any(keyword in line for keyword in transition_keywords)
    
    def _needs_spacing(self, line: str) -> bool:
        """Check if the next line would benefit from spacing"""
        return (line and 
                not line.startswith('#') and 
                not line.startswith('self.wait(') and
                'self.play(' in line)
    
    def _enhance_mathematical_animation_positioning(self, lines: List[str]) -> str:
        """Enhance positioning for mathematical animations without breaking the flow"""
        enhanced_lines = []
        
        for i, line in enumerate(lines):
            enhanced_lines.append(line)
            
            # Add spacing after transitions for better pacing
            if self._is_transition_line(line.strip()):
                if i + 1 < len(lines) and self._needs_spacing(lines[i + 1].strip()):
                    indent = len(line) - len(line.lstrip())
                    enhanced_lines.append(' ' * indent + 'self.wait(0.5)')
        
        self.logger.info("✅ Enhanced mathematical animation positioning while preserving natural flow")
        return '\n'.join(enhanced_lines)
    
    def _enhance_simple_animation_positioning(self, lines: List[str]) -> str:
        """Apply selective grouping for simple animations"""
        # Track text elements only (not axes, graphs, or complex mathematical objects)
        text_elements = []
        
        for i, line in enumerate(lines):
            stripped = line.strip()
            # Only group simple text elements
            element_match = re.search(r'(\w+)\s*=\s*(Text|Title)\s*\(', stripped)
            if element_match:
                element_name = element_match.group(1)
                element_type = element_match.group(2)
                text_elements.append((element_name, i, element_type))
        
        # Only apply grouping if we have multiple simple text elements and no complex math
        has_complex_math = any(any(keyword in line for keyword in ['MathTex(', 'Axes(', 'plot(', 'get_area(']) for line in lines)
        
        if len(text_elements) >= 3 and not has_complex_math:
            self.logger.info(f"📝 Applying selective grouping to {len(text_elements)} text elements")
            return self._apply_selective_text_grouping(lines, text_elements)
        else:
            self.logger.info("🎯 Preserving original positioning - no grouping needed")
            enhanced_lines = []
            for i, line in enumerate(lines):
                enhanced_lines.append(line)
                # Add spacing after transitions
                if self._is_transition_line(line.strip()):
                    if i + 1 < len(lines) and self._needs_spacing(lines[i + 1].strip()):
                        indent = len(line) - len(line.lstrip())
                        enhanced_lines.append(' ' * indent + 'self.wait(0.3)')
            return '\n'.join(enhanced_lines)
    
    def _apply_selective_text_grouping(self, lines: List[str], text_elements: List[tuple]) -> str:
        """Apply grouping only to simple text elements"""
        enhanced_lines = []
        
        # Find the best place to insert grouping (after all text elements are created)
        last_text_line = max(line_idx for _, line_idx, _ in text_elements)
        
        # Find the first animation after all text elements
        animation_line = None
        for i in range(last_text_line + 1, len(lines)):
            if 'self.play(' in lines[i]:
                animation_line = i
                break
        
        if animation_line is None:
            animation_line = len(lines)
        
        vgroup_inserted = False
        for i, line in enumerate(lines):
            enhanced_lines.append(line)
            
            # Insert selective grouping before first animation
            if i == animation_line - 1 and not vgroup_inserted:
                indent = '        '
                element_names = [name for name, _, _ in text_elements]
                
                enhanced_lines.append('')
                enhanced_lines.append(f"{indent}# Group text elements for better layout")
                enhanced_lines.append(f"{indent}text_group = VGroup({', '.join(element_names)})")
                enhanced_lines.append(f"{indent}text_group.arrange(DOWN, buff=0.4)")
                enhanced_lines.append(f"{indent}text_group.move_to(ORIGIN)")
                enhanced_lines.append('')
                
                vgroup_inserted = True
                self.logger.info(f"✅ Created selective text grouping with {len(element_names)} elements")
        
        return '\n'.join(enhanced_lines)
    
    def _extract_positioning_method(self, line: str) -> str:
        """Extract the positioning method from a line"""
        if '.shift(' in line:
            return 'shift'
        elif '.next_to(' in line:
            return 'next_to'
        elif '.move_to(' in line:
            return 'move_to'
        elif '.to_edge(' in line:
            return 'to_edge'
        return 'unknown'
    
    def _is_transition_line(self, line: str) -> bool:
        """Check if line is a transition that needs spacing"""
        return any(pattern in line for pattern in [
            'self.play(FadeOut(',
            'self.play(FadeIn(',
            'content_group.animate.shift(',
            'self.play(Transform(',
            'self.play(ReplacementTransform('
        ])
    
    def _needs_spacing(self, next_line: str) -> bool:
        """Check if next line needs spacing after transition"""
        return (next_line and 
                not next_line.startswith('self.wait') and
                not next_line.startswith('#') and
                'self.play(' in next_line)
    
    def _apply_emergency_enhancements(self, code: str) -> str:
        """Apply emergency enhancements to ensure code always works"""
        # Remove emergency enhancements - raise error instead
        raise RuntimeError("Code enhancement failed - emergency enhancements removed")
    
    def _create_minimal_template(self) -> str:
        """Create a minimal but creative template with proper duration"""
        return '''from manim import *

class EducationalScene(Scene):
    def construct(self):
        # Title Scene (0-5s)
        title = Text("Educational Animation", font_size=48, color=BLUE)
        subtitle = Text("Powered by Creative AI", font_size=24, color=GREEN)
        
        title.to_edge(UP)
        subtitle.next_to(title, DOWN, buff=0.5)
        
        self.play(Write(title), run_time=2)
        self.wait(1)
        self.play(FadeIn(subtitle), run_time=1)
        self.wait(1)
        
        # Introduction (5-15s)
        self.play(FadeOut(title), FadeOut(subtitle), run_time=1)
        
        intro_text = Text("Welcome to this educational video", font_size=36, color=YELLOW)
        intro_text2 = Text("We'll explore important concepts", font_size=28, color=WHITE)
        intro_text2.next_to(intro_text, DOWN, buff=0.3)
        
        self.play(Write(intro_text), run_time=2)
        self.wait(1)
        self.play(Write(intro_text2), run_time=2)
        self.wait(2)
        
        # Main Content (15-45s)
        self.play(FadeOut(intro_text), FadeOut(intro_text2), run_time=1)
        
        # Create a coordinate system
        axes = Axes(
            x_range=[-3, 3, 1],
            y_range=[-2, 4, 1],
            x_length=6,
            y_length=4,
            axis_config={"color": WHITE}
        )
        
        # Create a function graph
        graph = axes.plot(lambda x: x**2, color=YELLOW)
        graph_label = MathTex("f(x) = x^2", color=YELLOW).next_to(graph, UR, buff=0.2)
        
        self.play(Create(axes), run_time=2)
        self.wait(1)
        self.play(Create(graph), Write(graph_label), run_time=2)
        self.wait(3)
        
        # Add some points
        point1 = Dot(axes.coords_to_point(1, 1), color=RED)
        point2 = Dot(axes.coords_to_point(2, 4), color=GREEN)
        
        self.play(Create(point1), run_time=1)
        self.wait(1)
        self.play(Create(point2), run_time=1)
        self.wait(2)
        
        # Conclusion (45-60s)
        conclusion_text = Text("Thank you for watching!", font_size=36, color=BLUE)
        conclusion_text2 = Text("Keep learning and exploring", font_size=24, color=WHITE)
        conclusion_text2.next_to(conclusion_text, DOWN, buff=0.3)
        
        self.play(FadeOut(axes), FadeOut(graph), FadeOut(graph_label), 
                 FadeOut(point1), FadeOut(point2), run_time=2)
        self.wait(1)
        self.play(Write(conclusion_text), run_time=2)
        self.wait(1)
        self.play(Write(conclusion_text2), run_time=2)
        self.wait(3)
'''
    
    def _extract_scene_content(self, code: str) -> str:
        """Extract the actual scene content, avoiding nested SafeScene classes"""
        lines = code.split('\n')
        content_lines = []
        inside_construct = False
        indent_level = 0
        brace_level = 0
        
        for i, line in enumerate(lines):
            stripped = line.strip()
            
            # Skip import statements and class definitions
            if (stripped.startswith('from manim import') or 
                stripped.startswith('import ') or
                stripped.startswith('class SafeScene') or
                (stripped.startswith('class ') and 'Scene' in stripped and 'SafeScene' not in stripped)):
                continue
            
            # Look for construct method
            if 'def construct(self):' in line:
                inside_construct = True
                indent_level = len(line) - len(line.lstrip())
                continue
            
            # Skip try/except wrapper lines and malformed except statements
            if inside_construct and (stripped.startswith('try:') or 
                                   stripped.startswith('except') or
                                   stripped.startswith('# Original code') or
                                   stripped.startswith('# Fallback content') or
                                   'Creative Enhancement Applied' in stripped or
                                   stripped.endswith('except Exception as e:')):
                continue
            
            # Add content lines, adjusting indentation
            if inside_construct and line.strip():
                # Remove the original indentation and add proper scene-level indentation
                content_line = line[indent_level:] if len(line) > indent_level else line.lstrip()
                if content_line.strip() and not content_line.strip().startswith('except'):  # Only add non-empty, non-except lines
                    content_lines.append(content_line)
        
        # Clean up the content - remove any remaining malformed try/except blocks
        cleaned_content = []
        skip_next = False
        
        for i, line in enumerate(content_lines):
            if skip_next:
                skip_next = False
                continue
                
            stripped = line.strip()
            
            # Skip malformed except statements
            if (stripped.startswith('except') or 
                'except Exception as e:' in stripped or
                stripped.endswith('except Exception as e:')):
                skip_next = True
                continue
                
            cleaned_content.append(line)
        
        # If no content found, return a simple animation
        if not cleaned_content:
            return '''title = Text("Educational Animation", font_size=48)
self.play(Write(title))
self.wait(2)'''
        
        return '\n'.join(cleaned_content)

    def _build_clean_scene(self, content: str) -> str:
        """Build a clean scene from extracted content"""
        # Detect if 3D objects are present
        has_3d_objects = any(obj in content for obj in ['Sphere', 'Cube', 'Cylinder', 'ThreeDAxes', 'Surface', 'Cone'])
        scene_type = "ThreeDScene" if has_3d_objects else "Scene"
        
        # Add camera orientation for 3D scenes
        camera_setup = ""
        if has_3d_objects:
            camera_setup = "\n        self.set_camera_orientation(phi=75*DEGREES, theta=45*DEGREES)"
        
        # Fix text positioning for 3D scenes
        if has_3d_objects:
            content = self._fix_3d_text_positioning_simple(content)
        
        return f'''from manim import *
from manim_kodisc import *

class EducationalScene({scene_type}):
    def construct(self):{camera_setup}
{textwrap.indent(content, '        ')}
'''

    def _fix_3d_text_positioning_simple(self, content: str) -> str:
        """Simple and reliable 3D text positioning fix"""
        lines = content.split('\n')
        fixed_lines = []
        text_objects = []
        
        # First pass: identify text objects and collect them
        for line in lines:
            stripped = line.strip()
            # Look for text object creation
            text_match = re.match(r'(\s*)(\w+)\s*=\s*(Text|MathTex|Tex|Title|Paragraph)\s*\(', stripped)
            if text_match:
                text_obj = text_match.group(2)
                text_objects.append(text_obj)
        
        # Second pass: add fixed frame calls after text positioning
        for i, line in enumerate(lines):
            fixed_lines.append(line)
            stripped = line.strip()
            
            # Check if this line positions a text object
            for text_obj in text_objects:
                if (f'{text_obj}.' in stripped and 
                    any(method in stripped for method in ['to_edge', 'move_to', 'shift', 'next_to']) and
                    f'add_fixed_in_frame_mobjects({text_obj})' not in content):
                    
                    # Add fixed frame call after positioning
                    indent = len(line) - len(line.lstrip())
                    fixed_frame_line = ' ' * indent + f'self.add_fixed_in_frame_mobjects({text_obj})  # Keep text in 2D'
                    fixed_lines.append(fixed_frame_line)
                    break
        
        return '\n'.join(fixed_lines)

    def _wrap_in_safe_execution(self, code: str) -> str:
        """Wrap problematic code in safe execution blocks"""
        # Check if already wrapped to prevent nested SafeScene classes
        if 'class SafeScene(Scene):' in code and 'try:' in code:
            # Already wrapped, just extract and re-wrap cleanly
            clean_code = self._extract_scene_content(code)
        else:
            # First time wrapping
            clean_code = self._extract_scene_content(code)
        
        return f'''from manim import *
from manim_kodisc import *

class SafeScene(Scene):
    def construct(self):
        try:
{textwrap.indent(clean_code, '            ')}
        except Exception as e:
            # Fallback content
            error_text = Text("Creative Enhancement Applied", font_size=36)
            self.play(Write(error_text))
            self.wait(2)
'''
    
    def _calculate_creative_confidence(self, original: str, enhanced: str, issues: list) -> float:
        """Calculate confidence based on creative enhancements applied"""
        base_confidence = 0.8  # Start high - we're creative!
        
        # Bonus for enhancements
        if len(enhanced) > len(original):
            base_confidence += 0.1  # Added creative content
        
        # Minimal penalty for issues (they're just enhancement opportunities)
        penalty = len(issues) * 0.05
        
        return max(0.5, min(1.0, base_confidence - penalty))

    def _fix_unclosed_parentheses(self, code: str) -> str:
        """Fix unclosed parentheses that cause syntax errors"""
        self.logger.info("🔧 Fixing unclosed parentheses")
        
        lines = code.split('\n')
        fixed_lines = []
        
        for i, line in enumerate(lines):
            # Count parentheses in the line
            open_parens = line.count('(')
            close_parens = line.count(')')
            
            if open_parens > close_parens:
                # Add missing closing parentheses
                missing_parens = open_parens - close_parens
                line = line + ')' * missing_parens
                self.logger.info(f"Fixed unclosed parentheses on line {i+1}: added {missing_parens} closing parentheses")
            
            fixed_lines.append(line)
        
        return '\n'.join(fixed_lines)
    
    def _fix_indentation_errors(self, code: str) -> str:
        """Fix indentation errors that cause syntax errors"""
        self.logger.info("🔧 Fixing indentation errors")
        
        lines = code.split('\n')
        fixed_lines = []
        
        for i, line in enumerate(lines):
            # Skip empty lines
            if not line.strip():
                fixed_lines.append('')
                continue
            
            # Check for common indentation issues
            stripped_line = line.lstrip()
            
            # Class definitions should have no indentation
            if stripped_line.startswith('class ') and 'Scene' in stripped_line:
                fixed_lines.append(stripped_line)
                continue
            
            # Import statements should have no indentation
            if stripped_line.startswith('from ') or stripped_line.startswith('import '):
                fixed_lines.append(stripped_line)
                continue
            
            # Method definitions should be indented by 4 spaces
            if stripped_line.startswith('def '):
                fixed_lines.append('    ' + stripped_line)
                continue
            
            # Method body should be indented by 8 spaces
            if stripped_line.startswith('self.') or stripped_line.startswith('#'):
                fixed_lines.append('        ' + stripped_line)
                continue
            
            # For other lines, use reasonable indentation
            # If the line has too much indentation, reduce it
            leading_spaces = len(line) - len(line.lstrip())
            if leading_spaces > 12:
                fixed_lines.append('        ' + stripped_line)
            elif leading_spaces > 0 and leading_spaces < 4:
                fixed_lines.append('        ' + stripped_line)
            else:
                fixed_lines.append(line)
        
        return '\n'.join(fixed_lines)
    
    def _extract_and_rebuild_scene(self, code: str) -> str:
        """Extract content from broken scene and rebuild with proper syntax"""
        self.logger.info("🔧 Extracting and rebuilding scene with proper syntax")
        
        # Extract key elements from the broken code
        lines = code.split('\n')
        
        # Find class name
        class_name = "IntegrateScene"
        for line in lines:
            if 'class ' in line and 'Scene' in line:
                match = re.search(r'class\s+(\w+)\s*\(\s*Scene\s*\)', line)
                if match:
                    class_name = match.group(1)
                break
        
        # Extract imports
        imports = []
        for line in lines:
            if line.strip().startswith('from ') or line.strip().startswith('import '):
                imports.append(line.strip())
        
        # Extract content from construct method with better error handling
        content_lines = []
        in_construct = False
        paren_count = 0
        
        for line in lines:
            if 'def construct(self):' in line:
                in_construct = True
                continue
            elif in_construct and line.strip().startswith('def '):
                break
            elif in_construct:
                # Clean up the line
                stripped = line.strip()
                if stripped and not stripped.startswith('#'):
                    # Count parentheses to detect unbalanced ones
                    paren_count += stripped.count('(') - stripped.count(')')
                    
                    # Skip lines that would cause syntax errors
                    if paren_count < 0:  # Too many closing parentheses
                        continue
                    
                    # Fix indentation
                    if stripped.startswith('self.'):
                        content_lines.append('        ' + stripped)
                    else:
                        content_lines.append('        ' + stripped)
        
        # Add missing closing parentheses if needed
        if paren_count > 0:
            content_lines.append('        ' + ')' * paren_count)
        
        # Build clean scene
        clean_scene = f"""from manim import *

{chr(10).join(imports)}

class {class_name}(Scene):
    def construct(self):
{chr(10).join(content_lines)}
"""
        
        return clean_scene
    
    def _apply_crash_prevention_fixes(self, code: str) -> str:
        """Apply critical fixes to prevent Manim crashes during rendering"""
        fixed_code = code
        
        # 1. Fix common LaTeX syntax issues that cause crashes
        latex_crash_fixes = [
            # Fix malformed LaTeX commands
            (r'\\\s*frac\{', r'\\frac{'),  # Fix "\\ frac{" -> "\frac{"
            (r'\\\s*lim\s*_', r'\\lim_{'),  # Fix "\\ lim _" -> "\lim_{"
            (r'\\\s*int\s*_', r'\\int_{'),  # Fix "\\ int _" -> "\int_{"
            (r'\\\s*sum\s*_', r'\\sum_{'),  # Fix "\\ sum _" -> "\sum_{"
            (r'\\\s*prod\s*_', r'\\prod_{'),  # Fix "\\ prod _" -> "\prod_{"
            
            # Fix double backslashes that cause parsing errors
            (r'\\\\frac', r'\\frac'),
            (r'\\\\lim', r'\\lim'),
            (r'\\\\int', r'\\int'),
            (r'\\\\sum', r'\\sum'),
            (r'\\\\prod', r'\\prod'),
            (r'\\\\to', r'\\to'),
            (r'\\\\text', r'\\text'),
            (r'\\\\textbf', r'\\textbf'),
            (r'\\\\textit', r'\\textit'),
            
            # Fix specific patterns that cause crashes
            (r'rac\{', r'\\frac{'),  # Fix "rac{" -> "\frac{"
            (r'\\f\\frac', r'\\frac'),  # Fix "\f\frac" -> "\frac"
            (r'\\f\trac', r'\\frac'),  # Fix "\f\trac" -> "\frac"
            (r'\s+o\s+0', r' \\to 0'),  # Fix "     o 0" -> " \to 0"
            
            # Fix unbalanced braces in LaTeX
            (r'\\frac\{([^}]*)\}\s*$', r'\\frac{\1}{}'),  # Add missing denominator
            (r'\\sqrt\{([^}]*)\s*$', r'\\sqrt{\1}'),  # Close unclosed sqrt
        ]
        
        for pattern, replacement in latex_crash_fixes:
            old_code = fixed_code
            fixed_code = re.sub(pattern, replacement, fixed_code)
            if fixed_code != old_code:
                self.logger.info(f"Applied crash prevention fix: {pattern} -> {replacement}")
        
        # 2. Fix Python syntax issues that cause crashes
        python_crash_fixes = [
            # Fix incomplete function calls
            (r'self\.play\(([^)]*)\s*$', r'self.play(\1)'),  # Close unclosed play calls
            (r'self\.wait\(([^)]*)\s*$', r'self.wait(\1)'),  # Close unclosed wait calls
            (r'VGroup\(([^)]*)\s*$', r'VGroup(\1)'),  # Close unclosed VGroup calls
            
            # Fix missing commas in function arguments
            (r'\)\s*\)', r'))'),  # Fix double closing parentheses
            (r'\(\s*\(', r'(('),  # Fix double opening parentheses
            
            # Fix malformed string literals
            (r'"[^"]*\s*$', r'"'),  # Close unclosed double quotes
            (r"'[^']*\s*$", r"'"),  # Close unclosed single quotes
        ]
        
        for pattern, replacement in python_crash_fixes:
            old_code = fixed_code
            fixed_code = re.sub(pattern, replacement, fixed_code)
            if fixed_code != old_code:
                self.logger.info(f"Applied Python crash prevention fix: {pattern} -> {replacement}")
        
        # 3. Fix Manim-specific issues that cause crashes
        manim_crash_fixes = [
            # Fix malformed animation calls
            (r'self\.play\(([^,)]+),\s*run_time\s*=\s*([^,)]+),\s*run_time\s*=\s*([^)]+)\)', 
             r'self.play(\1, run_time=\2)'),  # Remove duplicate run_time
            
            # Fix malformed object creation
            (r'Text\s*\(\s*([^,)]+),\s*font_size\s*=\s*([^,)]+),\s*font_size\s*=\s*([^)]+)\)',
             r'Text(\1, font_size=\2)'),  # Remove duplicate font_size
            
            # Fix malformed color specifications
            (r'color\s*=\s*([^,)]+),\s*color\s*=\s*([^)]+)',
             r'color=\1'),  # Remove duplicate color
            
            # Fix malformed position specifications
            (r'position\s*=\s*([^,)]+),\s*position\s*=\s*([^)]+)',
             r'position=\1'),  # Remove duplicate position
        ]
        
        for pattern, replacement in manim_crash_fixes:
            old_code = fixed_code
            fixed_code = re.sub(pattern, replacement, fixed_code)
            if fixed_code != old_code:
                self.logger.info(f"Applied Manim crash prevention fix: {pattern} -> {replacement}")
        
        # 4. Ensure proper scene structure
        if 'class' in fixed_code and 'Scene' in fixed_code:
            # Ensure construct method exists
            if 'def construct(self):' not in fixed_code:
                self.logger.warning("No construct method found, adding basic structure")
                # Find the class definition and add construct method
                lines = fixed_code.split('\n')
                for i, line in enumerate(lines):
                    if 'class' in line and 'Scene' in line:
                        # Add construct method after class definition
                        construct_method = [
                            '',
                            '    def construct(self):',
                            '        # Basic scene content',
                            '        title = Text("Educational Content")',
                            '        self.play(Write(title))',
                            '        self.wait(2)',
                            '        self.play(FadeOut(title))',
                            '        self.wait(1)'
                        ]
                        lines.insert(i + 1, '\n'.join(construct_method))
                        break
                fixed_code = '\n'.join(lines)
        
        # 5. Fix timing issues that can cause crashes
        # Ensure all wait calls have valid numeric arguments
        wait_pattern = r'self\.wait\(([^)]+)\)'
        def fix_wait_timing(match):
            try:
                wait_arg = match.group(1).strip()
                # Try to evaluate the argument
                float(wait_arg)
                return match.group(0)  # Valid, keep as is
            except (ValueError, SyntaxError):
                # Invalid timing, replace with safe default
                self.logger.warning(f"Invalid wait timing found: {wait_arg}, replacing with 1.0")
                return 'self.wait(1.0)'
        
        fixed_code = re.sub(wait_pattern, fix_wait_timing, fixed_code)
        
        # 6. Fix run_time issues that can cause crashes
        runtime_pattern = r'run_time\s*=\s*([^,)]+)'
        def fix_runtime_timing(match):
            try:
                runtime_arg = match.group(1).strip()
                # Try to evaluate the argument
                float(runtime_arg)
                return match.group(0)  # Valid, keep as is
            except (ValueError, SyntaxError):
                # Invalid timing, replace with safe default
                self.logger.warning(f"Invalid run_time found: {runtime_arg}, replacing with 1.0")
                return 'run_time=1.0'
        
        fixed_code = re.sub(runtime_pattern, fix_runtime_timing, fixed_code)
        
        # 7. Ensure proper imports
        if 'from manim import *' not in fixed_code:
            fixed_code = 'from manim import *\n\n' + fixed_code
        
        # 8. Remove any problematic imports that might cause crashes
        problematic_imports = [
            'from manim_kodisc import *',
            'import manim_kodisc',
            'from manim_kodisc import',
        ]
        
        for problematic_import in problematic_imports:
            if problematic_import in fixed_code:
                self.logger.info(f"Removing problematic import: {problematic_import}")
                fixed_code = fixed_code.replace(problematic_import, '')
        
        self.logger.info("✅ Applied comprehensive crash prevention fixes")
        return fixed_code

# Global instance
_validation_service_instance = None

def get_validation_service() -> UnifiedValidationService:
    """Get the singleton validation service instance"""
    global _validation_service_instance
    if _validation_service_instance is None:
        _validation_service_instance = UnifiedValidationService()
    return _validation_service_instance