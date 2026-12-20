"""Hardened D-Fire training readiness, preflight, and artifact management (V1.2).

Implements fail-closed dataset integrity verification, manifest SHA lock,
immutable isolated training working-copy preparation, Reserved Test membership
verification, LSH near-duplicate screening, official parent checkpoint
provenance validation, persistent run storage layout, full-binding execution
guard, drift detection, environment lock parity, resume validation, and
protocol-compliant seed-metric aggregation.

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
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

import cv2
import numpy as np

LEGACY_DEMO_CHECKPOINT_SHA256 = (
    "b91633799ceb052c814b4f8b77a37efc9a40f002d528df97d74463585fa4f28f"
)
EXPECTED_MANIFEST_SHA256 = (
    "8ff32812724981b59d0f37d9d65a6260531eb3ed2c9c646a8046d1df2a0c6bc6"
)
EXPECTED_APPROVAL_SCOPE = "dfire_6_run_official_baseline_matrix"
DEFAULT_ARTIFACTS_ROOT = Path(
    os.environ.get("FIREWATCH_ARTIFACTS_ROOT", r"D:\workspace\FIREWATCH_TRAINING_ARTIFACTS")
)
MANIFEST_PREFIX = "datasets/dfire_author_linked_kaggle_v1/data/"
VALID_CLASS_IDS = frozenset({0, 1})  # 0=smoke, 1=fire
VALID_SPLITS = frozenset({"train", "val"})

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


def compute_effective_config_sha256(config: Mapping[str, Any]) -> str:
    """Compute deterministic SHA-256 of canonicalized effective config."""
    canonical = json.dumps(config, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def atomic_write_json(path: Path, payload: Any) -> None:
    """Write JSON atomically via unique temporary file and os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(
        f"{path.suffix}.tmp.{os.getpid()}.{uuid.uuid4().hex[:8]}"
    )
    try:
        tmp_path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        os.replace(tmp_path, path)
    finally:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass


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


def _validate_run_id(run_id: str) -> None:
    """Reject empty or path-traversal run IDs."""
    if not run_id or not run_id.strip():
        raise ValueError("run_id cannot be empty")
    if ".." in run_id or "/" in run_id or "\\" in run_id or ":" in run_id:
        raise ValueError(f"Unsafe run_id rejected (path traversal risk): {run_id}")


def _compute_dhash(image_path: Path) -> int | None:
    """Compute 64-bit difference hash (dHash) for near-duplicate screening."""
    img = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
    if img is None or img.size == 0:
        return None
    resized = cv2.resize(img, (9, 8), interpolation=cv2.INTER_AREA)
    diff = resized[:, 1:] > resized[:, :-1]
    bits = 0
    for val in diff.flatten():
        bits = (bits << 1) | int(bool(val))
    return bits


def verify_working_copy_isolation(
    working_copy_root: Path,
    relative_paths: Sequence[str],
) -> dict[str, Any]:
    """Verify working copy files are physical copies (no symlinks or hardlinks)."""
    violations: list[dict[str, str]] = []
    checked = 0
    for rel in relative_paths:
        target = _resolve_under_root(working_copy_root, rel)
        if target is None or not target.exists():
            violations.append({"relative_path": rel, "reason": "WORKING_COPY_FILE_MISSING"})
            continue
        checked += 1
        if target.is_symlink():
            violations.append({"relative_path": rel, "reason": "UNSAFE_SYMLINK_REJECTED"})
            continue
        st = target.stat()
        if st.st_nlink > 1:
            violations.append({"relative_path": rel, "reason": "UNSAFE_HARDLINK_REJECTED"})
    return {
        "status": "PASS" if not violations else "FAIL",
        "checked_files": checked,
        "violation_count": len(violations),
        "violations": violations[:50],
    }


def prepare_isolated_training_working_copy(
    source_dataset_root: Path,
    working_copy_root: Path,
    relative_paths: Sequence[str],
) -> dict[str, Any]:
    """Create an isolated physical working copy so trainer never mutates source data."""
    if source_dataset_root.resolve() == working_copy_root.resolve():
        raise ValueError("working_copy_root must be distinct from source_dataset_root")
    if working_copy_root.exists() and any(working_copy_root.iterdir()):
        raise FileExistsError(
            f"Working copy directory already exists and is non-empty: {working_copy_root}"
        )
    working_copy_root.mkdir(parents=True, exist_ok=True)
    copied = 0
    for rel in relative_paths:
        src = _resolve_under_root(source_dataset_root, rel)
        dst = _resolve_under_root(working_copy_root, rel)
        if src is None or dst is None or not src.is_file():
            raise FileNotFoundError(f"Cannot copy missing or invalid path: {rel}")
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        copied += 1
    iso = verify_working_copy_isolation(working_copy_root, relative_paths)
    if iso["status"] != "PASS":
        raise RuntimeError(f"Working copy isolation failed: {iso['violations']}")
    return {
        "status": "PASS",
        "copied_files": copied,
        "working_copy_root": str(working_copy_root),
        "isolation": iso,
    }


def build_working_copy_dataset_yaml(
    working_copy_root: Path,
    output_yaml_path: Path,
) -> Path:
    """Write dataset YAML pointing strictly to isolated working copy (no Reserved Test)."""
    import yaml

    wc_resolved = working_copy_root.resolve()
    payload = {
        "path": str(wc_resolved).replace("\\", "/"),
        "train": "train/images",
        "val": "val/images",
        "nc": 2,
        "names": {0: "smoke", 1: "fire"},
    }
    output_yaml_path.parent.mkdir(parents=True, exist_ok=True)
    output_yaml_path.write_text(
        yaml.safe_dump(payload, sort_keys=False), encoding="utf-8"
    )
    return output_yaml_path


