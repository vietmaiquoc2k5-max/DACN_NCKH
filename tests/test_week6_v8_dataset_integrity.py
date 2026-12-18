import csv
import hashlib

import cv2
import numpy as np

from scripts.week6.audit_v8_dataset_integrity import audit, inspect_image, perceptual_candidates


def test_dupes_and_conflicts_count_files_without_mutation(tmp_path):
    root = tmp_path / "dataset"
    for split in ("train", "val", "test"):
        for subdir in ("images", "labels"):
            (root / split / subdir).mkdir(parents=True)
    pixels = np.arange(900, dtype=np.uint8).reshape((30, 30))
    _, raw = cv2.imencode(".png", pixels)
    _, other = cv2.imencode(".png", np.flipud(pixels).copy())
    for split, name, body in (("train", "a", raw), ("train", "b", raw), ("val", "c", raw), ("test", "d", other)):
        (root / split / "images" / (name + ".png")).write_bytes(body.tobytes())
        (root / split / "labels" / (name + ".txt")).write_text("1 0.5 0.5 0.2 0.2" if split == "val" else "")
    inventory = lambda: {p.relative_to(root): hashlib.sha256(p.read_bytes()).hexdigest()
                         for p in root.rglob("*") if p.is_file()}
    before = inventory()
    receipt = audit(root, tmp_path / "out")
    assert receipt["raw_overlap"][0] == {
        "split_a": "train", "split_b": "val", "hash_groups": 1, "files_a": 2, "files_b": 1, "file_pairs": 2,
    }
    assert receipt["within_split_duplicate_groups"]["train"] == 1
    assert receipt["cross_split_label_conflicts"] == 1
    assert inventory() == before


def test_encoding_changes_bytes_without_changing_pixels(tmp_path):
    root = tmp_path
    image = np.arange(900, dtype=np.uint8).reshape((30, 30))
    rows = []
    for split, compression in (("train", 0), ("val", 9)):
        path = root / split / "images" / "a.png"
        path.parent.mkdir(parents=True)
        assert cv2.imwrite(str(path), image, [cv2.IMWRITE_PNG_COMPRESSION, compression])
        rows.append(inspect_image(root, split, path))
    a, b = rows
    assert a["raw_sha256"] != b["raw_sha256"]
    assert a["pixel_sha256"] == b["pixel_sha256"]
    candidate, = perceptual_candidates(rows)
    assert candidate["distance"] == 0
    assert candidate["classification"] == "PERCEPTUAL_CANDIDATE_ONLY"
