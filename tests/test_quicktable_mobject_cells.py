import pytest


def test_quicktable_accepts_mobject_cells_in_prelude():
    """Regression test: QuickTable should not stringify Text(...) into \"Text('A')\".

    We verify the generated prelude includes Mobject-aware handling.
    """
    from backend.kodisc_renderer import KodiscRenderer

    renderer = KodiscRenderer()
    prelude = renderer._make_prelude(bg_color="#000000", transparent=False)

    assert "def QuickTable(" in prelude
    assert "isinstance(h, Mobject)" in prelude
    assert "isinstance(c, Mobject)" in prelude