def run_mock_execution_pipeline(
    manifest_path: Path,
    source_dataset_root: Path,
    artifacts_root: Path,
    config_path: Path,
    mock_trainer_fn: Any,
    run_id: str | None = None,
    expected_manifest_sha256: str | None = None,
) -> dict[str, Any]:
    """Execute full mock pipeline without calling model.train() (Task 4).

    Flow: manifest integrity -> physical working copy -> dataset YAML ->
    isolation check -> drift guard -> mock_trainer_fn -> persistent artifacts
    -> post-run source immutability check.
    """
    integrity = verify_dfire_dataset_integrity(
        manifest_path=manifest_path,
        dataset_root=source_dataset_root,
        splits=("train", "val"),
        verify_image_decode=True,
        expected_manifest_sha256=expected_manifest_sha256,
    )
    if integrity["status"] != "PASS":
        return {"status": "BLOCKED_INTEGRITY", "integrity": integrity, "mock_executed": False}

    manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
    rel_paths: list[str] = []
    source_hashes_before: dict[str, str] = {}
    for row in manifest_data.get("rows", []):
        if row.get("split") not in ("train", "val"):
            continue
        for key in ("image_path", "label_path"):
            rel = str(row[key])
            rel_paths.append(rel)
            p = _resolve_under_root(source_dataset_root, rel)
            assert p is not None and p.is_file()
            source_hashes_before[rel] = compute_file_sha256(p)

    layout = create_persistent_run_layout(artifacts_root, run_id=run_id)
    wc_root = layout["run_root"] / "working_copy"
    prepare_isolated_training_working_copy(source_dataset_root, wc_root, rel_paths)
    wc_yaml = build_working_copy_dataset_yaml(wc_root, layout["config"] / "working_copy_data.yaml")

    preflight_snapshot = {
        "config_sha256": compute_file_sha256(config_path),
        "dataset_integrity": {"manifest_sha256": integrity["manifest_sha256"]},
    }
    drift = verify_pre_execution_drift(preflight_snapshot, config_path, manifest_path)
    if drift["drift_detected"]:
        return {"status": "BLOCKED_DRIFT", "drift": drift, "mock_executed": False}

    trainer_result = mock_trainer_fn(wc_root, wc_yaml, layout)

    source_mutated: list[str] = []
    for rel, old_sha in source_hashes_before.items():
        p = _resolve_under_root(source_dataset_root, rel)
        if p is None or not p.is_file() or compute_file_sha256(p) != old_sha:
            source_mutated.append(rel)

    receipt_path = layout["receipts"] / "mock_execution_receipt.json"
    receipt = {
        "status": "PASS" if not source_mutated else "FAIL_SOURCE_MUTATED",
        "run_root": str(layout["run_root"]),
        "working_copy_root": str(wc_root),
        "working_copy_yaml": str(wc_yaml),
        "copied_files_count": len(rel_paths),
        "source_mutated_count": len(source_mutated),
        "trainer_result": trainer_result,
        "training_executed": False,
    }
    atomic_write_json(receipt_path, receipt)
    return receipt


def _cluster_near_duplicate_pairs(
    all_pairs: Sequence[tuple[str, str, str, str, int]],
) -> dict[str, Any]:
    """Run Union-Find connected-component clustering over all cross-split pairs."""
    if not all_pairs:
        return {
            "unique_affected_images": 0,
            "unique_train_images": 0,
            "unique_val_images": 0,
            "unique_test_images": 0,
            "train_val_pairs": 0,
            "train_test_pairs": 0,
            "val_test_pairs": 0,
            "total_components": 0,
            "largest_component_size": 0,
            "component_size_distribution": {
                "size_2": 0, "size_3_5": 0, "size_6_20": 0, "size_21_100": 0, "size_gt_100": 0
            },
            "top_components": [],
            "leakage_resolution_proposal": {
                "status": "NO_CANDIDATES",
                "train_images_affected": 0,
                "val_images_affected": 0,
                "reserved_test_untouched": True,
            },
        }

    parent: dict[tuple[str, str], tuple[str, str]] = {}

    def find(node: tuple[str, str]) -> tuple[str, str]:
        while parent.get(node, node) != node:
            parent[node] = parent.get(parent[node], parent[node])
            node = parent[node]
        return node

    def union(a: tuple[str, str], b: tuple[str, str]) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    train_val_pairs = 0
    train_test_pairs = 0
    val_test_pairs = 0
    for sp_a, path_a, sp_b, path_b, _ in all_pairs:
        na, nb = (sp_a, path_a), (sp_b, path_b)
        parent.setdefault(na, na)
        parent.setdefault(nb, nb)
        union(na, nb)
        pair_splits = tuple(sorted((sp_a, sp_b)))
        if pair_splits == ("train", "val"):
            train_val_pairs += 1
        elif pair_splits == ("test", "train"):
            train_test_pairs += 1
        elif pair_splits == ("test", "val"):
            val_test_pairs += 1

    comps: dict[tuple[str, str], list[tuple[str, str]]] = {}
    for node in parent:
        comps.setdefault(find(node), []).append(node)

    dist = {"size_2": 0, "size_3_5": 0, "size_6_20": 0, "size_21_100": 0, "size_gt_100": 0}
    for members in comps.values():
        sz = len(members)
        if sz == 2:
            dist["size_2"] += 1
        elif 3 <= sz <= 5:
            dist["size_3_5"] += 1
        elif 6 <= sz <= 20:
            dist["size_6_20"] += 1
        elif 21 <= sz <= 100:
            dist["size_21_100"] += 1
        else:
            dist["size_gt_100"] += 1

    unique_train = sum(1 for sp, _ in parent if sp == "train")
    unique_val = sum(1 for sp, _ in parent if sp == "val")
    unique_test = sum(1 for sp, _ in parent if sp == "test")

    sorted_comps = sorted(comps.values(), key=len, reverse=True)
    top_components = []
    for idx, members in enumerate(sorted_comps[:25], start=1):
        splits_count = {
            "train": sum(1 for sp, _ in members if sp == "train"),
            "val": sum(1 for sp, _ in members if sp == "val"),
            "test": sum(1 for sp, _ in members if sp == "test"),
        }
        rep_sp, rep_path = sorted(members)[0]
        top_components.append(
            {
                "component_id": f"ND_COMP_{idx:03d}",
                "size": len(members),
                "splits": splits_count,
                "representative": {"split": rep_sp, "path": rep_path},
                "sample_members": [{"split": sp, "path": p} for sp, p in sorted(members)[:10]],
                "review_categories": [
                    "CONFIRMED_DUPLICATE",
                    "CONFIRMED_SAME_SOURCE",
                    "CONFIRMED_SAME_SCENE",
                    "FALSE_CANDIDATE",
                    "UNCERTAIN",
                ],
                "review_status": "PENDING_HUMAN_REVIEW",
            }
        )

    return {
        "unique_affected_images": len(parent),
        "unique_train_images": unique_train,
        "unique_val_images": unique_val,
        "unique_test_images": unique_test,
        "train_val_pairs": train_val_pairs,
        "train_test_pairs": train_test_pairs,
        "val_test_pairs": val_test_pairs,
        "total_components": len(comps),
        "largest_component_size": len(sorted_comps[0]) if sorted_comps else 0,
        "component_size_distribution": dist,
        "top_components": top_components,
        "leakage_resolution_proposal": {
            "status": "PROPOSED_PENDING_HUMAN_REVIEW",
            "policy": "Keep Reserved Test (4306) immutable; review connected components by representative + priority edges; isolate confirmed cross-split leakage from Train/Val in a future approved cohort revision.",
            "train_images_affected": unique_train,
            "val_images_affected": unique_val,
            "reserved_test_untouched": True,
        },
    }


