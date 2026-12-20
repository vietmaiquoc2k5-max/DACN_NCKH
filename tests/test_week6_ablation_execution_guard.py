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


def test_passing_flags_are_insufficient_without_trusted_permit(tmp_path):
    gate = tmp_path / "receipt.json"
    gate.write_text(json.dumps({"validation_gate_status": "PASSED", "phase_3_eligible": True}))
    with pytest.raises(PermissionError, match="PHASE3_TRUSTED_PERMIT_REQUIRED"):
        require_phase3_authorization(gate, approved=True)


def test_scoped_runner_rejects_an_alternate_plan_before_gate(tmp_path, monkeypatch):
    from src import trust_verifier

    pinned_plan, actual_plan = tmp_path / 'approved.json', tmp_path / 'other.json'
    pinned_plan.write_text('{}')
    actual_plan.write_text('{}')
    operator = tmp_path / 'operator.json'
    operator.write_text(json.dumps({'schema': 'firewatch-operator-scope-v1',
        'artifact_paths': {'ablation_plan': str(pinned_plan)}}))
    monkeypatch.setattr(trust_verifier, 'evaluate_scientific_gate_bundle',
                        lambda *_a, **_kw: pytest.fail('Misbound input must not reach Gate'))
    with pytest.raises(PermissionError, match='UNBOUND_ABLATION_INPUT: ablation_plan'):
        ablation.authorize_scoped_ablation(operator, {'ablation_plan': actual_plan})


def test_validation_snapshot_checks_pinned_label_bytes(tmp_path):
    data = tmp_path / 'data.yaml'
    data.write_text('val: images/val\n')
    image, label = tmp_path / 'images/val/x.jpg', tmp_path / 'labels/val/x.txt'
    for file, payload in ((image, b'fixture image'), (label, b'fixture label')):
        file.parent.mkdir(parents=True)
        file.write_bytes(payload)
    manifest = tmp_path / 'manifest.csv'
    manifest.write_text('original_split,image,label,image_sha256,proposed_label_sha256\n'
                        'val,val/images/x.jpg,val/labels/x.txt,'
                        f'{hashlib.sha256(image.read_bytes()).hexdigest()},'
                        f'{hashlib.sha256(label.read_bytes()).hexdigest()}\n')
    ablation.verify_validation_snapshot(data, manifest)
    label.write_bytes(b'changed')
    with pytest.raises(PermissionError, match='VALIDATION_SNAPSHOT_BYTES_MISMATCH'):
        ablation.verify_validation_snapshot(data, manifest)


def test_stale_legacy_eligibility_cannot_open_phase3(tmp_path):
    gate = tmp_path / "legacy-summary.json"
    gate.write_text(json.dumps({"gate_verdict": "PASSED", "phase_3_eligible": True, "far_eligible_duration_sec": 18000}))
    with pytest.raises(PermissionError, match="VALIDATION_GATE_BLOCKED"):
        require_phase3_authorization(gate, approved=True)


@pytest.mark.parametrize("unverified_metadata", [
    {"artifact_role": "wrong-role"}, {"source_commit": "wrong-commit"}, {"run_id": "wrong-run"},
    {"config_sha256": "0" * 64}, {"checkpoint_sha256": "0" * 64}, {"signer": "unknown"},
])
def test_unverified_receipt_metadata_cannot_supply_authorization(tmp_path, unverified_metadata):
    gate = tmp_path / "receipt.json"
    gate.write_text(json.dumps({
        "validation_gate_status": "PASSED", "phase_3_eligible": True, **unverified_metadata,
    }))
    with pytest.raises(PermissionError, match="PHASE3_TRUSTED_PERMIT_REQUIRED"):
        require_phase3_authorization(gate, approved=True)


def test_partially_reviewed_positive_events_remain_blocked(tmp_path):
    ground_truth = tmp_path / "synthetic-events.jsonl"
    ground_truth.write_text(json.dumps({"video_id": "POS_07", "verification_status": "cross_verified"}) + "\n")
    assert check_validation_gt_status(ground_truth)["is_blocked"]
    assert check_validation_gt_status(tmp_path / "missing.jsonl")["is_blocked"]


def test_matching_artifact_hashes_cannot_authorize_unsigned_receipt(tmp_path):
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
    with pytest.raises(PermissionError, match="PHASE3_TRUSTED_PERMIT_REQUIRED"):
        require_phase3_authorization(receipt, approved=True)


@pytest.mark.parametrize("content", ["not-json", "[]"])
def test_malformed_gate_receipt_is_blocked(tmp_path, content):
    receipt = tmp_path / "receipt.json"
    receipt.write_text(content, encoding="utf-8")
    with pytest.raises(PermissionError, match="VALIDATION_GATE_INVALID_RECEIPT"):
        require_phase3_authorization(receipt, approved=True)


def test_receipt_supplied_authority_cannot_enable_runner(tmp_path, monkeypatch):
    def unexpected_read(*_):
        pytest.fail("An unauthenticated receipt must not trigger artifact hashing")

    monkeypatch.setattr(ablation, "sha256_file", unexpected_read)
    receipt = tmp_path / "receipt.json"
    receipt.write_text(json.dumps({
        "validation_gate_status": "PASSED", "phase_3_eligible": True,
        "signature": "claimed-signature", "trust_root": "claimed-root",
        "provenance_gate": {"status": "VALID", "artifacts": [{"path": "some-local-file"}]},
    }), encoding="utf-8")
    output = tmp_path / "results"
    with pytest.raises(PermissionError, match="PHASE3_TRUSTED_PERMIT_REQUIRED"):
        run_ablation_sweep(*([tmp_path / "missing"] * 4), output,
                           gate_result_path=receipt, phase3_approved=True)
    assert not output.exists()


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
