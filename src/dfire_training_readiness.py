"""Hardened D-Fire training readiness, preflight, and artifact management.

Implements fail-closed dataset integrity verification, split/leakage
checks, official parent checkpoint provenance validation, persistent run
storage layout, execution-guard enforcement, resource estimation, resume
state validation, and seed-metric aggregation.

NOTE: This module never invokes ``model.train()``, ``yolo train``,
``.backward()``, or ``optimizer.step()``.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import platform
import shutil
import subprocess
import sys
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

import cv2
import yaml

LEGACY_DEMO_CHECKPOINT_SHA256 = (
    "b91633799ceb052c814b4f8b77a37efc9a40f002d528df97d74463585fa4f28f"
)
EXPECTED_MANIFEST_SHA256 = (
    "8ff32812724981b59d0f37d9d65a6260531eb3ed2c9c646a8046d1df2a0c6bc6"
)
DEFAULT_ARTIFACTS_ROOT = Path(r"D:\workspace\FIREWATCH_TRAINING_ARTIFACTS")
MANIFEST_PREFIX = "datasets/dfire_author_linked_kaggle_v1/data/"
VALID_CLASS_IDS = frozenset({0, 1})  # 0=smoke, 1=fire

RUN_STATES = (
    "INITIALIZED",
    "PREFLIGHT_PASSED",
    "RUNNING",
    "INTERRUPTED",
    "COMPLETED",
    "FAILED",
    "RESUMED",
    "ABORTED",
)

OFFICIAL_PARENT_PROVENANCE: dict[str, dict[str, Any]] = {
    "yolov8n": {
        "architecture": "YOLOv8n",
        "official_release_tag": "v8.3.0",
        "asset_url": "https://github.com/ultralytics/assets/releases/download/v8.3.0/yolov8n.pt",
        "source_repository": "https://github.com/ultralytics/ultralytics",
        "license": "AGPL-3.0",
        "expected_size_bytes": 6549796,
        "expected_sha256": (
            "f59b3d833e2ff32e194b5bb8e08d211dc7c5bdf144b90d2c8412c47ccfc83b36"
        ),
        "expected_parent_classes": 80,
        "target_classes": {0: "smoke", 1: "fire"},
    },
    "yolo11n": {
        "architecture": "YOLO11n",
        "official_release_tag": "v8.3.0",
        "asset_url": "https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11n.pt",
        "source_repository": "https://github.com/ultralytics/ultralytics",
        "license": "AGPL-3.0",
        "expected_size_bytes": 5613764,
        "expected_sha256": (
            "0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1"
        ),
        "expected_parent_classes": 80,
        "target_classes": {0: "smoke", 1: "fire"},
    },
}


@dataclass
class IntegrityIssue:
    """Single dataset integrity or leakage issue."""

    source_id: str
    relative_path: str
    split: str
    reason: str


def compute_file_sha256(path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute SHA-256 hex digest of a physical file."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def atomic_write_json(path: Path, payload: Any) -> None:
    """Write JSON atomically via temporary file and os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + f".tmp.{os.getpid()}")
    tmp_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    os.replace(tmp_path, path)


def _resolve_under_root(root: Path, rel_path: str) -> Path | None:
    """Resolve a manifest relative path and ensure it stays inside root."""
    clean_rel = rel_path.replace("\\", "/")
    if clean_rel.startswith(MANIFEST_PREFIX):
        clean_rel = clean_rel[len(MANIFEST_PREFIX) :]
    root_resolved = root.resolve()
    candidate = (root_resolved / clean_rel).resolve()
    try:
        candidate.relative_to(root_resolved)
    except ValueError:
        return None
    return candidate


