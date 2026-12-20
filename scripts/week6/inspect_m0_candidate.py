"""Inspect the pinned M0 candidates without modifying research or review data."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil
import subprocess


ROOT = Path(__file__).resolve().parents[2]
MANIFEST = "runs/week6_m0_error_catalog_20261206_ebf22804/human_review_manifest.csv"
MANIFEST_SHA256 = "f90ff33a6213c18e0bd84b1a457ad19ff38bc3e38331c17eac3ff4d49c66682d"
HOLD_LEDGER = ROOT / "reports/audits/week6/week6_closure_v5_20261211T082124Z/raw/catalog_pts_holds.csv"


def verified_file(relative: str, expected: str) -> Path:
    path = (ROOT / relative).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file():
        raise ValueError(f"Missing or out-of-root evidence: {relative}")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != expected:
        raise ValueError(f"Evidence checksum mismatch: {relative}")
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group(required=True)
    options.add_argument("--list", action="store_true", help="List pinned case IDs")
    options.add_argument("--case", help="Show evidence for one case ID")
    parser.add_argument("--play", action="store_true", help="Play the selected source context in ffplay")
    args = parser.parse_args()
    if args.play and not args.case:
        parser.error("--play requires --case")
    try:
        with verified_file(MANIFEST, MANIFEST_SHA256).open(encoding="utf-8-sig", newline="") as stream:
            cases = list(csv.DictReader(stream))
        with HOLD_LEDGER.open(encoding="utf-8-sig", newline="") as stream:
            holds = {row["case_id"] for row in csv.DictReader(stream)}
        if args.list:
            for row in cases:
                print(row["case_id"], row["video_id"], row["split_at_archive"],
                      "PTS_HOLD" if row["case_id"] in holds else row["reviewer_status"])
            return 0
        matches = [row for row in cases if row["case_id"] == args.case]
        if len(matches) != 1:
            raise ValueError(f"Unknown or ambiguous case: {args.case}")
        row = matches[0]
        video = verified_file(row["source_video_path"], row["source_video_sha256"])
        verified_file(row["evidence_frame_path"], row["evidence_frame_sha256"])
        result = {key: row[key] for key in (
            "case_id", "video_id", "split_at_archive", "source_video_path", "source_video_sha256",
            "frame_index", "pts_seconds", "prediction", "peak_confidence", "ground_truth",
            "evidence_frame_path", "reviewer_status",
        )}
        result["pts_hold"] = args.case in holds
        result["test_use"] = "AUDIT_ONLY_NO_TUNING" if row["split_at_archive"] == "test" else None
        print(json.dumps(result, indent=2), flush=True)
        if args.play:
            player = shutil.which("ffplay")
            if not player:
                raise ValueError("ffplay is unavailable. Open the listed source in a local player.")
            start = max(0.0, float(row["pts_seconds"]) - 5.0)
            return subprocess.run([player, "-autoexit", "-ss", str(start), "-t", "10", str(video)],
                                  check=False).returncode
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
