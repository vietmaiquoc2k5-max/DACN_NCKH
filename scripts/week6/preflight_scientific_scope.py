"""Inspect an unsigned Validation scope against independently supplied input pins."""
import argparse
import json
from fractions import Fraction
from pathlib import Path

from src.scientific_gate_scope import EVENTS, SCOPE_SCHEMA, digest_file, pinned_json, timeline, windows
from src.official_event_evidence import EVIDENCE_SCOPE, POLICY_ARTIFACT, SLOTS, verify_policy
from src.trust_verifier import TrustVerifier


ARTIFACTS = {"dataset_manifest", "experiment_config", "checkpoint:m0", "checkpoint:strategy_c"}


def inspect(scope, inputs, canonical, root, root_pin):
    verifier = TrustVerifier(root, production_mode=True)
    findings = []

    def record(field, valid, reason, **evidence):
        findings.append({"field": field, "status": "VALID" if valid else "BLOCKED",
                         "reason": None if valid else reason, **evidence})

    record("trust_root", verifier.is_provisioned, "TRUST_ROOT_NOT_PROVISIONED", sha256=root_pin)
    record("scope", scope.get("schema") in {SCOPE_SCHEMA, EVIDENCE_SCOPE} and scope.get("split") == "validation"
           and scope.get("trust_root_sha256") == root_pin, "SCOPE_OR_ROOT_MISMATCH")
    events, negative, media, artifacts = (scope[key] for key in
                                         ("positive_events", "negative_cohort", "media", "artifacts"))
    record("positive_events", set(events) == EVENTS, "EXACT_EVENT_SET_REQUIRED")
    record("artifacts", ARTIFACTS <= set(artifacts), "REQUIRED_ARTIFACTS_MISSING",
           missing=sorted(ARTIFACTS - set(artifacts)))
    positive_videos = {event["video_id"] for event in events.values()}
    record("media", set(media) == positive_videos | set(negative)
           and not positive_videos & set(negative) and set(canonical) == set(media),
           "CANONICAL_OR_MEDIA_SET_MISMATCH")
    expected = dict(artifacts)
    for video, entry in media.items():
        expected[f"source:{video}"] = entry["source_sha256"]
        expected[f"timeline:{video}"] = entry["timeline_sha256"]
    record("input_paths", set(expected) == set(inputs), "EXACT_INPUT_SET_REQUIRED",
           missing=sorted(set(expected) - set(inputs)), extra=sorted(set(inputs) - set(expected)))
    for name, pin in sorted(expected.items()):
        try:
            actual = digest_file(inputs[name])
        except (KeyError, OSError, TypeError):
            actual = None
        record(name, actual is not None and actual == pin, "ARTIFACT_MISSING_OR_PIN_MISMATCH",
               expected_sha256=pin, actual_sha256=actual)
    official = {event for event, info in events.items()
                if "official_evidence_sha256" in info or "official_statement_sha256" in info}
    if official or scope.get("schema") == EVIDENCE_SCOPE:
        try:
            policy = verify_policy(verifier, pinned_json(inputs[POLICY_ARTIFACT], artifacts[POLICY_ARTIFACT],
                                   "OFFICIAL_EVENT_POLICY_PIN_MISMATCH"), root_pin)
            if (scope.get("schema") != EVIDENCE_SCOPE or not official
                    or not official <= set(policy["event_adjudicators"])
                    or any(set(events[event]["official_statement_sha256"]) != set(SLOTS)
                           for event in official)):
                raise ValueError("OFFICIAL_EVENT_POLICY_SCOPE_MISMATCH")
        except (KeyError, OSError, TypeError, ValueError) as error:
            record("official_event_policy", False, str(error))
        else:
            record("official_event_policy", True, None)

    clocks = {}
    for video, entry in sorted(media.items()):
        try:
            receipt = canonical[video]
            result = verifier.verify_canonical_source_receipt(
                receipt, expected_video_id=video, expected_source_sha256=entry["source_sha256"])
            if not result.valid:
                raise ValueError(result.code)
            payload = receipt["payload"]
            if (payload.get("split"), payload.get("privacy_cleared"), payload.get("timeline_sha256")) != (
                    "validation", True, entry["timeline_sha256"]):
                raise ValueError("CANONICAL_TIMELINE_OR_PRIVACY_UNVERIFIED")
            if digest_file(inputs[f"source:{video}"]) != entry["source_sha256"]:
                raise ValueError("CANONICAL_SOURCE_PIN_MISMATCH")
            clocks[video] = timeline(inputs[f"timeline:{video}"], entry["timeline_sha256"], entry["source_sha256"])
        except (KeyError, OSError, TypeError, ValueError) as error:
            record(f"canonical:{video}", False, str(error))
        else:
            record(f"canonical:{video}", True, None)
    for event_id, event in sorted(events.items()):
        try:
            expected_video, _, label = event_id.removeprefix("VAL_").rpartition("_")
            if event_id not in EVENTS or event["video_id"] != expected_video:
                raise ValueError("EVENT_VIDEO_MISMATCH")
            if event["label"] != label:
                raise ValueError("EVENT_LABEL_MISMATCH")
            windows(event["intervals_pts"], clocks[event["video_id"]])
        except (KeyError, TypeError, ValueError) as error:
            record(event_id, False, str(error))
        else:
            record(event_id, True, None)

    groups = set()
    sources = {media[video]["source_sha256"] for video in positive_videos if video in media}
    exposure = Fraction()
    for video, entry in sorted(negative.items()):
        try:
            group = entry["physical_source_group"]
            source = media[video]["source_sha256"]
            if (not isinstance(group, str) or not group.strip() or group in groups or source in sources
                    or entry.get("split_isolated") is not True):
                raise ValueError("NEGATIVE_OVERLAP_OR_SPLIT_UNVERIFIED")
            clock = clocks[video]
            merged = windows(entry["eligible_windows_pts"], clock)
        except (KeyError, TypeError, ValueError) as error:
            record(f"negative:{video}", False, str(error))
            continue
        groups.add(group)
        sources.add(source)
        seconds = sum((end - start) * clock[2] for start, end in merged)
        exposure += seconds
        record(f"negative:{video}", True, None, candidate_seconds=str(seconds))
    record("candidate_exposure", exposure >= 18000, "CANDIDATE_EXPOSURE_BELOW_18000",
           candidate_seconds=str(exposure))
    return findings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("scope", "scope-sha256", "operator-inputs", "operator-inputs-sha256", "trust-root", "root-sha256"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    try:
        scope = pinned_json(args.scope, args.scope_sha256, "UNSIGNED_SCOPE_PIN_MISMATCH")
        operator = pinned_json(args.operator_inputs, args.operator_inputs_sha256, "OPERATOR_INPUT_PIN_MISMATCH")
        root = pinned_json(args.trust_root, args.root_sha256, "TRUST_ROOT_PIN_MISMATCH")
        canonical = {video: pinned_json(item["path"], item["sha256"], "CANONICAL_RECEIPT_PIN_MISMATCH")
                     for video, item in operator["canonical_receipts"].items()}
        findings = inspect(scope, operator["artifact_paths"], canonical, root, args.root_sha256)
    except (AttributeError, KeyError, OSError, TypeError, ValueError) as error:
        findings = [{"field": "input", "status": "BLOCKED", "reason": str(error)}]
    blocked = any(row["status"] == "BLOCKED" for row in findings)
    print(json.dumps({
        "status": "BLOCKED" if blocked else "STRUCTURAL_PREFLIGHT_COMPLETE",
        "authorizes_owner_signature": False,
        "scope_sha256": args.scope_sha256,
        "operator_inputs_sha256": args.operator_inputs_sha256,
        "required_independent_checks": [
            "reviewer identity, locked review origin and agreement or adjudication",
            "documented rights, unique physical source groups and split membership",
            "dataset and experiment approval and checkpoint training provenance",
        ],
        "findings": findings,
    }, indent=2))
    return 2 if blocked else 0


if __name__ == "__main__":
    raise SystemExit(main())
