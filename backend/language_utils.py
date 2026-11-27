from __future__ import annotations

"""Language normalization utilities used across backend services.

Functions here are intentionally dependency-free so they can be safely
imported from legacy modules (e.g., backend.services.audio_service) and the
new backend under backend/new_backend/.
"""

from typing import Optional


def _clean(s: Optional[str]) -> str:
    if not s:
        return ""
    return str(s).strip().lower().replace("_", "-")


def normalize_lang_input(lang: Optional[str]) -> str:
    """Normalize arbitrary language inputs (names or codes) to a short code.

    This returns a best-effort BCP47-like code or ISO 639-1 style where
    practical. It is not exhaustive, but covers common languages our app uses.
    """
    l = _clean(lang)
    if not l:
        return "en"

    synonyms = {
        # English
        "english": "en", "en": "en", "en-us": "en", "en-gb": "en",
        # Filipino / Tagalog
        "filipino": "tl", "tagalog": "tl", "fil": "tl", "tl": "tl", "tl-ph": "tl",
        # Spanish
        "spanish": "es", "es": "es", "es-es": "es", "es-mx": "es", "es-419": "es",
        # Portuguese
        "portuguese": "pt", "português": "pt", "pt": "pt", "pt-br": "pt", "pt-pt": "pt",
        # French
        "french": "fr", "fr": "fr", "fr-fr": "fr", "fr-ca": "fr",
        # Others commonly encountered
        "german": "de", "de": "de",
        "italian": "it", "it": "it",
        "japanese": "ja", "ja": "ja",
        "korean": "ko", "ko": "ko",
        "arabic": "ar", "ar": "ar",
        "hindi": "hi", "hi": "hi",
        "chinese": "zh-cn", "mandarin": "zh-cn", "zh": "zh-cn", "zh-cn": "zh-cn", "cn": "zh-cn",
        "traditional chinese": "zh-tw", "zh-tw": "zh-tw", "tw": "zh-tw",
        "russian": "ru", "ru": "ru",
        "turkish": "tr", "tr": "tr",
        "indonesian": "id", "bahasa": "id", "id": "id",
        "vietnamese": "vi", "vi": "vi",
        "dutch": "nl", "nl": "nl",
        "swedish": "sv", "sv": "sv",
        "norwegian": "no", "no": "no",
        "danish": "da", "da": "da",
        "finnish": "fi", "fi": "fi",
        "polish": "pl", "pl": "pl",
        "czech": "cs", "cs": "cs",
        "greek": "el", "el": "el",
        "hungarian": "hu", "hu": "hu",
        "romanian": "ro", "ro": "ro",
        "slovak": "sk", "sk": "sk",
        "ukrainian": "uk", "uk": "uk",
        "bulgarian": "bg", "bg": "bg",
        "croatian": "hr", "hr": "hr",
        "serbian": "sr", "sr": "sr",
        "hebrew": "he", "he": "he", "iw": "he",
        "thai": "th", "th": "th",
        "malay": "ms", "ms": "ms",
    }

    return synonyms.get(l, l)


def map_language_for_gtts(lang: Optional[str]) -> str:
    """Map normalized language to a gTTS-compatible code.

    We constrain outputs to a conservative set known to work broadly with gTTS.
    If the input is unknown, default to English ("en").
    """
    l = normalize_lang_input(lang)

    # Conservative mapping to gTTS codes
    gtts_map = {
        "en": "en",
        "tl": "tl",  # Tagalog (Filipino)
        "es": "es",
        "pt": "pt",  # Prefer generic; some installs also support 'pt-br'
        "fr": "fr",
        "de": "de",
        "it": "it",
        "ja": "ja",
        "ko": "ko",
        "ar": "ar",
        "hi": "hi",
        "zh-cn": "zh-CN",
        "zh-tw": "zh-TW",
        "ru": "ru",
        "tr": "tr",
        "id": "id",
        "vi": "vi",
        "nl": "nl",
        "sv": "sv",
        "no": "no",
        "da": "da",
        "fi": "fi",
        "pl": "pl",
        "cs": "cs",
        "el": "el",
        "hu": "hu",
        "ro": "ro",
        "sk": "sk",
        "uk": "uk",
        "bg": "bg",
        "hr": "hr",
        "sr": "sr",
        "he": "he",
        "th": "th",
        "ms": "ms",
    }

    return gtts_map.get(l, "en")


def language_display_name(lang: Optional[str]) -> str:
    """Return a human-friendly display name for use in prompts/UI."""
    l = normalize_lang_input(lang)
    display = {
        "en": "English",
        "tl": "Filipino",
        "es": "Spanish",
        "pt": "Portuguese",
        "fr": "French",
        "de": "German",
        "it": "Italian",
        "ja": "Japanese",
        "ko": "Korean",
        "ar": "Arabic",
        "hi": "Hindi",
        "zh-cn": "Chinese (Simplified)",
        "zh-tw": "Chinese (Traditional)",
        "ru": "Russian",
        "tr": "Turkish",
        "id": "Indonesian",
        "vi": "Vietnamese",
        "nl": "Dutch",
        "sv": "Swedish",
        "no": "Norwegian",
        "da": "Danish",
        "fi": "Finnish",
        "pl": "Polish",
        "cs": "Czech",
        "el": "Greek",
        "hu": "Hungarian",
        "ro": "Romanian",
        "sk": "Slovak",
        "uk": "Ukrainian",
        "bg": "Bulgarian",
        "hr": "Croatian",
        "sr": "Serbian",
        "he": "Hebrew",
        "th": "Thai",
        "ms": "Malay",
    }
    return display.get(l, "English")


