"""Replay the 14 disputed PTS bindings locally, without changing any holds."""
import argparse
import csv
import hashlib
import json
import re
import subprocess
from functools import lru_cache
from pathlib import Path

import cv2

PIN = "2d96ab620cf0a417c5ee8ae928328d849b44223a"
BASE = "reports/audits/week6/final_blocker_closure_v5_20261217T062457Z"
CASES = (54, 37, 27, 51, 49, 39, 41, 33, 31, 57, 29, 48, 55, 56)


@lru_cache(maxsize=None)
def digest(path: Path) -> str:
    """Hash the original file once per run."""
    with path.open("rb") as stream:
        result = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            result.update(chunk)
        return result.hexdigest()


def replay(row: dict, root: Path) -> dict:
    """Compare native PTS, two luma planes and the archived JPEG digest."""
    path = root / row["source_path"]
    ticks = [row["archive_tick"], row["candidate_tick"]]
    index = row["ordinal"]
    source = digest(path)
    if source != row["source_sha256"]:
        raise ValueError("Source mismatch")
    start = str(row["seek_seconds"])
    probe = subprocess.run([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-read_intervals",
        start + "%+12", "-show_entries", "stream=time_base,start_pts:frame=pts",
        "-of", "json", str(path)
    ], timeout=60, check=True, capture_output=True)
    data = json.loads(probe.stdout)
    stream = data["streams"][0]
    observed = [f["pts"] for f in data["frames"] if f.get("pts") in ticks]
    native = subprocess.run([
        "ffmpeg", "-v", "info", "-nostdin", "-xerror", "-threads", "1",
        "-copyts", "-ss", start, "-i", str(path), "-map", "0:v:0", "-an",
        "-vf", f"select=eq(pts\\,{ticks[0]})+eq(pts\\,{ticks[1]}),showinfo",
        "-fps_mode", "passthrough", "-frames:v", "2", "-pix_fmt", "yuv420p",
        "-threads", "1", "-f", "rawvideo", "pipe:1"
    ], timeout=60, check=True, capture_output=True)
    decoded = [int(t) for t in re.findall(rb"\bn:\s*\d+\s+pts:\s*(-?\d+)", native.stderr)]
    size = row["width"] * row["height"]
    stride = size * 3 // 2
    planes = [hashlib.sha256(native.stdout[i:i+size]).hexdigest() for i in (0, stride)]
    reference = [row["cross_backend_luma"][str(i)]["opencv_sha"] for i in (index-1, index)]
    cap = cv2.VideoCapture(str(path), cv2.CAP_FFMPEG)
    try:
        if not cap.set(cv2.CAP_PROP_POS_FRAMES, index):
            raise ValueError("Seek failed")
        ok, image = cap.read()
        if not ok or cap.get(cv2.CAP_PROP_POS_FRAMES) != index + 1:
            raise ValueError("Frame ordinal mismatch")
        ok, jpg = cv2.imencode(".jpg", image)
        if not ok:
            raise ValueError("JPEG encoding failed")
        reproduced = hashlib.sha256(jpg.tobytes()).hexdigest()
    finally:
        cap.release()
    bound = (not probe.stderr and stream["time_base"] == row["time_base"]
             and ticks[1] - ticks[0] == stream["start_pts"]
             and observed == decoded == ticks and len(native.stdout) == 2 * stride
             and planes == reference and len(set(planes)) == 2
             and reproduced == row["archived_frame_sha256"])
    return dict(case_id=row["case_id"], source_sha256=source, frame_index=index,
                archive_tick=ticks[0], native_tick=ticks[1], time_base=stream["time_base"],
                stream_start=stream["start_pts"], ffprobe=observed, ffmpeg=decoded,
                jpeg_sha256=reproduced, archived_sha256=row["archived_frame_sha256"],
                luma_pair_matches=planes == reference, exact=bound, status="HOLD")


def main() -> int:
    """Write a fresh receipt, never a review decision."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    blob = subprocess.check_output(["git", "show", f"{PIN}:{BASE}/11_PTS_RECONCILIATION_RECEIPTS.json"])
    rows = {r["case_id"]: r for r in json.loads(blob)["receipts"]}
    results = [replay(rows[f"ERR_{i:03d}"], args.root) for i in CASES]
    with args.output.open("x", newline="", encoding="utf8") as output:
        writer = csv.DictWriter(output, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    return int(not all(r["exact"] for r in results))


if __name__ == "__main__":
    raise SystemExit(main())