def screen_cross_split_near_duplicates(
    split_image_paths: Mapping[str, Sequence[tuple[str, Path]]],
    max_hamming_distance: int = 2,
    max_candidates_recorded: int = 200,
    image_sha_map: Mapping[str, str] | None = None,
    source_meta_map: Mapping[str, str] | None = None,
    inventory_output_path: Path | None = None,
) -> dict[str, Any]:
    """Screen cross-split near-duplicates via 64-bit dHash + LSH, export full CSV & cluster."""
    items: list[tuple[str, str, Path]] = []
    for split, entries in split_image_paths.items():
        for rel, path in entries:
            items.append((split, rel, path))

    def _hash_item(item: tuple[str, str, Path]) -> tuple[str, str, int | None]:
        sp, rel, p = item
        return sp, rel, _compute_dhash(p)

    hashed: list[tuple[str, str, int]] = []
    decode_failures: list[str] = []
    with ThreadPoolExecutor(max_workers=min(8, max(1, os.cpu_count() or 4))) as pool:
        for sp, rel, dh in pool.map(_hash_item, items):
            if dh is not None:
                hashed.append((sp, rel, dh))
            else:
                decode_failures.append(rel)

    if decode_failures:
        return {
            "executed": True,
            "total_input_images": len(items),
            "hashed_images": len(hashed),
            "decode_failures_count": len(decode_failures),
            "decode_failures_sample": decode_failures[:20],
            "pending_human_review_count": 0,
            "status": "FAIL_DECODE_INCOMPLETE",
        }

    buckets: dict[tuple[int, int], list[int]] = {}
    for idx, (_, _, dh) in enumerate(hashed):
        for band in range(4):
            key = (band, (dh >> (band * 16)) & 0xFFFF)
            buckets.setdefault(key, []).append(idx)

    seen_pairs: set[tuple[int, int]] = set()
    all_pairs: list[tuple[str, str, str, str, int]] = []
    preview_candidates: list[dict[str, Any]] = []

    for idx_a, (sp_a, rel_a, dh_a) in enumerate(hashed):
        cand_indices: set[int] = set()
        for band in range(4):
            key = (band, (dh_a >> (band * 16)) & 0xFFFF)
            for idx_b in buckets.get(key, ()):
                if idx_b > idx_a:
                    cand_indices.add(idx_b)
        for idx_b in cand_indices:
            sp_b, rel_b, dh_b = hashed[idx_b]
            if sp_a == sp_b:
                continue
            pair = (idx_a, idx_b)
            if pair in seen_pairs:
                continue
            seen_pairs.add(pair)
            dist = (dh_a ^ dh_b).bit_count()
            if dist <= max_hamming_distance:
                all_pairs.append((sp_a, rel_a, sp_b, rel_b, dist))
                if len(preview_candidates) < max_candidates_recorded:
                    preview_candidates.append(
                        {
                            "pair_id": f"ND_{len(all_pairs):06d}",
                            "split_a": sp_a,
                            "path_a": rel_a,
                            "split_b": sp_b,
                            "path_b": rel_b,
                            "dhash_distance": dist,
                            "status": "PENDING_HUMAN_REVIEW",
                        }
                    )

    full_inv_sha: str | None = None
    full_inv_str: str | None = None
    if inventory_output_path is not None:
        inventory_output_path.parent.mkdir(parents=True, exist_ok=True)
        with inventory_output_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(
                [
                    "pair_id",
                    "split_a",
                    "path_a",
                    "sha256_a",
                    "source_a",
                    "split_b",
                    "path_b",
                    "sha256_b",
                    "source_b",
                    "dhash_distance",
                    "review_status",
                ]
            )
            sha_map = image_sha_map or {}
            src_map = source_meta_map or {}
            for idx, (sp_a, rel_a, sp_b, rel_b, dist) in enumerate(all_pairs, start=1):
                writer.writerow(
                    [
                        f"ND_{idx:06d}",
                        sp_a,
                        rel_a,
                        sha_map.get(rel_a, ""),
                        src_map.get(rel_a, ""),
                        sp_b,
                        rel_b,
                        sha_map.get(rel_b, ""),
                        src_map.get(rel_b, ""),
                        dist,
                        "PENDING_HUMAN_REVIEW",
                    ]
                )
        full_inv_sha = compute_file_sha256(inventory_output_path)
        full_inv_str = str(inventory_output_path)

    clustering = _cluster_near_duplicate_pairs(all_pairs)
    total_candidates = len(all_pairs)
    return {
        "executed": True,
        "total_input_images": len(items),
        "hashed_images": len(hashed),
        "decode_failures_count": 0,
        "max_hamming_distance": max_hamming_distance,
        "pending_human_review_count": total_candidates,
        "recorded_candidates_count": len(preview_candidates),
        "full_inventory_path": full_inv_str,
        "full_inventory_sha256": full_inv_sha,
        "clustering": clustering,
        "candidates": preview_candidates,
        "status": "PASS" if total_candidates == 0 else "PENDING_HUMAN_REVIEW",
    }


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


def verify_ultralytics_args_compatibility(config: Mapping[str, Any]) -> dict[str, Any]:
    """Verify training & augmentation keys against installed Ultralytics DEFAULT_CFG."""
    try:
        from ultralytics.cfg import DEFAULT_CFG_DICT
    except Exception as exc:
        return {"status": "FAIL", "reason": f"ULTRALYTICS_IMPORT_ERROR: {exc}", "unknown_args": []}

    hp = dict(config.get("training_hyperparameters", {}))
    aug = dict(config.get("augmentation", {}))
    hp.pop("seeds", None)
    combined = {**hp, **aug}
    unknown = sorted(k for k in combined if k not in DEFAULT_CFG_DICT)
    return {
        "status": "PASS" if not unknown else "FAIL",
        "checked_args_count": len(combined),
        "unknown_args": unknown,
    }


def validate_training_config(
    config: Mapping[str, Any],
    artifacts_root: Path | None = None,
) -> dict[str, Any]:
    """Validate training configuration schema, types, and protocol ranges."""
    errors: list[str] = []
    hp = config.get("training_hyperparameters")
    if not isinstance(hp, Mapping):
        errors.append("MISSING_TRAINING_HYPERPARAMETERS")
        hp = {}

    models = config.get("models")
    if not isinstance(models, Mapping) or len(models) == 0:
        errors.append("EMPTY_OR_MISSING_MODELS")

    seeds = hp.get("seeds")
    if not isinstance(seeds, list) or len(seeds) == 0:
        errors.append("EMPTY_OR_MISSING_SEEDS")
    elif len(set(seeds)) != len(seeds):
        errors.append("DUPLICATE_SEEDS_IN_CONFIG")

    epochs = hp.get("epochs")
    if not isinstance(epochs, int) or epochs <= 0:
        errors.append("INVALID_EPOCHS")

    batch = hp.get("batch")
    if not isinstance(batch, int) or batch <= 0:
        errors.append("INVALID_BATCH_SIZE")

    imgsz = hp.get("imgsz")
    if imgsz not in (320, 416, 640, 832):
        errors.append(f"INVALID_IMGSZ_{imgsz}")

    fraction = hp.get("fraction", 1.0)
    if not isinstance(fraction, (int, float)) or not (0.0 < float(fraction) <= 1.0):
        errors.append("INVALID_FRACTION")

    lr0 = hp.get("lr0", 0.01)
    if not isinstance(lr0, (int, float)) or float(lr0) <= 0.0:
        errors.append("INVALID_LR0")

    momentum = hp.get("momentum", 0.937)
    if not isinstance(momentum, (int, float)) or not (0.0 < float(momentum) < 1.0):
        errors.append("INVALID_MOMENTUM")

    root_to_check = artifacts_root or Path(str(config.get("artifacts_root", "")))
    if not str(root_to_check):
        errors.append("MISSING_ARTIFACTS_ROOT")
    else:
        temp_dir = Path(
            os.environ.get("TEMP", "") or os.environ.get("TMP", "") or "/tmp"
        ).resolve()
        try:
            root_to_check.resolve().relative_to(temp_dir)
            errors.append("ARTIFACTS_ROOT_INSIDE_TEMP")
        except ValueError:
            pass

    return {
        "status": "PASS" if not errors else "FAIL",
        "error_count": len(errors),
        "errors": errors,
    }


