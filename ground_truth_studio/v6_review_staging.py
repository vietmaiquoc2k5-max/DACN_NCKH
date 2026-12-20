"""Verify signed review pairs for quarantine. The Scientific Gate cannot consume this output."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory


NAMESPACE = "firewatch-week6-review-v1"
SLOTS = {"annotator_01", "annotator_02"}
HASH = re.compile(r"[0-9a-f]{64}")
PUBLIC_KEY = re.compile(r"ssh-ed25519 [A-Za-z0-9+/]+={0,2}")


def canonical_bytes(document: dict) -> bytes:
    return json.dumps(document, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


def digest(document: dict) -> str:
    return hashlib.sha256(canonical_bytes(document)).hexdigest()


def submitted_statement(repository, token: str, review_id: str) -> dict:
    """Read one review accessible to its author and bind it to its locked audit revision."""
    actor = repository.actor(token, SLOTS)
    review = repository.review(token, review_id)
    payload = review["payload"]
    if review["status"] != "SUBMITTED" or not review["submitted_at"]:
        raise ValueError("A locked submission is required")
    video = repository.video(review["video_id"])
    from ground_truth_studio.config import confined
    from ground_truth_studio.integrity_service import sha256

    source_sha = (review["source"] or {}).get("source_sha256")
    expected_sha = video.get("expected_sha256")
    if expected_sha is None and video["kind"] == "positive":
        # Historical positives can resolve through a different path than the pinned
        # inventory entry. Bind the alias by the pinned bytes, not by its filename.
        inventory = confined(repository.settings.repo, "data/video_catalog_local_v2.json")
        if inventory.is_file():
            entries = [entry for entry in json.loads(inventory.read_text(encoding="utf-8"))["videos"]
                       if entry["video_id"] == review["video_id"]]
            if len(entries) == 1:
                expected_sha = entries[0].get("sha256")
    if not isinstance(source_sha, str) or not HASH.fullmatch(source_sha) or source_sha != expected_sha or sha256(
        confined(repository.settings.repo, video["relative_path"])
    ) != source_sha:
        raise ValueError("Submitted source differs from verified catalog bytes")
    payload_hash = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
    with repository.connection() as db:
        audits = db.execute(
            "SELECT data FROM audit_log WHERE ref=? AND actor=? AND action='SUBMIT_REVIEW'",
            (review_id, actor["id"]),
        ).fetchall()
    if not any(json.loads(row[0]) == {"revision": review["revision"], "payload_sha256": payload_hash}
               for row in audits):
        raise ValueError("Submission audit does not match the review revision")
    return {
        "schema": NAMESPACE, "video_id": review["video_id"], "source_sha256": source_sha,
        "review_id": review["id"], "revision": review["revision"], "slot": actor["role"],
        "reviewer_id": actor["id"], "person_id": actor["person_id"],
        "submitted_at": review["submitted_at"], "payload": payload,
    }


def signed_bytes(statement: dict, policy_digest: str) -> bytes:
    return canonical_bytes({"namespace": NAMESPACE, "policy_sha256": policy_digest,
                            "statement": statement})


def _signature(data: bytes, signature: bytes, public_key: str) -> None:
    if not PUBLIC_KEY.fullmatch(public_key) or len(signature) > 65536:
        raise ValueError("Invalid reviewer public key or signature format")
    ssh = shutil.which("ssh-keygen")
    if not ssh:
        raise ValueError("OpenSSH signature verifier is unavailable")
    with TemporaryDirectory(prefix="firewatch-review-verification-") as scratch:
        path = Path(scratch)
        allowed, sig = path / "allowed_signers", path / "review.sig"
        allowed.write_text("reviewer " + public_key + "\n", encoding="ascii")
        sig.write_bytes(signature)
        try:
            result = subprocess.run([ssh, "-Y", "verify", "-f", str(allowed), "-I", "reviewer",
                                     "-n", NAMESPACE, "-s", str(sig)],
                                    input=data, capture_output=True, timeout=10)
        except (OSError, subprocess.TimeoutExpired) as error:
            raise ValueError("Review signature verifier failed") from error
        if result.returncode:
            raise ValueError("Review signature is invalid")


def _event_facts(payload: dict, source: str, duration: float) -> tuple:
    from ground_truth_studio.models import validate_events

    result = []
    for field, uncertain in (("events", False), ("uncertain_intervals", True)):
        events = payload[field]
        validate_events(events, duration, submit=True, uncertain=uncertain)
        for row in events:
            if row["source_sha256"] != source or row["timestamp_provenance"] != "SOURCE_PTS":
                raise ValueError("Review interval must match source and native PTS")
        result.append(tuple(sorted((r["label"], r["frame_start"], r["frame_end"],
                                    float(r["start_sec"]), float(r["end_sec"])) for r in events)))
    return tuple(result)


def verify_pair(first: dict, first_signature: bytes, second: dict, second_signature: bytes,
                *, policy: dict, trusted_policy_sha256: str, current_heads: dict) -> dict:
    """Return an exact agreement or a human adjudication task in a non-Gate schema.

    The policy pin and current heads are trusted operator inputs, never fields of a
    reviewer export. A deployment must provision them via an approved authority.
    """
    if not HASH.fullmatch(trusted_policy_sha256) or digest(policy) != trusted_policy_sha256:
        raise ValueError("Review policy does not match the trusted pin")
    if policy["schema"] != NAMESPACE or datetime.fromisoformat(policy["expires_at"]) <= datetime.now(timezone.utc):
        raise ValueError("Review policy is expired or has the wrong scope")
    if any(not HASH.fullmatch(policy[field]) for field in
           ("protocol_sha256", "split_manifest_sha256", "checkpoint_sha256")):
        raise ValueError("Policy lineage pin is invalid")
    if {first["slot"], second["slot"]} != SLOTS or any(first[k] == second[k] for k in
                                                       ("review_id", "reviewer_id", "person_id")):
        raise ValueError("Two distinct independent reviewer identities are required")
    video_id = first["video_id"]
    entry = policy["approved_sources"].get(video_id)
    if entry is None or entry["split"] != "val" or not HASH.fullmatch(entry["source_sha256"]):
        raise ValueError("Source is outside the approved validation scope")
    facts = []
    verification_jobs = []
    keys = set()
    for statement, signature in ((first, first_signature), (second, second_signature)):
        reviewer = policy["reviewers"].get(statement["reviewer_id"])
        if not reviewer or reviewer["revoked"] is not False or reviewer["person_id"] != statement["person_id"] or reviewer["slot"] != statement["slot"]:
            raise ValueError("Reviewer identity is unauthorized or revoked")
        key = reviewer["public_key"]
        if key in keys:
            raise ValueError("Reviewer public keys must be distinct")
        keys.add(key)
        if statement["schema"] != NAMESPACE or statement["video_id"] != video_id or statement["source_sha256"] != entry["source_sha256"]:
            raise ValueError("Review source identity does not match the policy")
        if current_heads.get((video_id, statement["slot"])) != (statement["review_id"], statement["revision"]):
            raise ValueError("Review revision is not the authoritative head")
        payload = statement["payload"]
        if not statement["submitted_at"] or type(statement["revision"]) is not int or statement["revision"] < 1 or not payload["evidence_ref"].strip() or any(payload[k] is not True for k in ("attest_full_view", "attest_independent")):
            raise ValueError("Review submission or independent attestation is incomplete")
        intervals, uncertain = _event_facts(payload, entry["source_sha256"], entry["duration_seconds"])
        decision = payload["decision"]
        if entry["kind"] == "negative":
            if (decision not in {"VERIFIED_NEGATIVE", "CONTAINS_FIRE", "CONTAINS_SMOKE", "UNCERTAIN"}
                    or (decision == "VERIFIED_NEGATIVE" and (intervals or uncertain))
                    or (decision.startswith("CONTAINS_") and decision[9:] not in {e[0] for e in intervals})):
                raise ValueError("Negative review semantic conflicts with its intervals")
        elif entry["kind"] != "positive" or not intervals:
            raise ValueError("Positive review has no event evidence")
        verification_jobs.append((signed_bytes(statement, trusted_policy_sha256), signature, key))
        facts.append((decision, intervals, uncertain))
    for data, signature, key in verification_jobs:
        _signature(data, signature, key)
    exact = (facts[0] == facts[1] and not facts[0][2]
             and facts[0][0] != "UNCERTAIN")
    return {
        "kind": "WEEK6_SIGNED_REVIEW_QUARANTINE",
        "status": "EXACT_AGREEMENT_PENDING_APPROVAL" if exact else "NEEDS_HUMAN_ADJUDICATION",
        "policy_sha256": trusted_policy_sha256, "video_id": video_id,
        "source_sha256": entry["source_sha256"], "review_digests": [digest(first), digest(second)],
        "scientific_acceptance": False, "admissible_exposure_seconds": None,
    }
