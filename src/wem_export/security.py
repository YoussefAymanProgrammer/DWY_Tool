"""Security hardening for local file handling.

- Path-traversal containment
- ZIP Slip / symlink / decompression-bomb protection
- Atomic writes (temp file + os.replace)
- SHA-256 source integrity verification
"""

from __future__ import annotations

import hashlib
import os
import shutil
import tempfile
import zipfile
from pathlib import Path
from typing import Union

MAX_EXTRACT_FILES = 10_000
MAX_EXTRACT_SIZE = 5 * 1024 * 1024 * 1024  # 5 GB
MAX_SINGLE_FILE = 500 * 1024 * 1024  # 500 MB


class SecurityError(Exception):
    """Raised when a security boundary is violated."""


def sha256_file(path: Union[str, Path]) -> str:
    """Return SHA-256 hex digest of a file (streaming, memory-safe)."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve_and_contain(base_dir: Union[str, Path], target: Union[str, Path]) -> Path:
    """Resolve a path and guarantee it stays inside base_dir.

    Raises SecurityError on path traversal.
    """
    base = Path(base_dir).resolve()
    candidate = (base / target).resolve()
    # candidate must equal base or be strictly inside it
    if candidate != base and base not in candidate.parents:
        raise SecurityError(f"Path traversal blocked: {target} -> {candidate}")
    return candidate


def atomic_write(path: Union[str, Path], data: bytes) -> None:
    """Write bytes atomically: temp file in same dir, fsync, then os.replace.

    Guarantees no partially written output if the process crashes.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass
        raise


def safe_extract_zip(zip_path: Union[str, Path], dest: Union[str, Path]) -> list[Path]:
    """Extract a zip safely into dest.

    Protections:
    - Rejects absolute paths and `..` components (ZIP Slip / traversal)
    - Rejects symlink entries
    - Caps entry count and total uncompressed size (decompression bombs)
    - Caps single file size
    Returns list of extracted file paths.
    """
    dest = Path(dest).resolve()
    extracted: list[Path] = []
    total_size = 0

    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.infolist():
            if len(extracted) >= MAX_EXTRACT_FILES:
                raise SecurityError("Archive contains too many entries")

            if member.is_dir():
                continue

            member_path = Path(member.filename)

            # Reject absolute paths and traversal components
            if member_path.is_absolute() or ".." in member_path.parts:
                raise SecurityError(f"Unsafe archive entry (traversal): {member.filename}")

            # Reject symlinks (Unix mode bit 0o120000)
            if (member.external_attr >> 16) & 0o170000 == 0o120000:
                raise SecurityError(f"Symlink archive entry rejected: {member.filename}")

            # Decompression-bomb / size checks on uncompressed size
            total_size += member.file_size
            if total_size > MAX_EXTRACT_SIZE:
                raise SecurityError("Archive uncompressed size exceeds limit (possible bomb)")
            if member.file_size > MAX_SINGLE_FILE:
                raise SecurityError(f"Single entry too large: {member.filename}")

            target = resolve_and_contain(dest, member_path)
            target.parent.mkdir(parents=True, exist_ok=True)

            with zf.open(member) as src, open(target, "wb") as out:
                shutil.copyfileobj(src, out, length=1024 * 1024)

            extracted.append(target)

    return extracted