def verify_dfire_dataset_integrity(
    manifest_path: Path,
    dataset_root: Path,
    splits: Sequence[str] = ("train", "val"),
    verify_image_decode: bool = True,
    max_issues_recorded: int = 200,
    expected_manifest_sha256: str | None = None,
) -> dict[str, Any]:
    """Perform fail-closed physical SHA-256 and manifest-lock checks."""
    if not manifest_path.is_file():
        return {
            "status": "FAIL",
            "manifest_path": str(manifest_path),
            "manifest_lock_status": "MANIFEST_MISSING",
            "total_issue_count": 1,
            "issue_count": 1,
            "issues": [{"source_id": "MANIFEST", "relative_path": str(manifest_path), "split": "all", "reason": "MANIFEST_FILE_MISSING"}],
        }

    manifest_sha = compute_file_sha256(manifest_path)
    manifest_lock_ok = True
    if expected_manifest_sha256 and manifest_sha != expected_manifest_sha256:
        manifest_lock_ok = False

    manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
    rows = manifest_data.get("rows", [])
    schema_errors: list[str] = []
    if not isinstance(rows, list) or len(rows) == 0:
        schema_errors.append("EMPTY_OR_INVALID_MANIFEST_ROWS")

    issues: list[dict[str, str]] = []
    total_issue_count = 0
    split_counts: dict[str, int] = {s: 0 for s in splits}
    unknown_splits = 0
    missing_label_sha_in_manifest = 0
    checked_rows = 0
    physical_image_hashes: dict[str, dict[str, str]] = {s: {} for s in splits}

    def record_issue(source_id: str, rel_path: str, split: str, reason: str) -> None:
        nonlocal total_issue_count
        total_issue_count += 1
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

    if not manifest_lock_ok:
        record_issue("MANIFEST", str(manifest_path), "all", "MANIFEST_SHA256_MISMATCH")

    for row in rows:
        split = str(row.get("split", ""))
        if split not in split_counts:
            if split not in VALID_SPLITS:
                unknown_splits += 1
                record_issue(str(row.get("source_group_id") or "ROW"), str(row.get("image_path", "")), split, f"UNKNOWN_SPLIT_{split}")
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

    empty_splits = [s for s, cnt in split_counts.items() if cnt == 0]
    if empty_splits:
        schema_errors.append(f"EMPTY_SPLITS_{','.join(empty_splits)}")

    passed = (
        manifest_lock_ok
        and not schema_errors
        and checked_rows > 0
        and total_issue_count == 0
        and missing_label_sha_in_manifest == 0
        and unknown_splits == 0
    )
    return {
        "status": "PASS" if passed else "FAIL",
        "manifest_path": str(manifest_path),
        "manifest_sha256": manifest_sha,
        "manifest_lock_status": "LOCKED_MATCH" if manifest_lock_ok else "MANIFEST_SHA256_MISMATCH",
        "schema_errors": schema_errors,
        "dataset_root": str(dataset_root),
        "checked_rows": checked_rows,
        "split_counts": split_counts,
        "total_issue_count": total_issue_count,
        "issue_count": total_issue_count,
        "recorded_issues_count": len(issues),
        "missing_label_sha_in_manifest": missing_label_sha_in_manifest,
        "issues": issues,
        "physical_image_hashes": physical_image_hashes,
    }


def verify_reserved_test_membership(
    reserved_test_manifest_path: Path | None,
    dataset_root: Path,
    expected_manifest_sha256: str | None = None,
) -> dict[str, Any]:
    """Verify Reserved Test exact filename membership and image/label SHA-256."""
    if reserved_test_manifest_path is None or not reserved_test_manifest_path.is_file():
        return {
            "status": "BLOCKED_TEST_PROVENANCE",
            "reason": "RESERVED_TEST_MANIFEST_MISSING",
            "reserved_test_membership_verified": False,
        }

    manifest_sha = compute_file_sha256(reserved_test_manifest_path)
    if expected_manifest_sha256 and manifest_sha != expected_manifest_sha256:
        return {
            "status": "BLOCKED_TEST_PROVENANCE",
            "manifest_sha256": manifest_sha,
            "expected_manifest_sha256": expected_manifest_sha256,
            "reason": "RESERVED_TEST_MANIFEST_SHA256_MISMATCH",
            "reserved_test_membership_verified": False,
        }

    data = json.loads(reserved_test_manifest_path.read_text(encoding="utf-8"))
    rows = data.get("rows", [])
    expected_count = int(data.get("expected_count", 0))
    if not rows or expected_count <= 0 or len(rows) != expected_count:
        return {
            "status": "BLOCKED_TEST_PROVENANCE",
            "manifest_sha256": manifest_sha,
            "reason": "RESERVED_TEST_MANIFEST_COUNT_INVALID",
            "reserved_test_membership_verified": False,
        }

    test_img_dir = dataset_root / "test" / "images"
    test_lbl_dir = dataset_root / "test" / "labels"
    if not test_img_dir.is_dir():
        return {
            "status": "FAIL",
            "manifest_sha256": manifest_sha,
            "reason": "RESERVED_TEST_IMAGES_DIR_MISSING",
            "reserved_test_membership_verified": False,
        }

    actual_files = {
        p.name: p
        for p in test_img_dir.iterdir()
        if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp"}
    }
    expected_names = {str(r.get("filename", "")) for r in rows}
    missing_files = sorted(expected_names - set(actual_files.keys()))
    unexpected_files = sorted(set(actual_files.keys()) - expected_names)

    image_hash_mismatches = 0
    label_hash_mismatches = 0
    missing_hashes_in_manifest = 0
    seen_shas: set[str] = set()
    duplicate_shas = 0

    for r in rows:
        fname = str(r.get("filename", ""))
        exp_img_sha = r.get("image_sha256")
        exp_lbl_sha = r.get("label_sha256")
        lbl_name = str(r.get("label_filename", ""))
        if not exp_img_sha or not exp_lbl_sha:
            missing_hashes_in_manifest += 1
            continue
        ip = actual_files.get(fname)
        if ip is not None:
            act_sha = compute_file_sha256(ip)
            if act_sha in seen_shas:
                duplicate_shas += 1
            seen_shas.add(act_sha)
            if act_sha != exp_img_sha:
                image_hash_mismatches += 1
        lp = test_lbl_dir / lbl_name
        if not lp.is_file() or compute_file_sha256(lp) != exp_lbl_sha:
            label_hash_mismatches += 1

    passed = (
        len(missing_files) == 0
        and len(unexpected_files) == 0
        and image_hash_mismatches == 0
        and label_hash_mismatches == 0
        and missing_hashes_in_manifest == 0
        and duplicate_shas == 0
    )
    return {
        "status": "PASS" if passed else "FAIL",
        "manifest_path": str(reserved_test_manifest_path),
        "manifest_sha256": manifest_sha,
        "author_list_sha256": data.get("author_list_sha256"),
        "expected_count": expected_count,
        "actual_count": len(actual_files),
        "missing_files_count": len(missing_files),
        "unexpected_files_count": len(unexpected_files),
        "image_hash_mismatches": image_hash_mismatches,
        "label_hash_mismatches": label_hash_mismatches,
        "missing_hashes_in_manifest": missing_hashes_in_manifest,
        "duplicate_shas": duplicate_shas,
        "reserved_test_membership_verified": passed,
    }


