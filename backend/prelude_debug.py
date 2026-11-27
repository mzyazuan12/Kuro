from manim import *
from manim import config as _cfg
from manim import rate_functions as rf
import numpy as np
import sys as _sys, types as _types

# Define missing color constants
try:
    BROWN
except NameError:
    BROWN = '#A0522D'
try:
    OXYGEN
except NameError:
    OXYGEN = '#FF6B6B'
try:
    CARBON
except NameError:
    CARBON = '#2C2C2C'
try:
    NITROGEN
except NameError:
    NITROGEN = '#3050F8'
try:
    HYDROGEN
except NameError:
    HYDROGEN = '#FFFFFF'

# Fast timing constants - enforced unless SLOW=True flag is used
FAST_RT = 0.6      # default animation run time (seconds)
FAST_WAIT = 0.4    # default wait
TURN_RT = 0.8      # camera/object rotates
MAX_PLAY = 0.8     # maximum play duration
MAX_WAIT = 0.8     # maximum wait duration

def _clamp_duration(duration, max_duration=MAX_WAIT):
    try:
        return min(float(duration), max_duration)
    except (ValueError, TypeError):
        return max_duration

def _ensure_fast_play_kwargs(kwargs):
    if 'run_time' not in kwargs and not kwargs.get('SLOW', False):
        kwargs['run_time'] = FAST_RT
    elif 'run_time' in kwargs and not kwargs.get('SLOW', False):
        kwargs['run_time'] = _clamp_duration(kwargs['run_time'], MAX_PLAY)
    return kwargs

# Import 3D surface components
try:
    from manim import ParametricSurface, Surface, ThreeDAxes, ThreeDScene
    from manim import Sphere, Cube, Cylinder, Cone
    _3D_AVAILABLE = True
except ImportError:
    _3D_AVAILABLE = False

_LANG = ''
_FONT_STACKS = {
    'zh': ['PingFang SC', 'Noto Sans CJK SC', 'Hiragino Sans GB', 'Arial Unicode MS', 'Helvetica'],
    'ja': ['Hiragino Sans', 'Yu Gothic', 'Noto Sans CJK JP', 'Arial Unicode MS', 'Helvetica'],
    'ko': ['Apple SD Gothic Neo', 'NanumGothic', 'Noto Sans CJK KR', 'Arial Unicode MS', 'Helvetica'],
    'ar': ['Geeza Pro', 'Noto Naskh Arabic', 'Arial', 'Helvetica'],
    'he': ['Arial Hebrew', 'Noto Sans Hebrew', 'Arial', 'Helvetica'],
    'default': ['Helvetica', 'Arial', 'DejaVu Sans']
}
def _pick_font_for_lang(lang: str) -> str:
    try:
        l=(lang or '').lower()
        if l in _FONT_STACKS: return _FONT_STACKS[l][0]
        if l.startswith('zh'): return _FONT_STACKS['zh'][0]
        return _FONT_STACKS['default'][0]
    except Exception:
        return 'Helvetica'
_DEFAULT_FONT = _pick_font_for_lang(_LANG)

# Background (best-effort)
try:
    _cfg.background_color = '#000000'
except Exception:
    pass

# Ensure visible text on white backgrounds
try:
    _bg_str=str(_cfg.background_color).lower()
    if any(x in _bg_str for x in ['#fff','#ffffff','white','rgb(255','rgb(1']):
        for ctor in (Text, Tex, MathTex, MarkupText, DecimalNumber, Integer, Paragraph):
            try:
                ctor.set_default(color=BLACK)
            except Exception:
                pass
except Exception:
    pass
_LATEX_OK = True
# Enhanced LaTeX availability check
def _check_latex_runtime():
    try:
        import subprocess as _sp
        result = _sp.run(['latex', '--version'], capture_output=True, timeout=5)
        return result.returncode == 0
    except Exception:
        return False
_RUNTIME_LATEX_OK = _LATEX_OK and _check_latex_runtime()
try:
    _TextOriginal=Text; _TitleOriginal=Title; _TexOriginal=Tex; _MathTexOriginal=MathTex; _MarkupTextOriginal=MarkupText; _DecimalNumberOriginal=DecimalNumber; _IntegerOriginal=Integer; _ParagraphOriginal=Paragraph
except Exception:
    _TextOriginal=_TitleOriginal=_TexOriginal=_MathTexOriginal=_MarkupTextOriginal=_DecimalNumberOriginal=_IntegerOriginal=_ParagraphOriginal=None
def _ensure_visible_color_in_kwargs(kwargs):
    try:
        bg=str(_cfg.background_color).lower()
        if any(x in bg for x in ['#fff','#ffffff','white','rgb(255','rgb(1']):
            if kwargs.get('color') in (None, WHITE, '#fff', '#ffffff'):
                kwargs['color']=BLACK
    except Exception:
        pass
    return kwargs
def SafeText(text,*args,**kwargs):
    try:
        if not kwargs.get('font'): kwargs['font']=_DEFAULT_FONT
        kwargs=_ensure_visible_color_in_kwargs(kwargs)
        ctor=_TextOriginal or Text
        return ctor(str(text),*args,**kwargs)
    except Exception:
        try:
            return (Text if _TextOriginal is None else _TextOriginal)(str(text))
        except Exception:
            return VGroup()
def SafeTitle(text, font_size=44, include_underline=True, **kwargs):
    t=SafeText(text,font_size=font_size,**kwargs)
    try:
        t.to_edge(UP)
    except Exception:
        pass
    if include_underline:
        try:
            fw=float(getattr(_cfg,'frame_width',14.22))
            y=t.get_bottom()[1]-0.1
            ln=Line([-fw/2+0.5,y,0],[fw/2-0.5,y,0]).set_stroke(opacity=0.25)
            g=VGroup(t,ln); g.to_edge(UP); return g
        except Exception:
            return t
    return t
def SafeTex(*args,**kwargs):
    kwargs=_ensure_visible_color_in_kwargs(kwargs)
    try:
        if _RUNTIME_LATEX_OK and _TexOriginal is not None: 
            return _TexOriginal(*args,**kwargs)
    except Exception as e:
        import logging
        logging.warning(f'LaTeX rendering failed: {e}')
        pass
    # Fallback to formatted text for LaTeX expressions
    s=args[0] if args else ''
    # Basic LaTeX to text conversion
    s = s.replace('\\\\int', '∫').replace('\\\\ln', 'ln').replace('\\\\frac{', '').replace('}', '').replace('\\\\cdot', '·')
    return SafeText(s,font_size=kwargs.get('font_size',32))
