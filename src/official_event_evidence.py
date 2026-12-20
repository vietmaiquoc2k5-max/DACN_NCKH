"""Bindings for the opt-in Validation event-evidence protocol."""
from src.scientific_gate_scope import require, verified, windows
from src.trust_verifier import SHA256_RE, canonical_payload_sha256, parse_utc

EVIDENCE_SCOPE = "firewatch-scientific-scope-v2"
POLICY_ARTIFACT = "official_event_policy"
POLICY = "firewatch-official-event-policy-v1"
EVIDENCE = "firewatch-official-event-evidence-v1"
STATEMENT = "firewatch-official-event-statement-v1"
WITNESS = "firewatch-independent-external-start-v1"
SLOTS = {"annotator_01": "reviewer_a", "annotator_02": "reviewer_b"}
# POS_08 SMOKE remains on its original pair of locked reviews.
SUPPORTED = {"VAL_POS_07_FIRE", "VAL_POS_08_FIRE", "VAL_POS_17_SMOKE", "VAL_POS_18_SMOKE"}


def verify_policy(verifier, envelope, root_pin, now=None):
    verified(verifier.verify_signed_receipt(envelope, allowed_roles=("project_owner",), now_utc=now))
    policy = envelope["payload"]
    allowed = policy["event_adjudicators"]
    require(policy["schema"] == POLICY and policy["trust_root_sha256"] == root_pin
            and policy["split"] == "validation" and isinstance(allowed, dict) and allowed
            and set(allowed) <= SUPPORTED
            and all(isinstance(actors, list) and actors and all(isinstance(a, str) and a.strip() for a in actors)
                    for actors in allowed.values())
            and isinstance(policy["external_starts"], dict), "OFFICIAL_EVENT_POLICY_INVALID")
    return policy


def evidence_identity(record):
    return {name: record[name] for name in ("event_id", "video_id", "source_sha256", "timeline_sha256")}


def witness_claim(record, side):
    return {"schema": WITNESS, **evidence_identity(record), "slot": side["slot"],
            "reviewer_actor_id": side["actor_id"], "person_sha256": side["person_sha256"],
            "review_id": side["lock"]["review_id"], "session_reference": side["session_reference"],
            "independent_blind_start": True}


def validate_evidence(verifier, policy, record, identity, clock, label, now=None):
    require(record["schema"] == EVIDENCE and record["disposition"] == "APPROVE_EVIDENCE"
            and evidence_identity(record) == {key: identity[key] for key in evidence_identity(record)}
            and record["label"] == label and record["time_base"] == [clock[2].numerator, clock[2].denominator],
            "OFFICIAL_EVENT_EVIDENCE_MISMATCH")
    event = record["event_id"]
    judge = record["adjudicator"]
    approved = parse_utc(record["approved_at"])
    require(judge["actor_id"] in policy["event_adjudicators"].get(event, ())
            and approved is not None and isinstance(record["evidence_ref"], str)
            and record["evidence_ref"].strip(), "OFFICIAL_ADJUDICATOR_NOT_AUTHORIZED")
    sides = record["sides"]
    require(set(sides) == set(SLOTS), "OFFICIAL_EVENT_PAIR_INCOMPLETE")
    people = {judge["person_sha256"]}
    actors = {judge["actor_id"].casefold()}
    covered = windows(record["intervals_pts"], clock)
    require(covered == record["intervals_pts"], "OFFICIAL_EVENT_INTERVALS_NOT_CANONICAL")
    for slot, side in sides.items():
        lock = side["lock"]
        submitted = parse_utc(side["submitted_at"])
        proof = side["independence"]
        require(side["slot"] == slot and side["label"] == label and submitted is not None
                and side["blind_attestation"] is True and side["full_view_attestation"] is True
                and submitted <= approved and SHA256_RE.fullmatch(side["person_sha256"])
                and SHA256_RE.fullmatch(side["submission_sha256"])
                and SHA256_RE.fullmatch(lock["payload_sha256"]) and type(lock["revision"]) is int
                and lock["revision"] >= 0 and isinstance(lock["review_id"], str) and lock["review_id"]
                and type(lock["submit_audit_id"]) is int and lock["submit_audit_id"] > 0
                and isinstance(side["event_reference"], str) and side["event_reference"]
                and type(side["submission_audit_id"]) is int and side["submission_audit_id"] > 0,
                "OFFICIAL_EVENT_INCOMPLETE_PROVENANCE")
        kind = side["source_kind"]
        require((kind == "supplement" and side["head_lock"] == lock
                 and lock["submit_audit_id"] < side["submission_audit_id"]
                 and side["session_reference"] == side["event_reference"])
                or (kind in {"locked", "historical"} and side["submission_audit_id"] == lock["submit_audit_id"]
                    and side["session_reference"] == lock["review_id"]
                    and ((kind == "locked" and side["head_lock"] == lock) or
                         (kind == "historical" and event == "VAL_POS_08_FIRE" and slot == "annotator_02"
                          and record.get("amendment_audit_id") and side["head_lock"] != lock))),
                "OFFICIAL_EVENT_LOCK_REFERENCE_MISMATCH")
        require(side["intervals_pts"] == windows(side["intervals_pts"], clock)
                and all(any(a <= lo < hi <= b for a, b in side["intervals_pts"]) for lo, hi in covered),
                "OFFICIAL_EVENT_OUTSIDE_REVIEW_COVERAGE")
        people.add(side["person_sha256"])
        actors.add(side["actor_id"].casefold())
        if proof["kind"] == "studio":
            started = parse_utc(proof["started_at"])
            require(started is not None and started <= submitted and type(proof["audit_id"]) is int
                    and 0 < proof["audit_id"] < side["submission_audit_id"]
                    and SHA256_RE.fullmatch(proof["audit_sha256"]), "OFFICIAL_EVENT_LATE_OR_MISSING_START")
        else:
            require(proof["kind"] == "external", "OFFICIAL_EVENT_START_UNKNOWN")
            envelope = proof["receipt"]
            verified(verifier.verify_signed_receipt(envelope, allowed_roles=("trust_admin",), now_utc=now))
            archive = policy["external_starts"].get(canonical_payload_sha256(envelope), {})
            stored = parse_utc(archive.get("archived_at"))
            signed = parse_utc(envelope["signed_utc"])
            started = parse_utc(envelope["payload"].get("started_at"))
            require(stored is not None and signed is not None and started is not None
                    and started <= signed <= stored < submitted
                    and archive.get("witness_actor_id") == envelope["actor_id"]
                    and isinstance(archive.get("archive_ref"), str) and archive["archive_ref"].strip()
                    and all(envelope["payload"].get(k) == v for k, v in witness_claim(record, side).items()),
                    "OFFICIAL_EVENT_EXTERNAL_START_UNVERIFIED")
    require(len(people) == len(actors) == 3 and SHA256_RE.fullmatch(judge["person_sha256"])
            and sides["annotator_01"]["lock"]["review_id"] != sides["annotator_02"]["lock"]["review_id"],
            "OFFICIAL_EVENT_IDENTITIES_NOT_DISTINCT")
    require(all(side["independence"]["kind"] != "external"
                or side["independence"]["receipt"]["actor_id"].casefold() not in actors
                for side in sides.values()), "OFFICIAL_EVENT_WITNESS_NOT_INDEPENDENT")


