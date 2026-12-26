"""Configuration loader / saver with validation.

Owner ID and paths live only in config.yaml (gitignored).
Never hardcode credentials or personal identifiers in source code.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, Optional

import yaml


DEFAULT_CONFIG: Dict[str, Any] = {
    "owner_id": "",
    "owner_name": "",
    "input_dir": "./exports",
    "output_dir": "./dataset",
    "temp_dir": "./.temp",
    "log_file": "./logs/processing.log",
    "redact_pii": True,
    "redact_phones": True,
    "redact_emails": True,
    "strict_pii": False,
    "train_ratio": 0.8,
    "val_ratio": 0.1,
    "test_ratio": 0.1,
    "split_by_conversation": True,
    "min_context_messages": 1,
    "max_message_chars": 4000,
    "max_archive_files": 10000,
    "max_archive_size_bytes": 5368709120,
    "max_single_file_bytes": 524288000,
    "log_level": "INFO",
    "log_raw_conversations": False,
    "export_formats": ["jsonl", "json", "csv", "txt", "html"],
    "include_media": True,
    "media_copy_to_output": True,
    "language": "auto",
    "rtl_aware": True,
}


def load_config(path: str | Path) -> Dict[str, Any]:
    path = Path(path)
    if not path.exists():
        return dict(DEFAULT_CONFIG)
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    # Merge with defaults so missing keys are safe
    merged = dict(DEFAULT_CONFIG)
    merged.update(data)
    return merged


def save_config(path: str | Path, config: Dict[str, Any]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Safety: strip anything that looks like a secret before saving? No—owner_id is not a secret,
    # but we warn the user not to commit config.yaml.
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(config, f, allow_unicode=True, sort_keys=False)


def get_owner_identifier(config: Dict[str, Any]) -> str:
    """Return the identifier used to mark the account owner's messages."""
    owner_id = config.get("owner_id", "").strip()
    owner_name = config.get("owner_name", "").strip()
    if owner_id:
        return owner_id
    if owner_name:
        return owner_name
    return ""