def SafeMathTex(*args,**kwargs):
    kwargs=_ensure_visible_color_in_kwargs(kwargs)
    try:
        if _RUNTIME_LATEX_OK and _MathTexOriginal is not None: 
            return _MathTexOriginal(*args,**kwargs)
    except Exception as e:
        import logging
        logging.warning(f'LaTeX rendering failed: {e}')
        pass
    # Enhanced fallback for mathematical expressions
    s=args[0] if args else ''
    # Convert common LaTeX math to Unicode
    s = s.replace('\\\\int', '∫').replace('\\\\ln', 'ln').replace('\\\\frac{1}{x}', '1/x')
    s = s.replace('\\\\cdot', '·').replace('\\\\', '').replace('{', '').replace('}', '')
    return SafeText(s,font_size=kwargs.get('font_size',32))
def SafeSVGMobject(*args,**kwargs):
    try:
        return SVGMobject(*args,**kwargs)
    except Exception:
        return VGroup()

# Web SVG loading with sanitization
def load_web_svg(url, fallback_to_png=True, **kwargs):
    try:
        import requests, re, os, tempfile
        # Fetch SVG content
        response = requests.get(url, timeout=15, headers={'User-Agent': 'Mozilla/5.0 (compatible; ManimSVGLoader/1.0)'})
        response.raise_for_status()
        svg_content = response.text
        # Sanitize content
        svg_content = re.sub(r'<\s*script\b.*?</\s*script\s*>', '', svg_content, flags=re.I | re.S)
        svg_content = re.sub(r'\son\w+\s*=\s*[\'\"][^\'\"]*[\'\"]*', '', svg_content)
        # Write to temporary file
        fd, temp_path = tempfile.mkstemp(suffix='.svg', prefix='manim_svg_')
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(svg_content)
        # Create SVGMobject
        try:
            svg_obj = SVGMobject(temp_path, **kwargs)
            os.unlink(temp_path)
            return svg_obj
        except Exception:
            os.unlink(temp_path)
            if fallback_to_png:
                return SafeText('SVG (fallback)')
            raise
    except Exception:
        return SafeText('WebSVG')

def WebSVG(url, **kwargs):
    return load_web_svg(url, **kwargs)
# Enhanced 3D scene detection and setup with performance optimizations
def _setup_3d_scene_if_needed():
    try:
        # Check if we're in a 3D scene context
        import inspect
        frame = inspect.currentframe()
        while frame:
            if 'self' in frame.f_locals:
                scene_obj = frame.f_locals['self']
                if hasattr(scene_obj, '__class__') and 'ThreeDScene' in str(scene_obj.__class__.__mro__):
                    # Configure optimized 3D scene settings for performance
                    try:
                        # Set optimal camera orientation for wormhole visualization
                        scene_obj.set_camera_orientation(phi=75*DEGREES, theta=-45*DEGREES, distance=8)
                        # Use faster rendering settings
                        if hasattr(scene_obj, 'renderer'):
                            scene_obj.renderer.camera.light_source.move_to([0, 0, 10])
                        # Optimize for quick 3D object display
                        scene_obj._3d_optimized = True
                    except Exception:
                        pass
                    return True
            frame = frame.f_back
        return False
    except Exception:
        return False

def _optimize_3d_performance():
    try:
        # Ultra-aggressive 3D rendering settings for instant display
        import manim
        import os
        
        # Set ultra-low quality for maximum speed (5-10 second display)
        os.environ['KODISC_3D_QUALITY'] = 'ultra_low'
        os.environ['KODISC_SURFACE_RES'] = '4'
        os.environ['KODISC_SPEED'] = 'ultra_fast'
        os.environ['KODISC_FAST_3D'] = '1'
        
        if hasattr(manim.config, 'renderer'):
            # Minimal quality settings for fastest rendering
            manim.config.pixel_height = 480  # Much lower resolution
            manim.config.pixel_width = 854   # Much lower resolution
            manim.config.frame_rate = 15     # Lower frame rate
            
        # Set global 3D performance flags
        if hasattr(manim, 'config'):
            try:
                # Disable quality features for speed
                manim.config.disable_caching = True
                manim.config.write_to_movie = True
            except Exception:
                pass
        return True
    except Exception:
        return False

def _setup_fast_3d_rotation():
    try:
        # Ultra-fast 3D rotation for instant curve display (5-10 seconds max)
        import inspect
        frame = inspect.currentframe()
        while frame:
            if 'self' in frame.f_locals:
                scene_obj = frame.f_locals['self']
                if hasattr(scene_obj, '__class__') and 'ThreeDScene' in str(scene_obj.__class__.__mro__):
                    # Ultra-aggressive rotation settings for instant display
                    try:
                        # Ultra-fast camera movement and rotation
                        scene_obj.camera.frame_rate = 120  # Higher frame rate
                        # Minimal resolution for ultra-fast preview
                        if hasattr(scene_obj, 'renderer'):
                            scene_obj.renderer.camera.resolution_factor = 0.25  # Quarter resolution
                        # Enable ultra-fast rotation mode
                        scene_obj._ultra_fast_mode = True
                        scene_obj._fast_rotation_mode = True
                        
                        # Add ultra-fast 3D display method
                        def ultra_fast_3d_display(obj, run_time=0.5):
                            try:
                                # Ultra-fast transition to 3D perspective
                                scene_obj.move_camera(phi=75*DEGREES, theta=-45*DEGREES, distance=8, run_time=0.1)
                                # Very brief rotation to show 3D structure
                                scene_obj.begin_ambient_camera_rotation(rate=3.0)  # Much faster rotation
                                scene_obj.wait(0.3)  # Very short wait (0.3 seconds)
                                scene_obj.stop_ambient_camera_rotation()
                                return True
                            except Exception:
                                return False
                        scene_obj.ultra_fast_3d_display = ultra_fast_3d_display
                    except Exception:
                        pass
                    return True
            frame = frame.f_back
        return False
    except Exception:
        return False
def Safe3DText(text, **kwargs):
    try:
        # For 3D scenes, ensure text is properly positioned
        t = SafeText(str(text), **kwargs)
        if _setup_3d_scene_if_needed():
            # Initially display text on 2D plane, then transition to 3D
            try:
                # Start with 2D positioning
                t.to_edge(UP)
                # Add method to transition to 3D perspective
                def transition_to_3d():
                    try:
                        # Move text to show all axes clearly
                        t.rotate(PI/6, axis=RIGHT)
                        t.rotate(PI/6, axis=UP)
                        t.shift(OUT * 2)
                        return t
                    except Exception:
                        return t
                t.transition_to_3d = transition_to_3d
            except Exception:
                pass
        return t
    except Exception:
        return SafeText(str(text), **kwargs)

def Safe3DTitle(text, **kwargs):
    try:
        # Enhanced 3D title with proper perspective transition
        title = Safe3DText(str(text), font_size=kwargs.get('font_size', 44), **kwargs)
        if _setup_3d_scene_if_needed():
            try:
                # Position title for 3D scene visibility
                title.to_edge(UP)
                title.shift(OUT * 1.5)
            except Exception:
                pass
        return title
    except Exception:
        return SafeText(str(text), **kwargs)
