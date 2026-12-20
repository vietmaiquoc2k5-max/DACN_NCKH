"""Stage evidence for a negative candidate without altering Studio or the Gate."""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import date
from pathlib import Path

from ground_truth_studio.config import Settings
from scripts.week6.controlled_remediation_v9 import confined_file, digest, json_file
from src.video_audit_v2 import audit_video


def classify_candidate(metadata, source_sha256, known, decode_status):
    blockers = []
    for key in ("acquisition_reference", "rights_reference", "source_group"):
        if not str(metadata.get(key) or "").strip():
            blockers.append(f"MISSING_{key.upper()}")
    try:
        date.fromisoformat(str(metadata.get("acquired_on", "")))
    except ValueError:
        blockers.append("MISSING_OR_INVALID_ACQUISITION_DATE")
    if not known or any(not row.get("sha256") or not row.get("source_group") or
                        row.get("split") not in {"train", "val", "test"} for row in known):
        blockers.append("SOURCE_REGISTRY_INCOMPLETE")
    for row in known:
        if row.get("sha256") == source_sha256 or (
            metadata.get("source_group") and row.get("source_group") == metadata["source_group"]
        ):
            blockers.append("TRAIN_TEST_OVERLAP" if row.get("split") in {"train", "test"}
                            else "DUPLICATE_SOURCE")
    if decode_status != "NORMAL_EOF":
        blockers.append("STRICT_EOF_NOT_VERIFIED")
    return {
        "candidate_id": f"HELDOUT_{source_sha256}",
        "proposed_split": "val",
        "source_sha256": source_sha256,
        "status": "QUARANTINED" if blockers else "PENDING_SOURCE_APPROVAL",
        "blockers": sorted(set(blockers)),
        "rights_status": "OWNER_VERIFICATION_REQUIRED",
        "independent_review_status": "NOT_AUTHORIZED",
        "official_admissible_seconds": 0,
    }


def intake(root, relative, metadata, registry, output, ffmpeg, ffprobe, timeout, *, expected_sha=None):
    root = root.resolve(strict=True)
    source = confined_file(root, relative)
    if output.is_symlink() or output.resolve().is_relative_to(root):
        raise ValueError("Evidence output must be outside the staged sources")
    output = output.resolve()
    sha = digest(source)
    if expected_sha is not None and sha != expected_sha:
        raise ValueError("Source changed after duplicate checks")
    output.mkdir(parents=False, exist_ok=False)
    record = audit_video({"video_id": f"HELDOUT_{sha}", "relative_path": relative, "sha256":sha},
                         root, output / "decode", ffmpeg, ffprobe, timeout)
    receipt = classify_candidate(metadata, sha, registry, record["decode_status"])
    receipt.update({"source_bytes":record["file_size_bytes"], "decode_status":record["decode_status"],
                    "claimed_source_group":metadata.get("source_group"),
                    "decode_record_sha256":digest(output / "decode" / "record.json")})
    json_file(output / "intake_receipt.json", receipt)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--incoming", type=Path, required=True)
    parser.add_argument("--video", required=True, help="Path relative to the incoming directory")
    parser.add_argument("--metadata", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--registry-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--timeout", type=int, default=1800)
    args = parser.parse_args()
    if args.timeout <= 0 or digest(args.registry) != args.registry_sha256:
        parser.error("Invalid timeout or registry SHA-256 mismatch")
    registry_bytes = args.registry.read_bytes()
    if hashlib.sha256(registry_bytes).hexdigest() != args.registry_sha256:
        parser.error("Registry changed before read")
    known = json.loads(registry_bytes)
    if not isinstance(known, list) or any(not isinstance(row, dict) for row in known):
        parser.error("Registry must contain a list of source records")
    metadata = json.loads(args.metadata.read_text(encoding="utf-8"))
    if not isinstance(metadata, dict):
        parser.error("Metadata must be an object")
    settings = Settings.load()
    if not settings.ffmpeg or not settings.ffprobe:
        parser.error("Strict FFmpeg and FFprobe binaries are required")
    receipt = intake(args.incoming, args.video, metadata, known, args.output,
                     settings.ffmpeg, settings.ffprobe, args.timeout)
    print(json.dumps(receipt, ensure_ascii=False))


if __name__ == "__main__":
    main()