def _validate_yolo_label_file(
    label_path: Path,
    valid_class_ids: frozenset[int] = VALID_CLASS_IDS,
    expected_bbox_count: int | None = None,
) -> tuple[bool, str | None, int]:
    """Validate YOLO annotation lines, class IDs, and normalized coordinates."""
    try:
        raw_text = label_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return False, f"LABEL_READ_ERROR: {exc}", 0

    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    if expected_bbox_count is not None and expected_bbox_count == 0 and lines:
        return False, "NON_EMPTY_LABEL_FOR_NEGATIVE_CONTRACT", len(lines)
    if expected_bbox_count is not None and expected_bbox_count > 0 and not lines:
        return False, "EMPTY_LABEL_FOR_POSITIVE_CONTRACT", 0

    for idx, line in enumerate(lines, start=1):
        parts = line.split()
        if len(parts) != 5:
            return False, f"INVALID_YOLO_COLUMN_COUNT_LINE_{idx}", len(lines)
        try:
            class_id = int(parts[0])
        except ValueError:
            return False, f"NON_INT_CLASS_ID_LINE_{idx}", len(lines)
        if class_id not in valid_class_ids:
            return False, f"INVALID_CLASS_ID_{class_id}_LINE_{idx}", len(lines)

        coords: list[float] = []
        for val_str in parts[1:]:
            try:
                val = float(val_str)
            except ValueError:
                return False, f"NON_FLOAT_BBOX_LINE_{idx}", len(lines)
            if not math.isfinite(val):
                return False, f"NAN_OR_INF_BBOX_LINE_{idx}", len(lines)
            coords.append(val)

        xc, yc, w, h = coords
        if not (0.0 <= xc <= 1.0 and 0.0 <= yc <= 1.0):
            return False, f"BBOX_CENTER_OUT_OF_BOUNDS_LINE_{idx}", len(lines)
        if not (0.0 < w <= 1.0 and 0.0 < h <= 1.0):
            return False, f"BBOX_SIZE_OUT_OF_BOUNDS_LINE_{idx}", len(lines)
        if (xc - w / 2.0) < -1e-6 or (xc + w / 2.0) > 1.0 + 1e-6:
            return False, f"BBOX_X_EXTENT_OUT_OF_IMAGE_LINE_{idx}", len(lines)
        if (yc - h / 2.0) < -1e-6 or (yc + h / 2.0) > 1.0 + 1e-6:
            return False, f"BBOX_Y_EXTENT_OUT_OF_IMAGE_LINE_{idx}", len(lines)

    return True, None, len(lines)


