"""Dataset schema validation.

Every record written to the JSONL dataset must conform to this Pydantic model.
Roles: "user" = conversation participant, "assistant" = account owner only.
"""

from __future__ import annotations

import json
from datetime import datetime
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field, field_validator


class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class ConversationRecord(BaseModel):
    # Identity & provenance (no raw message content in metadata)
    record_id: str = Field(..., description="Unique record id (sha256 of key fields)")
    conversation_id: str = Field(..., min_length=1)
    source_file: str = Field(..., min_length=1)
    source_platform: str = Field(..., pattern="^(whatsapp|instagram|messenger|meta_dyi)$")

    # Turn structure
    role: MessageRole
    sender_id: str = Field(..., min_length=1)
    sender_is_owner: bool
    content: str = Field(..., min_length=1)
    message_type: str = Field(default="text")
    timestamp: Optional[str] = Field(default=None)  # ISO-8601

    # Context (only messages available before this target)
    context: list[dict] = Field(default_factory=list)
    context_message_count: int = Field(default=0, ge=0)

    # Quality flags
    is_pii_redacted: bool = False
    is_low_quality: bool = False
    low_quality_reason: Optional[str] = None
    is_media_placeholder: bool = False
    is_system_notification: bool = False

    # Split
    split: str = Field(..., pattern="^(train|validation|test)$")

    @field_validator("content")
    @classmethod
    def _non_empty_content(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("content must not be empty")
        return v

    model_config = {
        "validate_assignment": True,
        "json_serializers": {
            datetime: lambda v: v.isoformat() if v else None,
        },
    }

    def to_jsonl(self) -> str:
        return json.dumps(self.model_dump(), ensure_ascii=False, separators=(",", ":"))