def SafeParametricSurface(func, u_range=(-2, 2), v_range=(-2, 2), resolution=(4, 4), **kwargs):
    try:
        # Ultra-aggressive 3D performance optimizations for instant display
        _optimize_3d_performance()
        _setup_fast_3d_rotation()
        
        # Ultra-low resolution and simplified settings for 5-10 second display
        kwargs.setdefault('resolution', (4, 4))  # Ultra-low 4x4 resolution
        kwargs.setdefault('fill_opacity', 0.5)   # Lower opacity for speed
        kwargs.setdefault('stroke_width', 0.3)   # Thinner strokes
        kwargs.setdefault('checkerboard_colors', [BLUE_D, BLUE_E])  # Simple colors
        
        # Create ultra-fast parametric surface
        try:
            surface = ParametricSurface(func, u_range=u_range, v_range=v_range, **kwargs)
            
            # Apply ultra-aggressive scaling for 3D scenes
            if _setup_3d_scene_if_needed():
                try:
                    surface.scale(0.8)  # Slightly smaller for better visibility
                    surface.set_fill_opacity(0.5)
                    surface.set_stroke_width(0.3)
                except Exception:
                    pass
            
            return surface
        except Exception as e:
            # Ultra-simple fallback for instant display
            try:
                # Create minimal 3D representation
                fallback = Cube(side_length=2, fill_opacity=0.3, stroke_width=0.5)
                fallback.set_color(BLUE_D)
                return fallback
            except Exception:
                return VGroup()
    except Exception:
        return VGroup()
def HUDText(text, font_size=28):
    try:
        bg=RoundedRectangle(corner_radius=0.2,width=6.5,height=0.9,color=GREY_B,fill_opacity=0.12)
        t=SafeText(str(text),font_size=font_size)
        g=VGroup(bg,t)
        g.arrange(IN,buff=0).to_edge(UP).shift(DOWN*0.8)
        return g
    except Exception:
        return SafeText(str(text),font_size=font_size)
try:
    _CreateOriginal=Create
except Exception:
    _CreateOriginal=None
def Create(mobject,*args,**kwargs):
    try:
        subs=list(getattr(mobject,'submobjects',[]) or [])
        if subs and _CreateOriginal is not None:
            try: return LaggedStart(*[_CreateOriginal(s,*args,**kwargs) for s in subs], lag_ratio=0.1)
            except Exception: pass
        if _CreateOriginal is not None: return _CreateOriginal(mobject,*args,**kwargs)
    except Exception: pass
    try: return FadeIn(mobject)
    except Exception: return AnimationGroup()
try:
    import importlib as _il3
    _manim_mod=_il3.import_module('manim')
    for _name,_val in {'Text':SafeText,'Title':SafeTitle,'Tex':SafeTex,'MathTex':SafeMathTex,'Create':Create}.items():
        try: setattr(_manim_mod,_name,_val)
        except Exception: pass
except Exception:
    pass
Title=SafeTitle
Text=SafeText
Tex=SafeTex
MathTex=SafeMathTex

# Safe fallback definitions for manim_kodisc components
def ExplainerPanel(lines, **kwargs):
    try:
        if isinstance(lines, str): lines = [lines]
        texts = [SafeText(str(line), font_size=24) for line in (lines or [])]
        panel = VGroup(*texts)
        panel.arrange(DOWN, aligned_edge=LEFT, buff=0.2)
        bg = RoundedRectangle(width=panel.width+0.5, height=panel.height+0.3, corner_radius=0.1, fill_opacity=0.1)
        return VGroup(bg, panel)
    except Exception:
        return VGroup()

def TwoColumnLayout(left, right, **kwargs):
    try:
        group = VGroup(left, right)
        group.arrange(RIGHT, buff=1.0)
        return group
    except Exception:
        return VGroup(left, right)

def SVGPanel(path, **kwargs):
    try:
        return SafeSVGMobject(path, **kwargs)
    except Exception:
        return SafeText('SVG')

def StepBadge(number, **kwargs):
    try:
        circle = Circle(radius=0.25, fill_opacity=0.9, color=YELLOW)
        text = SafeText(str(number), font_size=20)
        return VGroup(circle, text)
    except Exception:
        return SafeText(str(number))

def BulletedPanel(title='', items=None, **kwargs):
    try:
        if items is None: items = []
        if isinstance(items, str): items = [items]
        
        # Create title if provided
        components = []
        if title:
            title_text = SafeText(str(title), font_size=28, weight=BOLD)
            components.append(title_text)
        
        # Create bulleted items
        for item in items:
            bullet = SafeText('•', font_size=24, color=YELLOW)
            text = SafeText(str(item), font_size=24)
            bullet_line = VGroup(bullet, text)
            bullet_line.arrange(RIGHT, buff=0.2, aligned_edge=UP)
            components.append(bullet_line)
        
        if not components:
            return VGroup()
        
        # Arrange all components
        panel = VGroup(*components)
        panel.arrange(DOWN, aligned_edge=LEFT, buff=0.3)
        
        # Add background
        bg = RoundedRectangle(
            width=panel.width+0.6, 
            height=panel.height+0.4, 
            corner_radius=0.1, 
            fill_opacity=0.1,
            stroke_color=WHITE,
            stroke_width=1
        )
        bg.move_to(panel.get_center())
        
        return VGroup(bg, panel)
    except Exception:
        return SafeText('BulletedPanel')

def ProgramContainer(title='', code='', bullets=None, **kwargs):
    try:
        components = []
        
        # Add title if provided
        if title:
            title_text = SafeText(str(title), font_size=28, weight=BOLD, color=BLUE)
            components.append(title_text)
        
        # Add code block
        if code:
            code_bg = Rectangle(width=8, height=4, fill_color=BLACK, fill_opacity=0.8, stroke_color=GRAY)
            code_text = SafeText(str(code), font_size=16, font='monospace', color=GREEN)
            code_text.move_to(code_bg.get_center())
            code_group = VGroup(code_bg, code_text)
            components.append(code_group)
        
        # Add bullets if provided
        if bullets:
            if isinstance(bullets, str): bullets = [bullets]
            for bullet in bullets:
                bullet_text = SafeText(f'• {bullet}', font_size=20)
                components.append(bullet_text)
        
        if not components:
            return SafeText('ProgramContainer')
        
        container = VGroup(*components)
        container.arrange(DOWN, aligned_edge=LEFT, buff=0.4)
        return container
    except Exception:
        return SafeText('ProgramContainer')

