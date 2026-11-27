"""
Code Formatter Service

Handles proper formatting when typing code into editors:
- Detects if target is a code editor (Monaco, CodeMirror, VS Code, etc.)
- Preserves indentation using Tab/spaces appropriately
- Handles multi-line code by splitting and typing with Enter
- Escapes special characters that might trigger shortcuts
"""

import re
import logging
from typing import List, Optional
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class InstructionType(Enum):
    """Type of typing instruction."""
    TEXT = "text"           # Regular text to type
    KEY = "key"             # Single key press (enter, tab, etc.)
    KEY_COMBO = "combo"     # Key combination (cmd+v, ctrl+a, etc.)
    WAIT = "wait"           # Wait for specified ms


@dataclass
class TypeInstruction:
    """A single typing instruction."""
    type: InstructionType
    value: str
    delay_after_ms: int = 50
    interval_ms: int = 30  # For TEXT type, interval between characters


class EditorType(Enum):
    """Detected code editor type."""
    GENERIC = "generic"
    MONACO = "monaco"           # VS Code, GitHub editor
    CODEMIRROR = "codemirror"   # Many web-based editors
    ACE = "ace"                 # Cloud9, etc.
    TEXTAREA = "textarea"       # Plain HTML textarea
    TERMINAL = "terminal"       # Command line
    UNKNOWN = "unknown"


