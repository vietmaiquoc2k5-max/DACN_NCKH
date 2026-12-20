"""Unit & regression tests for D-Fire training readiness V1.1 (Task 12).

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

from scripts.train_dfire_official import build_arg_parser, main as launcher_main, run_preflight
from src.dfire_training_readiness import (
    EXPECTED_APPROVAL_SCOPE,
    LEGACY_DEMO_CHECKPOINT_SHA256,
    aggregate_seed_metrics,
    atomic_write_json,
    build_working_copy_dataset_yaml,
    collect_environment_readiness,
    compute_file_sha256,
    create_persistent_run_layout,
    estimate_matrix_resources,
    parse_ultralytics_results_csv,
    prepare_isolated_training_working_copy,
    run_mock_execution_pipeline,
    screen_cross_split_near_duplicates,
    validate_resume_request,
    validate_training_config,
    verify_dfire_dataset_integrity,
    verify_execution_guard,
    verify_parent_checkpoint,
    verify_pre_execution_drift,
    verify_reserved_test_membership,
    verify_splits_and_leakage,
    verify_working_copy_isolation,
)


def _write_valid_image(path: Path, value: int = 128) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed=value)
    img = rng.integers(0, 256, size=(32, 32, 3), dtype=np.uint8)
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
    test_lbl = root / "test" / "labels" / "sample_3.txt"

    t_img_sha = _write_valid_image(train_img, 10)
    t_lbl_sha = _write_text(train_lbl, "1 0.5 0.5 0.4 0.4\n")
    v_img_sha = _write_valid_image(val_img, 200)
    v_lbl_sha = _write_text(val_lbl, "")
    test_img_sha = _write_valid_image(test_img, 90)
    test_lbl_sha = _write_text(test_lbl, "")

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

    test_manifest_path = tmp_path / "test_manifest.json"
    test_manifest_path.write_text(
        json.dumps(
            {
                "expected_count": 1,
                "author_list_sha256": "abc",
                "rows": [
                    {
                        "filename": "sample_3.png",
                        "image_sha256": test_img_sha,
                        "label_filename": "sample_3.txt",
                        "label_sha256": test_lbl_sha,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    return manifest_path, root, test_manifest_path


def _valid_approval_payload() -> dict[str, object]:
    return {
        "status": "APPROVED",
        "training_authorized": True,
        "approved_by": "supervisor",
        "approved_at_utc": "2026-12-10T00:00:00+00:00",
        "human_approval_ref": "SUP-APPROVAL-20261210",
        "scope": EXPECTED_APPROVAL_SCOPE,
        "config_sha256": "expected_cfg",
        "effective_config_sha256": "expected_eff_cfg",
        "manifest_sha256": "expected_man",
        "reserved_test_manifest_sha256": "expected_test_man",
        "parent_sha256": {"yolov8n": "v8", "yolo11n": "v11"},
        "tested_source_sha": "src_sha",
        "env_lock_sha256": "env_sha",
        "artifacts_root": "D:/workspace/FIREWATCH_TRAINING_ARTIFACTS",
    }


# ---------------------------------------------------------------------------
# DATASET INTEGRITY, MANIFEST LOCK & RESERVED TEST (20 tests)
# ---------------------------------------------------------------------------


def test_dataset_integrity_valid_fixture_passes(tmp_path: Path) -> None:
    manifest, root, test_manifest = _build_fixture_dataset(tmp_path)
    res = verify_dfire_dataset_integrity(
        manifest, root, expected_manifest_sha256=compute_file_sha256(manifest)
    )
    assert res["status"] == "PASS"
    assert res["checked_rows"] == 2
    assert res["total_issue_count"] == 0
    split_res = verify_splits_and_leakage(
        manifest,
        root,
        reserved_test_dir=root / "test" / "images",
        expected_reserved_test_count=1,
        reserved_test_manifest_path=test_manifest,
        expected_reserved_test_manifest_sha256=compute_file_sha256(test_manifest),
    )
    assert split_res["status"] == "PASS"


def test_changed_manifest_sha_blocks_integrity(tmp_path: Path) -> None:
    manifest, root, _ = _build_fixture_dataset(tmp_path)
    res = verify_dfire_dataset_integrity(
        manifest, root, expected_manifest_sha256="deadbeef"
    )
    assert res["status"] == "FAIL"
    assert res["manifest_lock_status"] == "MANIFEST_SHA256_MISMATCH"


def test_empty_split_rejected(tmp_path: Path) -> None:
    manifest, root, _ = _build_fixture_dataset(tmp_path)
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["rows"] = [r for r in data["rows"] if r["split"] == "train"]
    manifest.write_text(json.dumps(data), encoding="utf-8")
    res = verify_dfire_dataset_integrity(manifest, root)
    assert res["status"] == "FAIL"
    assert any("EMPTY_SPLITS" in e for e in res["schema_errors"])


def test_max_issues_truncation_does_not_hide_total_count(tmp_path: Path) -> None:
    manifest, root, _ = _build_fixture_dataset(tmp_path)
    (root / "train" / "images" / "sample_1.png").unlink()
    (root / "val" / "images" / "sample_2.png").unlink()
    res = verify_dfire_dataset_integrity(manifest, root, max_issues_recorded=1)
    assert res["status"] == "FAIL"
    assert res["recorded_issues_count"] == 1
    assert res["total_issue_count"] == 2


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
    manifest, root, test_manifest = _build_fixture_dataset(tmp_path)
    dup_sha = _write_valid_image(root / "val" / "images" / "sample_2.png", 10)
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["rows"][1]["image_sha256"] = dup_sha
    manifest.write_text(json.dumps(data), encoding="utf-8")
    res = verify_splits_and_leakage(
        manifest,
        root,
        reserved_test_dir=root / "test" / "images",
        expected_reserved_test_count=1,
        reserved_test_manifest_path=test_manifest,
    )
    assert res["status"] == "FAIL"
    assert res["train_val_sha_overlap"] == 1


def test_reserved_test_same_count_wrong_membership_rejected(tmp_path: Path) -> None:
    _, root, test_manifest = _build_fixture_dataset(tmp_path)
    (root / "test" / "images" / "sample_3.png").unlink()
    _write_valid_image(root / "test" / "images" / "impostor_3.png", 90)
    res = verify_reserved_test_membership(test_manifest, root)
    assert res["status"] == "FAIL"
    assert res["missing_files_count"] == 1
    assert res["unexpected_files_count"] == 1
    assert res["reserved_test_membership_verified"] is False


def test_reserved_test_missing_hash_rejected(tmp_path: Path) -> None:
    _, root, test_manifest = _build_fixture_dataset(tmp_path)
    data = json.loads(test_manifest.read_text(encoding="utf-8"))
    del data["rows"][0]["image_sha256"]
    test_manifest.write_text(json.dumps(data), encoding="utf-8")
    res = verify_reserved_test_membership(test_manifest, root)
    assert res["status"] == "FAIL"
    assert res["missing_hashes_in_manifest"] == 1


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
# EXECUTION GUARD, PREFLIGHT GATE & CLI MODES (12 tests)
# ---------------------------------------------------------------------------


def test_guard_dry_run_default() -> None:
    res = verify_execution_guard(execute=False, approval_path=None, preflight_passed=True)
    assert res["authorized"] is False
    assert res["mode"] == "DRY_RUN"


def test_guard_execute_without_approval_blocked() -> None:
    res = verify_execution_guard(
        execute=True,
        approval_path=None,
        preflight_passed=True,
        expected_config_sha256="expected_cfg",
        expected_effective_config_sha256="expected_eff_cfg",
        expected_manifest_sha256="expected_man",
        expected_reserved_test_manifest_sha256="expected_test_man",
        expected_parent_sha256={"yolov8n": "v8", "yolo11n": "v11"},
        expected_source_sha="src_sha",
        expected_env_lock_sha256="env_sha",
        expected_artifacts_root="D:/workspace/FIREWATCH_TRAINING_ARTIFACTS",
    )
    assert res["authorized"] is False
    assert res["reason"] == "APPROVAL_FILE_MISSING"


def test_guard_execute_with_failed_preflight_blocked(tmp_path: Path) -> None:
    app = tmp_path / "approval.json"
    app.write_text(json.dumps(_valid_approval_payload()), encoding="utf-8")
    res = verify_execution_guard(execute=True, approval_path=app, preflight_passed=False)
    assert res["authorized"] is False
    assert res["reason"] == "PREFLIGHT_FAILED"


def test_guard_execute_with_pending_approval_blocked(tmp_path: Path) -> None:
    app = tmp_path / "approval.json"
    app.write_text(json.dumps({"status": "PENDING", "training_authorized": False}), encoding="utf-8")
    res = verify_execution_guard(
        execute=True,
        approval_path=app,
        preflight_passed=True,
        expected_config_sha256="expected_cfg",
        expected_effective_config_sha256="expected_eff_cfg",
        expected_manifest_sha256="expected_man",
        expected_reserved_test_manifest_sha256="expected_test_man",
        expected_parent_sha256={"yolov8n": "v8", "yolo11n": "v11"},
        expected_source_sha="src_sha",
        expected_env_lock_sha256="env_sha",
        expected_artifacts_root="D:/workspace/FIREWATCH_TRAINING_ARTIFACTS",
    )
    assert res["authorized"] is False
    assert res["reason"] == "TRAINING_NOT_AUTHORIZED_IN_APPROVAL"


def test_guard_wrong_scope_rejected(tmp_path: Path) -> None:
    payload = _valid_approval_payload()
    payload["scope"] = "wrong_scope"
    app = tmp_path / "approval.json"
    app.write_text(json.dumps(payload), encoding="utf-8")
    res = verify_execution_guard(
        execute=True,
        approval_path=app,
        preflight_passed=True,
        expected_config_sha256="expected_cfg",
        expected_effective_config_sha256="expected_eff_cfg",
        expected_manifest_sha256="expected_man",
        expected_reserved_test_manifest_sha256="expected_test_man",
        expected_parent_sha256={"yolov8n": "v8", "yolo11n": "v11"},
        expected_source_sha="src_sha",
        expected_env_lock_sha256="env_sha",
        expected_artifacts_root="D:/workspace/FIREWATCH_TRAINING_ARTIFACTS",
    )
    assert res["authorized"] is False
    assert res["reason"] == "APPROVAL_SCOPE_MISMATCH"


def test_guard_manifest_parent_source_mismatch_rejected(tmp_path: Path) -> None:
    payload = _valid_approval_payload()
    app = tmp_path / "approval.json"
    app.write_text(json.dumps(payload), encoding="utf-8")
    assert verify_execution_guard(
        execute=True,
        approval_path=app,
        preflight_passed=True,
        expected_config_sha256="expected_cfg",
        expected_effective_config_sha256="expected_eff_cfg",
        expected_manifest_sha256="other",
        expected_reserved_test_manifest_sha256="expected_test_man",
        expected_parent_sha256={"yolov8n": "v8", "yolo11n": "v11"},
        expected_source_sha="src_sha",
        expected_env_lock_sha256="env_sha",
        expected_artifacts_root="D:/workspace/FIREWATCH_TRAINING_ARTIFACTS",
    )["reason"] == "APPROVAL_MANIFEST_SHA256_MISMATCH"
    assert verify_execution_guard(
        execute=True,
        approval_path=app,
        preflight_passed=True,
        expected_config_sha256="expected_cfg",
        expected_effective_config_sha256="expected_eff_cfg",
        expected_manifest_sha256="expected_man",
        expected_reserved_test_manifest_sha256="expected_test_man",
        expected_parent_sha256={"yolov8n": "bad"},
        expected_source_sha="src_sha",
        expected_env_lock_sha256="env_sha",
        expected_artifacts_root="D:/workspace/FIREWATCH_TRAINING_ARTIFACTS",
    )["reason"] == "APPROVAL_PARENT_SHA256_MISMATCH"
    assert verify_execution_guard(
        execute=True,
        approval_path=app,
        preflight_passed=True,
        expected_config_sha256="expected_cfg",
        expected_effective_config_sha256="expected_eff_cfg",
        expected_manifest_sha256="expected_man",
        expected_reserved_test_manifest_sha256="expected_test_man",
        expected_parent_sha256={"yolov8n": "v8", "yolo11n": "v11"},
        expected_source_sha="other",
        expected_env_lock_sha256="env_sha",
        expected_artifacts_root="D:/workspace/FIREWATCH_TRAINING_ARTIFACTS",
    )["reason"] == "APPROVAL_TESTED_SOURCE_SHA_MISMATCH"


def test_guard_execute_with_valid_approval_authorized(tmp_path: Path) -> None:
    app = tmp_path / "approval.json"
    app.write_text(json.dumps(_valid_approval_payload()), encoding="utf-8")
    res = verify_execution_guard(
        execute=True,
        approval_path=app,
        preflight_passed=True,
        expected_config_sha256="expected_cfg",
        expected_effective_config_sha256="expected_eff_cfg",
        expected_manifest_sha256="expected_man",
        expected_reserved_test_manifest_sha256="expected_test_man",
        expected_parent_sha256={"yolov8n": "v8", "yolo11n": "v11"},
        expected_source_sha="src_sha",
        expected_env_lock_sha256="env_sha",
        expected_artifacts_root="D:/workspace/FIREWATCH_TRAINING_ARTIFACTS",
    )
    assert res["authorized"] is True
    assert res["mode"] == "AUTHORIZED"


def test_conflicting_cli_modes_rejected() -> None:
    parser = build_arg_parser()
    with pytest.raises(SystemExit):
        parser.parse_args(["--dry-run", "--execute"])


def test_env_fail_or_cuda_unavailable_blocks_preflight(tmp_path: Path) -> None:
    cfg_path = tmp_path / "cfg.yaml"
    cfg_path.write_text(
        "manifest_path: m.json\ndataset_root: d\nreserved_test_dir: t\nartifacts_root: D:/artifacts\n"
        "training_hyperparameters:\n  epochs: 50\n  batch: 8\n  imgsz: 640\n  seeds: [42]\n"
        "models:\n  yolov8n:\n    architecture: YOLOv8n\n    parent_path: p.pt\n",
        encoding="utf-8",
    )
    with patch("scripts.train_dfire_official.verify_dfire_dataset_integrity", return_value={"status": "PASS", "manifest_sha256": "x"}), \
         patch("scripts.train_dfire_official.verify_splits_and_leakage", return_value={"status": "PASS"}), \
         patch("scripts.train_dfire_official.verify_parent_checkpoint", return_value={"status": "VERIFIED_OFFICIAL_PARENT"}), \
         patch("scripts.train_dfire_official.estimate_matrix_resources", return_value={"disk_sufficient": True}), \
         patch("scripts.train_dfire_official.collect_environment_readiness", return_value={"status": "FAIL", "cuda": {"available": True}}):
        res = run_preflight(cfg_path, verify_decode=True)
    assert res["preflight_passed"] is False

    with patch("scripts.train_dfire_official.verify_dfire_dataset_integrity", return_value={"status": "PASS", "manifest_sha256": "x"}), \
         patch("scripts.train_dfire_official.verify_splits_and_leakage", return_value={"status": "PASS"}), \
         patch("scripts.train_dfire_official.verify_parent_checkpoint", return_value={"status": "VERIFIED_OFFICIAL_PARENT"}), \
         patch("scripts.train_dfire_official.estimate_matrix_resources", return_value={"disk_sufficient": True}), \
         patch("scripts.train_dfire_official.collect_environment_readiness", return_value={"status": "PASS", "cuda": {"available": False}}):
        res_no_cuda = run_preflight(cfg_path, verify_decode=True)
    assert res_no_cuda["preflight_passed"] is False


def test_skip_image_decode_cannot_pass_official_preflight(tmp_path: Path) -> None:
    cfg_path = tmp_path / "cfg.yaml"
    cfg_path.write_text(
        "manifest_path: m.json\ndataset_root: d\nreserved_test_dir: t\nartifacts_root: D:/artifacts\n"
        "training_hyperparameters:\n  epochs: 50\n  batch: 8\n  imgsz: 640\n  seeds: [42]\n"
        "models:\n  yolov8n:\n    architecture: YOLOv8n\n    parent_path: p.pt\n",
        encoding="utf-8",
    )
    with patch("scripts.train_dfire_official.verify_dfire_dataset_integrity", return_value={"status": "PASS", "manifest_sha256": "x"}), \
         patch("scripts.train_dfire_official.verify_splits_and_leakage", return_value={"status": "PASS"}), \
         patch("scripts.train_dfire_official.verify_parent_checkpoint", return_value={"status": "VERIFIED_OFFICIAL_PARENT"}), \
         patch("scripts.train_dfire_official.estimate_matrix_resources", return_value={"disk_sufficient": True}), \
         patch("scripts.train_dfire_official.collect_environment_readiness", return_value={"status": "PASS", "cuda": {"available": True}}):
        res = run_preflight(cfg_path, verify_decode=False)
    assert res["official_preflight_mode"] == "DIAGNOSTIC_ONLY"
    assert res["preflight_passed"] is False


def test_validate_training_config_rejects_empty_models_and_seeds() -> None:
    res = validate_training_config({"models": {}, "training_hyperparameters": {"seeds": []}})
    assert res["status"] == "FAIL"
    assert "EMPTY_OR_MISSING_MODELS" in res["errors"]
    assert "EMPTY_OR_MISSING_SEEDS" in res["errors"]


def test_default_launcher_dry_run_never_trains(tmp_path: Path) -> None:
    cfg_path = tmp_path / "cfg.yaml"
    cfg_path.write_text(
        "manifest_path: m.json\ndataset_root: d\nreserved_test_dir: t\nartifacts_root: D:/artifacts\n"
        "training_hyperparameters:\n  epochs: 50\n  batch: 8\n  imgsz: 640\n  seeds: [42]\n"
        "models:\n  yolov8n:\n    architecture: YOLOv8n\n    parent_path: p.pt\n",
        encoding="utf-8",
    )
    out = tmp_path / "receipt.json"
    with patch("scripts.train_dfire_official.verify_dfire_dataset_integrity", return_value={"status": "PASS", "manifest_sha256": "x"}), \
         patch("scripts.train_dfire_official.verify_splits_and_leakage", return_value={"status": "PASS", "near_duplicate_screening": {"executed": True, "pending_human_review_count": 0}}), \
         patch("scripts.train_dfire_official.verify_parent_checkpoint", return_value={"status": "VERIFIED_OFFICIAL_PARENT"}), \
         patch("scripts.train_dfire_official.estimate_matrix_resources", return_value={"disk_sufficient": True}), \
         patch("scripts.train_dfire_official.collect_environment_readiness", return_value={"status": "PASS", "cuda": {"available": True}}), \
         patch("scripts.train_dfire_official.verify_pre_execution_drift", return_value={"drift_detected": False, "drifts": []}):
        rc = launcher_main(["--config", str(cfg_path), "--output", str(out)])
    assert rc == 0
    saved = json.loads(out.read_text(encoding="utf-8"))
    assert saved["training_executed"] is False
    assert saved["official_training_runs_started"] == 0


# ---------------------------------------------------------------------------
# ARTIFACT STORAGE & RESUME VALIDATION (12 tests)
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


def test_persistent_layout_rejects_path_traversal(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("TEMP", str(tmp_path / "sys_temp"))
    with pytest.raises(ValueError, match="path traversal"):
        create_persistent_run_layout(tmp_path / "artifacts", run_id="../escape")


def test_persistent_layout_rejects_duplicate_run_id(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("TEMP", str(tmp_path / "sys_temp"))
    monkeypatch.setenv("TMP", str(tmp_path / "sys_temp"))
    create_persistent_run_layout(tmp_path / "artifacts", run_id="run_001")
    with pytest.raises(FileExistsError):
        create_persistent_run_layout(tmp_path / "artifacts", run_id="run_001")


def test_atomic_write_json_persists_and_handles_disk_full(tmp_path: Path) -> None:
    out = tmp_path / "nested" / "receipt.json"
    atomic_write_json(out, {"ok": True, "count": 3})
    assert json.loads(out.read_text(encoding="utf-8")) == {"ok": True, "count": 3}
    with patch.object(Path, "write_text", side_effect=OSError("No space left on device")):
        with pytest.raises(OSError, match="No space left"):
            atomic_write_json(out, {"ok": False})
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
            "run_id": "run_res",
            "state": "INTERRUPTED",
            "architecture": "YOLOv8n",
            "seed": 42,
            "config_sha256": "cfg",
            "parent_sha256": "par",
            "manifest_sha256": "man",
            "env_lock_sha256": "env",
            "optimizer_state_present": True,
            "last_epoch": 12,
            "last_checkpoint_path": str(ckpt),
            "last_checkpoint_sha256": compute_file_sha256(ckpt),
        },
    )
    res = validate_resume_request(
        layout["run_root"],
        artifacts_root=tmp_path / "artifacts",
        expected_architecture="YOLOv8n",
        expected_seed=42,
        expected_config_sha256="cfg",
    )
    assert res["can_resume"] is True
    assert res["last_epoch"] == 12


def test_resume_rejects_arch_seed_config_mismatch(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("TEMP", str(tmp_path / "sys_temp"))
    layout = create_persistent_run_layout(tmp_path / "artifacts", run_id="run_mism")
    ckpt = layout["checkpoints"] / "last.pt"
    ckpt.write_bytes(b"ckpt-bytes")
    atomic_write_json(
        layout["receipts"] / "run_state.json",
        {
            "run_id": "run_mism",
            "state": "INTERRUPTED",
            "architecture": "YOLOv8n",
            "seed": 42,
            "config_sha256": "cfg",
            "optimizer_state_present": True,
            "last_epoch": 5,
            "last_checkpoint_path": str(ckpt),
            "last_checkpoint_sha256": compute_file_sha256(ckpt),
        },
    )
    assert validate_resume_request(layout["run_root"], expected_architecture="YOLO11n")["reason"] == "RESUME_ARCHITECTURE_MISMATCH"
    assert validate_resume_request(layout["run_root"], expected_seed=123)["reason"] == "RESUME_SEED_MISMATCH"
    assert validate_resume_request(layout["run_root"], expected_config_sha256="other")["reason"] == "RESUME_CONFIG_SHA256_MISMATCH"


def test_resume_rejects_missing_optimizer_state(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("TEMP", str(tmp_path / "sys_temp"))
    layout = create_persistent_run_layout(tmp_path / "artifacts", run_id="run_noopt")
    atomic_write_json(
        layout["receipts"] / "run_state.json",
        {"run_id": "run_noopt", "state": "INTERRUPTED", "optimizer_state_present": False, "last_epoch": 5},
    )
    res = validate_resume_request(layout["run_root"])
    assert res["can_resume"] is False
    assert res["reason"] == "OPTIMIZER_STATE_MISSING"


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
            "optimizer_state_present": True,
            "last_epoch": 5,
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
            "optimizer_state_present": True,
            "last_epoch": 5,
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
    assert res["status"] == "FAIL"


def test_environment_reports_pass_when_clean_and_cuda(tmp_path: Path) -> None:
    fake_proc = SimpleNamespace(returncode=0, stdout="No broken requirements found.", stderr="")
    with patch("src.dfire_training_readiness.subprocess.run", return_value=fake_proc), \
         patch("torch.cuda.is_available", return_value=True), \
         patch("torch.cuda.get_device_name", return_value="Mock GPU"):
        res = collect_environment_readiness(requirements_training_path=None)
    assert res["pip_check_exit_code"] == 0
    assert res["status"] == "PASS"


def test_estimate_matrix_resources_counts_312_checkpoints(tmp_path: Path) -> None:
    res = estimate_matrix_resources(artifacts_root=tmp_path)
    assert res["num_runs"] == 6
    assert res["total_checkpoints"] == 312
    assert res["historical_pilot_reference"]["status"] == "PILOT_ARTIFACT_NOT_RECOVERABLE"


# ---------------------------------------------------------------------------
# METRICS PARSING & SEED AGGREGATION (6 tests)
# ---------------------------------------------------------------------------


def test_parse_ultralytics_results_csv_follows_protocol_selection(tmp_path: Path) -> None:
    csv_path = tmp_path / "results.csv"
    csv_path.write_text(
        "epoch, metrics/precision(B), metrics/recall(B), metrics/mAP50(B), metrics/mAP50-95(B), metrics/recall_smoke, metrics/recall_fire\n"
        "1, 0.80, 0.70, 0.78, 0.42, 0.65, 0.75\n"
        "2, 0.79, 0.72, 0.76, 0.41, 0.71, 0.73\n"
        "3, 0.85, 0.80, 0.74, 0.50, 0.80, 0.80\n",
        encoding="utf-8",
    )
    parsed = parse_ultralytics_results_csv(csv_path)
    # Epoch 3 fails MT2 (0.74 < 0.75); Epoch 2 beats Epoch 1 on min(recall_smoke, recall_fire) (0.71 > 0.65)
    assert parsed["best_epoch"] == 2.0
    assert parsed["mt2_eligible"] is True
    assert parsed["per_class"]["smoke"]["recall"] == pytest.approx(0.71)


def test_parse_ultralytics_results_csv_rejects_nan(tmp_path: Path) -> None:
    csv_path = tmp_path / "results.csv"
    csv_path.write_text(
        "epoch, metrics/precision(B), metrics/recall(B), metrics/mAP50(B), metrics/mAP50-95(B)\n"
        "1, nan, 0.70, 0.78, 0.42\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="Non-finite metric"):
        parse_ultralytics_results_csv(csv_path)


def test_parse_ultralytics_results_csv_empty_raises(tmp_path: Path) -> None:
    csv_path = tmp_path / "results.csv"
    csv_path.write_text("epoch,metrics/mAP50(B)\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Empty results CSV"):
        parse_ultralytics_results_csv(csv_path)


def test_aggregate_seed_metrics_three_seeds() -> None:
    summary = aggregate_seed_metrics(
        [
            {"seed": 42, "precision": 0.80, "recall": 0.70, "map50": 0.76, "map50_95": 0.40},
            {"seed": 123, "precision": 0.82, "recall": 0.72, "map50": 0.78, "map50_95": 0.42},
            {"seed": 456, "precision": 0.84, "recall": 0.74, "map50": 0.80, "map50_95": 0.44},
        ],
        require_official_three_seeds=True,
    )
    assert summary["map50"]["mean"] == pytest.approx(0.78)
    assert summary["map50"]["std"] == pytest.approx(0.02)
    assert summary["map50"]["n"] == 3


def test_aggregate_seed_metrics_duplicate_seed_rejected() -> None:
    with pytest.raises(ValueError, match="Duplicate seed"):
        aggregate_seed_metrics(
            [
                {"seed": 42, "precision": 0.8, "recall": 0.7, "map50": 0.75, "map50_95": 0.4},
                {"seed": 42, "precision": 0.8, "recall": 0.7, "map50": 0.75, "map50_95": 0.4},
            ]
        )


def test_aggregate_seed_metrics_single_seed_none_std() -> None:
    summary = aggregate_seed_metrics(
        [{"seed": 42, "precision": 0.8, "recall": 0.7, "map50": 0.75, "map50_95": 0.4}]
    )
    assert summary["map50"]["std"] is None


# ---------------------------------------------------------------------------
# V1.2 HARDENING TESTS (12 mandatory tests)
# ---------------------------------------------------------------------------


def test_v12_working_copy_modification_leaves_original_unchanged(tmp_path: Path) -> None:
    _, root, _ = _build_fixture_dataset(tmp_path)
    orig_img = root / "train" / "images" / "sample_1.png"
    orig_sha_before = compute_file_sha256(orig_img)

    wc_root = tmp_path / "working_copy"
    res = prepare_isolated_training_working_copy(
        root, wc_root, ["train/images/sample_1.png", "train/labels/sample_1.txt"]
    )
    assert res["status"] == "PASS"

    # Mock trainer modifies working copy image and writes labels.cache inside working copy
    wc_img = wc_root / "train" / "images" / "sample_1.png"
    wc_img.write_bytes(b"trainer-mutated")
    (wc_root / "train" / "labels.cache").write_bytes(b"cache")

    assert compute_file_sha256(orig_img) == orig_sha_before


def test_v12_unsafe_hardlink_rejected(tmp_path: Path) -> None:
    import os

    _, root, _ = _build_fixture_dataset(tmp_path)
    orig_img = root / "train" / "images" / "sample_1.png"
    wc_root = tmp_path / "wc_hardlink"
    wc_img = wc_root / "train" / "images" / "sample_1.png"
    wc_img.parent.mkdir(parents=True, exist_ok=True)
    os.link(orig_img, wc_img)

    res = verify_working_copy_isolation(wc_root, ["train/images/sample_1.png"])
    assert res["status"] == "FAIL"
    assert res["violations"][0]["reason"] == "UNSAFE_HARDLINK_REJECTED"


def test_v12_missing_near_duplicate_evidence_blocks_readiness(tmp_path: Path) -> None:
    manifest, root, test_manifest = _build_fixture_dataset(tmp_path)
    res = verify_splits_and_leakage(
        manifest,
        root,
        reserved_test_dir=root / "test" / "images",
        expected_reserved_test_count=1,
        reserved_test_manifest_path=test_manifest,
        screen_near_duplicates=False,
    )
    assert res["status"] == "BLOCKED_NEAR_DUPLICATE_NOT_RUN"
    assert res["near_duplicate_screening"]["executed"] is False


def test_v12_unresolved_near_duplicate_candidate_blocks_readiness(tmp_path: Path) -> None:
    img_a = tmp_path / "a.png"
    img_b = tmp_path / "b.png"
    # Identical gradient image so dHash distance == 0
    grad = np.tile(np.arange(32, dtype=np.uint8), (32, 1))
    bgr = np.stack([grad, grad, grad], axis=-1)
    cv2.imwrite(str(img_a), bgr)
    cv2.imwrite(str(img_b), bgr)

    res = screen_cross_split_near_duplicates(
        {"train": [("train/a.png", img_a)], "val": [("val/b.png", img_b)]}
    )
    assert res["executed"] is True
    assert res["pending_human_review_count"] == 1
    assert res["status"] == "PENDING_HUMAN_REVIEW"


def test_v12_missing_approval_binding_rejected(tmp_path: Path) -> None:
    app = tmp_path / "approval.json"
    app.write_text(json.dumps(_valid_approval_payload()), encoding="utf-8")
    res = verify_execution_guard(
        execute=True,
        approval_path=app,
        preflight_passed=True,
        expected_config_sha256="expected_cfg",
        # Omit remaining expected bindings -> must fail-closed!
    )
    assert res["authorized"] is False
    assert res["reason"].startswith("MISSING_EXPECTED_BINDING_")


def test_v12_parent_hash_mismatch_rejected_at_launcher_level(tmp_path: Path) -> None:
    cfg_path = tmp_path / "cfg.yaml"
    bad_parent = tmp_path / "bad_v8.pt"
    bad_parent.write_bytes(b"corrupted-parent")
    cfg_path.write_text(
        f"manifest_path: m.json\ndataset_root: d\nreserved_test_dir: t\nartifacts_root: D:/artifacts\n"
        f"training_hyperparameters:\n  epochs: 50\n  batch: 8\n  imgsz: 640\n  seeds: [42]\n"
        f"models:\n  yolov8n:\n    architecture: YOLOv8n\n    parent_path: {bad_parent.as_posix()}\n",
        encoding="utf-8",
    )
    with patch("scripts.train_dfire_official.verify_dfire_dataset_integrity", return_value={"status": "PASS", "manifest_sha256": "x"}), \
         patch("scripts.train_dfire_official.verify_splits_and_leakage", return_value={"status": "PASS", "near_duplicate_screening": {"executed": True, "pending_human_review_count": 0}}), \
         patch("scripts.train_dfire_official.estimate_matrix_resources", return_value={"disk_sufficient": True}), \
         patch("scripts.train_dfire_official.collect_environment_readiness", return_value={"status": "PASS", "cuda": {"available": True}}):
        res = run_preflight(cfg_path, verify_decode=True)
    assert res["preflight_passed"] is False
    assert res["parent_checkpoints"]["yolov8n"]["status"] == "BLOCKED_PARENT_PROVENANCE"


def test_v12_source_sha_mismatch_rejected(tmp_path: Path) -> None:
    app = tmp_path / "approval.json"
    app.write_text(json.dumps(_valid_approval_payload()), encoding="utf-8")
    res = verify_execution_guard(
        execute=True,
        approval_path=app,
        preflight_passed=True,
        expected_config_sha256="expected_cfg",
        expected_effective_config_sha256="expected_eff_cfg",
        expected_manifest_sha256="expected_man",
        expected_reserved_test_manifest_sha256="expected_test_man",
        expected_parent_sha256={"yolov8n": "v8", "yolo11n": "v11"},
        expected_source_sha="different_source_sha",
        expected_env_lock_sha256="env_sha",
        expected_artifacts_root="D:/workspace/FIREWATCH_TRAINING_ARTIFACTS",
    )
    assert res["authorized"] is False
    assert res["reason"] == "APPROVAL_TESTED_SOURCE_SHA_MISMATCH"


def test_v12_env_lock_mismatch_rejected(tmp_path: Path) -> None:
    lock_file = tmp_path / "lock.txt"
    lock_file.write_text("nonexistent-pkg==0.0.1\n", encoding="utf-8")
    fake_ok = SimpleNamespace(returncode=0, stdout="No broken requirements found.", stderr="")
    fake_freeze = SimpleNamespace(returncode=0, stdout="numpy==1.26.4\n", stderr="")
    with patch("src.dfire_training_readiness.subprocess.run", side_effect=[fake_ok, fake_freeze]), \
         patch("torch.cuda.is_available", return_value=True), \
         patch("torch.cuda.get_device_name", return_value="Mock GPU"):
        res = collect_environment_readiness(env_lock_path=lock_file)
    assert res["status"] == "FAIL"
    assert res["env_lock_status"] == "LOCK_PACKAGE_MISMATCH"


def test_v12_reserved_test_manifest_mismatch_rejected(tmp_path: Path) -> None:
    _, root, test_manifest = _build_fixture_dataset(tmp_path)
    res = verify_reserved_test_membership(
        test_manifest, root, expected_manifest_sha256="wrong_sha"
    )
    assert res["status"] == "BLOCKED_TEST_PROVENANCE"
    assert res["reason"] == "RESERVED_TEST_MANIFEST_SHA256_MISMATCH"


def test_v12_dry_run_never_invokes_trainer_or_starts_process(tmp_path: Path) -> None:
    cfg_path = tmp_path / "cfg.yaml"
    cfg_path.write_text(
        "manifest_path: m.json\ndataset_root: d\nreserved_test_dir: t\nartifacts_root: D:/artifacts\n"
        "training_hyperparameters:\n  epochs: 50\n  batch: 8\n  imgsz: 640\n  seeds: [42]\n"
        "models:\n  yolov8n:\n    architecture: YOLOv8n\n    parent_path: p.pt\n",
        encoding="utf-8",
    )
    out = tmp_path / "receipt.json"
    with patch("scripts.train_dfire_official.verify_dfire_dataset_integrity", return_value={"status": "PASS", "manifest_sha256": "x"}), \
         patch("scripts.train_dfire_official.verify_splits_and_leakage", return_value={"status": "PASS", "near_duplicate_screening": {"executed": True, "pending_human_review_count": 0}}), \
         patch("scripts.train_dfire_official.verify_parent_checkpoint", return_value={"status": "VERIFIED_OFFICIAL_PARENT"}), \
         patch("scripts.train_dfire_official.estimate_matrix_resources", return_value={"disk_sufficient": True}), \
         patch("scripts.train_dfire_official.collect_environment_readiness", return_value={"status": "PASS", "cuda": {"available": True}}), \
         patch("scripts.train_dfire_official.verify_pre_execution_drift", return_value={"drift_detected": False, "drifts": []}):
        rc = launcher_main(["--dry-run", "--config", str(cfg_path), "--output", str(out)])
    assert rc == 0
    saved = json.loads(out.read_text(encoding="utf-8"))
    assert saved["training_executed"] is False
    assert saved["official_training_runs_started"] == 0


def test_v12_post_preflight_data_drift_detected(tmp_path: Path) -> None:
    cfg = tmp_path / "cfg.yaml"
    man = tmp_path / "man.json"
    cfg.write_text("a: 1\n", encoding="utf-8")
    man.write_text("{}", encoding="utf-8")
    report = {
        "config_sha256": compute_file_sha256(cfg),
        "dataset_integrity": {"manifest_sha256": compute_file_sha256(man)},
    }
    man.write_text('{"mutated": true}', encoding="utf-8")
    drift = verify_pre_execution_drift(report, cfg, man)
    assert drift["drift_detected"] is True
    assert "MANIFEST_SHA_DRIFT" in drift["drifts"]


# ---------------------------------------------------------------------------
# V1.3 DATASET CLOSURE & DRIFT GUARD TESTS (5 tests)
# ---------------------------------------------------------------------------


def test_v13_full_near_dup_inventory_csv_and_clustering(tmp_path: Path) -> None:
    grad = np.tile(np.arange(32, dtype=np.uint8), (32, 1))
    bgr = np.stack([grad, grad, grad], axis=-1)
    p_train = tmp_path / "train_a.png"
    p_val = tmp_path / "val_b.png"
    p_test = tmp_path / "test_c.png"
    cv2.imwrite(str(p_train), bgr)
    cv2.imwrite(str(p_val), bgr)
    cv2.imwrite(str(p_test), bgr)

    inv_csv = tmp_path / "inv.csv"
    res = screen_cross_split_near_duplicates(
        {
            "train": [("train/a.png", p_train)],
            "val": [("val/b.png", p_val)],
            "test": [("test/c.png", p_test)],
        },
        image_sha_map={"train/a.png": "sha_a", "val/b.png": "sha_b", "test/c.png": "sha_c"},
        source_meta_map={"train/a.png": "src1", "val/b.png": "src2", "test/c.png": "src3"},
        inventory_output_path=inv_csv,
    )
    assert res["status"] == "PENDING_HUMAN_REVIEW"
    assert res["pending_human_review_count"] == 3
    assert inv_csv.is_file()
    lines = inv_csv.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 4  # header + 3 pairs
    cl = res["clustering"]
    assert cl["unique_affected_images"] == 3
    assert cl["train_val_pairs"] == 1
    assert cl["train_test_pairs"] == 1
    assert cl["val_test_pairs"] == 1
    assert cl["total_components"] == 1
    assert cl["largest_component_size"] == 3


def test_v13_decode_failure_sets_fail_decode_incomplete(tmp_path: Path) -> None:
    bad_img = tmp_path / "corrupt.png"
    bad_img.write_bytes(b"not-an-image")
    res = screen_cross_split_near_duplicates({"train": [("train/corrupt.png", bad_img)]})
    assert res["status"] == "FAIL_DECODE_INCOMPLETE"
    assert res["decode_failures_count"] == 1


def test_v13_working_copy_no_overwrite_and_yaml_excludes_test(tmp_path: Path) -> None:
    _, root, _ = _build_fixture_dataset(tmp_path)
    wc_root = tmp_path / "wc"
    prepare_isolated_training_working_copy(
        root, wc_root, ["train/images/sample_1.png", "train/labels/sample_1.txt"]
    )
    with pytest.raises(FileExistsError, match="non-empty"):
        prepare_isolated_training_working_copy(
            root, wc_root, ["train/images/sample_1.png"]
        )
    yaml_path = build_working_copy_dataset_yaml(wc_root, tmp_path / "wc_data.yaml")
    yaml_text = yaml_path.read_text(encoding="utf-8")
    assert "train/images" in yaml_text
    assert "val/images" in yaml_text
    assert "test:" not in yaml_text


def test_v13_full_drift_guard_catches_parent_and_dirty_tree(tmp_path: Path) -> None:
    cfg = tmp_path / "cfg.yaml"
    man = tmp_path / "man.json"
    par = tmp_path / "yolov8n.pt"
    cfg.write_text("a: 1\n", encoding="utf-8")
    man.write_text("{}", encoding="utf-8")
    par.write_bytes(b"parent-orig")

    report = {
        "config_sha256": compute_file_sha256(cfg),
        "dataset_integrity": {"manifest_sha256": compute_file_sha256(man)},
        "parent_checkpoints": {"yolov8n": {"sha256": compute_file_sha256(par)}},
        "source_provenance": {"source_sha": "abc123"},
    }
    par.write_bytes(b"parent-tampered")
    drift = verify_pre_execution_drift(
        report,
        cfg,
        man,
        parent_paths={"yolov8n": par},
        current_source_sha="def456",
        working_tree_clean=False,
    )
    assert drift["drift_detected"] is True
    assert "PARENT_SHA_DRIFT_YOLOV8N" in drift["drifts"]
    assert "SOURCE_SHA_DRIFT" in drift["drifts"]
    assert "DIRTY_WORKING_TREE" in drift["drifts"]


def test_v13_estimate_matrix_resources_includes_working_copy(tmp_path: Path) -> None:
    res = estimate_matrix_resources(working_copy_disk_gb=2.0, artifacts_root=tmp_path)
    assert res["working_copy_disk_gb"] == 2.0
    assert res["estimated_disk_gb"] >= 7.0


# ---------------------------------------------------------------------------
# V1.4 MOCK EXECUTION CONTRACT TESTS (3 tests)
# ---------------------------------------------------------------------------


def test_v14_mock_execution_pipeline_end_to_end(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("TEMP", str(tmp_path / "sys_temp"))
    monkeypatch.setenv("TMP", str(tmp_path / "sys_temp"))
    manifest, root, _ = _build_fixture_dataset(tmp_path)
    cfg = tmp_path / "cfg.yaml"
    cfg.write_text("epochs: 50\n", encoding="utf-8")
    artifacts = tmp_path / "artifacts"

    def _mock_trainer(wc_root: Path, wc_yaml: Path, layout: dict[str, Path]) -> dict[str, object]:
        # Simulate trainer mutating working copy image & writing labels.cache + checkpoint
        (wc_root / "train" / "images" / "sample_1.png").write_bytes(b"mutated-in-wc")
        (wc_root / "train" / "labels.cache").write_bytes(b"cache-bytes")
        ckpt = layout["checkpoints"] / "last.pt"
        ckpt.write_bytes(b"mock-ckpt")
        yaml_txt = wc_yaml.read_text(encoding="utf-8")
        assert "test:" not in yaml_txt
        assert not (wc_root / "test").exists()
        return {"mock_epochs": 1, "ckpt": str(ckpt)}

    res = run_mock_execution_pipeline(
        manifest_path=manifest,
        source_dataset_root=root,
        artifacts_root=artifacts,
        config_path=cfg,
        mock_trainer_fn=_mock_trainer,
        run_id="mock_run_v14",
        expected_manifest_sha256=compute_file_sha256(manifest),
    )
    assert res["status"] == "PASS"
    assert res["source_mutated_count"] == 0
    assert res["training_executed"] is False
    assert (artifacts / "runs" / "mock_run_v14" / "receipts" / "mock_execution_receipt.json").is_file()
    assert (artifacts / "runs" / "mock_run_v14" / "checkpoints" / "last.pt").is_file()


def test_v14_mock_execution_blocks_on_manifest_drift(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("TEMP", str(tmp_path / "sys_temp"))
    manifest, root, _ = _build_fixture_dataset(tmp_path)
    cfg = tmp_path / "cfg.yaml"
    cfg.write_text("epochs: 50\n", encoding="utf-8")
    called = False

    def _mock_trainer(*_args: object) -> dict[str, object]:
        nonlocal called
        called = True
        return {}

    res = run_mock_execution_pipeline(
        manifest_path=manifest,
        source_dataset_root=root,
        artifacts_root=tmp_path / "artifacts",
        config_path=cfg,
        mock_trainer_fn=_mock_trainer,
        expected_manifest_sha256="wrong_sha",
    )
    assert res["status"] == "BLOCKED_INTEGRITY"
    assert called is False
