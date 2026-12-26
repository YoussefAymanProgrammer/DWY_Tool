"""Arabic Dialect Intelligence.

Differentiator: Detects Arabic vs. Arabet (Arabic written in Latin script),
Egyptian dialect markers, and offers optional normalization. All processing is
local and optional — nothing is forced on the user.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class DialectAnalysis:
    is_arabic_script: bool
    is_arabet: bool  # Arabic in Latin script
    is_egyptian_dialect: bool
    has_diacritics: bool
    language_tag: str  # "ar", "ar-EG", "en", "mixed", "other"


# Common Egyptian dialect markers (Arabic script)
EGYPTIAN_MARKERS_AR = {
    "أيه", "إيه", "يا", "يا ريت", "كده", "كمان", "أيوه", "لا", "مش", "إنت",
    "إنتِ", "أنا", "إحنا", "يا جماعة", "يا نهار أبيض", "صح", "خطأ", " Ekim",
}

# Common Arabet (Latin-script Arabic) markers
ARABET_MARKERS = {
    "ahlan", "marhaba", "shukran", "aywa", "la", "mesh", "enta", "enti",
    "ana", "ehna", "keef", "alak", "alak", "wa", "ma", "fi", "mashi",
    "yalla", "inshallah", "mashallah", "alhamdulillah",
}

ARABET_PATTERNS = [
    r"\b7\b", r"\b3\b", r"\b5\b", r"\b2\b", r"\b9\b",  # Arabet numerals
]


def analyze_dialect(text: str) -> DialectAnalysis:
    if not text:
        return DialectAnalysis(False, False, False, False, "other")

    has_arabic_script = any("\u0600" <= ch <= "\u06FF" for ch in text)
    has_english = any("a" <= ch.lower() <= "z" for ch in text)

    # Detect Arabet: Latin script with Arabic markers or numerals
    arabet_score = sum(1 for m in ARABET_MARKERS if m in text.lower())
    arabet_numerals = bool(re.search("|".join(ARABET_PATTERNS), text))
    is_arabet = (not has_arabic_script) and (arabet_score > 0 or arabet_numerals)

    # Detect Egyptian dialect markers
    is_egyptian = any(m in text for m in EGYPTIAN_MARKERS_AR)

    # Diacritics (Arabic tashkeel)
    has_diacritics = bool(re.search(r"[\u064B-\u065F]", text))

    if has_arabic_script and has_english:
        lang = "mixed"
    elif has_arabic_script:
        lang = "ar-EG" if is_egyptian else "ar"
    elif is_arabet:
        lang = "ar-EG" if is_egyptian else "ar"
    elif has_english:
        lang = "en"
    else:
        lang = "other"

    return DialectAnalysis(
        is_arabic_script=has_arabic_script,
        is_arabet=is_arabet,
        is_egyptian_dialect=is_egyptian,
        has_diacritics=has_diacritics,
        language_tag=lang,
    )


def normalize_arabet(text: str) -> str:
    """Optional: convert common Arabet to Arabic script (best-effort)."""
    # This is a stub — full Arabet→Arabic requires a large mapping table.
    # Users can opt-in later; we don't auto-convert to avoid data corruption.
    return text
