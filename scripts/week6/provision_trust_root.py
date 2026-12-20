"""CLI for authorized human signers to provision FireWatch Trust Root & sign receipts.

Private keys are NEVER written inside the Git repository unless --allow-test-path
is explicitly passed for isolated unit tests.
"""

from __future__ import annotations

import argparse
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
    priv_out.write_bytes(priv_pem)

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
    out.write_text(json.dumps(signed, indent=2) + "\n", encoding="utf-8")
    print(f"Signed {schema} written to {out} (payload_sha256={signed['payload_sha256']})")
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

    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
