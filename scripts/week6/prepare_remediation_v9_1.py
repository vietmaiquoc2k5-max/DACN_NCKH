"""Build a conservative D-Fire remediation proposal from pinned V9 evidence."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from decimal import Decimal
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

from scripts.week6.controlled_remediation_v9 import assert_isolation, csv_file, digest, json_file, label_counts, read_csv


def archive_split_index(archive):
    """Index the linked ZIP in place. Never extract its contents into a dataset."""
    with ZipFile(archive) as zipped:
        result = {}
        for entry in zipped.infolist():
            p = PurePosixPath(entry.filename)
            if (entry.is_dir() or len(p.parts) < 3 or p.parts[-3] not in {"train", "val", "test"}
                    or p.parts[-2] not in {"images", "labels"}):
                continue
            if p.is_absolute() or ".." in p.parts or entry.file_size > 64 * 1024**2:
                raise ValueError("Unexpected archive member")
            key = "/".join(p.parts[-3:])
            if key in result:
                raise ValueError("Duplicate split archive path")
            result[key] = hashlib.sha256(zipped.read(entry)).hexdigest()
    if not result:
        raise ValueError("No train/val/test members found")
    return result


def box_plan(raw, width, height, split):
    max_margin = Fraction()
    proposed = []
    for line in raw.decode("ascii").splitlines():
        if not line.strip():
            continue
        category, *numbers = line.split()
        if category not in {"0", "1"} or len(numbers) != 4:
            raise ValueError("Unexpected label shape")
        x,y,w,h = map(Fraction,numbers)
        low_x, low_y, high_x, high_y = x-w/2,y-h/2,x+w/2,y+h/2
        margin = max(-low_x*width, -low_y*height, (high_x-1)*width, (high_y-1)*height, 0)
        max_margin = max(max_margin, margin)
        if margin == 0:
            proposed.append(line)
            continue
        lx, ly, hx, hy = max(low_x,0), max(low_y,0), min(high_x,1), min(high_y,1)
        if lx >= hx or ly >= hy:
            return "MANUAL_GEOMETRY", max_margin, None
        scale = 10**8
        left, bottom, right, top = (math.ceil(lx*scale), math.ceil(ly*scale),
                                   math.floor(hx*scale), math.floor(hy*scale))
        if left >= right or bottom >= top:
            return "MANUAL_PRECISION", max_margin, None
        numbers = (Decimal(left+right)/(2*scale), Decimal(bottom+top)/(2*scale),
                   Decimal(right-left)/scale, Decimal(top-bottom)/scale)
        proposed.append(category + " " + " ".join(f"{number:.9f}" for number in numbers))
    if split == "test":
        return "LOCKED_TEST_REQUIRES_POLICY", max_margin, None
    if max_margin > 1:
        return "MANUAL_GEOMETRY", max_margin, None
    candidate = ("\n".join(proposed)+"\n").encode("ascii")
    try:
        label_counts(candidate)
    except ValueError:
        return "MANUAL_PRECISION", max_margin, None
    return "ROUNDING_PROPOSAL_REVIEW_REQUIRED", max_margin, candidate


def quarantine_groups(rows, groups):
    by_group = defaultdict(list)
    for row in rows:
        if group := groups.get(row["pixel_sha256"]):
            by_group[group].append(row)
    held, review = set(), []
    for group, members in sorted(by_group.items()):
        counts = Counter(row["split"] for row in members)
        if len(counts) < 2:
            continue
        keep = "test" if "test" in counts else min(counts, key=lambda s: (-counts[s], s != "val", s))
        excluded = [row for row in members if row["split"] != keep]
        held.update(row["path"] for row in excluded)
        review.append({"group_id":group,"retained_split":keep,
                       "train":counts["train"],"val":counts["val"],"test":counts["test"],
                       "quarantined":len(excluded),
                       "retained_example":min(row["path"] for row in members if row["split"]==keep),
                       "held_example":min(row["path"] for row in excluded),
                       "status":"QUARANTINE_PROPOSAL_NO_EQUIVALENCE_INFERRED"})
    return held, review


def prepare(source, plan, archive, archive_sha, output):
    if digest(archive) != archive_sha:
        raise ValueError("Supplier archive pin mismatch")
    index = archive_split_index(archive)
    if digest(archive) != archive_sha:
        raise ValueError("Supplier archive changed during inspection")
    receipt = json.loads((plan/"DFIRE_CLEAN_V1_BUILD_RECEIPT.json").read_text(encoding="utf-8"))
    for name, pin in receipt["artifact_sha256"].items():
        if digest(plan/name) != pin:
            raise ValueError("Prior plan pin mismatch")
    retained = read_csv(plan/"DFIRE_CANDIDATE_RETAINED_MANIFEST.csv")
    excluded = read_csv(plan/"DFIRE_CANDIDATE_EXCLUDED_MANIFEST.csv")
    v9 = {r["path"]: r for r in retained}
    base = {r["path"]:r for r in retained+excluded}
    source=source.resolve(strict=True)
    if output.resolve().is_relative_to(source):
        raise ValueError("Proposal must be outside original D-Fire")
    exact = []
    for group in read_csv(plan/"DFIRE_EXACT_REMEDIATION_PLAN.csv"):
        members = [base[p] for p in group["members"].split("|")]
        matches = [r for r in members if index.get(r["path"]) == r["raw_sha256"]
                   and index.get(r["annotation"]) == r["annotation_sha256"]]
        split = {r["split"] for r in matches}
        match = next(iter(split)) if len(split)==1 else ""
        if match and not any(r["split"] == "test" for r in members):
            for r in members:
                if r["split"] == match:
                    v9[r["path"]]=r
                else:
                    v9.pop(r["path"], None)
        exact.append({"group_id":group["group_id"],"archive_splits":"|".join(sorted(split)),
                      "proposed_archive_split":match,"verified_members":len(matches),
                      "status":"ARCHIVE_MATCH" if match else "SOURCE_SPLIT_UNRESOLVED"})
    groups = {r["pixel_sha256"]:r["group_id"] for r in read_csv(plan/"DFIRE_UNRESOLVED_SOURCE_GROUPS.csv")}
    quarantine, queue = quarantine_groups(v9.values(), groups)
    final = [r for path,r in sorted(v9.items()) if path not in quarantine]
    assert_isolation(final)
    assert {r["path"] for r in final if r["split"]=="test"} == {r["path"] for r in base.values() if r["split"]=="test"}
    final_paths = {r["path"] for r in final}
    geometry = []
    patches = {}
    prior_holds = read_csv(plan/"DFIRE_LABEL_VALIDATION_HOLDS.csv")
    v9_holds = {item["path"] for item in prior_holds if item["phase"] == "candidate"}
    geometry_scope = v9_holds | final_paths
    for item in prior_holds:
        if item["phase"] != "original" or item["path"] not in geometry_scope:
            continue
        row = base[item["path"]]
        path = (source/row["annotation"]).resolve(strict=True)
        if not path.is_relative_to(source) or digest(path) != row["annotation_sha256"]:
            raise ValueError("Original label identity mismatch")
        state, margin, candidate = box_plan(path.read_bytes(), int(row["width"]), int(row["height"]), row["split"])
        if candidate:
            patches[row["path"]]=candidate.decode("ascii")
        geometry.append({"path":row["path"],"split":row["split"],"max_overrun_px":float(margin),
                         "state":state,"in_v9_427":row["path"] in v9_holds,
                         "retained_in_quarantine_plan":row["path"] in final_paths})
    output.mkdir(exist_ok=False)
    csv_file(output/"EXACT_SPLIT_RECONCILIATION.csv",list(exact[0]),exact)
    csv_file(output/"NEAR_QUARANTINE_QUEUE.csv",
             ["group_id","retained_split","train","val","test","quarantined","retained_example","held_example","status"],queue)
    csv_file(output/"GEOMETRY_PROPOSALS.csv",list(geometry[0]),geometry)
    json_file(output/"LOCAL_LABEL_PROPOSALS.json",patches)
    csv_file(output/"FINAL_CANDIDATE_MANIFEST.csv",
             ["path","split","raw_sha256","pixel_sha256","annotation_sha256"],
             ({k:r[k] for k in ("path","split","raw_sha256","pixel_sha256","annotation_sha256")} for r in final))
    build_paths = {"DFIRE_CANDIDATE_RETAINED_MANIFEST.csv": final,
                   "DFIRE_CANDIDATE_EXCLUDED_MANIFEST.csv": [r for p,r in sorted(base.items()) if p not in final_paths]}
    for name, samples in build_paths.items():
        csv_file(output/name,list(retained[0]),samples)
    group_export = output/"DFIRE_NEAR_DUPLICATE_GROUPS.csv"
    csv_file(group_export,["group_id","retained_split","quarantined"],
             ({k:r[k] for k in ("group_id","retained_split","quarantined")} for r in queue))
    json_file(output/"DFIRE_CLEAN_V1_BUILD_RECEIPT.json",{
        "status":"DRY_RUN_CANDIDATE_NOT_APPROVED",
        "geometry_holds":sum(r["retained_in_quarantine_plan"] for r in geometry),
        "artifact_sha256":{name:digest(output/name) for name in (*build_paths,group_export.name)}})
    json_file(output/"REMEDIATION_RECEIPT.json",{
        "status":"APPROVAL_REQUIRED_NOT_MATERIALIZED","archive_sha256":archive_sha,
        "reference_split_images":dict(Counter(p.split("/")[0] for p in index if "/images/" in p)),
        "archive_split_assignments":dict(Counter(r["proposed_archive_split"] or "UNRESOLVED" for r in exact)),
        "preserved_test_images":sum(r["split"]=="test" for r in final),
        "candidate_split_counts":dict(Counter(r["split"] for r in final)),
        "near_components_quarantined":len(queue),"rows_quarantined":len(quarantine),
        "geometry_cases_v9_427":dict(Counter(r["state"] for r in geometry if r["in_v9_427"])),
        "remaining_candidate_geometry":dict(Counter(r["state"] for r in geometry if r["retained_in_quarantine_plan"])),
        "scientific_approval":False})


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ("source","plan","archive","output"):
        parser.add_argument(f"--{arg}",type=Path,required=True)
    parser.add_argument("--archive-sha",required=True)
    prepare(**vars(parser.parse_args()))
