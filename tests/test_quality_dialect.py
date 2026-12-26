"""Tests for Quality scoring and Dialect analysis — differentiating features."""
from __future__ import annotations

from wem_export.quality import score_message
from wem_export.dialect import analyze_dialect


def test_quality_high():
    q = score_message("Hello, how are you?", "text", False, context_count=3)
    assert q.level == "high"
    assert q.score > 0.7


def test_quality_empty():
    q = score_message("", "text", False, context_count=1)
    assert q.level == "low"
    assert q.score == 0.0


def test_quality_system():
    q = score_message("Messages are encrypted", "system", True, context_count=0)
    assert q.level in ("low", "medium")
    assert "system_notification" in q.reasons


def test_quality_media():
    q = score_message("<Media omitted>", "media", False, context_count=2)
    assert "media_placeholder" in q.reasons


def test_quality_repetitive():
    q = score_message("hhhhhhhh", "text", False, context_count=1)
    assert "repetitive" in q.reasons


def test_dialect_arabic_script():
    d = analyze_dialect("أهلاً يوسيف، كيف حالك؟")
    assert d.is_arabic_script is True
    # "يا" is an Egyptian dialect marker, so tagged ar-EG
    assert d.language_tag in ("ar", "ar-EG")


def test_dialect_arabic_non_egyptian():
    d = analyze_dialect("مرحباً كيف حالك")
    assert d.is_arabic_script is True
    assert d.language_tag == "ar"


def test_dialect_english():
    d = analyze_dialect("Hello Youssef, how are you?")
    assert d.is_arabic_script is False
    assert d.language_tag == "en"


def test_dialect_mixed():
    d = analyze_dialect("أهلاً Youssef، كيف حالك؟")
    assert d.language_tag == "mixed"


def test_dialect_arabet_numerals():
    d = analyze_dialect("ahlan ya 7abibi")
    assert d.is_arabet is True


def test_dialect_empty():
    d = analyze_dialect("")
    assert d.language_tag == "other"
