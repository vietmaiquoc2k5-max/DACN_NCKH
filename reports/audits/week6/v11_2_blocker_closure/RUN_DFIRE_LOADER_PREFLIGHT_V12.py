"""V12.0 Non-destructive Ultralytics Loader Preflight on materialized DFIRE_CLEAN_V1.

Preserves DFIRE_MATERIALIZATION_RECEIPT.json untouched (with versioned backup + SHA-256),
reads expected image & bbox counts dynamically from the owner-approved split_manifest.csv,
does not delete any pre-existing .cache files, and writes a new run-ID receipt to
raw/DFIRE_LOADER_PREFLIGHT_V12.json.
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
import shutil
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parent
RAW = OUT / "raw"
ROOT = OUT.parents[3]
DATASET_DIR = ROOT / ".tools" / "datasets" / "dfire_clean_v1"
OWNER_RECEIPT = OUT / "OWNER_DECISION_RECEIPT.json"
PRIOR_RECEIPT = OUT / "DFIRE_MATERIALIZATION_RECEIPT.json"
BACKUP_RECEIPT = OUT / "DFIRE_MATERIALIZATION_RECEIPT_v11_2_backup.json"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    run_id = "v12_dfire_loader_preflight_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    RAW.mkdir(parents=True, exist_ok=True)

    # 1) Backup prior DFIRE_MATERIALIZATION_RECEIPT.json without mutating it
    prior_sha = sha256_file(PRIOR_RECEIPT)
    if not BACKUP_RECEIPT.exists():
        shutil.copy2(PRIOR_RECEIPT, BACKUP_RECEIPT)
    backup_sha = sha256_file(BACKUP_RECEIPT)
    assert prior_sha == backup_sha, "Backup receipt SHA-256 mismatch"

    # 2) Verify approved manifest SHA-256 and derive expected counts dynamically
    owner = json.loads(OWNER_RECEIPT.read_text(encoding="utf-8-sig"))
    approved_sha = owner["preview_sha256"]
    manifest_csv = DATASET_DIR / "split_manifest.csv"
    actual_manifest_sha = sha256_file(manifest_csv)
    if actual_manifest_sha != approved_sha:
        raise RuntimeError(
            f"split_manifest.csv SHA-256 mismatch: expected={approved_sha}, actual={actual_manifest_sha}"
        )

    expected_images: Counter[str] = Counter()
    expected_boxes: Counter[str] = Counter()
    with manifest_csv.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            split = row["original_split"]
            expected_images[split] += 1
            lbl_path = DATASET_DIR / "labels" / split / Path(row["label"]).name
            with lbl_path.open("r", encoding="utf-8") as lfh:
                expected_boxes[split] += sum(1 for line in lfh if line.strip())

    # 3) Record any pre-existing .cache files (never delete pre-existing caches)
    preexisting_caches = {p.resolve() for p in DATASET_DIR.rglob("*.cache")}

    # 4) Configure isolated Ultralytics settings dir
    cfg_dir = ROOT / ".tools" / f"v12_ultralytics_cfg_{run_id}"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    os.environ["YOLO_CONFIG_DIR"] = str(cfg_dir)

    import ultralytics
    from ultralytics.cfg import get_cfg
    from ultralytics.data.build import build_yolo_dataset

    cfg = get_cfg(
        overrides={
            "imgsz": 640,
            "cache": False,
            "workers": 0,
            "rect": False,
            "task": "detect",
            "fraction": 1.0,
        }
    )

    splits_result = {}
    for split in ("train", "val", "test"):
        dataset = build_yolo_dataset(
            cfg,
            str(DATASET_DIR / "images" / split),
            16,
            {"names": {0: "smoke", 1: "fire"}, "nc": 2},
            mode="val",
        )
        actual_cls: Counter[int] = Counter()
        for label in dataset.labels:
            actual_cls.update(int(c) for c in label["cls"].reshape(-1))
        sample0 = dataset[0]
        splits_result[split] = {
            "expected_images": int(expected_images[split]),
            "loader_images": int(len(dataset)),
            "expected_bbox": int(expected_boxes[split]),
            "loader_bbox": int(sum(actual_cls.values())),
            "loader_smoke": int(actual_cls[0]),
            "loader_fire": int(actual_cls[1]),
            "first_image_shape": list(sample0["img"].shape),
        }
        print(f"[{split}] {splits_result[split]}", flush=True)

    # Record newly created caches without touching any pre-existing caches
    post_caches = {p.resolve() for p in DATASET_DIR.rglob("*.cache")}
    new_caches = sorted(str(p) for p in (post_caches - preexisting_caches))

    pass_counts = all(
        r["expected_images"] == r["loader_images"] and r["expected_bbox"] == r["loader_bbox"]
        for r in splits_result.values()
    )

    # Confirm prior receipt was NEVER modified
    assert sha256_file(PRIOR_RECEIPT) == prior_sha, "Prior receipt was unexpectedly modified!"

    receipt = {
        "run_id": run_id,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_path": str(DATASET_DIR),
        "approved_manifest_sha256": approved_sha,
        "prior_receipt_path": str(PRIOR_RECEIPT),
        "prior_receipt_sha256_unchanged": prior_sha,
        "backup_receipt_path": str(BACKUP_RECEIPT),
        "backup_receipt_sha256": backup_sha,
        "ultralytics_version": ultralytics.__version__,
        "ultralytics_config_dir": str(cfg_dir),
        "preexisting_caches": sorted(str(p) for p in preexisting_caches),
        "new_caches_created": new_caches,
        "splits": splits_result,
        "pass_counts": pass_counts,
        "command": " ".join([sys.executable, *sys.argv]),
        "training_executed": False,
        "scientific_gate_authorization": False,
    }

    out_json = RAW / "DFIRE_LOADER_PREFLIGHT_V12.json"
    out_json.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    out_sha = sha256_file(out_json)
    (RAW / "DFIRE_LOADER_PREFLIGHT_V12.sha256").write_text(out_sha + "\n", encoding="utf-8")
    print(f"Wrote {out_json} (pass_counts={pass_counts}, sha256={out_sha})", flush=True)
    return 0 if pass_counts else 2


if __name__ == "__main__":
    raise SystemExit(main())
