"""Integration test: full pipeline from parse to export formats."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
import json

from wem_export.parser import parse_whatsapp_txt
from wem_export.dataset import build_examples, split_by_conversation
from wem_export.exporters import export_all
from wem_export.security import sha256_file, atomic_write


def test_full_pipeline_arabic(tmp_path: Path):
    owner_id = "+201000000000"
    content = """[12/05/2024, 10:15:00] أحمد: أهلاً يوسيف!
[12/05/2024, 10:16:30] +201000000000: أهلاً أحمد، كيف حالك؟
[12/05/2024, 10:17:00] أحمد: أنا بخير شكراً.
"""
    src = tmp_path / "in" / "chat.txt"
    src.parent.mkdir(parents=True, exist_ok=True)
    src.write_text(content, encoding="utf-8")

    msgs = list(parse_whatsapp_txt(src, owner_id))
    assert len(msgs) == 3
    from datetime import datetime as _dt
    msgs.sort(key=lambda m: (m.timestamp is None, m.timestamp or _dt.min))

    examples = build_examples(
        msgs, owner_id=owner_id, conversation_id=src.stem, source_file=str(src),
        source_platform="whatsapp", redact_pii=True, min_context=1, max_chars=4000,
    )
    assert len(examples) == 1  # one owner message
    assert examples[0]["role"] == "assistant"
    assert examples[0]["sender_is_owner"] is True
    assert examples[0]["context_message_count"] == 1

    train, val, test = split_by_conversation(examples)
    all_ex = train + val + test
    for e in all_ex:
        if e in train:
            e["split"] = "train"
        elif e in val:
            e["split"] = "validation"
        else:
            e["split"] = "test"

    out = tmp_path / "out"
    exported = export_all(all_ex, out, ["jsonl", "json", "csv", "txt", "html"], owner_id=owner_id)
    assert set(exported.keys()) == {"jsonl", "json", "csv", "txt", "html"}
    for p in exported.values():
        assert p.exists()
        assert p.stat().st_size > 0

    # Manifest
    manifest = {
        "owner_id": owner_id,
        "counts": {"train": len(train), "validation": len(val), "test": len(test), "total": len(all_ex)},
        "source_files": [{"file": str(src), "sha256_before": sha256_file(src), "records": len(examples)}],
        "formats": ["jsonl", "json", "csv", "txt", "html"],
    }
    atomic_write(out / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    assert (out / "manifest.json").exists()

    # Arabic preserved in output
    jsonl_text = (out / "dataset.jsonl").read_text(encoding="utf-8")
    assert "أهلاً أحمد" in jsonl_text
    assert "أهلاً يوسيف" in jsonl_text or "أهلاً أحمد، كيف حالك؟" in jsonl_text
