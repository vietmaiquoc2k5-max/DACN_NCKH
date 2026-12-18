"""Measure replay presentations with the real Ultralytics loader in a scratch dataset."""
from __future__ import annotations

import argparse
import shutil
from collections import Counter
from pathlib import Path

from scripts.week6.controlled_remediation_v9 import confined_file, digest, json_file, read_csv


def verify_loader(repo, legacy, replay, output, retained=None):
    from ultralytics.cfg import get_cfg
    from ultralytics.data.build import build_dataloader, build_yolo_dataset

    repo = repo.resolve(strict=True)
    output = output.resolve()
    if any(output.is_relative_to(repo/folder) for folder in ("datasets","data","runs")):
        raise ValueError("Loader scratch directory must be outside official data and runs")
    rows = []
    for name in legacy.read_text(encoding="utf-8").splitlines():
        name = name.replace("\\", "/")
        if name.startswith("datasets/vn_dataset/images/train/"):
            rows.append(("VN", name, None, None))
    original_vn = len(rows)
    members = {}
    conflicts = set()
    duplicate_vn = []
    for _, name, _, _ in rows:
        image = digest(confined_file(repo, name))
        label = digest(confined_file(repo, name.replace("/images/","/labels/",1).rsplit(".",1)[0]+".txt"))
        if image in members:
            duplicate_vn.append(name)
            if members[image][1] != label:
                conflicts.add(image)
        else:
            members[image] = (name, label)
    conflict_paths = [members[h][0] for h in sorted(conflicts)]
    rows = [("VN",name,h,label) for h,(name,label) in members.items() if h not in conflicts]
    vn_target = len(rows)
    train_paths = None if retained is None else {r["path"] for r in read_csv(retained) if r["split"] == "train"}
    for row in read_csv(replay):
        if not row["path"].startswith("datasets/dfire/train/images/"):
            raise ValueError("Replay row outside D-Fire Train")
        if train_paths is None or row["path"].removeprefix("datasets/dfire/") in train_paths:
            rows.append(("DFIRE", row["path"], row["raw_sha256"], row["label_sha256"]))
    expected = Counter()
    hashes = set()
    output.mkdir(exist_ok=False)
    selected = []
    for ordinal, (source, name, image_pin, label_pin) in enumerate(rows):
        image = confined_file(repo,name)
        label = confined_file(repo,name.replace("/images/","/labels/",1).rsplit(".",1)[0]+".txt")
        actual = digest(image)
        if source == "DFIRE" and len(selected) >= (vn_target+3)//4:
            break
        if source == "DFIRE" and actual in members:
            continue
        if actual in hashes or (image_pin and actual != image_pin) or (label_pin and digest(label) != label_pin):
            raise ValueError("Duplicate mixed-epoch bytes or changed replay input")
        hashes.add(actual)
        stem = f"{source}_{ordinal:05d}"
        for variant, p in (("images",image),("labels",label)):
            target = output/variant/(stem+p.suffix.lower())
            target.parent.mkdir(exist_ok=True)
            shutil.copyfile(p, target)
            if digest(target)!=digest(p):
                raise ValueError("Scratch input identity mismatch")
        expected[stem] = 1
        if source == "DFIRE":
            selected.append({"path":name, "raw_sha256":actual, "label_sha256":label_pin})
    cfg=get_cfg(overrides={"imgsz":64,"cache":False,"mosaic":0.0,"mixup":0.0,"cutmix":0.0,
                           "copy_paste":0.0,"fraction":1.0})
    dataset=build_yolo_dataset(cfg,str(output/"images"),16,{"names":{0:"smoke",1:"fire"}},mode="train")
    loader=build_dataloader(dataset,16,workers=0,shuffle=False)
    observed = Counter(Path(p).stem for batch in loader for p in batch["im_file"])
    vn = sum(n for k,n in observed.items() if k.startswith("VN_"))
    dfire = sum(n for k,n in observed.items() if k.startswith("DFIRE_"))
    ok = observed == expected and dfire == (vn+3)//4
    json_file(output/"REPLAY_LOADER_RECEIPT.json",{"expected":len(expected),"observed":sum(observed.values()),
              "vn":vn,"dfire":dfire,"ratio":dfire/(vn+dfire) if vn+dfire else None,
              "vn_input_rows":original_vn,"duplicate_vn_paths_held":duplicate_vn,"vn_conflicting_label_sources_held":conflict_paths,
              "status":"MATCH" if ok else "MISMATCH","image_side":64,"training_executed":False})
    json_file(output/"REPLAY_SELECTION.candidate.json",{"status":"CANDIDATE_NOT_APPROVED","selected":selected})
    if not ok:
        raise ValueError("Actual data-loader presentations differ from pinned mixed epoch")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ("repo","legacy","replay","output"):
        parser.add_argument(f"--{arg}",type=Path,required=True)
    parser.add_argument("--retained",type=Path)
    verify_loader(**vars(parser.parse_args()))
