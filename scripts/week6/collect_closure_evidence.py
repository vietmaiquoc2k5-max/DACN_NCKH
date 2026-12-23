"""Collect read-only Week 6 intake evidence from the pinned local audit bundles."""

import argparse
from collections import Counter, defaultdict
import csv
from fractions import Fraction
from functools import lru_cache
import json
from pathlib import Path

import cv2
import yaml

from src.week6_ablation_io import sha256_file


SPRINT = Path("runs/week6_finalization/week6_final_20261130_115218_331_81ba629b")
MASTER = Path("runs/week6_master_completion/master_20261129_cbb0ad36")
AUDIT = Path("runs/audits/week6")
WORKSHEET = AUDIT / "validation_gt_review_worksheet.csv"
PTS_AUDIT = Path("cohort12_ffmpeg_decode_audit.json")
FRAME_LEDGER = Path("audit/week6/cohort12_frame_count_audit_ledger.csv")
FAR_RECEIPT = AUDIT / "validation_gate_result.json"
SPLIT = Path("datasets/vn_dataset/split_manifest.csv")
HANDOFF = Path("handoff/week5/dataset_manifest.json")
CLEAN = Path("handoff/week5/manifests/clean_dfire_manifest.json")
ERROR_PTS = Path("runs/benchmarks/week6_sprint/sprint_20261129_cbb0ad36/error_pts_raw.json")

