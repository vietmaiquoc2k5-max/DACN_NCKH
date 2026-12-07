"""Build a provenance-bound catalog of unverified Week 6 failure candidates."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any

import cv2


REQUIRED_FIELDS = {
    "case_id", "archive_match", "checkpoint_sha256", "source", "source_sha256",
    "video_id", "prediction", "archive_start_seconds", "archive_end_seconds",
    "decoded_pts_seconds", "packet_display_rank_zero_based", "existing_image_path",
    "confidence", "proposed_error_category",
}
HEX_SHA256 = re.compile(r"^[0-9a-f]{64}$", re.IGNORECASE)


def _fail(code: str, detail: str = "") -> None:
    raise ValueError(f"{code}" + (f": {detail}" if detail else ""))


def _sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _inside(root: Path, value: str) -> Path:
    path = (root / value).resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError:
        _fail("PATH_OUTSIDE_REPOSITORY", value)
    return path


def _number(value: str, field: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        _fail("INVALID_NUMERIC_FIELD", field)
    if not math.isfinite(number):
        _fail("INVALID_NUMERIC_FIELD", field)
    return number


def build_catalog(source_queue: Path, dataset_manifest_path: Path, output_csv: Path, root: Path) -> list[dict[str, str]]:
    """Validate every source and only then write pending candidate rows."""
    root = root.resolve()
    queue_path = source_queue.resolve()
    manifest_path = dataset_manifest_path.resolve()
    if not manifest_path.is_file():
        _fail("DATASET_MANIFEST_NOT_FOUND", str(manifest_path))
    try:
        manifest_path.relative_to(root)
    except ValueError:
        _fail("PATH_OUTSIDE_REPOSITORY", str(manifest_path))
    manifest_sha = _sha(manifest_path)
    try:
        dataset_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        _fail("DATASET_MANIFEST_INVALID", str(exc))
    if not isinstance(dataset_manifest, dict) or not isinstance(dataset_manifest.get("videos"), list):
        _fail("DATASET_MANIFEST_SCHEMA_INVALID")
    video_entries: dict[str, dict[str, Any]] = {}
    for entry in dataset_manifest["videos"]:
        if not isinstance(entry, dict) or not entry.get("video_id"):
            _fail("DATASET_MANIFEST_SCHEMA_INVALID")
        vid = str(entry["video_id"])
        if vid in video_entries:
            _fail("DATASET_MANIFEST_DUPLICATE_VIDEO_ID", vid)
        video_entries[vid] = entry

    with queue_path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = set(reader.fieldnames or [])
        missing = REQUIRED_FIELDS - fields
        if missing:
            _fail("REQUIRED_INPUT_FIELD_MISSING", ",".join(sorted(missing)))
        source_rows = list(reader)
    if not source_rows:
        _fail("EMPTY_CATALOG_SOURCE")
    cases: set[str] = set()
    references: set[str] = set()
    prepared: list[dict[str, str]] = []
    provenance: tuple[str, str] | None = None
    for row in source_rows:
        for field in REQUIRED_FIELDS:
            if not (row.get(field) or "").strip():
                _fail("REQUIRED_INPUT_FIELD_MISSING", field)
        case_id = (row.get("case_id") or "").strip()
        ref = (row.get("archive_match") or "").strip()
        if not case_id:
            _fail("REQUIRED_INPUT_FIELD_MISSING", "case_id")
        if case_id in cases:
            _fail("DUPLICATE_CASE_ID", case_id)
        if ref in references:
            _fail("DUPLICATE_EVENT_REFERENCE", ref)
        cases.add(case_id)
        references.add(ref)
        match = re.fullmatch(r"(.+)#pipeline_b2_events\[([0-9, ]+)\]", ref)
        if not match:
            _fail("EVENT_REFERENCE_INVALID", ref)
        event_path = _inside(root, match.group(1))
        try:
            indices = [int(part.strip()) for part in match.group(2).split(",")]
        except ValueError:
            _fail("EVENT_REFERENCE_INVALID", ref)
        if not indices or len(indices) != len(set(indices)) or min(indices) < 0:
            _fail("EVENT_REFERENCE_INVALID", ref)
        try:
            event_doc = json.loads(event_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            _fail("EVENT_PROVENANCE_INVALID", str(exc))
        events = event_doc.get("pipeline_b2_events") if isinstance(event_doc, dict) else None
        if not isinstance(events, list) or max(indices) >= len(events):
            _fail("EVENT_REFERENCE_NOT_FOUND", ref)
        selected = [events[index] for index in indices]
        if any(not isinstance(event, dict) for event in selected):
            _fail("EVENT_SCHEMA_INVALID", ref)
        video_id = (row.get("video_id") or "").strip()
        if any(str(event.get("video_id", "")) != video_id for event in selected):
            _fail("EVENT_VIDEO_ID_MISMATCH", ref)
        starts = [_number(str(e.get("start_sec")), "event.start_sec") for e in selected]
        ends = [_number(str(e.get("end_sec")), "event.end_sec") for e in selected]
        scores = [_number(str(e.get("confidence")), "event.confidence") for e in selected]
        if any(start < 0 or end < start for start, end in zip(starts, ends)) or any(not 0 <= score <= 1 for score in scores):
            _fail("EVENT_SCHEMA_INVALID", ref)
        start, end, confidence = min(starts), max(ends), max(scores)
        for field, expected in (("archive_start_seconds", start), ("archive_end_seconds", end), ("confidence", confidence)):
            if abs(_number(row[field], field) - expected) > (0.005 if "seconds" in field else 0.00005):
                _fail("EVENT_SUMMARY_MISMATCH", field)
        decoded_pts = _number(row["decoded_pts_seconds"], "decoded_pts_seconds")
        rank = _number(row["packet_display_rank_zero_based"], "packet_display_rank_zero_based")
        row_confidence = _number(row["confidence"], "confidence")
        if not 0 <= row_confidence <= 1:
            _fail("INVALID_NUMERIC_FIELD", "confidence")
        if decoded_pts < 0 or rank < 0 or not rank.is_integer():
            _fail("DECODED_PTS_OUT_OF_RANGE", case_id)

        entry = video_entries.get(video_id)
        if not entry:
            _fail("DATASET_VIDEO_NOT_FOUND", video_id)
        rel = str(entry.get("relative_path", ""))
        if not rel or rel.replace("\\", "/") != row["source"].replace("\\", "/"):
            _fail("DATASET_VIDEO_PATH_MISMATCH", video_id)
        manifest_video_sha = str(entry.get("sha256", "")).lower()
        if not HEX_SHA256.fullmatch(manifest_video_sha) or row["source_sha256"].lower() != manifest_video_sha:
            _fail("SOURCE_VIDEO_SHA_MISMATCH", video_id)
        duration = _number(str(entry.get("duration_seconds", "")), "duration_seconds")
        if duration <= 0 or decoded_pts >= duration:
            _fail("DECODED_PTS_OUT_OF_RANGE", case_id)
        video_path = _inside(root, rel)
        if not video_path.is_file() or _sha(video_path) != manifest_video_sha:
            _fail("SOURCE_VIDEO_SHA_MISMATCH", video_id)

        run_manifest_path = event_path.parent / "run_manifest.json"
        try:
            run = json.loads(run_manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            _fail("RUN_MANIFEST_INVALID", str(exc))
        if not isinstance(run, dict) or not run.get("run_id") or not run.get("model_checkpoint"):
            _fail("CHECKPOINT_PROVENANCE_MISSING")
        run_manifest_sha = str(run.get("manifest_sha256", "")).lower()
        if run_manifest_sha != manifest_sha:
            _fail("DATASET_MANIFEST_SHA_MISMATCH")
        checkpoint_sha = str(run.get("checkpoint_sha256", "")).lower()
        if not HEX_SHA256.fullmatch(checkpoint_sha) or row["checkpoint_sha256"].lower() != checkpoint_sha:
            _fail("CHECKPOINT_LINEAGE_MISMATCH")
        if provenance is not None and provenance != (str(run["run_id"]), checkpoint_sha):
            _fail("MIXED_RUN_PROVENANCE")
        provenance = (str(run["run_id"]), checkpoint_sha)
        checkpoint_path = _inside(root, str(run["model_checkpoint"]))
        if not checkpoint_path.is_file() or _sha(checkpoint_path) != checkpoint_sha:
            _fail("CHECKPOINT_FILE_SHA_MISMATCH")

        image_path = _inside(root, row["existing_image_path"])
        if not image_path.is_file():
            _fail("EVIDENCE_IMAGE_MISSING", case_id)
        image = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
        if image is None:
            _fail("EVIDENCE_IMAGE_UNREADABLE", case_id)
        prepared.append({
            "case_id": case_id, "event_id": ref, "video_id": video_id,
            "source_video": rel, "source_video_sha256": manifest_video_sha,
            "source_run_id": str(run["run_id"]), "checkpoint_sha256": checkpoint_sha,
            "dataset_manifest_sha256": manifest_sha,
            "frame_timestamp_seconds": f"{decoded_pts:.6f}",
            "image_path": row["existing_image_path"], "image_sha256": _sha(image_path),
            "prediction": row["prediction"], "confidence": f"{row_confidence:.6f}",
            "proposed_error_category": row["proposed_error_category"],
            "verification_status": "UNVERIFIED", "reviewer_status": "PENDING_REVIEW",
        })

    output = output_csv.resolve()
    try:
        output.relative_to(root)
    except ValueError:
        _fail("PATH_OUTSIDE_REPOSITORY", str(output))
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        _fail("OUTPUT_ALREADY_EXISTS", str(output))
    with output.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(prepared[0]))
        writer.writeheader()
        writer.writerows(prepared)
    return prepared


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-queue", type=Path, required=True)
    parser.add_argument("--dataset-manifest", type=Path, required=True)
    parser.add_argument("--output-csv", type=Path, required=True)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    try:
        rows = build_catalog(args.source_queue, args.dataset_manifest, args.output_csv, args.root)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"BLOCKED: {exc}\n")
    print(f"Created {len(rows)} unverified candidates at {args.output_csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