class CodeFormatter:
    """
    Formats code for typing into various editors.
    
    Different editors handle indentation and special characters differently.
    This service generates appropriate typing instructions for each editor type.
    """
    
    # Characters that might trigger shortcuts in some editors
    SPECIAL_CHARS = {
        '(': 'shift+9',
        ')': 'shift+0', 
        '{': 'shift+[',
        '}': 'shift+]',
        '[': '[',
        ']': ']',
        '<': 'shift+,',
        '>': 'shift+.',
        '|': 'shift+\\',
        '\\': '\\',
        '/': '/',
        '"': 'shift+\'',
        "'": "'",
        '`': '`',
        '~': 'shift+`',
    }
    
    def __init__(self):
        self.default_char_interval_ms = 30
        self.code_char_interval_ms = 40  # Slower for code
        self.line_delay_ms = 100
    
    def detect_editor_type(self, screen_analysis: dict) -> EditorType:
        """
        Detect the type of code editor from screen analysis.
        
        Args:
            screen_analysis: Analysis dict from vision service
            
        Returns:
            Detected editor type
        """
        if not screen_analysis:
            return EditorType.UNKNOWN
        
        description = str(screen_analysis.get("description", "")).lower()
        app_context = str(screen_analysis.get("app_context", "")).lower()
        current_state = str(screen_analysis.get("current_state", "")).lower()
        
        combined = f"{description} {app_context} {current_state}"
        
        # Check for specific editors
        if any(x in combined for x in ["vs code", "vscode", "visual studio code"]):
            return EditorType.MONACO
        
        if any(x in combined for x in ["monaco", "github editor", "codepen"]):
            return EditorType.MONACO
        
        if any(x in combined for x in ["codemirror", "replit", "jupyter"]):
            return EditorType.CODEMIRROR
        
        if any(x in combined for x in ["ace editor", "cloud9"]):
            return EditorType.ACE
        
        if any(x in combined for x in ["terminal", "command line", "shell", "bash", "zsh"]):
            return EditorType.TERMINAL
        
        # Check for generic code indicators
        if any(x in combined for x in ["code editor", "ide", "syntax highlight", "line number"]):
            return EditorType.GENERIC
        
        if any(x in combined for x in ["text area", "textarea", "input field"]):
            return EditorType.TEXTAREA
        
        return EditorType.UNKNOWN
    
    def is_code(self, text: str) -> bool:
        """
        Detect if text appears to be code.
        
        Args:
            text: Text to analyze
            
        Returns:
            True if text looks like code
        """
        if not text:
            return False
        
        # Common code indicators
        code_patterns = [
            r'\n\s{2,}',           # Indented lines
            r'^\s*def\s+',         # Python function
            r'^\s*class\s+',       # Class definition
            r'^\s*function\s+',    # JavaScript function
            r'^\s*const\s+',       # JS const
            r'^\s*let\s+',         # JS let
            r'^\s*var\s+',         # JS var
            r'^\s*import\s+',      # Import statement
            r'^\s*from\s+.*import', # Python import
            r'^\s*#include',       # C/C++ include
            r'^\s*public\s+',      # Java/C# public
            r'^\s*private\s+',     # Java/C# private
            r'[{}\[\]();]',        # Common code punctuation
            r'=>',                 # Arrow function
            r'->',                 # Arrow/pointer
            r'::',                 # Scope resolution
            r'^\s*@\w+',           # Decorators/annotations
            r'^\s*#\s*\w+',        # Preprocessor/comments
        ]
        
        for pattern in code_patterns:
            if re.search(pattern, text, re.MULTILINE):
                return True
        
        # Check for multiple lines with consistent indentation
        lines = text.split('\n')
        if len(lines) > 2:
            indented_lines = sum(1 for line in lines if line.startswith(('  ', '\t')))
            if indented_lines >= len(lines) * 0.3:
                return True
        
        return False
    
    def format_for_typing(
        self,
        text: str,
        editor_type: EditorType = EditorType.GENERIC,
        use_clipboard: bool = False
    ) -> List[TypeInstruction]:
        """
        Convert text/code to a list of typing instructions.
        
        Args:
            text: Text or code to type
            editor_type: Type of editor (affects formatting)
            use_clipboard: If True, use paste for long/complex text
            
        Returns:
            List of TypeInstruction to execute
        """
        if not text:
            return []
        
        instructions: List[TypeInstruction] = []
        is_code_text = self.is_code(text)
        
        # For very long text or complex code with special chars, use clipboard
        if use_clipboard or (len(text) > 500 and is_code_text):
            return self._format_with_clipboard(text)
        
        # Check if multi-line
        if '\n' in text:
            return self._format_multiline(text, editor_type, is_code_text)
        
        # Single line - straightforward typing
        return self._format_single_line(text, is_code_text)
    
    def _format_single_line(self, text: str, is_code: bool) -> List[TypeInstruction]:
        """Format a single line of text."""
        interval = self.code_char_interval_ms if is_code else self.default_char_interval_ms
        
        # Check if text is ASCII (can use typewrite)
        if text.isascii() and not any(c in text for c in '\t'):
            return [TypeInstruction(
                type=InstructionType.TEXT,
                value=text,
                interval_ms=interval,
                delay_after_ms=50
            )]
        
        # Non-ASCII or has tabs - use clipboard
        return self._format_with_clipboard(text)
    
    def _format_multiline(
        self,
        text: str,
        editor_type: EditorType,
        is_code: bool
    ) -> List[TypeInstruction]:
        """Format multi-line text/code."""
        instructions: List[TypeInstruction] = []
        lines = text.split('\n')
        interval = self.code_char_interval_ms if is_code else self.default_char_interval_ms
        
        for i, line in enumerate(lines):
            if i > 0:
                # Add Enter key for new line
                instructions.append(TypeInstruction(
                    type=InstructionType.KEY,
                    value="return",
                    delay_after_ms=self.line_delay_ms
                ))
            
            if not line:
                continue
            
            # Handle indentation
            stripped = line.lstrip()
            leading_ws = line[:len(line) - len(stripped)]
            
            if leading_ws:
                # Determine indentation method
                if '\t' in leading_ws:
                    # Use Tab key for tabs
                    tab_count = leading_ws.count('\t')
                    for _ in range(tab_count):
                        instructions.append(TypeInstruction(
                            type=InstructionType.KEY,
                            value="tab",
                            delay_after_ms=30
                        ))
                else:
                    # Type spaces for space indentation
                    instructions.append(TypeInstruction(
                        type=InstructionType.TEXT,
                        value=leading_ws,
                        interval_ms=10,  # Fast for spaces
                        delay_after_ms=20
                    ))
            
            # Type the actual content
            if stripped:
                if stripped.isascii():
                    instructions.append(TypeInstruction(
                        type=InstructionType.TEXT,
                        value=stripped,
                        interval_ms=interval,
                        delay_after_ms=30
                    ))
                else:
                    # Non-ASCII - need clipboard for this line
                    instructions.extend(self._format_with_clipboard(stripped))
        
        return instructions
    
    def _format_with_clipboard(self, text: str) -> List[TypeInstruction]:
        """Format text to be pasted via clipboard."""
        # This will be handled specially by the executor
        return [
            TypeInstruction(
                type=InstructionType.TEXT,
                value=text,
                delay_after_ms=100,
                interval_ms=-1  # Special flag indicating clipboard paste
            )
        ]
    
    def estimate_typing_time_ms(self, instructions: List[TypeInstruction]) -> int:
        """Estimate how long it will take to execute the instructions."""
        total_ms = 0
        
        for inst in instructions:
            if inst.type == InstructionType.TEXT:
                if inst.interval_ms < 0:
                    # Clipboard paste
                    total_ms += 200
                else:
                    total_ms += len(inst.value) * inst.interval_ms
            elif inst.type == InstructionType.KEY:
                total_ms += 50
            elif inst.type == InstructionType.KEY_COMBO:
                total_ms += 100
            elif inst.type == InstructionType.WAIT:
                total_ms += int(inst.value)
            
            total_ms += inst.delay_after_ms
        
        return total_ms


# Singleton
_formatter: Optional[CodeFormatter] = None


def get_code_formatter() -> CodeFormatter:
    """Get or create the code formatter singleton."""
    global _formatter
    if _formatter is None:
        _formatter = CodeFormatter()
    return _formatter
