"""Strict preflight and 1-epoch CUDA pilot runner for D-Fire baseline training."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Any, Dict, List, Optional

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

LEGACY_DEMO_CHECKPOINT_SHA256 = "b91633799ceb052c814b4f8b77a37efc9a40f002d528df97d74463585fa4f28f"
DEFAULT_MANIFEST = PROJECT_ROOT / "handoff" / "week5" / "manifests" / "clean_dfire_manifest.json"
DEFAULT_DFIRE_ROOT = Path(r"D:\workspace\DACN_NCKH\datasets\dfire_author_linked_kaggle_v1\data")
MANIFEST_PREFIX = "datasets/dfire_author_linked_kaggle_v1/data/"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def _dir_size_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())


def _nvidia_smi_snapshot() -> Dict[str, Any]:
    try:
        raw = subprocess.check_output(
            [
                "nvidia-smi",
                "--query-gpu=name,driver_version,memory.used,memory.total,utilization.gpu",
                "--format=csv,noheader,nounits",
            ],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=5,
        ).strip().splitlines()[0]
        parts = [x.strip() for x in raw.split(",")]
        return {
            "gpu_name": parts[0],
            "driver_version": parts[1],
            "device_vram_used_mib": float(parts[2]),
            "device_vram_total_mib": float(parts[3]),
            "gpu_util_pct": float(parts[4]),
        }
    except Exception as exc:
        return {"error": repr(exc)}


def resolve_parent_weights(parents_dir: Path) -> Dict[str, Dict[str, Any]]:
    """Resolve and verify official YOLOv8n and YOLO11n parent weights (never best.pt)."""
    parents_dir.mkdir(parents=True, exist_ok=True)
    results: Dict[str, Dict[str, Any]] = {}

    # 1. yolov8n.pt
    v8_local = PROJECT_ROOT / "yolov8n.pt"
    v8_target = v8_local if v8_local.is_file() else (parents_dir / "yolov8n.pt")
    if not v8_target.is_file():
        from ultralytics import YOLO

        YOLO("yolov8n.pt")
        if Path("yolov8n.pt").is_file() and Path("yolov8n.pt").resolve() != v8_target.resolve():
            shutil.move("yolov8n.pt", v8_target)
    v8_sha = sha256_file(v8_target)
    if v8_sha == LEGACY_DEMO_CHECKPOINT_SHA256:
        raise RuntimeError("Parent yolov8n.pt matches blocked best.pt SHA-256")
    results["yolov8n"] = {
        "path": str(v8_target),
        "bytes": v8_target.stat().st_size,
        "sha256": v8_sha,
        "verified_not_best_pt": True,
    }

    # 2. yolo11n.pt
    v11_local = PROJECT_ROOT / "yolo11n.pt"
    v11_target = v11_local if v11_local.is_file() else (parents_dir / "yolo11n.pt")
    if not v11_target.is_file():
        from ultralytics import YOLO

        cwd_before = Path.cwd()
        try:
            os.chdir(parents_dir)
            YOLO("yolo11n.pt")
        finally:
            os.chdir(cwd_before)
    if not v11_target.is_file():
        raise FileNotFoundError(f"Failed to resolve official yolo11n.pt at {v11_target}")
    v11_sha = sha256_file(v11_target)
    if v11_sha == LEGACY_DEMO_CHECKPOINT_SHA256:
        raise RuntimeError("Parent yolo11n.pt matches blocked best.pt SHA-256")
    results["yolo11n"] = {
        "path": str(v11_target),
        "bytes": v11_target.stat().st_size,
        "sha256": v11_sha,
        "verified_not_best_pt": True,
    }
    return results


def run_preflight(
    *,
    manifest_path: Path,
    dfire_root: Path,
    stage_dir: Path,
    parents_dir: Path,
) -> Dict[str, Any]:
    import cv2
    import numpy as np
    import torch
    import ultralytics

    if not manifest_path.is_file():
        raise FileNotFoundError(f"Manifest not found: {manifest_path}")
    if not dfire_root.is_dir():
        raise FileNotFoundError(f"D-Fire root not found: {dfire_root}")

    manifest_sha = sha256_file(manifest_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("status") != "READY_FOR_TRAINING":
        raise RuntimeError(f"Unexpected manifest status: {manifest.get('status')}")

    train_imgs: List[str] = []
    val_imgs: List[str] = []
    train_shas: set[str] = set()
    val_shas: set[str] = set()
    missing_files = 0

    for row in manifest.get("rows", []):
        rel_img = str(row["image_path"]).replace("\\", "/")
        rel_lbl = str(row["label_path"]).replace("\\", "/")
        sub_img = rel_img[len(MANIFEST_PREFIX):] if rel_img.startswith(MANIFEST_PREFIX) else rel_img
        sub_lbl = rel_lbl[len(MANIFEST_PREFIX):] if rel_lbl.startswith(MANIFEST_PREFIX) else rel_lbl
        img_p = (dfire_root / sub_img).resolve()
        lbl_p = (dfire_root / sub_lbl).resolve()
        if not img_p.is_file() or not lbl_p.is_file():
            missing_files += 1
            continue
        sp = row["split"]
        if sp == "train":
            train_imgs.append(str(img_p))
            train_shas.add(row["image_sha256"].lower())
        elif sp == "val":
            val_imgs.append(str(img_p))
            val_shas.add(row["image_sha256"].lower())

    if missing_files > 0:
        raise RuntimeError(f"D-Fire preflight failed: {missing_files} missing files from manifest")

    train_val_overlap = len(train_shas & val_shas)
    if train_val_overlap != 0:
        raise RuntimeError(f"D-Fire train/val SHA-256 overlap detected: {train_val_overlap}")

    # Verify zero exact SHA-256 overlap with reserved Test split
    test_img_dir = dfire_root / "test" / "images"
    test_files = sorted(test_img_dir.glob("*")) if test_img_dir.is_dir() else []
    test_shas = {sha256_file(p) for p in test_files if p.is_file()}
    train_test_overlap = len(train_shas & test_shas)
    val_test_overlap = len(val_shas & test_shas)
    if train_test_overlap != 0 or val_test_overlap != 0:
        raise RuntimeError(
            f"D-Fire leakage with reserved Test split: train_test={train_test_overlap}, val_test={val_test_overlap}"
        )

    stage_dir.mkdir(parents=True, exist_ok=True)
    train_txt = stage_dir / "train.txt"
    val_txt = stage_dir / "val.txt"
    data_yaml = stage_dir / "data_dfire_locked.yaml"
    train_txt.write_text("\n".join(train_imgs) + "\n", encoding="utf-8")
    val_txt.write_text("\n".join(val_imgs) + "\n", encoding="utf-8")
    data_yaml.write_text(
        "\n".join([
            f"path: {stage_dir.as_posix()}",
            f"train: {train_txt.as_posix()}",
            f"val: {val_txt.as_posix()}",
            "nc: 2",
            "names:",
            "  0: smoke",
            "  1: fire",
            "",
        ]),
        encoding="utf-8",
    )

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA GPU is required for D-Fire training pilot")

    parents = resolve_parent_weights(parents_dir)
    d_free_gb = round(shutil.disk_usage(PROJECT_ROOT).free / (1024 ** 3), 2)

    return {
        "status": "PREFLIGHT_PASS",
        "manifest_path": str(manifest_path),
        "manifest_sha256": manifest_sha,
        "dfire_root": str(dfire_root),
        "train_count": len(train_imgs),
        "val_count": len(val_imgs),
        "reserved_test_count": len(test_files),
        "leakage_checks": {
            "train_val_exact_sha_overlap": train_val_overlap,
            "train_test_exact_sha_overlap": train_test_overlap,
            "val_test_exact_sha_overlap": val_test_overlap,
        },
        "locked_dataset_files": {
            "train_txt_sha256": sha256_file(train_txt),
            "val_txt_sha256": sha256_file(val_txt),
            "data_yaml_path": str(data_yaml),
            "data_yaml_sha256": sha256_file(data_yaml),
        },
        "parents": parents,
        "environment": {
            "python": platform.python_version(),
            "torch": torch.__version__,
            "cuda_version": getattr(torch.version, "cuda", None),
            "ultralytics": ultralytics.__version__,
            "numpy": np.__version__,
            "opencv": cv2.__version__,
            "gpu": _nvidia_smi_snapshot(),
            "drive_d_free_gb": d_free_gb,
        },
    }


def run_pilot(
    *,
    arch: str,
    parent_path: str,
    data_yaml: str,
    project_dir: Path,
    seed: int = 42,
) -> Dict[str, Any]:
    import torch
    from ultralytics import YOLO

    torch.cuda.reset_peak_memory_stats()
    model = YOLO(parent_path)
    run_name = f"pilot_{arch}_seed{seed}"
    t0 = time.perf_counter()
    model.train(
        data=data_yaml,
        epochs=1,
        imgsz=640,
        batch=8,
        workers=0,
        device=0,
        amp=True,
        optimizer="SGD",
        lr0=0.01,
        lrf=0.01,
        momentum=0.937,
        weight_decay=0.0005,
        warmup_epochs=3,
        cos_lr=False,
        seed=seed,
        deterministic=True,
        rect=False,
        cache=False,
        fraction=1.0,
        patience=51,
        save_period=1,
        resume=False,
        exist_ok=False,
        hsv_h=0.015,
        hsv_s=0.7,
        hsv_v=0.4,
        degrees=10.0,
        translate=0.1,
        scale=0.5,
        fliplr=0.5,
        flipud=0.0,
        mosaic=1.0,
        close_mosaic=10,
        mixup=0.0,
        copy_paste=0.0,
        project=str(project_dir),
        name=run_name,
        verbose=False,
    )
    elapsed_s = round(time.perf_counter() - t0, 2)
    peak_alloc_mib = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 2)
    peak_res_mib = round(torch.cuda.max_memory_reserved() / (1024 * 1024), 2)
    run_dir = project_dir / run_name
    run_bytes = _dir_size_bytes(run_dir)
    gpu_snap = _nvidia_smi_snapshot()

    return {
        "architecture": arch,
        "seed": seed,
        "epochs_run": 1,
        "elapsed_seconds": elapsed_s,
        "torch_vram_peak_allocated_mib": peak_alloc_mib,
        "torch_vram_peak_reserved_mib": peak_res_mib,
        "device_vram_used_mib": gpu_snap.get("device_vram_used_mib"),
        "device_vram_total_mib": gpu_snap.get("device_vram_total_mib"),
        "run_disk_mib": round(run_bytes / (1024 * 1024), 2),
        "weights_saved": str(run_dir / "weights" / "last.pt"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--dfire-root", type=Path, default=DEFAULT_DFIRE_ROOT)
    parser.add_argument("--run-pilot", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    best_pt = PROJECT_ROOT / "best.pt"
    best_sha_before = sha256_file(best_pt) if best_pt.is_file() else None

    with tempfile.TemporaryDirectory(prefix="fw_dfire_pilot_") as td:
        td_path = Path(td)
        parents_dir = Path(os.environ.get("TEMP", td)) / "fw_parents"
        preflight = run_preflight(
            manifest_path=args.manifest,
            dfire_root=args.dfire_root,
            stage_dir=td_path / "stage",
            parents_dir=parents_dir,
        )
        pilots: List[Dict[str, Any]] = []
        if args.run_pilot:
            data_yaml = preflight["locked_dataset_files"]["data_yaml_path"]
            for arch in ("yolov8n", "yolo11n"):
                pilots.append(
                    run_pilot(
                        arch=arch,
                        parent_path=preflight["parents"][arch]["path"],
                        data_yaml=data_yaml,
                        project_dir=td_path / "runs",
                        seed=42,
                    )
                )

    best_sha_after = sha256_file(best_pt) if best_pt.is_file() else None
    est_total_sec = sum(p["elapsed_seconds"] * 50 * 3 for p in pilots) if pilots else None
    est_total_gb = (
        round((sum(p["run_disk_mib"] for p in pilots) * 3 * 1.5) / 1024.0, 2)
        if pilots
        else None
    )

    payload = {
        "schema": "firewatch.dfire-training-pilot/v1",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "preflight": preflight,
        "pilots": pilots,
        "estimated_full_matrix_resources": {
            "matrix": "2 architectures (yolov8n, yolo11n) x 3 seeds (42, 123, 456) x 50 epochs = 6 runs",
            "estimated_wall_clock_hours": round(est_total_sec / 3600.0, 2) if est_total_sec else None,
            "estimated_disk_gb": est_total_gb,
            "peak_vram_allocated_mib": max((p["torch_vram_peak_allocated_mib"] for p in pilots), default=None),
            "peak_vram_reserved_mib": max((p["torch_vram_peak_reserved_mib"] for p in pilots), default=None),
        },
        "best_pt_integrity": {
            "before_sha256": best_sha_before,
            "after_sha256": best_sha_after,
            "unchanged": best_sha_before == best_sha_after == LEGACY_DEMO_CHECKPOINT_SHA256,
        },
        "gates": {
            "scientific_gate": "BLOCKED",
            "phase_3_eligible": False,
            "operating_point": "PROVISIONAL",
            "mt5": "PARTIAL",
            "telegram": "DEFERRED_BY_USER",
            "full_matrix_status": "AWAITING_USER_APPROVAL_AFTER_PILOT",
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
