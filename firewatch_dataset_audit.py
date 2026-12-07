#!/usr/bin/env python3
"""
FireWatch read-only dataset audit.
- Scans video files under known dataset folders.
- Reads existing JSON manifests; never edits them or video files.
- Computes SHA-256, probes metadata, performs a full FFmpeg decode, and
  optionally counts frames with OpenCV.
- Writes reports only to the output directory (default: a folder in TEMP).

This is a technical inventory, not human ground-truth adjudication or Gate approval.
Requires ffmpeg + ffprobe on PATH. OpenCV is optional.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

VIDEO_EXTS = {".mp4", ".avi", ".mov", ".mkv", ".m4v", ".wmv", ".mpeg", ".mpg", ".webm"}
SCAN_DIRS = ("data", "dataset", "datasets", "negative_videos", "FULL_REAUDIT_12_VIDEOS")
MANIFEST_NAMES = {"negative_videos_manifest.json", "positive_videos_manifest.json",
                  "videos_manifest.json", "dataset_manifest.json"}

def run_cmd(args: list[str], timeout: int) -> tuple[int | None, str, str]:
    try:
        cp = subprocess.run(args, capture_output=True, text=True, errors="replace",
                            timeout=timeout, check=False)
        return cp.returncode, cp.stdout, cp.stderr
    except subprocess.TimeoutExpired as exc:
        return None, exc.stdout or "", (exc.stderr or "") + f"\nTIMEOUT after {timeout}s"
    except Exception as exc:
        return None, "", f"{type(exc).__name__}: {exc}"

def sha256_file(path: Path, chunk_size: int = 8 * 1024 * 1024) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(chunk_size):
            h.update(chunk)
    return h.hexdigest()

def load_manifests(root: Path) -> tuple[dict[str, dict[str, Any]], list[str]]:
    index: dict[str, dict[str, Any]] = {}
    found: list[str] = []
    for base in SCAN_DIRS:
        folder = root / base
        if not folder.exists():
            continue
        for mf in folder.rglob("*.json"):
            if mf.name.lower() not in MANIFEST_NAMES:
                continue
            try:
                obj = json.loads(mf.read_text(encoding="utf-8-sig"))
            except Exception:
                continue
            found.append(str(mf))
            entries = obj.get("videos", []) if isinstance(obj, dict) else []
            if isinstance(entries, list):
                for item in entries:
                    if not isinstance(item, dict):
                        continue
                    vid = str(item.get("video_id") or item.get("id") or "").strip()
                    filename = str(item.get("filename") or "").strip()
                    rel = str(item.get("relative_path") or item.get("path") or "").replace("\\", "/")
                    keys = {x.lower() for x in (vid, filename, Path(rel).name) if x}
                    for key in keys:
                        # Preserve first manifest record; report all manifest files separately.
                        index.setdefault(key, {**item, "_manifest_path": str(mf)})
    return index, found

def lookup_manifest(index: dict[str, dict[str, Any]], path: Path) -> dict[str, Any]:
    for key in (path.name.lower(), path.stem.lower()):
        if key in index:
            return index[key]
    return {}

def probe_video(path: Path, timeout: int) -> dict[str, Any]:
    args = ["ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries",
            "stream=codec_name,width,height,r_frame_rate,avg_frame_rate,nb_frames,nb_read_frames,duration",
            "-show_entries", "format=duration,size", "-count_frames",
            "-of", "json", str(path)]
    rc, out, err = run_cmd(args, timeout)
    result: dict[str, Any] = {"ffprobe_exit_code": rc, "ffprobe_error": err.strip()}
    if rc == 0:
        try:
            data = json.loads(out)
            streams = data.get("streams") or []
            s = streams[0] if streams else {}
            fmt = data.get("format") or {}
            result.update({
                "codec": s.get("codec_name"),
                "width": s.get("width"),
                "height": s.get("height"),
                "r_frame_rate": s.get("r_frame_rate"),
                "avg_frame_rate": s.get("avg_frame_rate"),
                "metadata_nb_frames": s.get("nb_frames"),
                "ffprobe_counted_frames": s.get("nb_read_frames"),
                "stream_duration_seconds": s.get("duration"),
                "container_duration_seconds": fmt.get("duration"),
                "reported_size_bytes": fmt.get("size"),
            })
        except Exception as exc:
            result["ffprobe_parse_error"] = f"{type(exc).__name__}: {exc}"
    return result

def ffmpeg_full_decode(path: Path, timeout: int) -> dict[str, Any]:
    args = ["ffmpeg", "-hide_banner", "-nostats", "-v", "error", "-i", str(path),
            "-map", "0:v:0", "-f", "null", "-"]
    rc, out, err = run_cmd(args, timeout)
    # With -v error, any stderr is retained as evidence; do not silently ignore warnings.
    return {"ffmpeg_decode_exit_code": rc,
            "ffmpeg_decode_error_lines": len([x for x in err.splitlines() if x.strip()]),
            "ffmpeg_decode_stderr": err.strip()[:12000]}

def opencv_count(path: Path) -> dict[str, Any]:
    try:
        import cv2  # type: ignore
    except Exception as exc:
        return {"opencv_status": "UNAVAILABLE", "opencv_error": str(exc)}
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        cap.release()
        return {"opencv_status": "OPEN_FAILED"}
    fps = cap.get(cv2.CAP_PROP_FPS)
    reported = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    count = 0
    read_errors = 0
    while True:
        ok, _ = cap.read()
        if not ok:
            break
        count += 1
    # read()==False alone is NOT proof of normal EOF.
    cap.release()
    return {"opencv_status": "READ_FINISHED", "opencv_fps": fps,
            "opencv_reported_frames": int(reported) if reported >= 0 else None,
            "opencv_sequential_frames": count, "opencv_read_false_terminal": True}

def as_int(value: Any) -> int | None:
    try:
        if value in (None, "", "N/A"):
            return None
        return int(value)
    except (TypeError, ValueError):
        return None

def classify(row: dict[str, Any]) -> str:
    if row.get("ffprobe_exit_code") != 0:
        return "PROBE_FAILED"
    if row.get("ffmpeg_decode_exit_code") is None:
        return "TIMEOUT_OR_TOOL_ERROR"
    if row.get("ffmpeg_decode_exit_code") != 0:
        return "DECODE_ERROR_OR_TRUNCATED"
    counts = [
        as_int(row.get("metadata_nb_frames")),
        as_int(row.get("ffprobe_counted_frames")),
        as_int(row.get("opencv_reported_frames")),
        as_int(row.get("opencv_sequential_frames")),
    ]
    known = [x for x in counts if x is not None]
    if len(known) >= 2 and len(set(known)) > 1:
        return "COUNT_MISMATCH_NEEDS_REVIEW"
    if row.get("opencv_status") == "UNAVAILABLE":
        return "FFMPEG_DECODE_OK_OPENCV_UNAVAILABLE"
    if row.get("opencv_status") != "READ_FINISHED":
        return "OPENCV_OPEN_FAILED"
    if len(known) < 2:
        return "INSUFFICIENT_FRAME_COUNT_EVIDENCE"
    return "TECHNICAL_CHECKS_CONSISTENT_HUMAN_REVIEW_REQUIRED"

def main() -> int:
    ap = argparse.ArgumentParser(description="Read-only FireWatch video dataset audit")
    ap.add_argument("--root", default=".", help="Project root (default: current directory)")
    ap.add_argument("--output", default="", help="Output folder outside the repository")
    ap.add_argument("--timeout", type=int, default=7200, help="Per-video timeout in seconds")
    args = ap.parse_args()

    root = Path(args.root).expanduser().resolve()
    if not root.is_dir():
        print(f"ERROR: project root not found: {root}", file=sys.stderr)
        return 2
    outdir = Path(args.output).expanduser().resolve() if args.output else (
        Path(tempfile.gettempdir()) / f"firewatch_dataset_audit_{time.strftime('%Y%m%d_%H%M%S')}"
    )
    outdir.mkdir(parents=True, exist_ok=True)
    log_path = outdir / "dataset_audit.log"
    logging.basicConfig(filename=log_path, level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s")
    logging.info("root=%s output=%s", root, outdir)

    ffmpeg_path, ffprobe_path = shutil.which("ffmpeg"), shutil.which("ffprobe")
    print(f"Project root: {root}")
    print(f"Output: {outdir}")
    print(f"ffmpeg: {ffmpeg_path or 'NOT FOUND'} | ffprobe: {ffprobe_path or 'NOT FOUND'}")
    if not ffmpeg_path or not ffprobe_path:
        print("ERROR: Install FFmpeg (ffmpeg + ffprobe) and add it to PATH.")
        return 3

    manifest_index, manifests = load_manifests(root)
    files: list[Path] = []
    for folder_name in SCAN_DIRS:
        folder = root / folder_name
        if folder.exists():
            files.extend(x for x in folder.rglob("*") if x.is_file() and x.suffix.lower() in VIDEO_EXTS)
    # Deduplicate physical paths without following external links.
    files = sorted({x.resolve() for x in files}, key=lambda x: str(x).lower())
    print(f"Manifests found: {len(manifests)} | Video files found: {len(files)}")
    logging.info("manifests=%s videos=%d", manifests, len(files))

    rows: list[dict[str, Any]] = []
    for i, path in enumerate(files, 1):
        print(f"[{i}/{len(files)}] {path.relative_to(root) if path.is_relative_to(root) else path.name}")
        m = lookup_manifest(manifest_index, path)
        row: dict[str, Any] = {
            "video_path": str(path),
            "relative_path": str(path.relative_to(root)) if path.is_relative_to(root) else str(path),
            "filename": path.name,
            "video_id": m.get("video_id") or m.get("id"),
            "file_size_bytes": path.stat().st_size,
            "manifest_path": m.get("_manifest_path"),
            "manifest_sha256": m.get("sha256"),
            "manifest_status": m.get("status"),
            "manifest_decode_status": m.get("decode_status"),
            "human_review_status": m.get("human_review_status"),
            "manifest_duration_seconds": m.get("duration_seconds"),
        }
        try:
            row["sha256"] = sha256_file(path)
            row["sha256_match"] = (row["sha256"].lower() == str(m.get("sha256", "")).lower()) if m.get("sha256") else "NO_MANIFEST_HASH"
        except Exception as exc:
            row["sha256_error"] = f"{type(exc).__name__}: {exc}"
        row.update(probe_video(path, args.timeout))
        row.update(ffmpeg_full_decode(path, args.timeout))
        row.update(opencv_count(path))
        row["technical_status"] = classify(row)
        # This script cannot certify human labels, provenance, reviewer signatures, or Gate eligibility.
        row["accepted_negative_exposure_seconds"] = 0
        row["accepted_positive_gt"] = False
        rows.append(row)
        logging.info("video=%s status=%s sha_match=%s", path, row["technical_status"], row.get("sha256_match"))

    csv_path = outdir / "dataset_audit.csv"
    columns = sorted({k for r in rows for k in r.keys()})
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    counts: dict[str, int] = {}
    for r in rows:
        counts[r["technical_status"]] = counts.get(r["technical_status"], 0) + 1
    summary = {
        "project_root": str(root),
        "generated_at_local": time.strftime("%Y-%m-%d %H:%M:%S"),
        "video_count": len(rows),
        "manifest_files": manifests,
        "technical_status_counts": counts,
        "sha256_mismatch_count": sum(1 for r in rows if r.get("sha256_match") is False),
        "unmapped_video_count": sum(1 for r in rows if not r.get("video_id") and not r.get("manifest_sha256")),
        "human_review_pending_count": sum(1 for r in rows if str(r.get("human_review_status", "")).upper() not in {"VERIFIED", "ACCEPTED"}),
        "accepted_negative_exposure_seconds": 0,
        "gate_eligible": False,
        "limitations": [
            "OpenCV read()==False is not proof of NORMAL_EOF.",
            "FFmpeg decode success is technical evidence, not human confirmation that a video is negative.",
            "No GT labels, split membership, reviewer signatures, or scientific Gate state are changed.",
            "All videos remain unaccepted for scientific exposure until separate provenance and human-review requirements are met."
        ],
        "output_files": [str(csv_path), str(outdir / "dataset_audit_summary.json"), str(log_path)]
    }
    summary_path = outdir / "dataset_audit_summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nAUDIT COMPLETE")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
