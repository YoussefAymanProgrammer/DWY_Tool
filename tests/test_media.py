"""Tests for media_handler.py."""
from __future__ import annotations

from pathlib import Path

from wem_export.media_handler import copy_media_safely, is_media_file


def test_is_media_file(tmp_path: Path):
    assert is_media_file(tmp_path / "photo.jpg")
    assert is_media_file(tmp_path / "video.mp4")
    assert is_media_file(tmp_path / "audio.ogg")
    assert is_media_file(tmp_path / "document.pdf")
    assert not is_media_file(tmp_path / "chat.txt")
    assert not is_media_file(tmp_path / "data.json")


def test_copy_media_safely_creates_file(tmp_path: Path):
    src = tmp_path / "photo.jpg"
    src.write_bytes(b"\xff\xd8\xff\xe0fakejpeg")  # minimal fake JPEG header

    out_dir = tmp_path / "output"
    rel = copy_media_safely(src, out_dir / "media", "chat_123")

    assert rel is not None
    assert rel.startswith("media/chat_123/")
    assert rel.endswith(".jpg")
    dest = out_dir / rel
    assert dest.exists()
    assert dest.read_bytes() == src.read_bytes()


def test_copy_media_dedup_by_hash(tmp_path: Path):
    src1 = tmp_path / "a.jpg"
    src1.write_bytes(b"same content")
    src2 = tmp_path / "b.jpg"
    src2.write_bytes(b"same content")

    out_dir = tmp_path / "output"
    r1 = copy_media_safely(src1, out_dir / "media", "chat_1")
    r2 = copy_media_safely(src2, out_dir / "media", "chat_1")

    # Same content hash -> same destination filename
    assert r1 == r2
    # Only one file on disk
    media_dir = out_dir / "media" / "chat_1"
    files = list(media_dir.glob("*.jpg"))
    assert len(files) == 1


def test_copy_media_nonexistent_returns_none(tmp_path: Path):
    out_dir = tmp_path / "output"
    rel = copy_media_safely(tmp_path / "nope.jpg", out_dir / "media", "chat_1")
    assert rel is None


def test_copy_media_preserves_extension_case(tmp_path: Path):
    src = tmp_path / "IMAGE.PNG"
    src.write_bytes(b"\x89PNG\r\n\x1a\nfake")
    out_dir = tmp_path / "output"
    rel = copy_media_safely(src, out_dir / "media", "chat_1")
    assert rel.endswith(".png")
