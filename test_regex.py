import re

def _sanitize_generated_code(code: str) -> str:
    s = (code or "").strip()
    forbidden = ['manim_physics', 'manim_kodicourse']
    
    for forbidden_mod in forbidden:
        # Remove standalone import lines
        s = re.sub(rf"(?m)^\s*from\s+{forbidden_mod}\s+import.*$", "", s)
        s = re.sub(rf"(?m)^\s*import\s+{forbidden_mod}.*$", "", s)
        # Remove from multi-import lines
        s = re.sub(rf",\s*{forbidden_mod}\s*", "", s)
        s = re.sub(rf"{forbidden_mod}\s*,", "", s)
        s = re.sub(rf"\b{forbidden_mod}\b", "", s)
    
    return s

test_code = """
from manim import *
from manim_physics import *

class AttentionMechanism(Scene):
    pass
"""

sanitized = _sanitize_generated_code(test_code)
print(f"Original:\n{test_code}")
print("-" * 20)
print(f"Sanitized:\n{sanitized}")
print("-" * 20)
if "manim_physics" in sanitized:
    print("FAIL: manim_physics still present")
else:
    print("PASS: manim_physics removed")
