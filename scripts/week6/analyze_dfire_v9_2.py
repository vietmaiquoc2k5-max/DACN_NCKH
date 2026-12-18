"""Compare candidate D-Fire coverage and flag transitive-only restoration leads."""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from scripts.week6.controlled_remediation_v9 import confined_file, csv_file, digest, json_file, read_csv

V9 = Path("reports/audits/week6/controlled_remediation_v9_20261218T085833Z")
V91 = Path("reports/audits/week6/direct_remediation_v9_1_20261218T125000Z")
V8 = Path("reports/audits/week6/scientific_provenance_recovery_v8_20261218T084138Z")


def bucket_area(w, h):
    area = w*h
    return "lt_1pct" if area < .01 else "1_to_10pct" if area < .1 else "ge_10pct"


def sample_stats(root, row):
    path = confined_file(root, row["annotation"])
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != row["annotation_sha256"]:
        raise ValueError(f"Label changed: {row['path']}")
    measurements = []
    for line in raw.decode("ascii").splitlines():
        if line.strip():
            cls, x, y, w, h = line.split()
            x, y, w, h = map(float, (x,y,w,h))
            if cls not in {"0","1"} or not 0 < w <= 1 or not 0 < h <= 1:
                raise ValueError(f"Invalid class or size: {row['path']}")
            measurements.append((cls, bucket_area(w,h), min(x-w/2,y-h/2)<-1e-12 or max(x+w/2,y+h/2)>1+1e-12))
    observed={r[0] for r in measurements}
    classes={"0":"smoke_only","1":"fire_only"}
    category = "fire_and_smoke" if len(observed)==2 else classes[next(iter(observed))] if observed else "background"
    basename=Path(row["path"]).name
    source=next((label for prefix,label in (("aof","aof_prefix"),("web","web_prefix"),
                ("publicdataset","publicdataset_prefix")) if basename.casefold().startswith(prefix)), "unknown_prefix")
    metrics=Counter({("coverage","images"):1,("class_combination",category):1,("source_filename",source):1,
                     ("scene","metadata_unavailable"):1,("day_night","metadata_unavailable"):1,
                     ("objects_per_image",str(len(measurements))):1,
                     ("geometry","boundary_overrun" if any(m[2] for m in measurements) else "no_boundary_overrun"):1})
    for cls, area, _ in measurements:
        metrics[("object_class","smoke" if cls=="0" else "fire")]+=1
        metrics[("normalized_box_area",area)]+=1
    return metrics


def transitive_leads(inventory, retained, groups, quarantine, edges):
    originally={r["path"]:r for r in inventory}
    membership={r["pixel_sha256"]:r["group_id"] for r in groups}
    held_groups={r["group_id"]:r for r in quarantine}
    retained_by_pixel=defaultdict(set)
    for path in retained:
        row=originally[path]
        retained_by_pixel[row["pixel_sha256"]].add(row["split"])
    direct=defaultdict(set)
    for edge in edges:
        a,b=(originally[edge[k]]["pixel_sha256"] for k in ("path_a","path_b"))
        if a!=b:
            direct[a].add(b)
            direct[b].add(a)
    safe_group_splits=defaultdict(set)
    for row in inventory:
        if group:=membership.get(row["pixel_sha256"]):
            safe_group_splits[group].add(row["split"])
    evidence=[]
    for row in inventory:
        path=row["path"]
        pixel=row["pixel_sha256"]
        group=membership.get(pixel)
        match=held_groups.get(group)
        if not match or path in retained or row["split"]==match["retained_split"]:
            continue
        if "test" in safe_group_splits[group] or row["split"] not in {"train","val"}:
            continue
        opposite={"train","val"}-{row["split"]}
        if (retained_by_pixel[pixel]&opposite
                or any(retained_by_pixel[n]&opposite for n in direct[pixel])):
            continue
        evidence.append({"path":path,"split":row["split"],"group_id":group,
                         "pixel_sha256":pixel,"status":"TRANSITIVE_ONLY_REVALIDATE_SOURCE_AND_ARCHIVE"})
    return sorted(evidence,key=lambda r:(r["group_id"],r["path"]))


def execute(repo, inventory, edges, output):
    repo=repo.resolve(strict=True)
    root=repo/"datasets/dfire"
    output=output.resolve()
    if output.is_relative_to(root):
        raise ValueError("Output cannot write inside D-Fire")
    old=json.loads((repo/V9/"RUN_MANIFEST.json").read_text(encoding="utf-8"))
    physical=json.loads((repo/V8/"RUN_MANIFEST.json").read_text(encoding="utf-8"))["local_inventory"]
    for p in (inventory,edges):
        if digest(p)!=physical[p.name]["sha256"]:
            raise ValueError(f"Snapshot hash mismatch: {p.name}")
    newer=json.loads((repo/V91/"RUN_MANIFEST.json").read_text(encoding="utf-8"))
    for folder, manifest, name in ((V9,old,"DFIRE_UNRESOLVED_SOURCE_GROUPS.csv"),
         (V91,newer,"STRICT_CANDIDATE_MANIFEST.csv"),(V91,newer,"NEAR_QUARANTINE_QUEUE.csv")):
        if digest(repo/folder/name)!=manifest["artifact_sha256"][name]:
            raise ValueError(f"Publication hash mismatch: {name}")
    source=read_csv(inventory)
    retained={r["path"] for r in read_csv(repo/V91/"STRICT_CANDIDATE_MANIFEST.csv")}
    counts=defaultdict(Counter)
    with ThreadPoolExecutor(max_workers=8) as pool:
        for row, stats in zip(source,pool.map(lambda r:sample_stats(root,r),source)):
            counts[("old",row["split"])].update(stats)
            if row["path"] in retained:
                counts[("strict_candidate",row["split"])].update(stats)
    out_rows=[]
    for (phase,split),metrics in sorted(counts.items()):
        for (dimension,bucket),count in sorted(metrics.items()):
            out_rows.append(dict(phase=phase,split=split,dimension=dimension,bucket=bucket,count=count))
    leads=transitive_leads(source,retained,read_csv(repo/V9/"DFIRE_UNRESOLVED_SOURCE_GROUPS.csv"),
                           read_csv(repo/V91/"NEAR_QUARANTINE_QUEUE.csv"),read_csv(edges))
    output.mkdir(exist_ok=False)
    csv_file(output/"DFIRE_COVERAGE_COMPARISON.csv",list(out_rows[0]),out_rows)
    csv_file(output/"NEAR_RESTORATION_LEADS.csv",["path","split","group_id","pixel_sha256","status"],leads)
    json_file(output/"REPRESENTATIVENESS_RECEIPT.json",{
       "original_counts":{s:counts[("old",s)][("coverage","images")] for s in ("train","val","test")},
       "candidate_counts":{s:counts[("strict_candidate",s)][("coverage","images")] for s in ("train","val","test")},
       "provisional_transitive_leads":len(leads),"provisional_transitive_groups":len({r["group_id"] for r in leads}),
       "source_prefixes_are_hints":True,"scene_and_day_night_metadata":"NOT_AVAILABLE",
       "test_usage":"aggregate comparison and duplicate-group exclusion only",
       "restoration":"No automatic promotion; require source cluster evidence and archive holdout checks."})


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ("repo","inventory","edges","output"):
        parser.add_argument(f"--{arg}",type=Path,required=True)
    execute(**vars(parser.parse_args()))
