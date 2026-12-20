"""Run beside reviewer.py in the verified V15.9 portable reviewer directory."""
import argparse
import getpass
import json
import sys
import warnings
from argparse import Namespace
from pathlib import Path


def run_batch(document, shared, actor, portable, sign):
    portable.check(document.get("actor") == actor, "Batch actor does not match this reviewer package")
    entries = document["entries"]
    portable.check(isinstance(entries, list) and entries, "Empty batch")
    planned = []
    outputs = set()
    subjects = set()
    for row in entries:
        args = Namespace(**shared, **{key: row[key] for key in (
            "statement", "statement_sha256", "timeline", "event_id", "review_event_id", "out",
        )})
        output = Path(args.out).resolve()
        portable.check(output.parent.is_dir() and not Path(args.out).is_symlink(), "Invalid receipt output")
        role, payload = portable.expected_payload(args, actor)
        expected = {key: row[key] for key in ("video_id", "review_id", "revision", "source_sha256", "intervals_pts")}
        portable.check(type(row["revision"]) is int
                       and all(payload.get(key) == value for key, value in expected.items()),
                       "Batch evidence does not match the locked statement")
        subject = (payload["video_id"], payload["event_id"])
        portable.check(subject not in subjects and output not in outputs, "Duplicate batch subject or output")
        subjects.add(subject)
        outputs.add(output)
        if output.exists():
            portable.verify_receipt(args, portable.read(output), actor)
        planned.append((args, output, role, payload))
    for args, output, role, payload in planned:
        if output.exists():
            portable.verify_receipt(args, portable.read(output), actor)
            print(f"Existing valid receipt preserved for {payload['video_id']} / {payload['event_id']}")
            continue
        _, checked = portable.expected_payload(args, actor)
        portable.check(checked == payload, "Batch payload changed after preflight")
        print(json.dumps({"actor": actor, "role": role, "payload": payload}, indent=2, ensure_ascii=True))
        sign(args, actor)
        portable.verify_receipt(args, portable.read(output), actor)


def main():
    import portable_common
    import reviewer

    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("batch", "batch-sha256", "root", "root-sha256", "scope", "scope-sha256"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--usb-root")
    args = parser.parse_args()
    if not sys.stdin.isatty() or not sys.stderr.isatty():
        parser.error("Use an interactive terminal. Passphrases cannot be piped.")
    warnings.simplefilter("error", getpass.GetPassWarning)
    actor = Path(reviewer.__file__).with_name("ACTOR.txt").read_text("ascii").strip()
    portable_common.check(actor in portable_common.REVIEWERS, "Invalid reviewer package")
    from src.scientific_gate_scope import pinned_json

    document = pinned_json(args.batch, args.batch_sha256, "BATCH_PIN_MISMATCH")
    shared = {name: getattr(args, name) for name in ("root", "root_sha256", "scope", "scope_sha256", "usb_root")}
    run_batch(document, shared, actor, portable_common, reviewer.sign)


if __name__ == "__main__":
    main()
