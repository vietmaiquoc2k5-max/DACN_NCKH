"""Compare detector resolutions on a hash-locked, human-reviewed validation cohort."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from itertools import zip_longest
from pathlib import Path
import re
import shutil
import tempfile
from typing import Any, Iterator


RESOLUTIONS = (416, 640, 832)
NAMES = {0: "smoke", 1: "fire"}
SUFFIXES = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
RUNTIME_CONF = 0.35
NMS_IOU = 0.45
MATCH_IOU = 0.50


class ProvenanceBlocked(ValueError):
    """The checkpoint training provenance is incomplete or mismatched."""


def sha256_set(values: list[str]) -> set[str]:
    """Validate a SHA-256 inventory before using it for exact overlap checks."""
    if not isinstance(values, list) or any(
        not isinstance(value, str) or not re.fullmatch(r"[a-f0-9]{64}", value)
        for value in values
    ):
        raise ValueError("expected a lowercase SHA-256 inventory")
    return set(values)


def load_evidence(root: Path, reference: dict[str, str]) -> dict[str, Any]:
    """Read and verify the same bytes to which a receipt refers."""
    path = (root / reference["path"]).resolve()
    if not path.is_relative_to(root):
        raise ValueError("validation evidence path leaves its data root")
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != reference["sha256"]:
        raise ValueError("validation evidence digest mismatch")
    return json.loads(content)


def validation_inventory_sha256(frames: list[dict[str, Any]]) -> str:
    """Bind leakage review to source, frame, image and label identities."""
    identities = sorted(
        (frame["source_id"], str(frame["frame_id"]), frame["image_sha256"], frame["label_sha256"])
        for frame in frames
    )
    return hashlib.sha256(json.dumps(identities, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


def digest(path: Path) -> str:
    """Return a file digest without modifying its contents."""
    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(block)
    return hasher.hexdigest()


def strict_zip(*iterables):
    """Pair streaming results without silently dropping unmatched items on Python 3.9."""
    missing = object()
    for items in zip_longest(*iterables, fillvalue=missing):
        if any(item is missing for item in items):
            raise ValueError("iterables have different lengths")
        yield items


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
    if receipt["schema_version"] != 1:
        raise ValueError("unsupported validation receipt schema")
    if receipt["checkpoint_sha256"] != model_hash:
        raise ProvenanceBlocked("validation receipt targets a different checkpoint")
    try:
        membership = load_evidence(root, receipt["checkpoint_training_membership"])
        if (
            membership["status"] != "VERIFIED_COMPLETE" or membership["checkpoint_sha256"] != model_hash
            or membership["scope"] != "ALL_PROJECT_TRAINING_STAGES"
            or not membership["run_ref"] or not membership["parent_provenance_ref"]
        ):
            raise ValueError("training membership must cover the checkpoint and its project training ancestry")
        training_hashes = sha256_set(membership["image_sha256"])
        if not training_hashes or not membership["source_ids"]:
            raise ValueError("training image and source inventories are required")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise ProvenanceBlocked("missing or incomplete checkpoint training membership evidence") from exc
    if receipt["status"] != "APPROVED_VALIDATION_ONLY":
        raise ValueError("approved validation-only receipt required")
    splits = receipt["source_ids_by_split"]
    if set(splits) != {"train", "validation", "test"}:
        raise ValueError("train, validation and test source membership must be documented")
    train, val, test = (set(splits[key]) for key in ("train", "validation", "test"))
    if not all(isinstance(source, str) and source.strip() for source in train | val | test):
        raise ValueError("source IDs must be nonempty strings")
    if not val or train & val or test & val or train & test:
        raise ValueError("source IDs must be disjoint across video splits")
    if train != set(membership["source_ids"]):
        raise ProvenanceBlocked("declared train sources differ from checkpoint training membership")
    reserved_test = load_evidence(root, receipt["reserved_test_membership"])
    if reserved_test["status"] != "VERIFIED_RESERVED_TEST" or test != set(reserved_test["source_ids"]):
        raise ValueError("reserved Test source inventory does not match the split")
    reserved_hashes = sha256_set(reserved_test["image_sha256"])
    if bool(test) != bool(reserved_hashes):
        raise ValueError("reserved Test image hashes are missing or inconsistent")
    review = load_evidence(root, receipt["human_gt_review"])
    if (
        review["status"] != "VERIFIED_HUMAN_GT" or not review["reviewer"]
        or not review["cross_review_ref"] or not review["usage_approval_ref"]
    ):
        raise ValueError("verified human GT, cross-review and usage approval evidence required")
    human_approval = {
        (frame["source_id"], str(frame["frame_id"]), frame["image_sha256"],
         frame["label_sha256"], frame["gt_reference"])
        for frame in review["approved_frames"]
    }
    leakage = load_evidence(root, receipt["leakage_review"])
    if (
        leakage["status"] != "VERIFIED_NO_CROSS_SPLIT_OVERLAP"
        or leakage["unresolved_candidates"] != 0
        or not all(leakage[key] for key in ("reviewer", "source_alias_review_ref", "near_duplicate_audit_ref"))
        or leakage["checkpoint_training_membership_sha256"] != receipt["checkpoint_training_membership"]["sha256"]
        or leakage["reserved_test_membership_sha256"] != receipt["reserved_test_membership"]["sha256"]
        or leakage["validation_inventory_sha256"] != validation_inventory_sha256(receipt["validation_frames"])
    ):
        raise ValueError("source and near-duplicate review is pending or targets different evidence")

    retained = []
    seen_ids = set()
    seen_hashes = set()
    classes = set()
    for frame in receipt["validation_frames"]:
        source, frame_id = frame["source_id"], frame["frame_id"]
        if source not in val or frame_id is None or not str(frame_id).strip() or (source, str(frame_id)) in seen_ids:
            raise ValueError("unknown validation source or repeated source/frame ID")
        approval_key = (source, str(frame_id), frame["image_sha256"], frame["label_sha256"], frame["gt_reference"])
        if not frame["gt_reference"] or approval_key not in human_approval:
            raise ValueError("frame is missing human review or GT reference")
        key = frame["image_sha256"]
        if key in training_hashes or key in reserved_hashes or key in seen_hashes:
            raise ValueError("duplicate validation image or overlap with training or reserved Test")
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


def review_queue(
    model: Any, imgsz: int, device: str, rows: list[dict[str, Any]], root: Path,
    model_hash: str, counts: dict[int, dict[str, int]],
) -> Iterator[dict[str, Any]]:
    """Yield review candidates and tally class outcomes at the fixed runtime threshold."""
    paths = sorted((root / "images" / "val").iterdir())
    outputs = model.predict([str(p) for p in paths], stream=True, imgsz=imgsz, device=device,
                            batch=1, conf=RUNTIME_CONF, iou=NMS_IOU, max_det=25, verbose=False)
    for path, row, result in strict_zip(paths, rows, outputs):
        if Path(result.path).name != path.name:
            raise ValueError("prediction output order does not match the manifest")
        boxes = result.boxes
        candidates = sorted(
            strict_zip(boxes.cls.tolist(), boxes.conf.tolist(), boxes.xywhn.tolist()),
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
            if score >= MATCH_IOU:
                unmatched.remove(index)
                counts[int(cls)]["tp"] += 1
            else:
                counts[int(cls)]["fp"] += 1
                issues.append({"candidate": "UNMATCHED_PREDICTION", "prediction": {
                    "class_id": int(cls), "confidence": confidence, "xywhn": xywh,
                }})
        for index in sorted(unmatched):
            counts[row["boxes"][index][0]]["fn"] += 1
            issues.append({"candidate": "UNMATCHED_GT", "prediction": None, "gt_box_index": index})
        for issue in issues:
            yield {
                **issue, "source_id": row["source_id"], "frame_id": row["frame_id"],
                "split": "validation", "model_sha256": model_hash, "imgsz": imgsz,
                "gt_reference": row["gt_reference"], "human_review_status": "PENDING",
                "human_error_category": None,
            }


def fixed_threshold_metrics(counts: dict[int, dict[str, int]]) -> dict[str, Any]:
    """Report micro-averaged and per-class precision/recall at fixed confidence."""
    def ratios(tp: int, fp: int, fn: int) -> dict[str, Any]:
        return {
            "tp": tp, "fp": fp, "fn": fn,
            "precision": tp / (tp + fp) if tp + fp else None,
            "recall": tp / (tp + fn) if tp + fn else None,
        }

    micro = {key: sum(row[key] for row in counts.values()) for key in ("tp", "fp", "fn")}
    return {
        "confidence": RUNTIME_CONF, "match_iou": MATCH_IOU, "nms_iou": NMS_IOU,
        "micro": ratios(**micro),
        "per_class": {NAMES[cls]: ratios(**row) for cls, row in counts.items()},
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
                                batch=1, rect=False, workers=0, conf=0.001, iou=NMS_IOU, max_det=25,
                                plots=False, verbose=False, project=str(root / "output"), name=str(imgsz))
            per_class = {}
            for metric_index, cls in enumerate(metrics.box.ap_class_index):
                precision, recall, ap50, ap = (float(v) for v in metrics.box.class_result(metric_index))
                per_class[NAMES[int(cls)]] = dict(precision=precision, recall=recall, ap50=ap50, ap50_95=ap)
            if per_class.keys() != set(NAMES):
                raise ValueError("evaluator did not produce both class metrics")
            stages_ms = {k: float(v) for k, v in metrics.speed.items()}
            latency_ms = sum(stages_ms[key] for key in ("preprocess", "inference", "postprocess"))
            counts = {cls: {"tp": 0, "fp": 0, "fn": 0} for cls in NAMES}
            candidates.extend(review_queue(model, imgsz, device, rows, root, model_hash, counts))
            results.append({
                "imgsz": imgsz, "map50": float(metrics.box.map50), "map50_95": float(metrics.box.map),
                "precision": float(metrics.box.mp), "recall": float(metrics.box.mr),
                "precision_recall_aggregation": "Ultralytics validation curve",
                "runtime_fixed_threshold": fixed_threshold_metrics(counts),
                "per_class": per_class, "detector_stages_ms_per_image": stages_ms,
                "detector_latency_ms_per_image": latency_ms,
                "frames_per_second_detector_stages": 1000 / latency_ms if latency_ms > 0 else None,
                "small_object": None,
            })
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
    result = {"status": "BLOCKED_DATA", "split": "validation", "validation_frames": 0, "metrics": None}
    code = 2
    try:
        model_hash = digest(args.checkpoint)
        result["checkpoint_sha256"] = model_hash
        receipt_bytes = args.validation_receipt.read_bytes()
        result["validation_receipt_sha256"] = hashlib.sha256(receipt_bytes).hexdigest()
        receipt = json.loads(receipt_bytes)
        rows = preflight(receipt, args.data_root.resolve(), model_hash)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        if isinstance(exc, ProvenanceBlocked):
            result["status"] = "BLOCKED_PROVENANCE"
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