def QuickTable(headers=None, rows=None, **kwargs):
    try:
        if headers is None: headers = []
        if rows is None: rows = []
        
        table_elements = []
        
        # Create header row
        if headers:
            header_cells = []
            for header in headers:
                cell = Rectangle(width=2, height=0.6, fill_color=BLUE, fill_opacity=0.3)
                # Accept either strings or pre-built Mobjects (avoid rendering "Text('A')" as a string)
                if isinstance(header, Mobject):
                    text = header
                else:
                    text = SafeText(str(header), font_size=18, weight=BOLD)
                text.move_to(cell.get_center())
                header_cells.append(VGroup(cell, text))
            header_row = VGroup(*header_cells)
            header_row.arrange(RIGHT, buff=0)
            table_elements.append(header_row)
        
        # Create data rows
        for row in rows:
            row_cells = []
            for cell_data in row:
                cell = Rectangle(width=2, height=0.6, fill_color=WHITE, fill_opacity=0.1, stroke_color=GRAY)
                if isinstance(cell_data, Mobject):
                    text = cell_data
                else:
                    text = SafeText(str(cell_data), font_size=16)
                text.move_to(cell.get_center())
                row_cells.append(VGroup(cell, text))
            data_row = VGroup(*row_cells)
            data_row.arrange(RIGHT, buff=0)
            table_elements.append(data_row)
        
        if not table_elements:
            return SafeText('QuickTable')
        
        table = VGroup(*table_elements)
        table.arrange(DOWN, buff=0)
        return table
    except Exception:
        return SafeText('QuickTable')

def MatplotPanel(title='', series=None, fn=None, plot_type='line', **kwargs):
    try:
        # Simple fallback visualization
        components = []
        
        if title:
            title_text = SafeText(str(title), font_size=24, weight=BOLD)
            components.append(title_text)
        
        # Create simple plot representation
        plot_bg = Rectangle(width=6, height=4, fill_color=WHITE, fill_opacity=0.9, stroke_color=BLACK)
        plot_text = SafeText(f'{plot_type.title()} Plot', font_size=20, color=BLACK)
        plot_text.move_to(plot_bg.get_center())
        plot_group = VGroup(plot_bg, plot_text)
        components.append(plot_group)
        
        panel = VGroup(*components)
        panel.arrange(DOWN, buff=0.3)
        return panel
    except Exception:
        return SafeText('MatplotPanel')

def AdvancedChart(data=None, chart_type='line', title='', **kwargs):
    try:
        components = []
        
        if title:
            title_text = SafeText(str(title), font_size=24, weight=BOLD)
            components.append(title_text)
        
        # Create chart representation
        chart_bg = Rectangle(width=6, height=4, fill_color=BLUE, fill_opacity=0.1, stroke_color=BLUE)
        chart_text = SafeText(f'{chart_type.title()} Chart', font_size=20)
        chart_text.move_to(chart_bg.get_center())
        chart_group = VGroup(chart_bg, chart_text)
        components.append(chart_group)
        
        chart = VGroup(*components)
        chart.arrange(DOWN, buff=0.3)
        return chart
    except Exception:
        return SafeText('AdvancedChart')

def WebSVG(path, **kwargs):
    try:
        return SVGMobject(path, **kwargs)
    except Exception:
        return SafeText('WebSVG')

def PiChart(data, **kwargs):
    try:
        return SafeText('PiChart')
    except Exception:
        return VGroup()

def SlopeField(func, **kwargs):
    try:
        return SafeText('SlopeField')
    except Exception:
        return VGroup()

def Card(suit, value, face_up=True, **kwargs):
    try:
        # Create card body
        card_body = RoundedRectangle(width=1.2, height=1.8, corner_radius=0.1, 
                                   fill_color=WHITE, fill_opacity=0.9, 
                                   stroke_color=BLACK, stroke_width=2)
        
        if not face_up:
            # Card back - simple pattern
            back_pattern = SafeText('🂠', font_size=48, color=BLUE)
            return VGroup(card_body, back_pattern)
        
        # Suit symbols and colors
        suit_symbols = {
            'Hearts': ('♥', RED), 'HEARTS': ('♥', RED),
            'Diamonds': ('♦', RED), 'DIAMONDS': ('♦', RED),
            'Clubs': ('♣', BLACK), 'CLUBS': ('♣', BLACK),
            'Spades': ('♠', BLACK), 'SPADES': ('♠', BLACK)
        }
        
        symbol, color = suit_symbols.get(str(suit), ('?', BLACK))
        
        # Value text
        value_text = SafeText(str(value), font_size=24, color=color)
        value_text.move_to(card_body.get_corner(UL) + DOWN*0.3 + RIGHT*0.2)
        
        # Suit symbol
        suit_symbol = SafeText(symbol, font_size=20, color=color)
        suit_symbol.next_to(value_text, DOWN, buff=0.1)
        
        # Center symbol for face cards
        center_symbol = SafeText(symbol, font_size=36, color=color)
        center_symbol.move_to(card_body.get_center())
        
        # Bottom right (rotated)
        bottom_value = SafeText(str(value), font_size=16, color=color)
        bottom_suit = SafeText(symbol, font_size=14, color=color)
        bottom_group = VGroup(bottom_value, bottom_suit)
        bottom_group.arrange(UP, buff=0.05)
        bottom_group.rotate(PI)
        bottom_group.move_to(card_body.get_corner(DR) + UP*0.3 + LEFT*0.2)
        
        card = VGroup(card_body, value_text, suit_symbol, center_symbol, bottom_group)
        return card
    except Exception:
        # Fallback to simple rectangle with text
        try:
            rect = RoundedRectangle(width=1.2, height=1.8, fill_color=WHITE, 
                                 fill_opacity=0.8, stroke_color=BLACK)
            text = SafeText(f'{value}\n{suit}', font_size=16)
            return VGroup(rect, text)
        except Exception:
            return SafeText(f'{value} {suit}')

class CardSuit:
    HEARTS = 'Hearts'
    DIAMONDS = 'Diamonds'
    CLUBS = 'Clubs'
    SPADES = 'Spades'

def SafeCard(suit, value, face_up=True, **kwargs):
    try:
        card = Card(suit, value, face_up=face_up, **kwargs)
        # Ensure proper Group/VGroup compatibility
        if hasattr(card, 'submobjects') and len(card.submobjects) > 0:
            return card
        else:
            return VGroup(card)
    except Exception:
        return Card(suit, value, face_up=face_up, **kwargs)

def SafeFlip(card, **kwargs):
    try:
        # Flip animation for cards
        if hasattr(card, 'face_up'):
            card.face_up = not getattr(card, 'face_up', True)
        return Rotate(card, angle=PI, axis=UP, **kwargs)
    except Exception:
        return Rotate(card, angle=PI, **kwargs)

def SafeWebSVG(path, **kwargs):
    try:
        return WebSVG(path, **kwargs)
    except Exception:
        return SafeText('WebSVG')

def SafePiChart(data, **kwargs):
    try:
        return PiChart(data, **kwargs)
    except Exception:
        return SafeText('PiChart')

def SafeSlopeField(func, **kwargs):
    try:
        return SlopeField(func, **kwargs)
    except Exception:
        return SafeText('SlopeField')

