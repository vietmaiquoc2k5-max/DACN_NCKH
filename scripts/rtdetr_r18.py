"""Permit-bound RT-DETR-R18 runner with a self-contained synthetic smoke test."""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import math
import statistics
import tempfile
import time
from pathlib import Path

from src.training_guard import require_training_permit, split_fingerprint

PINS = {
    "config.json": "8493be71f51a1c0a741f8f71ec151039227579379de7bcba047c0470d9320c3c",
    "model.safetensors": "fe87a5a30f5daf298d10794c7682a63b6107986f97d6a770ba948d89e4340093",
    "preprocessor_config.json": "ffb4b9461a1dad746be8f0f9c8330ed7743a1ba5fba4f75c232cd281b3d4c64a",
}
SEEDS = (42, 123, 456)
LABELS = {0: "smoke", 1: "fire"}


def verify(root: Path) -> None:
    """Reject any deviation from PekingU/rtdetr_r18vd revision ac77a11."""
    for name, digest in PINS.items():
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unexpected R18 file {name}")


def parse_boxes(lines: list[str]) -> tuple[list[int], list[list[float]]]:
    """Validate normalized YOLO labels, including empty negatives."""
    ids, boxes = [], []
    for line in lines:
        if not line.strip():
            continue
        label, *coords = line.split()
        x, y, w, h = map(float, coords)
        if int(label) not in LABELS or not (0 < w <= 1 and 0 < h <= 1
                and w/2-1e-6 <= x <= 1-w/2+1e-6 and h/2-1e-6 <= y <= 1-h/2+1e-6):
            raise ValueError("Invalid YOLO box")
        ids.append(int(label))
        boxes.append([x, y, w, h])
    return ids, boxes


def summarize(rows: list[dict]) -> dict:
    """Aggregate one matching validation protocol and all three distinct seeds."""
    if sorted(r["seed"] for r in rows) != list(SEEDS) or len({r["protocol"] for r in rows}) != 1:
        raise ValueError("Incomplete or mixed protocol")
    keys = set(rows[0]["metrics"])
    if not keys or any(set(r["metrics"]) != keys for r in rows):
        raise ValueError("Inconsistent metrics")
    result = {}
    for key in sorted(keys):
        values = [r["metrics"][key] for r in rows]
        if not all(v is not None and math.isfinite(v) and v >= 0 for v in values):
            raise ValueError("Undefined metric")
        result[key] = dict(mean=statistics.mean(values), sd=statistics.stdev(values))
    return result


def build(root: Path):
    """Copy only shape-compatible COCO tensors and reset class-specific heads."""
    from transformers import RTDetrConfig, RTDetrForObjectDetection, RTDetrImageProcessor
    from safetensors.torch import load_file

    verify(root)
    config = RTDetrConfig.from_json_file(str(root / "config.json"))
    if config.backbone_config.depths != [2]*4 or config.backbone_config.layer_type != "basic":
        raise ValueError("Expected basic ResNet-18")
    config.id2label = LABELS
    config.label2id = {v: k for k, v in LABELS.items()}
    model = RTDetrForObjectDetection(config)
    state = load_file(str(root / "model.safetensors"))
    target = model.state_dict()
    for key in list(state):
        if key in target and state[key].shape != target[key].shape:
            if not any(name in key for name in ("class_embed", "enc_score_head")):
                raise ValueError(key)
            del state[key]
    missing, extra = model.load_state_dict(state, strict=False)
    shared = {v.data_ptr() for k, v in target.items() if k in state}
    unbound = [k for k in missing if target[k].data_ptr() not in shared
               and not any(n in k for n in ("class_embed", "enc_score_head"))]
    if unbound or extra:
        raise ValueError((unbound, extra))
    processor = RTDetrImageProcessor.from_json_file(str(root / "preprocessor_config.json"))
    return model, processor