def verify_splits_and_leakage(
    manifest_path: Path,
    dataset_root: Path,
    reserved_test_dir: Path | None = None,
    expected_reserved_test_count: int = 4306,
    reserved_test_manifest_path: Path | None = None,
    expected_reserved_test_manifest_sha256: str | None = None,
    screen_near_duplicates: bool = True,
    dhash_max_distance: int = 2,
    inventory_output_path: Path | None = None,
) -> dict[str, Any]:
    """Verify split disjointness, Reserved Test membership, and near-duplicate screening."""
    manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
    rows = manifest_data.get("rows", [])

    split_shas: dict[str, dict[str, list[str]]] = {"train": {}, "val": {}, "test": {}}
    split_sources: dict[str, set[str]] = {"train": set(), "val": set()}
    split_scenes: dict[str, set[str]] = {"train": set(), "val": set()}
    split_img_paths: dict[str, list[tuple[str, Path]]] = {"train": [], "val": [], "test": []}
    image_sha_map: dict[str, str] = {}
    source_meta_map: dict[str, str] = {}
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
        split_img_paths[split].append((img_rel, img_path))
        image_sha_map[img_rel] = sha
        if row.get("source_group_id"):
            split_sources[split].add(str(row["source_group_id"]))
            source_meta_map[img_rel] = str(row["source_group_id"])
        if row.get("scene_group_id"):
            split_scenes[split].add(str(row["scene_group_id"]))

    test_dir = reserved_test_dir or (dataset_root / "test" / "images")
    test_images: list[Path] = []
    if test_dir.is_dir():
        test_images = sorted(
            p for p in test_dir.iterdir()
            if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp"}
        )
    for test_img in test_images:
        sha = compute_file_sha256(test_img)
        t_key = str(test_img.name)
        split_shas["test"].setdefault(sha, []).append(t_key)
        split_img_paths["test"].append((t_key, test_img))
        image_sha_map[t_key] = sha
        source_meta_map[t_key] = "dfire_reserved_test"

    if reserved_test_manifest_path is not None:
        test_membership = verify_reserved_test_membership(
            reserved_test_manifest_path=reserved_test_manifest_path,
            dataset_root=dataset_root,
            expected_manifest_sha256=expected_reserved_test_manifest_sha256,
        )
        test_ok = bool(test_membership.get("reserved_test_membership_verified"))
    else:
        test_ok = len(test_images) == expected_reserved_test_count and len(test_images) > 0
        test_membership = {
            "status": "PASS" if test_ok else "FAIL",
            "reserved_test_membership_verified": test_ok,
            "actual_count": len(test_images),
            "expected_count": expected_reserved_test_count,
        }

    train_set = set(split_shas["train"].keys())
    val_set = set(split_shas["val"].keys())
    test_set = set(split_shas["test"].keys())

    train_val_overlap = sorted(train_set & val_set)
    train_test_overlap = sorted(train_set & test_set)
    val_test_overlap = sorted(val_set & test_set)
    source_overlap = sorted(split_sources["train"] & split_sources["val"])
    scene_overlap = sorted(split_scenes["train"] & split_scenes["val"])

    if screen_near_duplicates:
        near_dup = screen_cross_split_near_duplicates(
            split_img_paths,
            max_hamming_distance=dhash_max_distance,
            image_sha_map=image_sha_map,
            source_meta_map=source_meta_map,
            inventory_output_path=inventory_output_path,
        )
        near_dup["firesmokelabeler_quarantine_proposal"] = (
            "175 frames (110 train posVideo7.876* + 65 val testpos03.819*) isolated for future VN/FireSmokeLabeler revision"
        )
    else:
        near_dup = {
            "executed": False,
            "status": "NOT_RUN",
            "pending_human_review_count": 0,
            "candidates": [],
            "firesmokelabeler_quarantine_proposal": (
                "175 frames (110 train posVideo7.876* + 65 val testpos03.819*) isolated for future VN/FireSmokeLabeler revision"
            ),
        }

    intra_dups = {
        s: sum(len(paths) - 1 for paths in sha_map.values() if len(paths) > 1)
        for s, sha_map in split_shas.items()
    }

    near_dup_ok = (
        bool(near_dup.get("executed"))
        and near_dup.get("status") != "FAIL_DECODE_INCOMPLETE"
        and int(near_dup.get("pending_human_review_count", 0)) == 0
    )
    passed = (
        test_ok
        and near_dup_ok
        and not unreadable_files
        and not train_val_overlap
        and not train_test_overlap
        and not val_test_overlap
        and not source_overlap
        and not scene_overlap
        and all(v == 0 for v in intra_dups.values())
    )

    if not near_dup.get("executed"):
        status_str = "BLOCKED_NEAR_DUPLICATE_NOT_RUN"
    elif near_dup.get("status") == "FAIL_DECODE_INCOMPLETE":
        status_str = "FAIL_DECODE_INCOMPLETE"
    elif not (
        test_ok
        and not unreadable_files
        and not train_val_overlap
        and not train_test_overlap
        and not val_test_overlap
        and not source_overlap
        and not scene_overlap
        and all(v == 0 for v in intra_dups.values())
    ):
        status_str = "FAIL"
    elif near_dup.get("pending_human_review_count", 0) > 0:
        status_str = "PENDING_HUMAN_REVIEW"
    else:
        status_str = "PASS"

    return {
        "status": status_str,
        "reserved_test_dir": str(test_dir),
        "reserved_test_count": len(test_images),
        "expected_reserved_test_count": expected_reserved_test_count,
        "reserved_test_membership_verified": test_ok,
        "reserved_test_membership": test_membership,
        "unreadable_file_count": len(unreadable_files),
        "train_val_sha_overlap": len(train_val_overlap),
        "train_test_sha_overlap": len(train_test_overlap),
        "val_test_sha_overlap": len(val_test_overlap),
        "source_group_overlap": len(source_overlap),
        "scene_group_overlap": len(scene_overlap),
        "intra_split_duplicates": intra_dups,
        "near_duplicate_screening": near_dup,
        "provenance_scope": "D-Fire static/linked frames; VN & FireSmokeLabeler excluded from training cohort",
    }