def verify_dfire_dataset_integrity(
    manifest_path: Path,
    dataset_root: Path,
    splits: Sequence[str] = ("train", "val"),
    verify_image_decode: bool = True,
    max_issues_recorded: int = 200,
) -> dict[str, Any]:
    """Perform fail-closed physical SHA-256 and annotation checks (Task A).

    Recomputes physical SHA-256 for every image and label file in the
    requested splits and compares against the locked manifest hashes.
    """
    manifest_sha = compute_file_sha256(manifest_path)
    manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
    rows = manifest_data.get("rows", [])

    issues: list[dict[str, str]] = []
    split_counts: dict[str, int] = {s: 0 for s in splits}
    missing_label_sha_in_manifest = 0
    checked_rows = 0
    physical_image_hashes: dict[str, dict[str, str]] = {s: {} for s in splits}

    def record_issue(source_id: str, rel_path: str, split: str, reason: str) -> None:
        if len(issues) < max_issues_recorded:
            issues.append(
                asdict(
                    IntegrityIssue(
                        source_id=source_id,
                        relative_path=rel_path,
                        split=split,
                        reason=reason,
                    )
                )
            )

    for row in rows:
        split = str(row.get("split", ""))
        if split not in split_counts:
            continue
        split_counts[split] += 1
        checked_rows += 1

        img_rel = str(row.get("image_path", ""))
        lbl_rel = str(row.get("label_path", ""))
        source_id = str(row.get("source_group_id") or Path(img_rel).stem)

        img_path = _resolve_under_root(dataset_root, img_rel)
        if img_path is None:
            record_issue(source_id, img_rel, split, "IMAGE_PATH_OUTSIDE_DATASET_ROOT")
            continue
        if not img_path.is_file():
            record_issue(source_id, img_rel, split, "IMAGE_FILE_MISSING")
            continue

        actual_img_sha = compute_file_sha256(img_path)
        expected_img_sha = str(row.get("image_sha256", ""))
        if not expected_img_sha or actual_img_sha != expected_img_sha:
            record_issue(source_id, img_rel, split, "IMAGE_SHA256_MISMATCH")
            continue
        physical_image_hashes[split][img_rel] = actual_img_sha

        lbl_path = _resolve_under_root(dataset_root, lbl_rel)
        if lbl_path is None:
            record_issue(source_id, lbl_rel, split, "LABEL_PATH_OUTSIDE_DATASET_ROOT")
            continue
        if not lbl_path.is_file():
            record_issue(source_id, lbl_rel, split, "LABEL_FILE_MISSING")
            continue
        if img_path.stem != lbl_path.stem:
            record_issue(source_id, lbl_rel, split, "IMAGE_LABEL_STEM_MISMATCH")
            continue

        expected_lbl_sha = row.get("label_sha256")
        if not expected_lbl_sha:
            missing_label_sha_in_manifest += 1
            record_issue(source_id, lbl_rel, split, "LABEL_SHA256_MISSING_IN_MANIFEST")
            continue
        actual_lbl_sha = compute_file_sha256(lbl_path)
        if actual_lbl_sha != str(expected_lbl_sha):
            record_issue(source_id, lbl_rel, split, "LABEL_SHA256_MISMATCH")
            continue

        if verify_image_decode:
            img_mat = cv2.imread(str(img_path))
            if img_mat is None or img_mat.size == 0:
                record_issue(source_id, img_rel, split, "IMAGE_DECODE_FAILED")
                continue

        expected_bbox = row.get("bbox_count")
        ok_lbl, lbl_reason, _ = _validate_yolo_label_file(
            lbl_path,
            expected_bbox_count=int(expected_bbox)
            if expected_bbox is not None
            else None,
        )
        if not ok_lbl:
            record_issue(source_id, lbl_rel, split, lbl_reason or "LABEL_INVALID")
            continue

    passed = checked_rows > 0 and len(issues) == 0 and missing_label_sha_in_manifest == 0
    return {
        "status": "PASS" if passed else "FAIL",
        "manifest_path": str(manifest_path),
        "manifest_sha256": manifest_sha,
        "dataset_root": str(dataset_root),
        "checked_rows": checked_rows,
        "split_counts": split_counts,
        "issue_count": len(issues),
        "missing_label_sha_in_manifest": missing_label_sha_in_manifest,
        "issues": issues,
        "physical_image_hashes": physical_image_hashes,
    }


