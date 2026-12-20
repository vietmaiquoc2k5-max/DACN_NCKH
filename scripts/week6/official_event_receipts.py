"""Prepare unsigned event-evidence receipts for the actual authorized signer."""
import argparse
import getpass
import json
import sys
import warnings
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from scripts.week6.provision_trust_root import write_new_json
from src.official_event_evidence import (
    EVIDENCE_SCOPE, POLICY_ARTIFACT, SLOTS, STATEMENT, disposition_payload, evidence_identity, reviewer_payload,
    statement, validate_evidence, verify_policy,
)
from src.scientific_gate_scope import pinned_json, require, timeline, verified, windows
from src.trust_verifier import TrustVerifier, canonical_payload_sha256, sign_payload


def authorize(root, scope, root_pin, production_mode):
    require(production_mode or root.get("environment") == "test", "TEST_ROOT_REQUIRED")
    verifier = TrustVerifier(root, production_mode=production_mode)
    verified(verifier.verify_signed_receipt(scope, allowed_roles=("project_owner",)))
    payload = scope["payload"]
    require(payload["schema"] == EVIDENCE_SCOPE and payload["trust_root_sha256"] == root_pin
            and payload["split"] == "validation", "OFFICIAL_EVENT_SCOPE_INVALID")
    return verifier


def prepare_reviewer(scope, doc, actor, role, clock):
    info = scope["payload"]["positive_events"][doc["event_id"]]
    media = scope["payload"]["media"][doc["video_id"]]
    side = doc["side"]
    slot = side["slot"]
    require(doc["schema"] == STATEMENT and actor == side["actor_id"] and SLOTS[slot] == role
            and info["official_statement_sha256"][slot] == canonical_payload_sha256(doc)
            and doc["evidence_sha256"] == info["official_evidence_sha256"]
            and doc["video_id"] == info["video_id"] and doc["decision"] == info["label"]
            and doc["source_sha256"] == media["source_sha256"]
            and doc["timeline_sha256"] == media["timeline_sha256"]
            and side["intervals_pts"] == windows(side["intervals_pts"], clock)
            and side["blind_attestation"] is True and side["full_view_attestation"] is True,
            "OFFICIAL_EVENT_STATEMENT_MISMATCH")
    return reviewer_payload(doc, scope["payload_sha256"])


def prepare_adjudicator(verifier, scope, policy, record, actor, a, b, clock):
    info = scope["payload"]["positive_events"][record["event_id"]]
    media = scope["payload"]["media"][info["video_id"]]
    require(record["adjudicator"]["actor_id"] == actor
            and record["policy_sha256"] == scope["payload"]["artifacts"][POLICY_ARTIFACT]
            and canonical_payload_sha256(record) == info["official_evidence_sha256"]
            and windows(record["intervals_pts"], clock) == windows(info["intervals_pts"], clock),
            "OFFICIAL_EVENT_ADJUDICATION_MISMATCH")
    validate_evidence(verifier, policy, record, {**media, "video_id": info["video_id"],
                      "event_id": record["event_id"]}, clock, info["label"])
    verified(verifier.verify_reviewer_independence(a, b))
    for receipt, slot in zip((a, b), SLOTS):
        require(receipt["payload"] == prepare_reviewer(scope, statement(record, slot),
                receipt["actor_id"], receipt["role"], clock), "OFFICIAL_EVENT_REVIEW_RECEIPT_MISMATCH")
    return disposition_payload(record, scope["payload_sha256"], a, b)


def sign_prepared(verifier, payload, encrypted_key, passphrase, *, key_id, actor, role):
    entry = verifier.keys.get(key_id)
    require(entry is not None and entry["actor_id"] == actor and entry["role"] == role,
            "OFFICIAL_SIGNER_NOT_AUTHORIZED")
    require(encrypted_key.startswith(b"-----BEGIN ENCRYPTED PRIVATE KEY-----"),
            "ENCRYPTED_PKCS8_REQUIRED")
    key = serialization.load_pem_private_key(encrypted_key, password=passphrase)
    require(isinstance(key, Ed25519PrivateKey) and key.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw
    ) == entry["_public_key"].public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw),
        "OFFICIAL_SIGNER_KEY_MISMATCH")
    pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                            serialization.NoEncryption())
    receipt = sign_payload(payload, private_key_pem=pem, key_id=key_id, actor_id=actor, role=role)
    verified(verifier.verify_signed_receipt(receipt, allowed_roles=(role,)))
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    review = sub.add_parser("reviewer")
    adj = sub.add_parser("adjudicator")
    for command in (review, adj):
        for option in ("trust-root", "root-sha256", "scope", "scope-sha256", "input", "input-sha256",
                       "actor", "timeline", "output"):
            command.add_argument("--" + option, required=True)
        command.add_argument("--test-mode", action="store_true")
        command.add_argument("--sign-with", help="The signer's existing encrypted PKCS#8 PEM. Omit for unsigned output.")
        command.add_argument("--key-id")
    review.add_argument("--role", choices=tuple(SLOTS.values()), required=True)
    review.add_argument("--attest-own-independent-review", action="store_true", required=True)
    for name in ("policy", "reviewer-a-receipt", "reviewer-b-receipt"):
        adj.add_argument("--" + name, required=True)
    args = parser.parse_args()
    root = pinned_json(args.trust_root, args.root_sha256, "TRUST_ROOT_PIN_MISMATCH")
    scope = pinned_json(args.scope, args.scope_sha256, "SCIENTIFIC_SCOPE_PIN_MISMATCH")
    verifier = authorize(root, scope, args.root_sha256, not args.test_mode)
    doc = pinned_json(args.input, args.input_sha256, "OFFICIAL_EVENT_INPUT_PIN_MISMATCH")
    media = scope["payload"]["media"][doc["video_id"]]
    clock = timeline(args.timeline, media["timeline_sha256"], media["source_sha256"])
    if args.action == "reviewer":
        result = prepare_reviewer(scope, doc, args.actor, args.role, clock)
    else:
        envelope = pinned_json(args.policy, scope["payload"]["artifacts"][POLICY_ARTIFACT],
                               "OFFICIAL_EVENT_POLICY_PIN_MISMATCH")
        policy = verify_policy(verifier, envelope, args.root_sha256)
        a, b = (json.loads(Path(path).read_bytes()) for path in (args.reviewer_a_receipt, args.reviewer_b_receipt))
        result = prepare_adjudicator(verifier, scope, policy, doc, args.actor, a, b, clock)
    if bool(args.sign_with) != bool(args.key_id):
        parser.error("--sign-with requires --key-id and vice versa")
    if args.sign_with:
        if not sys.stdin.isatty() or not sys.stderr.isatty():
            parser.error("Signing requires an interactive terminal")
        if Path(args.output).exists():
            parser.error("Output already exists")
        role = args.role if args.action == "reviewer" else "adjudicator"
        print(json.dumps({"actor": args.actor, "role": role, "payload": result}, indent=2))
        if input("Type SIGN-OFFICIAL-EVENT to sign this exact payload: ") != "SIGN-OFFICIAL-EVENT":
            parser.error("Receipt declined")
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            passphrase = getpass.getpass("Local key passphrase: ").encode()
        result = sign_prepared(verifier, result, Path(args.sign_with).read_bytes(), passphrase,
                               key_id=args.key_id, actor=args.actor, role=role)
    write_new_json(args.output, result)


if __name__ == "__main__":
    main()
