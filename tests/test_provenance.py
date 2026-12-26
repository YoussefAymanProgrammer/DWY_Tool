"""Tests for Provenance signing — differentiating feature."""
from __future__ import annotations

from pathlib import Path

from wem_export.provenance import sign_record, verify_record


def test_sign_and_verify(tmp_path: Path):
    record = {"record_id": "abc", "content": "hello", "sender_is_owner": True}
    signed = sign_record(record, "sourcesha256", secret_salt="mysecret")
    assert "provenance" in signed
    assert "provenance_signature" in signed
    assert verify_record(signed, "sourcesha256", secret_salt="mysecret") is True


def test_verify_wrong_hash_fails():
    record = {"record_id": "abc", "content": "hello"}
    signed = sign_record(record, "hash1", secret_salt="x")
    assert verify_record(signed, "hash2", secret_salt="x") is False


def test_verify_wrong_salt_fails():
    record = {"record_id": "abc", "content": "hello"}
    signed = sign_record(record, "hash1", secret_salt="salt1")
    assert verify_record(signed, "hash1", secret_salt="salt2") is False
