"""Message approval workflow.

Differentiator: Most tools export everything blindly. DWY Tool lets the user
review every parsed message and approve/reject it before creating the dataset.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class MessageApproval:
    record_id: str
    approved: bool = True
    reason: Optional[str] = None
    edited_content: Optional[str] = None  # if user edited the message
    reviewer_notes: str = ""


class ApprovalStore:
    def __init__(self):
        self.approvals: dict[str, MessageApproval] = {}

    def set(self, record_id: str, approved: bool, reason: Optional[str] = None,
            edited_content: Optional[str] = None, notes: str = "") -> None:
        self.approvals[record_id] = MessageApproval(
            record_id=record_id,
            approved=approved,
            reason=reason,
            edited_content=edited_content,
            reviewer_notes=notes,
        )

    def is_approved(self, record_id: str) -> bool:
        a = self.approvals.get(record_id)
        return a.approved if a else True  # default: approve

    def get_content(self, record_id: str, default: str) -> str:
        a = self.approvals.get(record_id)
        if a and a.edited_content is not None:
            return a.edited_content
        return default

    def get_all(self) -> dict[str, MessageApproval]:
        return self.approvals
