"""
Shared code sanitization utilities for Manim code generation.

This module contains all the code sanitization functions used across the backend
to clean up LLM-generated Manim code and fix common issues.
"""

import re
import logging

logger = logging.getLogger(__name__)


def strip_code_fences(src: str) -> str:
    """Remove markdown code fences from code strings."""
    try:
        s = (src or "").strip()
        if s.startswith("```"):
            s = s.split("\n", 1)[1] if "\n" in s else s
            if s.endswith("```"):
                s = s.rsplit("\n", 1)[0]
        if s.lower().startswith("python\n"):
            s = s.split("\n", 1)[1]
        return s.strip()
    except Exception:
        return src or ""


def normalize_color_constants(code: str) -> str:
    """Replace non-standard Manim color constants with safe equivalents."""
    try:
        replacements = {
            r"\bLIGHT_BLUE\b": "'#ADD8E6'",
            r"\bDARK_BLUE\b": "'#00008B'",
            r"\bLIGHT_BROWN\b": "'#A0522D'",
            r"\bLIGHT\s*GRAY\b": "GREY_B",
            r"\bLIGHT\s*GREY\b": "GREY_B",
            r"\bLIGHT_GREEN\b": "'#90EE90'",
            r"\bDARK_RED\b": "'#8B0000'",
            r"\bDARK_GREEN\b": "'#006400'",
            r"\bDARK_PURPLE\b": "'#301934'",
            r"\bDARK_ORANGE\b": "'#FF8C00'",
        }
        s = code
        for pat, val in replacements.items():
            s = re.sub(pat, val, s)
        return s
    except Exception:
        return code


def fix_assignment_in_condition(code: str) -> str:
    """Convert accidental assignments in conditions to comparisons (if a = b -> if a == b)."""
    if not code:
        return code
    try:
        lines = code.splitlines()
        out = []
        for ln in lines:
            stripped = ln.lstrip()
            leading = ln[: len(ln) - len(stripped)]
            lowered = stripped.lower()
            
            if (lowered.startswith("if ") or lowered.startswith("elif ") or lowered.startswith("while ")) and ":" in stripped:
                head, tail = stripped.split(":", 1)
                parts = head.split(None, 1)
                if len(parts) == 2:
                    kw, cond = parts[0], parts[1]
                    new_cond_chars = []
                    i = 0
                    in_str = False
                    str_ch = ''
                    
                    while i < len(cond):
                        ch = cond[i]
                        if not in_str:
                            if ch in ('"', "'"):
                                in_str = True
                                str_ch = ch
                                new_cond_chars.append(ch)
                                i += 1
                                continue
                            if ch == '#':
                                new_cond_chars.append(cond[i:])
                                break
                            if ch == '=':
                                if i + 1 < len(cond) and cond[i + 1] in '=!':
                                    new_cond_chars.append(ch)
                                elif i > 0 and cond[i - 1] in '<>:!':
                                    new_cond_chars.append(ch)
                                else:
                                    new_cond_chars.append('==')
                                i += 1
                                continue
                        else:
                            if ch == str_ch and (i == 0 or cond[i - 1] != '\\'):
                                in_str = False
                                str_ch = ''
                        
                        new_cond_chars.append(ch)
                        i += 1
                    
                    new_cond = ''.join(new_cond_chars)
                    out.append(f"{leading}{kw} {new_cond}:{tail}")
                    continue
            out.append(ln)
        return '\n'.join(out)
    except Exception:
        return code


def auto_balance_brackets(text: str) -> str:
    """Auto-balance brackets, parentheses, and braces in code."""
    try:
        src = text or ""
        out_chars = []
        stack = []
        pairs = {"(": ")", "[": "]", "{": "}"}
        opens = set(pairs.keys())
        closes = {v: k for k, v in pairs.items()}
        in_string = False
        string_char = ''
        in_comment = False
        
        k = 0
        while k < len(src):
            ch = src[k]
            
            if in_comment:
                out_chars.append(ch)
                if ch == "\n":
                    in_comment = False
                k += 1
                continue
                
            if in_string:
                out_chars.append(ch)
                if ch == string_char and (k == 0 or src[k-1] != "\\"):
                    in_string = False
                    string_char = ''
                k += 1
                continue
                
            if ch == '#':
                in_comment = True
                out_chars.append(ch)
                k += 1
                continue
                
            if ch in ('"', "'"):
                in_string = True
                string_char = ch
                out_chars.append(ch)
                k += 1
                continue
                
            if ch in opens:
                stack.append(ch)
                out_chars.append(ch)
                k += 1
                continue
                
            if ch in closes:
                if stack and stack[-1] == closes[ch]:
                    stack.pop()
                    out_chars.append(ch)
                k += 1
                continue
                
            out_chars.append(ch)
            k += 1
            
        while stack:
            op = stack.pop()
            out_chars.append(pairs.get(op, ''))
            
        return ''.join(out_chars)
    except Exception:
        return text or ""


def fix_duplicate_parameters(code: str) -> str:
    """Remove duplicate parameter assignments from function calls."""
    if not code:
        return code
        
    try:
        def parse_params(params_str):
            """Parse comma-separated parameters respecting nested structures."""
            params = []
            current_param = ""
            paren_depth = 0
            bracket_depth = 0
            brace_depth = 0
            in_string = False
            string_char = None
            
            for char in params_str:
                if not in_string:
                    if char in ['"', "'"]:
                        in_string = True
                        string_char = char
                    elif char == '(':
                        paren_depth += 1
                    elif char == ')':
                        paren_depth -= 1
                    elif char == '[':
                        bracket_depth += 1
                    elif char == ']':
                        bracket_depth -= 1
                    elif char == '{':
                        brace_depth += 1
                    elif char == '}':
                        brace_depth -= 1
                    elif char == ',' and paren_depth == 0 and bracket_depth == 0 and brace_depth == 0:
                        if current_param.strip():
                            params.append(current_param.strip())
                        current_param = ""
                        continue
                else:
                    if char == string_char:
                        in_string = False
                        string_char = None
                
                current_param += char
            
            if current_param.strip():
                params.append(current_param.strip())
            
            return params
        
        def fix_params_in_call(match):
            func_name = match.group(1)
            params_str = match.group(2)
            
            if not params_str.strip():
                return match.group(0)
            
            params = parse_params(params_str)
            
            # Remove duplicates (keep first occurrence)
            seen_params = set()
            unique_params = []
            
            for param in params:
                if '=' in param:
                    param_name = param.split('=')[0].strip()
                    if param_name not in seen_params:
                        seen_params.add(param_name)
                        unique_params.append(param)
                else:
                    unique_params.append(param)
            
            return f"{func_name}({', '.join(unique_params)})"
        
        func_call_pattern = r'(\w+)\s*\(([^)]*)\)'
        return re.sub(func_call_pattern, fix_params_in_call, code)
        
    except Exception:
        return code


def fix_camera_animation_api(code: str) -> str:
    """Rewrite deprecated camera animation calls to compatible form."""
    try:
        s = code or ""
        s = re.sub(r"\bself\s*\.\s*camera\s*\.\s*animate\b", "self.camera.frame.animate", s)
        return s
    except Exception:
        return code

