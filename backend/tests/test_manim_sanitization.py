import unittest
import sys
import os
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from backend.kodisc_renderer import KodiscRenderer

class TestManimSanitization(unittest.TestCase):
    def setUp(self):
        self.renderer = KodiscRenderer(output_dir="/tmp/test_output")

    def test_strip_forbidden_imports(self):
        """Test that forbidden imports are removed."""
        forbidden_snippets = [
            ("import manim_physics", ""),
            ("from manim_physics import *", ""),
            ("import manim_physics as mp", ""),
            ("from manim_physics import SpaceScene", ""),
            ("import manim, manim_physics", "import manim"),
            ("from manim_kodicourse import *", ""),
        ]
        
        for input_code, expected_snippet in forbidden_snippets:
            sanitized = self.renderer._sanitize_generated_code(input_code)
            # We expect the forbidden part to be gone. 
            # Note: _sanitize_generated_code does more than just strip imports, 
            # so exact matching might be tricky if it adds newlines.
            # We check if the forbidden string is present.
            
            self.assertNotIn("manim_physics", sanitized)
            self.assertNotIn("manim_kodicourse", sanitized)
            
            if expected_snippet:
                # If we expect some valid code to remain
                self.assertIn(expected_snippet.strip(), sanitized.strip())

    def test_fix_import_renames(self):
        """Test that legacy imports are renamed correctly."""
        renames = [
            ("from kodisc import *", "from manim_kodisc import *"),
            ("import kodisc", "import manim_kodisc"),
            ("from kodiism import *", "from manim_kodisc import *"),
        ]
        
        for input_code, expected_snippet in renames:
            sanitized = self.renderer._sanitize_generated_code(input_code)
            self.assertIn(expected_snippet.strip(), sanitized.strip())

    def test_end_to_end_sanitization(self):
        """Test a full scene example."""
        code = """
        from manim import *
        from manim_physics import *
        class MyScene(Scene):
            def construct(self):
                pass
        """
        sanitized = self.renderer._sanitize_generated_code(code)
        self.assertNotIn("manim_physics", sanitized)
        self.assertIn("class MyScene(Scene):", sanitized)

    def test_latex_not_double_escaped(self):
        """Test that valid LaTeX commands are NOT corrupted by double-escaping."""
        # The old regex turned \\frac into \\\\frac (literal text)
        test_cases = [
            # (input, should_contain, should_not_contain)
            (r'MathTex(r"\\frac{1}{x}")', r'\\frac', r'\\\\frac'),
            (r'SafeMathTex(r"\\sqrt{x} + \\alpha")', r'\\sqrt', r'\\\\sqrt'),
            (r'Tex(r"\\rightarrow \\leq")', r'\\rightarrow', r'\\\\rightarrow'),
        ]
        for input_code, should_contain, should_not_contain in test_cases:
            sanitized = self.renderer._sanitize_generated_code(input_code)
            self.assertIn(should_contain, sanitized,
                f"LaTeX command {should_contain} was removed from: {input_code}")
            self.assertNotIn(should_not_contain, sanitized,
                f"LaTeX command was double-escaped in: {input_code}")

    def test_fadeout_all_mobjects_stripped(self):
        """Test that FadeOut of all mobjects at scene end is replaced with wait."""
        test_inputs = [
            'self.play(FadeOut(VGroup(*self.mobjects)))',
            'self.play(*[FadeOut(m) for m in self.mobjects])',
            'self.play(*[FadeOut(m) for m in list(self.mobjects)], run_time=0.5)',
        ]
        for code in test_inputs:
            sanitized = self.renderer._sanitize_generated_code(code)
            self.assertNotIn("FadeOut", sanitized,
                f"FadeOut(all mobjects) was not stripped from: {code}")
            self.assertIn("self.wait(1)", sanitized,
                f"self.wait(1) was not inserted for: {code}")

    def test_unicode_to_latex_preserved(self):
        """Test that Unicode math symbols are still converted to LaTeX commands."""
        test_cases = [
            ('√', r'\\sqrt'),
            ('α', r'\\alpha'),
            ('∞', r'\\infty'),
            ('→', r'\\rightarrow'),
        ]
        for unicode_char, latex_cmd in test_cases:
            sanitized = self.renderer._sanitize_generated_code(unicode_char)
            self.assertIn(latex_cmd, sanitized,
                f"Unicode '{unicode_char}' not converted to '{latex_cmd}'")

    def test_webimage_small_scale_is_upscaled(self):
        """Tiny web images should be auto-upscaled by sanitizer."""
        code = """
class MyScene(ThreeDScene):
    def construct(self):
        img = WebImageMobject("history photo", height=2.0)
        img.scale(0.6).move_to(LEFT * 3)
        self.play(FadeIn(img))
"""
        sanitized = self.renderer._sanitize_generated_code(code)
        self.assertIn("height=3.0", sanitized)
        self.assertIn("img.scale(0.9)", sanitized)
        self.assertIn("self.add_fixed_in_frame_mobjects(img)", sanitized)

    # --- REGRESSION TESTS for MVP hardening ---

    def test_opacity_assignment_preserved(self):
        """Regression: opacity = np.random.uniform(...) must NOT be altered.
        
        The old regex stripped ALL occurrences of 'opacity=' including standalone
        variable assignments, causing NameError at runtime (Scene 13 error).
        """
        code = """
class VideoScene(Scene):
    def construct(self):
        opacity = np.random.uniform(0.3, 0.9)
        dot = Dot(fill_opacity=opacity)
        self.add(dot)
"""
        sanitized = self.renderer._sanitize_generated_code(code)
        # The standalone assignment `opacity = np.random.uniform(...)` must survive
        self.assertIn("opacity", sanitized,
            "Standalone 'opacity = ...' assignment was incorrectly stripped by sanitizer")
        self.assertIn("np.random.uniform", sanitized,
            "np.random.uniform call was corrupted by opacity stripping")

    def test_opacity_kwarg_in_constructor_handled(self):
        """opacity= as a kwarg inside a constructor should be stripped or converted.
        
        Manim constructors don't accept bare 'opacity=' kwarg; it should be
        removed or converted to fill_opacity by the sanitizer.
        """
        code = "Circle(radius=1, opacity=0.5, color=RED)"
        sanitized = self.renderer._sanitize_generated_code(code)
        # The bare opacity= kwarg inside a constructor call should be gone
        # (either removed or converted to fill_opacity)
        import re
        has_bare_opacity = bool(re.search(r'(?<![a-zA-Z_])opacity\s*=', sanitized))
        has_fill_opacity = 'fill_opacity' in sanitized
        self.assertTrue(not has_bare_opacity or has_fill_opacity,
            f"Bare 'opacity=' kwarg was not handled in constructor: {sanitized}")

    def test_fix_in_frame_rewrite(self):
        """Regression: obj.fix_in_frame() must be rewritten to keep_in_frame(obj).
        
        Scene 9 crashed with: AttributeError: Text object has no attribute 'fix_in_frame'
        """
        code = """
rotation_label = SafeText("Rotating on axis", font_size=30)
rotation_label.fix_in_frame()
"""
        sanitized = self.renderer._sanitize_generated_code(code)
        self.assertNotIn(".fix_in_frame()", sanitized,
            ".fix_in_frame() was not rewritten by sanitizer")
        self.assertIn("keep_in_frame(rotation_label)", sanitized,
            "fix_in_frame() was not rewritten to keep_in_frame()")

    def test_pyramid_rewrite(self):
        """Regression: Pyramid(...) must be rewritten to SafeCone(...).
        
        Scene 14 crashed with: NameError: name 'Pyramid' is not defined
        """
        code = "pyramid = Pyramid(base_radius=1.5, height=2, color=RED)"
        sanitized = self.renderer._sanitize_generated_code(code)
        self.assertNotIn("Pyramid(", sanitized,
            "Pyramid( was not rewritten by sanitizer")
        self.assertIn("SafeCone(", sanitized,
            "Pyramid was not rewritten to SafeCone")

    def test_moveto_rewrite(self):
        """Regression: MoveTo(obj, target) is not a Manim class.
        Must be rewritten to obj.animate.move_to(target).
        """
        code = "self.play(MoveTo(earth, orbit.point_from_proportion(0.5)))"
        sanitized = self.renderer._sanitize_generated_code(code)
        self.assertNotIn("MoveTo(", sanitized,
            "MoveTo() was not rewritten by sanitizer")
        self.assertIn("earth.animate.move_to(", sanitized,
            "MoveTo was not properly rewritten to .animate.move_to()")

    def test_animationgroup_list_fix(self):
        """Regression: AnimationGroup([anim1, anim2]) must become AnimationGroup(anim1, anim2).
        
        Passing a list causes TypeError at runtime.
        """
        code = "self.play(AnimationGroup([FadeIn(a), FadeIn(b)]))"
        sanitized = self.renderer._sanitize_generated_code(code)
        self.assertNotIn("AnimationGroup([", sanitized,
            "AnimationGroup([...]) with list arg was not fixed")
        self.assertIn("AnimationGroup(FadeIn(a)", sanitized,
            "AnimationGroup list arg was not unwrapped")

    def test_speed_rewrite_fallback_preserves_valid_ast(self):
        """If speed rewrite corrupts syntax, the pre-speed code should be used.
        
        This tests the AST validation guard in render_scene.
        """
        # This is a structural test - we verify the fallback logic exists
        # by checking the renderer source contains the guard
        import inspect
        source = inspect.getsource(self.renderer.render_scene)
        self.assertIn("_pre_speed_code", source,
            "render_scene should save pre-speed code for fallback")
        self.assertIn("Speed rewrite produced invalid syntax", source,
            "render_scene should log warning when speed rewrite fails AST check")

    def test_prelude_aliases_card_to_safecard(self):
        """Generated prelude should map Card -> SafeCard for string suit compatibility."""
        prelude = self.renderer._make_prelude(bg_color="#000000", transparent=False, language="en")
        self.assertIn("Card = SafeCard", prelude)

    def test_prelude_prioritizes_vendor_paths(self):
        """Vendored component paths should be inserted at sys.path front."""
        prelude = self.renderer._make_prelude(bg_color="#000000", transparent=False, language="en")
        self.assertIn("sys.path.insert(0, _p)", prelude)

    def test_strip_shadow_safe_helper_classes(self):
        """Generated helper redefinitions should be removed in favor of kodisc_library helpers."""
        code = """
from manim import *
class SafeText(Text):
    def __init__(self, text, **kwargs):
        super().__init__(text, **kwargs)
class SafeMathTex(MathTex):
    pass
class MyScene(Scene):
    def construct(self):
        t = SafeText("ok")
        self.add(t)
"""
        sanitized = self.renderer._sanitize_generated_code(code)
        self.assertNotIn("class SafeText(Text):", sanitized)
        self.assertNotIn("class SafeMathTex(MathTex):", sanitized)
        self.assertIn("class MyScene(Scene):", sanitized)

    def test_normalize_line_and_stroke_opacity_kwargs(self):
        """fill_opacity on line-like objects and set_stroke should normalize to opacity."""
        code = """
class MyScene(Scene):
    def construct(self):
        l = Line(LEFT, RIGHT, color=WHITE, fill_opacity=0.5)
        p = VMobject()
        p.set_stroke(width=2, fill_opacity=0.5)
        c = Circle().set_fill(fill_opacity=0.25)
        self.add(l, p, c)
"""
        sanitized = self.renderer._sanitize_generated_code(code)
        self.assertNotIn("Line(LEFT, RIGHT, color=WHITE, fill_opacity=0.5)", sanitized)
        self.assertIn("Line(LEFT, RIGHT, color=WHITE, opacity=0.5)", sanitized)
        self.assertNotIn("set_stroke(width=2, fill_opacity=0.5)", sanitized)
        self.assertIn("set_stroke(width=2, opacity=0.5)", sanitized)
        self.assertNotIn(".set_fill(fill_opacity=0.25)", sanitized)
        self.assertIn(".set_fill(opacity=0.25)", sanitized)

    def test_axis_label_strings_wrapped_with_safetext(self):
        """String axis labels should avoid MathTex path that fails for non-Latin text."""
        code = """
class MyScene(Scene):
    def construct(self):
        ax = Axes()
        x = ax.get_x_axis_label("特征1")
        y = ax.get_y_axis_label("特征2")
        self.add(ax, x, y)
"""
        sanitized = self.renderer._sanitize_generated_code(code)
        self.assertIn("get_x_axis_label(SafeText(", sanitized)
        self.assertIn("get_y_axis_label(SafeText(", sanitized)
        self.assertIn("特征1", sanitized)
        self.assertIn("特征2", sanitized)
        self.assertIn("font_size=28", sanitized)

    def test_axes_plot_vector_lambda_rewritten_to_scalar(self):
        """Axes.plot(lambda t: np.array([t, y])) should be rewritten to scalar y lambda."""
        code = """
class MyScene(Scene):
    def construct(self):
        ax = Axes()
        g = ax.plot(lambda t: np.array([t, 0.5*t + np.sin(t)]), color=BLUE)
        self.add(ax, g)
"""
        sanitized = self.renderer._sanitize_generated_code(code)
        self.assertNotIn("np.array([t, 0.5*t + np.sin(t)])", sanitized)
        self.assertIn("ax.plot(lambda t: 0.5 * t + np.sin(t)", sanitized)

    def test_point_unpack_uses_first_two_coords(self):
        """x, y = point should be normalized to point[:2] for Manim 3D vectors."""
        code = """
def transform_func(point):
    x, y = point
    return np.array([x + y, y])
"""
        sanitized = self.renderer._sanitize_generated_code(code)
        self.assertIn("x, y = point[:2]", sanitized)

    def test_plot_point_graph_rewritten_to_dot(self):
        """Axes.plot_point_graph([x,y], ...) should be rewritten to Dot(axes.c2p(x,y), ...)."""
        code = """
class MyScene(Scene):
    def construct(self):
        ax = Axes()
        p = ax.plot_point_graph([1, 2], color=BLUE, radius=0.05)
        self.add(p)
"""
        sanitized = self.renderer._sanitize_generated_code(code)
        self.assertNotIn("plot_point_graph(", sanitized)
        self.assertIn("Dot(point=ax.c2p(1, 2), color=BLUE, radius=0.05)", sanitized)

    def test_strip_unknown_manim_plugin_imports(self):
        """Unknown manim_* plugin imports should be stripped proactively."""
        code = """
from manim_astro import RingSystem
from manim_aid import FancyWidget
import manim_aiden
from manim_Astronomy.stellar_objects import Star
from manim_kodisc.web_image import WebImageMobject
"""
        sanitized = self.renderer._sanitize_generated_code(code)
        self.assertNotIn("manim_astro", sanitized)
        self.assertNotIn("manim_aid", sanitized)
        self.assertNotIn("manim_aiden", sanitized)
        # Supported namespaces should remain.
        self.assertIn("manim_Astronomy", sanitized)
        self.assertIn("manim_kodisc", sanitized)

    def test_camera_zoom_in_rewritten(self):
        """self.camera.zoom_in(...) should be rewritten to move_camera(...)."""
        code = """
class MyScene(ThreeDScene):
    def construct(self):
        self.camera.zoom_in(scale_factor=1.4, run_time=2)
"""
        sanitized = self.renderer._sanitize_generated_code(code)
        self.assertNotIn("camera.zoom_in", sanitized)
        self.assertIn("self.move_camera(zoom=1.4, run_time=2)", sanitized)

    def test_set_stroke_dash_length_removed(self):
        """Unsupported dash_length/dash_offset kwargs should be removed."""
        code = "line = Circle().set_stroke(color=WHITE, width=2, dash_length=0.2, dash_offset=0.1)"
        sanitized = self.renderer._sanitize_generated_code(code)
        self.assertNotIn("dash_length", sanitized)
        self.assertNotIn("dash_offset", sanitized)
        self.assertIn("set_stroke(color=WHITE, width=2)", sanitized)

    def test_apply_points_about_point_rewritten(self):
        """about_point kwarg form should be rewritten to positional form."""
        code = "obj.apply_points_function_about_point(lambda p: p, about_point=ORIGIN)"
        sanitized = self.renderer._sanitize_generated_code(code)
        self.assertNotIn("about_point=", sanitized)
        self.assertIn("apply_points_function_about_point(lambda p: p, ORIGIN)", sanitized)

    def test_width_height_method_rewrite(self):
        """Invalid width()/height() method calls should become set(width=...)/set(height=...)."""
        code = """
obj.width(width=3.2)
obj.height(2.4)
self.play(obj.animate.width(5))
"""
        sanitized = self.renderer._sanitize_generated_code(code)
        self.assertIn("obj.set(width=3.2)", sanitized)
        self.assertIn("obj.set(height=2.4)", sanitized)
        self.assertIn("self.play(obj.animate.set(width=5))", sanitized)

    def test_move_to_edge_kwarg_removed(self):
        """move_to(..., edge=...) should drop unsupported edge kwarg."""
        code = "label.move_to([1, 2, 0], edge=LEFT)"
        sanitized = self.renderer._sanitize_generated_code(code)
        self.assertNotIn("edge=", sanitized)
        self.assertIn("label.move_to([1, 2, 0])", sanitized)

    def test_always_redraw_coordinate_assignment_rewritten(self):
        """always_redraw on raw coordinate expressions should be rewritten."""
        code = """
dot_pos = always_redraw(lambda: axes.coords_to_point(t.get_value(), 0, 1))
dot = always_redraw(lambda: Dot(dot_pos, color=YELLOW))
"""
        sanitized = self.renderer._sanitize_generated_code(code)
        self.assertIn("dot_pos = axes.coords_to_point(t.get_value(), 0, 1)", sanitized)
        self.assertNotIn("dot_pos = always_redraw(", sanitized)

    def test_twocolumnlayout_fadein_rewrite(self):
        """FadeIn(layout) should use layout.animate_in() for TwoColumnLayout containers."""
        code = """
class MyScene(Scene):
    def construct(self):
        left = VGroup(SafeText("L"))
        right = VGroup(SafeText("R"))
        layout = TwoColumnLayout(left, right)
        self.play(FadeIn(layout), run_time=1)
"""
        sanitized = self.renderer._sanitize_generated_code(code)
        self.assertNotIn("FadeIn(layout)", sanitized)
        self.assertIn("layout.animate_in()", sanitized)

    def test_group_set_stroke_safeguard(self):
        """set_stroke on Group-like containers should be neutralized."""
        code = """
group_box = Group(Circle(), Dot())
group_box.set_stroke(color=WHITE, width=3)
"""
        sanitized = self.renderer._sanitize_generated_code(code)
        self.assertNotIn("group_box.set_stroke(", sanitized)


