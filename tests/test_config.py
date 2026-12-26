"""Tests for config_manager.py."""
from __future__ import annotations

from pathlib import Path

import yaml

from wem_export.config_manager import load_config, save_config, get_owner_identifier, DEFAULT_CONFIG


def test_load_config_defaults_when_missing(tmp_path: Path):
    cfg = load_config(tmp_path / "nonexistent.yaml")
    assert cfg == DEFAULT_CONFIG


def test_load_config_from_file(tmp_path: Path):
    p = tmp_path / "config.yaml"
    p.write_text("owner_id: \"+1234567890\"\ninput_dir: \"./my_exports\"\n", encoding="utf-8")
    cfg = load_config(p)
    assert cfg["owner_id"] == "+1234567890"
    assert cfg["input_dir"] == "./my_exports"
    # Missing keys fall back to defaults
    assert cfg["redact_pii"] is True


def test_save_config_roundtrip(tmp_path: Path):
    p = tmp_path / "config.yaml"
    cfg = dict(DEFAULT_CONFIG)
    cfg["owner_id"] = "+201000000000"
    cfg["owner_name"] = "Youssef"
    save_config(p, cfg)
    loaded = load_config(p)
    assert loaded["owner_id"] == "+201000000000"
    assert loaded["owner_name"] == "Youssef"


def test_get_owner_identifier_priority():
    # owner_id takes precedence
    cfg = {"owner_id": "+1234567890", "owner_name": "Youssef"}
    assert get_owner_identifier(cfg) == "+1234567890"
    # fallback to owner_name
    cfg = {"owner_id": "", "owner_name": "Youssef"}
    assert get_owner_identifier(cfg) == "Youssef"
    # empty if neither set
    cfg = {"owner_id": "", "owner_name": ""}
    assert get_owner_identifier(cfg) == ""
