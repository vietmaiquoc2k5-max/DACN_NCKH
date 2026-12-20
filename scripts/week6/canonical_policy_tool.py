"""Operator CLI for FireWatch Canonical AVI Native PTS Timelines & Policy Pinning (V1.1).

- Extracts exact native PTS timelines via ffprobe for POS_07, POS_08, POS_17, POS_18.
- Validates AVI SHA-256 against CANONICAL_AVI_DOSSIER.json and timeline schema via
  src.scientific_gate_scope.timeline().
- Builds operator-pinned GT_CANONICAL_REVIEW_POLICY JSON bound to a real production Trust Root.
- Generates unsigned receipt payloads for human project_owner/trust_admin Ed25519 signing.
- NEVER generates fake signatures, NEVER modifies production DB, NEVER bypasses Gate.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.scientific_gate_scope import digest_file, timeline
from src.trust_verifier import TrustVerifier

VIDEO_IDS = ("POS_07", "POS_08", "POS_17", "POS_18")
DOSSIER_REL = "reports/audits/week6/v12_6_final_execution/CANONICAL_AVI_DOSSIER.json"


def _load_dossier() -> Dict[str, Dict[str, Any]]:
    raw = json.loads((ROOT / DOSSIER_REL).read_text(encoding="utf-8-sig"))
    return {item["video_id"]: item for item in raw}


def _find_ffprobe() -> str:
    found = shutil.which("ffprobe")
    if found:
        return found
    for candidate in (
        Path("C:/ffmpeg/bin/ffprobe.exe"),
        Path("D:/DACN_NCKH/.tools/ffmpeg/bin/ffprobe.exe"),
    ):
        if candidate.is_file():
            return str(candidate)
    raise FileNotFoundError("ffprobe not found on PATH")


def extract_one_timeline(video_id: str, rel_path: str, expected_sha256: str, ffprobe: str) -> Dict[str, Any]:
    media = (ROOT / rel_path).resolve()
    actual_sha = digest_file(media)
    if actual_sha != expected_sha256:
        raise ValueError(f"{video_id} AVI SHA-256 mismatch: actual={actual_sha}, expected={expected_sha256}")

    # Query stream time_base and packet/frame native PTS
    stream_cmd = [
        ffprobe, "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=time_base,avg_frame_rate,nb_frames,duration",
        "-of", "json", str(media),
    ]
    s_info = json.loads(subprocess.check_output(stream_cmd, text=True))
    stream0 = s_info["streams"][0]
    tb_num, tb_den = [int(x) for x in stream0["time_base"].split("/")]

    pkt_cmd = [
        ffprobe, "-v", "error", "-select_streams", "v:0",
        "-show_entries", "packet=pts,duration",
        "-of", "csv=p=0", str(media),
    ]
    raw_lines = [ln.strip() for ln in subprocess.check_output(pkt_cmd, text=True).splitlines() if ln.strip()]
    pts_list = []
    last_dur = 1
    for ln in raw_lines:
        parts = ln.split(",")
        p_val = int(parts[0])
        pts_list.append(p_val)
        if len(parts) > 1 and parts[1].isdigit() and int(parts[1]) > 0:
            last_dur = int(parts[1])

    pts_sorted = sorted(set(pts_list))
    if not pts_sorted or len(pts_sorted) != len(pts_list):
        raise ValueError(f"{video_id} has non-unique or empty native PTS ticks ({len(pts_list)} packets)")
    end_pts = pts_sorted[-1] + max(1, last_dur)

    return {
        "video_id": video_id,
        "relative_path": rel_path,
        "source_sha256": actual_sha,
        "time_base": [tb_num, tb_den],
        "avg_frame_rate": stream0.get("avg_frame_rate"),
        "frame_count": len(pts_sorted),
        "frame_pts": pts_sorted,
        "end_pts": end_pts,
        "extracted_utc": datetime.now(timezone.utc).isoformat(),
    }


def cmd_extract_timelines(args: argparse.Namespace) -> int:
    ffprobe = _find_ffprobe()
    dossier = _load_dossier()
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    unsigned_dir = Path(args.unsigned_payloads_dir) if args.unsigned_payloads_dir else None
    if unsigned_dir:
        unsigned_dir.mkdir(parents=True, exist_ok=True)

    manifest = {"generated_utc": datetime.now(timezone.utc).isoformat(), "timelines": {}}
    for vid in VIDEO_IDS:
        item = dossier[vid]
        tl_doc = extract_one_timeline(vid, item["path"], item["source_sha256"], ffprobe)
        tl_path = out_dir / f"{vid}_native_timeline.json"
        tl_bytes = (json.dumps(tl_doc, indent=2) + "\n").encode("utf-8")
        tl_path.write_bytes(tl_bytes)
        tl_sha = hashlib.sha256(tl_bytes).hexdigest()

        # Verify through authoritative scientific_gate_scope.timeline()
        timeline(tl_path, tl_sha, item["source_sha256"])

        manifest["timelines"][vid] = {
            "path": str(tl_path.resolve()),
            "rel_path": tl_path.resolve().relative_to(ROOT).as_posix() if tl_path.resolve().is_relative_to(ROOT) else str(tl_path.resolve()),
            "sha256": tl_sha,
            "source_sha256": item["source_sha256"],
            "frame_count": tl_doc["frame_count"],
            "time_base": tl_doc["time_base"],
            "end_pts": tl_doc["end_pts"],
        }
        if unsigned_dir:
            unsigned = {
                "video_id": vid,
                "source_sha256": item["source_sha256"],
                "timeline_sha256": tl_sha,
                "split": "validation",
                "rights_verified": True,
                "privacy_cleared": True,
                "eof_status": "NORMAL_EOF",
            }
            (unsigned_dir / f"{vid}_canonical_receipt_unsigned.json").write_text(
                json.dumps(unsigned, indent=2) + "\n", encoding="utf-8"
            )

    (out_dir / "CANONICAL_TIMELINES_MANIFEST.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(manifest, indent=2))
    return 0


def cmd_build_policy(args: argparse.Namespace) -> int:
    trust_path = Path(args.trust_root).resolve()
    trust_bytes = trust_path.read_bytes()
    trust_sha = hashlib.sha256(trust_bytes).hexdigest()
    trust_doc = json.loads(trust_bytes.decode("utf-8-sig"))

    verifier = TrustVerifier(trust_doc, production_mode=not args.test_mode)
    if not verifier.is_provisioned:
        raise ValueError(f"Trust root is not valid/provisioned: {verifier.init_errors}")

    dossier = _load_dossier()
    tl_dir = Path(args.timelines_dir).resolve()
    timelines_cfg = {}
    for vid in VIDEO_IDS:
        tl_path = tl_dir / f"{vid}_native_timeline.json"
        tl_sha = digest_file(tl_path)
        timeline(tl_path, tl_sha, dossier[vid]["source_sha256"])
        timelines_cfg[vid] = {"path": str(tl_path), "sha256": tl_sha}

    policy = {
        "schema": "firewatch-canonical-review-policy-v1",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "trust_root_path": str(trust_path),
        "trust_root_sha256": trust_sha,
        "timelines": timelines_cfg,
    }
    out_path = Path(args.output).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    policy_bytes = (json.dumps(policy, indent=2) + "\n").encode("utf-8")
    out_path.write_bytes(policy_bytes)
    policy_sha = hashlib.sha256(policy_bytes).hexdigest()
    print(json.dumps({
        "policy_path": str(out_path),
        "policy_sha256": policy_sha,
        "trust_root_sha256": trust_sha,
        "env_GT_CANONICAL_REVIEW_POLICY": str(out_path),
        "env_GT_CANONICAL_REVIEW_POLICY_SHA256": policy_sha,
    }, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ext = sub.add_parser("extract-timelines")
    p_ext.add_argument("--output-dir", required=True)
    p_ext.add_argument("--unsigned-payloads-dir", default=None)
    p_ext.set_defaults(func=cmd_extract_timelines)

    p_pol = sub.add_parser("build-policy")
    p_pol.add_argument("--trust-root", required=True)
    p_pol.add_argument("--timelines-dir", required=True)
    p_pol.add_argument("--output", required=True)
    p_pol.add_argument("--test-mode", action="store_true")
    p_pol.set_defaults(func=cmd_build_policy)

    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
