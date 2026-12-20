"""Prepare human signing bytes and verify pairs into quarantine, never into Gate."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from ground_truth_studio.v6_review_staging import signed_bytes, verify_pair


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prepare = commands.add_parser("prepare")
    prepare.add_argument("statement", type=Path)
    prepare.add_argument("trusted_policy_sha256")
    prepare.add_argument("output", type=Path)
    check = commands.add_parser("verify")
    for field in ("first", "first_signature", "second", "second_signature", "policy", "heads", "output"):
        check.add_argument(field, type=Path)
    check.add_argument("trusted_policy_sha256")
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            output = signed_bytes(json.loads(args.statement.read_bytes()), args.trusted_policy_sha256)
        else:
            heads = {}
            for row in json.loads(args.heads.read_bytes()):
                key = (row["video_id"], row["slot"])
                if key in heads:
                    raise ValueError("Duplicate authoritative head")
                heads[key] = (row["review_id"], row["revision"])
            receipt = verify_pair(
                json.loads(args.first.read_bytes()), args.first_signature.read_bytes(),
                json.loads(args.second.read_bytes()), args.second_signature.read_bytes(),
                policy=json.loads(args.policy.read_bytes()), trusted_policy_sha256=args.trusted_policy_sha256,
                current_heads=heads,
            )
            output = (json.dumps(receipt, indent=2) + "\n").encode("utf-8")
        with args.output.open("xb") as stream:
            stream.write(output)
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.exit(1, f"Review staging blocked: {error}\n")


if __name__ == "__main__":
    main()
