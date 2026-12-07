"""Regression checks for fail-closed Week 6 Gate behavior.

These exercise only the legacy CSV adapter. They do not synthesize approvals,
review signatures, or scientific evidence.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import pytest

_TESTS_DIR = Path(__file__).resolve().parent
if str(_TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(_TESTS_DIR))

import test_validation_gate as legacy_tests
from test_validation_gate import EXPECTED_VAL_NEG_VIDEOS, ValidationGateAuditor


@pytest.fixture
def gate_env(tmp_path):
    """Reuse the existing isolated legacy fixture without changing its tests."""
    return legacy_tests.gate_env.__wrapped__(tmp_path)


def _auditor(gate_env):
    return ValidationGateAuditor(
        gate_env["gt_worksheet"], gate_env["events_jsonl"],
        gate_env["neg_manifest"], gate_env["split_manifest"],
        gate_env["far_recon"], gate_env["output_dir"],
    )


def _read_rows(gate_env):
    with gate_env["neg_manifest"].open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def _write_rows(gate_env, rows):
    with gate_env["neg_manifest"].open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _verify(row):
    row.update({
        "content_decision": "VERIFIED_NEGATIVE",
        "reviewer_name": "reviewer_alpha",
        "review_timestamp": "2026-12-06T10:00:00Z",
        "attest_full_video_viewed": "TRUE",
        "decode_status": "NORMAL_EOF",
        "technical_verdict": "PASS_NORMAL_EOF",
        "sha256_match": "TRUE",
    })


@pytest.mark.parametrize("verified_target", [10, 12])
def test_incomplete_negative_cohort_is_blocked(gate_env, verified_target):
    rows = _read_rows(gate_env)
    eligible = [row for row in rows if row["video_id"] != "VN_NEG_48"]
    for row in rows:
        row["content_decision"] = "PENDING_HUMAN_REVIEW"
    for row in eligible[:verified_target]:
        _verify(row)
    _write_rows(gate_env, rows)

    report = _auditor(gate_env).audit_negative_videos()
    assert report["verified_count"] == verified_target
    assert report["status"] == "BLOCKED"


def test_probe_without_verified_eof_is_not_admissible(gate_env):
    rows = _read_rows(gate_env)
    row = rows[0]
    _verify(row)
    row["decode_status"] = "PROBED_OPENCV_OK_UNVERIFIED_EOF"
    _write_rows(gate_env, rows)

    report = _auditor(gate_env).audit_negative_videos()
    record = next(item for item in report["records"] if item["video_id"] == row["video_id"])
    assert record["admissible_far"] is False
    assert report["technical_fail_count"] >= 1


def test_legacy_reviews_never_create_admissible_exposure(gate_env):
    rows = _read_rows(gate_env)
    assert len(rows) == len(EXPECTED_VAL_NEG_VIDEOS) == 13
    for row in rows:
        _verify(row)
    _write_rows(gate_env, rows)

    auditor = _auditor(gate_env)
    report = auditor.audit_negative_videos()
    exposure = auditor.audit_exposure_and_shortfall(report)
    assert report["verified_count"] == 13
    assert report["status"] == "BLOCKED"
    assert report["verified_exposure_sec"] == 0
    assert exposure["admissible_exposure_sec"] == 0
    assert all(not item["admissible_far"] for item in report["records"])
    assert any("APPROVED_NEGATIVE_COHORT_PROTOCOL_NOT_BOUND" in error for error in report["errors"])


def test_gate_remains_blocked_without_approved_protocol_bindings(gate_env):
    result = _auditor(gate_env).run_full_validation_gate()
    assert result["validation_gate_status"] == "BLOCKED"
    assert result["phase_3_eligible"] is False
    assert "APPROVED_TRUST_ROOT_AND_REVIEW_SIGNATURE_POLICY_NOT_INTEGRATED" in result["active_blockers"]
    assert "PHYSICAL_DATASET_SPLIT_AND_CHECKPOINT_LINEAGE_NOT_VERIFIED" in result["active_blockers"]
    assert "POSITIVE_SIGNED_REVIEW_ATTESTATIONS_NOT_VERIFIED" in result["active_blockers"]
