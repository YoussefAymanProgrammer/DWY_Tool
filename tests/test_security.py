"""Additional security tests: atomic writes, zip bomb protection."""
from __future__ import annotations

import zipfile
from pathlib import Path

import pytest

from wem_export.security import atomic_write, safe_extract_zip, SecurityError


def test_atomic_write_creates_file(tmp_path: Path):
    p = tmp_path / "out" / "file.txt"
    atomic_write(p, b"hello atomic")
    assert p.exists()
    assert p.read_bytes() == b"hello atomic"


def test_atomic_write_overwrites_safely(tmp_path: Path):
    p = tmp_path / "file.txt"
    p.write_text("old")
    atomic_write(p, b"new content")
    assert p.read_bytes() == b"new content"


def test_atomic_write_creates_parent_dirs(tmp_path: Path):
    p = tmp_path / "a" / "b" / "deep.txt"
    atomic_write(p, b"deep")
    assert p.exists()


def test_safe_extract_zip_blocks_traversal(tmp_path: Path):
    dest = tmp_path / "dest"
    dest.mkdir()
    zip_path = tmp_path / "evil.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.writestr("../../../etc/passwd", "evil")
    with pytest.raises(SecurityError):
        safe_extract_zip(zip_path, dest)


def test_safe_extract_zip_blocks_absolute_path(tmp_path: Path):
    dest = tmp_path / "dest"
    dest.mkdir()
    zip_path = tmp_path / "abs.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.writestr("/etc/passwd", "evil")
    with pytest.raises(SecurityError):
        safe_extract_zip(zip_path, dest)


def test_safe_extract_zip_blocks_symlink(tmp_path: Path):
    dest = tmp_path / "dest"
    dest.mkdir()
    zip_path = tmp_path / "symlink.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        info = zipfile.ZipInfo("link.txt")
        info.external_attr = (0o120000 << 16) | 0o644  # symlink mode
        zf.writestr(info, "target")
    with pytest.raises(SecurityError):
        safe_extract_zip(zip_path, dest)


def test_safe_extract_zip_blocks_oversized_single_file(tmp_path: Path):
    """A single entry larger than MAX_SINGLE_FILE (500 MB) is rejected."""
    dest = tmp_path / "dest"
    dest.mkdir()
    zip_path = tmp_path / "oversized.zip"
    # 600 MB of data exceeds MAX_SINGLE_FILE (500 MB)
    big_data = b"A" * (600 * 1024 * 1024)
    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.writestr("big.txt", big_data)
    with pytest.raises(SecurityError):
        safe_extract_zip(zip_path, dest)


def test_safe_extract_zip_valid_zip(tmp_path: Path):
    dest = tmp_path / "dest"
    dest.mkdir()
    zip_path = tmp_path / "valid.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.writestr("safe.txt", "hello")
    extracted = safe_extract_zip(zip_path, dest)
    assert len(extracted) == 1
    assert (dest / "safe.txt").read_text() == "hello"
