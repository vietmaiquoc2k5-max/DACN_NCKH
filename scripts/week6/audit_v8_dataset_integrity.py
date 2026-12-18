"""Read-only D-Fire image integrity audit. Output is a new diagnostic directory."""
from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

SPLITS = ("train", "val", "test")
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}
DIGEST = hashlib.sha256


def fingerprint(image):
    """Return a 64-bit DCT similarity fingerprint; it is not an identity."""
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    small = cv2.resize(gray, (32, 32), interpolation=cv2.INTER_AREA)
    coefficients = cv2.dct(small.astype(np.float32))[:8, :8].flatten()
    coefficients[0] = 0
    bits = coefficients > np.median(coefficients[1:])
    return int.from_bytes(np.packbits(bits).tobytes(), "big")


def inspect_image(root, split, path):
    info = path.stat()
    data = path.read_bytes()
    label = root / split / "labels" / path.relative_to(root / split / "images").with_suffix(".txt")
    annotations = label.read_bytes() if label.is_file() else None
    image = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
    pixel, perceptual, width, height = "", "", "", ""
    if image is not None:
        height, width = image.shape[:2]
        pixel = DIGEST(f"{width}:{height}:BGR8:".encode() + image.tobytes()).hexdigest()
        perceptual = f"{fingerprint(image):016x}"
    resolved = path.resolve()
    try:
        resolved_name = resolved.relative_to(root.resolve()).as_posix()
    except ValueError:
        resolved_name = "OUTSIDE_DATASET_ROOT"
    return {
        "path": path.relative_to(root).as_posix(), "split": split, "resolved_path": resolved_name,
        "bytes": len(data), "raw_sha256": DIGEST(data).hexdigest(), "pixel_sha256": pixel,
        "phash": perceptual, "width": width, "height": height, "format_suffix": path.suffix.lower(),
        "decode_status": "DECODED" if image is not None else "FAILED", "annotation": label.relative_to(root).as_posix(),
        "annotation_sha256": DIGEST(annotations).hexdigest() if annotations is not None else "",
        "normalized_annotation_sha256": DIGEST(b"\n".join(sorted(b" ".join(line.split()) for line in annotations.splitlines() if line.strip()))).hexdigest() if annotations is not None else "",
        "symlink": path.is_symlink(), "hardlink_count": info.st_nlink, "device": info.st_dev, "inode": info.st_ino,
    }


def duplicate_groups(rows, field):
    groups = defaultdict(list)
    for row in rows:
        if row[field]:
            groups[row[field]].append(row)
    return {digest: group for digest, group in groups.items() if len(group) > 1}


def cross_split(groups):
    result = []
    for a, b in itertools.combinations(SPLITS, 2):
        pairs = [(sum(x["split"] == a for x in g), sum(x["split"] == b for x in g)) for g in groups.values()]
        pairs = [(x, y) for x, y in pairs if x and y]
        result.append({"split_a": a, "split_b": b, "hash_groups": len(pairs),
                       "files_a": sum(x for x, _ in pairs), "files_b": sum(y for _, y in pairs),
                       "file_pairs": sum(x * y for x, y in pairs)})
    return result


def perceptual_candidates(rows, max_distance=4):
    """Band lookup gives all qualifying hash candidates, without all-pairs image comparison."""
    # Five disjoint bands guarantee one equal band when at most four bits differ.
    if not 0 <= max_distance <= 4:
        raise ValueError("Screening radius must be between zero and four")
    # Collapse decoded duplicates by split but retain cross-split re-encodes as explicit evidence.
    unique = {}
    for r in rows:
        if r["phash"]:
            unique.setdefault((r["split"], r["pixel_sha256"]), r)
    bands = ((0, 13), (13, 13), (26, 13), (39, 13), (52, 12))
    def keys(n):
        return [(offset, (n >> offset) & ((1 << width) - 1)) for offset, width in bands]
    index = defaultdict(set)
    for i, r in enumerate(unique.values()):
        for k in keys(int(r["phash"], 16)):
            index[k].add(i)
    items = list(unique.values())
    for i, r in enumerate(items):
        n = int(r["phash"], 16)
        for j in sorted(set().union(*(index[k] for k in keys(n)))):
            other = items[j]
            if j <= i or r["split"] == other["split"] or r["raw_sha256"] == other["raw_sha256"]:
                continue
            distance = (n ^ int(other["phash"], 16)).bit_count()
            if distance <= max_distance:
                yield {"path_a": r["path"], "path_b": other["path"], "distance": distance,
                       "pixel_exact": r["pixel_sha256"] == other["pixel_sha256"],
                       "classification": "PERCEPTUAL_CANDIDATE_ONLY"}


