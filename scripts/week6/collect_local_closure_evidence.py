"""Collect local technical evidence without changing source media or review state."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
import sqlite3
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RECOVERY = ROOT / "reports/audits/week6/gt_recovery_v1_20261212T025600Z"
NEGATIVE = {f"VN_NEG_{i:02}" for i in (3, *range(42, 54))}
PAIRS = {
    "POS_07": ("VN_POS_07", "VAL_POS_07_FIRE", "0.10–80.28"),
    "POS_08": ("VN_POS_08", "VAL_POS_08_FIRE / VAL_POS_08_SMOKE", "0.40–25.80 / 8.80–25.80"),
    "POS_17": ("VN_POS_17", "VAL_POS_17_SMOKE", "0.40–20.10"),
    "POS_18": ("VN_POS_18", "VAL_POS_18_SMOKE", "11.20–70.10"),
}


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_json(path: Path, data: object) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def write_csv(path: Path, rows: list[dict]) -> None:
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def decode_inventory_fields(record: dict) -> dict:
    timeline = record.get("timestamp_continuity", {})
    tools = record["tools"]
    container = record.get("raw_probe", {}).get("format")
    return dict(audit_status=record["decode_status"], file_size_bytes=record["file_size_bytes"],
                observed_sha256=record["source_sha256"], after_sha256=record.get("source_sha256_after_decode"),
                codec=record.get("codec_name"), container=container.get("format_name") if isinstance(container, dict) else None,
                duration_seconds=record["duration_seconds"], fps=record.get("avg_frame_rate"),
                timebase=record.get("time_base"), first_pts=timeline.get("first_frame_pts_ticks"),
                last_pts=timeline.get("last_frame_pts_ticks"), frames_decoded=record.get("ffmpeg_decoded_frames") or 0,
                pts_rows=timeline.get("frame_records", 0), ffmpeg_exit=tools.get("ffmpeg", {}).get("exit_code"),
                ffprobe_exit=tools.get("counts", {}).get("exit_code"), pts_exit=tools.get("timeline", {}).get("exit_code"),
                decode_evidence_schema=record["evidence_schema"])


def examine_video(row: dict, root_out: Path, reuse: Path | None) -> dict:
    from src.video_audit_v2 import EVIDENCE_SCHEMA, audit_video, resume_record

    path = (ROOT / row["relative_path"]).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file():
        return dict(row, audit_status="SOURCE_UNAVAILABLE")
    actual = sha(path)
    if actual != row["sha256"]:
        return dict(row, audit_status="SOURCE_SHA_MISMATCH", observed_sha256=actual)
    folder = root_out / row["video_id"]
    prior = reuse / row["video_id"] if reuse else None
    record = None
    if prior and (prior / "record.sha256").is_file():
        previous = resume_record(prior, row, ROOT)
        if previous.get("evidence_schema") == EVIDENCE_SCHEMA:
            folder.mkdir(parents=True)
            for name in (*previous["artifact_sha256"], "record.json", "record.sha256"):
                shutil.copyfile(prior / name, folder / name)
            record = resume_record(folder, row, ROOT)
    if record is None:
        record = audit_video(row, ROOT, folder, "ffmpeg", "ffprobe", timeout=600)

    result = {**row, **decode_inventory_fields(record), "decode_record_path": str(folder / "record.json")}
    # These previews use nominal frame ordinals and are not event boundary evidence.
    if record["decode_status"] == "NORMAL_EOF":
        import cv2

        count = result["frames_decoded"]
        cap = cv2.VideoCapture(str(path))
        tiles = []
        try:
            result["opencv_reported_frames"] = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) if cap.isOpened() else None
            result["opencv_reported_fps"] = cap.get(cv2.CAP_PROP_FPS) if cap.isOpened() else None
            for ordinal in dict.fromkeys((0, count // 4, count // 2, count * 3 // 4, count - 1)):
                cap.set(cv2.CAP_PROP_POS_FRAMES, ordinal)
                ok, frame = cap.read()
                if not ok:
                    continue
                tile = cv2.resize(frame, (300, 180))
                cv2.putText(tile, f"Seek request {ordinal}", (5, 169), cv2.FONT_HERSHEY_SIMPLEX,
                            .5, (255, 255, 255), 1, cv2.LINE_AA)
                tiles.append(tile)
        finally:
            cap.release()
        try:
            result["after_sha256"] = sha(path)
        except OSError:
            result["after_sha256"] = None
        if result["after_sha256"] != actual:
            result.update(audit_status="SOURCE_CHANGED_DURING_AUDIT", duration_seconds=None)
            return result
        if tiles:
            ok, encoded = cv2.imencode(".jpg", cv2.hconcat(tiles))
            if ok:
                with (folder / "review_preview.jpg").open("xb") as image:
                    image.write(encoded.tobytes())
    return result


def read_drafts(out: Path, *, include_intervals: bool = False) -> None:
    from ground_truth_studio.config import Settings

    db_path = Settings.load().private / "ground_truth_studio.sqlite3"
    write_json(out / "drafts.json", snapshot_drafts(db_path, include_intervals=include_intervals))


def snapshot_drafts(db_path: Path, *, include_intervals: bool = False) -> dict:
    """Read the authoritative heads from a stable database without creating output."""
    sidecars = [Path(str(db_path) + suffix) for suffix in ("-wal", "-shm", "-journal")]
    if not db_path.is_file() or any(p.exists() for p in sidecars):
        return {"status": "BLOCKED_MISSING_DB_OR_ACTIVE_SIDECAR"}
    before = sha(db_path)
    ids = sorted(NEGATIVE | PAIRS.keys())
    args = ",".join("?" for _ in ids)
    results = []
    db = sqlite3.connect(db_path.as_uri() + "?mode=ro&immutable=1", uri=True)
    try:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA query_only=ON")
        heads = db.execute(f"""
            SELECT h.video_id AS head_video_id, h.slot AS head_slot, r.*
            FROM review_heads h
            LEFT JOIN review_sessions r ON r.id = h.review_id
            WHERE h.video_id IN ({args})
            ORDER BY h.video_id, h.slot
        """, ids)
        for row in heads:
            if row["head_video_id"] != row["video_id"] or row["head_slot"] != row["slot"]:
                return {"status": "BLOCKED_INVALID_REVIEW_HEAD"}
            payload = json.loads(row["payload"])
            audit = db.execute("SELECT data, created_at FROM audit_log WHERE ref=? AND action='SAVE_DRAFT' AND actor=? ORDER BY id DESC",
                               (row["id"], row["user_id"]))
            last = next((item for item in audit if json.loads(item["data"]).get("revision") == row["revision"]), None)
            payload_sha = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
            results.append({"video_id": row["video_id"], "slot": row["slot"], "revision": row["revision"],
                            "status": row["status"], "submitted_at": row["submitted_at"],
                            "decision": payload.get("decision"), "event_count": len(payload.get("events", [])),
                            "uncertain_count": len(payload.get("uncertain_intervals", [])),
                            "source_sha256": json.loads(row["source"] or "{}").get("source_sha256"),
                            "attest_full_view": payload.get("attest_full_view"),
                            "attest_independent": payload.get("attest_independent"), "payload_sha256": payload_sha,
                            "save_draft_time": last["created_at"] if last else None,
                            "matches_save_audit": bool(last and json.loads(last["data"]).get("payload_sha256") == payload_sha)})
            if include_intervals:
                results[-1].update(events=payload.get("events", []),
                                   uncertain_intervals=payload.get("uncertain_intervals", []),
                                   evidence_ref=payload.get("evidence_ref", ""))
        changes = db.total_changes
    finally:
        db.close()
    unchanged = before == sha(db_path) and not any(p.exists() for p in sidecars)
    return {"status": "READ_ONLY_SNAPSHOT" if unchanged else "BLOCKED_SNAPSHOT_CHANGED",
            "database_unchanged": unchanged, "total_changes": changes, "records": results if unchanged else []}


def inventory_dfire(out: Path) -> None:
    image_paths = {}
    for split in ("train", "val"):
        folder = ROOT / "datasets/dfire" / split / "images"
        image_paths[split] = sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in
                                    {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"})
    indexes = {split: defaultdict(list) for split in image_paths}
    with ThreadPoolExecutor(max_workers=6) as pool:
        for split, paths in image_paths.items():
            for path, digest in zip(paths, pool.map(sha, paths)):
                indexes[split][digest].append(path.relative_to(ROOT).as_posix())
    shared = sorted(indexes["train"].keys() & indexes["val"].keys())
    overlap = [{"sha256": digest, "split": split, "image": path}
               for digest in shared for split in indexes for path in indexes[split][digest]]
    write_csv(out / "dfire_train_val_overlap.csv", overlap)
    write_json(out / "dfire_summary.json", {"images": {k: len(v) for k, v in image_paths.items()},
                                           "shared_sha256_groups": len(shared), "overlap_paths": len(overlap),
                                           "data_yaml_sha256": sha(ROOT / "data_dfire.yaml")})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Fresh output directory (must not exist)")
    parser.add_argument("--section", choices=("cohort", "dfire", "drafts"), required=True)
    parser.add_argument("--reuse-cohort", type=Path, help="Logs from an interrupted run of the same pinned cohort")
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir()
    if args.section == "dfire":
        inventory_dfire(out)
    elif args.section == "drafts":
        read_drafts(out)
    else:
        with (RECOVERY / "VIDEO_INVENTORY_SUMMARY.csv").open(encoding="utf-8-sig", newline="") as stream:
            wanted = NEGATIVE | PAIRS.keys() | {value[0] for value in PAIRS.values()}
            selected = [row for row in csv.DictReader(stream) if row["video_id"] in wanted]
        if len(selected) != len(wanted) or {row["video_id"] for row in selected} != wanted:
            raise ValueError("Cohort inventory does not uniquely identify all pinned inputs")
        with ThreadPoolExecutor(max_workers=4) as pool:
            media = list(pool.map(lambda row: examine_video(row, out, args.reuse_cohort), selected))
        write_csv(out / "media_inventory.csv", media)
        write_csv(out / "positive_review_template.csv", [
            {"video_id": vid, "worksheet_video_id": mp4, "event_id": event, "historical_seconds": timeline,
             "source_mapping": "UNVERIFIED", "reviewer": "", "source_sha256": "", "decision": "",
             "onset_frame": "", "onset_pts": "", "offset_frame": "", "offset_pts": "", "attestation": ""}
            for vid, (mp4, events, timelines) in PAIRS.items()
            for event, timeline in zip(events.split(" / "), timelines.split(" / "))])
        write_csv(out / "negative_review_template.csv", [
            {"video_id": row["video_id"], "source_sha256": row["sha256"], "decode_receipt_status": row["audit_status"],
             "reviewer": "", "decision": "", "signed_interval": "", "full_view_attestation": "",
             "source_permission": "", "privacy_approval": "", "uncertain_interval": ""}
            for row in media if row["video_id"] in NEGATIVE])
    print(f"{args.section}: {out}")


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    main()
