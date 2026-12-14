"""Collect local technical evidence without changing source media or review state."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sqlite3
import subprocess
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


def run_command(command: list[str], folder: Path, name: str) -> dict:
    start = now()
    stdout, stderr = [folder / f"{name}.{suffix}.log" for suffix in ("stdout", "stderr")]
    with stdout.open("xb") as out, stderr.open("xb") as err:
        try:
            exit_code = subprocess.run(command, cwd=ROOT, stdout=out, stderr=err, timeout=600).returncode
        except subprocess.TimeoutExpired:
            exit_code = None
    receipt = {"command": command, "cwd": str(ROOT), "started_utc": start,
               "ended_utc": now(), "exit_code": exit_code,
               "logs": {p.name: sha(p) for p in (stdout, stderr)}}
    write_json(folder / f"{name}.command.json", receipt)
    return receipt


def existing_command(folder: Path, name: str, media: Path) -> dict:
    receipt = json.loads((folder / f"{name}.command.json").read_text(encoding="utf-8"))
    expected_logs = {f"{name}.{kind}.log" for kind in ("stdout", "stderr")}
    if str(media) not in receipt["command"] or set(receipt["logs"]) != expected_logs:
        raise ValueError(f"Unexpected command or log names for {folder.name}/{name}")
    if any(sha(folder / filename) != recorded for filename, recorded in receipt["logs"].items()):
        raise ValueError(f"Evidence logs changed for {folder.name}/{name}")
    return receipt


def examine_video(row: dict, root_out: Path, reuse: Path | None) -> dict:
    path = (ROOT / row["relative_path"]).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file():
        return dict(row, audit_status="SOURCE_UNAVAILABLE")
    actual = sha(path)
    if actual != row["sha256"]:
        return dict(row, audit_status="SOURCE_SHA_MISMATCH", observed_sha256=actual)
    folder = root_out / row["video_id"]
    folder.mkdir()
    metadata_fields = ("stream=codec_name,width,height,avg_frame_rate,time_base,duration,nb_frames:"
                       "format=format_name,duration")
    commands = {
        "probe": ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                  metadata_fields, "-of", "json", str(path)],
        "pts": ["ffprobe", "-v", "error", "-threads", "2", "-select_streams", "v:0", "-show_frames",
                "-show_entries", "frame=best_effort_timestamp,best_effort_timestamp_time", "-of", "csv=p=0", str(path)],
        "decode": ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-threads", "2", "-i", str(path),
                   "-map", "0:v:0", "-fps_mode", "passthrough", "-progress", "pipe:1", "-f", "null", "-"],
    }
    evidence = {}
    log_roots = {}
    for name, command in commands.items():
        prior = reuse / row["video_id"] if reuse else None
        if prior and (prior / f"{name}.command.json").is_file():
            evidence[name] = existing_command(prior, name, path)
            log_roots[name] = prior
        else:
            evidence[name] = run_command(command, folder, name)
            log_roots[name] = folder
    probe, pts, decode = [evidence[name] for name in ("probe", "pts", "decode")]
    raw_probe = json.loads((log_roots["probe"] / "probe.stdout.log").read_text(
        encoding="utf-8", errors="replace")) if probe["exit_code"] == 0 else {}
    streams = raw_probe.get("streams", [{}])
    stream = streams[0] if streams else {}
    progress = (log_roots["decode"] / "decode.stdout.log").read_text(encoding="utf-8", errors="replace")
    frames = [int(i) for i in re.findall(r"^frame=\s*(\d+)", progress, re.M)]
    ticks = []
    for line in (log_roots["pts"] / "pts.stdout.log").read_text(encoding="utf-8").splitlines():
        tick = line.split(",", 1)[0]
        if re.fullmatch(r"-?\d+", tick):
            ticks.append(int(tick))
    count = frames[-1] if frames else 0
    errors = any((log_roots[n] / f"{n}.stderr.log").stat().st_size for n in ("decode", "pts"))
    eof = "NORMAL_EOF" if (probe["exit_code"] == pts["exit_code"] == decode["exit_code"] == 0
                            and "progress=end" in progress and not errors and count and len(ticks) == count
                            and all(a < b for a, b in zip(ticks, ticks[1:]))) else "NEEDS_REVIEW"
    if errors and decode["exit_code"] not in (None, 0):
        eof = "DECODE_ERROR"
    after = sha(path)
    if after != actual:
        eof = "SOURCE_CHANGED_DURING_AUDIT"
    result = dict(row, audit_status=eof, file_size_bytes=path.stat().st_size,
                  observed_sha256=actual, after_sha256=after, codec=stream.get("codec_name"),
                  container=raw_probe.get("format", {}).get("format_name"), duration_seconds=stream.get("duration"),
                  fps=stream.get("avg_frame_rate"), timebase=stream.get("time_base"),
                  first_pts=ticks[0] if ticks else None, last_pts=ticks[-1] if ticks else None,
                  frames_decoded=count, pts_rows=len(ticks), ffmpeg_exit=decode["exit_code"],
                  ffprobe_exit=probe["exit_code"], pts_exit=pts["exit_code"],
                  probe_log_directory=str(log_roots["probe"]), pts_log_directory=str(log_roots["pts"]),
                  decode_log_directory=str(log_roots["decode"]))
    # These previews use nominal frame ordinals and are not event boundary evidence.
    if eof == "NORMAL_EOF":
        import cv2

        cap = cv2.VideoCapture(str(path))
        result["opencv_reported_frames"] = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) if cap.isOpened() else None
        result["opencv_reported_fps"] = cap.get(cv2.CAP_PROP_FPS) if cap.isOpened() else None
        tiles = []
        try:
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
