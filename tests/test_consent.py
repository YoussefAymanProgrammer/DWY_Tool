"""Tests for ConsentManager — differentiating feature."""
from __future__ import annotations

from pathlib import Path

from wem_export.consent import ConsentManager


def test_consent_set_and_check(tmp_path: Path):
    cf = tmp_path / "consent.json"
    mgr = ConsentManager(cf)
    mgr.set_consent("p1", "Ahmed", True, method="written", notes="Verbal agreement")
    assert mgr.has_consented("p1") is True
    assert mgr.consent_status("p1") == "consented"
    assert mgr.consent_status("unknown") == "unknown"


def test_consent_persistence(tmp_path: Path):
    cf = tmp_path / "consent.json"
    mgr1 = ConsentManager(cf)
    mgr1.set_consent("p2", "Sarah", False, method="verbal")
    mgr1.save()

    mgr2 = ConsentManager(cf)
    assert mgr2.has_consented("p2") is False
    assert mgr2.consent_status("p2") == "not_consented"


def test_consent_all_participants(tmp_path: Path):
    cf = tmp_path / "consent.json"
    mgr = ConsentManager(cf)
    mgr.set_consent("a", "Ahmed", True)
    mgr.set_consent("s", "Sarah", False)
    mgr.set_consent("m", "Mohamed", True)
    parts = mgr.all_participants()
    assert len(parts) == 3
    assert parts[0].participant_name == "Ahmed"