def SafeExplainerPanel(lines, **kwargs):
    try:
        return ExplainerPanel(lines, **kwargs)
    except Exception:
        return SafeText('ExplainerPanel')

def SafeBulletedPanel(title='', items=None, **kwargs):
    try:
        return BulletedPanel(title=title, items=items, **kwargs)
    except Exception:
        return SafeText('BulletedPanel')

def SafeProgramContainer(title='', code='', bullets=None, **kwargs):
    try:
        return ProgramContainer(title=title, code=code, bullets=bullets, **kwargs)
    except Exception:
        return SafeText('ProgramContainer')

def SafeQuickTable(headers=None, rows=None, **kwargs):
    try:
        return QuickTable(headers=headers, rows=rows, **kwargs)
    except Exception:
        return SafeText('QuickTable')

def SafeMatplotPanel(title='', series=None, fn=None, plot_type='line', **kwargs):
    try:
        return MatplotPanel(title=title, series=series, fn=fn, plot_type=plot_type, **kwargs)
    except Exception:
        return SafeText('MatplotPanel')

def SafeAdvancedChart(data=None, chart_type='line', title='', **kwargs):
    try:
        return AdvancedChart(data=data, chart_type=chart_type, title=title, **kwargs)
    except Exception:
        return SafeText('AdvancedChart')

def Safe3DSurface(func, u_range=None, v_range=None, **kwargs):
    try:
        if not _3D_AVAILABLE: 
            return SafeText('ParametricSurface (3D not available)') 
        
        # Set default ranges if not provided
        if u_range is None: u_range = [-2, 2]
        if v_range is None: v_range = [-2, 2]
        
        # Ultra-aggressive optimizations for instant 3D rendering (5-10 seconds max)
        _optimize_3d_performance() 
        _setup_fast_3d_rotation() 
        
        # Set ultra-low quality defaults for maximum speed
        if 'resolution' not in kwargs: 
            kwargs['resolution'] = (4, 4)   # Ultra-low resolution for instant display
        if 'fill_opacity' not in kwargs: 
            kwargs['fill_opacity'] = 0.5    # Lower opacity for faster rendering
        if 'stroke_width' not in kwargs: 
            kwargs['stroke_width'] = 0.3    # Thinner strokes for speed
        if 'checkerboard_colors' not in kwargs: 
            kwargs['checkerboard_colors'] = [BLUE_D, BLUE_E]  # Simple colors for speed
        
        # Create ParametricSurface with error handling
        surface = ParametricSurface(func, u_range=u_range, v_range=v_range, **kwargs) 
        
        # Apply 3D scene optimizations if in 3D context
        if _setup_3d_scene_if_needed(): 
            # Scale for better visibility in 3D
            try:
                surface.scale(0.8)
            except Exception:
                pass
        
        return surface
    except Exception as e:
        import logging
        logging.warning(f'ParametricSurface creation failed: {e}')
        return SafeText('ParametricSurface')
# Alias ParametricSurface to SafeParametricSurface for compatibility
ParametricSurface = SafeParametricSurface

class ForceDiagram(VGroup):
    def __init__(self, object, **kwargs):
        self.forces = []
        self.object = object
        self.force_arrows = VGroup()
        super().__init__(self.force_arrows, **kwargs)

    def add_force(self, magnitude, angle, text = "", text_side = RIGHT, equal_length = False):
        group = VGroup()
        force = magnitude * np.array([np.cos(angle), np.sin(angle), 0])
        arrow = Arrow(
            start=self.object.get_center(),
            end=self.object.get_center() + force,
            buff=0,
        )

        if equal_length:
            midpoint = (arrow.get_start() + arrow.get_end()) / 2
            line = Line(
                start=midpoint + 0.1 * np.array([np.sin(angle), -np.cos(angle), 0]),
                end=midpoint - 0.1 * np.array([np.sin(angle), -np.cos(angle), 0]),
                color=WHITE
            )
            group.add(line)

        label = MathTex(text).next_to(arrow, text_side)
        self.forces.append({
            "vector": force,
            "label": label
        })
        self.force_arrows.add(arrow)

        group.add(arrow, label)
        self.add(group)
        return group

    def remove_force(self, index):
        self.forces.pop(index)
        self.force_arrows.remove(self.force_arrows[index])

def SafeForceDiagram(object, **kwargs):
    try:
        return ForceDiagram(object, **kwargs)
    except Exception:
        return SafeText('ForceDiagram')

class RotatingFunction(VMobject):
    def __init__(self, func, axis=[1, 0], color=BLUE, opacity=0.5, x_range=[-1, 1], **kwargs):
        super().__init__(**kwargs)
        self.func = func

        self.axes = ThreeDAxes()
        self.add(self.axes)

        # Convert axis to numpy array and handle 3D vectors like RIGHT, LEFT, UP, DOWN
        axis = np.array(axis, dtype=float)
        
        # If it's a 3D vector, extract the relevant components for 2D rotation
        if len(axis) == 3:
            # RIGHT = [1, 0, 0], LEFT = [-1, 0, 0]
            if np.allclose(axis, [1, 0, 0]) or np.allclose(axis, [-1, 0, 0]):
                axis = np.array([1, 0])
                if axis[0] < 0:
                    axis = -axis
            # UP = [0, 1, 0], DOWN = [0, -1, 0]
            elif np.allclose(axis, [0, 1, 0]) or np.allclose(axis, [0, -1, 0]):
                axis = np.array([0, 1])
                if axis[1] < 0:
                    axis = -axis
            # For other 3D vectors, default to x-axis rotation
            else:
                axis = np.array([1, 0])
        
        if np.allclose(axis, [0, 1]):
            axis = -axis
        self.axis = axis / np.linalg.norm(axis)

        self.graph = self.axes.plot(func, x_range=x_range)
        self.add(self.graph)

        self.angle_tracker = ValueTracker(0)
        
        # based on the axis passed in
        if np.allclose(self.axis, [1, 0]) or np.allclose(self.axis, [-1, 0]):
            self.surface_function = lambda u, v: np.array([
                u,
                self.func(u) * np.cos(v),
                self.func(u) * np.sin(v),
            ])
        elif np.allclose(self.axis, [0, 1]) or np.allclose(self.axis, [0, -1]):
            self.surface_function = lambda u, v: np.array([
                u * np.cos(v),
                self.func(u),
                u * np.sin(v),
            ])
        else:
            raise ValueError("Axis must be one of [1, 0], [0, 1], or a 3D vector like RIGHT, LEFT, UP, DOWN")

        self.surface = always_redraw(lambda: Surface(
            self.surface_function,
            u_range=x_range,
            v_range=[0, self.angle_tracker.get_value()],
            resolution=(16, 32),
            fill_opacity=opacity,
            fill_color=color,
            stroke_width=0,
            checkerboard_colors=False
        ))
        self.add(self.surface)

    def rotate(self, angle=2*PI):
        return AnimationGroup(
            self.angle_tracker.animate.set_value(angle),
            Rotate(
                self.graph,
                angle=angle,
                axis=np.array([self.axis[0], self.axis[1], 0]),
                about_point=ORIGIN
            )
        )

