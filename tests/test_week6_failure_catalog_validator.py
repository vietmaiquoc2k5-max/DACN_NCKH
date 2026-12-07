"""Regression tests for the fail-closed Week 6 Failure Catalog validator."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

from scripts.week6.validate_failure_catalog import validate_failure_catalog_manifest

M0_SHA = "f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6"
VID_SHA = "25fda9ea2b1ca96ca51b74fa34b6b75e67ffb06daa0fc0cb4f7eeb1f840e6b94"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _make_fixture(tmp_path: Path, row_overrides: dict[str, str] | None = None):
    img = tmp_path / "evidence.jpg"
    img_bytes = b"\xff\xd8\xff\xe0dummy_jpeg_bytes"
    img.write_bytes(img_bytes)
    img_sha = _sha(img_bytes)

    neg_manifest = tmp_path / "negative_videos_manifest.json"
    neg_manifest.write_text(
        json.dumps({"videos": [{"video_id": "VN_NEG_03", "sha256": VID_SHA, "duration_seconds": 120.0}]}),
        encoding="utf-8",
    )

    row = {
        "case_id": "ERR_001",
        "video_id": "VN_NEG_03",
        "split_at_archive": "val",
        "source_video_path": "datasets/negative_videos/VN_NEG_03.mp4",
        "source_video_sha256": VID_SHA,
        "pts_seconds": "13.800000",
        "evidence_frame_path": "evidence.jpg",
        "evidence_frame_sha256": img_sha,
        "prediction": "SMOKE (peak_conf: 0.4187, count: 1)",
        "checkpoint_sha256": M0_SHA,
        "reviewer_status": "PENDING_REVIEW",
        "reviewer_1_id": "",
        "reviewer_1_decision": "",
        "reviewer_1_cause": "",
        "reviewer_1_timestamp_utc": "",
        "reviewer_1_full_video_context_viewed": "",
        "reviewer_2_id": "",
        "reviewer_2_decision": "",
        "reviewer_2_cause": "",
        "reviewer_2_timestamp_utc": "",
        "reviewer_2_full_video_context_viewed": "",
        "adjudicator_id": "",
        "adjudicated_decision": "",
        "adjudicated_timestamp_utc": "",
    }
    if row_overrides:
        row.update(row_overrides)

    manifest = tmp_path / "human_review_manifest.csv"
    with manifest.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(row))
        writer.writeheader()
        writer.writerow(row)
    return manifest, neg_manifest


def test_pending_candidate_has_valid_integrity_but_blocked_acceptance(tmp_path):
    manifest, neg_manifest = _make_fixture(tmp_path)
    report = validate_failure_catalog_manifest(
        manifest, tmp_path, expected_checkpoint_sha256=M0_SHA, negative_manifest_json=neg_manifest, min_verified_target=50
    )
    assert report["status"] == "VALID_INTEGRITY"
    assert report["acceptance_status"] == "BLOCKED"
    assert report["counts"]["human_verified"] == 0
    assert report["counts"]["pending_human_review"] == 1
    assert report["counts"]["shortfall_to_target"] == 50


def test_self_promotion_with_ai_reviewer_is_rejected(tmp_path):
    manifest, neg_manifest = _make_fixture(tmp_path, {
        "reviewer_status": "VERIFIED",
        "reviewer_1_id": "anti_agent",
        "reviewer_1_decision": "FP",
        "reviewer_1_cause": "LIGHTING",
        "reviewer_1_timestamp_utc": "2026-12-08T00:00:00Z",
        "reviewer_1_full_video_context_viewed": "TRUE",
        "reviewer_2_id": "human_reviewer_b",
        "reviewer_2_decision": "FP",
        "reviewer_2_cause": "LIGHTING",
        "reviewer_2_timestamp_utc": "2026-12-08T00:10:00Z",
        "reviewer_2_full_video_context_viewed": "TRUE",
    })
    report = validate_failure_catalog_manifest(
        manifest, tmp_path, expected_checkpoint_sha256=M0_SHA, negative_manifest_json=neg_manifest, min_verified_target=1
    )
    assert report["status"] == "INTEGRITY_VIOLATION"
    assert report["acceptance_status"] == "BLOCKED"
    assert report["counts"]["human_verified"] == 0
    assert any(v["code"] == "SELF_PROMOTION_OR_INCOMPLETE_REVIEW" for v in report["violations"])


def test_single_or_duplicate_reviewer_cannot_verify(tmp_path):
    manifest, neg_manifest = _make_fixture(tmp_path, {
        "reviewer_status": "VERIFIED",
        "reviewer_1_id": "viet_mq",
        "reviewer_1_decision": "FP",
        "reviewer_1_cause": "REFLECTION",
        "reviewer_1_timestamp_utc": "2026-12-08T00:00:00+07:00",
        "reviewer_1_full_video_context_viewed": "TRUE",
        "reviewer_2_id": "viet_mq",
        "reviewer_2_decision": "FP",
        "reviewer_2_cause": "REFLECTION",
        "reviewer_2_timestamp_utc": "2026-12-08T00:05:00+07:00",
        "reviewer_2_full_video_context_viewed": "TRUE",
    })
    report = validate_failure_catalog_manifest(
        manifest, tmp_path, expected_checkpoint_sha256=M0_SHA, negative_manifest_json=neg_manifest, min_verified_target=1
    )
    assert report["status"] == "INTEGRITY_VIOLATION"
    assert report["counts"]["human_verified"] == 0


def test_tampered_evidence_sha_and_wrong_checkpoint_fail_closed(tmp_path):
    manifest, neg_manifest = _make_fixture(tmp_path, {
        "checkpoint_sha256": "356a288f045dcc3dfe4f9984e86dffc8b854627327370198edc015672265e5df",
        "evidence_frame_sha256": "0" * 64,
    })
    report = validate_failure_catalog_manifest(
        manifest, tmp_path, expected_checkpoint_sha256=M0_SHA, negative_manifest_json=neg_manifest, min_verified_target=1
    )
    codes = {v["code"] for v in report["violations"]}
    assert "CHECKPOINT_SHA_MISMATCH" in codes
    assert "EVIDENCE_IMAGE_SHA_MISMATCH" in codes
    assert report["acceptance_status"] == "BLOCKED"


def test_valid_dual_independent_human_review_passes_threshold(tmp_path):
    manifest, neg_manifest = _make_fixture(tmp_path, {
        "reviewer_status": "VERIFIED",
        "reviewer_1_id": "maiquocviet",
        "reviewer_1_decision": "FP",
        "reviewer_1_cause": "FOG_STEAM_DUST",
        "reviewer_1_timestamp_utc": "2026-12-08T00:00:00+07:00",
        "reviewer_1_full_video_context_viewed": "TRUE",
        "reviewer_2_id": "leminhthien",
        "reviewer_2_decision": "FP",
        "reviewer_2_cause": "FOG_STEAM_DUST",
        "reviewer_2_timestamp_utc": "2026-12-08T00:15:00+07:00",
        "reviewer_2_full_video_context_viewed": "TRUE",
    })
    report = validate_failure_catalog_manifest(
        manifest, tmp_path, expected_checkpoint_sha256=M0_SHA, negative_manifest_json=neg_manifest, min_verified_target=1
    )
    assert report["status"] == "VALID_INTEGRITY"
    assert report["acceptance_status"] == "PASS"
    assert report["counts"]["human_verified"] == 1
    assert report["verified_decision_distribution"] == {"FP": 1}
    assert report["verified_taxonomy_distribution"] == {"FOG_STEAM_DUST": 1}