def verify_parent_checkpoint(
    model_key: str,
    checkpoint_path: Path,
    provenance_registry: Mapping[str, Mapping[str, Any]] = OFFICIAL_PARENT_PROVENANCE,
) -> dict[str, Any]:
    """Verify official parent checkpoint provenance, size, SHA-256, and head contract."""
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

    if actual_size != int(spec["expected_size_bytes"]) or actual_sha != str(spec["expected_sha256"]):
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
    """Create persistent run directory layout outside %TEMP%."""
    resolved_root = artifacts_root.resolve()
    temp_dir = Path(os.environ.get("TEMP", "") or os.environ.get("TMP", "") or "/tmp").resolve()
    try:
        resolved_root.relative_to(temp_dir)
        raise ValueError(f"Persistent artifacts root cannot live inside TEMP: {resolved_root}")
    except ValueError as exc:
        if "Persistent artifacts root cannot live inside TEMP" in str(exc):
            raise

    rid = run_id or f"run_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_{uuid.uuid4().hex[:8]}"
    _validate_run_id(rid)
    runs_base = (resolved_root / "runs").resolve()
    run_root = (runs_base / rid).resolve()
    try:
        run_root.relative_to(runs_base)
    except ValueError as exc:
        raise ValueError(f"Run root escaped artifacts_root: {run_root}") from exc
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
    expected_effective_config_sha256: str | None = None,
    expected_manifest_sha256: str | None = None,
    expected_reserved_test_manifest_sha256: str | None = None,
    expected_parent_sha256: Mapping[str, str] | None = None,
    expected_source_sha: str | None = None,
    expected_env_lock_sha256: str | None = None,
    expected_artifacts_root: str | None = None,
) -> dict[str, Any]:
    """Fail-closed training execution guard requiring full expected bindings (Task 4)."""
    if not execute:
        return {
            "authorized": False,
            "mode": "DRY_RUN",
            "reason": "EXECUTION_NOT_REQUESTED_DRY_RUN_ONLY",
        }
    if not preflight_passed:
        return {"authorized": False, "mode": "BLOCKED", "reason": "PREFLIGHT_FAILED"}

    expected_bindings = {
        "CONFIG_SHA256": expected_config_sha256,
        "EFFECTIVE_CONFIG_SHA256": expected_effective_config_sha256,
        "MANIFEST_SHA256": expected_manifest_sha256,
        "RESERVED_TEST_MANIFEST_SHA256": expected_reserved_test_manifest_sha256,
        "PARENT_SHA256": expected_parent_sha256,
        "TESTED_SOURCE_SHA": expected_source_sha,
        "ENV_LOCK_SHA256": expected_env_lock_sha256,
        "ARTIFACTS_ROOT": expected_artifacts_root,
    }
    for label, val in expected_bindings.items():
        if not val:
            return {
                "authorized": False,
                "mode": "BLOCKED",
                "reason": f"MISSING_EXPECTED_BINDING_{label}",
            }

    if approval_path is None or not approval_path.is_file():
        return {"authorized": False, "mode": "BLOCKED", "reason": "APPROVAL_FILE_MISSING"}

    try:
        approval = json.loads(approval_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {"authorized": False, "mode": "BLOCKED", "reason": f"APPROVAL_FILE_INVALID_JSON: {exc}"}

    if approval.get("training_authorized") is not True or approval.get("status") != "APPROVED":
        return {"authorized": False, "mode": "BLOCKED", "reason": "TRAINING_NOT_AUTHORIZED_IN_APPROVAL"}

    if approval.get("scope") != EXPECTED_APPROVAL_SCOPE:
        return {"authorized": False, "mode": "BLOCKED", "reason": "APPROVAL_SCOPE_MISMATCH"}

    required_fields = (
        "approved_by",
        "approved_at_utc",
        "human_approval_ref",
        "config_sha256",
        "effective_config_sha256",
        "manifest_sha256",
        "reserved_test_manifest_sha256",
        "parent_sha256",
        "tested_source_sha",
        "env_lock_sha256",
        "artifacts_root",
    )
    for field_name in required_fields:
        if not approval.get(field_name):
            return {"authorized": False, "mode": "BLOCKED", "reason": f"APPROVAL_MISSING_FIELD_{field_name.upper()}"}

    try:
        datetime.fromisoformat(str(approval["approved_at_utc"]).replace("Z", "+00:00"))
    except ValueError:
        return {"authorized": False, "mode": "BLOCKED", "reason": "APPROVAL_INVALID_TIMESTAMP"}

    checks = [
        ("CONFIG_SHA256", expected_config_sha256, approval.get("config_sha256")),
        ("EFFECTIVE_CONFIG_SHA256", expected_effective_config_sha256, approval.get("effective_config_sha256")),
        ("MANIFEST_SHA256", expected_manifest_sha256, approval.get("manifest_sha256")),
        ("RESERVED_TEST_MANIFEST_SHA256", expected_reserved_test_manifest_sha256, approval.get("reserved_test_manifest_sha256")),
        ("TESTED_SOURCE_SHA", expected_source_sha, approval.get("tested_source_sha")),
        ("ENV_LOCK_SHA256", expected_env_lock_sha256, approval.get("env_lock_sha256")),
        ("ARTIFACTS_ROOT", expected_artifacts_root, approval.get("artifacts_root")),
    ]
    for label, exp_val, act_val in checks:
        if str(act_val) != str(exp_val):
            return {"authorized": False, "mode": "BLOCKED", "reason": f"APPROVAL_{label}_MISMATCH"}

    if dict(approval.get("parent_sha256", {})) != dict(expected_parent_sha256 or {}):
        return {"authorized": False, "mode": "BLOCKED", "reason": "APPROVAL_PARENT_SHA256_MISMATCH"}

    return {
        "authorized": True,
        "mode": "AUTHORIZED",
        "approved_by": approval["approved_by"],
        "approved_at_utc": approval["approved_at_utc"],
        "human_approval_ref": approval["human_approval_ref"],
        "scope": approval["scope"],
    }


def verify_pre_execution_drift(
    preflight_report: Mapping[str, Any],
    config_path: Path,
    manifest_path: Path,
    reserved_test_manifest_path: Path | None = None,
    env_lock_path: Path | None = None,
    parent_paths: Mapping[str, Path] | None = None,
    current_source_sha: str | None = None,
    working_tree_clean: bool | None = None,
) -> dict[str, Any]:
    """Detect any file, source, working-tree, or parent mutation since preflight."""
    drifts: list[str] = []
    if not config_path.is_file() or compute_file_sha256(config_path) != preflight_report.get("config_sha256"):
        drifts.append("CONFIG_SHA_DRIFT")
    if not manifest_path.is_file() or compute_file_sha256(manifest_path) != preflight_report.get("dataset_integrity", {}).get("manifest_sha256"):
        drifts.append("MANIFEST_SHA_DRIFT")
    if reserved_test_manifest_path is not None:
        exp_t = preflight_report.get("split_and_leakage", {}).get("reserved_test_membership", {}).get("manifest_sha256")
        if exp_t and compute_file_sha256(reserved_test_manifest_path) != exp_t:
            drifts.append("RESERVED_TEST_MANIFEST_SHA_DRIFT")
    if env_lock_path is not None:
        exp_e = preflight_report.get("environment_readiness", {}).get("env_lock_sha256")
        if exp_e and compute_file_sha256(env_lock_path) != exp_e:
            drifts.append("ENV_LOCK_SHA_DRIFT")
    if parent_paths is not None:
        preflight_parents = preflight_report.get("parent_checkpoints", {})
        for model_key, p_path in parent_paths.items():
            exp_p = preflight_parents.get(model_key, {}).get("sha256")
            if not p_path.is_file() or (exp_p and compute_file_sha256(p_path) != exp_p):
                drifts.append(f"PARENT_SHA_DRIFT_{model_key.upper()}")
    if current_source_sha is not None:
        exp_s = preflight_report.get("source_provenance", {}).get("source_sha")
        if exp_s and current_source_sha != exp_s:
            drifts.append("SOURCE_SHA_DRIFT")
    if working_tree_clean is False:
        drifts.append("DIRTY_WORKING_TREE")
    return {"drift_detected": bool(drifts), "drifts": drifts}


def validate_resume_request(
    run_dir: Path,
    artifacts_root: Path | None = None,
    expected_architecture: str | None = None,
    expected_seed: int | None = None,
    expected_config_sha256: str | None = None,
    expected_parent_sha256: str | None = None,
    expected_manifest_sha256: str | None = None,
    expected_env_lock_sha256: str | None = None,
    total_epochs: int = 50,
    requested_state_path: Path | None = None,
) -> dict[str, Any]:
    """Validate whether an interrupted official run can safely resume."""
    if artifacts_root is not None:
        runs_base = (artifacts_root.resolve() / "runs").resolve()
        try:
            run_dir.resolve().relative_to(runs_base)
        except ValueError:
            return {"can_resume": False, "reason": "RUN_DIR_OUTSIDE_ARTIFACTS_ROOT"}

    state_path = requested_state_path or (run_dir / "receipts" / "run_state.json")
    if not state_path.is_file():
        return {"can_resume": False, "reason": "RUN_STATE_FILE_MISSING"}

    state_data = json.loads(state_path.read_text(encoding="utf-8"))
    run_id = str(state_data.get("run_id", run_dir.name))
    try:
        _validate_run_id(run_id)
    except ValueError:
        return {"can_resume": False, "reason": "UNSAFE_RUN_ID"}

    state = state_data.get("state")
    if state not in RUN_STATES:
        return {"can_resume": False, "reason": f"UNKNOWN_RUN_STATE_{state}"}
    if state not in ("INTERRUPTED", "FAILED"):
        return {"can_resume": False, "reason": f"STATE_{state}_NOT_RESUMABLE"}

    if expected_architecture and state_data.get("architecture") != expected_architecture:
        return {"can_resume": False, "reason": "RESUME_ARCHITECTURE_MISMATCH"}
    if expected_seed is not None and state_data.get("seed") != expected_seed:
        return {"can_resume": False, "reason": "RESUME_SEED_MISMATCH"}
    if expected_config_sha256 and state_data.get("config_sha256") != expected_config_sha256:
        return {"can_resume": False, "reason": "RESUME_CONFIG_SHA256_MISMATCH"}
    if expected_parent_sha256 and state_data.get("parent_sha256") != expected_parent_sha256:
        return {"can_resume": False, "reason": "RESUME_PARENT_SHA256_MISMATCH"}
    if expected_manifest_sha256 and state_data.get("manifest_sha256") != expected_manifest_sha256:
        return {"can_resume": False, "reason": "RESUME_MANIFEST_SHA256_MISMATCH"}
    if expected_env_lock_sha256 and state_data.get("env_lock_sha256") != expected_env_lock_sha256:
        return {"can_resume": False, "reason": "RESUME_ENV_LOCK_SHA256_MISMATCH"}

    if state_data.get("optimizer_state_present") is not True:
        return {"can_resume": False, "reason": "OPTIMIZER_STATE_MISSING"}

    last_epoch = state_data.get("last_epoch", 0)
    if not isinstance(last_epoch, int) or last_epoch <= 0 or last_epoch >= total_epochs:
        return {"can_resume": False, "reason": "INVALID_EPOCH_PROGRESSION"}

    last_ckpt_raw = state_data.get("last_checkpoint_path")
    if not last_ckpt_raw:
        return {"can_resume": False, "reason": "LAST_CHECKPOINT_PATH_MISSING"}
    last_ckpt = Path(last_ckpt_raw).resolve()
    try:
        last_ckpt.relative_to(run_dir.resolve())
    except ValueError:
        return {"can_resume": False, "reason": "LAST_CHECKPOINT_OUTSIDE_RUN_DIR"}
    if not last_ckpt.is_file():
        return {"can_resume": False, "reason": "LAST_CHECKPOINT_FILE_MISSING"}

    expected_sha = state_data.get("last_checkpoint_sha256")
    if not expected_sha or compute_file_sha256(last_ckpt) != expected_sha:
        return {"can_resume": False, "reason": "LAST_CHECKPOINT_SHA256_MISMATCH"}

    return {
        "can_resume": True,
        "run_id": run_id,
        "state": state,
        "last_checkpoint_path": str(last_ckpt),
        "last_epoch": last_epoch,
    }


def estimate_matrix_resources(
    epochs: int = 50,
    models: Sequence[str] = ("yolov8n", "yolo11n"),
    seeds: Sequence[int] = (42, 123, 456),
    save_period: int = 1,
    checkpoint_size_mb: float = 13.0,
    working_copy_disk_gb: float = 2.0,
    artifacts_root: Path = DEFAULT_ARTIFACTS_ROOT,
) -> dict[str, Any]:
    """Estimate disk footprint including isolated working copy & checkpoints."""
    num_runs = len(models) * len(seeds)
    checkpoints_per_run = epochs + 2
    total_checkpoints = num_runs * checkpoints_per_run
    estimated_ckpt_gb = (total_checkpoints * checkpoint_size_mb) / 1024.0
    estimated_total_gb = round(estimated_ckpt_gb + 1.5 + working_copy_disk_gb, 2)

    target_drive = artifacts_root.drive or str(artifacts_root.resolve())
    usage = shutil.disk_usage(artifacts_root if artifacts_root.exists() else artifacts_root.anchor or ".")
    free_gb = round(usage.free / (1024**3), 2)

    return {
        "num_runs": num_runs,
        "epochs_per_run": epochs,
        "save_period": save_period,
        "checkpoints_per_run": checkpoints_per_run,
        "total_checkpoints": total_checkpoints,
        "working_copy_disk_gb": working_copy_disk_gb,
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


def parse_ultralytics_results_csv(
    csv_path: Path,
    mt2_map50_threshold: float = 0.75,
) -> dict[str, Any]:
    """Parse Ultralytics results.csv and select best epoch per protocol."""
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
    if not rows:
        raise ValueError(f"Empty results CSV: {csv_path}")

    def _get_float(stripped: Mapping[str, str], candidates: Sequence[str], required: bool = True) -> float | None:
        for name in candidates:
            if name in stripped:
                val = float(stripped[name])
                if not math.isfinite(val):
                    raise ValueError(f"Non-finite metric value ({val}) in column {name}")
                return val
        if required:
            raise KeyError(f"Missing expected metric column from {candidates}")
        return None

    parsed_rows: list[dict[str, Any]] = []
    for row in rows:
        stripped = {k.strip(): v.strip() for k, v in row.items() if k}
        epoch = _get_float(stripped, ("epoch",))
        prec = _get_float(stripped, ("metrics/precision(B)", "metrics/precision"))
        rec = _get_float(stripped, ("metrics/recall(B)", "metrics/recall"))
        map50 = _get_float(stripped, ("metrics/mAP50(B)", "metrics/mAP50"))
        map50_95 = _get_float(stripped, ("metrics/mAP50-95(B)", "metrics/mAP50-95"))
        rec_smoke = _get_float(stripped, ("metrics/recall_smoke", "per_class/smoke_recall"), required=False)
        rec_fire = _get_float(stripped, ("metrics/recall_fire", "per_class/fire_recall"), required=False)
        prec_smoke = _get_float(stripped, ("metrics/precision_smoke", "per_class/smoke_precision"), required=False)
        prec_fire = _get_float(stripped, ("metrics/precision_fire", "per_class/fire_precision"), required=False)

        assert epoch is not None and prec is not None and rec is not None and map50 is not None and map50_95 is not None
        min_rec = min(rec_smoke, rec_fire) if (rec_smoke is not None and rec_fire is not None) else rec
        min_prec = min(prec_smoke, prec_fire) if (prec_smoke is not None and prec_fire is not None) else prec

        parsed_rows.append(
            {
                "best_epoch": epoch,
                "precision": prec,
                "recall": rec,
                "map50": map50,
                "map50_95": map50_95,
                "min_class_recall": min_rec,
                "min_class_precision": min_prec,
                "mt2_eligible": map50 >= mt2_map50_threshold,
                "per_class": {
                    "smoke": {"recall": rec_smoke, "precision": prec_smoke},
                    "fire": {"recall": rec_fire, "precision": prec_fire},
                },
            }
        )

    return max(
        parsed_rows,
        key=lambda r: (
            1 if r["mt2_eligible"] else 0,
            r["min_class_recall"],
            r["map50_95"],
            r["min_class_precision"],
            -r["best_epoch"],
        ),
    )


def aggregate_seed_metrics(
    seed_metrics: Sequence[Mapping[str, Any]],
    require_official_three_seeds: bool = False,
) -> dict[str, dict[str, Any]]:
    """Aggregate mean and sample std (ddof=1) across unique seeds."""
    if not seed_metrics:
        raise ValueError("seed_metrics cannot be empty")

    seeds_seen: list[Any] = []
    for item in seed_metrics:
        if "seed" in item:
            if item["seed"] in seeds_seen:
                raise ValueError(f"Duplicate seed rejected: {item['seed']}")
            seeds_seen.append(item["seed"])

    if require_official_three_seeds and len(seed_metrics) != 3:
        raise ValueError(f"Official aggregation requires 3 unique seeds, got {len(seed_metrics)}")

    keys = ("precision", "recall", "map50", "map50_95")
    summary: dict[str, dict[str, Any]] = {}
    for key in keys:
        vals = [float(m[key]) for m in seed_metrics]
        if any(not math.isfinite(v) for v in vals):
            raise ValueError(f"Non-finite value in {key}")
        n = len(vals)
        mean = sum(vals) / n
        if n > 1:
            var = sum((v - mean) ** 2 for v in vals) / (n - 1)
            std: float | None = round(math.sqrt(var), 6)
        else:
            std = None
        summary[key] = {
            "mean": round(mean, 6),
            "std": std,
            "min": round(min(vals), 6),
            "max": round(max(vals), 6),
            "n": n,
        }
    return summary


def collect_environment_readiness(
    python_exe: str = sys.executable,
    requirements_training_path: Path | None = None,
    env_lock_path: Path | None = None,
    expected_env_lock_sha256: str | None = None,
) -> dict[str, Any]:
    """Collect real Python/CUDA/pip check & env-lock parity without masking issues."""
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
        if "numpy>=1.24.0,<2.0.0" in req_text and int(np.__version__.split(".")[0]) >= 2:
            req_findings.append(
                f"requirements-training.txt pins numpy<2.0.0, but active runtime has numpy=={np.__version__}"
            )

    env_lock_sha: str | None = None
    env_lock_status = "NOT_CHECKED"
    if env_lock_path is not None:
        if not env_lock_path.is_file():
            env_lock_status = "LOCK_FILE_MISSING"
            req_findings.append("ENV_LOCK_FILE_MISSING")
        else:
            env_lock_sha = compute_file_sha256(env_lock_path)
            if expected_env_lock_sha256 and env_lock_sha != expected_env_lock_sha256:
                env_lock_status = "LOCK_SHA_MISMATCH"
                req_findings.append("ENV_LOCK_SHA256_MISMATCH")
            else:
                freeze_proc = subprocess.run(
                    [python_exe, "-m", "pip", "freeze", "--all"],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                locked_lines = {
                    ln.strip().lower()
                    for ln in env_lock_path.read_text(encoding="utf-8-sig").splitlines()
                    if ln.strip() and not ln.strip().startswith("#")
                }
                live_lines = {
                    ln.strip().lower()
                    for ln in freeze_proc.stdout.splitlines()
                    if ln.strip() and not ln.strip().startswith("#")
                }
                if locked_lines != live_lines:
                    env_lock_status = "LOCK_PACKAGE_MISMATCH"
                    req_findings.append("ENV_LOCK_PACKAGE_MISMATCH")
                else:
                    env_lock_status = "LOCKED_MATCH"

    passed = pip_proc.returncode == 0 and not req_findings and bool(cuda_info.get("available"))
    return {
        "python_version": platform.python_version(),
        "python_executable": python_exe,
        "platform": platform.platform(),
        "cuda": cuda_info,
        "pip_check_exit_code": pip_proc.returncode,
        "pip_check_output": (pip_proc.stdout or pip_proc.stderr).strip(),
        "env_lock_path": str(env_lock_path) if env_lock_path else None,
        "env_lock_sha256": env_lock_sha,
        "env_lock_status": env_lock_status,
        "requirement_mismatches": req_findings,
        "status": "PASS" if passed else "FAIL",
    }
