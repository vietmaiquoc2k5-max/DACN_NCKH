"""Technical checks for isolated training and protected publication."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

from src.training_guard import require_training_permit, split_fingerprint


ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("name", [
    "register_negative_videos", "sync_week4_metrics", "update_negative_manifest_full_sha256",
    "export_locked_test_evaluation", "run_week4_complete_validation",
    "verify_and_snapshot_gt", "reconcile_scientific_operating_point",
])
def test_no_legacy_publication(name, tmp_path):
    script = ROOT / "scripts" / (name + ".py")
    for args in (["-c", "import runpy,sys; runpy.run_path(sys.argv[1])"], []):
        result = subprocess.run([sys.executable, "-B", *args, str(script)], cwd=tmp_path,
                                capture_output=True, check=False, timeout=120)
        assert (result.returncode == 0) == bool(args), result.stderr
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("prior", [None, b"{}", b"invalid"])
def test_manifest_direct_call_never_writes(tmp_path, monkeypatch, prior):
    from scripts import run_week4_complete_validation as legacy

    monkeypatch.setattr(legacy, "ROOT_DIR", tmp_path)
    target = tmp_path / "data/negative_videos_manifest.json"
    target.parent.mkdir()
    if prior:
        target.write_bytes(prior)
    with pytest.raises(PermissionError, match="COHORT_APPROVAL_REQUIRED"):
        legacy.update_negative_manifest()
    assert (target.read_bytes() if target.exists() else None) == prior


def test_b1_motion_resets_per_video(tmp_path):
    from baselines.evaluate_b1 import evaluate_dataset

    for video in ["A", "B"]:
        for index in range(3):
            name = f"{video}_f{index:06}"
            image = np.zeros((96, 128, 3), np.uint8)
            image[20:60, 10:50] = (10, 140, 250)
            assert cv2.imwrite(str(tmp_path / (name + ".png")), image)
            (tmp_path / (name + ".txt")).write_text("")
    result = evaluate_dataset(tmp_path, tmp_path)
    assert result["use_motion"]
    assert result["total_validation_images"] == 6
    assert result["classes"]["fire"]["Pred"] == 2


def test_b2_never_uses_test_for_selection(tmp_path, monkeypatch):
    from baselines.train_b2 import train_baseline_b2
    from baselines.evaluate_b2 import evaluate_dataset_b2

    monkeypatch.delenv("FIREWATCH_TRAINING_PERMIT", raising=False)
    for split in ("train", "test", "val"):
        if split == "val":
            with pytest.raises(ValueError, match="val"):
                train_baseline_b2(str(tmp_path))
        for kind in ("images", "labels"):
            (tmp_path / split / kind).mkdir(parents=True)
        (tmp_path / split / "images/frame.jpg").write_text(split)
        (tmp_path / split / "labels/frame.txt").write_text("")
    with pytest.raises(PermissionError):
        train_baseline_b2(str(tmp_path))
    with pytest.raises(FileNotFoundError):
        evaluate_dataset_b2(tmp_path, tmp_path, str(tmp_path / "absent.pt"))
    (tmp_path / "val/images/frame.jpg").write_text("train")
    with pytest.raises(ValueError, match="Duplicate"):
        split_fingerprint(tmp_path)


def test_unpinned_or_stale_permit_cannot_start(tmp_path, monkeypatch):
    out = tmp_path / "run"
    permit = tmp_path / "permit.json"
    permit.write_text(json.dumps(dict(
        schema="firewatch-training-permit-v1", operation="fixture", output=str(out.resolve()),
        parameters={"seed": 42}, expires_utc="2099-01-01T00:00:00+00:00",
        dataset_fingerprint="a" * 64, input_sha256={}, resume=False,
    )))
    monkeypatch.setenv("FIREWATCH_TRAINING_PERMIT", str(permit))
    monkeypatch.setenv("FIREWATCH_TRAINING_PERMIT_SHA256", hashlib.sha256(permit.read_bytes()).hexdigest())
    require_training_permit("fixture", out, {}, {"seed": 42}, dataset_fingerprint="a" * 64)
    with pytest.raises(PermissionError):
        require_training_permit("fixture", out, {}, {"seed": 42}, dataset_fingerprint="b" * 64)
    out.mkdir()
    with pytest.raises(FileExistsError):
        require_training_permit("fixture", out, {}, {"seed": 42})


def test_detector_preflight_rejects_test_and_unknown_architecture(tmp_path, monkeypatch):
    from scripts.train_benchmarks import run_benchmarks, verify_dataset_yaml

    monkeypatch.chdir(tmp_path)
    cfg = tmp_path / "data.yaml"
    cfg.write_bytes((ROOT / "data_dfire.yaml").read_bytes())
    assert run_benchmarks(["yolov8n"], str(cfg), dry_run=True)
    assert not run_benchmarks(["rtdetr-r18"], str(cfg), dry_run=True)
    with pytest.raises(PermissionError):
        run_benchmarks(["yolov8n"], str(cfg))
    assert not (tmp_path / "runs").exists()
    cfg.write_text(cfg.read_text().replace("val/images", "test/images"))
    assert not verify_dataset_yaml(str(cfg))


def test_detector_evaluator_locks_test_and_missing_weights(tmp_path):
    from scripts.evaluate_benchmarks import benchmark_single_model

    with pytest.raises(PermissionError):
        benchmark_single_model("unused", split="test")
    with pytest.raises(FileNotFoundError):
        benchmark_single_model(str(tmp_path / "absent.pt"))