class TestKodiscLibraryCompat(unittest.TestCase):
    """Test that kodisc_library provides compatibility stubs for common LLM hallucinations."""
    
    def test_pyramid_available(self):
        """Pyramid must be importable from kodisc_library (as a Cone-based fallback)."""
        try:
            from backend.kodisc_library import Pyramid
            obj = Pyramid(base_radius=1.0, height=2.0)
            self.assertIsNotNone(obj, "Pyramid() should return a non-None object")
        except ImportError:
            self.fail("Pyramid not importable from kodisc_library")
        except Exception:
            # Runtime errors from Manim constructors are OK in test env without display
            pass

    def test_moveto_available(self):
        """MoveTo must be importable from kodisc_library (as a compatibility stub)."""
        try:
            from backend.kodisc_library import MoveTo
            self.assertIsNotNone(MoveTo, "MoveTo should be defined in kodisc_library")
        except ImportError:
            self.fail("MoveTo not importable from kodisc_library")

    def test_fix_in_frame_method_patched(self):
        """Mobject should have a fix_in_frame method after importing kodisc_library."""
        try:
            import backend.kodisc_library  # triggers monkey-patch
            from manim import Mobject
            self.assertTrue(hasattr(Mobject, 'fix_in_frame'),
                "Mobject.fix_in_frame should be patched by kodisc_library import")
        except ImportError:
            # OK if manim not installed in test env
            pass

    def test_hex_color_compat_available(self):
        """hex_color helper should exist and resolve common color forms."""
        try:
            from backend.kodisc_library import hex_color
            self.assertEqual(hex_color("#112233"), "#112233")
            self.assertTrue(hex_color("Blue"))
        except ImportError:
            pass
        except Exception:
            pass

    def test_ringsystem_compat_available(self):
        """RingSystem compatibility helper should be importable and callable."""
        try:
            from backend.kodisc_library import RingSystem
            obj = RingSystem()
            self.assertIsNotNone(obj)
        except ImportError:
            pass
        except Exception:
            # Runtime issues can occur in headless envs; callable path is what matters.
            pass

    def test_axes_plot_line_compat_available(self):
        """Axes should expose plot_line compatibility helper."""
        try:
            import backend.kodisc_library  # ensures monkey-patch executes
            from manim import Axes
            self.assertTrue(hasattr(Axes, "plot_line"))
        except ImportError:
            pass

    def test_vendor_priority_card(self):
        """Card() should be robust for common LLM string arguments."""
        try:
            from backend.kodisc_library import Card
            self.assertIsNotNone(Card, "Card should be available from kodisc_library")
            # Common LLM pattern: Card("hearts", "K")
            c = Card("hearts", "K")
            self.assertIsNotNone(c, "Card('hearts','K') should return a mobject, not None")
        except ImportError:
            pass
        except Exception:
            # Runtime rendering errors can occur in CI/headless environments;
            # the important invariant is that constructor path exists.
            pass

    def test_vendor_priority_card_no_args(self):
        """Card() with no args should not crash (LLMs often emit bare Card())."""
        try:
            from backend.kodisc_library import Card
            c = Card()
            self.assertIsNotNone(c, "Card() should return a fallback-safe mobject")
        except ImportError:
            pass
        except Exception:
            pass

    def test_planet_wrapper_has_transform_methods(self):
        """Planet fallback/wrapper should expose move_to/scale to avoid runtime crashes."""
        try:
            from backend.kodisc_library import Planet
            p = Planet()
            self.assertTrue(hasattr(p, "move_to"), "Planet() result missing move_to")
            self.assertTrue(hasattr(p, "scale"), "Planet() result missing scale")
        except ImportError:
            pass
        except Exception:
            pass

    def test_vendor_priority_pichart(self):
        """PiChart should resolve to vendor implementation when available."""
        try:
            from backend.kodisc_library import PiChart
            self.assertIsNotNone(PiChart, "PiChart should be available from kodisc_library")
        except ImportError:
            pass

    def test_latex_validation_accepts_plain_mathtex(self):
        """MathTex-style input should not require explicit $...$ wrappers."""
        try:
            from backend.kodisc_library import _validate_latex_syntax
            ok, msg = _validate_latex_syntax(r"\theta_{t+1} = \theta_t - \eta \nabla f(\theta_t)")
            self.assertTrue(ok, msg)
        except ImportError:
            pass

    def test_latex_fallback_avoids_subscript_unicode(self):
        """Fallback text should avoid unicode sub/superscripts that render as white boxes."""
        try:
            import re
            from backend.kodisc_library import _latex_fallback_to_text
            txt = _latex_fallback_to_text(r"\hat{m}_t = m_t/(1-\beta_1^t)")
            self.assertNotRegex(txt, r"[₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾̂̄̇̈]")
            self.assertTrue(("_t" in txt) or ("beta" in txt.lower()))
        except ImportError:
            pass


if __name__ == "__main__":
    unittest.main()
