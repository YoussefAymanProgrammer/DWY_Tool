"""Tests for idempotent processing and idempotent record IDs."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from wem_export.parser import parse_whatsapp_txt
from wem_export.dataset import build_examples, split_by_conversation


def test_record_ids_deterministic(tmp_path: Path):
    """Same input -> same record_id every time (idempotent)."""
    owner_id = "+201000000000"
    content = """[12/05/2024, 10:15:00] أحمد: أهلاً يوسيف!
[12/05/2024, 10:16:30] +201000000000: أهلاً أحمد، كيف حالك؟
"""
    src = tmp_path / "chat.txt"
    src.write_text(content, encoding="utf-8")

    from datetime import datetime as _dt
    msgs = list(parse_whatsapp_txt(src, owner_id))
    msgs.sort(key=lambda m: (m.timestamp is None, m.timestamp or _dt.min))

    ex1 = build_examples(
        msgs, owner_id=owner_id, conversation_id="chat", source_file=str(src),
        source_platform="whatsapp", redact_pii=True, min_context=1, max_chars=4000,
    )
    ex2 = build_examples(
        msgs, owner_id=owner_id, conversation_id="chat", source_file=str(src),
        source_platform="whatsapp", redact_pii=True, min_context=1, max_chars=4000,
    )

    assert ex1[0]["record_id"] == ex2[0]["record_id"]
    assert len(ex1) == len(ex2)


def test_split_deterministic_with_seed():
    """Same seed -> same split assignment."""
    examples = [
        {"conversation_id": f"c{i}", "role": "assistant"} for i in range(20)
    ]
    t1, v1, te1 = split_by_conversation(examples, 0.8, 0.1, 0.1, seed=42)
    t2, v2, te2 = split_by_conversation(examples, 0.8, 0.1, 0.1, seed=42)
    assert [e["conversation_id"] for e in t1] == [e["conversation_id"] for e in t2]
    assert [e["conversation_id"] for e in v1] == [e["conversation_id"] for e in v2]
    assert [e["conversation_id"] for e in te1] == [e["conversation_id"] for e in te2]
