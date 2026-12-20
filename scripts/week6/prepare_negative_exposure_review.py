"""Build a hash-bound review queue from Recovery V1 without changing cohort membership."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[2]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from ground_truth_studio.m0_catalog import SPLIT_LEDGER, protected_test_sources
from ground_truth_studio.negative_exposure import test_source

RECOVERY = Path("reports/audits/week6/gt_recovery_v1_20261212T025600Z")
MANIFEST = Path("data/negative_videos_manifest.json")


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        digest = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def table(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def build_queue(root: Path) -> tuple[list[dict], dict]:
    recovery = root / RECOVERY
    inventory_path = recovery / "VIDEO_INVENTORY_SUMMARY.csv"
    decode_path = recovery / "VIDEO_TECHNICAL_INTEGRITY_SUMMARY.csv"
    source_path = recovery / "VIDEO_SOURCE_PROVENANCE_SUMMARY.csv"
    gate_path = recovery / "raw/gate_audit/validation_gate_result.json"
    inputs = [inventory_path, decode_path, source_path, gate_path, root / MANIFEST, root / SPLIT_LEDGER]
    test_ids, test_hashes = protected_test_sources(root)
    gate = json.loads(gate_path.read_bytes())
    cohort = {row["video_id"] for row in gate["negative_videos_gate"]["records"]}
    catalog = {row["video_id"]: row for row in json.loads((root / MANIFEST).read_bytes())["videos"]}
    decodes = {row["relative_path"]: row for row in table(decode_path)}
    sources = {row["relative_path"]: row for row in table(source_path)}
    rows = []
    for raw in table(inventory_path):
        if raw["candidate_class"] != "NEGATIVE_CANDIDATE":
            continue
        video_id, relative, expected = raw["video_id"], raw["relative_path"], raw["sha256"]
        decode, source = decodes[relative], sources[relative]
        if decode["sha256"] != expected or source["sha256"] != expected:
            raise ValueError(f"Recovery evidence SHA mismatch for {video_id}")
        media = (root / relative).resolve()
        media_exists = media.is_relative_to(root.resolve()) and media.is_file()
        local_sha_matches = media_exists and sha256(media) == expected
        duration = float(decode["stream_duration_sec"])
        start_pts, end_pts = float(raw["start_pts_sec"]), float(raw["end_pts_sec"])
        strict_candidate = (
            local_sha_matches and decode["eof_classification"] == "NORMAL_EOF"
            and decode["ffprobe_rc"] == decode["ffmpeg_decode_rc"] == "0"
            and decode["has_decode_error"].lower() == "false"
            and int(decode["actual_decoded_frames"]) > 0
            and math.isfinite(duration) and duration > 0
            and math.isfinite(start_pts) and math.isfinite(end_pts) and end_pts > start_pts
        )
        entry = catalog.get(video_id)
        studio = bool(entry and entry["sha256"] == expected and entry["relative_path"] == relative)
        rows.append({
            "video_id": video_id, "source_path": relative, "source_sha256": expected,
            "local_sha_matches": local_sha_matches, "recovery_decode_status": decode["eof_classification"],
            "recorded_candidate_seconds": duration if strict_candidate else 0.0,
            "native_start_pts_seconds": start_pts, "native_end_pts_seconds": end_pts,
            "time_base": raw["time_base"], "frame_count": decode["actual_decoded_frames"],
            "fps": raw["fps_avg"], "source_group": raw["source_group"],
            "scene_hint": entry.get("scenario_category", "") if entry else "",
            "rights_status": source["source_verification_status"], "split_snapshot": raw["existing_split"],
            "in_snapshot_cohort": video_id in cohort, "studio_catalog_match": studio,
            "proposal_status": "HOLD" if not strict_candidate else "OUTSIDE_STUDIO_CATALOG",
        })
    rows.sort(key=lambda row: (-row["recorded_candidate_seconds"], row["video_id"]))
    seen = set()
    for row in rows:
        digest = row["source_sha256"]
        if row["recorded_candidate_seconds"] <= 0 or not row["studio_catalog_match"]:
            continue
        if test_source(row, test_ids, test_hashes):
            row["proposal_status"] = "TEST_SOURCE_HOLD"
            continue
        if digest in seen:
            row["proposal_status"] = "DUPLICATE_SHA_HOLD"
            continue
        seen.add(digest)
        row["proposal_status"] = "EXISTING_COHORT_REVIEW" if row["in_snapshot_cohort"] else "AMENDMENT_REVIEW_ONLY"
    studio_rows = [row for row in rows if row["proposal_status"] in {
        "EXISTING_COHORT_REVIEW", "AMENDMENT_REVIEW_ONLY",
    }]
    target = gate["exposure_reconciliation_gate"]["required_target_sec"]
    cumulative = 0.0
    for row in rows:
        row["proposal_tranche"] = ""
        if row["proposal_status"] in {"EXISTING_COHORT_REVIEW", "AMENDMENT_REVIEW_ONLY"}:
            row["proposal_tranche"] = "FIRST_5H" if cumulative < target else "RESERVE"
            cumulative += row["recorded_candidate_seconds"]
    summary = {
        "kind": "TECHNICAL_CANDIDATE_QUEUE_ONLY",
        "inputs_sha256": {path.relative_to(root).as_posix(): sha256(path) for path in inputs},
        "studio_candidate_count": len(studio_rows),
        "studio_candidate_seconds": sum(row["recorded_candidate_seconds"] for row in studio_rows),
        "first_tranche_candidate_seconds": sum(row["recorded_candidate_seconds"] for row in studio_rows
                                               if row["proposal_tranche"] == "FIRST_5H"),
        "studio_candidate_seconds_by_source_group": {
            group: sum(row["recorded_candidate_seconds"] for row in studio_rows if row["source_group"] == group)
            for group in sorted({row["source_group"] for row in studio_rows})
        },
        "gate_snapshot": {
            "path": gate_path.relative_to(root).as_posix(),
            "admissible_exposure_seconds": gate["exposure_reconciliation_gate"]["admissible_exposure_sec"],
            "target_seconds": target,
            "phase_3_eligible": gate["phase_3_eligible"],
        },
        "limitations": [
            "Checks local media SHA against historical FFmpeg and ffprobe evidence; does not decode again.",
            "Source groups and archived scene hints are unverified proxies; no claim of verified scenario diversity.",
            "Rights, split, source overlap, signed native intervals and paired coverage require separate approval.",
        ],
    }
    return rows, summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New evidence directory")
    args = parser.parse_args()
    rows, summary = build_queue(ROOT)
    args.output.mkdir(parents=True, exist_ok=False)
    with (args.output / "NEGATIVE_EXPOSURE_REVIEW_QUEUE.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with (args.output / "QUEUE_SUMMARY.json").open("x", encoding="utf-8") as stream:
        json.dump(summary, stream, indent=2)
        stream.write("\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