def verify_splits_and_leakage(
    manifest_path: Path,
    dataset_root: Path,
    reserved_test_dir: Path | None = None,
    expected_reserved_test_count: int = 4306,
) -> dict[str, Any]:
    """Verify split disjointness using physical file SHA-256 and Reserved Test count (Task B)."""
    manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
    rows = manifest_data.get("rows", [])

    split_shas: dict[str, dict[str, list[str]]] = {"train": {}, "val": {}, "test": {}}
    split_sources: dict[str, set[str]] = {"train": set(), "val": set()}
    split_scenes: dict[str, set[str]] = {"train": set(), "val": set()}
    unreadable_files: list[str] = []

    for row in rows:
        split = str(row.get("split", ""))
        if split not in ("train", "val"):
            continue
        img_rel = str(row.get("image_path", ""))
        img_path = _resolve_under_root(dataset_root, img_rel)
        if img_path is None or not img_path.is_file():
            unreadable_files.append(img_rel)
            continue
        sha = compute_file_sha256(img_path)
        split_shas[split].setdefault(sha, []).append(img_rel)
        if row.get("source_group_id"):
            split_sources[split].add(str(row["source_group_id"]))
        if row.get("scene_group_id"):
            split_scenes[split].add(str(row["scene_group_id"]))

    test_dir = reserved_test_dir or (dataset_root / "test" / "images")
    test_images: list[Path] = []
    if test_dir.is_dir():
        test_images = sorted(
            p for p in test_dir.iterdir() if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp"}
        )
    for test_img in test_images:
        sha = compute_file_sha256(test_img)
        split_shas["test"].setdefault(sha, []).append(str(test_img.name))

    train_set = set(split_shas["train"].keys())
    val_set = set(split_shas["val"].keys())
    test_set = set(split_shas["test"].keys())

    train_val_overlap = sorted(train_set & val_set)
    train_test_overlap = sorted(train_set & test_set)
    val_test_overlap = sorted(val_set & test_set)
    source_overlap = sorted(split_sources["train"] & split_sources["val"])
    scene_overlap = sorted(split_scenes["train"] & split_scenes["val"])

    intra_dups = {
        s: sum(len(paths) - 1 for paths in sha_map.values() if len(paths) > 1)
        for s, sha_map in split_shas.items()
    }

    test_count_ok = len(test_images) == expected_reserved_test_count and len(test_images) > 0
    passed = (
        test_count_ok
        and not unreadable_files
        and not train_val_overlap
        and not train_test_overlap
        and not val_test_overlap
        and not source_overlap
        and not scene_overlap
        and all(v == 0 for v in intra_dups.values())
    )

    return {
        "status": "PASS" if passed else "FAIL",
        "reserved_test_dir": str(test_dir),
        "reserved_test_count": len(test_images),
        "expected_reserved_test_count": expected_reserved_test_count,
        "reserved_test_membership_verified": test_count_ok,
        "unreadable_file_count": len(unreadable_files),
        "train_val_sha_overlap": len(train_val_overlap),
        "train_test_sha_overlap": len(train_test_overlap),
        "val_test_sha_overlap": len(val_test_overlap),
        "source_group_overlap": len(source_overlap),
        "scene_group_overlap": len(scene_overlap),
        "intra_split_duplicates": intra_dups,
        "provenance_scope": "D-Fire static/linked frames; VN & FireSmokeLabeler excluded from training cohort",
    }


def verify_parent_checkpoint(
    model_key: str,
    checkpoint_path: Path,
    provenance_registry: Mapping[str, Mapping[str, Any]] = OFFICIAL_PARENT_PROVENANCE,
) -> dict[str, Any]:
    """Verify official parent checkpoint provenance, size, SHA-256, and head contract (Task D)."""
    key = model_key.lower().strip()
    if key not in provenance_registry:
        return {
            "status": "BLOCKED_PARENT_PROVENANCE",
            "model_key": model_key,
            "reason": f"Unknown parent key: {model_key}",
        }

    spec = provenance_registry[key]
    if not checkpoint_path.is_file():
        return {
            "status": "BLOCKED_PARENT_PROVENANCE",
            "model_key": key,
            "checkpoint_path": str(checkpoint_path),
            "reason": "PARENT_CHECKPOINT_FILE_MISSING",
        }

    actual_size = checkpoint_path.stat().st_size
    actual_sha = compute_file_sha256(checkpoint_path)

    if actual_sha == LEGACY_DEMO_CHECKPOINT_SHA256:
        return {
            "status": "BLOCKED_PARENT_PROVENANCE",
            "model_key": key,
            "checkpoint_path": str(checkpoint_path),
            "actual_sha256": actual_sha,
            "reason": "FORBIDDEN_LEGACY_BEST_PT_USED_AS_PARENT",
        }

    size_ok = actual_size == int(spec["expected_size_bytes"])
    sha_ok = actual_sha == str(spec["expected_sha256"])
    if not size_ok or not sha_ok:
        return {
            "status": "BLOCKED_PARENT_PROVENANCE",
            "model_key": key,
            "checkpoint_path": str(checkpoint_path),
            "actual_size_bytes": actual_size,
            "expected_size_bytes": spec["expected_size_bytes"],
            "actual_sha256": actual_sha,
            "expected_sha256": spec["expected_sha256"],
            "reason": "PARENT_HASH_OR_SIZE_MISMATCH",
        }

    return {
        "status": "VERIFIED_OFFICIAL_PARENT",
        "model_key": key,
        "architecture": spec["architecture"],
        "official_release_tag": spec["official_release_tag"],
        "asset_url": spec["asset_url"],
        "source_repository": spec["source_repository"],
        "license": spec["license"],
        "checkpoint_path": str(checkpoint_path),
        "file_size_bytes": actual_size,
        "sha256": actual_sha,
        "expected_parent_classes": spec["expected_parent_classes"],
        "head_adaptation_contract": "Ultralytics Detect head rebuilt to nc=2 {0: 'smoke', 1: 'fire'} during supervised fine-tuning; parent weights verified before load.",
    }


