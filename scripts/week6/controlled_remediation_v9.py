"""Plan D-Fire remediation and optionally build a separately authorized candidate."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import tempfile
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

from scripts.week6.audit_v8_dataset_integrity import IMAGE_SUFFIXES, SPLITS
from scripts.week6.build_human_review_package import publish_no_replace


def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            sha.update(chunk)
    return sha.hexdigest()


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def csv_file(path, fields, rows):
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def json_file(path, value):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False, sort_keys=True)
        stream.write("\n")


def confined_file(root, relative):
    parts = Path(relative).parts
    if not parts or Path(relative).is_absolute() or any(
        part in {".", ".."} or ":" in part for part in parts
    ) or "\\" in relative:
        raise ValueError("Unsafe relative path")
    path = root.joinpath(*parts)
    if not path.is_file() or path.is_symlink() or path.resolve() != path:
        raise ValueError(f"Missing or aliased input: {relative}")
    return path


def label_counts(data):
    counts = Counter()
    for line in data.splitlines():
        if not line.strip():
            continue
        category, *coordinates = line.decode("ascii").split()
        if (category not in {"0", "1"} or len(coordinates) != 4
                or not all(re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?", v)
                           for v in coordinates)):
            raise ValueError("Invalid D-Fire class or bounding-box shape")
        x, y, w, h = map(Fraction, coordinates)
        if (
            not (0 < w <= 1 and 0 < h <= 1)
            or x - w / 2 < 0 or x + w / 2 > 1
            or y - h / 2 < 0 or y + h / 2 > 1
        ):
            raise ValueError("D-Fire bounding box outside normalized image")
        counts[category] += 1
    return counts


def inventory_index(inventory):
    result = {}
    for row in inventory:
        image = Path(row["path"])
        split = row["split"]
        label = Path(split, "labels", *image.parts[2:]).with_suffix(".txt")
        if (split not in SPLITS or image.parts[:2] != (split, "images")
                or image.suffix.lower() not in IMAGE_SUFFIXES
                or label.as_posix() != row["annotation"]
                or row["path"] in result or row["resolved_path"] != row["path"]
                or not row["raw_sha256"] or not row["pixel_sha256"]):
            raise ValueError("Malformed inventory sample or path alias")
        result[row["path"]] = row
    return result


def exact_plan(inventory, mirror):
    indexed = inventory_index(inventory)
    same_pixel = defaultdict(list)
    for sample in indexed.values():
        same_pixel[sample["pixel_sha256"]].append(sample)
    retained, excluded, groups = [], [], []
    priority = {"test": 0, "train": 1, "val": 2}
    for pixel, members in sorted(same_pixel.items()):
        splits = {sample["split"] for sample in members}
        choices = [sample for sample in members if mirror.get(sample["path"]) == (
            sample["raw_sha256"], sample["annotation_sha256"]
        )]
        preferred = next(iter(splits)) if len(splits) == 1 else None
        evidence = "SINGLE_SPLIT"
        if len(splits) > 1:
            if "test" in splits:
                preferred, evidence = "test", "LOCKED_TEST_PRIORITY"
            elif len({sample["normalized_annotation_sha256"] for sample in members}) != 1:
                evidence = "LABEL_CONFLICT_HOLD"
            elif choices and len({sample["split"] for sample in choices}) == 1:
                preferred, evidence = choices[0]["split"], "AUTHOR_LINKED_MIRROR_BYTE_MATCH"
            else:
                preferred = min(splits, key=priority.__getitem__)
                evidence = "LOCAL_REFERENCE_RULE_UNVERIFIED_PROVENANCE"
        kept = []
        held = []
        for sample in sorted(members, key=lambda x: x["path"]):
            row = {**sample, "sample_id": hashlib.sha256(sample["path"].encode()).hexdigest(),
                   "reason": evidence, "approval": "CANDIDATE_NOT_APPROVED"}
            if sample["split"] == preferred:
                retained.append(row)
                kept.append(row["path"])
            else:
                excluded.append(row)
                held.append(row["path"])
        if len(splits) > 1:
            groups.append({"group_id": pixel, "raw_sha256": "|".join(sorted({x["raw_sha256"] for x in members})),
                           "members": "|".join(sorted(x["path"] for x in members)),
                           "label_sha256": "|".join(sorted({x["annotation_sha256"] for x in members})),
                           "retained": "|".join(kept), "excluded": "|".join(held), "reason": evidence,
                           "approval": "CANDIDATE_NOT_APPROVED"})
    assert_isolation(retained)
    return sorted(retained, key=lambda x: x["path"]), sorted(excluded, key=lambda x: x["path"]), groups


def assert_isolation(rows):
    seen = {}
    for row in rows:
        for field in ("raw_sha256", "pixel_sha256"):
            key = (field, row[field])
            if seen.setdefault(key, row["split"]) != row["split"]:
                raise ValueError(f"Cross-split {field} overlap")


def near_groups(edges, indexed):
    """Group repeated candidates by pixel identity, without treating chains as equivalence."""
    representatives = {}
    for path, row in sorted(indexed.items()):
        representatives.setdefault(row["pixel_sha256"], path)
    graph = defaultdict(set)
    pairs = set()
    for edge in edges:
        a, b = sorted(indexed[x]["pixel_sha256"] for x in (edge["path_a"], edge["path_b"]))
        if a != b and (a, b) not in pairs:
            pairs.add((a, b))
            graph[a].add(b)
            graph[b].add(a)
    groups, membership = [], {}
    for start in sorted(graph):
        if start in membership:
            continue
        component = {start}
        pending = [start]
        while pending:
            neighbors = graph[pending.pop()] - component
            component.update(neighbors)
            pending.extend(neighbors)
        ordered = sorted(component)
        group_id = hashlib.sha256("\n".join(ordered).encode()).hexdigest()
        membership.update(dict.fromkeys(ordered, group_id))
        groups.append({"group_id": group_id, "unique_pixel_members": len(ordered),
                       "unique_edges": sum(len(graph[node]) for node in ordered) // 2,
                       "representatives": "|".join(representatives[node] for node in ordered[:3]),
                       "status": "HUMAN_REVIEW_REQUIRED", "resolution": "UNRESOLVED"})
    return groups, membership


def replay_candidate(legacy_lines, all_rows, retained, unresolved, vn_count, seed):
    index = inventory_index(all_rows)
    retained_paths = {x["path"] for x in retained}
    heldout_raw = {x["raw_sha256"] for x in all_rows if x["split"] != "train"}
    heldout_pixels = {x["pixel_sha256"] for x in all_rows if x["split"] != "train"}
    legacy, seen, pool = [], set(), []
    for position, name in enumerate(legacy_lines, 1):
        path = name.replace("\\", "/")
        sample = index.get(path.removeprefix("datasets/dfire/")) if path.startswith("datasets/dfire/") else None
        if not sample:
            reason = "NON_DFIRE_BASE_INPUT" if path.startswith("datasets/vn_dataset/images/train/") else "UNRESOLVED_PATH"
        elif sample["raw_sha256"] in heldout_raw:
            reason = "HOLDOUT_EXACT_MATCH"
        elif sample["pixel_sha256"] in heldout_pixels:
            reason = "HOLDOUT_PIXEL_MATCH"
        elif sample["split"] != "train" or sample["path"] not in retained_paths:
            reason = "NOT_RETAINED_TRAIN"
        elif sample["pixel_sha256"] in unresolved:
            reason = "UNRESOLVED_SOURCE_GROUP"
        elif not sample["annotation_sha256"]:
            reason = "LABEL_UNVERIFIED"
        elif sample["pixel_sha256"] in seen:
            reason = "DUPLICATE_IN_REPLAY"
        else:
            reason = "TRAIN_ONLY_PROVISIONAL"
            seen.add(sample["pixel_sha256"])
            pool.append(sample)
        legacy.append({"position":position, "path":path,"disposition":reason})
    target = (vn_count + 3) // 4
    selected = sorted(pool, key=lambda r: hashlib.sha256(f"{seed}:{r['path']}".encode()).digest())[:target]
    return legacy, selected, target


def verify_inventory(root, rows):
    actual = {p.relative_to(root).as_posix() for split in SPLITS
              for p in (root / split / "images").rglob("*") if p.suffix.lower() in IMAGE_SUFFIXES}
    if actual != {r["path"] for r in rows}:
        raise ValueError("Dataset inventory membership changed")
    label_bytes = {}
    for r in rows:
        img = confined_file(root, r["path"])
        lbl = root / r["annotation"]
        if digest(img) != r["raw_sha256"]:
            raise ValueError(f"Image SHA mismatch: {r['path']}")
        if r["annotation_sha256"]:
            checked = confined_file(root, r["annotation"])
            data = checked.read_bytes()
            if hashlib.sha256(data).hexdigest() != r["annotation_sha256"]:
                raise ValueError(f"Label SHA mismatch: {r['path']}")
            label_bytes[r["path"]] = data
        elif lbl.exists() or lbl.is_symlink():
            raise ValueError(f"Unexpected label: {r['path']}")
    return label_bytes


def materialize(source, destination, plan_dir, approval=None):
    """Acknowledge a pinned plan explicitly. This does not confer scientific approval."""
    receipt_path = plan_dir / "DFIRE_CLEAN_V1_BUILD_RECEIPT.json"
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)
    if not approval or approval != digest(receipt_path):
        raise PermissionError("Explicit materialization approval for this plan receipt SHA is required")
    source, destination = source.resolve(strict=True), destination.resolve()
    if destination.is_relative_to(source) or source.is_relative_to(destination):
        raise ValueError("Candidate must be outside the original dataset")
    if not destination.parent.is_dir():
        raise ValueError("Candidate parent must already exist")
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    retained_name = "DFIRE_CANDIDATE_RETAINED_MANIFEST.csv"
    excluded_name = "DFIRE_CANDIDATE_EXCLUDED_MANIFEST.csv"
    group_name = "DFIRE_NEAR_DUPLICATE_GROUPS.csv"
    for name in (retained_name, excluded_name, group_name):
        if digest(plan_dir / name) != receipt["artifact_sha256"][name]:
            raise ValueError("Plan does not match approved receipt")
    retained, excluded = read_csv(plan_dir / retained_name), read_csv(plan_dir / excluded_name)
    if any(r["split"] == "test" for r in excluded):
        raise ValueError("Original Test cannot be excluded")
    inventory_index(retained + excluded)
    assert_isolation(retained)
    labels = verify_inventory(source, retained + excluded)
    size = sum(int(r["bytes"]) + len(labels.get(r["path"], b"")) for r in retained)
    if shutil.disk_usage(destination.parent).free < size + max(size // 20, 1_000_000):
        raise OSError("Insufficient candidate disk capacity")
    for row in retained:
        label_counts(labels[row["path"]])
    if digest(receipt_path) != approval:
        raise ValueError("Plan receipt changed")
    with tempfile.TemporaryDirectory(prefix=".dfire-v9-", dir=destination.parent) as temp:
        staging = Path(temp) / "dataset"
        staging.mkdir()
        expected = set()
        for row in retained:
            for relative, key in ((row["path"], "raw_sha256"), (row["annotation"], "annotation_sha256")):
                split, kind, *name = Path(relative).parts
                target = staging.joinpath(kind, split, *name)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(confined_file(source, relative), target)
                if digest(target) != row[key]:
                    raise ValueError("Candidate copy changed during the build")
                expected.add(target.relative_to(staging).as_posix())
        actual = {p.relative_to(staging).as_posix() for p in staging.rglob("*") if p.is_file()}
        if expected != actual:
            raise ValueError("Candidate contains unauthorized files")
        verify_inventory(source, retained + excluded)
        for filename, published in ((retained_name, "split_manifest.csv"), (excluded_name, "excluded_samples.csv"),
                                    (group_name, "source_groups.csv")):
            shutil.copyfile(plan_dir / filename, staging / published)
            if digest(staging / published) != receipt["artifact_sha256"][filename]:
                raise ValueError("Plan artifacts changed during the build")
        (staging / "data.yaml").write_text(
            "train: images/train\nval: images/val\ntest: images/test\nnames:\n  0: smoke\n  1: fire\n",
            encoding="utf-8", newline="\n",
        )
        fingerprint = digest(staging / "split_manifest.csv")
        json_file(staging / "dataset_fingerprint.json", {"split_manifest_sha256": fingerprint})
        json_file(staging / "BUILD_RECEIPT.json", {"status":"CANDIDATE_NOT_APPROVED", "plan_sha256":approval,
                  "fingerprint":fingerprint, "copied_files":len(expected), "source_group_isolation":"NOT_VERIFIED"})
        publish_no_replace(staging, destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--destination", type=Path, required=True)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--materialize-approved-receipt-sha256")
    args = parser.parse_args()
    if not args.materialize_approved_receipt_sha256:
        print(json.dumps({"status":"DRY_RUN", "receipt_sha256":digest(args.plan / "DFIRE_CLEAN_V1_BUILD_RECEIPT.json"),
                          "destination":str(args.destination), "files_written":0}))
        return
    materialize(args.source, args.destination, args.plan, args.materialize_approved_receipt_sha256)


if __name__ == "__main__":
    main()
