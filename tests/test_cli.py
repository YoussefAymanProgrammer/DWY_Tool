"""Tests for cli.py processing logic (headless)."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from wem_export.parser import parse_whatsapp_txt
from wem_export.dataset import build_examples, split_by_conversation
from wem_export.exporters import export_all
from wem_export.security import sha256_file


def test_cli_process_simulation_arabic(tmp_path: Path):
    """Simulate what the CLI does: parse, build, export all formats."""
    owner_id = "+201000000000"
    in_dir = tmp_path / "in"
    out_dir = tmp_path / "out"
    in_dir.mkdir(parents=True)
    out_dir.mkdir(parents=True)

    content = """[12/05/2024, 10:15:00] أحمد: أهلاً يوسيف!
[12/05/2024, 10:16:30] +201000000000: أهلاً أحمد، كيف حالك؟
[12/05/2024, 10:17:00] أحمد: أنا بخير شكراً.
"""
    src = in_dir / "chat.txt"
    src.write_text(content, encoding="utf-8")

    before_hash = sha256_file(src)

    msgs = list(parse_whatsapp_txt(src, owner_id))
    assert len(msgs) == 3
    from datetime import datetime as _dt
    msgs.sort(key=lambda m: (m.timestamp is None, m.timestamp or _dt.min))

    examples = build_examples(
        msgs, owner_id=owner_id, conversation_id=src.stem, source_file=str(src),
        source_platform="whatsapp", redact_pii=True, min_context=1, max_chars=4000,
    )
    assert len(examples) == 1
    assert examples[0]["role"] == "assistant"
    assert examples[0]["sender_is_owner"] is True

    train, val, test = split_by_conversation(examples)
    all_ex = train + val + test
    for e in all_ex:
        if e in train:
            e["split"] = "train"
        elif e in val:
            e["split"] = "validation"
        else:
            e["split"] = "test"

    exported = export_all(all_ex, out_dir, ["jsonl", "json", "csv", "txt", "html"], owner_id=owner_id)
    assert set(exported.keys()) == {"jsonl", "json", "csv", "txt", "html"}
    for p in exported.values():
        assert p.exists()
        assert p.stat().st_size > 0

    # Source file unchanged
    after_hash = sha256_file(src)
    assert before_hash == after_hash
