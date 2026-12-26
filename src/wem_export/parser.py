"""Parsers for official export formats.

Supported:
- WhatsApp exported chat .txt  (Android/iOS "Export chat")
- Meta Download Your Information (DYI) messages.json (Instagram / Messenger)

All parsing is read-only and local. No network or platform interaction.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Iterator, Optional

# WhatsApp export line patterns (two common layouts):
#   [dd/mm/yyyy, hh:mm:ss] Sender: message
#   dd/mm/yyyy, hh:mm:ss - Sender: message
# Supports 2-digit or 4-digit years and optional seconds/AM-PM.
WHATSAPP_BRACKET_RE = re.compile(
    r"^\[(?P<ts>[^\]]+)\]\s*(?P<sender>[^:]+?):\s*(?P<msg>.*)$"
)
WHATSAPP_DASH_RE = re.compile(
    r"^(?P<ts>\d{1,2}/\d{1,2}/\d{2,4},\s*\d{1,2}:\d{2}(?::\d{2})?\s*(?:am|pm)?)\s*-\s*"
    r"(?P<sender>[^:]+?):\s*(?P<msg>.*)$"
)

META_TS_FORMATS = [
    "%Y-%m-%dT%H:%M:%S%z",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%d %H:%M:%S",
    "%B %d, %Y at %I:%M%p %Z",
    "%B %d, %Y at %I:%M%p",
]


@dataclass
class Message:
    """A single parsed message, normalized across platforms."""
    timestamp: Optional[datetime]
    sender: str
    text: str
    message_type: str = "text"  # text | media | system | deleted | edited | reaction
    is_owner: bool = False
    conversation_id: str = ""
    source_file: str = ""
    raw_line: Optional[str] = None
    metadata: dict = field(default_factory=dict)


WHATSAPP_TS_FORMATS = [
    "%d/%m/%Y, %H:%M:%S",
    "%d/%m/%y, %H:%M:%S",
    "%m/%d/%Y, %H:%M:%S",
    "%m/%d/%y, %H:%M:%S",
    "%d/%m/%Y, %I:%M:%S %p",
    "%d/%m/%y, %I:%M:%S %p",
    "%m/%d/%Y, %I:%M:%S %p",
    "%m/%d/%y, %I:%M:%S %p",
    "%d/%m/%Y, %H:%M",
    "%d/%m/%y, %H:%M",
    "%m/%d/%Y, %H:%M",
    "%m/%d/%y, %H:%M",
]


def _parse_timestamp(value: str) -> Optional[datetime]:
    if not value:
        return None
    value = value.strip()
    # Meta DYI formats first
    for fmt in META_TS_FORMATS:
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    # WhatsApp export formats
    for fmt in WHATSAPP_TS_FORMATS:
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    return None


def _classify(text: str) -> str:
    lower = text.lower()
    if any(k in lower for k in ("<media omitted>", "media omitted", "image omitted", "video omitted")):
        return "media"
    if "deleted this message" in lower or "you deleted this message" in lower:
        return "deleted"
    if "edited" in lower:
        return "edited"
    return "text"


def parse_whatsapp_txt(path: Path, owner_id: str) -> Iterator[Message]:
    """Parse a WhatsApp exported chat .txt file.

    Handles multiline messages: a new dated sender line starts a new message;
    otherwise lines are appended to the previous message text.
    Never modifies the source file.
    """
    path = Path(path)
    conversation_id = path.stem
    current: Optional[Message] = None

    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for raw in f:
            line = raw.rstrip("\n")
            if not line.strip():
                continue

            m = WHATSAPP_BRACKET_RE.match(line) or WHATSAPP_DASH_RE.match(line)
            if m:
                # Flush previous message before starting a new one
                if current is not None:
                    yield current

                ts = m.group("ts")
                sender = (m.group("sender") or "").strip()
                text = (m.group("msg") or "").strip()

                current = Message(
                    timestamp=_parse_timestamp(ts) if ts else None,
                    sender=sender,
                    text=text,
                    message_type=_classify(text),
                    is_owner=(sender == owner_id),
                    conversation_id=conversation_id,
                    source_file=str(path),
                    raw_line=line,
                )
                continue

            # Continuation of previous multiline message
            if current is not None:
                current.text += "\n" + line
                current.raw_line = (current.raw_line or "") + "\n" + line
                # Re-classify in case the continuation contains media/system indicators
                current.message_type = _classify(current.text)
            else:
                # Leading system line before the first dated message
                yield Message(
                    timestamp=None,
                    sender="system",
                    text=line.strip(),
                    message_type="system",
                    is_owner=False,
                    conversation_id=conversation_id,
                    source_file=str(path),
                    raw_line=line,
                )

    if current is not None:
        yield current


def parse_meta_dyi_json(path: Path, owner_id: str) -> Iterator[Message]:
    """Parse Meta Download Your Information messages.json.

    Tolerant to missing fields. Expected top-level is either a list or
    an object with a "messages" list (Instagram / Messenger DYI).
    """
    path = Path(path)
    conversation_id = path.stem

    with open(path, "r", encoding="utf-8", errors="replace") as f:
        data = json.load(f)

    items = data.get("messages", data) if isinstance(data, dict) else data
    if not isinstance(items, list):
        items = [items]

    for item in items:
        if not isinstance(item, dict):
            continue
        sender = str(item.get("sender_name") or item.get("from") or "unknown")
        text = str(item.get("content") or item.get("text") or "")
        ts_raw = item.get("timestamp_ms") or item.get("timestamp") or item.get("date")
        timestamp: Optional[datetime] = None
        if isinstance(ts_raw, (int, float)):
            try:
                timestamp = datetime.fromtimestamp(ts_raw / 1000.0 if ts_raw > 1e12 else ts_raw)
            except (ValueError, OSError):
                timestamp = None
        elif isinstance(ts_raw, str):
            timestamp = _parse_timestamp(ts_raw)

        msg_type = "text"
        if str(item.get("type", "")).lower() in ("share", "media", "photo", "video"):
            msg_type = "media"
        if item.get("is_unsent") or "deleted" in text.lower():
            msg_type = "deleted"

        yield Message(
            timestamp=timestamp,
            sender=sender,
            text=text,
            message_type=msg_type,
            is_owner=(sender == owner_id),
            conversation_id=conversation_id,
            source_file=str(path),
            metadata={"platform": "meta_dyi", "raw_keys": list(item.keys())},
        )
