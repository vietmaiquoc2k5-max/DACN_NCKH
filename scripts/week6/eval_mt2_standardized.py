"""Standardized MT2 Detector & Baseline B1/B2 Evaluation Pipeline.

Evaluates all committed MT2 detector checkpoints on D-Fire without modifying
existing weights or runs, extracts per-class FIRE/SMOKE Precision, Recall,
mAP@0.5, mAP@0.5:0.95, GPU/CPU inference speed, and runs Baseline B1 raw
evaluation with full SHA-256 provenance.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import torch
import yaml

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


COMMITTED_YOLO_RUNS = [
    ("yolov8n", 42, "runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt"),
    ("yolov8n", 123, "runs/detect/runs/benchmarks/yolov8n_seed123/weights/best.pt"),
    ("yolov8n", 456, "runs/detect/runs/benchmarks/yolov8n_seed456/weights/best.pt"),
    ("yolo11n", 123, "runs/detect/runs/benchmarks/yolo11n_seed123/weights/best.pt"),
    ("yolo11n", 456, "runs/detect/runs/benchmarks/yolo11n_seed456/weights/best.pt"),
]

MISSING_MT2_PLANNED = [
    ("yolo11n", 42, "runs/detect/runs/benchmarks/yolo11n_seed42/weights/best.pt"),
    ("yolov8s", 42, "runs/detect/runs/benchmarks/yolov8s_seed42/weights/best.pt"),
    ("yolov8s", 123, "runs/detect/runs/benchmarks/yolov8s_seed123/weights/best.pt"),
    ("yolov8s", 456, "runs/detect/runs/benchmarks/yolov8s_seed456/weights/best.pt"),
    ("yolo11s", 42, "runs/detect/runs/benchmarks/yolo11s_seed42/weights/best.pt"),
    ("yolo11s", 123, "runs/detect/runs/benchmarks/yolo11s_seed123/weights/best.pt"),
    ("yolo11s", 456, "runs/detect/runs/benchmarks/yolo11s_seed456/weights/best.pt"),
    ("rtdetr-l", 42, "runs/detect/runs/benchmarks/rtdetr-l_seed42/weights/best.pt"),
    ("rtdetr-l", 123, "runs/detect/runs/benchmarks/rtdetr-l_seed123/weights/best.pt"),
    ("rtdetr-l", 456, "runs/detect/runs/benchmarks/rtdetr-l_seed456/weights/best.pt"),
]


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def find_b2_checkpoints(root: Path) -> list[Path]:
    # The B2 trainer writes this .pt path. Keep supporting historical .pth files.
    candidates = [
        root / "models/mobilenetv3_b2.pt",
        *root.rglob("baseline_b2*.pth"),
        *root.rglob("mobilenet*.pth"),
    ]
    return sorted(path for path in candidates if path.is_file())


def _git_sha() -> str:
    r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else "UNKNOWN"


def _benchmark_yolo_fps(model: Any, device: str, imgsz: int = 640, warmup: int = 10, iters: int = 50) -> dict[str, float]:
    dummy = np.zeros((imgsz, imgsz, 3), dtype=np.uint8)
    for _ in range(warmup):
        model.predict(dummy, imgsz=imgsz, device=device, half=(device != "cpu"), verbose=False)
    if device != "cpu" and torch.cuda.is_available():
        torch.cuda.synchronize()
    times_ms: list[float] = []
    for _ in range(iters):
        t0 = time.perf_counter()
        model.predict(dummy, imgsz=imgsz, device=device, half=(device != "cpu"), verbose=False)
        if device != "cpu" and torch.cuda.is_available():
            torch.cuda.synchronize()
        times_ms.append((time.perf_counter() - t0) * 1000.0)
    times_sorted = sorted(times_ms)
    mean_ms = statistics.mean(times_ms)
    return {
        "mean_ms": round(mean_ms, 3),
        "p50_ms": round(times_sorted[len(times_sorted) // 2], 3),
        "p95_ms": round(times_sorted[int(len(times_sorted) * 0.95)], 3),
        "fps": round(1000.0 / mean_ms, 3) if mean_ms > 0 else 0.0,
    }


def evaluate_baseline_b1_raw(dfire_dir: Path, split: str = "test", max_images: int = 2153) -> dict[str, Any]:
    """Run Baseline B1 (Color+Motion) on deterministic D-Fire split and return raw JSON metrics."""
    from baselines.baseline_b1 import RuleBasedFireSmokeDetector
    from baselines.evaluate_b1 import compute_iou, load_ground_truth

    img_dir = dfire_dir / split / "images"
    lbl_dir = dfire_dir / split / "labels"
    if not img_dir.is_dir():
        return {"status": "BLOCKED_MISSING_DATASET", "path": str(img_dir)}

    all_images = sorted(img_dir.glob("*.jpg")) + sorted(img_dir.glob("*.png"))
    selected = all_images[:max_images] if max_images > 0 else all_images
    input_digest = hashlib.sha256("\n".join(p.name for p in selected).encode("utf-8")).hexdigest()

    detector = RuleBasedFireSmokeDetector(use_motion=False, min_area=100)
    latencies_ms: list[float] = []
    tp = fp = fn = 0
    neg_total = neg_fp_frames = 0
    class_tp = {0: 0, 1: 0}
    class_fp = {0: 0, 1: 0}
    class_fn = {0: 0, 1: 0}

    for img_path in selected:
        frame = cv2.imread(str(img_path))
        if frame is None:
            continue
        h, w = frame.shape[:2]
        gts = load_ground_truth(lbl_dir / f"{img_path.stem}.txt", w, h)
        t0 = time.perf_counter()
        preds = detector.detect(frame)
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)

        if not gts:
            neg_total += 1
            if preds:
                neg_fp_frames += 1

        matched_gt: set[int] = set()
        for pred in preds:
            p_cls = int(pred["class_id"])
            p_box = pred["box"]
            best_iou = 0.0
            best_idx = -1
            for idx, gt in enumerate(gts):
                if idx in matched_gt or int(gt["cls_id"]) != p_cls:
                    continue
                iou = compute_iou(p_box, gt["box"])
                if iou > best_iou:
                    best_iou = iou
                    best_idx = idx
            if best_iou >= 0.5 and best_idx >= 0:
                matched_gt.add(best_idx)
                tp += 1
                if p_cls in class_tp:
                    class_tp[p_cls] += 1
            else:
                fp += 1
                if p_cls in class_fp:
                    class_fp[p_cls] += 1

        for idx, gt in enumerate(gts):
            if idx not in matched_gt:
                fn += 1
                g_cls = int(gt["cls_id"])
                if g_cls in class_fn:
                    class_fn[g_cls] += 1

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    mean_ms = statistics.mean(latencies_ms) if latencies_ms else 0.0

    per_class = {}
    for cid, cname in ((0, "smoke"), (1, "fire")):
        c_p = class_tp[cid] / (class_tp[cid] + class_fp[cid]) if (class_tp[cid] + class_fp[cid]) else 0.0
        c_r = class_tp[cid] / (class_tp[cid] + class_fn[cid]) if (class_tp[cid] + class_fn[cid]) else 0.0
        per_class[cname] = {
            "tp": class_tp[cid], "fp": class_fp[cid], "fn": class_fn[cid],
            "precision": round(c_p, 5), "recall": round(c_r, 5),
        }

    return {
        "model": "baseline_b1_hsv_ycbcr_static",
        "task_type": "detection_box_iou_0.5",
        "status": "MEASURED",
        "dataset_split": f"dfire/{split}",
        "images_evaluated": len(latencies_ms),
        "input_list_sha256": input_digest,
        "device": "cpu",
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": round(precision, 5),
        "recall": round(recall, 5),
        "f1": round(f1, 5),
        "negative_frames": neg_total,
        "negative_false_positive_frames": neg_fp_frames,
        "false_positive_rate_on_negatives": round(neg_fp_frames / neg_total, 5) if neg_total else None,
        "per_class": per_class,
        "cpu_mean_ms": round(mean_ms, 3),
        "cpu_fps": round(1000.0 / mean_ms, 3) if mean_ms > 0 else 0.0,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Standardized MT2 evaluation on committed checkpoints.")
    parser.add_argument("--run-id", default=f"week6_mt2_eval_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}")
    parser.add_argument("--data", type=Path, default=ROOT / "data_dfire.yaml")
    parser.add_argument("--split", default="val", choices=["val", "test"])
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--device", default="0" if torch.cuda.is_available() else "cpu")
    parser.add_argument("--b1-max-images", type=int, default=200)
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--project-dir", type=Path, required=True)
    args = parser.parse_args(argv)

    from ultralytics import YOLO

    args.project_dir.mkdir(parents=True, exist_ok=True)
    data_yaml_sha = _sha256_file(args.data)
    data_cfg = yaml.safe_load(args.data.read_text(encoding="utf-8"))

    evaluated_runs: list[dict[str, Any]] = []
    by_arch: dict[str, list[dict[str, Any]]] = {}

    for arch, seed, rel_ckpt in COMMITTED_YOLO_RUNS:
        ckpt_path = ROOT / rel_ckpt
        if not ckpt_path.is_file():
            evaluated_runs.append({
                "architecture": arch, "seed": seed, "checkpoint_path": rel_ckpt,
                "status": "MISSING_CHECKPOINT",
            })
            continue
        ckpt_sha = _sha256_file(ckpt_path)
        model = YOLO(str(ckpt_path))
        class_names = {int(k): str(v) for k, v in model.names.items()}

        t0 = time.perf_counter()
        metrics = model.val(
            data=str(args.data),
            split=args.split,
            imgsz=args.imgsz,
            batch=args.batch,
            device=args.device,
            workers=0,
            plots=False,
            save_json=False,
            project=str(args.project_dir),
            name=f"{arch}_seed{seed}_{args.split}",
            exist_ok=True,
            verbose=False,
        )
        eval_elapsed_s = time.perf_counter() - t0

        box = metrics.box
        per_class: dict[str, Any] = {}
        for idx, cname in sorted(class_names.items()):
            p_c, r_c, ap50_c, ap_c = box.class_result(idx)
            per_class[cname] = {
                "precision": round(float(p_c), 5),
                "recall": round(float(r_c), 5),
                "map50": round(float(ap50_c), 5),
                "map50_95": round(float(ap_c), 5),
            }

        gpu_speed = _benchmark_yolo_fps(model, args.device, imgsz=args.imgsz, warmup=5, iters=30) if args.device != "cpu" else None
        cpu_speed = _benchmark_yolo_fps(model, "cpu", imgsz=args.imgsz, warmup=3, iters=15)

        rec = {
            "model_run_name": f"{arch}_seed{seed}",
            "architecture": arch,
            "task_type": "object_detection",
            "seed": seed,
            "checkpoint_path": rel_ckpt,
            "checkpoint_sha256": ckpt_sha,
            "class_mapping": class_names,
            "dataset_split": f"dfire/{args.split}",
            "imgsz": args.imgsz,
            "status": "VERIFIED_MEASURED",
            "eval_elapsed_sec": round(eval_elapsed_s, 2),
            "metrics": {
                "precision": round(float(box.mp), 5),
                "recall": round(float(box.mr), 5),
                "map50": round(float(box.map50), 5),
                "map50_95": round(float(box.map), 5),
            },
            "per_class": per_class,
            "inference_speed_model_only": {
                "gpu_fp16": gpu_speed,
                "cpu_fp32": cpu_speed,
            },
        }
        evaluated_runs.append(rec)
        by_arch.setdefault(arch, []).append(rec)

    architecture_summary: dict[str, Any] = {}
    for arch, items in by_arch.items():
        map50s = [x["metrics"]["map50"] for x in items]
        map95s = [x["metrics"]["map50_95"] for x in items]
        smoke_ap50 = [x["per_class"]["smoke"]["map50"] for x in items if "smoke" in x["per_class"]]
        fire_ap50 = [x["per_class"]["fire"]["map50"] for x in items if "fire" in x["per_class"]]
        architecture_summary[arch] = {
            "seeds_verified": [x["seed"] for x in items],
            "seed_count": len(items),
            "complete_3_seeds": len(items) >= 3,
            "map50_mean": round(statistics.mean(map50s), 5),
            "map50_std": round(statistics.stdev(map50s), 5) if len(map50s) > 1 else 0.0,
            "map50_95_mean": round(statistics.mean(map95s), 5),
            "map50_95_std": round(statistics.stdev(map95s), 5) if len(map95s) > 1 else 0.0,
            "smoke_map50_mean": round(statistics.mean(smoke_ap50), 5) if smoke_ap50 else None,
            "fire_map50_mean": round(statistics.mean(fire_ap50), 5) if fire_ap50 else None,
            "meets_dfire_map50_0_75": statistics.mean(map50s) >= 0.75,
        }

    missing_entries = [
        {
            "architecture": arch,
            "seed": seed,
            "expected_checkpoint_path": rel_ckpt,
            "status": "NOT_RUN",
            "reproducible_command": f"python scripts/train_benchmarks.py --models {arch} --seeds {seed} --data data_dfire.yaml --epochs 50 --imgsz 640 --batch 16",
        }
        for arch, seed, rel_ckpt in MISSING_MT2_PLANNED
        if not (ROOT / rel_ckpt).is_file()
    ]

    b1_result = evaluate_baseline_b1_raw(ROOT / str(data_cfg.get("path", "datasets/dfire")), split="test", max_images=args.b1_max_images)
    b2_candidates = find_b2_checkpoints(ROOT)
    b2_result = {
        "model": "baseline_b2_mobilenetv3_small",
        "task_type": "frame_level_multilabel_classification",
        "status": "BLOCKED_MISSING_CHECKPOINT" if not b2_candidates else "CHECKPOINT_FOUND_NOT_EVALUATED",
        "checkpoints_found": [str(p.relative_to(ROOT)) for p in b2_candidates],
        "reproducible_command": "python baselines/train_b2.py --epochs 15 --batch 32 && python baselines/evaluate_b2.py",
    }

    report = {
        "run_id": args.run_id,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "git_sha": _git_sha(),
        "environment": {
            "os": platform.platform(),
            "python": platform.python_version(),
            "torch": torch.__version__,
            "cuda_available": torch.cuda.is_available(),
            "gpu_name": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
            "device_used": args.device,
        },
        "dataset": {
            "yaml_path": str(args.data.relative_to(ROOT)),
            "yaml_sha256": data_yaml_sha,
            "split_evaluated": args.split,
            "classes": data_cfg.get("names"),
        },
        "mt2_coverage_status": {
            "distinct_architectures_verified": len(architecture_summary),
            "required_distinct_architectures": 4,
            "architectures_with_3_seeds": sum(1 for v in architecture_summary.values() if v["complete_3_seeds"]),
            "overall_mt2_status": "PARTIAL",
            "missing_detector_runs_count": len(missing_entries),
        },
        "architecture_summary": architecture_summary,
        "evaluated_yolo_runs": evaluated_runs,
        "missing_mt2_runs": missing_entries,
        "baseline_b1": b1_result,
        "baseline_b2": b2_result,
    }

    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote MT2 standardized evaluation to {args.output_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
