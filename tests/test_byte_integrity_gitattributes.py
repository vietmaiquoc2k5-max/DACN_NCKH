"""Regression tests for byte-level LF integrity and .gitattributes pinning."""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PINNED_LF_ARTIFACTS = {
    "configs/runtime/week7_baseline_provisional.json": (
        "96bf7adf55e924f0b589a9a438d48c84f09b5e58de19cedc46ed5459f9d680c2"
    ),
    "reports/audits/week6/WEEK6_M0_ERROR_CATALOG_REBUILD.md": (
        "534b9a5796b972f751d11bdd7000fa830388fe0a2c373ff478a5fb54b4e3bf5c"
    ),
}


def test_gitattributes_pins_lf_for_byte_hashed_artifacts():
    attrs = (ROOT / ".gitattributes").read_text(encoding="utf-8")
    for rel in PINNED_LF_ARTIFACTS:
        assert f"{rel} text eol=lf" in attrs, f"Missing LF rule in .gitattributes for {rel}"


def test_pinned_lf_artifacts_match_exact_sha256_without_crlf():
    for rel, expected_sha in PINNED_LF_ARTIFACTS.items():
        path = ROOT / rel
        assert path.is_file(), f"Missing pinned artifact: {rel}"
        raw = path.read_bytes()
        assert b"\r\n" not in raw, f"CRLF line endings detected in LF-pinned artifact: {rel}"
        actual_sha = hashlib.sha256(raw).hexdigest()
        assert actual_sha == expected_sha, f"Checksum mismatch for {rel}: {actual_sha} != {expected_sha}"


def test_crlf_conversion_is_detected_as_checksum_mismatch():
    rel = "configs/runtime/week7_baseline_provisional.json"
    raw = (ROOT / rel).read_bytes()
    crlf_bytes = raw.replace(b"\n", b"\r\n")
    assert crlf_bytes != raw
    assert hashlib.sha256(crlf_bytes).hexdigest() != PINNED_LF_ARTIFACTS[rel]
