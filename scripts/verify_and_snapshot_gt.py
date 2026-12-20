"""Create a read-only review proposal. No canonical write or approval path."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check_receipt(path: Path | None, digest: str) -> bool:
    """Check structure and binding only. Human authentication is still required."""
    if path is None:
        return False
    try:
        receipt = json.loads(path.read_bytes())
    except (OSError, ValueError):
        return False
    if not isinstance(receipt, dict) or receipt.get("source_sha256") != digest:
        return False
    reviews = receipt.get("reviews")
    if not isinstance(reviews, list) or len(reviews) < 2:
        return False
    identities = set()
    for entry in reviews:
        if not isinstance(entry, dict) or entry.get("decision") != "approved":
            return False
        name = entry.get("reviewer_id")
        if not isinstance(name, str) or not name.strip():
            return False
        identities.add(name.strip().casefold())
    return len(identities) == len(reviews)


def create_candidate(source: Path, output_dir: Path, receipt: Path | None = None) -> Path:
    """Bind a pending queue to exact source bytes without copying reviewer identities."""
    raw = source.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    events = [json.loads(line) for line in raw.splitlines() if line.strip()]
    if not events or not all(isinstance(event, dict) for event in events):
        raise ValueError("Missing or malformed events")
    candidate = {
        "status": "PENDING_HUMAN_REVIEW",
        "source_sha256": digest,
        "receipt_structure_matches": check_receipt(receipt, digest),
        "events": [
            {
                "source_record": index,
                "video_id": event["video_id"],
                "label": event["label"],
                "start_sec": event["start_sec"],
                "end_sec": event["end_sec"],
                "review_status": "PENDING_HUMAN_REVIEW",
            }
            for index, event in enumerate(events, 1)
        ],
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / f"{digest}.candidate.json"
    with target.open("x", encoding="utf-8") as stream:
        json.dump(candidate, stream, indent=2, allow_nan=False)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", type=Path)
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    if args.output_dir is None:
        parser.error("GT_APPROVAL_REQUIRED: only pending proposals can be exported with --output-dir")
    print(create_candidate(ROOT / "data/ground_truth/events.jsonl", args.output_dir, args.receipt))
