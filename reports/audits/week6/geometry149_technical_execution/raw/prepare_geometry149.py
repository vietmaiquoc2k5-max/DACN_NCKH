"""Collect proposals and preserve the reviewer store without opening Studio."""
from contextlib import closing
import csv
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
from types import SimpleNamespace

import cv2
import numpy as np

from ground_truth_studio.config import Settings
from ground_truth_studio.dfire_geometry import clip_proposals, mark_outside_edges
from ground_truth_studio.dfire_review import DFireReview, ROUNDING, GEOMETRY, parse_boxes
from ground_truth_studio.dfire_rounding import bbox_statistics, serialize_review_boxes
from scripts.week6.controlled_remediation_v9 import label_counts


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def pin_store(path):
    if any(Path(str(path) + ext).exists() for ext in ("-wal", "-shm", "-journal")):
        raise RuntimeError("Reviewer store has an active sidecar. No snapshot made.")
    return sha(path)


def decisions(path):
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro&immutable=1", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        return db.execute("SELECT case_id,reviewer,revision,decision,payload,created_at FROM decisions ORDER BY case_id,reviewer,revision").fetchall()


def preserve(service, scratch, previous):
    path = service.storage
    before = pin_store(path)
    original = decisions(path)
    backup = scratch / f"reviewer_store_backup_{before[:12]}.sqlite3"
    if not backup.exists():
        with closing(sqlite3.connect(path.as_uri()+"?mode=ro&immutable=1", uri=True)) as source:
            with closing(sqlite3.connect(backup)) as target:
                source.backup(target)
    assert decisions(backup) == original and pin_store(path) == before
    archived_path = previous / "raw/BBOX_PRESERVATION_DELTA.json"
    archived = json.loads(archived_path.read_text(encoding="utf-8"))
    prior_exact = before == archived["final_snapshot_sha256"] and len(original) == archived["current"]
    prior_backup = Path(Path(tempfile.gettempdir(),"firewatch-v925-pointer.txt").read_text().strip()) / path.name
    assert sha(prior_backup) == "f7de9449a62db13a01354d79b5edc882035d5083ad29fafc56218ce6ad877f6f"
    legacy = decisions(prior_backup)
    assert len(legacy) == 141 and set(legacy) <= set(original)
    batch = [r for r in legacy if json.loads(r[4]).get("rounding_batch", {}).get("size") == 53]
    assert len(batch) == 53 and all(r[3] == "CONFIRM" for r in batch)
    reviewer, = {r[1] for r in batch}
    latest = {r[0]:r for r in original if r[1] == reviewer and service.cases[r[0]]["bucket"] == ROUNDING}
    assert len(latest) == 95 and all(r[3] == "CONFIRM" for r in latest.values())
    checks = []
    for case,r in latest.items():
        row, pixels, _ = service._read_source(case)
        payload = json.loads(r[4])
        assert (row["raw_sha256"], row["annotation_sha256"]) == (payload["source_image_sha256"], payload["source_label_sha256"])
        mode = "STRICT_SERIALIZER"
        encoded = None
        try:
            encoded = serialize_review_boxes(payload["boxes"])
        except ValueError:
            batch_receipt = payload.get("rounding_batch", {})
            original_bytes = batch_receipt.get("proposal_label", "").encode("ascii")
            if original_bytes and hashlib.sha256(original_bytes).hexdigest() == batch_receipt.get("proposal_sha256"):
                label_counts(original_bytes)
                if parse_boxes(original_bytes) == payload["boxes"]:
                    encoded = original_bytes
                    mode = "PINNED_EXACT_BATCH_LABEL"
            if encoded is None:
                mode = "REVIEW_SERIALIZATION_HOLD"
        assert encoded is None or parse_boxes(encoded) == payload["boxes"]
        height,width = pixels.shape[:2]
        checks.append({"image":case,"revision":r[2],"boxes":len(payload["boxes"]),"serialization":mode,
                       "binary_box_overrun_px":bbox_statistics(payload["boxes"],width,height)["max_overrun_px"],
                       "encoded_sha256":hashlib.sha256(encoded).hexdigest() if encoded else None})
    assert pin_store(path) == before
    return {"source_sha256":before,"backup_sha256":sha(backup),"integrity_check":"ok", "reviewer_rows":len(original),
            "backup_rows_exact_match":True,"prior_182_byte_identical":prior_exact,"prior_141_rows_preserved":len(legacy),
            "batch_decisions_preserved":len(batch),"confirmed_round_trip":sum(r["encoded_sha256"] is not None for r in checks),
            "round_trip_evidence":checks}