def write_table(path, fields, rows):
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def audit(root, out):
    cv2.setNumThreads(1)
    tasks = [(split, path) for split in SPLITS
             for path in sorted((root / split / "images").rglob("*"))
             if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES]
    if any(not any(s == split for s, _ in tasks) for split in SPLITS):
        raise ValueError("Each configured split must have at least one image")
    if out.resolve().is_relative_to(root.resolve()):
        raise ValueError("Output must be outside the dataset")
    out.mkdir()
    with ThreadPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(lambda x: inspect_image(root, *x), tasks))
    write_table(out / "DFIRE_PHYSICAL_INVENTORY.csv", list(rows[0]), rows)
    raw, pixel = (duplicate_groups(rows, field) for field in ("raw_sha256", "pixel_sha256"))
    identity = defaultdict(set)
    for row in rows:
        if row["inode"]:
            identity[(row["device"], row["inode"])].add(row["split"])
    exact = []
    for digest, group in sorted(raw.items()):
        labels = {r["normalized_annotation_sha256"] for r in group if r["annotation_sha256"]}
        exact.append({"sha256": digest, **{s: sum(r["split"] == s for r in group) for s in SPLITS},
                      "split_count": len({r["split"] for r in group}), "different_normalized_labels": len(labels) > 1,
                      "missing_label_files": sum(not r["annotation_sha256"] for r in group),
                      "paths": "|".join(r["path"] for r in group)})
    write_table(out / "DFIRE_EXACT_DUPLICATE_GROUPS.csv", list(exact[0]) if exact else
                ["sha256", *SPLITS, "split_count", "different_normalized_labels", "missing_label_files", "paths"], exact)
    write_table(out / "DFIRE_LABEL_CONFLICTS.csv", ["sha256", *SPLITS, "split_count", "different_normalized_labels", "missing_label_files", "paths"],
                (r for r in exact if r["different_normalized_labels"] or r["missing_label_files"]))
    overlap = cross_split(raw)
    write_table(out / "DFIRE_CROSS_SPLIT_OVERLAP.csv", list(overlap[0]), overlap)
    counts = Counter()
    def candidates():
        for row in perceptual_candidates(rows):
            counts[row["distance"]] += 1
            yield row
    write_table(out / "DFIRE_NEAR_DUPLICATE_CANDIDATES.csv",
                ["path_a", "path_b", "distance", "pixel_exact", "classification"], candidates())
    receipt = {"opencv": cv2.__version__, "counts": dict(Counter(r["split"] for r in rows)),
               "unique_raw_hashes": {s: len({r["raw_sha256"] for r in rows if r["split"] == s}) for s in SPLITS},
               "within_split_duplicate_groups": {s: sum(r[s] > 1 for r in exact) for s in SPLITS},
               "decode_failures": sum(r["decode_status"] == "FAILED" for r in rows), "raw_overlap": overlap,
               "pixel_overlap": cross_split(pixel), "cross_split_path_alias_groups": sum(len(v) > 1 for v in identity.values()),
               "cross_split_label_conflicts": sum(r["different_normalized_labels"] and r["split_count"] > 1 for r in exact),
               "near_duplicate_distance_counts": dict(sorted(counts.items())),
               "dataset_fingerprint_sha256": DIGEST("\n".join(
                   f"{r['path']}:{r['raw_sha256']}:{r['annotation_sha256']}" for r in rows).encode()).hexdigest()}
    (out / "inventory_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.dataset, args.output), indent=2))


if __name__ == "__main__":
    main()
