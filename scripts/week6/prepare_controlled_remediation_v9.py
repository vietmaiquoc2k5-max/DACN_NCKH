"""Generate reproducible dry-run plans from V8 evidence and the historical replay list."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from scripts.week6.controlled_remediation_v9 import (
    SPLITS, csv_file, digest, exact_plan, inventory_index, json_file, label_counts,
    near_groups, read_csv, replay_candidate, verify_inventory,
)


def prepare(source, v8_inventory, v8_manifest, mirror_csv, replay, vn_train_count, seed, output):
    pins = json.loads(v8_manifest.read_text(encoding="utf-8"))
    inventory_name = "DFIRE_PHYSICAL_INVENTORY.csv"
    edges_name = "DFIRE_NEAR_DUPLICATE_CANDIDATES.csv"
    for name in (inventory_name, edges_name):
        if digest(v8_inventory / name) != pins["local_inventory"][name]["sha256"]:
            raise ValueError(f"V8 evidence hash mismatch: {name}")
    mirror_pin = digest(mirror_csv)
    replay_pin = digest(replay)
    inventory = read_csv(v8_inventory / inventory_name)
    indexed = inventory_index(inventory)
    mirror = {r["path"]: (r["sha256"], r["label_sha256"]) for r in read_csv(mirror_csv)}
    if digest(mirror_csv) != mirror_pin:
        raise ValueError("Mirror inventory changed")
    source = source.resolve(strict=True)
    output = output.resolve()
    if output.is_relative_to(source):
        raise ValueError("Plan output must be outside the original dataset")
    labels = verify_inventory(source, inventory)
    retained, excluded, exact = exact_plan(inventory, mirror)
    groups, membership = near_groups(read_csv(v8_inventory / edges_name), indexed)
    lines = replay.read_text(encoding="utf-8").splitlines()
    if digest(replay) != replay_pin:
        raise ValueError("Replay list changed")
    replay_rows, selected, target = replay_candidate(lines, inventory, retained, membership, vn_train_count, seed)
    distributions, issues = [], []
    for phase, rows in (("original",inventory), ("candidate",retained)):
        split_counts = {s:Counter() for s in SPLITS}
        for row in rows:
            counts = split_counts[row["split"]]
            counts["images"] += 1
            try:
                sample_counts = label_counts(labels[row["path"]])
            except (KeyError, ValueError, ZeroDivisionError) as error:
                counts["invalid_or_missing_labels"] += 1
                issues.append({"phase":phase,"path":row["path"],"reason":type(error).__name__})
                continue
            counts["background"] += not sample_counts
            counts["smoke"] += sample_counts["0"]
            counts["fire"] += sample_counts["1"]
        for split, counts in split_counts.items():
            distributions.append({"phase":phase,"split":split,**{k:counts[k] for k in (
                  "images","smoke","fire","background","invalid_or_missing_labels")}})
    valid_labels = {r["path"] for r in retained} - {r["path"] for r in issues if r["phase"]=="candidate"}
    if any(r["path"] not in valid_labels for r in selected):
        replay_rows, selected, target = replay_candidate(
            lines, inventory, [r for r in retained if r["path"] in valid_labels], membership, vn_train_count, seed
        )
    output.mkdir(parents=False, exist_ok=False)
    fields = (*inventory[0].keys(), "sample_id", "reason", "approval")
    csv_file(output / "DFIRE_CANDIDATE_RETAINED_MANIFEST.csv", fields, retained)
    csv_file(output / "DFIRE_CANDIDATE_EXCLUDED_MANIFEST.csv", fields, excluded)
    csv_file(output / "DFIRE_EXACT_REMEDIATION_PLAN.csv",
             ("group_id","raw_sha256","members","label_sha256","retained","excluded","reason","approval"), exact)
    csv_file(output / "DFIRE_NEAR_DUPLICATE_GROUPS.csv",
             ("group_id","unique_pixel_members","unique_edges","representatives","status","resolution"), groups)
    csv_file(output / "DFIRE_UNRESOLVED_SOURCE_GROUPS.csv",
             ("pixel_sha256","group_id","status"),
             ({"pixel_sha256":pixel,"group_id":group,"status":"HUMAN_REVIEW_REQUIRED"}
              for pixel,group in sorted(membership.items())))
    csv_file(output / "DFIRE_CLASS_DISTRIBUTION_COMPARISON.csv", distributions[0].keys(), distributions)
    csv_file(output / "DFIRE_LABEL_VALIDATION_HOLDS.csv", ("phase","path","reason"), issues)
    csv_file(output / "REPLAY_CONTAMINATION_RECONCILIATION.csv", ("position","path","disposition"), replay_rows)
    csv_file(output / "CLEAN_REPLAY_MANIFEST.candidate.csv",
             ("path","raw_sha256","pixel_sha256","label_sha256","approval"),
             ({"path":f"datasets/dfire/{r['path']}","raw_sha256":r["raw_sha256"],"pixel_sha256":r["pixel_sha256"],
               "label_sha256":r["annotation_sha256"],"approval":"CANDIDATE_NOT_APPROVED"} for r in selected))
    result = {
        "status":"DRY_RUN_CANDIDATE_NOT_APPROVED", "materialized":False,
        "original_counts":dict(Counter(r["split"] for r in inventory)),
        "candidate_counts":dict(Counter(r["split"] for r in retained)),
        "test_membership_and_hashes_preserved":{r["path"]:r["raw_sha256"] for r in retained if r["split"]=="test"}
            == {r["path"]:r["raw_sha256"] for r in inventory if r["split"]=="test"},
        "original_inventory_rehashed":len(labels),"exact_cross_split_groups":len(exact),
        "partition_decisions":dict(Counter(r["reason"] for r in exact)),
        "near_unique_edges":sum(r["unique_edges"] for r in groups),"near_components":len(groups),
        "largest_near_component":max((r["unique_pixel_members"] for r in groups),default=0),
        "near_source_isolation":"NOT_VERIFIED","supplier_lineage":"AUTHOR_LINKED_MIRROR_NOT_AUTHENTICATED_ARCHIVE",
        "label_holds":dict(Counter(r["phase"] for r in issues)),
        "legacy_replay_dispositions":dict(Counter(r["disposition"] for r in replay_rows)),
        "combined_epoch_ratio_target":"ceil(VN_train / 4) D-Fire images",
        "replay_seed":seed,"vn_train_count_unapproved":vn_train_count,"replay_target":target,
        "replay_selected_preview":len(selected),"official_train_approval":"NOT_VERIFIED",
        "legacy_replay_sha256":replay_pin,"mirror_inventory_sha256":mirror_pin,
        "v8_inventory_sha256":pins["local_inventory"][inventory_name]["sha256"],
        "artifact_sha256":{p.name:digest(p) for p in sorted(output.iterdir())},
    }
    json_file(output / "DFIRE_CLEAN_V1_BUILD_RECEIPT.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("source", "v8-inventory", "v8-manifest", "mirror-csv", "replay", "output"):
        parser.add_argument(f"--{flag}", type=Path, required=True)
    parser.add_argument("--vn-train-count", type=int, required=True)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if args.vn_train_count <= 0:
        parser.error("A positive VN Train presentation count is required")
    print(json.dumps(prepare(**vars(args)), ensure_ascii=False))


if __name__ == "__main__":
    main()
