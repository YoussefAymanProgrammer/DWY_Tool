"""Media file handling for exports.

Copies referenced media (images, video, audio, documents) from the source
archive into the output dataset folder and records a safe relative path.
Never embeds binary data inside JSONL/JSON.
"""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path
from typing import Optional

MEDIA_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp",
    ".mp4", ".mov", ".avi", ".mkv", ".webm",
    ".mp3", ".wav", ".ogg", ".m4a", ".aac",
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
    ".zip", ".rar", ".7z",
    ".vcf", ".ics",
}


def is_media_file(path: Path) -> bool:
    return path.suffix.lower() in MEDIA_EXTENSIONS


def copy_media_safely(
    source_path: Path,
    output_media_dir: Path,
    conversation_id: str,
) -> Optional[str]:
    """Copy a media file into output_media_dir/conversation_id/<hash><ext>.

    Returns the relative path (e.g. 'media/chat_123/a1b2c3d4.jpg') or None.
    Never overwrites; uses content hash to dedupe.
    """
    source_path = Path(source_path)
    if not source_path.exists():
        return None

    output_media_dir = Path(output_media_dir)
    dest_dir = output_media_dir / conversation_id
    dest_dir.mkdir(parents=True, exist_ok=True)

    # Content hash for dedup + collision avoidance
    h = hashlib.sha256()
    with open(source_path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    digest = h.hexdigest()[:12]
    dest = dest_dir / f"{digest}{source_path.suffix.lower()}"

    if not dest.exists():
        shutil.copy2(source_path, dest)

    # Return POSIX-style relative path
    try:
        rel = dest.relative_to(output_media_dir)
    except ValueError:
        rel = dest
    return f"media/{rel.as_posix()}"