def sample(path: Path | None, processor, device: str):
    """Prepare one 640-square sample or an in-memory geometric fixture."""
    import torch
    from PIL import Image, ImageDraw

    if path is None:
        image = Image.new("RGB", (640, 640))
        ImageDraw.Draw(image).rectangle((160, 160, 480, 480), fill="orange")
        lines = ["1 .5 .5 .5 .5"]
    else:
        with Image.open(path) as source:
            image = source.convert("RGB")
        lines = (path.parents[1] / "labels" / (path.stem + ".txt")).read_text().splitlines()
    ids, boxes = parse_boxes(lines)
    x = processor(images=image, return_tensors="pt").pixel_values.to(device)
    if tuple(x.shape) != (1, 3, 640, 640):
        raise ValueError("Unexpected preprocessing")
    return x, {"class_labels": torch.tensor(ids, dtype=torch.long, device=device),
               "boxes": torch.tensor(boxes, dtype=torch.float32, device=device).reshape(-1, 4)}


def evaluate(model, processor, paths: list, device: str) -> dict:
    """COCO AP and class-aware greedy P/R at IoU .50 and confidence .25."""
    import torch
    from torchvision.ops import box_convert, box_iou
    from torchmetrics.detection import MeanAveragePrecision

    model.eval()
    metric = MeanAveragePrecision(class_metrics=True, extended_summary=True)
    counts = [[0, 0, 0] for _ in LABELS]
    elapsed = 0.
    with torch.inference_mode():
        for path in paths:
            x, y = sample(path, processor, device)
            if device == "cuda":
                torch.cuda.synchronize()
            start = time.perf_counter()
            output = model(pixel_values=x)
            if device == "cuda":
                torch.cuda.synchronize()
            elapsed += time.perf_counter() - start
            pred = processor.post_process_object_detection(output, threshold=0., target_sizes=[(640, 640)])[0]
            pred = {k: v.cpu() for k, v in pred.items()}
            gt = dict(boxes=640 * box_convert(y["boxes"].cpu(), "cxcywh", "xyxy"), labels=y["class_labels"].cpu())
            top = pred["scores"].argsort(descending=True)[:100]
            metric.update([{k: v[top] for k, v in pred.items()}], [gt])
            for c in LABELS:
                actual = gt["boxes"][gt["labels"] == c]
                select = (pred["labels"] == c) & (pred["scores"] >= .25)
                boxes = pred["boxes"][select][pred["scores"][select].argsort(descending=True)]
                iou = box_iou(boxes, actual)
                counts[c][1] += len(boxes)
                counts[c][2] += len(actual)
                for row in iou:
                    if row.numel() and row.max() >= .5:
                        iou[:, row.argmax()] = -1
                        counts[c][0] += 1
    scores = metric.compute()
    result = {"map50": float(scores["map_50"]), "map50_95": float(scores["map"]),
              "model_fps": len(paths)/elapsed}
    for i, c in enumerate(scores["classes"].reshape(-1).tolist()):
        precision = scores["precision"][0, :, i, 0, -1]
        valid = precision[precision >= 0]
        result[LABELS[c]+"_map50"] = float(valid.mean()) if valid.numel() else None
        result[LABELS[c]+"_map50_95"] = float(scores["map_per_class"].reshape(-1)[i])
    for c, (tp, predicted, actual) in enumerate(counts + [[sum(column) for column in zip(*counts)]]):
        prefix = LABELS[c] + "_" if c in LABELS else ""
        result[prefix+"precision"] = tp/predicted if predicted else None
        result[prefix+"recall"] = tp/actual if actual else None
    return result


