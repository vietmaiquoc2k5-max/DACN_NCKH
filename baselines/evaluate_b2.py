"""Frame classification on validation examples with a trained B2 checkpoint."""
import json
import sys
import time
import argparse
from pathlib import Path
from typing import Dict, Any

import cv2
import numpy as np
import torch
from torchvision import transforms
from PIL import Image

if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from baselines.baseline_b2_mobilenet import FireSmokeClassifierB2

DOCS_DIR = ROOT_DIR / "docs"
REPORT_PATH = DOCS_DIR / "baseline_b2_report.md"


def evaluate_dataset_b2(
    images_dir: Path,
    labels_dir: Path,
    model_path: str = "models/mobilenetv3_b2.pt",
    conf_thresh: float = 0.5,
    max_images: int = 0,
    device_str: str = "cpu"
) -> Dict[str, Any]:
    """Chạy đánh giá toàn diện mô hình Baseline B2 trên thư mục ảnh và nhãn."""
    if not Path(model_path).is_file():
        raise FileNotFoundError("B2 evaluation requires a trained checkpoint")
    if images_dir.resolve().parent.name != "val" or labels_dir.resolve().parent != images_dir.resolve().parent:
        raise PermissionError("Validation only")
    img_files = sorted(
        list(images_dir.glob("*.jpg")) +
        list(images_dir.glob("*.png")) +
        list(images_dir.glob("*.jpeg"))
    )

    if not img_files:
        print(f"❌ Không tìm thấy ảnh trong {images_dir}")
        raise ValueError("Missing validation images")

    if max_images > 0 and len(img_files) > max_images:
        # Lấy đều mẫu để đánh giá nhanh nhưng đại diện
        step = len(img_files) // max_images
        img_files = img_files[::step][:max_images]

    print(f"🔍 Bắt đầu đánh giá Baseline B2 trên {len(img_files):,} ảnh...")
    classifier = FireSmokeClassifierB2(
        model_path=model_path,
        device=device_str,
        conf_thresh=conf_thresh
    )

    # Đếm số lượng tham số
    total_params = sum(p.numel() for p in classifier.model.parameters())
    trainable_params = sum(p.numel() for p in classifier.model.parameters() if p.requires_grad)

    # Thống kê cho Smoke (0) và Fire (1)
    # TP: Dự đoán Có, Nhãn Có
    # FP: Dự đoán Có, Nhãn Không
    # FN: Dự đoán Không, Nhãn Có
    # TN: Dự đoán Không, Nhãn Không
    stats = {
        0: {"tp": 0, "fp": 0, "fn": 0, "tn": 0, "name": "smoke"},
        1: {"tp": 0, "fp": 0, "fn": 0, "tn": 0, "name": "fire"}
    }

    neg_frames_total = 0
    neg_frames_false_alarm = 0
    latencies = []

    for i, img_p in enumerate(img_files):
        stem = img_p.stem
        lbl_p = labels_dir / f"{stem}.txt"

        # Ground truth
        gt_smoke = 0
        gt_fire = 0
        for line in lbl_p.read_text(encoding="utf-8").splitlines():
            parts = line.split()
            if not parts:
                continue
            if len(parts) != 5 or parts[0] not in {"0", "1"}:
                raise ValueError("Invalid YOLO label")
            gt_smoke |= int(parts[0] == "0")
            gt_fire |= int(parts[0] == "1")

        is_neg = (gt_smoke == 0 and gt_fire == 0)
        if is_neg:
            neg_frames_total += 1

        # Đọc ảnh OpenCV BGR
        frame = cv2.imread(str(img_p))
        if frame is None:
            raise ValueError("Unreadable validation frame")

        res = classifier.predict(frame)
        latencies.append(res["latency_ms"])

        pred_smoke = 1 if res["has_smoke"] else 0
        pred_fire = 1 if res["has_fire"] else 0

        # Cập nhật thống kê smoke
        if pred_smoke == 1 and gt_smoke == 1:
            stats[0]["tp"] += 1
        elif pred_smoke == 1 and gt_smoke == 0:
            stats[0]["fp"] += 1
        elif pred_smoke == 0 and gt_smoke == 1:
            stats[0]["fn"] += 1
        else:
            stats[0]["tn"] += 1

        # Cập nhật thống kê fire
        if pred_fire == 1 and gt_fire == 1:
            stats[1]["tp"] += 1
        elif pred_fire == 1 and gt_fire == 0:
            stats[1]["fp"] += 1
        elif pred_fire == 0 and gt_fire == 1:
            stats[1]["fn"] += 1
        else:
            stats[1]["tn"] += 1

        if is_neg and (pred_smoke == 1 or pred_fire == 1):
            neg_frames_false_alarm += 1

        if (i + 1) % 500 == 0 or (i + 1) == len(img_files):
            print(f"  -> Tiến độ: {i + 1}/{len(img_files)} ảnh ({((i + 1)/len(img_files))*100:.1f}%)")

    # Tính toán các chỉ số
    results = {}
    for cid in [0, 1]:
        c_tp = stats[cid]["tp"]
        c_fp = stats[cid]["fp"]
        c_fn = stats[cid]["fn"]
        c_tn = stats[cid]["tn"]

        prec = c_tp / max(1, c_tp + c_fp)
        rec = c_tp / max(1, c_tp + c_fn)
        f1 = 2 * prec * rec / max(1e-6, prec + rec)
        acc = (c_tp + c_tn) / max(1, c_tp + c_fp + c_fn + c_tn)

        results[stats[cid]["name"]] = {
            "tp": c_tp, "fp": c_fp, "fn": c_fn, "tn": c_tn,
            "precision": prec, "recall": rec, "f1": f1, "accuracy": acc
        }

    macro_prec = (results["smoke"]["precision"] + results["fire"]["precision"]) / 2.0
    macro_rec = (results["smoke"]["recall"] + results["fire"]["recall"]) / 2.0
    macro_f1 = (results["smoke"]["f1"] + results["fire"]["f1"]) / 2.0

    avg_lat = np.mean(latencies) if latencies else 0.0
    p95_lat = np.percentile(latencies, 95) if latencies else 0.0
    fps = 1000.0 / avg_lat if avg_lat > 0 else 0.0

    fpr_neg = (neg_frames_false_alarm / max(1, neg_frames_total)) * 100.0

    summary = {
        "total_images": len(img_files),
        "total_params": total_params,
        "trainable_params": trainable_params,
        "smoke": results["smoke"],
        "fire": results["fire"],
        "macro_precision": macro_prec,
        "macro_recall": macro_rec,
        "macro_f1": macro_f1,
        "neg_frames_total": neg_frames_total,
        "neg_frames_false_alarm": neg_frames_false_alarm,
        "fpr_neg": fpr_neg,
        "avg_latency_ms": avg_lat,
        "p95_latency_ms": p95_lat,
        "fps": fps,
        "device": device_str
    }

    return summary


