"""Exercise Week 6 authorization without loading a model or running an experiment."""
import hashlib
import json

import pytest

from scripts.run_week6_ablation import (
    check_validation_gt_status,
    require_phase3_authorization,
    run_ablation_sweep,
)


def test_default_execution_stops_before_creating_output(tmp_path):
    output = tmp_path / "unused-output"
    with pytest.raises(PermissionError, match="PHASE3_APPROVAL_REQUIRED"):
        run_ablation_sweep(*([tmp_path / "missing"] * 4), output)
    assert not output.exists()


def test_approval_alone_cannot_open_a_blocked_gate(tmp_path):
    gate = tmp_path / "receipt.json"
    gate.write_text(json.dumps({"validation_gate_status": "BLOCKED", "phase_3_eligible": False}))
    with pytest.raises(PermissionError, match="VALIDATION_GATE_BLOCKED"):
        require_phase3_authorization(gate, approved=True)


def test_passing_flags_are_insufficient_without_provenance(tmp_path):
    gate = tmp_path / "receipt.json"
    gate.write_text(json.dumps({"validation_gate_status": "PASSED", "phase_3_eligible": True}))
    with pytest.raises(PermissionError, match="VALIDATION_GATE_PROVENANCE_REQUIRED"):
        require_phase3_authorization(gate, approved=True)


def test_partially_reviewed_positive_events_remain_blocked(tmp_path):
    ground_truth = tmp_path / "synthetic-events.jsonl"
    ground_truth.write_text(json.dumps({"video_id": "POS_07", "verification_status": "cross_verified"}) + "\n")
    assert check_validation_gt_status(ground_truth)["is_blocked"]
    assert check_validation_gt_status(tmp_path / "missing.jsonl")["is_blocked"]


def test_gate_receipt_cannot_be_reused_after_evidence_changes(tmp_path):
    names = (
        "events.jsonl", "split_manifest.csv", "validation_gt_review_worksheet.csv",
        "validation_negative_review_manifest.csv", "far_exposure_reconciliation.json",
    )
    entries = []
    for name in names:
        path = tmp_path / name
        original = b"synthetic fixture"
        path.write_bytes(original)
        entries.append({
            "artifact": name,
            "path": str(path),
            "sha256": hashlib.sha256(original).hexdigest(),
        })
    receipt = tmp_path / "synthetic-receipt.json"
    receipt.write_text(json.dumps({
        "validation_gate_status": "PASSED",
        "phase_3_eligible": True,
        "provenance_gate": {"status": "VALID", "artifacts": entries},
    }), encoding="utf-8")
    require_phase3_authorization(receipt, approved=True)
    (tmp_path / "events.jsonl").write_bytes(b"changed synthetic fixture")
    with pytest.raises(PermissionError, match="VALIDATION_GATE_STALE"):
        require_phase3_authorization(receipt, approved=True)