NEGATIVE_ACTION = {
    "VN_NEG_03": "Recheck 13.80 s dust versus smoke; attest continuous viewing and identity.",
    "VN_NEG_42": "Confirm amendment, vehicle lights and complete attestation.",
    "VN_NEG_43": "Confirm amendment, mountain fog and complete attestation.",
    "VN_NEG_44": "Resolve suspected wrong source; compare original recording, scene and pinned SHA.",
    "VN_NEG_45": "Independent second review; reconcile 04:10–06:20 notes with 187.92 s clip.",
    "VN_NEG_48": "Keep truncated clip excluded; provide authorized intact replacement for separate review.",
}


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def read_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path, rows):
    with path.open("x", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


@lru_cache(maxsize=None)
def video_metadata(path):
    if not path.is_file():
        return {"observed_sha256": "", "opencv_fps": "", "opencv_frames": "", "opencv_size": ""}
    video = cv2.VideoCapture(str(path))
    try:
        return {
            "observed_sha256": sha256_file(path),
            "opencv_fps": video.get(cv2.CAP_PROP_FPS) if video.isOpened() else "",
            "opencv_frames": int(video.get(cv2.CAP_PROP_FRAME_COUNT)) if video.isOpened() else "",
            "opencv_size": (f"{int(video.get(cv2.CAP_PROP_FRAME_WIDTH))}x"
                            f"{int(video.get(cv2.CAP_PROP_FRAME_HEIGHT))}") if video.isOpened() else "",
        }
    finally:
        video.release()


def media_row(path, sha):
    meta = video_metadata(Path(path).resolve())
    return {**meta, "byte_check": ("VERIFIED" if meta["observed_sha256"] == sha
                                   else "FAIL" if meta["observed_sha256"] else "BLOCKED_MISSING")}


def intake(out):
    split_rows = defaultdict(list)
    for row in read_csv(SPLIT):
        split_rows[row["video_id"]].append(row)
    gt = {r["event_id"]: r for r in read_csv(WORKSHEET)}
    positive = []
    for row in read_json(SPRINT / "positive_coordinator_only.json"):
        event_id = row["event_id"]
        original = gt[event_id]
        media_id = "VN_" + original["video_id"]
        physical = split_rows[media_id]
        positive.append({
            "review_id": f"P{len(positive) + 1:02d}",
            "video_id": original["video_id"], **row,
            "pts_first": json.dumps(row["pts_first"]), "pts_last": json.dumps(row["pts_last"]),
            **media_row(row["source"], row["sha256"]),
            "source_capture_timestamp": "NOT_PROVIDED",
            "split_manifest": ";".join(sorted({r["split"] for r in physical})),
            "related_bbox_frames": len(physical),
            "review_status": original["annotator_02_decision"],
            "required_reviewers": "Two independent reviewers; coordinator adjudicates",
            "reason": ("Historical GT exceeds pinned media; parent timeline unverified"
                       if row["excess_s"] > 0 else "Independent consensus missing"),
            "action": ("Provide original full recording or documented cut/timebase; independently mark onset/offset"
                       if row["excess_s"] > 0 else "Independently confirm observed class and onset/offset in native PTS"),
            "evidence_ref": str(WORKSHEET),
        })
    write_csv(out / "positive_events_coordinator.csv", positive)
    tracks = [
        {"review_id": row["review_id"], "source_path": r["relative_path"],
         "split": r["split"], "frame_index": r["frame_idx"], "manifest_timestamp_s": r["timestamp_sec"],
         "label_path_if_present": str(label) if label.is_file() else ""}
        for row in positive for r in split_rows["VN_" + row["video_id"]]
        for label in [Path("datasets") / str(Path(r["relative_path"]).with_suffix(".txt")).replace("images", "labels", 1)]
    ]
    if tracks:
        write_csv(out / "positive_related_frames.csv", tracks)

    neg_pts = {r["video_id"]: r for r in read_json(PTS_AUDIT)["records"]}
    frames = {r["video_id"]: r for r in read_csv(FRAME_LEDGER)}
    endpoint = read_json(AUDIT / "forensic_pts_remaining.json")
    neg = []
    for row in read_csv(SPRINT / "negative_review_form.csv"):
        key = row["video_id"]
        pts, frame = neg_pts.get(key, {}), frames.get(key, {})
        tied = pts.get("sha256_before") == row["sha256_expected"] == frame.get("sha256")
        neg.append({
            "review_id": key, **row, **media_row(row["file_path"], row["sha256_expected"]),
            "source_capture_timestamp": "NOT_PROVIDED",
            "decode_receipt_sha_join": tied, "stream_start_s": pts.get("video_stream_start_sec"),
            "container_start_s": pts.get("container_start_sec"), "pts_time_base_tbn": pts.get("stream_time_base_tbn"),
            "decoded_frames_receipt": pts.get("ffmpeg_decoded_frames"),
            "decoded_duration_s_receipt": frame.get("decoded_duration_sec"),
            "opencv_last_pts_s_historical": endpoint.get(key, {}).get("last_pts_sec"),
            "review_status": "HOLD" if key in {"VN_NEG_44", "VN_NEG_45"} else row["content_decision"],
            "required_reviewers": "Two independent reviewers; coordinator adjudicates",
            "action": NEGATIVE_ACTION.get(key, "View the full SHA-pinned source; record clutter and eligible/excluded intervals."),
            "pts_evidence_ref": str(PTS_AUDIT) if tied else "NOT_VERIFIED",
        })
    write_csv(out / "negative_videos_coordinator.csv", neg)

    errors = []
    pts_archive = read_json(ERROR_PTS)
    for row in read_csv(SPRINT / "error_review_form.csv"):
        preview = Path(row["preview"])
        pts_delta = abs(float(int(row["pts_ticks"]) * Fraction(row["time_base"])) - float(row["pts_seconds"]))
        errors.append({
            "review_id": row["case_id"], **row, **media_row(row["source"], row["source_sha256"]),
            "preview_observed_sha256": sha256_file(preview) if preview.is_file() else "",
            "pts_arithmetic_check": pts_delta < 1e-8, "pts_receipt_source_listed": row["source"] in pts_archive,
            "pts_evidence_ref": str(ERROR_PTS),
            "source_capture_timestamp": "NOT_PROVIDED",
            "required_reviewers": "Two independent reviewers; coordinator adjudicates",
            "action": "Inspect pinned source at PTS and independent GT; resolve archive M0 versus preview claim; label FP/FN or uncertain.",
        })
    write_csv(out / "error_candidates_coordinator.csv", errors)
    return positive, neg, errors


def dfire(out):
    handoff = [row for row in read_json(HANDOFF)["rows"] if row["corpus"] == "DFIRE"]
    alt = read_json(CLEAN)
    alternate = {(r["split"], Path(r["image_path"]).name): r for r in alt["rows"]}
    baseline = {(r["split"], Path(r["path"]).name) for r in read_csv(MASTER / "dfire_26_sha_discrepancies.csv")}
    handoff_groups, scene_groups, source_groups, mismatches = defaultdict(set), defaultdict(set), defaultdict(set), []
    for row in handoff:
        path = Path(row["image_path"])
        split = row["split"]
        display_key = (split, path.name)
        actual = sha256_file(path) if path.is_file() else ""
        if actual:
            handoff_groups[actual].add(split)
        if row.get("scene_group_id"):
            scene_groups[row["scene_group_id"]].add(split)
        if row.get("source_video_sha256"):
            source_groups[row["source_video_sha256"]].add(split)
        if display_key in baseline or actual != row["image_sha256"]:
            other = alternate.get(display_key, {})
            other_path = Path(other.get("image_path") or "__missing__")
            mismatches.append({
                "image_id": path.name, "split": split, "handoff_path": str(path),
                "handoff_expected_sha256": row["image_sha256"], "observed_sha256": actual,
                "byte_check": "FAIL_MISMATCH" if actual and actual != row["image_sha256"]
                    else "BLOCKED_MISSING" if not actual else "VERIFIED_MATCH",
                "alternate_path": str(other_path), "alternate_expected_sha256": other.get("image_sha256"),
                "alternate_observed_sha256": sha256_file(other_path) if other_path.is_file() else "",
                "source_video": row.get("source_video_path"), "source_timestamp": row.get("source_frame_timestamp_sec"),
                "declared_scene": row.get("scene_group_id"), "review": "PENDING_DATA_OWNER",
                "action": "Trace upstream image and split lineage; approve or explicitly quarantine in a separate decision.",
            })
    write_csv(out / "dfire_handoff_sha_reconciliation.csv", mismatches)

    config = yaml.safe_load(Path("data_dfire.yaml").read_text(encoding="utf-8"))
    from ultralytics.data.utils import IMG_FORMATS

    groups, counts = defaultdict(lambda: defaultdict(list)), Counter()
    for split in ("train", "val", "test"):
        folder = Path(config["path"]) / config[split]
        for path in sorted(folder.rglob("*")):
            if path.is_file() and path.suffix[1:].lower() in IMG_FORMATS:
                groups[sha256_file(path)][split].append(path.as_posix())
                counts[split] += 1
    duplicates = [
        {"group_id": f"DFIRE_SHA_{index:04d}", "sha256": sha, "train_paths": ";".join(rows["train"]),
         "val_paths": ";".join(rows["val"]), "test_paths": ";".join(rows.get("test", [])),
         "scope": "PHYSICAL_LOADER_INPUT", "source_scene_status": "NOT_VERIFIED",
         "review": "PENDING_DATA_OWNER", "action": "Trace original image, near duplicates and camera/scene lineage."}
        for index, (sha, rows) in enumerate(
            ((sha, rows) for sha, rows in sorted(groups.items()) if "train" in rows and "val" in rows), 1)
    ]
    write_csv(out / "dfire_physical_train_val_byte_groups.csv", duplicates)
    return {
        "physical_counts": dict(counts), "train_val_byte_groups": len(duplicates),
        "physical_other_cross_split_groups": sum(len(rows) > 1 and "test" in rows for rows in groups.values()),
        "handoff_rows": len(handoff), "handoff_cross_split_byte_groups": sum(len(x) > 1 for x in handoff_groups.values()),
        "handoff_mismatch_counts": dict(Counter(r["byte_check"] for r in mismatches)),
        "handoff_declared_scene_cross_split": sorted(k for k, v in scene_groups.items() if len(v) > 1),
        "handoff_source_sha_cross_split": sorted(k for k, v in source_groups.items() if len(v) > 1),
        "handoff_source_sha_available_rows": sum(bool(r.get("source_video_sha256")) for r in handoff),
    }


def review_forms(out, positive, neg, errors):
    fields = ("observed_label", "start_sec", "end_sec", "frame_index", "bbox_xyxy",
              "reviewer_id", "reviewed_at_iso8601", "reviewed_independently", "viewed_full_source",
              "source_identity_confirmed", "evidence_ref", "reason", "notes")
    rows = [
        {"review_id": r["review_id"], "source": r[path], "sha256": r[digest],
         "reference_pts_s": r.get("pts_seconds", ""), **dict.fromkeys(fields, "")}
        for package, path, digest in ((positive, "source", "sha256"), (neg, "file_path", "sha256_expected"),
                                      (errors, "source", "source_sha256"))
        for r in package if r["review_id"] != "VN_NEG_48"
    ]
    for letter in ("A", "B"):
        write_csv(out / f"reviewer_{letter}_blank.csv", rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    output = parser.parse_args().output
    output.mkdir(exist_ok=False)
    positive, neg, errors = intake(output)
    review_forms(output, positive, neg, errors)
    summary = dfire(output)
    summary.update(
        positive_events=len(positive), negative_videos=len(neg), error_cases=len(errors),
        error_sources=len({r["source"] for r in errors}),
        media_checks=dict(Counter(r["byte_check"] for r in positive + neg + errors)),
        gate_sha256=sha256_file(FAR_RECEIPT),
        inputs={str(path): sha256_file(path) for path in (WORKSHEET, PTS_AUDIT, FRAME_LEDGER, SPLIT, HANDOFF, CLEAN)},
    )
    with (output / "evidence_summary.json").open("x", encoding="utf-8") as handle:
        json.dump(summary, handle, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
