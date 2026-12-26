"""Unit tests for DWY Tool: parser, redaction, security, dataset, schema."""
from __future__ import annotations

from datetime import datetime as _dt
from pathlib import Path

import pytest

from wem_export.parser import parse_whatsapp_txt, parse_meta_dyi_json
from wem_export.dataset import build_examples, split_by_conversation
from wem_export.redaction import detect_pii, redact_text
from wem_export.security import resolve_and_contain, sha256_file
from wem_export.schema import ConversationRecord


# ---- parser tests ----

def test_parse_whatsapp_arabic(sample_whatsapp_txt, owner_id):
    msgs = list(parse_whatsapp_txt(sample_whatsapp_txt, owner_id))
    # 5 messages: 2 owner + 3 participant (last participant msg absorbs the
    # timestamp-less system line as continuation — correct parser behavior)
    assert len(msgs) == 5
    owners = [m for m in msgs if m.is_owner]
    participants = [m for m in msgs if not m.is_owner]
    assert len(owners) == 2
    assert len(participants) == 3
    # Arabic preserved
    assert "أهلاً" in msgs[0].text
    assert "أنا بخير" in msgs[1].text
    # Timestamps parsed
    assert msgs[0].timestamp is not None
    assert msgs[0].timestamp.hour == 10
    assert msgs[0].timestamp.minute == 15
    # Media classified
    media_msgs = [m for m in msgs if m.message_type == "media"]
    assert len(media_msgs) == 1
    # Last participant message includes the system line as continuation
    assert "Messages and calls are end-to-end encrypted" in msgs[-1].text


def test_parse_meta_dyi(sample_meta_dyi_json, meta_owner_id):
    msgs = list(parse_meta_dyi_json(sample_meta_dyi_json, meta_owner_id))
    assert len(msgs) == 3
    owners = [m for m in msgs if m.is_owner]
    assert len(owners) == 1
    assert owners[0].sender == "Youssef"
    participants = [m for m in msgs if not m.is_owner]
    assert len(participants) == 2


# ---- redaction tests ----

def test_redact_phones_and_emails():
    text = "Call +201000000000 or email youssef@example.com"
    result = redact_text(text)
    assert "[REDACTED_PHONE]" in result
    assert "[REDACTED_EMAIL]" in result
    assert "+201000000000" not in result
    assert "youssef@example.com" not in result


def test_detect_pii():
    findings = detect_pii("Phone +1234567890 and email a@b.com")
    kinds = {f.kind for f in findings}
    assert "phone" in kinds
    assert "email" in kinds


# ---- security tests ----

def test_resolve_and_contain_blocks_traversal(tmp_path):
    base = tmp_path / "base"
    base.mkdir()
    # Safe
    safe = resolve_and_contain(base, "sub/file.txt")
    assert safe == base / "sub" / "file.txt"
    # Traversal blocked
    with pytest.raises(Exception):
        resolve_and_contain(base, "../../../etc/passwd")
    with pytest.raises(Exception):
        resolve_and_contain(base, "/absolute/path")


def test_sha256_deterministic(tmp_path):
    p = tmp_path / "f.txt"
    p.write_text("hello world", encoding="utf-8")
    h1 = sha256_file(p)
    h2 = sha256_file(p)
    assert h1 == h2
    assert len(h1) == 64


# ---- dataset tests ----

def test_build_examples_assistant_only(sample_whatsapp_txt, owner_id):
    msgs = list(parse_whatsapp_txt(sample_whatsapp_txt, owner_id))
    msgs.sort(key=lambda m: (m.timestamp is None, m.timestamp or _dt.min))
    examples = build_examples(
        msgs, owner_id=owner_id, conversation_id="chat", source_file="x.txt",
        source_platform="whatsapp", redact_pii=True, min_context=1, max_chars=4000,
    )
    # Only owner messages are assistant targets
    for ex in examples:
        assert ex["role"] == "assistant"
        assert ex["sender_is_owner"] is True
    # Context excludes future messages
    assert examples[0]["context_message_count"] == 1
    assert examples[1]["context_message_count"] == 3


def test_split_by_conversation_no_leakage():
    examples = [
        {"conversation_id": "c1", "role": "assistant"},
        {"conversation_id": "c1", "role": "assistant"},
        {"conversation_id": "c2", "role": "assistant"},
        {"conversation_id": "c3", "role": "assistant"},
        {"conversation_id": "c4", "role": "assistant"},
    ]
    train, val, test = split_by_conversation(examples, 0.5, 0.25, 0.25)
    conv_splits = {}
    for split_name, split in (("train", train), ("val", val), ("test", test)):
        for ex in split:
            conv_splits.setdefault(ex["conversation_id"], set()).add(split_name)
    for conv, splits in conv_splits.items():
        assert len(splits) == 1, f"Conversation {conv} leaked across splits: {splits}"


# ---- schema tests ----

def test_schema_valid_record():
    rec = ConversationRecord(
        record_id="abc123",
        conversation_id="c1",
        source_file="/path/chat.txt",
        source_platform="whatsapp",
        role="assistant",
        sender_id="+201000000000",
        sender_is_owner=True,
        content="مرحبا",
        split="train",
    )
    assert rec.role == "assistant"
    jsonl = rec.to_jsonl()
    assert "\"role\":\"assistant\"" in jsonl


def test_schema_rejects_empty_content():
    with pytest.raises(Exception):
        ConversationRecord(
            record_id="x", conversation_id="c", source_file="f.txt",
            source_platform="whatsapp", role="assistant", sender_id="+1",
            sender_is_owner=True, content="", split="train",
        )
