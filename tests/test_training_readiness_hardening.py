"""Unit tests for D-Fire training readiness & preflight hardening (Task L).

All tests use isolated tmp_path fixtures and mocks; model.train() is NEVER called.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import cv2
import numpy as np
import pytest

from src.dfire_training_readiness import (
    LEGACY_DEMO_CHECKPOINT_SHA256,
    aggregate_seed_metrics,
    atomic_write_json,
    collect_environment_readiness,
    compute_file_sha256,
    create_persistent_run_layout,
    estimate_matrix_resources,
    parse_ultralytics_results_csv,
    validate_resume_request,
    verify_dfire_dataset_integrity,
    verify_execution_guard,
    verify_parent_checkpoint,
    verify_splits_and_leakage,
)


def _write_valid_image(path: Path, value: int = 128) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    img = np.full((32, 32, 3), value, dtype=np.uint8)
    ok, buf = cv2.imencode(".png", img)
    assert ok
    path.write_bytes(buf.tobytes())
    return compute_file_sha256(path)


def _write_text(path: Path, text: str) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return compute_file_sha256(path)


def _build_fixture_dataset(tmp_path: Path) -> tuple[Path, Path, Path]:
    root = tmp_path / "dataset"
    train_img = root / "train" / "images" / "sample_1.png"
    train_lbl = root / "train" / "labels" / "sample_1.txt"
    val_img = root / "val" / "images" / "sample_2.png"
    val_lbl = root / "val" / "labels" / "sample_2.txt"
    test_img = root / "test" / "images" / "sample_3.png"

    t_img_sha = _write_valid_image(train_img, 10)
    t_lbl_sha = _write_text(train_lbl, "1 0.5 0.5 0.4 0.4\n")
    v_img_sha = _write_valid_image(val_img, 200)
    v_lbl_sha = _write_text(val_lbl, "")
    _write_valid_image(test_img, 90)

    manifest_path = tmp_path / "manifest.json"
    manifest_payload = {
        "rows": [
            {
                "split": "train",
                "image_path": "train/images/sample_1.png",
                "image_sha256": t_img_sha,
                "label_path": "train/labels/sample_1.txt",
                "label_sha256": t_lbl_sha,
                "bbox_count": 1,
                "source_group_id": "src_a",
                "scene_group_id": "sc_a",
            },
            {
                "split": "val",
                "image_path": "val/images/sample_2.png",
                "image_sha256": v_img_sha,
                "label_path": "val/labels/sample_2.txt",
                "label_sha256": v_lbl_sha,
                "bbox_count": 0,
                "source_group_id": "src_b",
                "scene_group_id": "sc_b",
            },
        ]
    }
    manifest_path.write_text(json.dumps(manifest_payload), encoding="utf-8")
    return manifest_path, root, root / "test" / "images"


# ---------------------------------------------------------------------------
# DATASET INTEGRITY & SPLIT LEAKAGE (15 tests)
# ---------------------------------------------------------------------------


def test_dataset_integrity_valid_fixture_passes(tmp_path: Path) -> None:
    manifest, root, test_dir = _build_fixture_dataset(tmp_path)
    res = verify_dfire_dataset_integrity(manifest, root)
    assert res["status"] == "PASS"
    assert res["checked_rows"] == 2
    assert res["issue_count"] == 0
    split_res = verify_splits_and_leakage(
        manifest, root, reserved_test_dir=test_dir, expected_reserved_test_count=1
    )
    assert split_res["status"] == "PASS"


def test_dataset_missing_image_fails(tmp_path: Path) -> None:
    manifest, root, _ = _build_fixture_dataset(tmp_path)
    (root / "train" / "images" / "sample_1.png").unlink()
    res = verify_dfire_dataset_integrity(manifest, root)
    assert res["status"] == "FAIL"
    assert res["issues"][0]["reason"] == "IMAGE_FILE_MISSING"


def test_dataset_missing_label_fails(tmp_path: Path) -> None:
    manifest, root, _ = _build_fixture_dataset(tmp_path)
    (root / "train" / "labels" / "sample_1.txt").unlink()
    res = verify_dfire_dataset_integrity(manifest, root)
    assert res["status"] == "FAIL"
    assert res["issues"][0]["reason"] == "LABEL_FILE_MISSING"


def test_dataset_image_sha_mismatch_fails(tmp_path: Path) -> None:
    manifest, root, _ = _build_fixture_dataset(tmp_path)
    _write_valid_image(root / "train" / "images" / "sample_1.png", 77)
    res = verify_dfire_dataset_integrity(manifest, root)
    assert res["status"] == "FAIL"
    assert res["issues"][0]["reason"] == "IMAGE_SHA256_MISMATCH"


def test_dataset_label_sha_mismatch_fails(tmp_path: Path) -> None:
    manifest, root, _ = _build_fixture_dataset(tmp_path)
    _write_text(root / "train" / "labels" / "sample_1.txt", "0 0.5 0.5 0.4 0.4\n")
    res = verify_dfire_dataset_integrity(manifest, root)
    assert res["status"] == "FAIL"
    assert res["issues"][0]["reason"] == "LABEL_SHA256_MISMATCH"


def test_dataset_missing_label_sha_in_manifest_fails(tmp_path: Path) -> None:
    manifest, root, _ = _build_fixture_dataset(tmp_path)
    data = json.loads(manifest.read_text(encoding="utf-8"))
    del data["rows"][0]["label_sha256"]
    manifest.write_text(json.dumps(data), encoding="utf-8")
    res = verify_dfire_dataset_integrity(manifest, root)
    assert res["status"] == "FAIL"
    assert res["missing_label_sha_in_manifest"] == 1


def test_dataset_corrupted_image_decode_fails(tmp_path: Path) -> None:
    manifest, root, _ = _build_fixture_dataset(tmp_path)
    img_path = root / "train" / "images" / "sample_1.png"
    img_path.write_bytes(b"not-an-image")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["rows"][0]["image_sha256"] = compute_file_sha256(img_path)
    manifest.write_text(json.dumps(data), encoding="utf-8")
    res = verify_dfire_dataset_integrity(manifest, root)
    assert res["status"] == "FAIL"
    assert res["issues"][0]["reason"] == "IMAGE_DECODE_FAILED"


def test_dataset_invalid_yolo_columns_fails(tmp_path: Path) -> None:
    manifest, root, _ = _build_fixture_dataset(tmp_path)
    lbl_path = root / "train" / "labels" / "sample_1.txt"
    new_sha = _write_text(lbl_path, "1 0.5 0.5 0.2\n")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["rows"][0]["label_sha256"] = new_sha
    manifest.write_text(json.dumps(data), encoding="utf-8")
    res = verify_dfire_dataset_integrity(manifest, root)
    assert res["status"] == "FAIL"
    assert "INVALID_YOLO_COLUMN_COUNT" in res["issues"][0]["reason"]


def test_dataset_invalid_class_id_fails(tmp_path: Path) -> None:
    manifest, root, _ = _build_fixture_dataset(tmp_path)
    lbl_path = root / "train" / "labels" / "sample_1.txt"
    new_sha = _write_text(lbl_path, "2 0.5 0.5 0.2 0.2\n")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["rows"][0]["label_sha256"] = new_sha
    manifest.write_text(json.dumps(data), encoding="utf-8")
    res = verify_dfire_dataset_integrity(manifest, root)
    assert res["status"] == "FAIL"
    assert "INVALID_CLASS_ID_2" in res["issues"][0]["reason"]


def test_dataset_nan_bbox_fails(tmp_path: Path) -> None:
    manifest, root, _ = _build_fixture_dataset(tmp_path)
    lbl_path = root / "train" / "labels" / "sample_1.txt"
    new_sha = _write_text(lbl_path, "0 nan 0.5 0.2 0.2\n")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["rows"][0]["label_sha256"] = new_sha
    manifest.write_text(json.dumps(data), encoding="utf-8")
    res = verify_dfire_dataset_integrity(manifest, root)
    assert res["status"] == "FAIL"
    assert "NAN_OR_INF_BBOX" in res["issues"][0]["reason"]


def test_dataset_bbox_out_of_image_fails(tmp_path: Path) -> None:
    manifest, root, _ = _build_fixture_dataset(tmp_path)
    lbl_path = root / "train" / "labels" / "sample_1.txt"
    new_sha = _write_text(lbl_path, "1 0.9 0.5 0.4 0.2\n")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["rows"][0]["label_sha256"] = new_sha
    manifest.write_text(json.dumps(data), encoding="utf-8")
    res = verify_dfire_dataset_integrity(manifest, root)
    assert res["status"] == "FAIL"
    assert "BBOX_X_EXTENT_OUT_OF_IMAGE" in res["issues"][0]["reason"]


def test_dataset_negative_contract_violation_fails(tmp_path: Path) -> None:
    manifest, root, _ = _build_fixture_dataset(tmp_path)
    lbl_path = root / "val" / "labels" / "sample_2.txt"
    new_sha = _write_text(lbl_path, "1 0.5 0.5 0.2 0.2\n")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["rows"][1]["label_sha256"] = new_sha
    manifest.write_text(json.dumps(data), encoding="utf-8")
    res = verify_dfire_dataset_integrity(manifest, root)
    assert res["status"] == "FAIL"
    assert res["issues"][0]["reason"] == "NON_EMPTY_LABEL_FOR_NEGATIVE_CONTRACT"


def test_dataset_path_traversal_fails(tmp_path: Path) -> None:
    manifest, root, _ = _build_fixture_dataset(tmp_path)
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["rows"][0]["image_path"] = "../outside.png"
    manifest.write_text(json.dumps(data), encoding="utf-8")
    res = verify_dfire_dataset_integrity(manifest, root)
    assert res["status"] == "FAIL"
    assert res["issues"][0]["reason"] == "IMAGE_PATH_OUTSIDE_DATASET_ROOT"


def test_split_physical_sha_overlap_fails(tmp_path: Path) -> None:
    manifest, root, test_dir = _build_fixture_dataset(tmp_path)
    # Overwrite val image with identical bytes as train image
    dup_sha = _write_valid_image(root / "val" / "images" / "sample_2.png", 10)
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["rows"][1]["image_sha256"] = dup_sha
    manifest.write_text(json.dumps(data), encoding="utf-8")
    res = verify_splits_and_leakage(
        manifest, root, reserved_test_dir=test_dir, expected_reserved_test_count=1
    )
    assert res["status"] == "FAIL"
    assert res["train_val_sha_overlap"] == 1


def test_split_missing_reserved_test_fails(tmp_path: Path) -> None:
    manifest, root, _ = _build_fixture_dataset(tmp_path)
    res = verify_splits_and_leakage(
        manifest, root, reserved_test_dir=tmp_path / "nonexistent", expected_reserved_test_count=1
    )
    assert res["status"] == "FAIL"
    assert res["reserved_test_membership_verified"] is False


# ---------------------------------------------------------------------------
# CHECKPOINT PROVENANCE (6 tests)
# ---------------------------------------------------------------------------


def test_parent_missing_file_blocked(tmp_path: Path) -> None:
    res = verify_parent_checkpoint("yolov8n", tmp_path / "missing.pt")
    assert res["status"] == "BLOCKED_PARENT_PROVENANCE"
    assert res["reason"] == "PARENT_CHECKPOINT_FILE_MISSING"


def test_parent_unknown_key_blocked(tmp_path: Path) -> None:
    res = verify_parent_checkpoint("yolov99", tmp_path / "any.pt")
    assert res["status"] == "BLOCKED_PARENT_PROVENANCE"


def test_parent_legacy_best_pt_forbidden(tmp_path: Path) -> None:
    ckpt = tmp_path / "best.pt"
    ckpt.write_bytes(b"legacy-best")
    with patch(
        "src.dfire_training_readiness.compute_file_sha256",
        return_value=LEGACY_DEMO_CHECKPOINT_SHA256,
    ):
        res = verify_parent_checkpoint("yolov8n", ckpt)
    assert res["status"] == "BLOCKED_PARENT_PROVENANCE"
    assert res["reason"] == "FORBIDDEN_LEGACY_BEST_PT_USED_AS_PARENT"


def test_parent_hash_mismatch_blocked(tmp_path: Path) -> None:
    ckpt = tmp_path / "yolov8n.pt"
    ckpt.write_bytes(b"corrupted")
    res = verify_parent_checkpoint("yolov8n", ckpt)
    assert res["status"] == "BLOCKED_PARENT_PROVENANCE"
    assert res["reason"] == "PARENT_HASH_OR_SIZE_MISMATCH"


def test_parent_yolov8n_verified_with_registry_fixture(tmp_path: Path) -> None:
    ckpt = tmp_path / "yolov8n.pt"
    ckpt.write_bytes(b"official-v8n")
    reg = {
        "yolov8n": {
            "architecture": "YOLOv8n",
            "official_release_tag": "v8.3.0",
            "asset_url": "https://example.com/yolov8n.pt",
            "source_repository": "https://github.com/ultralytics/ultralytics",
            "license": "AGPL-3.0",
            "expected_size_bytes": ckpt.stat().st_size,
            "expected_sha256": compute_file_sha256(ckpt),
            "expected_parent_classes": 80,
        }
    }
    res = verify_parent_checkpoint("yolov8n", ckpt, provenance_registry=reg)
    assert res["status"] == "VERIFIED_OFFICIAL_PARENT"
    assert res["license"] == "AGPL-3.0"


def test_parent_yolo11n_verified_with_registry_fixture(tmp_path: Path) -> None:
    ckpt = tmp_path / "yolo11n.pt"
    ckpt.write_bytes(b"official-11n")
    reg = {
        "yolo11n": {
            "architecture": "YOLO11n",
            "official_release_tag": "v8.3.0",
            "asset_url": "https://example.com/yolo11n.pt",
            "source_repository": "https://github.com/ultralytics/ultralytics",
            "license": "AGPL-3.0",
            "expected_size_bytes": ckpt.stat().st_size,
            "expected_sha256": compute_file_sha256(ckpt),
            "expected_parent_classes": 80,
        }
    }
    res = verify_parent_checkpoint("yolo11n", ckpt, provenance_registry=reg)
    assert res["status"] == "VERIFIED_OFFICIAL_PARENT"


# ---------------------------------------------------------------------------
# EXECUTION GUARD (6 tests)
# ---------------------------------------------------------------------------


def test_guard_dry_run_default() -> None:
    res = verify_execution_guard(execute=False, approval_path=None, preflight_passed=True)
    assert res["authorized"] is False
    assert res["mode"] == "DRY_RUN"


def test_guard_execute_without_approval_blocked() -> None:
    res = verify_execution_guard(execute=True, approval_path=None, preflight_passed=True)
    assert res["authorized"] is False
    assert res["reason"] == "APPROVAL_FILE_MISSING"


def test_guard_execute_with_failed_preflight_blocked(tmp_path: Path) -> None:
    app = tmp_path / "approval.json"
    app.write_text(json.dumps({"status": "APPROVED", "training_authorized": True}), encoding="utf-8")
    res = verify_execution_guard(execute=True, approval_path=app, preflight_passed=False)
    assert res["authorized"] is False
    assert res["reason"] == "PREFLIGHT_FAILED"


def test_guard_execute_with_pending_approval_blocked(tmp_path: Path) -> None:
    app = tmp_path / "approval.json"
    app.write_text(json.dumps({"status": "PENDING", "training_authorized": False}), encoding="utf-8")
    res = verify_execution_guard(execute=True, approval_path=app, preflight_passed=True)
    assert res["authorized"] is False
    assert res["reason"] == "TRAINING_NOT_AUTHORIZED_IN_APPROVAL"


def test_guard_execute_with_config_sha_mismatch_blocked(tmp_path: Path) -> None:
    app = tmp_path / "approval.json"
    app.write_text(
        json.dumps(
            {
                "status": "APPROVED",
                "training_authorized": True,
                "approved_by": "supervisor",
                "approved_at_utc": "2026-12-10T00:00:00Z",
                "scope": "dfire",
                "config_sha256": "wrong",
            }
        ),
        encoding="utf-8",
    )
    res = verify_execution_guard(
        execute=True, approval_path=app, preflight_passed=True, expected_config_sha256="expected"
    )
    assert res["authorized"] is False
    assert res["reason"] == "APPROVAL_CONFIG_SHA256_MISMATCH"


def test_guard_execute_with_valid_approval_authorized(tmp_path: Path) -> None:
    app = tmp_path / "approval.json"
    app.write_text(
        json.dumps(
            {
                "status": "APPROVED",
                "training_authorized": True,
                "approved_by": "supervisor",
                "approved_at_utc": "2026-12-10T00:00:00Z",
                "scope": "dfire",
                "config_sha256": "expected",
            }
        ),
        encoding="utf-8",
    )
    res = verify_execution_guard(
        execute=True, approval_path=app, preflight_passed=True, expected_config_sha256="expected"
    )
    assert res["authorized"] is True
    assert res["mode"] == "AUTHORIZED"


# ---------------------------------------------------------------------------
# ARTIFACT STORAGE & RESUME VALIDATION (8 tests)
# ---------------------------------------------------------------------------


def test_persistent_layout_created_with_all_subdirs(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("TEMP", str(tmp_path / "sys_temp"))
    monkeypatch.setenv("TMP", str(tmp_path / "sys_temp"))
    layout = create_persistent_run_layout(tmp_path / "artifacts", run_id="run_001")
    for key in ("run_root", "config", "checkpoints", "logs", "manifests", "receipts", "results"):
        assert layout[key].is_dir()


def test_persistent_layout_rejects_temp_dir(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("TEMP", str(tmp_path))
    with pytest.raises(ValueError, match="cannot live inside TEMP"):
        create_persistent_run_layout(tmp_path / "inside_temp", run_id="run_001")


def test_persistent_layout_rejects_duplicate_run_id(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("TEMP", str(tmp_path / "sys_temp"))
    monkeypatch.setenv("TMP", str(tmp_path / "sys_temp"))
    create_persistent_run_layout(tmp_path / "artifacts", run_id="run_001")
    with pytest.raises(FileExistsError):
        create_persistent_run_layout(tmp_path / "artifacts", run_id="run_001")


def test_atomic_write_json_persists_valid_json(tmp_path: Path) -> None:
    out = tmp_path / "nested" / "receipt.json"
    atomic_write_json(out, {"ok": True, "count": 3})
    assert json.loads(out.read_text(encoding="utf-8")) == {"ok": True, "count": 3}


def test_resume_valid_interrupted_state(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("TEMP", str(tmp_path / "sys_temp"))
    monkeypatch.setenv("TMP", str(tmp_path / "sys_temp"))
    layout = create_persistent_run_layout(tmp_path / "artifacts", run_id="run_res")
    ckpt = layout["checkpoints"] / "last.pt"
    ckpt.write_bytes(b"ckpt-bytes")
    atomic_write_json(
        layout["receipts"] / "run_state.json",
        {
            "state": "INTERRUPTED",
            "last_epoch": 12,
            "last_checkpoint_path": str(ckpt),
            "last_checkpoint_sha256": compute_file_sha256(ckpt),
        },
    )
    res = validate_resume_request(layout["run_root"])
    assert res["can_resume"] is True
    assert res["last_epoch"] == 12


def test_resume_rejects_completed_state(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("TEMP", str(tmp_path / "sys_temp"))
    monkeypatch.setenv("TMP", str(tmp_path / "sys_temp"))
    layout = create_persistent_run_layout(tmp_path / "artifacts", run_id="run_done")
    atomic_write_json(layout["receipts"] / "run_state.json", {"state": "COMPLETED"})
    res = validate_resume_request(layout["run_root"])
    assert res["can_resume"] is False
    assert res["reason"] == "STATE_COMPLETED_NOT_RESUMABLE"


def test_resume_rejects_missing_checkpoint(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("TEMP", str(tmp_path / "sys_temp"))
    monkeypatch.setenv("TMP", str(tmp_path / "sys_temp"))
    layout = create_persistent_run_layout(tmp_path / "artifacts", run_id="run_miss")
    atomic_write_json(
        layout["receipts"] / "run_state.json",
        {
            "state": "INTERRUPTED",
            "last_checkpoint_path": str(layout["checkpoints"] / "missing.pt"),
            "last_checkpoint_sha256": "abc",
        },
    )
    res = validate_resume_request(layout["run_root"])
    assert res["can_resume"] is False
    assert res["reason"] == "LAST_CHECKPOINT_FILE_MISSING"


def test_resume_rejects_checkpoint_sha_mismatch(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("TEMP", str(tmp_path / "sys_temp"))
    monkeypatch.setenv("TMP", str(tmp_path / "sys_temp"))
    layout = create_persistent_run_layout(tmp_path / "artifacts", run_id="run_badsha")
    ckpt = layout["checkpoints"] / "last.pt"
    ckpt.write_bytes(b"ckpt-bytes")
    atomic_write_json(
        layout["receipts"] / "run_state.json",
        {
            "state": "FAILED",
            "last_checkpoint_path": str(ckpt),
            "last_checkpoint_sha256": "deadbeef",
        },
    )
    res = validate_resume_request(layout["run_root"])
    assert res["can_resume"] is False
    assert res["reason"] == "LAST_CHECKPOINT_SHA256_MISMATCH"


# ---------------------------------------------------------------------------
# ENVIRONMENT & RESOURCE ESTIMATION (3 tests)
# ---------------------------------------------------------------------------


def test_environment_surfaces_pip_check_failure(tmp_path: Path) -> None:
    req = tmp_path / "requirements-training.txt"
    req.write_text("numpy>=1.24.0,<2.0.0\n", encoding="utf-8")
    fake_proc = SimpleNamespace(returncode=1, stdout="pkg A requires pkg B", stderr="")
    with patch("src.dfire_training_readiness.subprocess.run", return_value=fake_proc):
        res = collect_environment_readiness(requirements_training_path=req)
    assert res["pip_check_exit_code"] == 1
    assert res["status"] == "WARN_DEPENDENCY_MISMATCH"


def test_environment_reports_pass_when_clean(tmp_path: Path) -> None:
    fake_proc = SimpleNamespace(returncode=0, stdout="No broken requirements found.", stderr="")
    with patch("src.dfire_training_readiness.subprocess.run", return_value=fake_proc):
        res = collect_environment_readiness(requirements_training_path=None)
    assert res["pip_check_exit_code"] == 0
    assert res["status"] == "PASS"


def test_estimate_matrix_resources_counts_312_checkpoints(tmp_path: Path) -> None:
    res = estimate_matrix_resources(artifacts_root=tmp_path)
    assert res["num_runs"] == 6
    assert res["total_checkpoints"] == 312
    assert res["historical_pilot_reference"]["status"] == "PILOT_ARTIFACT_NOT_RECOVERABLE"


# ---------------------------------------------------------------------------
# METRICS PARSING & SEED AGGREGATION (5 tests)
# ---------------------------------------------------------------------------


def test_parse_ultralytics_results_csv_picks_best_map50(tmp_path: Path) -> None:
    csv_path = tmp_path / "results.csv"
    csv_path.write_text(
        "epoch, metrics/precision(B), metrics/recall(B), metrics/mAP50(B), metrics/mAP50-95(B)\n"
        "1, 0.50, 0.40, 0.45, 0.20\n"
        "2, 0.80, 0.70, 0.78, 0.42\n"
        "3, 0.79, 0.69, 0.76, 0.41\n",
        encoding="utf-8",
    )
    parsed = parse_ultralytics_results_csv(csv_path)
    assert parsed["best_epoch"] == 2.0
    assert parsed["map50"] == pytest.approx(0.78)


def test_parse_ultralytics_results_csv_empty_raises(tmp_path: Path) -> None:
    csv_path = tmp_path / "results.csv"
    csv_path.write_text("epoch,metrics/mAP50(B)\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Empty results CSV"):
        parse_ultralytics_results_csv(csv_path)


def test_aggregate_seed_metrics_three_seeds() -> None:
    summary = aggregate_seed_metrics(
        [
            {"precision": 0.80, "recall": 0.70, "map50": 0.76, "map50_95": 0.40},
            {"precision": 0.82, "recall": 0.72, "map50": 0.78, "map50_95": 0.42},
            {"precision": 0.84, "recall": 0.74, "map50": 0.80, "map50_95": 0.44},
        ]
    )
    assert summary["map50"]["mean"] == pytest.approx(0.78)
    assert summary["map50"]["std"] == pytest.approx(0.02)
    assert summary["map50"]["n"] == 3


def test_aggregate_seed_metrics_single_seed_zero_std() -> None:
    summary = aggregate_seed_metrics(
        [{"precision": 0.8, "recall": 0.7, "map50": 0.75, "map50_95": 0.4}]
    )
    assert summary["map50"]["std"] == 0.0


def test_aggregate_seed_metrics_empty_raises() -> None:
    with pytest.raises(ValueError, match="cannot be empty"):
        aggregate_seed_metrics([])
