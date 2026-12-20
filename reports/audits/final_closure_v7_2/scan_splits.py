"""Audit local image bytes across partitions without exporting membership."""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np


def fingerprint(path: Path) -> tuple[str, str, int] | None:
    """Decode without EXIF rotation and compute a 64-bit difference hash."""
    data = path.read_bytes()
    image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
    if image is None:
        return None
    small = cv2.resize(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), (9, 8), interpolation=cv2.INTER_AREA)
    value = int.from_bytes(np.packbits(small[:, 1:] > small[:, :-1]).tobytes(), "big")
    return hashlib.sha256(data).hexdigest(), hashlib.sha256(str(image.shape).encode() + image.tobytes()).hexdigest(), value


def audit(root: Path) -> dict:
    """Count cross-split pairs. Five disjoint bands cover all distances up to four."""
    cv2.setNumThreads(1)
    files = []
    vn = root / "vn_dataset"
    videos = defaultdict(set)
    with (vn / "split_manifest.csv").open(encoding="utf-8-sig") as stream:
        for row in csv.DictReader(stream):
            videos[row["video_id"]].add(row["split"])
    for split in ("train", "val", "test"):
        for name, folder in (("VN", vn / "images" / split),
                             ("DF", root / "dfire_author_linked_kaggle_v1/data" / split / "images")):
            paths = sorted(p for p in folder.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
            if not paths:
                raise ValueError("Missing split")
            files.extend((name, split, p) for p in paths)
    counts, pairs, failures = Counter(), Counter(), Counter()
    buckets = defaultdict(list)
    history = []
    with ThreadPoolExecutor(4) as pool:
        for (name, split, _), item in zip(files, pool.map(fingerprint, (x[2] for x in files))):
            counts[name + "/" + split] += 1
            if item is None:
                failures[name + "/" + split] += 1
                continue
            raw, pixel, h = item
            candidates = set()
            for shift in range(0, 64, 13):
                band = buckets[shift, (h >> shift) & 8191]
                candidates.update(band)
                band.append(len(history))
            for i in candidates:
                other, part, r, p, value = history[i]
                if part == split:
                    continue
                key = "/".join(sorted((name, other))) + ":" + part + "-" + split
                if raw == r:
                    pairs[key + ":raw"] += 1
                if pixel == p:
                    pairs[key + ":pixel"] += 1
                elif (h ^ value).bit_count() <= 4:
                    pairs[key + ":near_candidate"] += 1
            history.append((name, split, raw, pixel, h))
    return dict(files=counts, unreadable=failures, cross_split_pairs=pairs,
                vn_manifest_videos=len(videos), vn_multi_split=sum(len(s) > 1 for s in videos.values()))


if __name__ == "__main__":
    print(json.dumps(audit(Path("../../datasets")), indent=2))
