"""Regression checks for fail-closed Week 6 Gate behavior.

These exercise only the legacy CSV adapter. They do not synthesize approvals,
review signatures, or scientific evidence.
"""
from __future__ import annotations

import csv
import hashlib
import sys
from pathlib import Path

import pytest

_TESTS_DIR = Path(__file__).resolve().parent
if str(_TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(_TESTS_DIR))

import scripts.validate_week6_gate as gate_mod
import test_validation_gate as legacy_tests
from test_validation_gate import EXPECTED_VAL_NEG_VIDEOS, ValidationGateAuditor


@pytest.fixture
def gate_env(tmp_path, monkeypatch):
    """Reuse the isolated legacy fixture with self-contained media inside tmp_path."""
    env = legacy_tests.gate_env.__wrapped__(tmp_path, monkeypatch)
    repo_root = tmp_path / "isolated_repo"
    neg_dir = repo_root / "datasets" / "negative_videos"
    cfg_dir = repo_root / "configs"
    neg_dir.mkdir(parents=True, exist_ok=True)
    cfg_dir.mkdir(parents=True, exist_ok=True)
    (cfg_dir / "negative_video_ingestion.yaml").write_text(
        "storage:\n  negative_videos_dir: 'datasets/negative_videos'\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(gate_mod, "ROOT", repo_root)

    with env["neg_manifest"].open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    for row in rows:
        vid = row["video_id"]
        media_file = neg_dir / f"{vid}.mp4"
        payload = f"synthetic-negative-media-{vid}".encode("utf-8")
        media_file.write_bytes(payload)
        digest = hashlib.sha256(payload).hexdigest()
        row["file_path"] = f"datasets/negative_videos/{vid}.mp4"
        row["sha256_actual"] = digest
        row["sha256_expected"] = digest
    with env["neg_manifest"].open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return env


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
    assert report["verified_count"] == 0
    assert sum(item["technical_evidence_status"] == "STRICT_EOF_RECEIPT_NOT_BOUND"
               and item["content_decision"] == "VERIFIED_NEGATIVE" for item in report["records"]) == verified_target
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
    assert report["verified_count"] == 0
    assert all(item["technical_evidence_status"] == "STRICT_EOF_RECEIPT_NOT_BOUND" for item in report["records"])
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


def test_reported_coverage_cannot_supply_scientific_exposure(gate_env):
    exposure = _auditor(gate_env).audit_exposure_and_shortfall({
        "status": "PASSED", "verified_exposure_sec": 18000.0,
    })
    assert exposure["status"] == "BLOCKED"
    assert exposure["admissible_exposure_sec"] == 0.0
    assert exposure["shortfall_sec"] == 18000.0
    assert exposure["meets_5h_criterion"] is False


@pytest.mark.parametrize("verdict", ["PASS", "PASS_OPENCV_PROBE_UNVERIFIED_EOF"])
def test_legacy_reconciliation_cannot_promote_unsigned_rows(gate_env, verdict):
    from scripts.validate_week6_validation_reviews import validate_negative_review_manifest

    rows = _read_rows(gate_env)
    for row in rows:
        _verify(row)
        row["technical_verdict"] = verdict
        row["duration_seconds"] = "18000"
    _write_rows(gate_env, rows)
    report = validate_negative_review_manifest(gate_env["neg_manifest"], gate_env["split_manifest"])
    assert report["far_gate_status"] == "BLOCKED"
    assert report["verified_negative_count"] == 0
    assert report["verified_exposure_hours"] == 0.0
    assert all(not item["far_admissible"] for item in report["records"])
    assert all("TRUST_VERIFIER_NOT_PROVISIONED" in item["notes"] for item in report["records"])


@pytest.mark.parametrize(("status", "verdict", "reason"), [
    ("NORMAL_EOF", "PASS", "TRUST_VERIFIER_NOT_PROVISIONED"),
    ("NORMAL_EOF", "FAIL", "INVALID_STATUS_VERDICT_COMBINATION"),
    ("NORMAL_EOF", "PASS_OPENCV_PROBE_UNVERIFIED_EOF", "INVALID_STATUS_VERDICT_COMBINATION"),
    ("NORMAL_EOF", "UNKNOWN_VERDICT", "INVALID_STATUS_VERDICT_COMBINATION"),
    ("PROBED_OPENCV_OK_UNVERIFIED_EOF", "PASS", "INVALID_STATUS_VERDICT_COMBINATION"),
    ("PROBED_OPENCV_OK_UNVERIFIED_EOF", "PASS_OPENCV_PROBE_UNVERIFIED_EOF", "PROBE_OK_EOF_UNVERIFIED"),
    ("UNKNOWN_EOF", "PASS", "FAIL_STATUS_UNKNOWN_EOF"),
    ("TRUNCATED_STREAM", "PASS", "FAIL_STATUS_TRUNCATED_STREAM"),
    ("DECODE_ERROR", "PASS", "FAIL_STATUS_DECODE_ERROR"),
    ("UNKNOWN_STATUS", "PASS", "INVALID_STATUS_VERDICT_COMBINATION"),
    ("NORMAL_EOF", "PASS_RANDOM_TOKEN", "INVALID_STATUS_VERDICT_COMBINATION"),
])
def test_exact_decode_pairs_fail_closed_even_with_verified_media_bytes(gate_env, status, verdict, reason):
    rows = _read_rows(gate_env)
    row = rows[0]
    _verify(row)
    row.update(decode_status=status, technical_verdict=verdict)
    _write_rows(gate_env, rows)

    report = _auditor(gate_env).audit_negative_videos()
    assert report["status"] == "BLOCKED"
    assert report["verified_count"] == report["verified_exposure_sec"] == 0
    if status == "UNKNOWN_STATUS":
        assert not report["records"]
        assert report["input_errors"][0]["code"] == "CSV_INVALID_ENUM"
        assert report["input_errors"][0]["field"] == "decode_status"
    else:
        record = next(item for item in report["records"] if item["video_id"] == row["video_id"])
        assert record["sha_verification_status"] == "HASH_MATCH"
        assert record["technical_evidence_status"] == reason
        assert record["admissible_far"] is False


def test_missing_reviewer_signature_blocks_negative_admissibility(gate_env):
    rows = _read_rows(gate_env)
    row = rows[0]
    _verify(row)
    row["reviewer_name"] = ""
    _write_rows(gate_env, rows)

    report = _auditor(gate_env).audit_negative_videos()
    assert report["status"] == "BLOCKED"
    assert report["verified_exposure_sec"] == 0
    matching = [item for item in report["records"] if item["video_id"] == row["video_id"]]
    assert not matching or matching[0]["admissible_far"] is False


def test_wrong_sha_blocks_negative_admissibility(gate_env):
    rows = _read_rows(gate_env)
    row = rows[0]
    _verify(row)
    row["sha256_match"] = "FALSE"
    _write_rows(gate_env, rows)

    report = _auditor(gate_env).audit_negative_videos()
    assert report["status"] == "BLOCKED"
    assert report["verified_exposure_sec"] == 0
    matching = [item for item in report["records"] if item["video_id"] == row["video_id"]]
    assert not matching or matching[0]["admissible_far"] is False


def test_missing_media_file_blocks_negative_admissibility(gate_env):
    rows = _read_rows(gate_env)
    row = rows[0]
    _verify(row)
    row["file_path"] = "datasets/negative_videos/NON_EXISTENT_MISSING_MEDIA_9999.mp4"
    _write_rows(gate_env, rows)

    report = _auditor(gate_env).audit_negative_videos()
    assert report["status"] == "BLOCKED"
    assert report["verified_exposure_sec"] == 0
    matching = [item for item in report["records"] if item["video_id"] == row["video_id"]]
    assert not matching or matching[0]["admissible_far"] is False


def test_wrong_split_blocks_negative_admissibility(gate_env):
    rows = _read_rows(gate_env)
    row = rows[0]
    _verify(row)
    row["split_membership"] = "train"
    _write_rows(gate_env, rows)

    report = _auditor(gate_env).audit_negative_videos()
    assert report["status"] == "BLOCKED"
    assert report["verified_exposure_sec"] == 0
    matching = [item for item in report["records"] if item["video_id"] == row["video_id"]]
    assert not matching or matching[0]["admissible_far"] is False


def test_truncated_stream_blocks_negative_admissibility(gate_env):
    rows = _read_rows(gate_env)
    row = rows[0]
    _verify(row)
    row["decode_status"] = "TRUNCATED_STREAM"
    row["technical_verdict"] = "FAIL_TRUNCATED_STREAM"
    _write_rows(gate_env, rows)

    report = _auditor(gate_env).audit_negative_videos()
    assert report["status"] == "BLOCKED"
    assert report["verified_exposure_sec"] == 0
    matching = [item for item in report["records"] if item["video_id"] == row["video_id"]]
    assert not matching or matching[0]["admissible_far"] is False


def test_timestamp_out_of_bounds_blocks_positive_gate(gate_env):
    with gate_env["gt_worksheet"].open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    rows[0].update({
        "decision_r1": "APPROVE_AS_IS",
        "reviewer_r1": "reviewer_alpha",
        "timestamp_r1": "2026-12-06T10:00:00Z",
        "attest_full_view_r1": "TRUE",
        "start_sec_r1": "0.1",
        "end_sec_r1": "99999.0",
        "decision_r2": "APPROVE_AS_IS",
        "reviewer_r2": "reviewer_beta",
        "timestamp_r2": "2026-12-06T11:00:00Z",
        "attest_full_view_r2": "TRUE",
        "start_sec_r2": "0.1",
        "end_sec_r2": "99999.0",
    })
    with gate_env["gt_worksheet"].open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    result = _auditor(gate_env).run_full_validation_gate()
    assert result["validation_gate_status"] == "BLOCKED"
    assert result["phase_3_eligible"] is False


def test_zero_exposure_far_is_undefined_never_zero():
    from src.event_eval import Event, evaluate
    from src.week6_event_metrics import Observation, score_events

    gt = [Event(video_id="POS_01", camera_id="CAM_1", label="FIRE", start_sec=5.0, end_sec=15.0)]
    pred = [Event(video_id="POS_01", camera_id="CAM_1", label="FIRE", start_sec=6.0, end_sec=14.0, confidence=0.8)]

    with pytest.raises(ValueError):
        evaluate(
            gt, pred, positive_video_ids={"POS_01"},
            negative_video_ids=set(), negative_hours=0.0, allow_missing_negative=False,
        )

    res = evaluate(
        gt, pred, positive_video_ids={"POS_01"},
        negative_video_ids=set(), negative_hours=0.0, allow_missing_negative=True,
    )
    assert res["metrics"]["false_alarms_per_hour"] is None
    assert res["metrics"]["far_status"] != "VERIFIED"

    scored = score_events(
        observations=[Observation(video_id="POS_01", camera_id="CAM_1", kind="positive", duration_sec=30.0)],
        truth=gt,
        alerts=pred,
    )
    assert scored["metrics"]["negative_observation_sec"] == 0.0
    assert scored["metrics"]["far_per_hour"] is None


def test_markdown_report_never_claims_technical_pass_when_audited_count_is_zero(tmp_path):
    """V22 regression: missing CSVs (audited_count=0) must never render '13 / 13' technical pass."""
    out_dir = tmp_path / "gate_out"
    auditor = ValidationGateAuditor(
        gt_worksheet_path=tmp_path / "missing_gt.csv",
        events_jsonl_path=tmp_path / "missing_events.jsonl",
        neg_manifest_path=tmp_path / "missing_neg.csv",
        split_manifest_path=tmp_path / "missing_split.csv",
        far_reconciliation_path=tmp_path / "missing_far.json",
        output_dir=out_dir,
    )
    result = auditor.run_full_validation_gate()
    assert result["negative_videos_gate"]["audited_count"] == 0
    assert result["exposure_reconciliation_gate"]["admissible_exposure_sec"] == 0.0

    md_text = (out_dir / "validation_gate_final_report.md").read_text(encoding="utf-8")
    assert "Số video đạt kỹ thuật:** 13 / 13" not in md_text
    assert "**0 / 13** (đạt kỹ thuật: **0**, lỗi kỹ thuật: **0**)" in md_text
    assert "Video được con người review xác nhận âm tính:** **0 / 13**" in md_text
    assert "Video đủ điều kiện khoa học (admissible FAR):** **0 / 13**" in md_text
    assert "FAR không xác định khi exposure = 0s" in md_text


def test_dataset_root_env_and_arg_resolve_cross_worktree_media(tmp_path, monkeypatch):
    """V24 regression: dataset_repo_root / FIREWATCH_DATASET_ROOT resolves media without MISSING_FILE."""
    import hashlib
    from scripts.validate_week6_gate import verify_media_sha256

    alt_repo = tmp_path / "alt_repo"
    neg_dir = alt_repo / "datasets" / "negative_videos"
    neg_dir.mkdir(parents=True)
    cfg_dir = alt_repo / "configs"
    cfg_dir.mkdir(parents=True)
    (cfg_dir / "negative_video_ingestion.yaml").write_text(
        "storage:\n  negative_videos_dir: datasets/negative_videos\n",
        encoding="utf-8",
    )
    video_file = neg_dir / "VN_NEG_42.mp4"
    payload = b"synthetic-mp4-bytes-for-hash-check"
    video_file.write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()

    monkeypatch.setenv("FIREWATCH_DATASET_ROOT", str(alt_repo))
    auditor = ValidationGateAuditor(
        gt_worksheet_path=tmp_path / "missing_gt.csv",
        events_jsonl_path=tmp_path / "missing_events.jsonl",
        neg_manifest_path=tmp_path / "missing_neg.csv",
        split_manifest_path=tmp_path / "missing_split.csv",
        far_reconciliation_path=tmp_path / "missing_far.json",
        output_dir=tmp_path / "gate_out",
    )
    assert auditor.dataset_repo_root == alt_repo
    assert auditor.dataset_root == neg_dir.resolve()
    res = verify_media_sha256(
        "datasets/negative_videos/VN_NEG_42.mp4",
        auditor.dataset_root,
        digest,
        digest,
        repo_root=auditor.dataset_repo_root,
    )
    assert res["status"] == "HASH_MATCH"
    assert res["error"] is None

    # SHA mismatch still fails closed
    bad = verify_media_sha256(
        "datasets/negative_videos/VN_NEG_42.mp4",
        auditor.dataset_root,
        "0" * 64,
        "0" * 64,
        repo_root=auditor.dataset_repo_root,
    )
    assert bad["status"] == "HASH_MISMATCH"


def test_provenance_never_reports_valid_when_trust_unprovisioned(gate_env):
    """V24 regression: audit_provenance must return UNVERIFIED_TRUST (never VALID) without trust verifier."""
    prov = _auditor(gate_env).audit_provenance()
    assert prov["file_lineage_complete"] is True
    assert prov["trust_verification_status"] == "TRUST_VERIFIER_NOT_PROVISIONED"
    assert prov["status"] == "UNVERIFIED_TRUST"
    assert prov["status"] != "VALID"


def test_strict_decode_receipts_separate_technical_pass_from_scientific_admissibility(gate_env, tmp_path):
    """V25 regression: valid strict decode receipts update technical_pass_count without bypassing Gate BLOCKED."""
    import json
    rows = _read_rows(gate_env)
    receipts_videos = []
    for row in rows:
        vid = row["video_id"]
        is_trunc = (vid == "VN_NEG_48")
        receipts_videos.append({
            "video_id": vid,
            "sha256": row["sha256_actual"],
            "eof_classification": "TRUNCATED_STREAM" if is_trunc else "NORMAL_EOF",
        })
    receipts_path = tmp_path / "strict_decode_receipts.json"
    receipts_path.write_text(json.dumps({"videos": receipts_videos}), encoding="utf-8")

    auditor = ValidationGateAuditor(
        gt_worksheet_path=gate_env["gt_worksheet"],
        events_jsonl_path=gate_env["events_jsonl"],
        neg_manifest_path=gate_env["neg_manifest"],
        split_manifest_path=gate_env["split_manifest"],
        far_reconciliation_path=gate_env["far_recon"],
        output_dir=gate_env["output_dir"],
        decode_receipts_path=receipts_path,
    )
    res = auditor.run_full_validation_gate()
    neg = res["negative_videos_gate"]
    assert neg["decode_receipts_bound"] is True
    assert neg["technical_pass_count"] == len(rows) - 1
    assert neg["technical_fail_count"] == 1
    assert neg["verified_count"] == 0
    assert neg["verified_exposure_sec"] == 0.0
    assert res["validation_gate_status"] == "BLOCKED"
    assert res["phase_3_eligible"] is False
    rec_48 = next(r for r in neg["records"] if r["video_id"] == "VN_NEG_48")
    assert rec_48["technical_decode_status"] == "TRUNCATED_STREAM"
    assert rec_48["admissible_far"] is False

    # V27 regression: no PROVENANCE_INTEGRITY_BROKEN with 0 defects; Markdown shows NORMAL_EOF & excludes VN_NEG_48
    assert not any("PROVENANCE_INTEGRITY_BROKEN" in b for b in res["active_blockers"])
    assert any("TRUST_VERIFIER_UNPROVISIONED" in b for b in res["active_blockers"])
    md_text = (gate_env["output_dir"] / "validation_gate_final_report.md").read_text(encoding="utf-8")
    assert "`NORMAL_EOF`" in md_text
    assert "`PASS_OPENCV_PROBE_UNVERIFIED_EOF`" not in md_text
    assert "LOẠI TRỪ (TRUNCATED_STREAM)" in md_text

    # Tampered SHA in decode receipt must fail closed
    receipts_videos[0]["sha256"] = "f" * 64
    receipts_path.write_text(json.dumps({"videos": receipts_videos}), encoding="utf-8")
    res_bad = auditor.run_full_validation_gate()
    assert res_bad["negative_videos_gate"]["technical_fail_count"] == 2
    assert any("STRICT_DECODE_RECEIPT_SHA_MISMATCH" in e for e in res_bad["negative_videos_gate"]["errors"])