def statement(record, slot):
    side = record["sides"][slot]
    return {"schema": STATEMENT, **evidence_identity(record), "decision": record["label"],
            "evidence_sha256": canonical_payload_sha256(record), "side": side}


def reviewer_payload(document, scope_digest):
    side = document["side"]
    return {**evidence_identity(document), "decision": document["decision"],
            "evidence_sha256": document["evidence_sha256"], "scope_payload_sha256": scope_digest,
            "review_statement_sha256": canonical_payload_sha256(document),
            "reviewer_actor_id": side["actor_id"], "reviewer_slot": side["slot"],
            "review_id": side["lock"]["review_id"], "revision": side["lock"]["revision"],
            "intervals_pts": side["intervals_pts"], "blind_attestation": side["blind_attestation"],
            "full_view_attestation": side["full_view_attestation"]}


def disposition_payload(record, scope_digest, a, b):
    return {**evidence_identity(record), "disposition": record["disposition"], "decision": record["label"],
            "evidence_sha256": canonical_payload_sha256(record), "scope_payload_sha256": scope_digest,
            "intervals_pts": record["intervals_pts"], "reviewer_a_payload_sha256": a["payload_sha256"],
            "reviewer_b_payload_sha256": b["payload_sha256"]}


def verify_official_pair(verifier, policy, item, info, identity, clock, now):
    record = item["official_event_evidence"]
    require(canonical_payload_sha256(record) == info["official_evidence_sha256"],
            "OFFICIAL_EVENT_EVIDENCE_PIN_MISMATCH")
    validate_evidence(verifier, policy, record, identity, clock, info["label"], now)
    a, b = item["reviewer_a_receipt"], item["reviewer_b_receipt"]
    adj = item["adjudication_receipt"]
    verified(verifier.verify_adjudication_receipt(adj, a, b, now_utc=now))
    scope_digest = identity["scope_payload_sha256"]
    approved = parse_utc(record["approved_at"])
    require(set(info["official_statement_sha256"]) == set(SLOTS)
            and all(parse_utc(receipt["signed_utc"]) is not None and
                    parse_utc(receipt["signed_utc"]) >= approved for receipt in (a, b, adj)),
            "OFFICIAL_EVENT_SIGNATURE_PRECEDES_APPROVAL")
    for receipt, slot in zip((a, b), SLOTS):
        doc = statement(record, slot)
        require(info["official_statement_sha256"][slot] == canonical_payload_sha256(doc)
                and receipt["payload"] == reviewer_payload(doc, scope_digest)
                and receipt["actor_id"] == doc["side"]["actor_id"], "OFFICIAL_EVENT_REVIEW_RECEIPT_MISMATCH")
    require(adj["actor_id"] == record["adjudicator"]["actor_id"]
            and adj["payload"] == disposition_payload(record, scope_digest, a, b),
            "OFFICIAL_EVENT_ADJUDICATION_MISMATCH")
    return windows(record["intervals_pts"], clock)
