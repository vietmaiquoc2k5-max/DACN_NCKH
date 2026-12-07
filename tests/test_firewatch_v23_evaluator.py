"""Preflight contracts for validation-only evaluation and human review."""

import json

import pytest

from scripts.evaluate_firewatch_v23 import digest, preflight, stage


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
    }))
    review = evidence / "review.json"
    review.write_text(json.dumps({
        "status": "VERIFIED_HUMAN_GT", "reviewer": "fixture-reviewer", "approved_frames": [frame],
    }))
    receipt = {
        "schema_version": 1, "status": "APPROVED_VALIDATION_ONLY", "checkpoint_sha256": model_hash,
        "source_ids_by_split": {"train": ["train-1"], "validation": ["val-1"], "test": ["test-1"]},
        "checkpoint_training_membership": {"path": "evidence/training.json", "sha256": digest(membership)},
        "human_gt_review": {"path": "evidence/review.json", "sha256": digest(review)},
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
