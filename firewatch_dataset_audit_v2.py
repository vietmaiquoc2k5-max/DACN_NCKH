#!/usr/bin/env python3
"""
FireWatch read-only dataset audit v2.
- Reads video files and JSON manifests; never modifies project data.
- Computes SHA-256, probes stream metadata/frame count, and runs full FFmpeg decode.
- Writes a JSONL checkpoint and CSV/JSON summary after EACH video.
- Resumes completed videos when rerun with the same --output directory.
- Does not use OpenCV sequential decoding: the previous implementation could hang
  inside cap.read() without a safe in-process timeout.
- Technical audit only: it cannot certify human labels, GT, exposure acceptance,
  or Scientific Gate eligibility.
Requires ffmpeg and ffprobe on PATH.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import logging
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
        def as_text(value: Any) -> str:
            if value is None:
                return ""
            return value.decode("utf-8", "replace") if isinstance(value, bytes) else str(value)
        return None, as_text(exc.stdout), as_text(exc.stderr) + f"\nTIMEOUT after {timeout}s"
    except Exception as exc:
        return None, "", f"{type(exc).__name__}: {exc}"

def sha256_file(path: Path, chunk_size: int = 8 * 1024 * 1024) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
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
                    for key in {x.lower() for x in (vid, filename, Path(rel).name) if x}:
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
            "-show_entries", "format=duration,size", "-count_frames", "-of", "json", str(path)]
    rc, out, err = run_cmd(args, timeout)
    result: dict[str, Any] = {"ffprobe_exit_code": rc, "ffprobe_error": err.strip()}
    if rc == 0:
        try:
            data = json.loads(out)
            streams = data.get("streams") or []
            s = streams[0] if streams else {}
            fmt = data.get("format") or {}
            result.update({
                "codec": s.get("codec_name"), "width": s.get("width"), "height": s.get("height"),
                "r_frame_rate": s.get("r_frame_rate"), "avg_frame_rate": s.get("avg_frame_rate"),
                "metadata_nb_frames": s.get("nb_frames"), "ffprobe_counted_frames": s.get("nb_read_frames"),
                "stream_duration_seconds": s.get("duration"),
                "container_duration_seconds": fmt.get("duration"), "reported_size_bytes": fmt.get("size"),
            })
        except Exception as exc:
            result["ffprobe_parse_error"] = f"{type(exc).__name__}: {exc}"
    return result

def ffmpeg_full_decode(path: Path, timeout: int) -> dict[str, Any]:
    args = ["ffmpeg", "-hide_banner", "-nostats", "-v", "error", "-i", str(path),
            "-map", "0:v:0", "-f", "null", "-"]
    rc, _, err = run_cmd(args, timeout)
    return {"ffmpeg_decode_exit_code": rc,
            "ffmpeg_decode_error_lines": len([x for x in err.splitlines() if x.strip()]),
            "ffmpeg_decode_stderr": err.strip()[:12000]}

def as_int(value: Any) -> int | None:
    try:
        if value in (None, "", "N/A"):
            return None
        return int(value)
    except (TypeError, ValueError):
        return None

def classify(row: dict[str, Any]) -> str:
    if row.get("sha256_error"):
        return "SHA256_READ_ERROR"
    if row.get("ffprobe_exit_code") is None:
        return "FFPROBE_TIMEOUT_OR_TOOL_ERROR"
    if row.get("ffprobe_exit_code") != 0:
        return "PROBE_FAILED"
    if row.get("ffmpeg_decode_exit_code") is None:
        return "FFMPEG_TIMEOUT_OR_TOOL_ERROR"
    if row.get("ffmpeg_decode_exit_code") != 0:
        return "DECODE_ERROR_OR_TRUNCATED"
    meta, counted = as_int(row.get("metadata_nb_frames")), as_int(row.get("ffprobe_counted_frames"))
    if meta is not None and counted is not None and meta != counted:
        return "FRAME_COUNT_MISMATCH_NEEDS_REVIEW"
    if counted is None:
        return "DECODE_OK_FRAME_COUNT_UNAVAILABLE"
    return "FFMPEG_DECODE_OK_HUMAN_REVIEW_REQUIRED"

def write_csv(rows: list[dict[str, Any]], path: Path) -> None:
    if not rows:
        return
    columns = sorted({k for r in rows for k in r.keys()})
    tmp = path.with_suffix(".csv.tmp")
    with tmp.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    tmp.replace(path)

def write_summary(root: Path, outdir: Path, rows: list[dict[str, Any]],
                  manifests: list[str], total: int, complete: bool) -> dict[str, Any]:
    counts: dict[str, int] = {}
    for r in rows:
        status = str(r.get("technical_status", "UNKNOWN"))
        counts[status] = counts.get(status, 0) + 1
    summary = {
        "project_root": str(root), "generated_at_local": time.strftime("%Y-%m-%d %H:%M:%S"),
        "video_files_discovered": total, "video_records_completed": len(rows),
        "audit_complete": complete, "manifest_files": manifests,
        "technical_status_counts": counts,
        "sha256_mismatch_count": sum(1 for r in rows if r.get("sha256_match") is False),
        "unmapped_video_count": sum(1 for r in rows if not r.get("video_id") and not r.get("manifest_sha256")),
        "human_review_pending_count": sum(1 for r in rows if str(r.get("human_review_status", "")).upper() not in {"VERIFIED", "ACCEPTED"}),
        "accepted_negative_exposure_seconds": 0, "gate_eligible": False,
        "limitations": [
            "No OpenCV sequential read is performed; this avoids an unbounded cap.read() hang.",
            "FFmpeg decode success is technical evidence, not human confirmation that a video is negative.",
            "Frame-count mismatch requires investigation; decode success does not prove NORMAL_EOF by itself.",
            "No GT labels, split membership, reviewer signatures, or Scientific Gate state are changed.",
            "All negative exposure remains unaccepted until provenance and human-review requirements are independently met."
        ],
        "output_files": [str(outdir / "dataset_audit.csv"), str(outdir / "dataset_audit_summary.json"),
                         str(outdir / "dataset_audit_checkpoint.jsonl"), str(outdir / "dataset_audit.log")]
    }
    tmp = outdir / "dataset_audit_summary.json.tmp"
    tmp.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(outdir / "dataset_audit_summary.json")
    return summary

def main() -> int:
    ap = argparse.ArgumentParser(description="Read-only FireWatch dataset audit v2")
    ap.add_argument("--root", default=".")
    ap.add_argument("--output", default="", help="Output folder; reuse same folder to resume")
    ap.add_argument("--timeout", type=int, default=1800, help="Timeout per FFprobe/FFmpeg operation")
    args = ap.parse_args()
    root = Path(args.root).expanduser().resolve()
    if not root.is_dir():
        print(f"ERROR: project root not found: {root}", file=sys.stderr); return 2
    outdir = Path(args.output).expanduser().resolve() if args.output else (
        Path(tempfile.gettempdir()) / f"firewatch_dataset_audit_v2_{time.strftime('%Y%m%d_%H%M%S')}")
    outdir.mkdir(parents=True, exist_ok=True)
    log_path = outdir / "dataset_audit.log"
    logging.basicConfig(filename=log_path, level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s")
    ffmpeg_path, ffprobe_path = shutil.which("ffmpeg"), shutil.which("ffprobe")
    print(f"Project root: {root}\nOutput: {outdir}")
    print(f"ffmpeg: {ffmpeg_path or 'NOT FOUND'} | ffprobe: {ffprobe_path or 'NOT FOUND'}")
    if not ffmpeg_path or not ffprobe_path:
        print("ERROR: ffmpeg and ffprobe must be on PATH."); return 3

    manifest_index, manifests = load_manifests(root)
    files: list[Path] = []
    for folder_name in SCAN_DIRS:
        folder = root / folder_name
        if folder.exists():
            files.extend(x.resolve() for x in folder.rglob("*")
                         if x.is_file() and x.suffix.lower() in VIDEO_EXTS)
    files = sorted(set(files), key=lambda x: str(x).lower())
    print(f"Manifests found: {len(manifests)} | Video files found: {len(files)}")

    checkpoint = outdir / "dataset_audit_checkpoint.jsonl"
    rows_by_path: dict[str, dict[str, Any]] = {}
    if checkpoint.exists():
        for line in checkpoint.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line); rows_by_path[r["video_path"]] = r
            except Exception:
                continue
    pending = [p for p in files if str(p) not in rows_by_path]
    print(f"Completed checkpoints: {len(rows_by_path)} | Remaining: {len(pending)}")
    logging.info("root=%s manifests=%s videos=%d completed=%d", root, manifests, len(files), len(rows_by_path))

    for i, path in enumerate(pending, 1):
        rel = str(path.relative_to(root)) if path.is_relative_to(root) else str(path)
        print(f"[{i}/{len(pending)}] {rel}", flush=True)
        m = lookup_manifest(manifest_index, path)
        row: dict[str, Any] = {
            "video_path": str(path), "relative_path": rel, "filename": path.name,
            "video_id": m.get("video_id") or m.get("id"), "file_size_bytes": path.stat().st_size,
            "manifest_path": m.get("_manifest_path"), "manifest_sha256": m.get("sha256"),
            "manifest_status": m.get("status"), "manifest_decode_status": m.get("decode_status"),
            "human_review_status": m.get("human_review_status"),
            "manifest_duration_seconds": m.get("duration_seconds"),
        }
        started = time.monotonic()
        try:
            row["sha256"] = sha256_file(path)
            row["sha256_match"] = (row["sha256"].lower() == str(m.get("sha256", "")).lower()) if m.get("sha256") else "NO_MANIFEST_HASH"
        except Exception as exc:
            row["sha256_error"] = f"{type(exc).__name__}: {exc}"
        row.update(probe_video(path, args.timeout))
        row.update(ffmpeg_full_decode(path, args.timeout))
        row["opencv_status"] = "NOT_RUN_BY_DESIGN"
        row["elapsed_seconds"] = round(time.monotonic() - started, 3)
        row["technical_status"] = classify(row)
        row["accepted_negative_exposure_seconds"] = 0
        row["accepted_positive_gt"] = False

        # Append durable checkpoint before updating presentation reports.
        with checkpoint.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
        rows_by_path[str(path)] = row
        rows = list(rows_by_path.values())
        write_csv(rows, outdir / "dataset_audit.csv")
        write_summary(root, outdir, rows, manifests, len(files), False)
        logging.info("completed=%d/%d video=%s status=%s elapsed=%.3f",
                     len(rows), len(files), rel, row["technical_status"], row["elapsed_seconds"])
        print(f"    {row['technical_status']} | {row['elapsed_seconds']}s", flush=True)

    rows = list(rows_by_path.values())
    summary = write_summary(root, outdir, rows, manifests, len(files), len(rows) == len(files))
    print("\nAUDIT COMPLETE" if summary["audit_complete"] else "\nAUDIT PARTIAL")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["audit_complete"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
