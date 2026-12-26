"""Pytest fixtures for DWY Tool tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest


@pytest.fixture
def sample_whatsapp_txt(tmp_path: Path) -> Path:
    """A small anonymized WhatsApp export with Arabic + English."""
    content = """[12/05/2024, 10:15:00] Ahmed: أهلاً يا يوسيف!
كيف حالك اليوم؟
[12/05/2024, 10:16:30] +201000000000: أنا بخير، شكراً للسؤال.
[12/05/2024, 10:17:00] Ahmed: هل يمكنك إرسال الملف؟
<Media omitted>
[12/05/2024, 10:18:00] +201000000000: نعم، خذه هنا.
[12/05/2024, 10:18:05] Ahmed: شكراً جزيلاً!
Messages and calls are end-to-end encrypted.
"""
    p = tmp_path / "chat_ahmed.txt"
    p.write_text(content, encoding="utf-8")
    return p


@pytest.fixture
def sample_meta_dyi_json(tmp_path: Path) -> Path:
    """A small anonymized Meta DYI messages.json."""
    data = {
        "messages": [
            {
                "sender_name": "Sarah",
                "timestamp_ms": 1715501700000,
                "content": "Hello Youssef!",
                "type": "generic",
            },
            {
                "sender_name": "Youssef",
                "timestamp_ms": 1715501760000,
                "content": "Hi Sarah, how are you?",
                "type": "generic",
            },
            {
                "sender_name": "Sarah",
                "timestamp_ms": 1715501820000,
                "content": "Call me at +1234567890 or email me@test.com",
                "type": "generic",
            },
        ]
    }
    p = tmp_path / "messages.json"
    p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return p


@pytest.fixture
def owner_id() -> str:
    return "+201000000000"


@pytest.fixture
def meta_owner_id() -> str:
    return "Youssef"
