"""Exercise Week 6 authorization without loading a model or running an experiment."""
import hashlib
import json

import pytest
import scripts.run_week6_ablation as ablation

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


def test_image_runner_rejects_event_axes_after_authorization(tmp_path, monkeypatch):
    plan = tmp_path / 'plan.json'
    plan.write_text(json.dumps({'ablation_one_factor_matrix': [{'axis': 'k_n', 'value': [3, 8]}]}))
    protocol = tmp_path / 'protocol.yaml'
    protocol.write_text('{}')
    monkeypatch.setattr(ablation, 'require_phase3_authorization', lambda *_: None)
    output = tmp_path / 'results'
    with pytest.raises(ValueError, match='EVENT_ABLATION_RUNNER_REQUIRED'):
        run_ablation_sweep(plan, protocol, tmp_path / 'model', tmp_path / 'data', output)
    assert not output.exists()


def test_dry_run_resume_keeps_current_configs_and_no_event_metrics(tmp_path, monkeypatch):
    monkeypatch.setattr(ablation, 'check_validation_gt_status', lambda _: {'is_blocked': False, 'reason': 'fixture'})
    checkpoint = tmp_path / 'model'
    checkpoint.write_bytes(b'fixture')
    protocol = tmp_path / 'protocol.yaml'
    protocol.write_text(json.dumps({
        'checkpoints': {'winning_model': {'sha256': ablation.sha256_file(checkpoint)}},
        'manifests': {'ground_truth_events': {'path': 'unused.jsonl'}},
    }))
    plan = tmp_path / 'plan.json'
    output = tmp_path / 'results'
    data = tmp_path / 'data.yaml'
    data.write_text('{}')

    def sweep(rows):
        plan.write_text(json.dumps({'ablation_one_factor_matrix': rows}))
        return run_ablation_sweep(plan, protocol, checkpoint, data, output, dry_run=True)

    first = sweep([{'axis': 'imgsz', 'value': 416}, {'axis': 'imgsz', 'value': 640}])
    assert all(row['event_level_status'] == 'NOT_RUN' and row['map50'] is None for row in first['runs'])
    second = sweep([{'axis': 'imgsz', 'value': 416, 'baseline': {'conf': 0.5}}])
    assert [row['value'] for row in second['runs']] == [416]
    assert second['runs'][0]['config_hash'] != first['runs'][0]['config_hash']

    data.write_text('changed: true')
    with pytest.raises(ValueError, match='ABLATION_RESUME_MISMATCH'):
        sweep([{'axis': 'imgsz', 'value': 416}])
