"""CLI for authorized human signers to provision FireWatch Trust Root & sign receipts.

Private keys are NEVER written inside the Git repository unless --allow-test-path
is explicitly passed for isolated unit tests.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.trust_verifier import (
    ALLOWED_ROLES,
    PERMIT_SCHEMA,
    SIGNED_RECEIPT_SCHEMA,
    TRUST_ROOT_SCHEMA,
    TrustVerifier,
    generate_ed25519_keypair,
    canonical_payload_sha256,
    sign_payload,
)


def _is_inside_repo(path: Path) -> bool:
    try:
        path.resolve().relative_to(ROOT.resolve())
        return True
    except ValueError:
        return False


def cmd_init_root(args: argparse.Namespace) -> int:
    out = Path(args.output)
    if out.exists() and not args.force:
        raise FileExistsError(f"Trust root already exists: {out}")
    out.parent.mkdir(parents=True, exist_ok=True)
    doc = {
        "schema": TRUST_ROOT_SCHEMA,
        "environment": args.environment,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "keys": [],
        "revoked_key_ids": [],
        "revoked_permit_ids": [],
    }
    out.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    print(f"Initialized trust root ({args.environment}) at {out}")
    return 0


def cmd_keygen(args: argparse.Namespace) -> int:
    priv_out = Path(args.private_out)
    if _is_inside_repo(priv_out) and not args.allow_test_path:
        raise PermissionError(
            f"Refusing to write private key inside repository: {priv_out}. "
            "Store private keys outside D:\\DACN_NCKH (e.g. D:\\FireWatch_Keys\\)."
        )
    if args.role not in ALLOWED_ROLES:
        raise ValueError(f"Invalid role {args.role}; allowed={sorted(ALLOWED_ROLES)}")

    root_path = Path(args.trust_root)
    root_doc = json.loads(root_path.read_text(encoding="utf-8-sig"))
    if any(k.get("key_id") == args.key_id for k in root_doc.get("keys", [])):
        raise ValueError(f"Duplicate key_id: {args.key_id}")

    priv_pem, pub_pem = generate_ed25519_keypair()
    priv_out.parent.mkdir(parents=True, exist_ok=True)
    with priv_out.open("xb") as stream:
        stream.write(priv_pem)

    root_doc.setdefault("keys", []).append({
        "key_id": args.key_id,
        "role": args.role,
        "actor_id": args.actor,
        "public_key_pem": pub_pem.decode("utf-8"),
        "status": "active",
        "is_test_key": bool(args.is_test_key),
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "expires_utc": args.expires_utc,
    })
    root_path.write_text(json.dumps(root_doc, indent=2) + "\n", encoding="utf-8")
    print(f"Registered public key {args.key_id} ({args.role} / {args.actor}) in {root_path}")
    print(f"Private key saved outside repo at {priv_out} — DO NOT commit or ZIP.")
    return 0


def cmd_sign(args: argparse.Namespace) -> int:
    payload = json.loads(Path(args.payload).read_text(encoding="utf-8-sig"))
    if isinstance(payload, dict) and "reviewer_actor_id" in payload:
        role = {"annotator_01": "reviewer_a", "annotator_02": "reviewer_b"}.get(payload.get("reviewer_slot"))
        if payload["reviewer_actor_id"] != args.actor or role != args.role or args.permit:
            raise PermissionError("REVIEW_SIGNER_DOES_NOT_MATCH_EXPORT_OWNER")
    priv_pem = Path(args.private_key).read_bytes()
    schema = PERMIT_SCHEMA if args.permit else SIGNED_RECEIPT_SCHEMA
    signed = sign_payload(
        payload,
        private_key_pem=priv_pem,
        key_id=args.key_id,
        role=args.role,
        actor_id=args.actor,
        envelope_schema=schema,
    )
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    write_new_json(out, signed)
    print(f"Signed {schema} written to {out} (payload_sha256={signed['payload_sha256']})")
    return 0


def write_new_json(path, data):
    with Path(path).open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(data, stream, indent=2)
        stream.write("\n")


def pinned_document(path, pin):
    from src.scientific_gate_scope import pinned_json

    return pinned_json(path, pin, "OPERATOR_DOCUMENT_PIN_MISMATCH")


def cmd_prepare_operator(args):
    root = pinned_document(args.trust_root, args.root_sha256)
    scope = pinned_document(args.scope, args.scope_sha256)
    verifier = TrustVerifier(root, production_mode=True)
    approval = verifier.verify_signed_receipt(scope, allowed_roles=("project_owner",))
    if not approval.valid or scope["payload"].get("trust_root_sha256") != args.root_sha256:
        raise PermissionError("OWNER_SCOPE_NOT_VERIFIED")
    from src.official_event_evidence import EVIDENCE_SCOPE
    from src.scientific_gate_scope import SCOPE_SCHEMA

    if scope["payload"].get("schema") not in {SCOPE_SCHEMA, EVIDENCE_SCOPE}:
        raise ValueError("INVALID_SCIENTIFIC_SCOPE_SCHEMA")
    paths = {}
    for item in args.input:
        role, sep, path = item.partition("=")
        if not sep or not role or not path or role in paths:
            raise ValueError("Each input requires a unique NAME=PATH")
        paths[role] = str(Path(path).resolve(strict=True))
    write_new_json(args.output, {
        "schema": "firewatch-operator-scope-v1", "trust_root_path": str(Path(args.trust_root).resolve()),
        "trust_root_sha256": args.root_sha256, "scope_path": str(Path(args.scope).resolve()),
        "scope_sha256": args.scope_sha256, "bundle_path": str(Path(args.bundle).resolve()),
        "artifact_paths": paths,
    })
    return 0


def pts_approval_payload(ledger, cases):
    from src.scientific_gate_scope import digest_file

    with Path(ledger).open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    identifiers = {row["case_id"] for row in rows}
    if not cases or len(identifiers) != len(rows) or len(set(cases)) != len(cases) or not set(cases) <= identifiers:
        raise ValueError("INVALID_PTS_APPROVAL_CASE_SET")
    return {"kind": "firewatch-m0-pts-approval-v1", "ledger_sha256": digest_file(ledger),
            "approved_case_ids": sorted(cases)}


def cmd_prepare_pts(args):
    write_new_json(args.output, pts_approval_payload(args.ledger, args.case))
    return 0


def cmd_verify_pts(args):
    root = pinned_document(args.trust_root, args.root_sha256)
    verifier = TrustVerifier(root, production_mode=True)
    receipt = json.loads(Path(args.receipt).read_text(encoding="utf-8-sig"))
    result = verifier.verify_signed_receipt(receipt, allowed_roles=("pts_approver",))
    if not result.valid:
        raise PermissionError(result.code)
    payload = receipt["payload"]
    if payload != pts_approval_payload(args.ledger, payload["approved_case_ids"]):
        raise PermissionError("PTS_APPROVAL_LEDGER_MISMATCH")
    print(json.dumps(payload, indent=2))
    return 0


def cmd_prepare_review(args):
    """Prepare an unsigned envelope payload from one approved-source locked export."""
    from fractions import Fraction
    from src.official_event_evidence import EVIDENCE_SCOPE
    from src.scientific_gate_scope import SCOPE_SCHEMA, timeline, windows

    root = pinned_document(args.trust_root, args.root_sha256)
    envelope = pinned_document(args.scope, args.scope_sha256)
    checked = TrustVerifier(root, production_mode=True).verify_signed_receipt(envelope, allowed_roles=("project_owner",))
    if not checked.valid:
        raise PermissionError(checked.code)
    scope = envelope["payload"]
    if scope.get("schema") not in {SCOPE_SCHEMA, EVIDENCE_SCOPE} or scope.get("trust_root_sha256") != args.root_sha256:
        raise PermissionError("SCIENTIFIC_SCOPE_INVALID")
    statement = json.loads(Path(args.statement).read_text(encoding="utf-8-sig"))
    video = statement["video_id"]
    info = scope["media"][video]
    if (statement.get("schema") != "firewatch-week6-review-v1" or statement.get("source_sha256") != info["source_sha256"]
            or statement.get("slot") not in {"annotator_01", "annotator_02"} or not statement.get("submitted_at")):
        raise PermissionError("LOCKED_REVIEW_EXPORT_SCOPE_MISMATCH")
    clock = timeline(args.timeline, info["timeline_sha256"], info["source_sha256"])
    ticks, end, scale = clock
    ordinal_pts = sorted(ticks)
    payload = statement["payload"]
    if payload.get("attest_full_view") is not True:
        raise PermissionError("FULL_VIEW_ATTESTATION_REQUIRED")
    if args.event_id:
        event = scope["positive_events"][args.event_id]
        if "official_evidence_sha256" in event:
            raise PermissionError("USE_OFFICIAL_EVENT_RECEIPT_WORKFLOW")
        matches = [row for row in payload["events"] if row.get("event_id") == args.review_event_id]
        if len(matches) != 1 or event["video_id"] != video or matches[0].get("label") != event["label"]:
            raise ValueError("REVIEW_EVENT_MAPPING_REQUIRED")
        row = matches[0]
        if row.get("timestamp_provenance") != "SOURCE_PTS" or row.get("source_sha256") != info["source_sha256"]:
            raise ValueError("REVIEW_NATIVE_PTS_REQUIRED")
        bounds = []
        for side in ("start", "end"):
            index = row[f"frame_{side}"]
            if type(index) is not int or not 0 <= index < len(ordinal_pts):
                raise ValueError("INVALID_REVIEW_FRAME_ORDINAL")
            tick = ordinal_pts[index]
            seconds = Fraction(str(row[f"{side}_sec"]))
            if abs((tick - ordinal_pts[0]) * scale - seconds) > Fraction("0.000001"):
                raise ValueError("REVIEW_PTS_TIME_MISMATCH")
            bounds.append(tick)
        interval, decision = windows([bounds], clock), event["label"]
    else:
        if (video not in scope["negative_cohort"] or payload.get("decision") != "VERIFIED_NEGATIVE"
                or payload.get("events") != [] or payload.get("uncertain_intervals") != []):
            raise ValueError("EXACT_FULL_NEGATIVE_REVIEW_REQUIRED")
        interval, decision = [[ordinal_pts[0], end]], "VERIFIED_NEGATIVE"
    write_new_json(args.output, {"video_id": video, **info, "event_id": args.event_id,
        "scope_payload_sha256": envelope["payload_sha256"], "review_id": statement["review_id"],
        "revision": statement["revision"], "reviewer_actor_id": statement["reviewer_id"],
        "reviewer_slot": statement["slot"], "review_statement_sha256": canonical_payload_sha256(statement),
        "decision": decision, "intervals_pts": interval, "blind_attestation": True,
        "full_view_attestation": True})
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    verifier = TrustVerifier.from_file(Path(args.trust_root), production_mode=not args.test_mode)
    receipt = json.loads(Path(args.receipt).read_text(encoding="utf-8-sig"))
    roles = [args.expected_role] if args.expected_role else None
    schema = PERMIT_SCHEMA if args.permit else SIGNED_RECEIPT_SCHEMA
    res = verifier.verify_signed_receipt(receipt, allowed_roles=roles, expected_envelope_schema=schema)
    print(json.dumps({"valid": res.valid, "code": res.code, "errors": res.errors, "details": res.details}, indent=2))
    return 0 if res.valid else 1


def cmd_revoke(args: argparse.Namespace) -> int:
    root_path = Path(args.trust_root)
    doc = json.loads(root_path.read_text(encoding="utf-8-sig"))
    if args.key_id:
        doc.setdefault("revoked_key_ids", [])
        if args.key_id not in doc["revoked_key_ids"]:
            doc["revoked_key_ids"].append(args.key_id)
        for k in doc.get("keys", []):
            if k.get("key_id") == args.key_id:
                k["status"] = "revoked"
                k["revoked_utc"] = datetime.now(timezone.utc).isoformat()
                k["revocation_reason"] = args.reason
    if args.permit_id:
        doc.setdefault("revoked_permit_ids", [])
        if args.permit_id not in doc["revoked_permit_ids"]:
            doc["revoked_permit_ids"].append(args.permit_id)
    root_path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    print(f"Updated revocation list in {root_path}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="FireWatch Trust Root Provisioning & Signing CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init-root")
    p_init.add_argument("--output", required=True)
    p_init.add_argument("--environment", choices=("production", "test"), default="production")
    p_init.add_argument("--force", action="store_true")
    p_init.set_defaults(func=cmd_init_root)

    p_kg = sub.add_parser("keygen")
    p_kg.add_argument("--trust-root", required=True)
    p_kg.add_argument("--key-id", required=True)
    p_kg.add_argument("--role", required=True, choices=sorted(ALLOWED_ROLES))
    p_kg.add_argument("--actor", required=True)
    p_kg.add_argument("--private-out", required=True)
    p_kg.add_argument("--expires-utc", default=None)
    p_kg.add_argument("--is-test-key", action="store_true")
    p_kg.add_argument("--allow-test-path", action="store_true")
    p_kg.set_defaults(func=cmd_keygen)

    p_sign = sub.add_parser("sign")
    p_sign.add_argument("--private-key", required=True)
    p_sign.add_argument("--key-id", required=True)
    p_sign.add_argument("--role", required=True, choices=sorted(ALLOWED_ROLES))
    p_sign.add_argument("--actor", required=True)
    p_sign.add_argument("--payload", required=True)
    p_sign.add_argument("--output", required=True)
    p_sign.add_argument("--permit", action="store_true")
    p_sign.set_defaults(func=cmd_sign)

    p_ver = sub.add_parser("verify")
    p_ver.add_argument("--trust-root", required=True)
    p_ver.add_argument("--receipt", required=True)
    p_ver.add_argument("--expected-role", default=None)
    p_ver.add_argument("--permit", action="store_true")
    p_ver.add_argument("--test-mode", action="store_true")
    p_ver.set_defaults(func=cmd_verify)

    p_rev = sub.add_parser("revoke")
    p_rev.add_argument("--trust-root", required=True)
    p_rev.add_argument("--key-id", default=None)
    p_rev.add_argument("--permit-id", default=None)
    p_rev.add_argument("--reason", required=True)
    p_rev.set_defaults(func=cmd_revoke)

    operator = sub.add_parser("prepare-operator")
    review = sub.add_parser("prepare-review", help="Prepare an unsigned payload under the export owner's attestation")
    for command in (operator, review):
        for name in ("trust-root", "root-sha256", "scope", "scope-sha256", "output"):
            command.add_argument("--" + name, required=True)
    operator.add_argument("--bundle", required=True)
    operator.add_argument("--input", action="append", required=True)
    operator.set_defaults(func=cmd_prepare_operator)
    review.add_argument("--statement", required=True)
    review.add_argument("--timeline", required=True)
    review.add_argument("--event-id")
    review.add_argument("--review-event-id")
    review.add_argument("--attest-independent", action="store_true", required=True,
                        help="Only the real reviewer may attest their review was independent and blind")
    review.set_defaults(func=cmd_prepare_review)

    pts_prepare = sub.add_parser("prepare-pts-approval")
    pts_verify = sub.add_parser("verify-pts-approval")
    for command in (pts_prepare, pts_verify):
        command.add_argument("--ledger", required=True)
    pts_prepare.add_argument("--case", action="append", required=True)
    pts_prepare.add_argument("--output", required=True)
    pts_prepare.set_defaults(func=cmd_prepare_pts)
    for name in ("trust-root", "root-sha256", "receipt"):
        pts_verify.add_argument("--" + name, required=True)
    pts_verify.set_defaults(func=cmd_verify_pts)

    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