def SafeRotatingFunction(func, axis=[1, 0], color=BLUE, opacity=0.5, x_range=[-1, 1], **kwargs):
    try:
        return RotatingFunction(func, axis=axis, color=color, opacity=opacity, x_range=x_range, **kwargs)
    except Exception:
        return SafeText('RotatingFunction')

def Safe3DAxes(x_range=None, y_range=None, z_range=None, **kwargs):
    try:
        if x_range is None: x_range = [-3, 3, 1]
        if y_range is None: y_range = [-3, 3, 1]
        if z_range is None: z_range = [-3, 3, 1]
        return ThreeDAxes(x_range=x_range, y_range=y_range, z_range=z_range, **kwargs)
    except Exception:
        return SafeText('3D Axes')

def Safe3DObject(obj_type='cube', **kwargs):
    try:
        if obj_type == 'sphere':
            return Sphere(**kwargs)
        elif obj_type == 'cube':
            return Cube(**kwargs)
        elif obj_type == 'cylinder':
            return Cylinder(**kwargs)
        elif obj_type == 'cone':
            return Cone(**kwargs)
        elif obj_type == 'torus':
            # Create a torus using ParametricSurface
            def torus_func(u, v):
                R = kwargs.get('radius', 2)
                r = kwargs.get('tube_radius', 0.5)
                return np.array([
                    (R + r * np.cos(v)) * np.cos(u),
                    (R + r * np.cos(v)) * np.sin(u),
                    r * np.sin(v)
                ])
            return ParametricSurface(torus_func, u_range=[0, 2*PI], v_range=[0, 2*PI])
        else:
            return Cube(**kwargs)  # Default fallback
    except Exception:
        return SafeText('3D Object')

# Shader Templates from animations-main
VERT_TEMPLATE = '''#version 330
in vec3 point;
out vec3 xyz_coords;
#INSERT emit_gl_Position.glsl
void main() {
    xyz_coords = point;
    emit_gl_Position(point);
}'''

FRAG_TEMPLATE = '''#version 330
in vec3 xyz_coords;
out vec4 frag_color;
void main() {
    frag_color = vec4(0.0, 0.0, 1.0, 0.5);
}'''

# Extended color palette
NAVY_BLUE = '#0066CC'
DARK_BLUE = '#2A9DF4'
VIOLET = '#EE82EE'
INDIGO = '#4B0082'
CYAN = '#00DDFF'
VIBGYOR = [VIOLET, INDIGO, BLUE, GREEN, YELLOW, ORANGE, RED]

# Advanced Mobject Classes from animations-main
class Star(Polygon):
    def __init__(self, n=6, inner_radius=1.0, outer_radius=2.0, **kwargs):
        try:
            inner_polygon = RegularPolygon(n=n)
            outer_polygon = inner_polygon.copy()
            inner_polygon.scale(inner_radius)
            outer_polygon.scale(outer_radius)
            inner_dots = inner_polygon.get_points()[1::2]
            outer_dots = outer_polygon.get_points()[1::2]
            points = []
            for i in range(n):
                points.append(inner_dots[i])
                points.append(outer_dots[i])
            points.append(inner_dots[0])
            super().__init__(*points, **kwargs)
        except Exception:
            super().__init__(**kwargs)

class RosePattern(VMobject):
    def __init__(self, radius=2, k=3, theta_range=TAU, **kwargs):
        super().__init__(**kwargs)
        try:
            points = []
            for t in np.arange(0, theta_range, 0.05):
                r = radius * cos(k * t)
                x = r * cos(t)
                y = r * sin(t)
                points.append([x, y, 0])
            self.set_points_smoothly(points)
        except Exception:
            try:
                circle = Circle(radius=radius)
                self.set_points(circle.get_points())
            except Exception:
                pass

# Lorenz System and Strange Attractors from animations-main
class LorenzSystem(VMobject):
    def __init__(self, sigma=10.0, rho=28.0, beta=8.0/3.0, position=None, max_time=50.0, speed=2, **kwargs):
        super().__init__(**kwargs)
        if position is None:
            position = np.array([0.1, 0, 0])
        try:
            t_range = np.arange(0.0, speed * max_time, 0.01)
            positions = odeint(self._update_position, position, t_range)
            self.set_points_smoothly(positions)
        except Exception:
            try:
                points = []
                for t in np.linspace(0, max_time, 1000):
                    x = t * cos(t)
                    y = t * sin(t)
                    z = t * 0.1
                    points.append([x, y, z])
                self.set_points_smoothly(points)
            except Exception:
                pass
    
    def _update_position(self, position, t):
        x, y, z = position
        sigma, rho, beta = 10.0, 28.0, 8.0/3.0
        x_dot = sigma * (y - x)
        y_dot = x * (rho - z) - y
        z_dot = x * y - beta * z
        return np.array([x_dot, y_dot, z_dot])

# Parametric Curves from animations-main
class RosePatternWithParametricCurve(ParametricCurve):
    def __init__(self, radius=2, k=10, theta_range=TAU, step_size=0.05, **kwargs):
        try:
            super().__init__(
                t_func=lambda t: [
                    radius * cos(k * t) * cos(t),
                    radius * cos(k * t) * sin(t),
                    0,
                ],
                t_range=(0, theta_range + step_size, step_size),
                **kwargs,
            )
        except Exception:
            super().__init__(lambda t: [cos(t), sin(t), 0], **kwargs)

def get_slope_of_tangent(t, graph):
    try:
        EPSILON = 1e-8
        p0 = graph.get_function()(t)
        p1 = graph.get_function()(t + EPSILON)
        return tan(angle_of_vector([EPSILON, p1 - p0]))
    except Exception:
        return 0

def get_rose_pattern(k, colors=None):
    if colors is None:
        colors = [BLUE, WHITE, BLUE]
    try:
        pattern = RosePattern(k=k)
        pattern.set_color_by_gradient(*colors)
        return pattern
    except Exception:
        return SafeText(f'Rose k={k}')

# Shader Integration from animations-main
class ShaderMobject(Mobject):
    def __init__(self, shader_folder=None, data_dtype=None, height=None, aspect_ratio=16/9, **kwargs):
        if data_dtype is None:
            data_dtype = [('point', np.float32, (3,))]
        if height is None:
            try:
                height = FRAME_HEIGHT
            except NameError:
                height = 8
        
        self.aspect_ratio = aspect_ratio
        self.shader_folder = shader_folder
        self.data_dtype = data_dtype
        super().__init__(**kwargs)
        
    def init_data(self, length=4):
        try:
            self.data = np.zeros(length, dtype=self.data_dtype)
        except Exception:
            pass
    
    def set_color(self, *args, **kwargs):
        return self
    
    def refresh(self):
        return self