def generate_scientific_report_b2(summary: Dict[str, Any], output_path: Path) -> None:
    """Write only measured values to a previously unused file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("x", encoding="utf-8") as stream:
        json.dump(summary, stream, indent=2, allow_nan=False)


def main():
    parser = argparse.ArgumentParser(description="Đánh giá Baseline B2 MobileNetV3 trên D-Fire Validation")
    parser.add_argument("--images", default="datasets/dfire/val/images", help="Thư mục ảnh test")
    parser.add_argument("--labels", default="datasets/dfire/val/labels", help="Thư mục nhãn test")
    parser.add_argument("--model", default="models/mobilenetv3_b2.pt", help="File trọng số .pt")
    parser.add_argument("--conf", type=float, default=0.5, help="Ngưỡng xác suất phân loại")
    parser.add_argument("--max-images", type=int, default=0, help="Số ảnh kiểm thử tối đa (0 = toàn bộ)")
    parser.add_argument("--device", default="cpu", help="Thiết bị ('cpu' hoặc 'cuda:0')")
    parser.add_argument("--report", required=True, help="Đường dẫn file báo cáo")
    args = parser.parse_args()

    summary = evaluate_dataset_b2(
        images_dir=Path(args.images),
        labels_dir=Path(args.labels),
        model_path=args.model,
        conf_thresh=args.conf,
        max_images=args.max_images,
        device_str=args.device
    )

    if summary:
        generate_scientific_report_b2(summary, Path(args.report))
        print("\n" + "=" * 60)
        print("📊 TỔNG KẾT ĐÁNH GIÁ BASELINE B2:")
        print(f"• Số khung hình kiểm thử: {summary['total_images']:,}")
        print(f"• Smoke F1: {summary['smoke']['f1']*100:.2f}% | Fire F1: {summary['fire']['f1']*100:.2f}%")
        print(f"• Macro F1: {summary['macro_f1']*100:.2f}%")
        print(f"• Tốc độ suy luận CPU: {summary['avg_latency_ms']:.2f} ms/frame ({summary['fps']:.1f} FPS)")
        print(f"• False Positive Rate trên ảnh bình thường: {summary['fpr_neg']:.2f}%")
        print("=" * 60)


if __name__ == "__main__":
    main()
