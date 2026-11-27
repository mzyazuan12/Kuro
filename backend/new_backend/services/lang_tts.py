from __future__ import annotations

from typing import Tuple
import re

try:
    from langdetect import detect  # lightweight heuristic
except Exception:
    detect = None


def detect_language(text: str) -> str:
    if not text:
        return "en"
    # Prefer langdetect if installed
    if detect:
        try:
            code = detect(text)
            # Normalize some codes for gTTS compatibility
            mapping = {
                "zh-cn": "zh-CN",
                "zh-tw": "zh-TW",
                "ja": "ja",
                "ar": "ar",
            }
            return mapping.get(code.lower(), code)
        except Exception:
            pass

    # Lightweight Unicode block heuristic for common scripts
    ranges = [
        ("ar", [
            (0x0600, 0x06FF), (0x0750, 0x077F), (0x08A0, 0x08FF),
        ]),
        ("hi", [(0x0900, 0x097F)]),  # Devanagari
        ("zh-CN", [  # CJK Unified: used by both Chinese and Japanese (kanji)
            (0x4E00, 0x9FFF), (0x3400, 0x4DBF),  # CJK Unified + Ext A
        ]),
        ("ja", [(0x3040, 0x309F), (0x30A0, 0x30FF)]),  # Hiragana, Katakana
        ("ko", [(0xAC00, 0xD7AF)]),  # Hangul
        ("ru", [(0x0400, 0x04FF)]),  # Cyrillic (approx -> Russian)
        ("he", [(0x0590, 0x05FF)]),  # Hebrew
        ("th", [(0x0E00, 0x0E7F)]),  # Thai
        ("el", [(0x0370, 0x03FF)]),  # Greek
        ("fa", [(0x0600, 0x06FF)]),  # Persian shares Arabic block
    ]

    total = len(text)
    if total == 0:
        return "en"
    best = ("en", 0)
    count_map: dict[str, int] = {}
    for code, blocks in ranges:
        count = 0
        for ch in text:
            o = ord(ch)
            for a, b in blocks:
                if a <= o <= b:
                    count += 1
                    break
        count_map[code] = count
        if count > best[1]:
            best = (code, count)

    # Explicit CJK policy: if any Hiragana/Katakana is present -> Japanese; else if any CJK ideographs -> Chinese
    if count_map.get("ja", 0) > 0:
        return "ja"
    if count_map.get("zh-CN", 0) > 0:
        return "zh-CN"
    # Otherwise, keep previous heuristic
    if best[1] / max(total, 1) >= 0.1:
        return best[0]

    # Latin languages: try a quick heuristic based on diacritics & words
    lower = text.lower()
    # Prefer French detection without colliding with Spanish
    if re.search(r"[àâçéèêëîïôœùûüÿ]", lower):
        return "fr"
    if re.search(r"[áéíóúñ]", lower):
        return "es"
    if re.search(r"[äöüß]", lower):
        return "de"
    if re.search(r"[ãõáéíóúç]", lower):
        return "pt"
    # Filipino/Tagalog: simple heuristic with frequent particles
    if re.search(r"\b(ang|ng|mga|sa|ako|ikaw|siya|sila|natin|namin|ninyong)\b", lower):
        return "tl"
    if re.search(r"[ìíîòóù]", lower):
        return "it"

    return "en"

