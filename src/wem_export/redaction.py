"""PII detection and redaction for phone numbers and email addresses.

Used to protect conversation participants before writing logs or dataset
metadata. Message content itself is handled per config (redact_pii).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# International phone with 7+ digits, allowing spaces, dots, dashes, parens
PHONE_RE = re.compile(r"\+?\d[\d\s().-]{6,}\d")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")


@dataclass(frozen=True)
class PIIFinding:
    kind: str  # "phone" or "email"
    value: str
    start: int
    end: int


def detect_pii(text: str) -> list[PIIFinding]:
    """Find phone numbers and email addresses in text."""
    findings: list[PIIFinding] = []
    for m in PHONE_RE.finditer(text):
        findings.append(PIIFinding("phone", m.group(0), m.start(), m.end()))
    for m in EMAIL_RE.finditer(text):
        findings.append(PIIFinding("email", m.group(0), m.start(), m.end()))
    return findings


def redact_text(text: str) -> str:
    """Return text with phones/emails replaced by placeholders."""
    text = PHONE_RE.sub("[REDACTED_PHONE]", text)
    text = EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    return text
