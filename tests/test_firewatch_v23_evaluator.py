"""Preflight contracts for validation-only evaluation and human review."""

import json
from types import SimpleNamespace

import numpy as np
import pytest

from scripts.evaluate_firewatch_v23 import (
    ProvenanceBlocked,
    digest,
    fixed_threshold_metrics,
    preflight,
    review_queue,
    stage,
    validation_inventory_sha256,
)


@pytest.fixture
def cohort(tmp_path):
    model_hash = "a" * 64
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    image = tmp_path / "frame.png"
    image.write_bytes(b"synthetic provenance fixture")
    label = tmp_path / "frame.txt"
    label.write_text("0 0.30 0.30 0.10 0.10\n1 0.70 0.70 0.10 0.10\n")
    frame = {
        "source_id": "val-1", "frame_id": 18, "image_path": "frame.png",
        "image_sha256": digest(image), "label_path": "frame.txt",
        "label_sha256": digest(label), "gt_reference": "review-1",
    }
    membership = evidence / "training.json"
    membership.write_text(json.dumps({
        "status": "VERIFIED_COMPLETE", "checkpoint_sha256": model_hash,
        "source_ids": ["train-1"], "image_sha256": ["b" * 64],
        "scope": "ALL_PROJECT_TRAINING_STAGES",
        "run_ref": "fixture-run", "parent_provenance_ref": "fixture-parent",
    }))
    reserved = evidence / "test.json"
    reserved.write_text(json.dumps({
        "status": "VERIFIED_RESERVED_TEST", "source_ids": ["test-1"], "image_sha256": ["c" * 64],
    }))
    leakage = evidence / "leakage.json"
    leakage.write_text(json.dumps({
        "status": "VERIFIED_NO_CROSS_SPLIT_OVERLAP", "reviewer": "fixture-overlap-reviewer",
        "unresolved_candidates": 0, "source_alias_review_ref": "fixture-source-audit",
        "near_duplicate_audit_ref": "fixture-near-duplicate-audit",
        "checkpoint_training_membership_sha256": digest(membership),
        "reserved_test_membership_sha256": digest(reserved),
        "validation_inventory_sha256": validation_inventory_sha256([frame]),
    }))
    review = evidence / "review.json"
    review.write_text(json.dumps({
        "status": "VERIFIED_HUMAN_GT", "reviewer": "fixture-reviewer", "approved_frames": [frame],
        "cross_review_ref": "fixture-cross-review", "usage_approval_ref": "fixture-rights",
    }))
    receipt = {
        "schema_version": 1, "status": "APPROVED_VALIDATION_ONLY", "checkpoint_sha256": model_hash,
        "source_ids_by_split": {"train": ["train-1"], "validation": ["val-1"], "test": ["test-1"]},
        "checkpoint_training_membership": {"path": "evidence/training.json", "sha256": digest(membership)},
        "human_gt_review": {"path": "evidence/review.json", "sha256": digest(review)},
        "reserved_test_membership": {"path": "evidence/test.json", "sha256": digest(reserved)},
        "leakage_review": {"path": "evidence/leakage.json", "sha256": digest(leakage)},
        "validation_frames": [frame],
    }
    return receipt, tmp_path, model_hash


def test_stage_locked_validation_rows(cohort):
    receipt, root, model_hash = cohort
    rows = preflight(receipt, root, model_hash)
    config = stage(rows, root / "stage")
    assert json.loads(config.read_text())["val"] == "images/val"
    assert (root / "stage/labels/val/00000000.txt").read_text() == (root / "frame.txt").read_text()


@pytest.mark.parametrize("defect", ["split_overlap", "checkpoint", "changed_gt", "unreviewed"])
def test_preflight_fails_closed(cohort, defect):
    receipt, root, model_hash = cohort
    if defect == "split_overlap":
        receipt["source_ids_by_split"]["test"] = ["val-1"]
    elif defect == "checkpoint":
        model_hash = "c" * 64
    elif defect == "changed_gt":
        (root / "frame.txt").write_text("")
    elif defect == "unreviewed":
        receipt["validation_frames"][0]["gt_reference"] = "pending"
    with pytest.raises(ValueError):
        preflight(receipt, root, model_hash)


