"""Tests for batch processing multiple export files."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from wem_export.parser import parse_whatsapp_txt
from wem_export.dataset import build_examples


def test_batch_multiple_files(tmp_path: Path):
    """Processing multiple files yields records from all of them."""
    owner_id = "+201000000000"
    in_dir = tmp_path / "in"
    in_dir.mkdir(parents=True)

    content1 = """[12/05/2024, 10:15:00] Alice: Hello
[12/05/2024, 10:16:30] +201000000000: Hi Alice
"""
    content2 = """[12/05/2024, 11:00:00] Bob: Hey Youssef
[12/05/2024, 11:01:00] +201000000000: Hello Bob
"""
    (in_dir / "alice.txt").write_text(content1, encoding="utf-8")
    (in_dir / "bob.txt").write_text(content2, encoding="utf-8")

    from datetime import datetime as _dt
    all_examples = []
    for src in sorted(in_dir.glob("*.txt")):
        msgs = list(parse_whatsapp_txt(src, owner_id))
        msgs.sort(key=lambda m: (m.timestamp is None, m.timestamp or _dt.min))
        ex = build_examples(
            msgs, owner_id=owner_id, conversation_id=src.stem, source_file=str(src),
            source_platform="whatsapp", redact_pii=True, min_context=1, max_chars=4000,
        )
        all_examples.extend(ex)

    assert len(all_examples) == 2  # one owner message per file
    conv_ids = {e["conversation_id"] for e in all_examples}
    assert conv_ids == {"alice", "bob"}
