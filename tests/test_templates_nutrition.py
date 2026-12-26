"""Tests for ML templates and Nutrition label — differentiating features."""
from __future__ import annotations

from pathlib import Path

from wem_export.templates import (
    to_sfttrainer_format,
    to_alpaca_format,
    to_openai_chat_format,
    to_sharegpt_format,
)
from wem_export.nutrition import generate_nutrition_label


def test_sfttrainer_format():
    records = [{
        "record_id": "r1", "role": "assistant", "sender_is_owner": True,
        "content": "I am fine",
        "context": [
            {"sender_is_owner": False, "content": "Hello", "sender": "Alice"},
            {"sender_is_owner": True, "content": "Hi", "sender": "You"},
        ],
    }]
    out = to_sfttrainer_format(records)
    assert len(out) == 1
    assert out[0]["messages"][0]["role"] == "user"
    assert out[0]["messages"][0]["content"] == "Hello"
    assert out[0]["messages"][1]["role"] == "assistant"
    assert out[0]["messages"][1]["content"] == "Hi"
    assert out[0]["messages"][2]["role"] == "assistant"
    assert out[0]["messages"][2]["content"] == "I am fine"


def test_alpaca_format():
    records = [{
        "record_id": "r1", "role": "assistant", "sender_is_owner": True,
        "content": "Hi there",
        "context": [{"sender_is_owner": False, "content": "Hello", "sender": "Alice"}],
    }]
    out = to_alpaca_format(records)
    assert len(out) == 1
    assert "instruction" in out[0]
    assert "input" in out[0]
    assert "output" in out[0]
    assert out[0]["output"] == "Hi there"


def test_sharegpt_format():
    records = [{
        "record_id": "r1", "role": "assistant", "sender_is_owner": True,
        "content": "Hi",
        "context": [],
    }]
    out = to_sharegpt_format(records)
    assert len(out) == 1
    assert out[0]["conversations"][0]["from"] == "assistant"
    assert out[0]["conversations"][0]["value"] == "Hi"


def test_nutrition_label(tmp_path: Path):
    records = [
        {"role": "assistant", "sender_is_owner": True, "content": "مرحبا",
         "is_pii_redacted": False, "is_low_quality": False,
         "is_media_placeholder": False, "is_system_notification": False,
         "split": "train", "sender": "+123", "quality_score": 0.9, "quality_level": "high",
         "dialect": {"is_arabic_script": True, "language_tag": "ar"}},
        {"role": "assistant", "sender_is_owner": True, "content": "Hello",
         "is_pii_redacted": True, "is_low_quality": True, "low_quality_reason": "too_short",
         "is_media_placeholder": False, "is_system_notification": False,
         "split": "test", "sender": "+123", "quality_score": 0.2, "quality_level": "low",
         "dialect": {"is_arabic_script": False, "language_tag": "en"}},
    ]
    out = tmp_path / "nutrition.json"
    label = generate_nutrition_label(records, "+123", [], ["jsonl"], out)
    assert label["total_records"] == 2
    assert label["owner_messages"] == 2
    assert label["pii_redacted_count"] == 1
    assert label["low_quality_count"] == 1
    assert label["splits"]["train"] == 1
    assert label["splits"]["test"] == 1
    assert out.exists()