def draw_boxes(pixels, boxes, color):
    output = pixels.copy()
    height, width = pixels.shape[:2]
    for box in boxes:
        x, y, w, h = (box[k] for k in ("x","y","w","h"))
        cv2.rectangle(output,(round((x-w/2)*width),round((y-h/2)*height)),
                      (round((x+w/2)*width),round((y+h/2)*height)),color,2)
    return output


def panel(image, title):
    height, width = image.shape[:2]
    size = min(1, 820/max(width,height))
    if size < 1:
        image = cv2.resize(image,(max(1,round(width*size)),max(1,round(height*size))),interpolation=cv2.INTER_AREA)
    output = cv2.copyMakeBorder(image,32,0,0,0,cv2.BORDER_CONSTANT,value=(28,28,28))
    cv2.putText(output,title,(8,22),cv2.FONT_HERSHEY_SIMPLEX,.5,(255,255,255),1,cv2.LINE_AA)
    return output


def prepare(service, scratch, out, previous):
    with (previous/"BBOX_HUMAN_REVIEW_QUEUE.csv").open(encoding="utf-8",newline="") as stream:
        items = [r for r in csv.DictReader(stream) if r["group"]=="GEOMETRY_149"]
    assert len(items)==149
    old_folders = list(Path(tempfile.gettempdir()).glob("firewatch-149-preview-*"))
    new = scratch / "geometry149-previews"
    new.mkdir()
    report_rows, media = [], []
    for r in items:
        case = r["image"].removeprefix("datasets/dfire/")
        row, pixels, raw = service._read_source(case)
        assert row["bucket"]==GEOMETRY and row["split"]=="train" and row["raw_sha256"]==r["source_sha256"]
        height,width = pixels.shape[:2]
        metrics, candidate = clip_proposals(parse_boxes(raw,coordinate=str),width,height)
        if candidate:
            assert parse_boxes(serialize_review_boxes(candidate))==candidate
        original = next((p/r["preview_file"] for p in old_folders if (p/r["preview_file"]).is_file()
                         and sha(p/r["preview_file"])==r["preview_sha256"]),None)
        original_panel = cv2.imread(str(original)) if original else None
        if original_panel is None:
            original_panel=mark_outside_edges(draw_boxes(pixels,parse_boxes(raw),(255,200,0)),metrics)
        target = new / (Path(case).stem+".png")
        left=panel(original_panel,"Original bbox / overflow in red")
        if candidate:
            right=panel(draw_boxes(pixels,candidate,(50,230,100)),"Clipping proposal / review required")
        else:
            right=panel(pixels,"No safe proposal / manual review")
        assert cv2.imwrite(str(target),np.concatenate([left,right],axis=1))
        media.append({"image":r["image"],"preview":target.name,"sha256":sha(target),"source_sha256":row["raw_sha256"],
                      "label_sha256":row["annotation_sha256"],"prior_preview_reused":original is not None,"complete_proposal":bool(candidate)})
        for metric in metrics:
            if not metric["outside_edges"]:
                continue
            report_rows.append({"image":r["image"],"width":width,"height":height,
                "review_action":"HUMAN_VALIDATE_PROPOSAL" if candidate else "MANUAL_GEOMETRY_REQUIRED",
                **{k: json.dumps(v) if isinstance(v,tuple) else v for k,v in metric.items()}})
    with (out/"GEOMETRY149_PROPOSALS.csv").open("w",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(report_rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(report_rows)
    write_json(out/"GEOMETRY149_PREVIEW_MANIFEST.json",{
        "scope":"LOCAL_PREVIEWS_ONLY_NOT_ACCEPTED", "images":media,"box_rows":len(report_rows),
        "images_with_proposal":sum(r["complete_proposal"] for r in media),
        "prior_previews_reused":sum(r["prior_preview_reused"] for r in media)})


if __name__=="__main__":
    out,scratch=map(Path,sys.argv[1:])
    service=DFireReview(SimpleNamespace(settings=Settings.load()))
    previous=out.parent / "scientific_technical_closure"
    write_json(out/"PRESERVATION_RECEIPT.json",preserve(service,scratch,previous))
    prepare(service,scratch,out,previous)
    print("Verified round trip of 95 saved confirmations and wrote 149 unapproved comparison previews.")
