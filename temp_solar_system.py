from manim import *
import numpy as np

# Helper functions
def SafeText(text, font=None, **kwargs):
    try:
        if font is None:
            kwargs['font'] = 'Helvetica'
        return Text(str(text), **kwargs)
    except Exception:
        return Text(str(text))

def TitleBlock(title, subtitle=None, *, align='left', subtitle_font_size=32, width=None):
    try:
        heading = SafeText(str(title), font_size=48)
        heading.to_edge(UP, buff=0.6)
        if subtitle:
            sub = SafeText(str(subtitle), font_size=30, color=GREY_A)
            sub.next_to(heading, DOWN, buff=0.2)
            return VGroup(heading, sub)
        return heading
    except Exception:
        return SafeText(str(title), font_size=48).to_edge(UP, buff=0.6)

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
        else:
            return Cube(**kwargs)
    except Exception:
        return SafeText(f'3D {obj_type}')

class SolarSystemGravity(ThreeDScene):
    def construct(self):
        # Fast 3D camera motion for quick rendering
        try:
            # Quick camera rotation for 3D visibility
            self.begin_ambient_camera_rotation(rate=0.5*1.5)  # Faster rotation
            self.wait(0.5599999999999999)  # Shorter wait time
            self.stop_ambient_camera_rotation()
        except Exception:
            pass
        title = TitleBlock("太阳系引力", subtitle="恒星质量的主导地位", align='left')
        self.add_fixed_in_frame_mobjects(title)

        # Visual: The Sun
        sun = Safe3DObject('sphere', radius=1.5, color=YELLOW)
        
        # Visual: Orbital rings
        rings = Group()
        for r in [2.5, 3.5, 4.5]:
            ring = Circle(radius=r, color=WHITE, stroke_opacity=0.3)
            rings.add(ring)
        
        # Visual: Planets
        earth = Safe3DObject('sphere', radius=0.3, color=BLUE).move_to(RIGHT*3.5)
        mars = Safe3DObject('sphere', radius=0.25, color=RED).move_to(LEFT*4.5)

        self.set_camera_orientation(phi=65*DEGREES, theta=-30*DEGREES)
        
        self.play(FadeIn(sun), LaggedStart(*[Create(m) for m in rings], lag_ratio=0.1))
        self.play(FadeIn(earth), FadeIn(mars))
        
        # Visual: Gravity arrows pointing to sun
        arrows = VGroup(*[
            Arrow3D(start=p.get_center(), end=sun.get_center(), color=ORANGE).scale(0.75)
            for p in [earth, mars]
        ])
        self.play(Create(arrows[0]), Create(arrows[1]))
        self.wait(1.4)

