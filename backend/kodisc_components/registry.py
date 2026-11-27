"""Component registry for local + vendor Manim components."""

from __future__ import annotations

import ast
import importlib
import importlib.util
import inspect
import os
import sys
from pathlib import Path
from types import ModuleType
from typing import Dict

try:
    from manim import VGroup, Scene, ThreeDScene
except Exception:  # pragma: no cover - safe fallback for non-manim environments
    class VGroup:  # type: ignore
        def __init__(self, *args, **kwargs):
            pass

    class Scene:  # type: ignore
        def __init__(self, *args, **kwargs):
            pass

    class ThreeDScene(Scene):  # type: ignore
        pass


_COMPONENTS: Dict[str, object] = {}
_INITIALIZED = False


def _safe_import_module(name: str, file_path: Path | None = None) -> ModuleType | None:
    try:
        if file_path:
            spec = importlib.util.spec_from_file_location(name, str(file_path))
            if not spec or not spec.loader:
                return None
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)  # type: ignore[misc]
            return mod
        return importlib.import_module(name)
    except Exception:
        return None


def _add_from_module(mod: ModuleType, target: Dict[str, object]) -> None:
    try:
        for name, obj in vars(mod).items():
            if name.startswith("_"):
                continue
            if inspect.isclass(obj) or inspect.isfunction(obj):
                target.setdefault(name, obj)
    except Exception:
        pass


def _make_stub_class(name: str, base) -> type:
    class _Stub(base):  # type: ignore[misc]
        def __init__(self, *args, **kwargs):
            try:
                super().__init__(*args, **kwargs)
            except Exception:
                try:
                    base.__init__(self)  # type: ignore[misc]
                except Exception:
                    pass

    _Stub.__name__ = name
    return _Stub


def _make_stub_function(name: str):
    def _stub(*args, **kwargs):
        try:
            return VGroup()
        except Exception:
            return None

    _stub.__name__ = name
    return _stub


def _register_stubs_from_file(py_path: Path, target: Dict[str, object]) -> None:
    try:
        src = py_path.read_text(encoding="utf-8")
        tree = ast.parse(src)
    except Exception:
        return
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            base_names = []
            for base in node.bases:
                if isinstance(base, ast.Name):
                    base_names.append(base.id)
                elif isinstance(base, ast.Attribute):
                    base_names.append(base.attr)
            is_scene = any("Scene" in n for n in base_names) or node.name.endswith("Scene")
            # Only treat as 3D scene stubs when the class is actually a Scene subclass.
            # Classes like Planet(ThreeDVMobject) are mobjects and must not become Scene stubs.
            is_three_d_scene = any(n in {"ThreeDScene", "SpecialThreeDScene"} for n in base_names)
            base_cls = ThreeDScene if (is_scene and is_three_d_scene) else (Scene if is_scene else VGroup)
            target.setdefault(node.name, _make_stub_class(node.name, base_cls))
        elif isinstance(node, ast.FunctionDef):
            target.setdefault(node.name, _make_stub_function(node.name))


def _vendor_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _add_sys_path(path: Path) -> None:
    try:
        p = str(path)
        if p not in sys.path:
            sys.path.append(p)
    except Exception:
        pass


def _register_local_components(target: Dict[str, object]) -> None:
    try:
        from . import (  # type: ignore
            ExplainerPanel,
            TwoColumnLayout,
            SVGPanel,
            StepBadge,
            HUDText,
            layout_title_and_panel,
            RotatingFunction,
            SlopeField,
            BetterPolygon,
            Card,
            CardSuit,
            Flip,
            PiChart,
            ParticleSimulation,
        )

        for name, obj in {
            "ExplainerPanel": ExplainerPanel,
            "TwoColumnLayout": TwoColumnLayout,
            "SVGPanel": SVGPanel,
            "StepBadge": StepBadge,
            "HUDText": HUDText,
            "layout_title_and_panel": layout_title_and_panel,
            "RotatingFunction": RotatingFunction,
            "SlopeField": SlopeField,
            "BetterPolygon": BetterPolygon,
            "Card": Card,
            "CardSuit": CardSuit,
            "Flip": Flip,
            "PiChart": PiChart,
            "ParticleSimulation": ParticleSimulation,
        }.items():
            target.setdefault(name, obj)
    except Exception:
        pass


def _register_vendor_components(target: Dict[str, object]) -> None:
    root = _vendor_root()
    animations_root = root / "archive" / "vendors" / "animations-main"
    astronomy_root = root / "archive" / "vendors" / "manim-Astronomy-main" / "build" / "lib"
    astronomy_pkg = astronomy_root / "manim_Astronomy"

    # Manim Astronomy package (attempt real import first)
    if astronomy_root.exists():
        _add_sys_path(astronomy_root)
        mod = _safe_import_module("manim_Astronomy")
        if mod:
            _add_from_module(mod, target)
        elif astronomy_pkg.exists():
            for py_file in astronomy_pkg.rglob("*.py"):
                _register_stubs_from_file(py_file, target)

    # animations-main (likely manimlib; register stubs if import fails)
    if animations_root.exists():
        for py_file in animations_root.rglob("*.py"):
            if "__pycache__" in py_file.parts:
                continue
            # Try to import only for local custom modules; otherwise stub
            if "custom" in py_file.parts:
                mod_name = "vendor_anim_" + "_".join(py_file.relative_to(animations_root).with_suffix("").parts)
                mod = _safe_import_module(mod_name, py_file)
                if mod:
                    _add_from_module(mod, target)
                    continue
            _register_stubs_from_file(py_file, target)


def build_components() -> Dict[str, object]:
    global _INITIALIZED, _COMPONENTS
    if _INITIALIZED:
        return _COMPONENTS
    target: Dict[str, object] = {}
    _register_local_components(target)
    _register_vendor_components(target)
    _COMPONENTS = target
    _INITIALIZED = True
    return _COMPONENTS


COMPONENTS = build_components()
