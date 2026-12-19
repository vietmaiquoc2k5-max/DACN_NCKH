"""Validation-only motion baseline, separate state for each ordered source."""
import json
import re
import sys
import time
import argparse
from pathlib import Path
import cv2
import numpy as np

if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Thêm thư mục gốc vào sys.path để import an toàn
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from baselines.baseline_b1 import RuleBasedFireSmokeDetector

CLASS_NAMES = {0: "smoke", 1: "fire"}
DOCS_DIR = Path("docs")
REPORT_PATH = DOCS_DIR / "baseline_b1_report.md"


def compute_iou(box1, box2):
    """Tính Intersection over Union (IoU) giữa 2 box [x1, y1, x2, y2]."""
    x1 = max(box1[0], box2[0])
    y1 = max(box1[1], box2[1])
    x2 = min(box1[2], box2[2])
    y2 = min(box1[3], box2[3])

    inter_w = max(0, x2 - x1)
    inter_h = max(0, y2 - y1)
    inter_area = inter_w * inter_h

    area1 = max(0, box1[2] - box1[0]) * max(0, box1[3] - box1[1])
    area2 = max(0, box2[2] - box2[0]) * max(0, box2[3] - box2[1])
    union_area = area1 + area2 - inter_area

    if union_area <= 0:
        return 0.0
    return inter_area / union_area


def load_ground_truth(label_path: Path, img_w: int, img_h: int):
    """Đọc nhãn Ground Truth chuẩn YOLO và chuyển sang pixel [cls_id, x1, y1, x2, y2]."""
    gt_boxes = []
    if not label_path.exists():
        return gt_boxes

    lines = label_path.read_text(encoding="utf-8").strip().splitlines()
    for line in lines:
        parts = line.strip().split()
        if len(parts) >= 5:
            cls_id = int(parts[0])
            xc, yc, bw, bh = float(parts[1]), float(parts[2]), float(parts[3]), float(parts[4])
            x1 = int((xc - bw / 2) * img_w)
            y1 = int((yc - bh / 2) * img_h)
            x2 = int((xc + bw / 2) * img_w)
            y2 = int((yc + bh / 2) * img_h)
            gt_boxes.append({"cls_id": cls_id, "box": [x1, y1, x2, y2]})
    return gt_boxes


def evaluate_dataset(images_dir: Path, labels_dir: Path, iou_thresh: float = 0.5):
    img_files = sorted(list(images_dir.glob("*.jpg")) + list(images_dir.glob("*.png")))
    if not img_files:
        print(f"❌ Không tìm thấy ảnh trong {images_dir}")
        return None

    last_video = None
    last_frame = -1

    # Thống kê riêng theo từng lớp: smoke (0), fire (1)
    stats = {
        0: {"tp": 0, "fp": 0, "fn": 0, "gt_total": 0, "pred_total": 0},
        1: {"tp": 0, "fp": 0, "fn": 0, "gt_total": 0, "pred_total": 0},
    }

    latencies = []
    total_bg_images = 0
    bg_with_false_alarms = 0

    print(f"• Bắt đầu đánh giá trên {len(img_files)} ảnh kiểm thử...")

    for img_p in img_files:
        match = re.fullmatch(r"(.+)_f([0-9]+)", img_p.stem)
        if not match:
            raise ValueError("B1 requires ordered video_id_fNNNNNN frame names")
        video, index = match[1], int(match[2])
        if video != last_video:
            detector = RuleBasedFireSmokeDetector(use_motion=True, min_area=100)
            last_video, last_frame = video, -1
        if index <= last_frame:
            raise ValueError("Frame indices must increase within each video")
        last_frame = index
        img = cv2.imread(str(img_p))
        if img is None:
            raise ValueError("Unreadable validation frame")
        h, w = img.shape[:2]

        lbl_p = labels_dir / f"{img_p.stem}.txt"
        if not lbl_p.is_file():
            raise FileNotFoundError(lbl_p)
        gt_boxes = load_ground_truth(lbl_p, w, h)

        # Đếm số lượng Ground Truth
        for gt in gt_boxes:
            stats[gt["cls_id"]]["gt_total"] += 1

        is_background = (len(gt_boxes) == 0)
        if is_background:
            total_bg_images += 1

        # Đo thời gian xử lý
        t0 = time.perf_counter()
        preds = detector.detect(img)
        dt = (time.perf_counter() - t0) * 1000.0  # ms
        latencies.append(dt)

        if is_background and len(preds) > 0:
            bg_with_false_alarms += 1

        # Khớp dự đoán với Ground Truth cho từng lớp
        for cls_id in [0, 1]:
            cls_preds = [p for p in preds if p["class_id"] == cls_id]
            cls_gts = [g for g in gt_boxes if g["cls_id"] == cls_id]
            stats[cls_id]["pred_total"] += len(cls_preds)

            matched_gt = set()
            for pred in cls_preds:
                best_iou = 0.0
                best_gt_idx = -1
                for idx, gt in enumerate(cls_gts):
                    if idx in matched_gt:
                        continue
                    iou = compute_iou(pred["box"], gt["box"])
                    if iou > best_iou:
                        best_iou = iou
                        best_gt_idx = idx

                if best_iou >= iou_thresh and best_gt_idx >= 0:
                    stats[cls_id]["tp"] += 1
                    matched_gt.add(best_gt_idx)
                else:
                    stats[cls_id]["fp"] += 1

            # FN là những box GT không được phát hiện
            stats[cls_id]["fn"] += (len(cls_gts) - len(matched_gt))

    # Tổng hợp các chỉ số
    results = {}
    for cls_id, name in CLASS_NAMES.items():
        tp = stats[cls_id]["tp"]
        fp = stats[cls_id]["fp"]
        fn = stats[cls_id]["fn"]
        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * prec * rec) / (prec + rec) if (prec + rec) > 0 else 0.0

        results[name] = {
            "Precision": round(prec, 4),
            "Recall": round(rec, 4),
            "F1-Score": round(f1, 4),
            "TP": tp, "FP": fp, "FN": fn,
            "GT": stats[cls_id]["gt_total"],
            "Pred": stats[cls_id]["pred_total"],
        }

    # Tính mAP@0.5 trung bình đại diện (mean AP)
    mean_prec = (results["smoke"]["Precision"] + results["fire"]["Precision"]) / 2
    mean_rec = (results["smoke"]["Recall"] + results["fire"]["Recall"]) / 2
    mean_f1 = (results["smoke"]["F1-Score"] + results["fire"]["F1-Score"]) / 2

    avg_latency = np.mean(latencies)
    avg_fps = 1000.0 / avg_latency if avg_latency > 0 else 0

    far_percent = (bg_with_false_alarms / total_bg_images * 100.0) if total_bg_images > 0 else 0.0

    summary = {
        "classes": results,
        "mean_precision": round(mean_prec, 4),
        "mean_recall": round(mean_rec, 4),
        "mean_f1": round(mean_f1, 4),
        "avg_latency_ms": round(avg_latency, 2),
        "avg_fps": round(avg_fps, 1),
        "total_validation_images": len(img_files),
        "use_motion": True,
        "total_bg_images": total_bg_images,
        "background_frame_fpr_percent": round(far_percent, 2) if total_bg_images else None,
    }
    return summary


def main() -> None:
    """Evaluate frame detections on ordered validation frames only."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=Path("datasets/vn_dataset"))
    args = parser.parse_args()
    summary = evaluate_dataset(args.dataset / "images/val", args.dataset / "labels/val")
    if not summary:
        raise SystemExit("No validation images")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