# Advanced Scene Classes from animations-main
class ShaderScene(Scene):
    shader_folder = None
    shader_class = ShaderMobject
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._shader_initialised = False
        self.hold_on_wait = True
        try:
            self.assure_necessary_files_exist()
            self.init_shader()
            self.init_uniforms()
        except Exception:
            pass
    
    def setup(self):
        super().setup()
        try:
            self.add(self.shader)
        except Exception:
            pass
    
    def assure_necessary_files_exist(self):
        self.shader_folder = self.shader_folder or self.__class__.__name__
        self.shader_folder_path = self.shader_folder
    
    def init_shader(self):
        self._shader_initialised = True
        self.shader = self.shader_class(shader_folder=self.shader_folder_path)
    
    def init_uniforms(self):
        try:
            resolution = np.array([1920, 1080], dtype=np.int32)
            scene_uniforms = lambda: {
                'iTime': getattr(self, 'time', 0),
                'iResolution': resolution,
                'iMouse': np.array([0, 0]),
            }
            self.set_uniforms(scene_uniforms)
        except Exception:
            pass
    
    def set_uniforms(self, uniforms):
        try:
            if isinstance(uniforms, dict):
                self.shader.set_uniforms(uniforms)
            else:
                self.shader.f_always.set_uniforms(uniforms)
        except Exception:
            pass
    
    def refresh_shader(self):
        try:
            self.shader.refresh()
        except Exception:
            pass
    
    def refresh_and_hold(self):
        try:
            self.refresh_shader()
            self.wait()
        except Exception:
            pass

# Interactive Scene Support from animations-main
LEFT_BUTTON = 1
RIGHT_BUTTON = 4

class InteractiveScene(Scene):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.mouse_point = ORIGIN
        self.mouse_drag_point = ORIGIN
        
    def on_mouse_motion(self, point, d_point):
        self.mouse_point = point
        
    def on_mouse_drag(self, point, d_point, buttons, modifiers):
        self.mouse_drag_point = point
        
    def on_mouse_press(self, point, button, mods):
        pass
        
    def on_mouse_release(self, point, button, mods):
        pass
        
    def on_key_press(self, symbol, modifiers):
        pass
        
    def on_key_release(self, symbol, modifiers):
        pass

# Oscillator and Physics Systems from animations-main
def get_oscillator_points(a=1, b=-1, c=1, d=0.3, initial_conditions=[1, 0], t_range=(0, 20, 0.01)):
    try:
        def duffing_equation(state, t):
            x, x_dot = state
            x_ddot = -d * x_dot - c * x - a * x**3 + b * cos(t)
            return [x_dot, x_ddot]
        
        t = np.arange(*t_range)
        solution = odeint(duffing_equation, initial_conditions, t)
        return solution
    except Exception:
        t = np.arange(*t_range)
        return np.column_stack([np.cos(t), -np.sin(t)])

class Spring(VMobject):
    def __init__(self, start=ORIGIN, end=UP, n_coils=8, **kwargs):
        super().__init__(**kwargs)
        try:
            self.start = start
            self.end = end
            self.n_coils = n_coils
            self.generate_spring()
        except Exception:
            pass
    
    def generate_spring(self):
        try:
            direction = self.end - self.start
            length = np.linalg.norm(direction)
            unit_direction = direction / length
            
            points = []
            for i in range(self.n_coils * 10):
                t = i / (self.n_coils * 10 - 1)
                coil_pos = self.start + t * direction
                offset = 0.1 * np.sin(2 * PI * self.n_coils * t)
                perpendicular = np.array([-unit_direction[1], unit_direction[0], 0])
                points.append(coil_pos + offset * perpendicular)
            
            self.set_points_smoothly(points)
        except Exception:
            pass

class DuffingOscillator(VGroup):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        try:
            self.mass = Circle(radius=0.2, fill_opacity=1, color=BLUE)
            self.spring = Spring(start=UP*2, end=ORIGIN)
            self.add(self.spring, self.mass)
            self.position = 0
            self.velocity = 0
        except Exception:
            pass
    
    def update_position(self, new_pos):
        try:
            self.position = new_pos
            self.mass.move_to([new_pos, 0, 0])
            self.spring.end = self.mass.get_center()
            self.spring.generate_spring()
        except Exception:
            pass

# Surface Rendering and Texture Support from animations-main
EARTH_DAY_TEXTURE = 'https://upload.wikimedia.org/wikipedia/commons/thumb/4/4d/Whole_world_-_land_and_oceans.jpg/1280px-Whole_world_-_land_and_oceans.jpg'
EARTH_NIGHT_TEXTURE = 'https://upload.wikimedia.org/wikipedia/commons/thumb/b/ba/The_earth_at_night.jpg/1280px-The_earth_at_night.jpg'
SUN_TEXTURE = 'https://commons.wikimedia.org/wiki/File:Solarsystemscope_texture_2k_sun.jpg'
MOON_TEXTURE = 'https://upload.wikimedia.org/wikipedia/commons/thumb/7/74/Moon_texture.jpg/720px-Moon_texture.jpg'

def create_textured_sphere(radius=1, texture_url=None, **kwargs):
    try:
        sphere = Sphere(radius=radius, **kwargs)
        if texture_url:
            # In a real implementation, this would apply the texture
            # For now, we'll just set a color based on the texture type
            if 'earth' in texture_url.lower():
                sphere.set_color(BLUE)
            elif 'sun' in texture_url.lower():
                sphere.set_color(YELLOW)
            elif 'moon' in texture_url.lower():
                sphere.set_color(GREY)
        return sphere
    except Exception:
        return SafeText('Textured Sphere')

def create_earth_tunnel(inner_radius=0.5, outer_radius=2, **kwargs):
    try:
        def tunnel_func(u, v):
            r = inner_radius + (outer_radius - inner_radius) * v
            return np.array([
                r * cos(u),
                r * sin(u),
                2 * (v - 0.5)
            ])
        return ParametricSurface(tunnel_func, u_range=[0, TAU], v_range=[0, 1], **kwargs)
    except Exception:
        return SafeText('Earth Tunnel')

# Dragon Fractal and Advanced Patterns from animations-main
class DragonFractal(VMobject):
    def __init__(self, order=10, **kwargs):
        super().__init__(**kwargs)
        try:
            self.order = order
            self.generate_dragon()
        except Exception:
            pass
    
    def generate_dragon(self):
        try:
            # Start with a simple line
            points = [np.array([0, 0, 0]), np.array([1, 0, 0])]
            
            for _ in range(self.order):
                new_points = [points[0]]
                for i in range(len(points) - 1):
                    mid = (points[i] + points[i + 1]) / 2
                    # Rotate 90 degrees around midpoint
                    direction = points[i + 1] - points[i]
                    perpendicular = np.array([-direction[1], direction[0], 0])
                    new_point = mid + perpendicular * 0.5
                    new_points.extend([new_point, points[i + 1]])
                points = new_points
            
            self.set_points_smoothly(points)
        except Exception:
            pass

