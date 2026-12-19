"""Script Đánh giá & Đối sánh Toàn diện Bộ Phát hiện Cháy Khói trên D-Fire (MT2).

Thuộc đề cương NCKH:
- Đánh giá MT2: >= 4 mô hình (YOLOv8n/s, YOLO11n/s, RT-DETR) + 2 Baseline (B1, B2).
- Đo đạc các chỉ tiêu khoa học:
  1. Độ chính xác phát hiện: mAP@0.5, mAP@0.5:0.95, Precision, Recall cho từng lớp (Smoke, Fire).
  2. Báo cáo từng seed (42, 123, 456) và tổng hợp Trung bình ± Độ lệch chuẩn (Mean ± Std) theo chuẩn IEEE.
  3. Kích thước & Độ phức tạp: Params (M), GFLOPs.
  4. Tốc độ suy luận: Latency (ms), Throughput (FPS) trên CPU / GPU.
  5. Xuất bảng đối sánh khoa học chuẩn IEEE tại `docs/benchmark_detectors_dfire.md`.
"""
import sys
import os
import re
import json
import time
import argparse
from pathlib import Path
from collections import defaultdict
from typing import Dict, Any, List

import numpy as np
import torch
import cv2

if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from ultralytics import YOLO, RTDETR
import yaml
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.training_guard import sha256, split_fingerprint
from scripts.train_benchmarks import verify_dataset_yaml

DOCS_DIR = Path("docs")
REPORT_PATH = DOCS_DIR / "benchmark_detectors_dfire.md"
CACHE_PATH = DOCS_DIR / "benchmark_eval_cache.json"


def benchmark_single_model(
    model_path: str,
    data_yaml: str = "data_dfire.yaml",
    imgsz: int = 640,
    device: str = "cpu",
    split: str = "val",
    model_label: str = ""
) -> Dict[str, Any]:
    """Chạy validation đo mAP, Params, FLOPs và Latency cho một mô hình."""
    print(f"\n🔍 Đang đánh giá mô hình: {model_path} trên tập {split.upper()} (Thiết bị: {device.upper()})...")
    if split != "val":
        raise PermissionError("Locked Test cannot be used for candidate selection")
    p = Path(model_path)
    if not p.is_file():
        raise FileNotFoundError(p)
    if not verify_dataset_yaml(data_yaml):
        raise ValueError("Invalid D-Fire train/val configuration")
    fingerprint = split_fingerprint(Path(yaml.safe_load(Path(data_yaml).read_bytes())["path"]))
    model_name = model_label if model_label else p.stem

    is_rtdetr = "rtdetr" in str(model_path).lower()
    model = RTDETR(model_path) if is_rtdetr else YOLO(model_path)

    # Đọc số tham số và GFLOPs
    params = sum(param.numel() for param in model.model.parameters()) / 1e6
    gflops = 0.0
    if hasattr(model.model, "flops"):
        try:
            gflops = model.model.flops(imgsz)
        except Exception:
            gflops = 0.0

    # Chạy validation chính thức của Ultralytics trên split chỉ định
    val_results = model.val(
        data=data_yaml,
        imgsz=imgsz,
        device=device,
        split=split,
        verbose=False,
        save=False,
        plots=False
    )

    # Trích xuất metrics tổng thể và chi tiết từng lớp (smoke: 0, fire: 1)
    res_dict = val_results.results_dict
    map50 = res_dict["metrics/mAP50(B)"]
    map50_95 = res_dict["metrics/mAP50-95(B)"]
    precision = res_dict["metrics/precision(B)"]
    recall = res_dict["metrics/recall(B)"]
    if list(val_results.box.ap_class_index) != [0, 1]:
        raise ValueError("Both smoke and fire must be represented")
    p_smoke, r_smoke, map50_smoke, map50_95_smoke = val_results.box.class_result(0)
    p_fire, r_fire, map50_fire, map50_95_fire = val_results.box.class_result(1)
    infer_ms = val_results.speed["inference"]
    if not np.isfinite(infer_ms) or infer_ms <= 0:
        raise ValueError("No reliable latency")
    fps = 1000.0 / infer_ms

    metrics = {
        "model_name": model_name,
        "checkpoint_sha256": sha256(p),
        "dataset_fingerprint": fingerprint,
        "imgsz": imgsz,
        "weights_mtime": round(p.stat().st_mtime, 2),
        "split": split,
        "params_m": round(params, 2),
        "gflops": round(gflops, 1) if gflops > 0 else "N/A",
        "map50": round(float(map50), 4),
        "map50_95": round(float(map50_95), 4),
        "precision": round(float(precision), 4),
        "recall": round(float(recall), 4),
        "p_smoke": round(float(p_smoke), 4),
        "r_smoke": round(float(r_smoke), 4),
        "map50_smoke": round(float(map50_smoke), 4),
        "map50_95_smoke": round(float(map50_95_smoke), 4),
        "p_fire": round(float(p_fire), 4),
        "r_fire": round(float(r_fire), 4),
        "map50_fire": round(float(map50_fire), 4),
        "map50_95_fire": round(float(map50_95_fire), 4),
        "latency_ms": round(float(infer_ms), 2),
        "fps": round(float(fps), 1),
        "device": device
    }

    print(
        f"  -> {model_name} [{split.upper()}] (Overall): mAP@0.5={metrics['map50']*100:.2f}%, "
        f"mAP50-95={metrics['map50_95']*100:.2f}%, "
        f"Precision={metrics['precision']*100:.2f}%, Recall={metrics['recall']*100:.2f}%\n"
        f"     • Khói (Smoke): P={metrics['p_smoke']*100:.2f}%, R={metrics['r_smoke']*100:.2f}%, mAP50={metrics['map50_smoke']*100:.2f}%\n"
        f"     • Lửa (Fire)  : P={metrics['p_fire']*100:.2f}%, R={metrics['r_fire']*100:.2f}%, mAP50={metrics['map50_fire']*100:.2f}%\n"
        f"     • Tốc độ       : {metrics['latency_ms']} ms ({metrics['fps']} FPS) | Params: {metrics['params_m']}M"
    )
    return metrics


