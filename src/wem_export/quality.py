"""Message Quality Scoring.

Differentiator: Scores every message on informativeness so users can filter
low-quality records before training, instead of exporting everything.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class QualityScore:
    score: float  # 0.0 to 1.0
    reasons: list[str]
    level: str  # "high", "medium", "low"


def score_message(text: str, message_type: str, is_system: bool,
                  context_count: int, max_chars: int = 4000) -> QualityScore:
    """Score a message's quality for training use."""
    reasons: list[str] = []
    score = 1.0

    if not text or not text.strip():
        score = 0.0
        reasons.append("empty_content")
        return QualityScore(0.0, reasons, "low")

    if is_system:
        score *= 0.3
        reasons.append("system_notification")

    if message_type == "media":
        score *= 0.4
        reasons.append("media_placeholder")

    length = len(text)
    if length < 3:
        score *= 0.2
        reasons.append("too_short")
    elif length > max_chars:
        score *= 0.6
        reasons.append("too_long")

    # Repetitive characters (e.g., "hhhhhh" or "?????")
    if len(set(text)) <= 2 and length > 3:
        score *= 0.3
        reasons.append("repetitive")

    # Very low context (first message in conversation, hard to train)
    if context_count == 0:
        score *= 0.7
        reasons.append("no_context")

    if score >= 0.7:
        level = "high"
    elif score >= 0.4:
        level = "medium"
    else:
        level = "low"

    return QualityScore(round(score, 2), reasons, level)
