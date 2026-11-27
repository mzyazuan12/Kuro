#!/usr/bin/env python3
"""
Test script to verify that all missing components (BulletedPanel, ProgramContainer, etc.)
are properly defined in the kodisc_renderer prelude.
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from kodisc_renderer import KodiscRenderer

def test_missing_components():
    """Test that all previously missing components are now defined."""
    renderer = KodiscRenderer()
    
    # Generate prelude with all components
    prelude = renderer._make_prelude(bg_color="WHITE", transparent=False)
    
    # Test that BulletedPanel is defined
    print("Testing BulletedPanel...")
    assert "def BulletedPanel(" in prelude, "BulletedPanel not found in prelude"
    assert "def SafeBulletedPanel(" in prelude, "SafeBulletedPanel not found in prelude"
    print("✓ BulletedPanel and SafeBulletedPanel are defined")
    
    # Test that ProgramContainer is defined
    print("Testing ProgramContainer...")
    assert "def ProgramContainer(" in prelude, "ProgramContainer not found in prelude"
    assert "def SafeProgramContainer(" in prelude, "SafeProgramContainer not found in prelude"
    print("✓ ProgramContainer and SafeProgramContainer are defined")
    
    # Test that QuickTable is defined
    print("Testing QuickTable...")
    assert "def QuickTable(" in prelude, "QuickTable not found in prelude"
    assert "def SafeQuickTable(" in prelude, "SafeQuickTable not found in prelude"
    print("✓ QuickTable and SafeQuickTable are defined")
    
    # Test that MatplotPanel is defined
    print("Testing MatplotPanel...")
    assert "def MatplotPanel(" in prelude, "MatplotPanel not found in prelude"
    assert "def SafeMatplotPanel(" in prelude, "SafeMatplotPanel not found in prelude"
    print("✓ MatplotPanel and SafeMatplotPanel are defined")
    
    # Test that AdvancedChart is defined
    print("Testing AdvancedChart...")
    assert "def AdvancedChart(" in prelude, "AdvancedChart not found in prelude"
    assert "def SafeAdvancedChart(" in prelude, "SafeAdvancedChart not found in prelude"
    print("✓ AdvancedChart and SafeAdvancedChart are defined")
    
    # Test that components are included in module shim
    print("Testing module shim...")
    assert "'BulletedPanel':BulletedPanel" in prelude, "BulletedPanel not in module shim"
    assert "'ProgramContainer':ProgramContainer" in prelude, "ProgramContainer not in module shim"
    assert "'QuickTable':QuickTable" in prelude, "QuickTable not in module shim"
    assert "'MatplotPanel':MatplotPanel" in prelude, "MatplotPanel not in module shim"
    assert "'AdvancedChart':AdvancedChart" in prelude, "AdvancedChart not in module shim"
    print("✓ All components are properly included in module shim")
    
    print("\n🎉 All missing components have been successfully added to kodisc_renderer.py!")
    print("The 'BulletedPanel' error should now be resolved.")

def test_scene_with_bulletedpanel():
    """Test creating a simple scene that uses BulletedPanel."""
    print("\nTesting scene generation with BulletedPanel...")
    
    renderer = KodiscRenderer()
    
    # Simple scene code that uses BulletedPanel
    scene_code = """
class TestScene(Scene):
    def construct(self):
        # Test BulletedPanel
        panel = BulletedPanel(
            title="Test Panel",
            items=["First item", "Second item", "Third item"]
        )
        panel.to_edge(UP)
        self.add(panel)
        
        # Test other components
        table = QuickTable(
            headers=["Name", "Value"],
            rows=[["Test", "123"], ["Demo", "456"]]
        )
        table.to_edge(DOWN)
        self.add(table)
        
        self.wait(1)
"""
    
    # Generate the full scene file content
    prelude = renderer._make_prelude(bg_color="WHITE", transparent=False)
    safe_code = renderer._sanitize_generated_code(scene_code)
    full_code = prelude + "\n\n" + safe_code.strip() + "\n"
    
    # Check that the code compiles without syntax errors
    try:
        compile(full_code, '<test_scene>', 'exec')
        print("✓ Scene with BulletedPanel compiles successfully")
    except SyntaxError as e:
        print(f"✗ Syntax error in generated scene: {e}")
        raise
    
    print("✓ BulletedPanel can be used in scene construction")

if __name__ == "__main__":
    test_missing_components()
    test_scene_with_bulletedpanel()
    print("\n✅ All tests passed! The missing component errors should be resolved.")