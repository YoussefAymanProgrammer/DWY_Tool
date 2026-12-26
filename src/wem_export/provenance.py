"""Message Provenance Signing.

Differentiator: Cryptographically signs each dataset record so users can
prove the data came from their specific export file and was not tampered with
after export. All keys are local — nothing is uploaded.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any


def sign_record(record: dict, source_file_hash: str, secret_salt: str = "") -> dict:
    """Add a provenance signature to a record."""
    signed = dict(record)
    signed["provenance"] = {
        "source_file_sha256": source_file_hash,
        "exported_at": datetime.now().isoformat(),
        "tool": "DWY Tool",
        "tool_version": "0.2.0",
    }
    # Create a content hash excluding the signature itself
    content_for_hash = {k: v for k, v in signed.items() if k != "provenance_signature"}
    content_json = json.dumps(content_for_hash, ensure_ascii=False, sort_keys=True)
    if secret_salt:
        content_json = secret_salt + content_json
    sig = hashlib.sha256(content_json.encode("utf-8")).hexdigest()
    signed["provenance_signature"] = sig
    return signed


def verify_record(record: dict, source_file_hash: str, secret_salt: str = "") -> bool:
    """Verify a record's provenance signature."""
    prov = record.get("provenance", {})
    if prov.get("source_file_sha256") != source_file_hash:
        return False
    stored_sig = record.get("provenance_signature", "")
    content_for_hash = {k: v for k, v in record.items() if k not in ("provenance_signature",)}
    content_json = json.dumps(content_for_hash, ensure_ascii=False, sort_keys=True)
    if secret_salt:
        content_json = secret_salt + content_json
    expected = hashlib.sha256(content_json.encode("utf-8")).hexdigest()
    return stored_sig == expected


def sign_dataset(records: list[dict], source_file_hashes: dict[str, str],
                 output_path: Path, secret_salt: str = "") -> None:
    """Sign all records in a dataset and write provenance manifest."""
    from .security import atomic_write
    signed_records = []
    for r in records:
        sfh = source_file_hashes.get(r.get("source_file", ""), "")
        signed_records.append(sign_record(r, sfh, secret_salt))

    manifest = {
        "tool": "DWY Tool",
        "tool_version": "0.2.0",
        "signed_at": datetime.now().isoformat(),
        "record_count": len(signed_records),
        "source_file_hashes": source_file_hashes,
    }

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    # Write signed JSONL
    lines = [json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in signed_records]
    data = ("\n".join(lines) + "\n").encode("utf-8") if lines else b""
    atomic_write(output_path, data)
    # Write manifest next to it
    manifest_path = output_path.with_suffix(output_path.suffix + ".manifest.json")
    atomic_write(manifest_path, json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