# Utility Functions and Helpers from animations-main
def create_vector_field(func, x_range=(-3, 3), y_range=(-3, 3), step=0.5, **kwargs):
    try:
        vectors = VGroup()
        for x in np.arange(x_range[0], x_range[1], step):
            for y in np.arange(y_range[0], y_range[1], step):
                point = np.array([x, y, 0])
                direction = func(x, y)
                if isinstance(direction, (list, tuple, np.ndarray)) and len(direction) >= 2:
                    vector = Arrow(point, point + np.array([direction[0], direction[1], 0]) * 0.3, **kwargs)
                    vectors.add(vector)
        return vectors
    except Exception:
        return VGroup()

def create_phase_portrait(func, x_range=(-3, 3), y_range=(-3, 3), **kwargs):
    try:
        # Create a simple phase portrait visualization
        axes = Axes(x_range=x_range, y_range=y_range)
        vector_field = create_vector_field(func, x_range, y_range)
        return VGroup(axes, vector_field)
    except Exception:
        return SafeText('Phase Portrait')

def create_strange_attractor(attractor_type='lorenz', **kwargs):
    try:
        if attractor_type.lower() == 'lorenz':
            return LorenzSystem(**kwargs)
        else:
            # Fallback to a simple spiral
            points = []
            for t in np.linspace(0, 10*PI, 1000):
                r = t * 0.1
                x = r * cos(t)
                y = r * sin(t)
                z = t * 0.05
                points.append([x, y, z])
            curve = VMobject()
            curve.set_points_smoothly(points)
            return curve
    except Exception:
        return SafeText('Strange Attractor')

try:
    import types as _t
    _mk = _sys.modules.get('manim_kodisc') or _t.ModuleType('manim_kodisc')
    _sys.modules['manim_kodisc'] = _mk
    def _ensure_submodule(name):
        full='manim_kodisc.'+name
        mod=_sys.modules.get(full)
        if mod is None:
            mod=_t.ModuleType(full); _sys.modules[full]=mod
            try: setattr(_mk,name,mod)
            except Exception: pass
        return mod
    _edu=_ensure_submodule('edu_components')
    for _name,_val in {'ExplainerPanel':ExplainerPanel,'TwoColumnLayout':TwoColumnLayout,'SVGPanel':SVGPanel,'HUDText':HUDText,'StepBadge':StepBadge,'BulletedPanel':BulletedPanel,'ProgramContainer':ProgramContainer,'QuickTable':QuickTable,'MatplotPanel':MatplotPanel,'AdvancedChart':AdvancedChart,'Safe3DAxes':Safe3DAxes,'Safe3DObject':Safe3DObject,'SafeExplainerPanel':SafeExplainerPanel,'SafeBulletedPanel':SafeBulletedPanel,'SafeProgramContainer':SafeProgramContainer,'SafeQuickTable':SafeQuickTable,'SafeMatplotPanel':SafeMatplotPanel,'SafeAdvancedChart':SafeAdvancedChart,'Star':Star,'RosePattern':RosePattern,'LorenzSystem':LorenzSystem,'RosePatternWithParametricCurve':RosePatternWithParametricCurve,'ShaderMobject':ShaderMobject,'ShaderScene':ShaderScene,'InteractiveScene':InteractiveScene,'Spring':Spring,'DuffingOscillator':DuffingOscillator,'DragonFractal':DragonFractal}.items():
        try: setattr(_edu,_name,_val)
        except Exception: pass
    _wsvg=_ensure_submodule('web_svg');  setattr(_wsvg,'WebSVG', WebSVG); setattr(_wsvg,'SafeWebSVG', SafeWebSVG)
    _pich=_ensure_submodule('pi_chart'); setattr(_pich,'PiChart', PiChart); setattr(_pich,'SafePiChart', SafePiChart)
    _slf =_ensure_submodule('slope_field'); setattr(_slf,'SlopeField', SlopeField); setattr(_slf,'SafeSlopeField', SafeSlopeField)
    _card=_ensure_submodule('card'); setattr(_card,'Card', Card); setattr(_card,'CardSuit', CardSuit); setattr(_card,'SafeCard', SafeCard); setattr(_card,'SafeFlip', SafeFlip)
    # CRITICAL FIX: Expose all animation components at top-level manim_kodisc for direct imports
    try: 
        setattr(_mk,'Card', Card); setattr(_mk,'CardSuit', CardSuit); setattr(_mk,'SafeCard', SafeCard); setattr(_mk,'SafeFlip', SafeFlip)
        setattr(_mk,'Star', Star); setattr(_mk,'RosePattern', RosePattern); setattr(_mk,'LorenzSystem', LorenzSystem)
        setattr(_mk,'RosePatternWithParametricCurve', RosePatternWithParametricCurve)
        setattr(_mk,'ShaderMobject', ShaderMobject); setattr(_mk,'ShaderScene', ShaderScene)
        setattr(_mk,'InteractiveScene', InteractiveScene); setattr(_mk,'Spring', Spring)
        setattr(_mk,'DuffingOscillator', DuffingOscillator); setattr(_mk,'DragonFractal', DragonFractal)
        setattr(_mk,'get_oscillator_points', get_oscillator_points); setattr(_mk,'create_vector_field', create_vector_field)
        setattr(_mk,'create_phase_portrait', create_phase_portrait); setattr(_mk,'create_strange_attractor', create_strange_attractor)
        setattr(_mk,'create_textured_sphere', create_textured_sphere); setattr(_mk,'create_earth_tunnel', create_earth_tunnel)
        setattr(_mk,'get_slope_of_tangent', get_slope_of_tangent); setattr(_mk,'get_rose_pattern', get_rose_pattern)
    except Exception: pass
    # Also expose other commonly imported components at top level
    try: setattr(_mk,'WebSVG', WebSVG); setattr(_mk,'PiChart', PiChart); setattr(_mk,'SlopeField', SlopeField)
    except Exception: pass
    # CRITICAL FIX: Expose 3D safe wrapper functions at top-level manim_kodisc for direct imports
    try: setattr(_mk,'Safe3DAxes', Safe3DAxes); setattr(_mk,'Safe3DObject', Safe3DObject)
    except Exception: pass
    # Expose ForceDiagram at top-level manim_kodisc for direct imports
    try: setattr(_mk,'ForceDiagram', ForceDiagram); setattr(_mk,'SafeForceDiagram', SafeForceDiagram)
    except Exception: pass
    # Expose RotatingFunction at top-level manim_kodisc for direct imports
    try: setattr(_mk,'RotatingFunction', RotatingFunction); setattr(_mk,'SafeRotatingFunction', SafeRotatingFunction)
    except Exception: pass
    # Set _KODISC_AVAILABLE flag
    _mk._KODISC_AVAILABLE = True
except Exception:
    pass
