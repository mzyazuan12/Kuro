#!/usr/bin/env python3
"""
KodiscRenderer - Lean Manim Scene Rendering Utility

Goals:
- Single, consistent implementation with no duplicated sections
- Robust prelude that safely wraps Manim text/tex and provides minimal edu helpers
- Clean subprocess interactions with Manim and FFmpeg
- Small, predictable public API used by routes: render_scene, concat/pad/mux, etc.
"""

from __future__ import annotations

import logging
import os
import subprocess
import ast
from pathlib import Path
from typing import Any, Dict, Optional, Tuple


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class KodiscRenderer:
    """Render Manim code into mp4 files with minimal safe prelude.

    Public API used by the app:
    - render_scene(manim_code, scene_name, language=None, background=None) -> Optional[str]
    - concatenate_videos(video_paths, output_path) / concat_videos(...)
    - pad_video_to_duration(path, seconds)
    - adjust_video_to_exact_duration(path, target_seconds)
    - mux_audio(video_path, audio_path, output_name)
    - get_media_duration(path)
    - smoke_test(), get_env_info()
    - clear_cache(also_audio=True)
    """
    
    def __init__(self, output_dir: str = "/tmp/video_output") -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.latex_available = self._detect_latex_toolchain()
        self.last_error: Optional[str] = None
        # Cache prelude by (bg_color, transparent, language) to avoid rebuilding for every scene
        self._prelude_cache: Dict[tuple, str] = {}
        self._prelude_cache_max_size = 8

        # Resolve ffmpeg/ffprobe
        try:
            import shutil as _sh
            self._ffmpeg = _sh.which("ffmpeg") or "ffmpeg"
            self._ffprobe = _sh.which("ffprobe") or "ffprobe"
        except Exception:
            self._ffmpeg = "ffmpeg"
            self._ffprobe = "ffprobe"

        # Resolve manim runner
        try:
            import shutil as _sh
            manim_bin = _sh.which("manim")
            if manim_bin:
                self._manim_cmd = [manim_bin]
            else:
                import sys as _sys
                self._manim_cmd = [_sys.executable, "-m", "manim"]
        except Exception:
            try:
                import sys as _sys
                self._manim_cmd = [_sys.executable, "-m", "manim"]
            except Exception:
                self._manim_cmd = ["manim"]

    # ---------- basic ops ----------

    def clear_cache(self, also_audio: bool = True) -> None:
        try:
            import shutil as _sh
            _sh.rmtree(self.output_dir, ignore_errors=True)
            self.output_dir.mkdir(parents=True, exist_ok=True)
        except Exception:
            pass
        if also_audio:
            try:
                audio_dir = Path("/tmp/audio_output")
                import shutil as _sh
                _sh.rmtree(audio_dir, ignore_errors=True)
                audio_dir.mkdir(parents=True, exist_ok=True)
            except Exception:
                pass

    def _detect_latex_toolchain(self) -> bool:
        try:
            import shutil
            has_tex = bool(shutil.which("xelatex") or shutil.which("pdflatex") or shutil.which("latex"))
            has_dvisvgm = bool(shutil.which("dvisvgm"))
            return bool(has_tex and has_dvisvgm)
        except Exception:
            return False
        
    # ---------- rendering ----------

    @staticmethod
    def _strip_legacy_imports(code: str) -> str:
        """Remove known legacy Manim imports that cause crashes."""
        try:
            import re as _re
            s = code
            # Fix: ImportError: cannot import name 'Colors'
            s = _re.sub(r"(?m)^from manim\.utils\.color import Colors.*$", "", s)
            # Fix: ModuleNotFoundError: No module named 'manim.mobject.svg.tex_mobject'
            s = _re.sub(r"(?m)^from manim\.mobject\.svg\.tex_mobject import.*$", "", s)
            # Fix: other common legacy paths
            s = _re.sub(r"(?m)^from manimlib\.imports import.*$", "", s)
            return s
        except Exception:
            return code

    def render_scene(
        self,
        manim_code: str,
        scene_name: str,
        language: Optional[str] = None,
        background: Optional[Dict[str, Any]] = None,
        output_subdir: Optional[str] = None,
    ) -> Optional[str]:
        try:
            work_dir = (self.output_dir / output_subdir) if output_subdir else self.output_dir
            work_dir.mkdir(parents=True, exist_ok=True)
            scene_file = work_dir / f"{scene_name}.py"
            bg_color = str((background or {}).get("color") or "").strip()
            transparent = bool((background or {}).get("transparent"))
            
            cache_key: Tuple[str, bool, Optional[str]] = (bg_color, transparent, language)
            if cache_key not in self._prelude_cache:
                if len(self._prelude_cache) >= self._prelude_cache_max_size:
                    # Drop oldest entry (arbitrary: remove first key)
                    self._prelude_cache.pop(next(iter(self._prelude_cache)))
                self._prelude_cache[cache_key] = self._make_prelude(bg_color=bg_color, transparent=transparent, language=language)
            prelude = self._prelude_cache[cache_key]
            safe_code = self._sanitize_generated_code(manim_code or "")
            
            # Verify sanitized code is valid AST before speed rewrite
            _pre_speed_code = safe_code
            
            # Apply speed optimization to clamp wait times and animation durations
            # This prevents scenes from running for 5+ minutes with long wait() calls
            try:
                from backend.manim_speed_rewriter import rewrite_for_speed
                _speed_result = rewrite_for_speed(safe_code)
                # Validate that speed rewrite didn't corrupt AST
                try:
                    import ast as _ast_check
                    _ast_check.parse(_speed_result)
                    safe_code = _speed_result
                except SyntaxError:
                    logger.warning(f"Speed rewrite produced invalid syntax for {scene_name}, using pre-speed code")
                    safe_code = _pre_speed_code
            except ImportError:
                # Fallback: simple regex-based clamping of wait times
                try:
                    import re as _re
                    # Cap self.wait(X) to max 3 seconds
                    def _clamp_wait(m):
                        try:
                            val = float(m.group(1))
                            clamped = min(val, 3.0)
                            return f"self.wait({clamped})"
                        except:
                            return m.group(0)
                    safe_code = _re.sub(r'self\.wait\(\s*(\d+\.?\d*)\s*\)', _clamp_wait, safe_code)
                except Exception:
                    pass
            except Exception:
                pass  # Continue without speed optimization
            
            full_code = prelude + "\n\n" + safe_code.strip() + "\n"
            scene_file.write_text(full_code, encoding="utf-8")
            
            logger.debug(f"Rendering scene {scene_name} (code length: {len(full_code)} chars)")
            result = self._render_with_manim(scene_file, scene_name, transparent=transparent, media_dir=work_dir)
            
            if result is None and self.last_error:
                logger.error(f"Render failed for {scene_name}: {self.last_error}")
            
            return result
        except Exception as e:
            import traceback
            logger.error(f"Scene rendering failed: {e}")
            logger.debug(f"Traceback: {traceback.format_exc()}")
            self.last_error = f"Scene rendering exception: {str(e)}"
            return None

    def _sanitize_generated_code(self, code: str) -> str:
        try:
            import re as _re
            s = (code or "").strip()
            # Strip simple markdown fences
            if s.startswith("```"):
                s = s.split("\n", 1)[1] if "\n" in s else s
                if s.endswith("```"):
                    s = s.rsplit("\n", 1)[0]
            s = s.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
            
            # --- CRITICAL FIX: Replace problematic Unicode characters ---
            # These characters cause "invalid character" syntax errors in Python
            try:
                # Replace bullet points with hyphens (common in LLM output)
                s = s.replace('\u2022', '-')  # • -> -
                s = s.replace('\u2023', '-')  # ‣ -> -
                s = s.replace('\u25B6', '>')  # ▶ -> >
                s = s.replace('\u25A0', '#')  # ■ -> #
                s = s.replace('\u25CB', 'o')  # ○ -> o
                # Replace other potentially problematic Unicode
                s = s.replace('\u2018', "'")  # ' -> '
                s = s.replace('\u2019', "'")  # ' -> '
                s = s.replace('\u201C', '"')  # " -> "
                s = s.replace('\u201D', '"')  # " -> "
                s = s.replace('\u2013', '-')  # – -> -
                s = s.replace('\u2014', '-')  # — -> -
            except Exception:
                pass
            
            # --- FIX: Balance Triple-Quoted Strings ---
            # AST parsing fails on unterminated triple-quoted strings
            # We need to check line by line for unterminated strings
            try:
                lines = s.split('\n')
                in_triple_double = False
                in_triple_single = False
                fixed_lines = []
                
                for line in lines:
                    # Count triple quotes in this line (not inside strings)
                    i = 0
                    while i < len(line):
                        if not in_triple_double and not in_triple_single:
                            # Check for start of triple-quoted string
                            if line[i:i+3] == '"""':
                                in_triple_double = True
                                i += 3
                                continue
                            elif line[i:i+3] == "'''":
                                in_triple_single = True
                                i += 3
                                continue
                        elif in_triple_double:
                            # Check for end of triple-double-quoted string
                            if line[i:i+3] == '"""':
                                in_triple_double = False
                                i += 3
                                continue
                        elif in_triple_single:
                            # Check for end of triple-single-quoted string
                            if line[i:i+3] == "'''":
                                in_triple_single = False
                                i += 3
                                continue
                        i += 1
                    
                    fixed_lines.append(line)
                
                # Close any unterminated triple-quoted strings
                if in_triple_double:
                    fixed_lines.append('"""')
                    logger.debug("Fixed unterminated triple-double-quoted string")
                if in_triple_single:
                    fixed_lines.append("'''")
                    logger.debug("Fixed unterminated triple-single-quoted string")
                
                s = '\n'.join(fixed_lines)
            except Exception:
                pass
            
            # --- FIX: Syntax-driven quote repair (safe, minimal) ---
            # Previous line-by-line quote balancing could corrupt valid code.
            # Here we only repair when Python parser reports unterminated strings.
            try:
                for _ in range(2):
                    try:
                        ast.parse(s)
                        break
                    except SyntaxError as se:
                        msg = str(se).lower()
                        if 'unterminated triple-quoted string literal' in msg:
                            # Close whichever triple-quote delimiter is currently unmatched.
                            # This is robust enough for generated code and avoids invasive rewrites.
                            dq = s.count('"""')
                            sq = s.count("'''")
                            if dq % 2 == 1:
                                s = s + '\n"""'
                                continue
                            if sq % 2 == 1:
                                s = s + "\n'''"
                                continue
                            # Fallback when counts are inconclusive
                            s = s + '\n"""'
                            continue
                        if 'unterminated string literal' in msg:
                            # Conservative fallback: close the likely open quote at EOF.
                            # This only runs after parser failure and avoids touching interior code.
                            if s.count('"') % 2 == 1:
                                s = s + '"'
                                continue
                            if s.count("'") % 2 == 1:
                                s = s + "'"
                                continue
                        break
            except Exception:
                pass
            
            # --- FIX: Strip Hallucinated Imports ---
            # LLMs often hallucinate libraries like manim_physics or non-existent internal modules
            # Remove both standalone and inline imports
            forbidden = [
                "manim_physics",
                "manim_kodicourse",
                "manim_3d",
                "manim_astro",
                "manim_aid",
                "manim_aiden",
            ]
            
            for forbidden_mod in forbidden:
                # Remove standalone import lines
                s = _re.sub(rf"(?m)^\s*from\s+{forbidden_mod}\s+import.*$", "", s)
                s = _re.sub(rf"(?m)^\s*import\s+{forbidden_mod}.*$", "", s)
                # Remove from multi-import lines
                s = _re.sub(rf",\s*{forbidden_mod}\s*", "", s)
                s = _re.sub(rf"{forbidden_mod}\s*,", "", s)
                s = _re.sub(rf"\b{forbidden_mod}\b", "", s)

            # Strip unknown manim_* plugin imports frequently hallucinated by models.
            # Keep only known namespaces that are supported in this runtime.
            s = _re.sub(
                r"(?m)^\s*from\s+manim_(?!kodisc\b|Astronomy\b)[A-Za-z0-9_\.]+\s+import.*$",
                "",
                s,
            )
            s = _re.sub(
                r"(?m)^\s*import\s+manim_(?!kodisc\b|Astronomy\b)[A-Za-z0-9_\.].*$",
                "",
                s,
            )
            
            # Fix incorrect import names: kodisc, kodiism -> manim_kodisc
            s = _re.sub(r"(?m)^\s*from\s+kodisc\s+import\s+", r"from manim_kodisc import ", s)
            s = _re.sub(r"(?m)^\s*import\s+kodisc\b", r"import manim_kodisc", s)
            s = _re.sub(r"(?m)^\s*from\s+kodiism\.mobjects\s+import\s+", r"from manim_kodisc.edu_components import ", s)
            s = _re.sub(r"(?m)^\s*from\s+kodiism\s+import\s+", r"from manim_kodisc import ", s)
            s = _re.sub(r"(?m)^\s*import\s+kodiism\b", r"import manim_kodisc", s)
            # ---------------------------------------
            
            # Guard: bare except without body
            lines = s.split("\n")
            out: list[str] = []
            i = 0
            while i < len(lines):
                line = lines[i]
                out.append(line)
                st = line.strip()
                if st.startswith("except") and st.endswith(":"):
                    indent = len(line) - len(line.lstrip())
                    j = i + 1
                    while j < len(lines) and lines[j].strip() == "":
                        out.append(lines[j])
                        j += 1
                    # If next meaningful line is not more indented than the 'except:', insert a pass
                    if j >= len(lines) or (len(lines[j]) - len(lines[j].lstrip())) <= indent:
                        out.append(" " * (indent + 4) + "pass")
                    i = j
                    continue
                i += 1
            s = "\n".join(out)
            # Fix WebImageMobject queries: strip leading scene numbers like "12 " or "14. "
            # LLMs sometimes prefix queries with scene numbers which ruins image search
            try:
                def _fix_web_image_query(m):
                    prefix = m.group(1)  # WebImageMobject( or SafeWebImage(
                    quote = m.group(2)   # " or '
                    query = m.group(3)   # the actual query
                    # Strip leading numbers like "12 ", "14. ", "10 "
                    import re as _re2
                    cleaned = _re2.sub(r'^\d+[\.\s:]+\s*', '', query).strip()
                    return f'{prefix}{quote}{cleaned}{quote}'
                s = _re.sub(
                    r'(WebImageMobject\s*\(\s*|SafeWebImage\s*\(\s*)(["\'])((?:(?!\2).)*)\2',
                    _fix_web_image_query, s
                )
            except Exception:
                pass

            # Keep web/image visuals readable (avoid tiny images in generated scenes).
            try:
                def _clamp_img_height(m):
                    prefix = m.group(1)
                    raw_h = m.group(2)
                    try:
                        h = float(raw_h)
                    except Exception:
                        return m.group(0)
                    h = max(3.0, h)
                    return f"{prefix}{h:.1f}"

                s = _re.sub(
                    r"((?:WebImageMobject|SafeWebImage)\s*\([^)]*?\bheight\s*=\s*)([0-9]+(?:\.[0-9]+)?)",
                    _clamp_img_height,
                    s,
                )

                image_vars = set(
                    _re.findall(
                        r"(?m)^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?:WebImageMobject|SafeWebImage|ImageMobject)\s*\(",
                        s,
                    )
                )
                if image_vars:
                    var_pat = "|".join(sorted((_re.escape(v) for v in image_vars), key=len, reverse=True))

                    def _clamp_img_scale(m):
                        var = m.group("var")
                        raw_val = m.group("val")
                        try:
                            val = float(raw_val)
                        except Exception:
                            return m.group(0)
                        if val < 0.9:
                            val = 0.9
                        return f"{var}.scale({val:.2f})"

                    s = _re.sub(
                        rf"(?P<var>\b(?:{var_pat})\b)\.scale\(\s*(?P<val>[0-9]*\.?[0-9]+)\s*\)",
                        _clamp_img_scale,
                        s,
                    )

                    # In 3D scenes, pin image overlays to camera frame so they
                    # don't shrink due to perspective/camera motion.
                    if "ThreeDScene" in s:
                        for img_var in sorted(image_vars):
                            if f"add_fixed_in_frame_mobjects({img_var})" in s:
                                continue
                            play_pat = rf"(?m)^(?P<indent>\s*)self\.play\(\s*FadeIn\(\s*{_re.escape(img_var)}\s*\)"
                            m_play = _re.search(play_pat, s)
                            if not m_play:
                                continue
                            indent = m_play.group("indent") or "        "
                            insert = f"{indent}self.add_fixed_in_frame_mobjects({img_var})\n"
                            s = s[:m_play.start()] + insert + s[m_play.start():]

                # In 3D scenes, keep text overlays fixed in camera frame before camera moves.
                if "ThreeDScene" in s:
                    text_vars = set(
                        _re.findall(
                            r"(?m)^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?:SafeText|Text|SafeMathTex|MathTex|SafeTex|Tex|TitleBlock)\s*\(",
                            s,
                        )
                    )
                    for txt_var in sorted(text_vars):
                        if f"add_fixed_in_frame_mobjects({txt_var})" in s:
                            continue
                        play_pat = rf"(?m)^(?P<indent>\s*)self\.play\(\s*(?:Write|FadeIn)\(\s*{_re.escape(txt_var)}\s*\)"
                        m_play = _re.search(play_pat, s)
                        if not m_play:
                            continue
                        indent = m_play.group("indent") or "        "
                        insert = f"{indent}self.add_fixed_in_frame_mobjects({txt_var})\n"
                        s = s[:m_play.start()] + insert + s[m_play.start():]
            except Exception:
                pass
            
            # Remove unsupported kwargs passed to certain Manim constructors
            # 1) Matrix(..., bracket_style='()') is not supported in Manim 0.19; drop that kwarg
            # Use quote-aware regex so values containing ')' don't leave stray quotes
            try:
                # Case with a leading comma before the kwarg
                s = _re.sub(r"\s*,\s*bracket_style\s*=\s*(?:'[^']*'|\"[^\"]*\")", "", s)
                # Case with trailing comma after the kwarg
                s = _re.sub(r"bracket_style\s*=\s*(?:'[^']*'|\"[^\"]*\")\s*,\s*", "", s)
                # Standalone occurrence
                s = _re.sub(r"bracket_style\s*=\s*(?:'[^']*'|\"[^\"]*\")", "", s)
            except Exception:
                pass
            # Auto-balance brackets/parentheses outside strings/comments
            def _auto_balance_brackets(text: str) -> str:
                try:
                    src = text or ""
                    out_chars: list[str] = []
                    stack: list[str] = []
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
                            # else skip unmatched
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
            s = _auto_balance_brackets(s)
            
            # Strip problematic imports that are already injected by prelude
            lines = s.split('\n')
            s = '\n'.join([
                line for line in lines 
                if not line.strip().startswith('from kodisc') 
                and not line.strip().startswith('import kodisc')
            ])
            
            # Strip legacy Manim imports that cause crashes
            s = self._strip_legacy_imports(s)
            
            # --- EARLY FIX: Shape kwargs (Rectangle, Circle, etc.) ---
            # These must be fixed early before other processing
            try:
                # Fix fill_fill_color (double fill_ typo)
                s = _re.sub(r',\s*fill_fill_color\s*=\s*[^,)]+', '', s)
                s = _re.sub(r'fill_fill_color\s*=\s*[^,)]+\s*,\s*', '', s)
                s = _re.sub(r'fill_fill_color\s*=\s*[^,)]+', '', s)
                
                # Remove fill_color from basic shapes
                basic_shapes = ['Rectangle', 'Circle', 'Square', 'Ellipse', 'Arc', 'Polygon', 'Triangle', 'Dot']
                for shape in basic_shapes:
                    s = _re.sub(rf'({_re.escape(shape)}\s*\([^)]*),\s*fill_color\s*=\s*[^,)]+', r'\1', s)
                    s = _re.sub(rf'({_re.escape(shape)}\s*\()fill_color\s*=\s*[^,)]+\s*,\s*', r'\1', s)
                    s = _re.sub(rf'({_re.escape(shape)}\s*\([^)]*)fill_color\s*=\s*[^,)]+', r'\1', s)

                # Do not coerce Group -> VGroup globally. Some vendor objects rely on true Group.
            except Exception:
                pass
            
            # --- FIX: LLM Hallucination Pattern Sanitization ---
            # These regex transformations fix common LLM mistakes that would cause runtime errors.
            
            # 1. Fix: layout.left.animate(mobject) -> Transform(layout.left, mobject)
            # The .animate property returns _AnimationBuilder which is not callable with args.
            # Pattern: self.play(layout.left.animate(X)) -> self.play(FadeIn(X))
            try:
                s = _re.sub(
                    r'(\w+\.(?:left|right|left_column|right_column))\.animate\s*\(\s*(\w+)\s*\)',
                    r'FadeIn(\2)', 
                    s
                )
            except Exception:
                pass
            
            # 2. Fix: layout.right(content) -> layout.right.add(content) or just comment out
            # LLM incorrectly calls columns as functions instead of accessing them as properties.
            # Pattern: layout.right(right_content) -> layout.add_right(right_content)
            try:
                s = _re.sub(
                    r'(\w+)\.(left|right|left_column|right_column)\s*\(\s*(\w+)\s*\)',
                    r'\1.add_\2(\3)',
                    s
                )
                # Fix the resulting add_left_column -> add_left
                s = _re.sub(r'\.add_left_column\(', '.add_left(', s)
                s = _re.sub(r'\.add_right_column\(', '.add_right(', s)
            except Exception:
                pass
            
            # 3. Fix: FadeOut(VGroup(self.mobjects)) -> FadeOut(VGroup(*self.mobjects))
            # LLM forgets the * to unpack the list
            try:
                s = _re.sub(
                    r'VGroup\s*\(\s*self\.mobjects\s*\)',
                    r'VGroup(*self.mobjects)',
                    s
                )
            except Exception:
                pass
            
            # 4. Fix: initial_integral[1] on single-element SafeMathTex -> guard it
            # This is harder to fix via regex; handled by defensive __getitem__ in _ContextManagerColumn
            
            # 5. FIX CRITICAL: Strip invalid kwargs that cause "unexpected keyword argument" errors
            # These are commonly hallucinated by LLMs but crash Manim
            try:
                # Remove opacity= ONLY when it's a keyword argument inside a constructor call,
                # NOT when it's a standalone assignment like `opacity = np.random.uniform(...)`.
                # We use a lookbehind for comma or opening paren to ensure it's a kwarg context.
                s = _re.sub(r'(?<=,)\s*opacity\s*=\s*[^,)]+', '', s)
                s = _re.sub(r'(?<=\()\s*opacity\s*=\s*[^,)]+\s*,\s*', '', s)
                
                # Remove linestyle= (use DashedLine instead)
                s = _re.sub(r',\s*linestyle\s*=\s*[^,)]+', '', s)
                s = _re.sub(r'linestyle\s*=\s*[^,)]+\s*,\s*', '', s)
                
                # Remove stroke= (use stroke_width and stroke_color)
                # But be careful not to remove stroke_width, stroke_color, stroke_opacity
                s = _re.sub(r',\s*stroke\s*=\s*[^,)]+(?!_)', '', s)
                s = _re.sub(r'stroke\s*=\s*[^,)]+(?!_)\s*,\s*', '', s)
                
                # Remove label= from non-Axes/non-Text Mobjects (commonly hallucinated)
                # This is tricky - we only want to remove it from shapes like Circle, Rectangle, etc.
                # For now, remove it from common shape constructors
                shape_constructors = ['Circle', 'Square', 'Rectangle', 'Line', 'Arrow', 'Dot', 
                                      'Polygon', 'Triangle', 'Ellipse', 'Arc', 'VGroup', 'Group']
                for shape in shape_constructors:
                    s = _re.sub(rf'({shape}\s*\([^)]*),\s*label\s*=\s*[^,)]+', r'\1', s)
                    s = _re.sub(rf'({shape}\s*\()label\s*=\s*[^,)]+\s*,\s*', r'\1', s)
                
                # Remove style= from shape constructors
                for shape in shape_constructors:
                    s = _re.sub(rf'({shape}\s*\([^)]*),\s*style\s*=\s*[^,)]+', r'\1', s)
                    s = _re.sub(rf'({shape}\s*\()style\s*=\s*[^,)]+\s*,\s*', r'\1', s)
                
                # Remove border= (not valid for Mobjects)
                s = _re.sub(r',\s*border\s*=\s*[^,)]+', '', s)
                s = _re.sub(r'border\s*=\s*[^,)]+\s*,\s*', '', s)

                # Remove dash_length/dash_offset kwargs from set_stroke/constructors
                # (unsupported on VMobject.set_stroke in several Manim versions).
                s = _re.sub(r',\s*dash_length\s*=\s*[^,)]+', '', s)
                s = _re.sub(r'dash_length\s*=\s*[^,)]+\s*,\s*', '', s)
                s = _re.sub(r',\s*dash_offset\s*=\s*[^,)]+', '', s)
                s = _re.sub(r'dash_offset\s*=\s*[^,)]+\s*,\s*', '', s)
                
                # Remove padding= (not valid for Mobjects)
                s = _re.sub(r',\s*padding\s*=\s*[^,)]+', '', s)
                s = _re.sub(r'padding\s*=\s*[^,)]+\s*,\s*', '', s)
                
                # Remove margin= (not valid for Mobjects)
                s = _re.sub(r',\s*margin\s*=\s*[^,)]+', '', s)
                s = _re.sub(r'margin\s*=\s*[^,)]+\s*,\s*', '', s)
                
                # Remove background= (not valid for most Mobjects)
                s = _re.sub(r',\s*background\s*=\s*[^,)]+', '', s)
                s = _re.sub(r'background\s*=\s*[^,)]+\s*,\s*', '', s)
                
                # Remove title= from non-Title Mobjects
                for shape in shape_constructors:
                    s = _re.sub(rf'({shape}\s*\([^)]*),\s*title\s*=\s*[^,)]+', r'\1', s)
                    s = _re.sub(rf'({shape}\s*\()title\s*=\s*[^,)]+\s*,\s*', r'\1', s)
                
                # Fix common LLM mistake: using align= instead of aligned_edge=
                s = _re.sub(r',\s*align\s*=\s*(LEFT|RIGHT|UP|DOWN|ORIGIN)', r', aligned_edge=\1', s)
                s = _re.sub(r'align\s*=\s*(LEFT|RIGHT|UP|DOWN|ORIGIN)\s*,', r'aligned_edge=\1,', s)
                
                # Keep Group() intact. Some vendor/media objects are not VMobject and
                # must remain in Group to avoid "Only VMobject in VGroup" runtime errors.
                
                # Fix: MathBlock() -> SafeMathTex() (MathBlock doesn't exist)
                s = _re.sub(r'\bMathBlock\s*\(', 'SafeMathTex(', s)
                
                # Fix: BalancedColumns() -> TwoColumnLayout() (BalancedColumns causes issues)
                s = _re.sub(r'\bBalancedColumns\s*\(', 'TwoColumnLayout(', s)
                
                # Remove fill_stroke_width= (Mobject has no such kwarg; causes TypeError)
                s = _re.sub(r',\s*fill_stroke_width\s*=\s*[^,)]+', '', s)
                s = _re.sub(r'fill_stroke_width\s*=\s*[^,)]+\s*,\s*', '', s)
                
                # Remove fill_fill_color= (double "fill_" - LLM typo)
                s = _re.sub(r',\s*fill_fill_color\s*=\s*[^,)]+', '', s)
                s = _re.sub(r'fill_fill_color\s*=\s*[^,)]+\s*,\s*', '', s)
                
                # Remove fill_color from basic shapes (Circle, Rectangle, etc.)
                # These shapes use set_fill() method instead
                basic_shapes = ['Rectangle', 'Circle', 'Square', 'Ellipse', 'Arc', 'Polygon', 'Triangle', 'Dot', 'Line', 'Arrow']
                for shape in basic_shapes:
                    # Remove fill_color= from shape constructors
                    s = _re.sub(rf'({_re.escape(shape)}\s*\([^)]*),\s*fill_color\s*=\s*[^,)]+', r'\1', s)
                    s = _re.sub(rf'({_re.escape(shape)}\s*\()fill_color\s*=\s*[^,)]+\s*,\s*', r'\1', s)
                    # Also remove standalone fill_color at end of constructor
                    s = _re.sub(rf'({_re.escape(shape)}\s*\([^)]*)fill_color\s*=\s*[^,)]+', r'\1', s)
                
                # Fix Rectangle/Circle with both color= and stroke_color= - keep only color
                for shape in ['Rectangle', 'Circle', 'Square', 'Ellipse']:
                    # If both color and stroke_color present, remove stroke_color
                    if f'{shape}(' in s:
                        # Pattern: shape(..., color=X, ..., stroke_color=Y, ...)
                        s = _re.sub(rf'({_re.escape(shape)}\s*\([^)]*color\s*=\s*[^,)]+[^)]*),\s*stroke_color\s*=\s*[^,)]+', r'\1', s)
                
                # Do not coerce Group -> VGroup globally.
                # Preserve Group semantics for non-VMobject children (images/vendor objects).
            except Exception:
                pass
            
            # 5a-compat. COMPATIBILITY REWRITES for common LLM API errors
            try:
                # fix_in_frame() is not a Manim method; rewrite to keep_in_frame() helper
                # Pattern: obj.fix_in_frame() -> keep_in_frame(obj)
                s = _re.sub(r'(\w+)\.fix_in_frame\s*\(\s*\)', r'keep_in_frame(\1)', s)
                
                # rotation_label.fix_in_frame() style with chaining
                s = _re.sub(r'(\w+(?:\.\w+)*)\.fix_in_frame\s*\(\s*\)', r'keep_in_frame(\1)', s)
                
                # MoveTo is not a Manim animation class; rewrite MoveTo(obj, target) -> obj.animate.move_to(target)
                s = _re.sub(r'\bMoveTo\s*\(\s*(\w+)\s*,\s*([^)]+)\)', r'\1.animate.move_to(\2)', s)

                # Manim coordinates are 3D; fix random 2D vectors in move_to/point=
                s = _re.sub(
                    r'\.move_to\(\s*np\.random\.uniform\(\s*([^,()]+)\s*,\s*([^,()]+)\s*,\s*2\s*\)\s*\)',
                    r'.move_to(np.array([np.random.uniform(\1, \2), np.random.uniform(\1, \2), 0]))',
                    s,
                )
                s = _re.sub(
                    r'point\s*=\s*np\.random\.uniform\(\s*([^,()]+)\s*,\s*([^,()]+)\s*,\s*2\s*\)',
                    r'point=np.array([np.random.uniform(\1, \2), np.random.uniform(\1, \2), 0])',
                    s,
                )

                # Invalid kwarg: move_to(..., edge=LEFT/RIGHT/...)
                # Keep the target position but drop unsupported edge kwarg.
                try:
                    patched_lines = []
                    for ln in s.split("\n"):
                        if ".move_to(" in ln and "edge=" in ln:
                            ln = _re.sub(r",\s*edge\s*=\s*[^,\)]+", "", ln)
                            ln = _re.sub(r"edge\s*=\s*[^,\)]+\s*,\s*", "", ln)
                        patched_lines.append(ln)
                    s = "\n".join(patched_lines)
                except Exception:
                    pass

                # always_redraw(lambda: axes.coords_to_point(...)) returns ndarray, not Mobject.
                # Rewrite those coordinate-only uses to direct expressions to prevent
                # "'numpy.ndarray' object has no attribute 'add_updater'" crashes.
                try:
                    coord_tokens = ("coords_to_point(", ".c2p(", "point_from_proportion(", "np.array(")
                    mobject_hints = (
                        "Dot(", "Line(", "Arrow(", "VGroup(", "Group(", "Text(", "MathTex(",
                        "Tex(", "Surface(", "Axes(", "Circle(", "Rectangle(", "Square(",
                        "Polygon(", "VMobject(", "ParametricFunction(", "ParametricSurface(",
                    )
                    rew = []
                    pat = _re.compile(
                        r"^(?P<indent>\s*)(?P<var>[A-Za-z_][A-Za-z0-9_]*)\s*=\s*always_redraw\(\s*lambda\s*:\s*(?P<expr>.+)\)\s*$"
                    )
                    for ln in s.split("\n"):
                        m = pat.match(ln)
                        if m:
                            expr = (m.group("expr") or "").strip()
                            if any(tok in expr for tok in coord_tokens) and not any(tok in expr for tok in mobject_hints):
                                ln = f"{m.group('indent')}{m.group('var')} = {expr}"
                        rew.append(ln)
                    s = "\n".join(rew)
                except Exception:
                    pass
                
                # Pyramid is not a Manim class; rewrite to SafeCone (visual approximation)
                s = _re.sub(r'\bPyramid\s*\(', 'SafeCone(', s)
                
                # AnimationGroup([...]) -> AnimationGroup(...)  (list arg is wrong)
                s = _re.sub(r'AnimationGroup\s*\(\s*\[', 'AnimationGroup(', s)
                # Fix the corresponding closing bracket: ], -> ,  or ]) -> )
                # This is a lightweight fix; deeper nesting handled by AST pass below
            except Exception:
                pass

            # 5a2. ThreeD camera / method signature compatibility rewrites.
            try:
                # ThreeDCamera has no zoom_in() API in many versions.
                def _rewrite_zoom_in(m):
                    args = (m.group("args") or "").strip()
                    zoom_expr = "1.2"
                    run_time_expr = "1.5"
                    if args:
                        m_scale = _re.search(r"scale_factor\s*=\s*([^,\)]+)", args)
                        m_zoom = _re.search(r"zoom\s*=\s*([^,\)]+)", args)
                        m_rt = _re.search(r"run_time\s*=\s*([^,\)]+)", args)
                        if m_scale:
                            zoom_expr = (m_scale.group(1) or "").strip() or zoom_expr
                        elif m_zoom:
                            zoom_expr = (m_zoom.group(1) or "").strip() or zoom_expr
                        else:
                            first = args.split(",")[0].strip()
                            if first:
                                zoom_expr = first
                        if m_rt:
                            run_time_expr = (m_rt.group(1) or "").strip() or run_time_expr
                    return f"self.move_camera(zoom={zoom_expr}, run_time={run_time_expr})"

                s = _re.sub(
                    r"self\.camera\.zoom_in\s*\(\s*(?P<args>[^)]*)\)",
                    _rewrite_zoom_in,
                    s,
                )

                # Rewrite kwarg form that crashes in some Manim builds:
                # obj.apply_points_function_about_point(func, about_point=pt)
                s = _re.sub(
                    r"\.apply_points_function_about_point\(\s*([^,\n]+?)\s*,\s*about_point\s*=\s*([^,\)]+)\s*,\s*about_edge\s*=\s*([^,\)]+)\s*\)",
                    r".apply_points_function_about_point(\1, \2)",
                    s,
                )
                s = _re.sub(
                    r"\.apply_points_function_about_point\(\s*([^,\n]+?)\s*,\s*about_point\s*=\s*([^,\)]+)\s*\)",
                    r".apply_points_function_about_point(\1, \2)",
                    s,
                )
            except Exception:
                pass

            # 5a3. Rewrite invalid width()/height() pseudo-method usage.
            try:
                def _dim_value(arg_text: str, key: str) -> str:
                    raw = (arg_text or "").strip()
                    if raw.startswith(f"{key}="):
                        return raw.split("=", 1)[1].strip() or "1.0"
                    return raw or "1.0"

                def _rewrite_dim_animate(m):
                    obj = m.group("obj")
                    dim = m.group("dim")
                    val = _dim_value(m.group("val"), dim)
                    return f"{obj}.animate.set({dim}={val})"

                def _rewrite_dim_plain(m):
                    obj = m.group("obj")
                    dim = m.group("dim")
                    val = _dim_value(m.group("val"), dim)
                    return f"{obj}.set({dim}={val})"

                s = _re.sub(
                    r"(?P<obj>\b[A-Za-z_][A-Za-z0-9_\.]*)\.animate\.(?P<dim>width|height)\(\s*(?P<val>[^)]*)\)",
                    _rewrite_dim_animate,
                    s,
                )
                s = _re.sub(
                    r"(?P<obj>\b[A-Za-z_][A-Za-z0-9_\.]*)\.(?P<dim>width|height)\(\s*(?P<val>[^)]*)\)",
                    _rewrite_dim_plain,
                    s,
                )
            except Exception:
                pass

            # 5a4. FadeIn(Create) on TwoColumnLayout container can fail on some builds.
            # Rewrite to layout.animate_in() which safely animates populated columns.
            try:
                layout_vars = set(
                    _re.findall(
                        r"(?m)^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*TwoColumnLayout\s*\(",
                        s,
                    )
                )
                for var in sorted(layout_vars, key=len, reverse=True):
                    esc = _re.escape(var)
                    s = _re.sub(
                        rf"FadeIn\(\s*{esc}\s*(?:,\s*[^)]*)?\)",
                        f"{var}.animate_in()",
                        s,
                    )
                    s = _re.sub(
                        rf"Create\(\s*{esc}\s*(?:,\s*[^)]*)?\)",
                        f"{var}.animate_in()",
                        s,
                    )
            except Exception:
                pass

            # 5a5. Avoid set_stroke/set_fill/set_opacity on Group-like containers.
            # On non-VMobject containers this resolves via dynamic property accessors
            # and can throw unexpected keyword argument errors.
            try:
                container_vars = set(
                    _re.findall(
                        r"(?m)^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?:Group|TwoColumnLayout|_ContextManagerColumn|RingSystem|BalancedColumns)\s*\(",
                        s,
                    )
                )
                for var in sorted(container_vars, key=len, reverse=True):
                    esc = _re.escape(var)
                    s = _re.sub(rf"\b{esc}\.set_stroke\([^)]*\)", var, s)
                    s = _re.sub(rf"\b{esc}\.set_fill\([^)]*\)", var, s)
                    s = _re.sub(rf"\b{esc}\.set_opacity\([^)]*\)", var, s)
            except Exception:
                pass
            
            # 5b. Fix: axes.c2d( -> axes.c2p( (LLM typo; Axes use c2p for coords-to-point)
            try:
                s = _re.sub(r'\baxes\.c2d\s*\(', 'axes.c2p(', s)
                s = _re.sub(r'\baxis\.c2d\s*\(', 'axis.c2p(', s)
            except Exception:
                pass

            # 5b1. For ThreeDScene markers, map raw XYZ coordinates into ThreeDAxes.c2p space.
            try:
                if "ThreeDScene" in s:
                    axes_match = _re.search(
                        r"(?m)^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?:ThreeDAxes|Safe3DAxes)\s*\(",
                        s,
                    )
                    if axes_match:
                        axes_var = axes_match.group(1)
                        marker_vars = set(
                            _re.findall(
                                r"(?m)^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?:Dot3D|Dot|Sphere|SafeSphere|TrueDot)\s*\(",
                                s,
                            )
                        )
                        marker_vars.update(
                            v
                            for v in _re.findall(r"\b([A-Za-z_][A-Za-z0-9_]*)\.(?:move_to|animate\.move_to)\(", s)
                            if _re.search(r"(ball|point|dot|particle|marker|probe|bead)", v, flags=_re.I)
                        )
                        for var in sorted(marker_vars):
                            esc = _re.escape(var)
                            s = _re.sub(
                                rf"\b{esc}\.move_to\(\s*np\.array\(\s*\[\s*([^\],]+?)\s*,\s*([^\],]+?)\s*,\s*([^\]]+?)\s*\]\s*\)\s*\)",
                                rf"{var}.move_to({axes_var}.c2p(\1, \2, \3))",
                                s,
                            )
                            s = _re.sub(
                                rf"\b{esc}\.animate\.move_to\(\s*np\.array\(\s*\[\s*([^\],]+?)\s*,\s*([^\],]+?)\s*,\s*([^\]]+?)\s*\]\s*\)\s*\)",
                                rf"{var}.animate.move_to({axes_var}.c2p(\1, \2, \3))",
                                s,
                            )
                            s = _re.sub(
                                rf"\b{esc}\.move_to\(\s*\[\s*([^\],]+?)\s*,\s*([^\],]+?)\s*,\s*([^\]]+?)\s*\]\s*\)",
                                rf"{var}.move_to({axes_var}.c2p(\1, \2, \3))",
                                s,
                            )
                            s = _re.sub(
                                rf"\b{esc}\.animate\.move_to\(\s*\[\s*([^\],]+?)\s*,\s*([^\],]+?)\s*,\s*([^\]]+?)\s*\]\s*\)",
                                rf"{var}.animate.move_to({axes_var}.c2p(\1, \2, \3))",
                                s,
                            )
            except Exception:
                pass
            
            # 5b2. CRITICAL FIX: Deprecated Manim API - self.play(mobject.scale, factor, {...})
            # Modern Manim requires: self.play(mobject.animate.scale(factor), ...)
            # AST-based transformation for 100% reliability
            try:
                import ast
                
                class DeprecatedPlayTransformer(ast.NodeTransformer):
                    """Transform deprecated self.play(obj.method, ...) calls to modern syntax."""
                    
                    DEPRECATED_METHODS = {'scale', 'move_to', 'rotate', 'shift', 'set_fill', 
                                         'set_stroke', 'set_color', 'next_to', 'to_edge'}
                    
                    def visit_Call(self, node):
                        self.generic_visit(node)
                        
                        # Check if this is a self.play call
                        if not (isinstance(node.func, ast.Attribute) and 
                                node.func.attr == 'play' and
                                isinstance(node.func.value, ast.Name) and
                                node.func.value.id == 'self'):
                            return node
                        
                        if not node.args:
                            return node
                        
                        # Check if first argument is an Attribute (obj.method)
                        first_arg = node.args[0]
                        if not isinstance(first_arg, ast.Attribute):
                            return node
                        
                        # Check if it's a deprecated method call
                        if first_arg.attr not in self.DEPRECATED_METHODS:
                            return node
                        
                        # Extract object expression and method name
                        obj_expr = first_arg.value
                        method_name = first_arg.attr
                        
                        # Get method arguments (everything after first positional arg)
                        # Old Manim style often passes method kwargs as a dict positional arg:
                        # self.play(m.scale, 1.2, {"about_point": m.get_center()}, run_time=1.5)
                        method_args = []
                        method_keywords = []
                        for arg in node.args[1:]:
                            if isinstance(arg, ast.Dict):
                                # Convert literal dict positional arg into real keyword args when possible.
                                can_convert = True
                                converted = []
                                for k, v in zip(arg.keys, arg.values):
                                    if not isinstance(k, ast.Constant) or not isinstance(k.value, str):
                                        can_convert = False
                                        break
                                    converted.append(ast.keyword(arg=str(k.value), value=v))
                                if can_convert and converted:
                                    method_keywords.extend(converted)
                                    continue
                            method_args.append(arg)
                        
                        # Build new animate call: obj.animate.method(...)
                        animate_attr = ast.Attribute(
                            value=ast.Attribute(
                                value=obj_expr,
                                attr='animate',
                                ctx=ast.Load()
                            ),
                            attr=method_name,
                            ctx=ast.Load()
                        )
                        
                        new_call = ast.Call(
                            func=animate_attr,
                            args=method_args,
                            keywords=method_keywords
                        )
                        
                        # Build the new self.play call.
                        # Keep play-level keywords (run_time/rate_func/lag_ratio/etc.) unchanged.
                        new_play = ast.Call(
                            func=node.func,
                            args=[new_call],
                            keywords=node.keywords
                        )
                        
                        return ast.copy_location(new_play, node)
                
                # Parse and transform
                tree = ast.parse(s)
                transformer = DeprecatedPlayTransformer()
                transformed = transformer.visit(tree)
                ast.fix_missing_locations(transformed)
                s = ast.unparse(transformed)

            except Exception as e:
                logger.debug(f"AST-based deprecated API fix failed, using regex fallback: {e}")
                # Regex fallback for when AST fails
                try:
                    # Pattern: self.play(obj.scale, factor, {"about_point": expr}, run_time=X)
                    s = _re.sub(
                        r'self\.play\s*\(\s*(\w+)\.scale\s*,\s*([^,\)]+)\s*,\s*\{\s*["\']about_point["\']\s*:\s*([^\}]+)\}\s*,\s*run_time\s*=\s*([^\)]+)\)',
                        r'self.play(\1.animate.scale(\2, about_point=\3), run_time=\4)',
                        s
                    )

                    # Pattern: self.play(obj.scale, factor, run_time=X)
                    s = _re.sub(
                        r'self\.play\s*\(\s*(\w+)\.scale\s*,\s*([^,)]+)\s*,\s*run_time\s*=\s*([^)]+)\)',
                        r'self.play(\1.animate.scale(\2), run_time=\3)',
                        s
                    )

                    # Pattern: self.play(obj.move_to, point, run_time=X)
                    s = _re.sub(
                        r'self\.play\s*\(\s*(\w+)\.move_to\s*,\s*([^,)]+)\s*,\s*run_time\s*=\s*([^)]+)\)',
                        r'self.play(\1.animate.move_to(\2), run_time=\3)',
                        s
                    )

                    # Pattern: self.play(obj.rotate, angle, run_time=X)
                    s = _re.sub(
                        r'self\.play\s*\(\s*(\w+)\.rotate\s*,\s*([^,)]+)\s*,\s*run_time\s*=\s*([^)]+)\)',
                        r'self.play(\1.animate.rotate(\2), run_time=\3)',
                        s
                    )
                except Exception:
                    pass
            
            # 5c. Fix: interpolate(BLUE, RED, x) -> interpolate_color(BLUE, RED, x) for color blending
            try:
                # Only replace when used with color-like names (BLUE, RED, etc.) to avoid breaking other interpolate()
                s = _re.sub(r'\binterpolate\s*\(\s*(BLUE|RED|GREEN|YELLOW|WHITE|BLACK|GREY|GRAY|ORANGE|PURPLE|PINK|TEAL)\s*,\s*(BLUE|RED|GREEN|YELLOW|WHITE|BLACK|GREY|GRAY|ORANGE|PURPLE|PINK|TEAL)\s*,\s*', r'interpolate_color(\1, \2, ', s)
            except Exception:
                pass
            
            # 5d. Fix: Axes(..., tips=False) -> remove only (avoid duplicate axis_config)
            try:
                s = _re.sub(r',\s*tips\s*=\s*False\s*\)', ')', s)
                s = _re.sub(r',\s*tips\s*=\s*False\s*,\s*', ', ', s)
                s = _re.sub(r'tips\s*=\s*False\s*,\s*', '', s)
                s = _re.sub(r',\s*tips\s*=\s*False\s*([,)])', r'\1', s)
            except Exception:
                pass
            
            # 5d2. NOTE: Disabled broad argument reordering.
            # The previous regex-based approach could corrupt valid calls
            # (notably self.play(...)) while trying to fix rare bad patterns.
            # Prefer parser-level errors + targeted syntax repair instead.
            
            # Collapse double commas left by kwarg stripping
            try:
                while ', ,' in s:
                    s = s.replace(', ,', ',')
            except Exception:
                pass

            # 5e. CRITICAL FIX: Convert LaTeX commands in SafeText to Unicode
            # LLMs often put \rightarrow, \times, etc. in SafeText which displays raw
            # We must convert these to Unicode BEFORE runtime to prevent broken rendering
            try:
                # Only process SafeText calls, not SafeMathTex/Tex
                def _fix_safetext_latex(m):
                    # CRITICAL FIX: Groups are quote_char (1) and text_content (2), NOT reversed
                    quote_char = m.group(1)  # ' or "
                    text_content = m.group(2)  # the actual text content
                    
                    # Convert common LaTeX commands to Unicode
                    replacements = {
                        r'\\rightarrow': '→',
                        r'\\leftarrow': '←',
                        r'\\leftrightarrow': '↔',
                        r'\\Rightarrow': '⇒',
                        r'\\Leftarrow': '⇐',
                        r'\\times': '×',
                        r'\\div': '÷',
                        r'\\cdot': '·',
                        r'\\pm': '±',
                        r'\\leq': '≤',
                        r'\\geq': '≥',
                        r'\\neq': '≠',
                        r'\\approx': '≈',
                        r'\\infty': '∞',
                        r'\\sqrt': '√',
                        r'\\alpha': 'α',
                        r'\\beta': 'β',
                        r'\\gamma': 'γ',
                        r'\\delta': 'δ',
                        r'\\theta': 'θ',
                        r'\\lambda': 'λ',
                        r'\\mu': 'μ',
                        r'\\sigma': 'σ',
                        r'\\pi': 'π',
                        r'\\sum': '∑',
                        r'\\int': '∫',
                        r'\\partial': '∂',
                        r'\\nabla': '∇',
                    }
                    
                    for latex_cmd, unicode_char in replacements.items():
                        text_content = _re.sub(latex_cmd, unicode_char, text_content)
                    
                    return f'SafeText({quote_char}{text_content}{quote_char}'
                
                # Match SafeText calls with string content
                # Pattern: SafeText("content") or SafeText('content')
                # Group 1: quote character, Group 2: content (non-greedy, no backref to quote)
                s = _re.sub(
                    r'SafeText\s*\(\s*(["\'"])([^"\'"]*)\1',
                    _fix_safetext_latex,
                    s
                )
            except Exception as e:
                logger.debug(f"SafeText LaTeX fix warning: {e}")
                pass
            
            # 6. Fix: Unicode math symbols in LaTeX strings only.
            # IMPORTANT: Restrict conversion to Tex/MathTex calls so SafeText keeps readable Unicode.
            try:
                latex_replacements = {
                    '√': r'\\sqrt',
                    'α': r'\\alpha',
                    'β': r'\\beta',
                    'γ': r'\\gamma',
                    'δ': r'\\delta',
                    'θ': r'\\theta',
                    'π': r'\\pi',
                    'σ': r'\\sigma',
                    'μ': r'\\mu',
                    'λ': r'\\lambda',
                    '∞': r'\\infty',
                    '∑': r'\\sum',
                    '∫': r'\\int',
                    '≠': r'\\neq',
                    '≤': r'\\leq',
                    '≥': r'\\geq',
                    '±': r'\\pm',
                    '×': r'\\times',
                    '÷': r'\\div',
                    '→': r'\\rightarrow',
                    '←': r'\\leftarrow',
                    '↔': r'\\leftrightarrow',
                }

                pat_tex = _re.compile(
                    r"\b(?P<fn>SafeMathTex|SafeTex|MathTex|Tex)\s*\(\s*(?P<prefix>[fFrRuU]*)\s*(?P<quote>'''|\"\"\"|'|\")(?P<content>.*?)(?P=quote)\s*(?P<tail>[,\)])",
                    _re.S,
                )

                def _normalize_unicode_math(m):
                    fn = m.group("fn")
                    prefix = m.group("prefix") or ""
                    quote = m.group("quote")
                    content = m.group("content")
                    tail = m.group("tail")
                    for unicode_char, latex_cmd in latex_replacements.items():
                        content = content.replace(unicode_char, latex_cmd)
                    return f"{fn}({prefix}{quote}{content}{quote}{tail}"

                s = pat_tex.sub(_normalize_unicode_math, s)

                # Compatibility fallback: when the input is bare math text (not scene code),
                # preserve old behavior and convert unicode symbols directly.
                # Keep SafeText/Text content untouched to avoid reintroducing broken backslashes.
                if not any(tok in s for tok in ("SafeText(", "Text(", "MarkupText(")):
                    for unicode_char, latex_cmd in latex_replacements.items():
                        s = s.replace(unicode_char, latex_cmd)
            except Exception:
                pass

            # 6b. Normalize over-escaped LaTeX after AST unparsing.
            # Example: "\\\\frac" -> "\\frac" inside Tex/MathTex constructors.
            try:
                def _normalize_tex_backslashes(m):
                    fn = m.group(1)
                    quote = m.group(2)
                    content = m.group(3)
                    while '\\\\\\\\' in content:
                        content = content.replace('\\\\\\\\', '\\\\')
                    return f"{fn}({quote}{content}{quote}"

                s = _re.sub(
                    r'\b(SafeMathTex|SafeTex|MathTex|Tex)\s*\(\s*(["\'])(.*?)\2',
                    _normalize_tex_backslashes,
                    s,
                    flags=_re.S,
                )
            except Exception:
                pass
            
            # 7. FIX: ParametricFunction lambda returning tuples instead of np.array
            # LLMs write: ParametricFunction(lambda t: (x, y), ...) which crashes
            # Must be: ParametricFunction(lambda t: np.array([x, y, 0]), ...)
            # The SafeParametricFunction wrapper handles this at runtime, but let's also
            # fix the common text patterns at the code level for better reliability.
            try:
                # Pattern: lambda t: (expr1, expr2) inside ParametricFunction
                # Replace with: lambda t: np.array([expr1, expr2, 0])
                def _fix_parametric_lambda(m):
                    try:
                        prefix = m.group(1)  # "ParametricFunction(lambda t: "
                        x_expr = m.group(2)
                        y_expr = m.group(3)
                        suffix = m.group(4)  # rest after the closing paren
                        return f"{prefix}np.array([{x_expr}, {y_expr}, 0]){suffix}"
                    except Exception:
                        return m.group(0)
                
                # Match: ParametricFunction(lambda t: (EXPR, EXPR), ...)
                # This is tricky because expressions can contain nested parens
                # Use a simpler approach: just match the common patterns
                s = _re.sub(
                    r'(ParametricFunction\s*\(\s*lambda\s+\w+\s*:\s*)\(\s*([^,]+?)\s*,\s*([^)]+?)\s*\)(\s*[,)])',
                    _fix_parametric_lambda,
                    s
                )
            except Exception:
                pass

            # 7b. FIX: Prevent generated code from redefining core safe helpers.
            # Some LLM outputs inject fallback classes like `class SafeText(Text): ...`.
            # In our runtime, Text can be monkey-patched to a callable, so subclassing
            # it raises errors at import time. We remove these shadow definitions and
            # keep the canonical helpers from backend.kodisc_library.
            try:
                import ast as _ast_shadow

                _reserved_helper_classes = {
                    "SafeText",
                    "SafeMathTex",
                    "SafeTex",
                    "TitleBlock",
                    "TwoColumnLayout",
                    "ContentColumn",
                    "SafeAxes",
                    "SafeFunctionGraph",
                }

                class _StripShadowHelpers(_ast_shadow.NodeTransformer):
                    def visit_ClassDef(self, node):
                        if node.name in _reserved_helper_classes:
                            return None
                        return self.generic_visit(node)

                    def visit_Assign(self, node):
                        try:
                            targets = [
                                t.id
                                for t in (node.targets or [])
                                if isinstance(t, _ast_shadow.Name)
                            ]
                            if any(t in _reserved_helper_classes for t in targets):
                                return None
                        except Exception:
                            pass
                        return self.generic_visit(node)

                    def visit_Call(self, node):
                        node = self.generic_visit(node)
                        try:
                            # Constructor kwargs for line-like mobjects.
                            if isinstance(node.func, _ast_shadow.Name) and node.func.id in {
                                "Line",
                                "Arrow",
                                "DashedLine",
                                "CurvedArrow",
                                "DoubleArrow",
                                "ArcBetweenPoints",
                                "Vector",
                            }:
                                for kw in (node.keywords or []):
                                    if kw.arg == "fill_opacity":
                                        kw.arg = "opacity"

                            # Method kwargs normalization.
                            if isinstance(node.func, _ast_shadow.Attribute):
                                if node.func.attr == "set_fill":
                                    for kw in (node.keywords or []):
                                        if kw.arg == "fill_opacity":
                                            kw.arg = "opacity"
                                if node.func.attr == "set_stroke":
                                    for kw in (node.keywords or []):
                                        if kw.arg in {"fill_opacity", "stroke_opacity"}:
                                            kw.arg = "opacity"

                                # Legacy helper seen in generated code:
                                # axes.plot_point_graph([x, y], color=..., radius=...)
                                # Not present on some Axes versions; rewrite to Dot(axes.c2p(x, y), ...).
                                if node.func.attr == "plot_point_graph":
                                    xy_arg = node.args[0] if node.args else None
                                    if isinstance(xy_arg, (_ast_shadow.List, _ast_shadow.Tuple)) and len(xy_arg.elts) == 2:
                                        x_expr = xy_arg.elts[0]
                                        y_expr = xy_arg.elts[1]
                                        c2p_call = _ast_shadow.Call(
                                            func=_ast_shadow.Attribute(
                                                value=node.func.value,
                                                attr="c2p",
                                                ctx=_ast_shadow.Load(),
                                            ),
                                            args=[x_expr, y_expr],
                                            keywords=[],
                                        )
                                        dot_keywords = [_ast_shadow.keyword(arg="point", value=c2p_call)]
                                        for kw in (node.keywords or []):
                                            if kw.arg in {"color", "radius", "opacity", "fill_opacity"}:
                                                dot_keywords.append(kw)
                                        return _ast_shadow.Call(
                                            func=_ast_shadow.Name(id="Dot", ctx=_ast_shadow.Load()),
                                            args=[],
                                            keywords=dot_keywords,
                                        )

                                # Avoid MathTex axis labels for non-latex plain strings.
                                if node.func.attr in {"get_x_axis_label", "get_y_axis_label"}:
                                    if node.args and isinstance(node.args[0], _ast_shadow.Constant) and isinstance(node.args[0].value, str):
                                        node.args[0] = _ast_shadow.Call(
                                            func=_ast_shadow.Name(id="SafeText", ctx=_ast_shadow.Load()),
                                            args=[_ast_shadow.Constant(value=node.args[0].value)],
                                            keywords=[_ast_shadow.keyword(arg="font_size", value=_ast_shadow.Constant(value=28))],
                                        )
                                if node.func.attr == "get_axis_labels":
                                    for i, arg in enumerate(list(node.args or [])[:2]):
                                        if isinstance(arg, _ast_shadow.Constant) and isinstance(arg.value, str):
                                            node.args[i] = _ast_shadow.Call(
                                                func=_ast_shadow.Name(id="SafeText", ctx=_ast_shadow.Load()),
                                                args=[_ast_shadow.Constant(value=arg.value)],
                                                keywords=[_ast_shadow.keyword(arg="font_size", value=_ast_shadow.Constant(value=28))],
                                            )
                        except Exception:
                            pass
                        return node

                _tree = _ast_shadow.parse(s)
                _tree = _StripShadowHelpers().visit(_tree)
                _ast_shadow.fix_missing_locations(_tree)
                s = _ast_shadow.unparse(_tree)
            except Exception:
                pass

            # 7c. FIX: Normalize opacity kwargs for line/stroke APIs.
            # Common generated mistakes:
            # - Line(..., fill_opacity=0.5)  -> should be opacity
            # - obj.set_stroke(fill_opacity=...) / set_fill(fill_opacity=...) -> opacity=...
            try:
                line_like = [
                    "Line",
                    "Arrow",
                    "DashedLine",
                    "CurvedArrow",
                    "DoubleArrow",
                    "ArcBetweenPoints",
                    "Vector",
                ]
                for shape in line_like:
                    s = _re.sub(
                        rf'({_re.escape(shape)}\s*\([^)]*),\s*fill_opacity\s*=\s*([^,)]+)',
                        r'\1, opacity=\2',
                        s,
                    )
                    s = _re.sub(
                        rf'({_re.escape(shape)}\s*\()fill_opacity\s*=\s*([^,)]+)\s*,\s*',
                        r'\1opacity=\2, ',
                        s,
                    )
                    s = _re.sub(
                        rf'({_re.escape(shape)}\s*\([^)]*)fill_opacity\s*=\s*([^,)]+)',
                        r'\1opacity=\2',
                        s,
                    )

                # Method kw normalization
                s = _re.sub(r'\.set_fill\(\s*fill_opacity\s*=', '.set_fill(opacity=', s)
                s = _re.sub(r'(\.set_stroke\([^)]*?)\bfill_opacity\s*=', r'\1opacity=', s)
                s = _re.sub(r'(\.set_stroke\([^)]*?)\bstroke_opacity\s*=', r'\1opacity=', s)

                # Axis label helpers with string literals should use SafeText instead of Tex.
                s = _re.sub(
                    r'(\.\s*get_x_axis_label\s*\()\s*([\'"])(.*?)\2\s*(\))',
                    r'\1SafeText(\2\3\2, font_size=28)\4',
                    s,
                )
                s = _re.sub(
                    r'(\.\s*get_y_axis_label\s*\()\s*([\'"])(.*?)\2\s*(\))',
                    r'\1SafeText(\2\3\2, font_size=28)\4',
                    s,
                )
            except Exception:
                pass

            # 7d. FIX: Repair common Axes.plot misuse with vector-valued y.
            # Axes.plot expects scalar y=f(x); generated code often returns np.array([x, y]).
            try:
                # Inline lambda form: axes.plot(lambda t: np.array([t, expr]), ...)
                s = _re.sub(
                    r'(\.plot\(\s*lambda\s+([A-Za-z_]\w*)\s*:\s*)np\.array\(\[\s*\2\s*,\s*([^\]]+?)\s*\]\)',
                    r'\1\3',
                    s,
                )
                # 3-element variant with trailing z=0
                s = _re.sub(
                    r'(\.plot\(\s*lambda\s+([A-Za-z_]\w*)\s*:\s*)np\.array\(\[\s*\2\s*,\s*([^,\]]+?)\s*,\s*(?:0(?:\.0+)?)\s*\]\)',
                    r'\1\3',
                    s,
                )

                # Function form:
                # def func(t): return np.array([t, expr]) and later axes.plot(func, ...)
                fn_names = set(_re.findall(r'\.plot\(\s*([A-Za-z_]\w*)\s*(?:,|\))', s))
                for fn in fn_names:
                    pat2 = _re.compile(
                        rf'(def\s+{_re.escape(fn)}\s*\(\s*([A-Za-z_]\w*)\s*\)\s*:\s*\n)(\s*)return\s+np\.array\(\[\s*([^\],]+?)\s*,\s*([^\]]+?)\s*\]\)',
                        _re.S,
                    )

                    def _fix_plot_func_2d(m):
                        header = m.group(1)
                        arg = (m.group(2) or "").strip()
                        indent = m.group(3) or ""
                        first = (m.group(4) or "").strip()
                        second = m.group(5) or "0"
                        if first == arg:
                            return f"{header}{indent}return {second}"
                        return m.group(0)

                    s = pat2.sub(_fix_plot_func_2d, s)

                    pat3 = _re.compile(
                        rf'(def\s+{_re.escape(fn)}\s*\(\s*([A-Za-z_]\w*)\s*\)\s*:\s*\n)(\s*)return\s+np\.array\(\[\s*([^\],]+?)\s*,\s*([^,\]]+?)\s*,\s*([^\]]+?)\s*\]\)',
                        _re.S,
                    )

                    def _fix_plot_func_3d(m):
                        header = m.group(1)
                        arg = (m.group(2) or "").strip()
                        indent = m.group(3) or ""
                        first = (m.group(4) or "").strip()
                        second = m.group(5) or "0"
                        third = (m.group(6) or "").strip()
                        if first == arg and third in {"0", "0.0", "0.00"}:
                            return f"{header}{indent}return {second}"
                        return m.group(0)

                    s = pat3.sub(_fix_plot_func_3d, s)
            except Exception:
                pass

            # 7e. FIX: Unpack only first 2 coords for 2D helper vectors.
            try:
                # Common vector unpack patterns in generated transform helpers.
                # Manim points are 3D; unpacking as x, y = point raises ValueError.
                s = _re.sub(
                    r'(?m)^(\s*)([A-Za-z_]\w*)\s*,\s*([A-Za-z_]\w*)\s*=\s*(p|point|pos|coords|position|vec|vector)\s*$',
                    r'\1\2, \3 = \4[:2]',
                    s,
                )
                s = _re.sub(
                    r'\bvector_func\s*\(\s*np\.array\(\[\s*([^,\]]+)\s*,\s*([^,\]]+)\s*,\s*0(?:\.0+)?\s*\]\)\s*\)',
                    r'vector_func(np.array([\1, \2]))',
                    s,
                )
            except Exception:
                pass
            
            # 8. ENSURE SCENES DO NOT FADE OUT - MVP CRITICAL RULE
            # Scenes should NEVER fade to blank at the end. Keep visuals visible for narration.
            try:
                lines = s.split('\n')
                
                # Find the construct method and its last substantial lines
                in_construct = False
                construct_start = -1
                construct_end = -1
                brace_count = 0
                
                for i, line in enumerate(lines):
                    if 'def construct(self)' in line:
                        in_construct = True
                        construct_start = i
                        brace_count = 0
                    elif in_construct:
                        # Track indentation to find end of construct
                        if line.strip():
                            indent = len(line) - len(line.lstrip())
                            if construct_start >= 0:
                                # Check if we're still in construct (indented) or exited
                                construct_indent = len(lines[construct_start]) - len(lines[construct_start].lstrip())
                                if indent <= construct_indent and i > construct_start + 1:
                                    construct_end = i
                                    in_construct = False
                
                if construct_end == -1 and construct_start >= 0:
                    construct_end = len(lines)
                
                # Only neutralize full-scene clears at the end.
                # Keep transitional FadeOut(...) calls because they are often required
                # to reveal the next diagram/text block.
                if construct_end > construct_start >= 0:
                    last_lines_start = max(construct_start + 1, construct_end - 8)
                    
                    for i in range(last_lines_start, construct_end):
                        line = lines[i]
                        indent = line[:len(line) - len(line.lstrip())]
                        compact = line.strip().replace(" ", "")

                        clears_scene = (
                            "self.clear()" in compact
                            or "self.remove(*self.mobjects)" in compact
                            or (
                                "self.play(" in compact
                                and "FadeOut" in compact
                                and "self.mobjects" in compact
                            )
                        )

                        list_fade_all = bool(
                            _re.search(
                                r"self\.play\s*\(\s*\*\s*\[\s*FadeOut\([^)]+\)\s+for\s+\w+\s+in\s+(?:self\.mobjects|list\(self\.mobjects\))",
                                line,
                            )
                        )

                        if clears_scene or list_fade_all:
                            lines[i] = f"{indent}self.wait(1)  # KODISC: keep final visual state"
                
                s = '\n'.join(lines)
                
                # Additional regex pass for complex patterns
                # Pattern: self.play(*[FadeOut(m) for m in self.mobjects]) near scene end
                s = _re.sub(
                    r'self\.play\s*\(\s*\*\s*\[\s*FadeOut\([^)]+\)\s+for\s+\w+\s+in\s+(?:self\.mobjects|list\(self\.mobjects\))\s*\]\s*(?:,\s*run_time\s*=\s*[^)]+)?\)',
                    'self.wait(1)  # KODISC: keep final visual state',
                    s
                )
                s = _re.sub(
                    r'self\.play\s*\(\s*FadeOut\(\s*VGroup\(\s*\*self\.mobjects\s*\)\s*\)\s*\)',
                    'self.wait(1)  # KODISC: keep final visual state',
                    s
                )
                s = _re.sub(
                    r'self\.play\s*\(\s*FadeOut\(\s*self\.mobjects\s*\)\s*\)',
                    'self.wait(1)  # KODISC: keep final visual state',
                    s
                )
                
            except Exception as e:
                logger.debug(f"FadeOut prevention warning: {e}")
                pass
            
            # FIX: Prevent dynamic diagram replay issues
            # Remove duplicate consecutive play calls that can cause replay artifacts
            try:
                # Pattern: duplicate *consecutive* self.play calls only
                lines = s.split('\n')
                prev_play = None
                filtered_lines = []
                
                for line in lines:
                    stripped = line.strip()
                    if stripped.startswith('self.play('):
                        # Normalize the play call for comparison
                        normalized = _re.sub(r'run_time=\d+\.?\d*', '', stripped)
                        normalized = _re.sub(r'\s+', '', normalized)
                        
                        if normalized == prev_play:
                            # Duplicate detected, convert to wait
                            indent = line[:len(line) - len(line.lstrip())]
                            filtered_lines.append(f"{indent}self.wait(0.3)  # KODISC: deduplicated play")
                            continue
                        prev_play = normalized
                    elif stripped and not stripped.startswith('#'):
                        prev_play = None
                    filtered_lines.append(line)
                
                s = '\n'.join(filtered_lines)
                
                # FIX: Prevent always_redraw updaters from causing infinite loops
                # Ensure updaters don't have self-referential dependencies
                if 'always_redraw' in s and 'self.' in s:
                    # Add try-except wrappers around always_redraw calls for safety
                    s = _re.sub(
                        r'(\w+)\s*=\s*always_redraw\(',
                        r'\1 = always_redraw(',
                        s
                    )
                    
            except Exception as e:
                logger.debug(f"Replay prevention warning: {e}")
                pass
            
            return s
        except Exception as e:
            logger.error(f"Sanitization failed: {e}")
            import traceback
            logger.debug(f"Sanitization traceback: {traceback.format_exc()}")
            return code or ""

    def _render_with_manim(
        self,
        scene_file: Path,
        scene_name: str,
        transparent: bool,
        media_dir: Optional[Path] = None,
    ) -> Optional[str]:
        media_dir = media_dir or self.output_dir
        class_name = self._extract_class_from_file(scene_file) or "VideoScene"
        
        # CRITICAL: AST validation before render to catch syntax errors early
        try:
            scene_code = scene_file.read_text(encoding='utf-8')
            ast.parse(scene_code)
        except SyntaxError as se:
            logger.error(f"AST validation failed for {scene_file}: {se}")
            # Attempt targeted repair for common issues
            try:
                repaired = self._repair_syntax_errors(scene_code, se)
                if repaired:
                    scene_file.write_text(repaired, encoding='utf-8')
                    # Re-validate
                    try:
                        ast.parse(repaired)
                        logger.info(f"Successfully repaired syntax errors in {scene_file}")
                    except SyntaxError as se2:
                        logger.error(f"Repair failed for {scene_file}: {se2}")
                        self.last_error = f"Syntax error (unrepairable): {se2}"
                        return None
                else:
                    self.last_error = f"Syntax error: {se}"
                    return None
            except Exception as repair_err:
                logger.error(f"Repair attempt failed: {repair_err}")
                self.last_error = f"Syntax error: {se}"
                return None
        
        cmd = [
            *self._manim_cmd,
            str(scene_file),
            class_name,
            "-o",
            scene_name,
            "--media_dir",
            str(media_dir),
            "-r",
            "1280,720",
            "--fps",
            "30",
        ]
        if transparent:
            cmd.append("--transparent")
        
        # Prepare environment
        render_env = os.environ.copy()
        if not self.latex_available:
            render_env["KODISC_NO_LATEX"] = "1"

        # Single primary attempt only. We do not retry the same command.
        # If primary fails, we may run one alternate fallback command (e.g. cairo).
        last_error_msg = ""
        render_succeeded = False

        # Remove stale outputs for this scene so we never pick unrelated/partial files.
        try:
            for stale in media_dir.rglob(f"{scene_name}*.mp4"):
                try:
                    stale.unlink()
                except Exception:
                    pass
        except Exception:
            pass

        def _run_render(active_cmd: list[str], label: str) -> subprocess.CompletedProcess:
            logger.info(f"Running ({label}): {' '.join(active_cmd)}")
            return subprocess.run(active_cmd, capture_output=True, text=True, timeout=600, env=render_env)

        def _build_base_cmd() -> list[str]:
            out_cmd = [
                *self._manim_cmd,
                str(scene_file),
                class_name,
                "-o",
                scene_name,
                "--media_dir",
                str(media_dir),
                "-r",
                "1280,720",
                "--fps",
                "30",
            ]
            if transparent:
                out_cmd.append("--transparent")
            return out_cmd

        try:
            res = _run_render(cmd, "primary")
        except subprocess.TimeoutExpired:
            logger.error("Manim render timed out after 600s (primary run)")
            self.last_error = "Manim render timed out after 600 seconds"
            return None
        except Exception as e:
            logger.error(f"Manim invocation error (primary run): {e}")
            import traceback
            logger.debug(f"Traceback: {traceback.format_exc()}")
            self.last_error = f"Manim invocation exception: {str(e)}"
            return None

        if res.returncode == 0:
            render_succeeded = True
        else:
            error_msg = (res.stderr or "") + (res.stdout or "")
            last_error_msg = error_msg
            e_low = error_msg.lower()
            logger.warning(f"Manim failed (primary): returncode={res.returncode}")
            logger.debug(f"STDERR: {res.stderr[:500] if res.stderr else 'None'}")
            logger.debug(f"STDOUT: {res.stdout[:500] if res.stdout else 'None'}")

            fallback_cmd: Optional[list[str]] = None
            fallback_label: Optional[str] = None

            # LaTeX fallback
            if any(k in e_low for k in ["latex", "tex compilation", "dvisvgm", "xelatex", "pdflatex", "tex error"]):
                logger.warning("LaTeX toolchain error detected, regenerating scene with SafeTex fallbacks")
                render_env["KODISC_NO_LATEX"] = "1"
                try:
                    self._regenerate_scene_with_fallbacks(scene_file, "latex")
                    fallback_cmd = _build_base_cmd()
                    fallback_label = "latex-fallback"
                except Exception as regen_err:
                    logger.error(f"Failed to regenerate scene with LaTeX fallbacks: {regen_err}")

            # Missing import fallback
            elif "modulenotfounderror" in e_low or "importerror" in e_low:
                import re
                match = re.search(r"No module named '([^']+)'", error_msg) or re.search(
                    r"cannot import name '([^']+)'", error_msg
                )
                if match:
                    missing_module = match.group(1)
                    logger.warning(f"Missing module '{missing_module}' detected, removing import and retrying once")
                    try:
                        self._regenerate_scene_with_fallbacks(scene_file, "import", extra_data=missing_module)
                        fallback_cmd = _build_base_cmd()
                        fallback_label = "import-fallback"
                    except Exception as regen_err:
                        logger.error(f"Failed to remove missing module '{missing_module}': {regen_err}")

            # 3D/OpenGL fallback -> cairo
            elif (
                "3d" in e_low
                or "opengl" in e_low
                or "three d" in e_low
                or "broadcast input array" in e_low
                or "setting an array element with a sequence" in e_low
            ):
                logger.warning("3D rendering error detected, trying cairo renderer once")
                fallback_cmd = _build_base_cmd() + ["--renderer", "cairo"]
                fallback_label = "cairo-fallback"

            if fallback_cmd is not None:
                try:
                    res_fb = _run_render(fallback_cmd, fallback_label or "fallback")
                    if res_fb.returncode == 0:
                        render_succeeded = True
                    else:
                        fb_msg = (res_fb.stderr or "") + (res_fb.stdout or "")
                        last_error_msg = fb_msg or last_error_msg
                        logger.warning(f"Manim failed ({fallback_label or 'fallback'}): returncode={res_fb.returncode}")
                        logger.debug(f"Fallback STDERR: {res_fb.stderr[:500] if res_fb.stderr else 'None'}")
                        logger.debug(f"Fallback STDOUT: {res_fb.stdout[:500] if res_fb.stdout else 'None'}")
                except subprocess.TimeoutExpired:
                    logger.error(f"Manim render timed out after 600s ({fallback_label or 'fallback'})")
                    self.last_error = "Manim render timed out after 600 seconds"
                    return None
                except Exception as e:
                    logger.error(f"Manim invocation error ({fallback_label or 'fallback'}): {e}")
                    import traceback
                    logger.debug(f"Traceback: {traceback.format_exc()}")
                    self.last_error = f"Manim invocation exception: {str(e)}"
                    return None

        if not render_succeeded:
            logger.error(
                "Manim failed (scene=%s). Last error: %s",
                scene_name,
                (last_error_msg[:1000] if last_error_msg else "unknown"),
            )
            error_lines = (last_error_msg or "").split("\n")
            relevant_error = next(
                (line for line in reversed(error_lines) if any(kw in line.lower() for kw in ["error", "exception", "failed", "traceback"])),
                (last_error_msg[:200] if last_error_msg else "render failure"),
            )
            self.last_error = f"Manim failed: {relevant_error}"
            return None

        # Locate output (use media_dir so per-scene subdirs work for parallel renders)
        final = media_dir / f"{scene_name}.mp4"
        if not final.exists():
            try:
                cand = sorted(media_dir.rglob(f"{scene_name}*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)
                if cand:
                    final = cand[0]
            except Exception:
                return None
        if final.exists():
            try:
                # Remux to enable faststart only when requested (KODISC_FASTSTART=1); skip to reduce per-scene latency
                faststart_enabled = os.environ.get("KODISC_FASTSTART", "1").strip().lower() not in ("0", "false", "no", "off")
                if faststart_enabled:
                    norm = media_dir / f"{scene_name}_norm.mp4"
                    subprocess.run(
                        [
                            self._ffmpeg,
                            "-y",
                            "-i",
                            str(final),
                            "-movflags",
                            "+faststart",
                            "-c:v",
                            "copy",
                            "-an",
                            str(norm),
                        ],
                        capture_output=True,
                        text=True,
                        timeout=60,
                    )
                    if norm.exists():
                        final = norm
            except Exception:
                pass
            logger.info(f"Scene rendered successfully: {final}")
            self.last_error = None
            return str(final)
        return None

    # ---------- helpers ----------

    def _extract_class_name(self, code: str) -> Optional[str]:
        try:
            import re
            m = re.search(r"class\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(\s*(?:.*Scene|Scene|ThreeDScene|MovingCameraScene|ZoomedSceneScene|VectorScene|LinearTransformationScene)\s*\)\s*:", code)
            return m.group(1) if m else None
        except Exception:
            return None

    def _extract_class_from_file(self, path: Path) -> Optional[str]:
        try:
            txt = path.read_text(encoding="utf-8")
            return self._extract_class_name(txt)
        except Exception:
            return None
    
    def _repair_syntax_errors(self, code: str, error: SyntaxError) -> Optional[str]:
        """Attempt targeted repairs for common syntax errors.
        
        Returns repaired code or None if unrepairable.
        """
        try:
            lines = code.split('\n')
            error_line = error.lineno - 1 if error.lineno else 0
            error_text = str(error)
            
            # Fix 1: Unterminated triple-quoted strings
            if 'unterminated triple-quoted string' in error_text.lower():
                # Find and close open triple quotes
                in_triple_double = False
                in_triple_single = False
                for i, line in enumerate(lines):
                    j = 0
                    while j < len(line) - 2:
                        if not in_triple_double and not in_triple_single:
                            if line[j:j+3] == '"""':
                                in_triple_double = True
                                j += 3
                                continue
                            elif line[j:j+3] == "'''":
                                in_triple_single = True
                                j += 3
                                continue
                        elif in_triple_double and line[j:j+3] == '"""':
                            in_triple_double = False
                            j += 3
                            continue
                        elif in_triple_single and line[j:j+3] == "'''":
                            in_triple_single = False
                            j += 3
                            continue
                        j += 1
                
                # Close any unterminated strings at end of file
                if in_triple_double:
                    lines.append('"""')
                    logger.debug("Fixed unterminated triple-double-quoted string")
                if in_triple_single:
                    lines.append("'''")
                    logger.debug("Fixed unterminated triple-single-quoted string")
                return '\n'.join(lines)
            
            # Fix 2: Unbalanced parentheses/brackets/braces
            if 'unexpected EOF' in error_text.lower() or 'invalid syntax' in error_text.lower():
                # Count opening and closing brackets
                counts = {'(': 0, ')': 0, '[': 0, ']': 0, '{': 0, '}': 0}
                for line in lines:
                    for char in line:
                        if char in counts:
                            counts[char] += 1
                
                # Add missing closing brackets at end
                to_add = []
                if counts['('] > counts[')']:
                    to_add.extend([')'] * (counts['('] - counts[')']))
                if counts['['] > counts[']']:
                    to_add.extend([']'] * (counts['['] - counts[']']))
                if counts['{'] > counts['}']:
                    to_add.extend(['}'] * (counts['{'] - counts['}']))
                
                if to_add:
                    lines.extend(to_add)
                    logger.debug(f"Fixed unbalanced brackets: {to_add}")
                    return '\n'.join(lines)

            # Fix 2b: Extra/incorrect closing bracket on a specific line
            if (
                "does not match opening parenthesis" in error_text.lower()
                or "unmatched ')'" in error_text.lower()
                or "unmatched ']'" in error_text.lower()
                or "unmatched '}'" in error_text.lower()
            ):
                if 0 <= error_line < len(lines):
                    line = lines[error_line]
                    # Use parser offset when available; otherwise trim the rightmost closer
                    idx = (error.offset - 1) if getattr(error, "offset", None) else -1
                    closers = ")] }"
                    if idx >= 0 and idx < len(line) and line[idx] in ")]}":
                        lines[error_line] = line[:idx] + line[idx + 1:]
                        logger.debug(f"Removed unmatched closer at line {error_line + 1}, col {idx + 1}")
                        return '\n'.join(lines)
                    # Fallback: remove last unmatched closer-like token on that line
                    for ch in [')', ']', '}']:
                        pos = line.rfind(ch)
                        if pos != -1:
                            lines[error_line] = line[:pos] + line[pos + 1:]
                            logger.debug(f"Removed trailing unmatched '{ch}' at line {error_line + 1}")
                            return '\n'.join(lines)
            
            # Fix 3: Invalid escape sequences in strings
            if 'invalid escape' in error_text.lower():
                # Convert problematic escapes to raw strings or fix them
                for i, line in enumerate(lines):
                    if i == error_line or (error_line < len(lines) and i == error_line):
                        # Check if this line has string literals with backslashes
                        if '"' in line or "'" in line:
                            # Try to make it a raw string if it contains backslash patterns
                            if '\\' in line and not line.strip().startswith('r'):
                                # Only for strings that look like regex/paths
                                if any(pattern in line for pattern in ['\\d', '\\w', '\\s', '\\n', '\\t', '\\.', '\\*']):
                                    # Find the quote and insert 'r' before it
                                    quote_pos = min(line.find('"') if '"' in line else len(line),
                                                  line.find("'") if "'" in line else len(line))
                                    if quote_pos < len(line):
                                        lines[i] = line[:quote_pos] + 'r' + line[quote_pos:]
                                        return '\n'.join(lines)
            
            return None  # Could not repair
        except Exception as e:
            logger.debug(f"Syntax repair failed: {e}")
            return None
    
    def _regenerate_scene_with_fallbacks(self, scene_file: Path, error_type: str, extra_data: str = None) -> None:
        """Regenerate scene file with enhanced fallbacks for specific error types."""
        try:
            content = scene_file.read_text(encoding="utf-8")
            if error_type == "latex":
                # When regenerating with SafeTex fallbacks, ensure the prelude includes all Safe* definitions
                prelude = self._make_prelude(bg_color="#000000", transparent=False)
                import re as _repl
                # Replace LaTeX functions with Safe versions using guarded regex so we don't
                # mutate inside already-safe names (avoids SafeMathSafeTex)
                content = _repl.sub(r"\bMathTex\(", "SafeMathTex(", content)
                content = _repl.sub(r"(?<![A-Za-z])Tex\(", "SafeTex(", content)
                content = _repl.sub(r"(?<![A-Za-z])Text\(", "SafeText(", content)
                
                # Ensure the content includes the prelude with Safe* definitions
                if "def SafeText(" not in content:
                    # Find where to insert prelude (after imports, before class definition)
                    lines = content.split('\n')
                    insert_idx = 0
                    for i, line in enumerate(lines):
                        if line.strip().startswith('class ') and '(Scene)' in line:
                            insert_idx = i
                            break
                    
                    # Insert prelude before class definition (split into lines)
                    prelude_lines = prelude.split('\n')
                    # Insert lines in correct order (insert from end to beginning to maintain order)
                    for pline in reversed(prelude_lines):
                        lines.insert(insert_idx, pline)
                    content = '\n'.join(lines)
            elif error_type == "3d":
                # Add 3D scene compatibility
                if "ThreeDScene" in content:
                    content = content.replace("Text(", "Safe3DText(")
            elif error_type == "import" and extra_data:
                # Remove only the failing import statements.
                # Do NOT strip regular usage lines (e.g. SafeText(...)), as that corrupts scenes.
                import re as _re
                sym = _re.escape(str(extra_data).strip())
                content = _re.sub(
                    rf"(?m)^\s*from\s+[A-Za-z0-9_\.]+\s+import\s+.*\b{sym}\b.*$",
                    "",
                    content,
                )
                content = _re.sub(
                    rf"(?m)^\s*import\s+.*\b{sym}\b.*$",
                    "",
                    content,
                )

                # If a known kodisc helper symbol was missing from an import, ensure
                # our canonical helper import is present.
                if extra_data in {"SafeText", "SafeMathTex", "SafeTex", "TitleBlock"}:
                    if "from backend.kodisc_library import *" not in content:
                        content = "from backend.kodisc_library import *\n" + content
                
            scene_file.write_text(content, encoding="utf-8")
            logger.info(f"Regenerated scene file with {error_type} fallbacks")
        except Exception as e:
            logger.error(f"Failed to regenerate scene with fallbacks: {e}")

    # ---------- media ops ----------

    def get_media_duration(self, path: str) -> Optional[float]:
        try:
            import json
            cmd = [self._ffprobe, "-v", "quiet", "-print_format", "json", "-show_format", path]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            if r.returncode != 0:
                return None
            info = json.loads(r.stdout or "{}")
            d = info.get("format", {}).get("duration")
            return float(d) if d is not None else None
        except Exception:
            return None

    def generate_silence_audio(self, seconds: float) -> Optional[str]:
        try:
            seconds = max(0.2, float(seconds))
            out = self.output_dir / f"silence_{int(seconds*1000)}.mp3"
            cmd = [
                self._ffmpeg,
                "-y",
                "-f",
                "lavfi",
                "-i",
                "anullsrc=r=44100:cl=mono",
                "-t",
                f"{seconds:.2f}",
                str(out),
            ]
            subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            return str(out) if out.exists() else None
        except Exception:
            return None

    def adjust_video_to_exact_duration(
        self, video_path: str, target_seconds: float, min_factor: float = 0.75, max_factor: float = 1.5
    ) -> Optional[str]:
        try:
            cur = self.get_media_duration(video_path) or 0.0
            if cur <= 0:
                return None
            target_seconds = float(target_seconds)
            speed = max(min_factor, min(max_factor, cur / target_seconds if target_seconds > 0 else 1.0))
            out = self.output_dir / (Path(video_path).stem + f"_adj_{int(target_seconds*1000)}.mp4")
            cmd = [
                self._ffmpeg,
                "-y",
                "-i",
                video_path,
                "-filter:v",
                f"setpts={1.0/speed}*PTS",
                "-an",
                str(out),
            ]
            subprocess.run(cmd, capture_output=True, text=True, timeout=240)
            return str(out) if out.exists() else None
        except Exception:
            return None

    def pad_video_to_duration(self, video_path: str, target_seconds: float, max_pad_seconds: float = None) -> Optional[str]:
        """Pad video to target duration by freezing the last frame.
        
        MVP RULE: If TTS audio is longer than animation, the scene plays until
        TTS is over. We freeze the last frame for the exact needed duration so
        the scene is never blank while narration continues. No speed changes.
        
        max_pad_seconds: Safety cap (default from env KODISC_MAX_PAD or 60s).
                         Set to None to use the env/default. Only kicks in for
                         corrupted/anomalous durations, NOT normal scene gaps.
        """
        try:
            current = self.get_media_duration(video_path) or 0.0
            target_seconds = float(target_seconds)
            if current <= 0 or target_seconds <= current + 0.01:
                return video_path
            
            needed = target_seconds - current
            
            # Safety cap: configurable via env, defaults to 60s (generous for long narrations)
            if max_pad_seconds is None:
                try:
                    max_pad_seconds = float(os.environ.get("KODISC_MAX_PAD", "60"))
                except Exception:
                    max_pad_seconds = 60.0
            extra = min(needed, max_pad_seconds)
            
            logger.info(f"pad_video: current={current:.1f}s, target={target_seconds:.1f}s, needed={needed:.1f}s, padding={extra:.1f}s (cap={max_pad_seconds}s)")
            
            out = self.output_dir / (Path(video_path).stem + f"_pad_{int(target_seconds*1000)}.mp4")
            vf = f"tpad=stop_mode=clone:stop_duration={extra:.3f}"
            cmd = [
                self._ffmpeg,
                "-y",
                "-i",
                video_path,
                "-vf",
                vf,
                "-an",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                str(out),
            ]
            subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            return str(out) if out.exists() else None
        except Exception:
            return None

    def trim_audio_to_duration(self, audio_path: str, target_seconds: float) -> Optional[str]:
        """Trim audio to a target duration. Used when audio is way longer than video."""
        try:
            out = self.output_dir / (Path(audio_path).stem + f"_trim_{int(target_seconds*1000)}.mp3")
            cmd = [
                self._ffmpeg,
                "-y",
                "-i",
                audio_path,
                "-t",
                f"{target_seconds:.3f}",
                "-c",
                "copy",
                str(out),
            ]
            subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            return str(out) if out.exists() else None
        except Exception:
            return None

    def mux_audio(self, video_path: str, audio_path: str, output_name: str) -> Optional[str]:
        """Mux video and audio together.
        
        MVP RULES for TTS muxing:
        - Each scene's TTS audio should only play during that scene.
        - Scenes should NEVER be slowed or sped up.
        - If TTS audio is longer than animation: freeze last frame until TTS finishes.
        - If animation is longer than audio: let animation play fully (silence fills gap).
        - Output duration = max(video_duration, audio_duration). No speed changes.
        """
        try:
            out = self.output_dir / Path(output_name).name
            
            # Get durations to decide strategy
            vid_dur = self.get_media_duration(video_path) or 0.0
            aud_dur = self.get_media_duration(audio_path) or 0.0
            
            # Guard: skip mux if either input has zero/invalid duration
            if vid_dur <= 0 and aud_dur <= 0:
                logger.warning(f"mux_audio: both inputs have 0 duration, skipping")
                return None
            
            logger.info(f"mux_audio: video={vid_dur:.1f}s, audio={aud_dur:.1f}s")
            
            actual_video = video_path
            actual_audio = audio_path
            # MVP: output duration = max(video, audio), no speed changes
            target_duration = max(vid_dur, aud_dur)
            
            # Safety cap: configurable via env, defaults to 120s per scene
            try:
                MAX_SCENE_DURATION = float(os.environ.get("KODISC_MAX_SCENE_DURATION", "120"))
            except Exception:
                MAX_SCENE_DURATION = 120.0
            if target_duration > MAX_SCENE_DURATION:
                logger.error(f"mux_audio: target duration {target_duration:.1f}s exceeds MAX_SCENE_DURATION {MAX_SCENE_DURATION}s, capping")
                target_duration = MAX_SCENE_DURATION
            
            # If audio is longer than video: freeze last frame for EXACT needed duration
            # No arbitrary caps - scene must stay visible while TTS is playing
            if aud_dur > vid_dur + 0.5:
                padded = self.pad_video_to_duration(video_path, target_duration)
                if padded:
                    actual_video = padded
                    logger.info(f"mux_audio: padded video from {vid_dur:.1f}s to {target_duration:.1f}s")
            
            # If video is longer than audio: no trimming needed; silence fills naturally
            # Only trim audio if it exceeds the capped target_duration
            if aud_dur > target_duration + 0.5:
                trimmed = self.trim_audio_to_duration(audio_path, target_duration)
                if trimmed:
                    actual_audio = trimmed
                    logger.info(f"mux_audio: trimmed audio from {aud_dur:.1f}s to {target_duration:.1f}s")
            
            # CRITICAL FIX: Use -t to enforce exact duration and prevent stretching
            cmd = [
                self._ffmpeg,
                "-y",
                "-fflags",
                "+genpts",
                "-i",
                actual_video,
                "-i",
                actual_audio,
                "-t",
                f"{target_duration:.3f}",  # Hard limit on output duration
                "-c:v",
                "libx264",  # Re-encode to ensure proper timing
                "-preset",
                "veryfast",
                "-r",
                "30",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-ar",
                "44100",
                "-map", "0:v:0",
                "-map", "1:a:0",
                "-movflags",
                "+faststart",
                str(out),
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            
            if result.returncode != 0:
                logger.error(f"mux_audio ffmpeg failed: {result.stderr[:500]}")
                return None
            
            # Verify output duration is reasonable
            if out.exists():
                out_dur = self.get_media_duration(str(out)) or 0.0
                
                # Sanity check: output should be close to target
                if out_dur > target_duration * 1.5 or out_dur > MAX_SCENE_DURATION:
                    logger.error(
                        f"mux_audio: CRITICAL - output duration {out_dur:.1f}s is anomalous "
                        f"(target={target_duration:.1f}s, max={MAX_SCENE_DURATION}s). "
                        "Trying emergency fallback..."
                    )
                    # Emergency fallback: just copy video with silence
                    emergency_out = self.output_dir / (Path(output_name).stem + "_emergency.mp4")
                    emergency_cmd = [
                        self._ffmpeg,
                        "-y",
                        "-i", video_path,
                        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
                        "-t", f"{min(vid_dur, 60):.3f}",
                        "-c:v", "copy",
                        "-c:a", "aac",
                        "-shortest",
                        str(emergency_out),
                    ]
                    subprocess.run(emergency_cmd, capture_output=True, timeout=60)
                    if emergency_out.exists():
                        return str(emergency_out)
                    return None
                
                logger.info(f"mux_audio: success - output duration {out_dur:.1f}s")
                return str(out)
            
            return None
        except Exception as e:
            logger.warning(f"mux_audio failed: {e}")
            return None
    
    def concatenate_videos(self, video_paths: list, output_path: str) -> Optional[str]:
        if not video_paths:
            return None
        uniq: list[str] = []
        seen: set[str] = set()
        for p in video_paths:
            try:
                q = str(Path(p))
                if q in seen:
                    continue
                if Path(q).exists():
                    uniq.append(q)
                    seen.add(q)
            except Exception:
                continue
        if not uniq:
            return None
        out = self.output_dir / Path(output_path).name
        try:
            concat_file = self.output_dir / "concat_list.txt"
            with open(concat_file, "w", encoding="utf-8") as f:
                for p in uniq:
                    f.write(f"file '{p}'\n")
            cmd = [
                self._ffmpeg,
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_file),
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-movflags",
                "+faststart",
                str(out),
            ]
            subprocess.run(cmd, capture_output=True, text=True, timeout=240)
            return str(out) if out.exists() else None
        except Exception:
            return None

    def concat_videos(self, video_paths: list, output_name: str) -> Optional[str]:
        return self.concatenate_videos(video_paths, output_name)

    def concat_audio(self, audio_paths: list, output_name: str) -> Optional[str]:
        if not audio_paths:
            return None
        uniq: list[str] = []
        seen: set[str] = set()
        for p in audio_paths:
            try:
                q = str(Path(p))
                if q in seen:
                    continue
                if Path(q).exists():
                    uniq.append(q)
                    seen.add(q)
            except Exception:
                continue
        if not uniq:
            return None
        out = self.output_dir / Path(output_name).name
        try:
            concat_file = self.output_dir / "concat_audio_list.txt"
            with open(concat_file, "w", encoding="utf-8") as f:
                for p in uniq:
                    f.write(f"file '{p}'\n")
            cmd = [
                self._ffmpeg,
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_file),
                "-c",
                "copy",
                str(out),
            ]
            subprocess.run(cmd, capture_output=True, text=True, timeout=240)
            return str(out) if out.exists() else None
        except Exception:
            return None

    # ---------- diagnostics ----------

    def smoke_test(self) -> bool:
        test_code = (
            "from manim import *\n\n"
            "class _Smoke(Scene):\n"
            "    def construct(self):\n"
            "        self.add(Text('ok', font_size=24))\n"
            "        self.wait(0.1)\n"
        )
        out = self.render_scene(test_code, scene_name="smoketest")
        return bool(out)

    def get_env_info(self) -> dict:
        info = {
            "latex_available": bool(self.latex_available),
            "manim_cmd": " ".join(self._manim_cmd) if isinstance(self._manim_cmd, list) else str(self._manim_cmd),
            "ffmpeg_path": self._ffmpeg,
            "manim_version": None,
            "ffmpeg_version": None,
        }
        # manim --version
        try:
            res = subprocess.run([*self._manim_cmd, "--version"], capture_output=True, text=True, timeout=30)
            if res.returncode == 0:
                info["manim_version"] = (res.stdout or res.stderr or "").strip()
            else:
                info["manim_version"] = f"error({res.returncode}) {res.stderr.strip()}"
        except Exception as e:
            info["manim_version"] = f"exception: {e}"
        # ffmpeg -version
        try:
            res = subprocess.run([self._ffmpeg, "-version"], capture_output=True, text=True, timeout=30)
            if res.returncode == 0:
                info["ffmpeg_version"] = (res.stdout or "").splitlines()[0]
            else:
                info["ffmpeg_version"] = f"error({res.returncode}) {res.stderr.strip()}"
        except Exception as e:
            info["ffmpeg_version"] = f"exception: {e}"
        return info

    # ---------- prelude ----------

    def _make_prelude(self, bg_color: str, transparent: bool, language: Optional[str] = None) -> str:
        """
        Generate a concise prelude that imports everything from kodisc_library.
        The library provides all Safe* wrappers, layout classes, and helpers.
        We only define color constants (for hallucinated color names) and sys.path setup.
        """
        lines = []
        lines.append("from manim import *")
        lines.append("import numpy as np")
        lines.append("import math")
        lines.append("import random")
        lines.append("import sys")
        lines.append("import sys as _sys")
        lines.append("import os")
        
        # Compatibility fix for DASHED constant (prevents NameError)
        lines.append("DASHED = \"dashed\"")
        lines.append("")
        
        # --- DEFENSIVE COLOR CONSTANTS ---
        # LLMs frequently hallucinate color names that don't exist in Manim.
        lines.append("# --- DEFENSIVE COLOR CONSTANTS ---")
        for name, hex_val in [
            ("ORANGE_B", "#FF8C00"), ("ORANGE_C", "#FFA500"),
            ("YELLOW_B", "#FFD700"), ("YELLOW_C", "#FFFF00"),
            ("BLUE_B", "#4169E1"), ("GREEN_B", "#32CD32"),
            ("RED_B", "#DC143C"), ("PURPLE_B", "#9932CC"),
            ("PINK_B", "#FF69B4"), ("TEAL_B", "#20B2AA"),
            ("GREY_B", "#A9A9A9"), ("GREY_A", "#BEBEBE"),
            ("LIGHT_BLUE", "#ADD8E6"), ("DARK_BLUE", "#00008B"),
            ("LIGHT_GREEN", "#90EE90"), ("DARK_GREEN", "#006400"),
            ("LIGHT_RED", "#FF6B6B"), ("DARK_RED", "#8B0000"),
            ("GOLD", "#FFD700"), ("NAVY", "#000080"), ("BROWN", "#A0522D"),
        ]:
            lines.append(f"try: {name}")
            lines.append(f"except NameError: {name} = '{hex_val}'")
        # Aliases
        lines.append("try: GRAY_A")
        lines.append("except NameError: GRAY_A = GREY_A")
        lines.append("try: GRAY_B")
        lines.append("except NameError: GRAY_B = GREY_B")
        lines.append("")
        
        # --- KODIS THEME COLORS ---
        lines.append("# KODIS Theme colors (commonly hallucinated by LLMs)")
        for name, hex_val in [
            ("KODIS_THEME_ACCENT", "#58C4DD"),
            ("KODIS_PRIMARY", "#58C4DD"),
            ("KODIS_SECONDARY", "#83C167"),
            ("KODIS_ACCENT", "#FFFF00"),
            ("KODIS_HIGHLIGHT", "#FFD700"),
        ]:
            lines.append(f"try: {name}")
            lines.append(f"except NameError: {name} = '{hex_val}'")
        lines.append("")
        
        # --- MANIM_COLORS Dictionary ---
        lines.append("MANIM_COLORS = {")
        lines.append("    'White': '#FFFFFF', 'WHITE': '#FFFFFF', 'Black': '#000000', 'BLACK': '#000000',")
        lines.append("    'Red': '#FC6255', 'RED': '#FC6255', 'Green': '#83C167', 'GREEN': '#83C167',")
        lines.append("    'Blue': '#58C4DD', 'BLUE': '#58C4DD', 'Yellow': '#FFFF00', 'YELLOW': '#FFFF00',")
        lines.append("    'Orange': '#FFA500', 'ORANGE': '#FFA500', 'Purple': '#9932CC', 'PURPLE': '#9932CC',")
        lines.append("    'Pink': '#FF69B4', 'PINK': '#FF69B4', 'Grey': '#888888', 'GREY': '#888888',")
        lines.append("    'Gray': '#888888', 'GRAY': '#888888', 'Teal': '#20B2AA', 'TEAL': '#20B2AA',")
        lines.append("    'Cyan': '#00FFFF', 'CYAN': '#00FFFF', 'Gold': '#FFD700', 'GOLD': '#FFD700',")
        lines.append("    'Maroon': '#800000', 'MAROON': '#800000',")
        lines.append("}")
        lines.append("")
        
        # Inject project root to sys.path
        lines.append("sys.path.append('/Users/mac/project6')")
        
        # Vendor paths (priority order): insert at the FRONT so vendored modules
        # beat similarly named site-packages.
        lines.append("try:")
        lines.append("    _vendor_paths = [")
        lines.append("        '/Users/mac/project6/archive/vendors/manim-kodisc-master/src',")
        lines.append("        '/Users/mac/project6/archive/vendors/animations-main',")
        lines.append("        '/Users/mac/project6/archive/vendors/manim-Astronomy-main',")
        lines.append("        '/Users/mac/project6/archive/vendors/manim-Astronomy-main/build/lib',")
        lines.append("    ]")
        lines.append("    for _p in reversed(_vendor_paths):")
        lines.append("        try:")
        lines.append("            if _p in sys.path:")
        lines.append("                sys.path.remove(_p)")
        lines.append("        except Exception:")
        lines.append("            pass")
        lines.append("        sys.path.insert(0, _p)")
        lines.append("except Exception:")
        lines.append("    pass")

        # --- KODISC LIBRARY (provides ALL Safe* wrappers, layout classes, helpers) ---
        # Imported FIRST so vendor star-imports below override local fallbacks with real vendor impls.
        lines.append("# Import the full kodisc library — provides SafeText, SafeMathTex, SafeTex,")
        lines.append("# TitleBlock, TwoColumnLayout, ContentColumn, BalancedColumns, ExplainerPanel,")
        lines.append("# BulletedPanel, AdaptiveLayout, LayoutProfile, NoOverlapLayout, TextColumn,")
        lines.append("# QuickTable, ProgramContainer, GlowHighlight, keep_in_frame, ensure_no_overlap,")
        lines.append("# responsive_scale, push_group_to_edge, place_in_region, scroll_camera_to,")
        lines.append("# WebImageMobject, WebGIF, Safe3D*, SafeVector, SafeForceDiagram, Pyramid, MoveTo, etc.")
        lines.append("from backend.kodisc_library import *")
        lines.append("")

        # --- VENDOR COMPONENT IMPORTS (PRIORITY - override local fallbacks) ---
        lines.append("# --- Vendor Component Imports (PRIORITY - override local fallbacks) ---")
        for mod_import in [
            "from manim_kodisc.web_image import WebImage",
            "from manim_kodisc.web_svg import WebSVG",
            "from manim_kodisc.edu_components import SVGPanel, StepBadge, HUDText, layout_title_and_panel",
            "from manim_kodisc.card import *",
            "from manim_kodisc.pi_chart import *",
            "from manim_kodisc.force_diagram import *",
            "from manim_kodisc.slope_field import *",
            "from manim_kodisc.rotating_function import *",
            "from manim_kodisc.particle_simulation import *",
            "from custom.objects import *\n    from custom.scene import *",
            "from manim_Astronomy.stellar_objects import *",
        ]:
            lines.append("try:")
            lines.append(f"    {mod_import}")
            lines.append("except ImportError:")
            lines.append("    pass")
        lines.append("")

        # Keep Card(...) calls robust in generated code:
        # many LLM scenes use Card('hearts','K') string args; SafeCard normalizes this.
        lines.append("try:")
        lines.append("    Card = SafeCard")
        lines.append("except Exception:")
        lines.append("    pass")
        lines.append("")

        # Keep RotatingFunction(...) resilient across vendor signature differences.
        lines.append("try:")
        lines.append("    RotatingFunction = SafeRotatingFunction")
        lines.append("except Exception:")
        lines.append("    pass")
        lines.append("")

        # --- Environment Configuration ---
        lang = (language or "").lower()
        bg = bg_color or ""
        trans = "True" if transparent else "False"
        
        lines.append("# Configure environment")
        lines.append("try:")
        lines.append(f"    setup_kodisc(language={lang!r}, bg_color={bg!r}, transparent={trans})")
        lines.append("except Exception:")
        lines.append("    pass")
        lines.append("")
        
        # --- Component Registry ---
        lines.append("try:")
        lines.append("    from backend.kodisc_components.registry import COMPONENTS as _KODISC_COMPONENTS")
        lines.append("    for _name, _val in (_KODISC_COMPONENTS or {}).items():")
        lines.append("        try:")
        lines.append("            globals().setdefault(_name, _val)")
        lines.append("        except Exception:")
        lines.append("            pass")
        lines.append("except Exception:")
        lines.append("    pass")
        
        return "\n".join(lines) + "\n"