def execute(args: argparse.Namespace, out: Path) -> None:
    """Run a fixture or a permitted train/validation job with epoch-bound resume."""
    import torch
    torch.manual_seed(args.seed)
    device = args.device or ("cuda" if torch.cuda.is_available() else "cpu")
    fixture = args.mode == "smoke"
    params = dict(seed=args.seed, epochs=args.epochs, device=device, batch=1, imgsz=640,
                  lr=1e-4, labels=list(LABELS.values()), selection="val_map50_95")
    if fixture:
        if args.checkpoint or args.data or args.epochs != 1:
            raise ValueError("Only a single internal synthetic step is permitted")
        train, val = [None], [None]
        fingerprint = "synthetic"
    else:
        fingerprint = split_fingerprint(args.data)
        inputs = {k: args.weights / k for k in PINS}
        if args.checkpoint:
            inputs["checkpoint"] = args.checkpoint
        require_training_permit("r18_" + args.mode, out, inputs, params,
                                resume=bool(args.checkpoint), dataset_fingerprint=fingerprint)
        train, val = [sorted((args.data / split / "images").iterdir()) for split in ("train", "val")]
    model, processor = build(args.weights)
    model.to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=params["lr"])
    start, best = 0, -1.
    protocol = hashlib.sha256(json.dumps([fingerprint, PINS, {k: v for k, v in params.items() if k != "seed"}],
                                         sort_keys=True).encode()).hexdigest()
    if args.checkpoint:
        state = torch.load(args.checkpoint, map_location="cpu", weights_only=True)
        if state["protocol"] != protocol or state["seed"] != args.seed:
            raise ValueError("Resume scope mismatch")
        model.load_state_dict(state["model"])
        optimizer.load_state_dict(state["optimizer"])
        torch.set_rng_state(state["rng"])
        if device == "cuda":
            torch.cuda.set_rng_state(state["cuda_rng"])
        start, best = state["epoch"], state["best"]
    out.mkdir(parents=True, exist_ok=True)
    for epoch in range(start, args.epochs) if args.mode != "eval" else [start-1]:
        if args.mode != "eval":
            model.train()
            for i in torch.randperm(len(train)).tolist():
                x, target = sample(train[i], processor, device)
                optimizer.zero_grad(set_to_none=True)
                loss = model(pixel_values=x, labels=[target]).loss
                if not torch.isfinite(loss):
                    raise ValueError("Non-finite loss")
                loss.backward()
                optimizer.step()
        metrics = evaluate(model, processor, val, device)
        record = dict(mode=args.mode, protocol=protocol, seed=args.seed, epoch=epoch+1,
                      metrics=metrics, selected=metrics["map50_95"] > best and args.mode != "eval")
        if args.mode != "eval":
            best = max(best, metrics["map50_95"])
            file = out / f"epoch-{epoch+1}.pt"
            with file.open("xb") as stream:
                torch.save(dict(protocol=protocol, seed=args.seed, epoch=epoch+1, best=best,
                                model=model.state_dict(), optimizer=optimizer.state_dict(),
                                rng=torch.get_rng_state(), cuda_rng=torch.cuda.get_rng_state() if device == "cuda" else None), stream)
            record["sha256"] = hashlib.sha256(file.read_bytes()).hexdigest()
            if fixture:
                state = torch.load(file, weights_only=True, map_location="cpu")
                model.load_state_dict(state["model"])
                optimizer.load_state_dict(state["optimizer"])
                record = dict(mode="synthetic", device=device, shape=[640, 640], finite_loss=True,
                              validation_completed=True, reload=True, sha256=record["sha256"])
        with (out / f"{args.mode}-{epoch+1}.json").open("x") as stream:
            json.dump(record, stream, allow_nan=False)
        print(json.dumps(record))


def main() -> None:
    """Expose no Test or arbitrary fixture-data option."""
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["smoke", "train", "eval"])
    parser.add_argument("--weights", required=True, type=Path)
    parser.add_argument("--seed", type=int, choices=SEEDS, default=42)
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--device", choices=["cpu", "cuda"])
    for arg in ("data", "output", "checkpoint"):
        parser.add_argument("--"+arg, type=Path)
    args = parser.parse_args()
    if args.mode == "smoke":
        if args.data or args.output or args.checkpoint:
            parser.error("Smoke accepts no user data or checkpoints")
        args.epochs = 1
        with tempfile.TemporaryDirectory() as tmp:
            execute(args, Path(tmp))
    else:
        if not args.data or not args.output or args.epochs <= 0 or (args.mode == "eval" and not args.checkpoint):
            parser.error("Need data, output, positive epochs and checkpoint for eval")
        execute(args, args.output)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
