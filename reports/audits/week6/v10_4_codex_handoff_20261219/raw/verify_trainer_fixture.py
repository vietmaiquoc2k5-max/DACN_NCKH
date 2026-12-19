"""Run the missing architecture/strategy combinations on a two-class synthetic fixture."""
import json
from pathlib import Path
import sys
import tempfile
import time

import cv2
import numpy as np
import torch
from ultralytics import RTDETR, YOLO
from ultralytics.utils.torch_utils import unwrap_model
import yaml

from src.domain_adaptation.contracts import state_digest
from src.domain_adaptation.train_da import (
    STRATEGIES_CONFIG, apply_backbone_freeze, register_trainer_freeze_callbacks, resolve_backbone_freeze_count,
)


def make_dataset(root):
    for split in ("train", "val"):
        images = root / "images" / split
        labels = root / "labels" / split
        images.mkdir(parents=True)
        labels.mkdir(parents=True)
        rng = np.random.default_rng(557 if split == "train" else 558)
        for i in range(2):
            name = f"technical_{split}_{i}"
            pixels = rng.integers(0, 256, (128, 128, 3), dtype=np.uint8)
            assert cv2.imwrite(str(images / f"{name}.jpg"), pixels)
            (labels / f"{name}.txt").write_text(f"{i} 0.5 0.5 0.4 0.4\n", encoding="utf-8")
    config = root / "data.yaml"
    config.write_text(yaml.safe_dump({"path": str(root), "train": "images/train", "val": "images/val",
                                     "names": {0: "smoke", 1: "fire"}}), encoding="utf-8")
    return config


def run_case(config, root, architecture, strategy):
    use_detr = architecture == "rtdetr-l"
    model = (RTDETR if use_detr else YOLO)(architecture + ".yaml")
    count = resolve_backbone_freeze_count(model, STRATEGIES_CONFIG[strategy]["freeze"])
    assert count == (11 if architecture.startswith("yolo11") else 10)
    apply_backbone_freeze(model, count)
    audit = register_trainer_freeze_callbacks(model, count)
    model.train(data=str(config), epochs=1, imgsz=128 if use_detr else 64, batch=2,
                device="cpu", workers=0, freeze=count, lr0=.05, optimizer="SGD", warmup_epochs=0,
                val=False, plots=False, save=False, amp=False, project=str(root / "runs"),
                name=f"{architecture}-{strategy}", verbose=False)
    assert audit["optimizer_frozen_leak_count"] == 0
    assert audit["backbone_norm_all_eval"] and audit["backbone_invariant"] and audit["neck_head_updated"]
    raw = unwrap_model(model.trainer.model)
    prefixes = tuple(f"model.{i}." for i in range(count))
    assert all(not v.requires_grad for n,v in raw.named_parameters() if n.startswith(prefixes))
    assert all(v.requires_grad for n,v in raw.named_parameters() if not n.startswith(prefixes) and ".dfl." not in n)
    assert state_digest(raw, prefixes) == audit["backbone_digest_after"]
    return audit


def main(out):
    torch.set_num_threads(2)
    cv2.setNumThreads(1)
    cases = [("yolov8n", "replay"), ("yolo11n", "replay")]
    cases.extend((arch, strategy) for arch in ("yolov8s", "yolo11s", "rtdetr-l") for strategy in ("freeze", "replay"))
    result = []
    with tempfile.TemporaryDirectory(prefix="fw-v104-trainer-") as scratch:
        root = Path(scratch)
        config = make_dataset(root)
        for arch, strategy in cases:
            start = time.monotonic()
            try:
                audit = run_case(config, root, arch, strategy)
            except Exception as error:
                import traceback
                traceback.print_exc()
                result.append({"architecture":arch,"strategy":strategy,"status":"FAIL","error_type":type(error).__name__})
            else:
                result.append({"architecture":arch,"strategy":strategy,"status":"PASS","seconds":time.monotonic()-start,"audit":audit})
            out.write_text(json.dumps({"scope":"SYNTHETIC_ONLY_FREEZE_MASK_AND_ACTUAL_TRAINER_STEP", "cases":result},indent=2)+"\n",encoding="utf-8")
    return int(any(row["status"]!="PASS" for row in result))


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1])))