def create_persistent_run_layout(
    artifacts_root: Path,
    run_id: str | None = None,
) -> dict[str, Path]:
    """Create persistent run directory layout outside %TEMP% (Task E)."""
    resolved_root = artifacts_root.resolve()
    temp_dir = Path(os.environ.get("TEMP", "") or os.environ.get("TMP", "") or "/tmp").resolve()
    try:
        resolved_root.relative_to(temp_dir)
        raise ValueError(f"Persistent artifacts root cannot live inside TEMP: {resolved_root}")
    except ValueError as exc:
        if "Persistent artifacts root cannot live inside TEMP" in str(exc):
            raise

    rid = run_id or f"run_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_{uuid.uuid4().hex[:8]}"
    run_root = resolved_root / "runs" / rid
    if run_root.exists():
        raise FileExistsError(f"Run directory already exists (no overwrite allowed): {run_root}")

    subdirs = {
        "run_root": run_root,
        "config": run_root / "config",
        "checkpoints": run_root / "checkpoints",
        "logs": run_root / "logs",
        "manifests": run_root / "manifests",
        "receipts": run_root / "receipts",
        "results": run_root / "results",
    }
    for path in subdirs.values():
        path.mkdir(parents=True, exist_ok=False)
    return subdirs


def verify_execution_guard(
    execute: bool,
    approval_path: Path | None,
    preflight_passed: bool,
    expected_config_sha256: str | None = None,
) -> dict[str, Any]:
    """Fail-closed training execution guard (Task F)."""
    if not execute:
        return {
            "authorized": False,
            "mode": "DRY_RUN",
            "reason": "EXECUTION_NOT_REQUESTED_DRY_RUN_ONLY",
        }
    if not preflight_passed:
        return {
            "authorized": False,
            "mode": "BLOCKED",
            "reason": "PREFLIGHT_FAILED",
        }
    if approval_path is None or not approval_path.is_file():
        return {
            "authorized": False,
            "mode": "BLOCKED",
            "reason": "APPROVAL_FILE_MISSING",
        }

    try:
        approval = json.loads(approval_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {
            "authorized": False,
            "mode": "BLOCKED",
            "reason": f"APPROVAL_FILE_INVALID_JSON: {exc}",
        }

    if approval.get("training_authorized") is not True or approval.get("status") != "APPROVED":
        return {
            "authorized": False,
            "mode": "BLOCKED",
            "reason": "TRAINING_NOT_AUTHORIZED_IN_APPROVAL",
        }

    required_fields = ("approved_by", "approved_at_utc", "scope", "config_sha256")
    for field_name in required_fields:
        if not approval.get(field_name):
            return {
                "authorized": False,
                "mode": "BLOCKED",
                "reason": f"APPROVAL_MISSING_FIELD_{field_name.upper()}",
            }

    if expected_config_sha256 and approval.get("config_sha256") != expected_config_sha256:
        return {
            "authorized": False,
            "mode": "BLOCKED",
            "reason": "APPROVAL_CONFIG_SHA256_MISMATCH",
        }

    return {
        "authorized": True,
        "mode": "AUTHORIZED",
        "approved_by": approval["approved_by"],
        "approved_at_utc": approval["approved_at_utc"],
        "scope": approval["scope"],
    }


def validate_resume_request(
    run_dir: Path,
    requested_state_path: Path | None = None,
) -> dict[str, Any]:
    """Validate whether an interrupted official run can safely resume (Task J)."""
    state_path = requested_state_path or (run_dir / "receipts" / "run_state.json")
    if not state_path.is_file():
        return {"can_resume": False, "reason": "RUN_STATE_FILE_MISSING"}

    state_data = json.loads(state_path.read_text(encoding="utf-8"))
    state = state_data.get("state")
    if state not in RUN_STATES:
        return {"can_resume": False, "reason": f"UNKNOWN_RUN_STATE_{state}"}
    if state not in ("INTERRUPTED", "FAILED"):
        return {"can_resume": False, "reason": f"STATE_{state}_NOT_RESUMABLE"}

    last_ckpt_raw = state_data.get("last_checkpoint_path")
    if not last_ckpt_raw:
        return {"can_resume": False, "reason": "LAST_CHECKPOINT_PATH_MISSING"}
    last_ckpt = Path(last_ckpt_raw)
    if not last_ckpt.is_file():
        return {"can_resume": False, "reason": "LAST_CHECKPOINT_FILE_MISSING"}

    expected_sha = state_data.get("last_checkpoint_sha256")
    if not expected_sha or compute_file_sha256(last_ckpt) != expected_sha:
        return {"can_resume": False, "reason": "LAST_CHECKPOINT_SHA256_MISMATCH"}

    return {
        "can_resume": True,
        "state": state,
        "last_checkpoint_path": str(last_ckpt),
        "last_epoch": state_data.get("last_epoch", 0),
    }


def estimate_matrix_resources(
    epochs: int = 50,
    models: Sequence[str] = ("yolov8n", "yolo11n"),
    seeds: Sequence[int] = (42, 123, 456),
    save_period: int = 1,
    checkpoint_size_mb: float = 13.0,
    artifacts_root: Path = DEFAULT_ARTIFACTS_ROOT,
) -> dict[str, Any]:
    """Estimate disk footprint & matrix duration using historical pilot baselines (Task I)."""
    num_runs = len(models) * len(seeds)
    checkpoints_per_run = epochs + 2  # epoch_1..epoch_50 (save_period=1) + last.pt + best.pt
    total_checkpoints = num_runs * checkpoints_per_run
    estimated_ckpt_gb = (total_checkpoints * checkpoint_size_mb) / 1024.0
    estimated_total_gb = round(estimated_ckpt_gb + 1.5, 2)  # logs + plots + receipts headroom

    target_drive = artifacts_root.drive or str(artifacts_root.resolve())
    usage = shutil.disk_usage(artifacts_root if artifacts_root.exists() else artifacts_root.anchor or ".")
    free_gb = round(usage.free / (1024**3), 2)

    return {
        "num_runs": num_runs,
        "epochs_per_run": epochs,
        "save_period": save_period,
        "checkpoints_per_run": checkpoints_per_run,
        "total_checkpoints": total_checkpoints,
        "estimated_disk_gb": estimated_total_gb,
        "target_drive": target_drive,
        "free_disk_gb": free_gb,
        "disk_sufficient": free_gb > estimated_total_gb * 2.0,
        "historical_pilot_reference": {
            "status": "PILOT_ARTIFACT_NOT_RECOVERABLE",
            "note": "Historical pilot temp directory was cleaned; numbers below are historical receipt citations only.",
            "yolov8n_1ep_sec": 414.56,
            "yolo11n_1ep_sec": 313.78,
            "estimated_6run_hours": 30.35,
        },
    }


def parse_ultralytics_results_csv(csv_path: Path) -> dict[str, float]:
    """Parse final/best epoch metrics from Ultralytics results.csv (Task K)."""
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
    if not rows:
        raise ValueError(f"Empty results CSV: {csv_path}")

    def _get_col(row: Mapping[str, str], candidates: Sequence[str]) -> float:
        stripped = {k.strip(): v.strip() for k, v in row.items() if k}
        for name in candidates:
            if name in stripped:
                return float(stripped[name])
        raise KeyError(f"Missing expected metric column from {candidates}")

    best_row = max(
        rows,
        key=lambda r: _get_col(r, ("metrics/mAP50(B)", "metrics/mAP50")),
    )
    return {
        "best_epoch": _get_col(best_row, ("epoch",)),
        "precision": _get_col(best_row, ("metrics/precision(B)", "metrics/precision")),
        "recall": _get_col(best_row, ("metrics/recall(B)", "metrics/recall")),
        "map50": _get_col(best_row, ("metrics/mAP50(B)", "metrics/mAP50")),
        "map50_95": _get_col(best_row, ("metrics/mAP50-95(B)", "metrics/mAP50-95")),
    }


def aggregate_seed_metrics(seed_metrics: Sequence[Mapping[str, float]]) -> dict[str, dict[str, float]]:
    """Aggregate mean and sample std (ddof=1) across seeds (Task K)."""
    if not seed_metrics:
        raise ValueError("seed_metrics cannot be empty")
    keys = ("precision", "recall", "map50", "map50_95")
    summary: dict[str, dict[str, float]] = {}
    for key in keys:
        vals = [float(m[key]) for m in seed_metrics]
        n = len(vals)
        mean = sum(vals) / n
        if n > 1:
            var = sum((v - mean) ** 2 for v in vals) / (n - 1)
            std = math.sqrt(var)
        else:
            std = 0.0
        summary[key] = {
            "mean": round(mean, 6),
            "std": round(std, 6),
            "min": round(min(vals), 6),
            "max": round(max(vals), 6),
            "n": n,
        }
    return summary


def collect_environment_readiness(
    python_exe: str = sys.executable,
    requirements_training_path: Path | None = None,
) -> dict[str, Any]:
    """Collect real Python/CUDA/pip check status without masking issues (Task H)."""
    pip_proc = subprocess.run(
        [python_exe, "-m", "pip", "check"],
        capture_output=True,
        text=True,
        check=False,
    )
    cuda_info: dict[str, Any] = {"available": False}
    try:
        import torch

        cuda_info["torch_version"] = torch.__version__
        cuda_info["available"] = bool(torch.cuda.is_available())
        if cuda_info["available"]:
            cuda_info["device_name"] = torch.cuda.get_device_name(0)
            cuda_info["cuda_version"] = torch.version.cuda
    except Exception as exc:  # pragma: no cover
        cuda_info["error"] = str(exc)

    req_findings: list[str] = []
    if requirements_training_path and requirements_training_path.is_file():
        req_text = requirements_training_path.read_text(encoding="utf-8")
        try:
            import numpy as np

            if "numpy>=1.24.0,<2.0.0" in req_text and int(np.__version__.split(".")[0]) >= 2:
                req_findings.append(
                    f"requirements-training.txt pins numpy<2.0.0, but active runtime has numpy=={np.__version__}"
                )
        except Exception:
            pass

    return {
        "python_version": platform.python_version(),
        "python_executable": python_exe,
        "platform": platform.platform(),
        "cuda": cuda_info,
        "pip_check_exit_code": pip_proc.returncode,
        "pip_check_output": (pip_proc.stdout or pip_proc.stderr).strip(),
        "requirement_mismatches": req_findings,
        "status": "WARN_DEPENDENCY_MISMATCH" if (pip_proc.returncode != 0 or req_findings) else "PASS",
    }