def generate_benchmark_markdown_report(
    detector_metrics: List[Dict[str, Any]],
    output_path: Path,
    split: str = "val"
):
    """Xuất báo cáo Markdown tổng hợp đối sánh toàn diện MT2 theo chuẩn IEEE (kèm Mean ± Std)."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    rows = ""
    for m in detector_metrics:
        meet_target = "✅ Đạt (>=0.75)" if m["map50"] >= 0.75 else "⚠️ Chưa đạt"
        sp = m.get("split", split).upper()
        rows += (
            f"| **{m['model_name']}** (`{sp}`) | {m['params_m']}M | "
            f"**{m['map50']*100:.2f}%** | {m.get('map50_95', 0)*100:.2f}% | "
            f"{m['precision']*100:.2f}% / {m['recall']*100:.2f}% | "
            f"{m.get('p_smoke', 0)*100:.2f}% / {m.get('r_smoke', 0)*100:.2f}% ({m.get('map50_smoke', 0)*100:.2f}%) | "
            f"{m.get('p_fire', 0)*100:.2f}% / {m.get('r_fire', 0)*100:.2f}% ({m.get('map50_fire', 0)*100:.2f}%) | "
            f"{m['latency_ms']} ms ({m['fps']} FPS) | {meet_target} |\n"
        )

    # Nhóm theo (base_arch, split) để tính Mean ± Std cho các mô hình có >= 2 seeds
    grouped = defaultdict(list)
    for m in detector_metrics:
        match = re.match(r"^([a-zA-Z0-9_-]+?)_seed\d+$", m["model_name"])
        base_arch = match.group(1) if match else m["model_name"]
        grouped[(base_arch, m.get("split", split).upper())].append(m)

    summary_rows = ""
    for (arch, sp), items in grouped.items():
        if ({m["model_name"] for m in items} == {f"{arch}_seed{x}" for x in (42, 123, 456)}
                and len(items) == 3 and len({m["checkpoint_sha256"] for m in items}) == 3):
            def ms(key):
                vals = [x[key] * 100.0 for x in items]
                return f"{np.mean(vals):.2f}% ± {np.std(vals, ddof=1):.2f}%"

            mean_map50 = float(np.mean([x["map50"] for x in items]))
            meet_str = "✅ Đạt (>=0.75)" if mean_map50 >= 0.75 else "⚠️ Chưa đạt"
            params_m = items[0]["params_m"]
            summary_rows += (
                f"| **{arch.upper()} ({len(items)} seeds, `{sp}`)** | {params_m}M | "
                f"**{ms('map50')}** | {ms('map50_95')} | "
                f"{ms('precision')} / {ms('recall')} | "
                f"{ms('map50_smoke')} (P:{ms('p_smoke')}, R:{ms('r_smoke')}) | "
                f"{ms('map50_fire')} (P:{ms('p_fire')}, R:{ms('r_fire')}) | {meet_str} |\n"
            )

    summary_section = ""
    if summary_rows:
        summary_section = f"""