def update_evidence(root, receipt, key, **changes):
    path = root / receipt[key]["path"]
    evidence = json.loads(path.read_text())
    evidence.update(changes)
    path.write_text(json.dumps(evidence))
    receipt[key]["sha256"] = digest(path)


def test_requires_training_ancestry(cohort):
    receipt, root, model_hash = cohort
    update_evidence(root, receipt, "checkpoint_training_membership", scope="LAST_STAGE_ONLY")
    with pytest.raises(ProvenanceBlocked, match="membership evidence"):
        preflight(receipt, root, model_hash)


def test_blocks_reserved_test_hash_even_when_source_ids_are_distinct(cohort):
    receipt, root, model_hash = cohort
    update_evidence(root, receipt, "reserved_test_membership",
                    image_sha256=[receipt["validation_frames"][0]["image_sha256"]])
    update_evidence(root, receipt, "leakage_review",
                    reserved_test_membership_sha256=receipt["reserved_test_membership"]["sha256"])
    with pytest.raises(ValueError, match="reserved Test"):
        preflight(receipt, root, model_hash)


@pytest.mark.parametrize("updates", [
    {"unresolved_candidates": 1},
    {"validation_inventory_sha256": "9" * 64},
    {"near_duplicate_audit_ref": ""},
])
def test_requires_resolved_cross_split_near_duplicate_review(cohort, updates):
    receipt, root, model_hash = cohort
    update_evidence(root, receipt, "leakage_review", **updates)
    with pytest.raises(ValueError, match="near-duplicate review"):
        preflight(receipt, root, model_hash)


def test_requires_usage_approval_and_image_bound_human_review(cohort):
    receipt, root, model_hash = cohort
    update_evidence(root, receipt, "human_gt_review", usage_approval_ref="")
    with pytest.raises(ValueError, match="usage approval"):
        preflight(receipt, root, model_hash)
    updated_frame = {**receipt["validation_frames"][0], "image_sha256": "d" * 64}
    update_evidence(root, receipt, "human_gt_review", usage_approval_ref="fixture-rights",
                    approved_frames=[updated_frame])
    with pytest.raises(ValueError, match="missing human review"):
        preflight(receipt, root, model_hash)


def test_fixed_threshold_metrics_keep_zero_prediction_precision_unmeasured():
    metrics = fixed_threshold_metrics({0: {"tp": 0, "fp": 0, "fn": 2},
                                       1: {"tp": 3, "fp": 1, "fn": 1}})
    assert metrics["confidence"] == 0.35
    assert metrics["per_class"]["smoke"]["precision"] is None
    assert metrics["per_class"]["smoke"]["recall"] == 0
    assert metrics["per_class"]["fire"]["precision"] == 0.75
    assert metrics["micro"]["recall"] == 0.5


def test_review_candidates_and_runtime_counts_share_one_to_one_class_matches(cohort):
    receipt, root, model_hash = cohort
    rows = preflight(receipt, root, model_hash)
    staged = root / "stage"
    stage(rows, staged)

    def predict(paths, **kwargs):
        assert kwargs["conf"] == 0.35
        fire = [0.7, 0.7, 0.1, 0.1]
        yield SimpleNamespace(path=paths[0], boxes=SimpleNamespace(
            cls=np.array([1, 1]), conf=np.array([0.9, 0.5]), xywhn=np.array([fire, fire]),
        ))

    counts = {cls: {"tp": 0, "fp": 0, "fn": 0} for cls in (0, 1)}
    candidates = list(review_queue(SimpleNamespace(predict=predict), 640, "cpu", rows, staged, model_hash, counts))
    assert counts == {0: {"tp": 0, "fp": 0, "fn": 1}, 1: {"tp": 1, "fp": 1, "fn": 0}}
    assert {candidate["candidate"] for candidate in candidates} == {"UNMATCHED_PREDICTION", "UNMATCHED_GT"}
    assert all(candidate["human_review_status"] == "PENDING" and candidate["model_sha256"] == model_hash
               for candidate in candidates)
