"""Compare detector resolutions on a hash-locked, human-reviewed validation cohort."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import tempfile
from typing import Any


RESOLUTIONS = (416, 640, 832)
NAMES = {0: "smoke", 1: "fire"}
SUFFIXES = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def digest(path: Path) -> str:
    """Return a file digest without modifying its contents."""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def locked_file(root: Path, path: str, expected: str) -> Path:
    """Check containment, existence and exact hash of a locked file."""
    resolved = (root / path).resolve()
    if not resolved.is_relative_to(root) or not expected or digest(resolved) != expected:
        raise ValueError("missing, out-of-root or changed file in validation receipt")
    return resolved


def read_labels(path: Path) -> list[list[float]]:
    """Read reviewed YOLO detection labels, including explicit empty negatives."""
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        cls, x, y, width, height = (float(value) for value in line.split())
        if (
            cls not in NAMES or not all(math.isfinite(v) and 0 <= v <= 1 for v in (x, y, width, height))
            or width <= 0 or height <= 0
            or not (width / 2 - 1e-4 <= x <= 1 - width / 2 + 1e-4)
            or not (height / 2 - 1e-4 <= y <= 1 - height / 2 + 1e-4)
        ):
            raise ValueError("invalid YOLO validation box")
        rows.append([int(cls), x, y, width, height])
    return rows


def preflight(receipt: dict[str, Any], root: Path, model_hash: str) -> list[dict[str, Any]]:
    """Check cohort, checkpoint membership and human GT evidence before loading YOLO."""
    if receipt["schema_version"] != 1 or receipt["status"] != "APPROVED_VALIDATION_ONLY":
        raise ValueError("approved validation-only receipt required")
    if receipt["checkpoint_sha256"] != model_hash:
        raise ValueError("validation receipt targets a different checkpoint")
    splits = receipt["source_ids_by_split"]
    if set(splits) != {"train", "validation", "test"}:
        raise ValueError("train, validation and test source membership must be documented")
    train, val, test = (set(splits[key]) for key in ("train", "validation", "test"))
    if not all(isinstance(source, str) and source.strip() for source in train | val | test):
        raise ValueError("source IDs must be nonempty strings")
    if not val or train & val or test & val or train & test:
        raise ValueError("source IDs must be disjoint across video splits")
    def load_evidence(key: str) -> dict[str, Any]:
        evidence = receipt[key]
        path = locked_file(root, evidence["path"], evidence["sha256"])
        return json.loads(path.read_text(encoding="utf-8"))

    membership = load_evidence("checkpoint_training_membership")
    review = load_evidence("human_gt_review")
    if (
        membership["status"] != "VERIFIED_COMPLETE" or membership["checkpoint_sha256"] != model_hash
        or review["status"] != "VERIFIED_HUMAN_GT" or not review["reviewer"]
    ):
        raise ValueError("verified checkpoint membership and human GT evidence required")
    human_approval = {
        (frame["source_id"], str(frame["frame_id"]), frame["label_sha256"], frame["gt_reference"])
        for frame in review["approved_frames"]
    }
    if val & set(membership["source_ids"]):
        raise ValueError("checkpoint training source overlap with validation")
    training_hashes = set(membership["image_sha256"])
    if not training_hashes:
        raise ValueError("checkpoint training image membership is missing")

    retained = []
    seen_ids = set()
    seen_hashes = set()
    classes = set()
    for frame in receipt["validation_frames"]:
        source, frame_id = frame["source_id"], frame["frame_id"]
        if source not in val or not str(frame_id).strip() or (source, str(frame_id)) in seen_ids:
            raise ValueError("unknown validation source or repeated source/frame ID")
        approval_key = (source, str(frame_id), frame["label_sha256"], frame["gt_reference"])
        if not frame["gt_reference"] or approval_key not in human_approval:
            raise ValueError("frame is missing human review or GT reference")
        key = frame["image_sha256"]
        if key in training_hashes or key in seen_hashes:
            raise ValueError("duplicate validation image or checkpoint training overlap")
        image = locked_file(root, frame["image_path"], key)
        label = locked_file(root, frame["label_path"], frame["label_sha256"])
        if image.suffix.lower() not in SUFFIXES:
            raise ValueError("unsupported validation image type")
        boxes = read_labels(label)
        classes.update(box[0] for box in boxes)
        retained.append({**frame, "image": image, "label": label, "boxes": boxes})
        seen_ids.add((source, str(frame_id)))
        seen_hashes.add(key)
    if classes != set(NAMES) or {frame["source_id"] for frame in retained} != val:
        raise ValueError("validation needs both classes and exact approved source coverage")
    return retained


def stage(rows: list[dict[str, Any]], root: Path) -> Path:
    """Materialize only approved validation rows for Ultralytics."""
    images = root / "images" / "val"
    labels = root / "labels" / "val"
    images.mkdir(parents=True)
    labels.mkdir(parents=True)
    for index, row in enumerate(rows):
        image = images / f"{index:08d}{row['image'].suffix.lower()}"
        label = labels / f"{index:08d}.txt"
        shutil.copyfile(row["image"], image)
        shutil.copyfile(row["label"], label)
        if digest(image) != row["image_sha256"] or digest(label) != row["label_sha256"]:
            raise ValueError("validation inputs changed after preflight")
    config = root / "validation.yaml"
    # Ultralytics requires train and val keys, and only val is evaluated.
    config.write_text(json.dumps({
        "path": root.as_posix(), "train": "images/val", "val": "images/val", "names": NAMES,
    }), encoding="utf-8")
    return config


def iou(box: list[float], other: list[float]) -> float:
    """Compute IoU for normalized center-width-height boxes."""
    x, y, w, h = box
    a, b, u, v = other
    width = min(x + w / 2, a + u / 2) - max(x - w / 2, a - u / 2)
    height = min(y + h / 2, b + v / 2) - max(y - h / 2, b - v / 2)
    intersection = max(0.0, width) * max(0.0, height)
    return intersection / (w * h + u * v - intersection) if w * h + u * v > intersection else 0.0


def review_queue(model: Any, imgsz: int, device: str, rows: list[dict[str, Any]], root: Path, model_hash: str):
    """Yield unmatched predictions/GT for human review at fixed runtime confidence."""
    paths = sorted((root / "images" / "val").iterdir())
    outputs = model.predict([str(p) for p in paths], stream=True, imgsz=imgsz, device=device,
                            batch=1, conf=0.35, iou=0.45, max_det=25, verbose=False)
    for path, row, result in zip(paths, rows, outputs, strict=True):
        if Path(result.path).name != path.name:
            raise ValueError("prediction output order does not match the manifest")
        boxes = result.boxes
        candidates = sorted(
            zip(boxes.cls.tolist(), boxes.conf.tolist(), boxes.xywhn.tolist(), strict=True),
            key=lambda prediction: -prediction[1],
        )
        unmatched = set(range(len(row["boxes"])))
        issues = []
        for cls, confidence, xywh in candidates:
            matches = [
                (iou(xywh, row["boxes"][index][1:]), index)
                for index in sorted(unmatched) if row["boxes"][index][0] == int(cls)
            ]
            score, index = max(matches, default=(0.0, -1))
            if score >= 0.5:
                unmatched.remove(index)
            else:
                issues.append({"candidate": "UNMATCHED_PREDICTION", "prediction": {
                    "class_id": int(cls), "confidence": confidence, "xywhn": xywh,
                }})
        for index in sorted(unmatched):
            issues.append({"candidate": "UNMATCHED_GT", "prediction": None, "gt_box_index": index})
        for issue in issues:
            yield {
                **issue, "source_id": row["source_id"], "frame_id": row["frame_id"],
                "split": "validation", "model_sha256": model_hash, "imgsz": imgsz,
                "gt_reference": row["gt_reference"], "human_review_status": "PENDING",
                "human_error_category": None,
            }


def evaluate(checkpoint: Path, rows: list[dict[str, Any]], model_hash: str, device: str) -> dict[str, Any]:
    """Measure the same checkpoint at each resolution and export review candidates."""
    from ultralytics import YOLO, __version__

    results = []
    candidates = []
    with tempfile.TemporaryDirectory(prefix="fw-v23-validation-") as temp:
        root = Path(temp).resolve()
        dataset = stage(rows, root)
        model_path = root / "model.pt"
        shutil.copyfile(checkpoint, model_path)
        if digest(model_path) != model_hash:
            raise ValueError("checkpoint changed after preflight")
        for imgsz in RESOLUTIONS:
            model = YOLO(str(model_path))
            if {int(k): str(v).lower() for k, v in model.names.items()} != NAMES:
                raise ValueError("expected classes 0=smoke and 1=fire")
            metrics = model.val(data=str(dataset), split="val", imgsz=imgsz, device=device,
                                batch=1, rect=False, workers=0, conf=0.001, iou=0.45, max_det=25,
                                plots=False, verbose=False, project=str(root / "output"), name=str(imgsz))
            per_class = {}
            for metric_index, cls in enumerate(metrics.box.ap_class_index):
                precision, recall, ap50, ap = (float(v) for v in metrics.box.class_result(metric_index))
                per_class[NAMES[int(cls)]] = dict(precision=precision, recall=recall, ap50=ap50, ap50_95=ap)
            if per_class.keys() != set(NAMES):
                raise ValueError("evaluator did not produce both class metrics")
            stages_ms = {k: float(v) for k, v in metrics.speed.items()}
            latency_ms = sum(stages_ms[key] for key in ("preprocess", "inference", "postprocess"))
            results.append({
                "imgsz": imgsz, "map50": float(metrics.box.map50), "map50_95": float(metrics.box.map),
                "precision": float(metrics.box.mp), "recall": float(metrics.box.mr),
                "per_class": per_class, "detector_stages_ms_per_image": stages_ms,
                "frames_per_second_detector_stages": 1000 / latency_ms if latency_ms > 0 else None,
                "small_object": None,
            })
            candidates.extend(review_queue(model, imgsz, device, rows, root, model_hash))
    return {"ultralytics": __version__, "device": device, "validation_frames": len(rows),
            "metrics": results, "human_review_candidates": candidates}


def main() -> int:
    """Prepare an auditable receipt even when validation inputs are blocked."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--validation-receipt", type=Path, required=True)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--preflight-only", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = {"status": "BLOCKED_DATA", "split": "validation", "metrics": None}
    code = 2
    try:
        model_hash = digest(args.checkpoint)
        result["checkpoint_sha256"] = model_hash
        receipt_bytes = args.validation_receipt.read_bytes()
        result["validation_receipt_sha256"] = hashlib.sha256(receipt_bytes).hexdigest()
        receipt = json.loads(receipt_bytes)
        rows = preflight(receipt, args.data_root.resolve(), model_hash)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        result["blocker"] = type(exc).__name__
        result["detail"] = "Required local validation evidence file missing or unreadable" if isinstance(exc, OSError) else str(exc)
    else:
        try:
            if args.preflight_only:
                result.update(status="PREFLIGHT_PASS", validation_frames=len(rows))
            else:
                result.update(evaluate(args.checkpoint, rows, model_hash, args.device), status="MEASURED_VALIDATION")
            code = 0
        except Exception as exc:
            result.update(status="EVALUATION_FAILED", blocker=type(exc).__name__)
            code = 1
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
