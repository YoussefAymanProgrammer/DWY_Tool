"""Dataset assembly: attribution, leakage prevention, train/val/test split.

Key guarantees:
- Only the account owner's authentic messages become assistant targets.
- Participants are never merged into one identity (group integrity).
- Future messages never leak into context for earlier targets.
- Same conversation never appears in more than one split.
"""

from __future__ import annotations

import hashlib
import json
import os
import random
from datetime import datetime
from pathlib import Path
from typing import Iterable, Iterator, List, Optional, Tuple

from .parser import Message
from .redaction import detect_pii, redact_text
from .schema import ConversationRecord, MessageRole
from .quality import score_message
from .dialect import analyze_dialect


def _record_id(conversation_id: str, timestamp: str, sender: str, content: str) -> str:
    base = f"{conversation_id}|{timestamp}|{sender}|{content[:200]}"
    return hashlib.sha256(base.encode("utf-8")).hexdigest()[:32]


def _iso(ts) -> Optional[str]:
    if ts is None:
        return None
    if isinstance(ts, datetime):
        return ts.isoformat()
    return str(ts)


def build_examples(
    messages: Iterable[Message],
    owner_id: str,
    conversation_id: str,
    source_file: str,
    source_platform: str,
    redact_pii: bool = True,
    min_context: int = 1,
    max_chars: int = 4000,
    consent_manager: Optional[Any] = None,
) -> List[dict]:
    """Turn a chronologically sorted message list into training examples.

    For each message by the owner, create an example where:
    - role = assistant, content = owner's message
    - context = all previous non-system messages in this conversation (only info available before target)
    - sender attribution is preserved exactly (owner vs. participant names)

    New differentiating fields:
    - quality_score / quality_level / quality_reasons
    - dialect / language_tag
    - participant_consent_status
    """
    examples: List[dict] = []
    prev_context: List[dict] = []

    for msg in messages:
        text = msg.text
        is_media = msg.message_type in ("media", "deleted")
        is_system = msg.message_type == "system"

        pii_found = bool(detect_pii(text))
        if redact_pii:
            text = redact_text(text)

        # Quality scoring
        quality = score_message(
            text=text,
            message_type=msg.message_type,
            is_system=is_system,
            context_count=len(prev_context),
            max_chars=max_chars,
        )

        # Dialect analysis
        dialect = analyze_dialect(text)

        # Consent status for this sender
        consent_status = "n/a"
        if consent_manager is not None and not msg.is_owner:
            consent_status = consent_manager.consent_status(msg.sender)

        entry = {
            "timestamp": _iso(msg.timestamp),
            "sender": msg.sender,
            "sender_is_owner": msg.is_owner,
            "content": text,
            "message_type": msg.message_type,
            "is_media_placeholder": is_media,
            "is_system_notification": is_system,
            "is_pii_redacted": pii_found and redact_pii,
            "is_low_quality": quality.level == "low",
            "low_quality_reason": quality.reasons[0] if quality.reasons else None,
            "quality_score": quality.score,
            "quality_level": quality.level,
            "quality_reasons": quality.reasons,
            "dialect": {
                "is_arabic_script": dialect.is_arabic_script,
                "is_arabet": dialect.is_arabet,
                "is_egyptian_dialect": dialect.is_egyptian_dialect,
                "has_diacritics": dialect.has_diacritics,
                "language_tag": dialect.language_tag,
            },
            "participant_consent_status": consent_status,
        }

        # Only the owner's authentic messages are assistant training targets.
        if msg.is_owner and not is_system and text.strip():
            context_snapshot = list(prev_context)  # copy: no future leakage
            example = {
                "record_id": _record_id(conversation_id, _iso(msg.timestamp) or "", msg.sender, text),
                "conversation_id": conversation_id,
                "source_file": source_file,
                "source_platform": source_platform,
                "role": MessageRole.ASSISTANT.value,
                "sender_id": msg.sender,
                "sender_is_owner": True,
                "content": text,
                "message_type": msg.message_type,
                "timestamp": _iso(msg.timestamp),
                "context": context_snapshot,
                "context_message_count": len(context_snapshot),
                "is_pii_redacted": entry["is_pii_redacted"],
                "is_low_quality": entry["is_low_quality"],
                "low_quality_reason": entry["low_quality_reason"],
                "quality_score": entry["quality_score"],
                "quality_level": entry["quality_level"],
                "quality_reasons": entry["quality_reasons"],
                "dialect": entry["dialect"],
                "is_media_placeholder": is_media,
                "is_system_notification": is_system,
            }
            examples.append(example)

        # Add this message to context for future targets (if meaningful)
        if not is_system and text.strip():
            prev_context.append({
                "timestamp": _iso(msg.timestamp),
                "sender": msg.sender,
                "sender_is_owner": msg.is_owner,
                "content": text[:max_chars],
                "message_type": msg.message_type,
            })

    return examples


def split_by_conversation(
    all_examples: List[dict],
    train_ratio: float = 0.8,
    val_ratio: float = 0.1,
    test_ratio: float = 0.1,
    seed: int = 42,
) -> Tuple[List[dict], List[dict], List[dict]]:
    """Split examples so a conversation appears in only one split.

    Prevents conversation-level leakage between train/validation/test.
    """
    total = train_ratio + val_ratio + test_ratio
    if abs(total - 1.0) > 1e-9:
        raise ValueError(f"Split ratios must sum to 1.0, got {total}")

    # Group by conversation_id
    by_conv: dict[str, List[dict]] = {}
    for ex in all_examples:
        by_conv.setdefault(ex["conversation_id"], []).append(ex)

    conv_ids = sorted(by_conv.keys())
    rng = random.Random(seed)
    rng.shuffle(conv_ids)

    n = len(conv_ids)
    n_train = int(round(n * train_ratio))
    n_val = int(round(n * val_ratio))
    n_test = n - n_train - n_val

    train_convs = set(conv_ids[:n_train])
    val_convs = set(conv_ids[n_train : n_train + n_val])
    test_convs = set(conv_ids[n_train + n_val :])

    train, val, test = [], [], []
    for ex in all_examples:
        cid = ex["conversation_id"]
        if cid in train_convs:
            ex["split"] = "train"
            train.append(ex)
        elif cid in val_convs:
            ex["split"] = "validation"
            val.append(ex)
        else:
            ex["split"] = "test"
            test.append(ex)

    return train, val, test


def write_jsonl(records: List[dict], path: Path) -> None:
    """Write records as JSONL using atomic write."""
    from .security import atomic_write

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in records]
    data = ("\n".join(lines) + ("\n" if lines else "")).encode("utf-8")
    atomic_write(path, data)


def load_jsonl(path: Path) -> Iterator[dict]:
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)