### 1.2. Tổng Hợp Trung Bình $\\pm$ Độ Lệch Chuẩn Theo Chuẩn IEEE (Multi-Seed Aggregation)

| Kiến trúc (Số Seeds, Tập) | Params | mAP@0.5 (Mean ± Std) | mAP@0.5:0.95 | Precision / Recall (Chung) | Khói (Smoke mAP50) | Lửa (Fire mAP50) | Chỉ tiêu MT2 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
{summary_rows}
"""

    content = f"""# Validation measurements

Frame detection only. Scientific acceptance requires independent provenance checks.

| Model | Params | AP50 | AP50?95 | Precision / recall | Smoke | Fire | Inference | AP50 threshold |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
{rows}
{summary_section}
"""
    with output_path.open("x", encoding="utf-8") as stream:
        stream.write(content)


def main():
    parser = argparse.ArgumentParser(description="Đánh giá đối sánh các bộ phát hiện trên D-Fire (MT2)")
    parser.add_argument(
        "--models",
        nargs="+",
        default=[
            "runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt",
            "runs/detect/runs/benchmarks/yolov8n_seed123/weights/best.pt",
            "runs/detect/runs/benchmarks/yolov8n_seed456/weights/best.pt",
            "runs/detect/runs/benchmarks/yolo11n_seed42/weights/best.pt",
            "runs/detect/runs/benchmarks/yolo11n_seed123/weights/best.pt",
            "runs/detect/runs/benchmarks/yolo11n_seed456/weights/best.pt",
        ],
        help="Danh sách file trọng số các model cần đánh giá"
    )
    parser.add_argument("--data", default="data_dfire.yaml", help="File yaml dataset")
    parser.add_argument("--imgsz", type=int, default=640, help="Kích thước ảnh")
    parser.add_argument("--device", default="0" if torch.cuda.is_available() else "cpu", help="Thiết bị ('cpu' hoặc '0')")
    parser.add_argument("--split", default="val", choices=["val"])
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    raw = args.report.with_suffix(".json")
    if raw == args.report or raw.exists() or args.report.exists():
        raise FileExistsError("Two unused report paths are required")
    results = [
        benchmark_single_model(
            model_path=path, data_yaml=args.data, imgsz=args.imgsz,
            device=args.device, split=args.split, model_label=Path(path).parent.parent.name,
        )
        for path in args.models
    ]
    if len({row["dataset_fingerprint"] for row in results}) != 1:
        raise ValueError("Dataset changed during evaluation")
    raw.parent.mkdir(parents=True, exist_ok=True)
    with raw.open("x", encoding="utf-8") as stream:
        json.dump(results, stream, indent=2, allow_nan=False)
    generate_benchmark_markdown_report(results, args.report, split=args.split)


if __name__ == "__main__":
    main()
