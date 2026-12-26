"""Consent management for third-party conversation participants.

Differentiator: Most export tools ignore third-party consent entirely.
DWY Tool tracks which participants have consented to their messages being
used for model training, and can filter or flag accordingly.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class ParticipantConsent:
    participant_id: str
    participant_name: str
    consented: bool = False
    consent_date: Optional[str] = None
    consent_method: Optional[str] = None  # "verbal", "written", "documented", "assumed_no"
    notes: str = ""


class ConsentManager:
    def __init__(self, consent_file: Path):
        self.consent_file = Path(consent_file)
        self.participants: dict[str, ParticipantConsent] = {}
        self._load()

    def _load(self) -> None:
        if self.consent_file.exists():
            try:
                data = json.loads(self.consent_file.read_text(encoding="utf-8"))
                for pid, d in data.items():
                    self.participants[pid] = ParticipantConsent(**d)
            except Exception:
                self.participants = {}

    def save(self) -> None:
        self.consent_file.parent.mkdir(parents=True, exist_ok=True)
        data = {
            pid: {
                "participant_id": p.participant_id,
                "participant_name": p.participant_name,
                "consented": p.consented,
                "consent_date": p.consent_date,
                "consent_method": p.consent_method,
                "notes": p.notes,
            }
            for pid, p in self.participants.items()
        }
        self.consent_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def set_consent(self, participant_id: str, participant_name: str, consented: bool,
                    method: Optional[str] = None, notes: str = "") -> None:
        from datetime import datetime
        self.participants[participant_id] = ParticipantConsent(
            participant_id=participant_id,
            participant_name=participant_name,
            consented=consented,
            consent_date=datetime.now().isoformat() if consented else None,
            consent_method=method,
            notes=notes,
        )
        self.save()

    def has_consented(self, participant_id: str) -> bool:
        p = self.participants.get(participant_id)
        return p.consented if p else False

    def consent_status(self, participant_id: str) -> str:
        p = self.participants.get(participant_id)
        if not p:
            return "unknown"
        return "consented" if p.consented else "not_consented"

    def all_participants(self) -> list[ParticipantConsent]:
        return sorted(self.participants.values(), key=lambda p: p.participant_name or "")
