"""Read-only validation input fingerprints and immutable ablation generations."""

import csv
import glob
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import sys
from uuid import uuid4

import yaml


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def validation_dataset(data_yaml: Path, *, required: bool) -> dict | None:
    """Fingerprint local Val membership and the image/label files the loader maps."""
    if not data_yaml.is_file():
        if required:
            raise FileNotFoundError(data_yaml)
        return None
    data = yaml.safe_load(data_yaml.read_text(encoding="utf-8-sig"))
    specs = data.get("val", data.get("validation"))
    if not specs:
        if required:
            raise ValueError("A local Validation split is required")
        return None
    root = Path(data.get("path") or data_yaml.parent)
    if not root.is_dir():
        raise ValueError("Validation root must resolve locally without a loader fallback")
    # Use the installed loader's format allowlist and label mapping.
    from ultralytics.data.utils import IMG_FORMATS, img2label_paths

    files, listings = [], []
    for spec in ([specs] if isinstance(specs, str) else specs):
        path = (root / spec).resolve(strict=True)
        if path.is_dir():
            files.extend(glob.glob(str(Path(glob.escape(path)) / "**" / "*.*"), recursive=True))
        elif path.is_file() and path.suffix.lower() == ".txt":
            listings.append((str(path), sha256_file(path)))
            files.extend(str(path.parent / row[2:]) if row.startswith("./") else row
                         for row in path.read_text(encoding="utf-8-sig").strip().splitlines())
        else:
            raise ValueError(f"Validation membership is not a local directory or text list: {path}")
    images = sorted(name.replace("/", os.sep) for name in files
                    if name.rpartition(".")[-1].lower() in IMG_FORMATS)
    if not images:
        raise ValueError("Validation split has no supported images")
    digest = hashlib.sha256()
    labels = img2label_paths(images)
    for image, label in zip(images, labels):
        image_path, label_path = Path(image), Path(label)
        row = [image, sha256_file(image_path), label,
               sha256_file(label_path) if label_path.is_file() else None]
        digest.update((json.dumps(row) + "\n").encode("utf-8"))
    return {"membership_sha256": digest.hexdigest(), "image_count": len(images), "lists": [list(x) for x in listings]}


def evaluator_environment() -> dict:
    packages = {}
    for name in ("ultralytics", "torch", "torchvision", "numpy", "opencv-python", "PyYAML"):
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = None
    return {"python": sys.version, "packages": packages}


def current_generation(output: Path) -> dict | None:
    marker = output / "ablation_current.json"
    if not marker.exists():
        return None
    pointer = json.loads(marker.read_text(encoding="utf-8"))
    generation = pointer["generation_id"]
    if not isinstance(generation, str) or len(generation) != 32 or set(generation) - set("0123456789abcdef"):
        raise ValueError("Invalid ablation generation ID")
    folder = output / "generations" / generation
    names = ("ablation_results.json", "ablation_results.csv")
    contents = {name: (folder / name).read_bytes() for name in names}
    if any(hashlib.sha256(contents[name]).hexdigest() != pointer["sha256"][name] for name in names):
        raise ValueError("Ablation generation checksum mismatch")
    result = json.loads(contents[names[0]])
    if result.get("generation_id") != generation:
        raise ValueError("Ablation generation ID mismatch")
    return result


def publish_generation(output: Path, summary: dict) -> None:
    """Publish the pair through one atomic pointer. Keep older generations readable."""
    generation = uuid4().hex
    folder = output / "generations" / generation
    folder.mkdir(parents=True, exist_ok=False)
    summary["generation_id"] = generation
    result = folder / "ablation_results.json"
    csv_path = folder / "ablation_results.csv"
    columns = ["generation_id", "run_id", "axis", "value", "map50", "map50_95", "smoke_map50",
               "fire_map50", "status", "event_level_status", "config_hash", "timestamp"]
    with result.open("x", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2, allow_nan=False)
        handle.flush()
        os.fsync(handle.fileno())
    with csv_path.open("x", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(dict(row, generation_id=generation) for row in summary["runs"])
        handle.flush()
        os.fsync(handle.fileno())
    pointer = {"generation_id": generation, "sha256": {p.name: sha256_file(p) for p in (result, csv_path)}}
    staging = output / f".ablation_current.{generation}.json"
    with staging.open("x", encoding="utf-8") as handle:
        json.dump(pointer, handle)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(staging, output / "ablation_current.json")
