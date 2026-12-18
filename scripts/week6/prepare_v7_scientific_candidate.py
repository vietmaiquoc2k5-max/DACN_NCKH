"""Build a reproducible, non-official negative review candidate from a pinned SQLite backup."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import NamedTemporaryFile

from ground_truth_studio.config import confined
from ground_truth_studio.integrity_service import sha256
from ground_truth_studio.models import compare_events, validate_events
from ground_truth_studio.v6_review_staging import canonical_bytes

SLOTS = ("annotator_01", "annotator_02")
SCHEMA = "firewatch-week6-v7-candidate-audit-v1"


def _locked_review(db, review, live_source_sha):
    if review is None:
        return None, ["MISSING_CURRENT_HEAD"]
    if review["status"] != "SUBMITTED":
        return None, ["CURRENT_HEAD_NOT_SUBMITTED"]
    payload = json.loads(review["payload"])
    source = json.loads(review["source"] or "{}")
    payload_sha = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
    audits = list(db.execute(
        "SELECT action,data FROM audit_log WHERE ref=? AND actor=? ORDER BY id",
        (review["id"], review["user_id"]),
    ))
    blockers = []
    audit_pin = {"revision": review["revision"], "payload_sha256": payload_sha}
    matching = [x for x in audits if x["action"] == "SUBMIT_REVIEW" and json.loads(x["data"]) == audit_pin]
    if len(matching) != 1 or not review["submitted_at"] or review["revision"] < 1:
        blockers.append("INVALID_LOCKED_PAYLOAD_AUDIT")
    if not live_source_sha or source.get("source_sha256") != live_source_sha:
        blockers.append("SOURCE_IDENTITY_MISMATCH")
    if review["role"] != review["slot"]:
        blockers.append("REVIEWER_ROLE_MISMATCH")
    round_action = "INDEPENDENT_REVIEW_ROUND_" + ("A" if review["slot"] == SLOTS[0] else "B")
    if not any(x["action"] == round_action for x in audits):
        blockers.append("MISSING_INDEPENDENT_ROUND_AUDIT")
    if not all(payload.get(k) is True for k in ("attest_full_view", "attest_independent")) or not payload.get("evidence_ref"):
        blockers.append("MISSING_REVIEW_ATTESTATION")
    facts = []
    native = True
    try:
        duration = source["duration"]
        for field in ("events", "uncertain_intervals"):
            events = payload[field]
            validate_events(events, duration, uncertain=field == "uncertain_intervals", submit=True)
            for event in events:
                if event["source_sha256"] != live_source_sha or event["frame_end"] >= source["frame_count"]:
                    raise ValueError("Interval source or range differs")
                native = native and event["timestamp_provenance"] == "SOURCE_PTS"
            facts.append(sorted((e["label"], e["start_sec"], e["end_sec"], e["frame_start"], e["frame_end"]) for e in events))
    except (KeyError, TypeError, ValueError):
        blockers.append("INVALID_INTERVAL_SOURCE_OR_RANGE")
    if not native:
        blockers.append("ESTIMATED_INTERVAL_PROVENANCE")
    decision = payload.get("decision")
    if decision not in {"VERIFIED_NEGATIVE", "CONTAINS_FIRE", "CONTAINS_SMOKE", "UNCERTAIN"}:
        blockers.append("INVALID_NEGATIVE_DECISION")
    elif decision == "VERIFIED_NEGATIVE" and (payload.get("events") or payload.get("uncertain_intervals")):
        blockers.append("NEGATIVE_DECISION_WITH_INTERVALS")
    elif decision.startswith("CONTAINS_") and decision[9:] not in {e.get("label") for e in payload.get("events", [])}:
        blockers.append("HAZARD_DECISION_WITHOUT_MATCHING_EVENT")
    return {"payload": payload, "facts": facts, "audit_sha256": payload_sha,
            "valid_locked_audit": len(matching) == 1}, blockers


def _comparison(first, second):
    if first is None or second is None:
        return None
    a, b = first["payload"], second["payload"]
    fields = ("decision", "lighting_label", "scene_context", "attest_full_view", "attest_independent")
    differences = [key for key in fields if a.get(key) != b.get(key)]
    events_a, events_b = a.get("events", []), b.get("events", [])
    uncertain_a, uncertain_b = a.get("uncertain_intervals", []), b.get("uncertain_intervals", [])
    if len(events_a) != len(events_b):
        differences.append("event_count")
    if first["facts"] != second["facts"]:
        differences.append("interval_or_native_frame")
    if uncertain_a or uncertain_b:
        differences.append("uncertain_intervals_present")
    matcher = None
    if len(first["facts"]) == len(second["facts"]) == 2:
        matcher = compare_events(events_a, events_b)["status"]
    return {"exact_observational_agreement": not differences and len(first["facts"]) == len(second["facts"]) == 2,
            "differences": differences, "existing_matcher_diagnostic": matcher}


def build_candidate(snapshot: Path, snapshot_pin: str, cohort: Path, cohort_pin: str,
                    repo: Path, extra_video_ids: tuple[str, ...] = ()) -> dict:
    """Read each row without authentication data or mutations; exclude all unpublished evidence."""
    sidecars = ("-wal", "-shm", "-journal")
    snapshot = snapshot.resolve()
    if any(Path(str(snapshot) + s).exists() for s in sidecars) or sha256(snapshot) != snapshot_pin:
        raise ValueError("Expected a standalone SQLite snapshot matching its pin")
    cohort_bytes = cohort.read_bytes()
    if hashlib.sha256(cohort_bytes).hexdigest() != cohort_pin:
        raise ValueError("Official cohort input differs from its pin")
    entries = list(csv.DictReader(io.StringIO(cohort_bytes.decode("utf-8-sig"))))
    official = {x["video_id"]: x["sha256_expected"] for x in entries}
    if not official or len(official) != len(entries):
        raise ValueError("Official cohort is empty or contains duplicate video IDs")
    records = []
    media_pins = {}
    with closing(sqlite3.connect(snapshot.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA query_only=ON")
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("SQLite snapshot failed integrity check")
        for video_id in sorted(set(official) | set(extra_video_ids)):
            catalog = db.execute("SELECT data FROM videos WHERE id=?", (video_id,)).fetchone()
            data = json.loads(catalog["data"]) if catalog else {}
            source = confined(repo, data["relative_path"]) if data else None
            source_sha = sha256(source) if source and source.is_file() else None
            if source_sha:
                media_pins[source] = source_sha
            heads = {r["slot"]: r for r in db.execute(
                """SELECT r.*, u.person_id, u.role, u.identity_ref
                   FROM review_heads h JOIN review_sessions r ON h.review_id=r.id
                   JOIN users u ON r.user_id=u.id
                   WHERE h.video_id=? AND h.slot=r.slot AND h.video_id=r.video_id""", (video_id,)
            )}
            a, b = (heads.get(slot) for slot in SLOTS)
            distinct = bool(a and b and a["user_id"] != b["user_id"] and a["person_id"] and b["person_id"]
                            and a["person_id"].strip().casefold() != b["person_id"].strip().casefold())
            first, first_blockers = _locked_review(db, a, source_sha)
            second, second_blockers = _locked_review(db, b, source_sha)
            comparison = _comparison(first, second)
            blockers = set(first_blockers + second_blockers)
            if video_id not in official:
                blockers.add("OUTSIDE_OFFICIAL_COHORT")
            if not source_sha or data.get("expected_sha256") != source_sha or (
                video_id in official and official[video_id] != source_sha
            ):
                blockers.add("CATALOG_OR_COHORT_SOURCE_MISMATCH")
            if not distinct:
                blockers.add("INDEPENDENT_PEOPLE_NOT_ESTABLISHED")
            if comparison and not comparison["exact_observational_agreement"]:
                blockers.add("DISAGREEMENT_REQUIRES_AUTHORIZED_ADJUDICATION")
            blockers.update(("APPROVED_BLIND_EVIDENCE_NOT_INGESTED", "SIGNED_TRUST_POLICY_NOT_INGESTED",
                             "APPROVED_TECHNICAL_AND_SPLIT_RECEIPTS_NOT_INGESTED",
                             "AUTHORIZED_PUBLICATION_REQUIRED"))
            records.append({
                "video_id": video_id, "official_cohort": video_id in official, "source_sha256": source_sha,
                "head_statuses": {slot: heads[slot]["status"] if slot in heads else None for slot in SLOTS},
                "head_revisions": {slot: heads[slot]["revision"] if slot in heads else None for slot in SLOTS},
                "payload_audit_hashes": {slot: v["audit_sha256"] if v else None for slot, v in zip(SLOTS, (first, second))},
                "locked_audits_valid": {slot: bool(v and v["valid_locked_audit"]) for slot, v in zip(SLOTS, (first, second))},
                "distinct_registry_people": distinct,
                "registry_identity_refs_present": bool(a and b and a["identity_ref"] and b["identity_ref"]),
                "adjudication_count": db.execute("SELECT COUNT(*) FROM adjudications WHERE video_id=?", (video_id,)).fetchone()[0],
                "comparison": comparison, "blocking_reasons": sorted(blockers), "scientifically_admissible_seconds": 0,
            })
    if sha256(snapshot) != snapshot_pin or any(Path(str(snapshot) + s).exists() for s in sidecars) or sha256(cohort) != cohort_pin:
        raise ValueError("Pinned inputs changed while building the candidate")
    for source, digest in media_pins.items():
        if sha256(source) != digest:
            raise ValueError("Media source changed while building the candidate")
    if sha256(snapshot) != snapshot_pin or any(Path(str(snapshot) + s).exists() for s in sidecars) or sha256(cohort) != cohort_pin:
        raise ValueError("Pinned inputs changed during source recheck")
    return {"schema": SCHEMA, "status": "BLOCKED", "official": False, "phase_3_eligible": False,
            "snapshot_sha256": snapshot_pin, "cohort_sha256": cohort_pin, "admissible_exposure_seconds": 0,
            "far_per_hour": None, "records": records}


def write_candidate(path: Path, document: dict) -> None:
    """Publish a local audit file atomically without replacing an existing file."""
    if (document.get("schema") != SCHEMA or document.get("official") is not False
            or document.get("phase_3_eligible") is not False or document.get("status") != "BLOCKED"
            or document.get("admissible_exposure_seconds") != 0 or document.get("far_per_hour") is not None):
        raise ValueError("Only blocked, non-official review candidates may be written")
    body = canonical_bytes(document) + b"\n"
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        scratch = Path(stream.name)
        stream.write(body)
    try:
        try:
            os.link(scratch, path)
        except FileExistsError:
            if path.is_symlink() or path.read_bytes() != body:
                raise ValueError("Candidate path already contains a different artifact")
    finally:
        scratch.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", required=True, type=Path)
    parser.add_argument("--snapshot-sha256", required=True)
    parser.add_argument("--cohort", required=True, type=Path)
    parser.add_argument("--cohort-sha256", required=True)
    parser.add_argument("--repo", default=Path.cwd(), type=Path)
    parser.add_argument("--candidate-output", required=True, type=Path)
    parser.add_argument("--additional-video", action="append", default=[])
    args = parser.parse_args()
    # Keep candidate outputs distinct from pinned manifests and validator artifacts.
    if not args.candidate_output.name.endswith('.candidate.json'):
        parser.error("Candidate output name must end in .candidate.json")
    result = build_candidate(args.snapshot, args.snapshot_sha256, args.cohort, args.cohort_sha256,
                             args.repo, tuple(args.additional_video))
    write_candidate(args.candidate_output, result)
    print(f"{result['status']}: {len(result['records'])} candidate rows; scientific exposure 0 seconds")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
