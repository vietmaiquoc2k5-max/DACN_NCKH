"""Cryptographic Trust Verifier for FireWatch Week 6 Scientific Gate & Permits.

Implements fail-closed Ed25519 signature verification, role-based public key
registry, key/permit revocation, payload SHA-256 binding, reviewer independence,
canonical source/adjudication/exposure receipt validation, and permit scope
enforcement.

Security invariants:
- Private keys are NEVER stored in trust root files or repository artifacts.
- Production mode rejects any trust root or key marked as a test key.
- Missing trust root, invalid signature, wrong role, duplicate reviewer
  identity, tampered payload, wrong source/checkpoint hash, expired/revoked
  permit, or incomplete evidence always fail CLOSED (phase_3_eligible=False).
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

TRUST_ROOT_SCHEMA = "firewatch-trust-root-v1"
SIGNED_RECEIPT_SCHEMA = "firewatch-signed-receipt-v1"
PERMIT_SCHEMA = "firewatch-signed-permit-v1"

ALLOWED_ROLES = frozenset({
    "project_owner",
    "trust_admin",
    "reviewer_a",
    "reviewer_b",
    "adjudicator",
    "pts_approver",
    "permit_issuer",
})

SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def canonical_json_bytes(obj: Any) -> bytes:
    """Deterministic UTF-8 canonical JSON encoding for hashing & signing."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def canonical_payload_sha256(payload: Any) -> str:
    """Return lowercase 64-hex SHA-256 of canonical JSON payload."""
    return hashlib.sha256(canonical_json_bytes(payload)).hexdigest()


def parse_utc(ts: Optional[str]) -> Optional[datetime]:
    if not ts or not isinstance(ts, str):
        return None
    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        return None


def generate_ed25519_keypair() -> Tuple[bytes, bytes]:
    """Generate an Ed25519 (private_pem, public_pem) keypair."""
    priv = Ed25519PrivateKey.generate()
    priv_pem = priv.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    pub_pem = priv.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return priv_pem, pub_pem


def sign_payload(
    payload: Dict[str, Any],
    *,
    private_key_pem: bytes,
    key_id: str,
    role: str,
    actor_id: str,
    envelope_schema: str = SIGNED_RECEIPT_SCHEMA,
    signed_utc: Optional[str] = None,
) -> Dict[str, Any]:
    """Sign a canonical JSON payload using an Ed25519 private key."""
    if role not in ALLOWED_ROLES:
        raise ValueError(f"Unsupported role: {role}")
    priv = serialization.load_pem_private_key(private_key_pem, password=None)
    if not isinstance(priv, Ed25519PrivateKey):
        raise TypeError("Only Ed25519 private keys are supported")
    p_bytes = canonical_json_bytes(payload)
    p_sha = hashlib.sha256(p_bytes).hexdigest()
    sig_ts = signed_utc or datetime.now(timezone.utc).isoformat()
    signing_input = canonical_json_bytes({
        "schema": envelope_schema,
        "key_id": key_id,
        "role": role,
        "actor_id": actor_id,
        "signed_utc": sig_ts,
        "payload_sha256": p_sha,
    })
    sig_b64 = base64.b64encode(priv.sign(signing_input)).decode("ascii")
    return {
        "schema": envelope_schema,
        "key_id": key_id,
        "role": role,
        "actor_id": actor_id,
        "signed_utc": sig_ts,
        "payload_sha256": p_sha,
        "signature_b64": sig_b64,
        "payload": payload,
    }


@dataclass
class VerificationResult:
    valid: bool
    code: str
    errors: List[str] = field(default_factory=list)
    details: Dict[str, Any] = field(default_factory=dict)


class TrustVerifier:
    """Fail-closed Ed25519 Trust Verifier bound to an approved Trust Root."""

    def __init__(self, trust_root: Dict[str, Any], *, production_mode: bool = True) -> None:
        self.production_mode = bool(production_mode)
        self.trust_root = trust_root
        self.init_errors: List[str] = []
        self.keys: Dict[str, Dict[str, Any]] = {}
        self.revoked_key_ids: set[str] = set()
        self.revoked_permit_ids: set[str] = set()
        self._load_root()

    @classmethod
    def from_file(cls, path: Optional[Path], *, production_mode: bool = True) -> "TrustVerifier":
        if path is None or not Path(path).exists():
            verifier = cls({}, production_mode=production_mode)
            verifier.init_errors = ["TRUST_VERIFIER_NOT_PROVISIONED: trust root file missing"]
            return verifier
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError) as exc:
            verifier = cls({}, production_mode=production_mode)
            verifier.init_errors = [f"TRUST_ROOT_UNREADABLE: {exc}"]
            return verifier
        return cls(data, production_mode=production_mode)

    def _load_root(self) -> None:
        if not isinstance(self.trust_root, dict) or not self.trust_root:
            self.init_errors.append("TRUST_VERIFIER_NOT_PROVISIONED: empty trust root")
            return
        if self.trust_root.get("schema") != TRUST_ROOT_SCHEMA:
            self.init_errors.append(f"TRUST_ROOT_INVALID_SCHEMA: expected {TRUST_ROOT_SCHEMA}")
            return
        env = str(self.trust_root.get("environment", "")).strip().lower()
        if self.production_mode and env != "production":
            self.init_errors.append(
                f"TEST_TRUST_ROOT_REJECTED_IN_PRODUCTION: environment={env!r}"
            )
            return

        self.revoked_key_ids = set(self.trust_root.get("revoked_key_ids", []) or [])
        self.revoked_permit_ids = set(self.trust_root.get("revoked_permit_ids", []) or [])

        raw_keys = self.trust_root.get("keys")
        if not isinstance(raw_keys, list) or not raw_keys:
            self.init_errors.append("TRUST_ROOT_EMPTY_KEY_REGISTRY")
            return

        for entry in raw_keys:
            if not isinstance(entry, dict):
                self.init_errors.append("TRUST_ROOT_MALFORMED_KEY_ENTRY")
                continue
            kid = str(entry.get("key_id", "")).strip()
            role = str(entry.get("role", "")).strip()
            actor = str(entry.get("actor_id", "")).strip()
            pub_pem = str(entry.get("public_key_pem", "")).strip()
            if not kid or not actor or role not in ALLOWED_ROLES or not pub_pem:
                self.init_errors.append(f"TRUST_ROOT_INVALID_KEY_METADATA: {kid or '<missing>'}")
                continue
            if kid in self.keys:
                self.init_errors.append(f"TRUST_ROOT_DUPLICATE_KEY_ID: {kid}")
                continue
            try:
                pub = serialization.load_pem_public_key(pub_pem.encode("utf-8"))
                if not isinstance(pub, Ed25519PublicKey):
                    raise TypeError("Non-Ed25519 public key")
            except Exception as exc:
                self.init_errors.append(f"TRUST_ROOT_INVALID_PUBLIC_KEY ({kid}): {exc}")
                continue
            self.keys[kid] = {**entry, "_public_key": pub}

    @property
    def is_provisioned(self) -> bool:
        return len(self.init_errors) == 0 and len(self.keys) > 0

    def verify_signed_receipt(
        self,
        receipt: Dict[str, Any],
        *,
        allowed_roles: Optional[Sequence[str]] = None,
        expected_envelope_schema: str = SIGNED_RECEIPT_SCHEMA,
        now_utc: Optional[datetime] = None,
    ) -> VerificationResult:
        if not self.is_provisioned:
            return VerificationResult(False, "TRUST_VERIFIER_NOT_PROVISIONED", list(self.init_errors))

        if not isinstance(receipt, dict):
            return VerificationResult(False, "INVALID_RECEIPT_FORMAT", ["Receipt must be a JSON object"])

        if receipt.get("schema") != expected_envelope_schema:
            return VerificationResult(
                False,
                "INVALID_RECEIPT_SCHEMA",
                [f"Expected schema {expected_envelope_schema}, got {receipt.get('schema')!r}"],
            )

        kid = str(receipt.get("key_id", "")).strip()
        role = str(receipt.get("role", "")).strip()
        actor = str(receipt.get("actor_id", "")).strip()
        signed_ts = parse_utc(receipt.get("signed_utc"))
        claimed_sha = str(receipt.get("payload_sha256", "")).strip()
        sig_b64 = str(receipt.get("signature_b64", "")).strip()
        payload = receipt.get("payload")

        if not kid or kid not in self.keys:
            return VerificationResult(False, "UNKNOWN_KEY_ID", [f"Unregistered key_id: {kid!r}"])

        key_entry = self.keys[kid]
        if self.production_mode and bool(key_entry.get("is_test_key", False)):
            return VerificationResult(False, "TEST_KEY_REJECTED_IN_PRODUCTION", [f"Test key rejected: {kid}"])

        if kid in self.revoked_key_ids or str(key_entry.get("status", "active")).lower() == "revoked":
            return VerificationResult(False, "KEY_REVOKED", [f"Key {kid} is revoked"])

        now = now_utc or datetime.now(timezone.utc)
        exp = parse_utc(key_entry.get("expires_utc"))
        if exp is not None and exp <= now:
            return VerificationResult(False, "KEY_EXPIRED", [f"Key {kid} expired at {exp.isoformat()}"])

        if key_entry["role"] != role:
            return VerificationResult(
                False,
                "ROLE_MISMATCH",
                [f"Receipt role {role!r} does not match registered role {key_entry['role']!r} for {kid}"],
            )
        if allowed_roles is not None and role not in allowed_roles:
            return VerificationResult(
                False,
                "WRONG_REVIEWER_ROLE",
                [f"Role {role!r} is not permitted; allowed={list(allowed_roles)}"],
            )
        if key_entry["actor_id"] != actor:
            return VerificationResult(
                False,
                "ACTOR_MISMATCH",
                [f"Receipt actor {actor!r} does not match registered actor {key_entry['actor_id']!r}"],
            )
        if signed_ts is None:
            return VerificationResult(False, "INVALID_SIGNATURE_TIMESTAMP", ["Missing or invalid signed_utc"])
        if not SHA256_RE.match(claimed_sha):
            return VerificationResult(False, "INVALID_PAYLOAD_HASH", ["payload_sha256 must be 64 lowercase hex"])
        if not isinstance(payload, dict):
            return VerificationResult(False, "INVALID_PAYLOAD", ["payload must be a JSON object"])

        actual_sha = canonical_payload_sha256(payload)
        if actual_sha != claimed_sha:
            return VerificationResult(
                False,
                "TAMPERED_PAYLOAD",
                [f"Payload SHA-256 mismatch: claimed={claimed_sha}, actual={actual_sha}"],
            )

        signing_input = canonical_json_bytes({
            "schema": expected_envelope_schema,
            "key_id": kid,
            "role": role,
            "actor_id": actor,
            "signed_utc": receipt["signed_utc"],
            "payload_sha256": claimed_sha,
        })
        try:
            sig_bytes = base64.b64decode(sig_b64.encode("ascii"), validate=True)
            key_entry["_public_key"].verify(sig_bytes, signing_input)
        except (ValueError, InvalidSignature) as exc:
            return VerificationResult(False, "INVALID_SIGNATURE", [f"Signature verification failed: {exc}"])

        return VerificationResult(
            True,
            "VALID_SIGNATURE",
            details={
                "key_id": kid,
                "role": role,
                "actor_id": actor,
                "payload_sha256": actual_sha,
            },
        )

    def verify_reviewer_independence(
        self,
        receipt_a: Dict[str, Any],
        receipt_b: Dict[str, Any],
        *,
        now_utc: Optional[datetime] = None,
    ) -> VerificationResult:
        res_a = self.verify_signed_receipt(receipt_a, allowed_roles=("reviewer_a",), now_utc=now_utc)
        if not res_a.valid:
            return VerificationResult(False, f"REVIEWER_A_{res_a.code}", res_a.errors)
        res_b = self.verify_signed_receipt(receipt_b, allowed_roles=("reviewer_b",), now_utc=now_utc)
        if not res_b.valid:
            return VerificationResult(False, f"REVIEWER_B_{res_b.code}", res_b.errors)

        errors: List[str] = []
        if receipt_a["key_id"] == receipt_b["key_id"]:
            errors.append("DUPLICATE_REVIEWER_KEY_ID: Reviewer A and B share key_id")
        if receipt_a["actor_id"].strip().lower() == receipt_b["actor_id"].strip().lower():
            errors.append("DUPLICATE_REVIEWER_IDENTITY: Reviewer A and B share actor_id")
        pa, pb = receipt_a["payload"], receipt_b["payload"]
        if pa.get("video_id") != pb.get("video_id"):
            errors.append("VIDEO_ID_MISMATCH between Reviewer A and Reviewer B")
        if pa.get("source_sha256") != pb.get("source_sha256"):
            errors.append("SOURCE_HASH_MISMATCH between Reviewer A and Reviewer B")
        if not pa.get("blind_attestation") or not pb.get("blind_attestation"):
            errors.append("BLIND_ATTESTATION_REQUIRED for both independent reviewers")

        if errors:
            return VerificationResult(False, "REVIEWER_INDEPENDENCE_FAILED", errors)
        return VerificationResult(
            True,
            "INDEPENDENT_REVIEW_PAIR_VALID",
            details={
                "video_id": pa.get("video_id"),
                "reviewer_a": receipt_a["actor_id"],
                "reviewer_b": receipt_b["actor_id"],
                "receipt_a_sha256": res_a.details["payload_sha256"],
                "receipt_b_sha256": res_b.details["payload_sha256"],
            },
        )

    def verify_canonical_source_receipt(
        self,
        receipt: Dict[str, Any],
        *,
        expected_video_id: str,
        expected_source_sha256: str,
        now_utc: Optional[datetime] = None,
    ) -> VerificationResult:
        res = self.verify_signed_receipt(
            receipt, allowed_roles=("project_owner", "trust_admin"), now_utc=now_utc
        )
        if not res.valid:
            return res
        p = receipt["payload"]
        errors: List[str] = []
        if p.get("video_id") != expected_video_id:
            errors.append(f"WRONG_VIDEO_ID: expected {expected_video_id}, got {p.get('video_id')!r}")
        if p.get("source_sha256") != expected_source_sha256:
            errors.append(f"WRONG_SOURCE_HASH: expected {expected_source_sha256}, got {p.get('source_sha256')!r}")
        if p.get("rights_verified") is not True:
            errors.append("SOURCE_RIGHTS_NOT_VERIFIED")
        if p.get("eof_status") != "NORMAL_EOF":
            errors.append(f"INVALID_EOF_STATUS: {p.get('eof_status')!r}")
        if errors:
            return VerificationResult(False, "CANONICAL_SOURCE_INVALID", errors)
        return VerificationResult(True, "CANONICAL_SOURCE_VALID", details=res.details)

    def verify_adjudication_receipt(
        self,
        adjudication_receipt: Dict[str, Any],
        receipt_a: Dict[str, Any],
        receipt_b: Dict[str, Any],
        *,
        now_utc: Optional[datetime] = None,
    ) -> VerificationResult:
        pair_res = self.verify_reviewer_independence(receipt_a, receipt_b, now_utc=now_utc)
        if not pair_res.valid:
            return pair_res
        adj_res = self.verify_signed_receipt(
            adjudication_receipt, allowed_roles=("adjudicator",), now_utc=now_utc
        )
        if not adj_res.valid:
            return adj_res
        p = adjudication_receipt["payload"]
        errors: List[str] = []
        adj_actor = adjudication_receipt["actor_id"].strip().lower()
        if adj_actor in {
            receipt_a["actor_id"].strip().lower(),
            receipt_b["actor_id"].strip().lower(),
        }:
            errors.append("ADJUDICATOR_NOT_INDEPENDENT_OF_REVIEWERS")
        if p.get("reviewer_a_payload_sha256") != pair_res.details["receipt_a_sha256"]:
            errors.append("ADJUDICATION_MISSING_OR_MISMATCHED_REVIEWER_A_HASH")
        if p.get("reviewer_b_payload_sha256") != pair_res.details["receipt_b_sha256"]:
            errors.append("ADJUDICATION_MISSING_OR_MISMATCHED_REVIEWER_B_HASH")
        if p.get("video_id") != pair_res.details["video_id"]:
            errors.append("ADJUDICATION_VIDEO_ID_MISMATCH")
        if errors:
            return VerificationResult(False, "ADJUDICATION_INVALID", errors)
        return VerificationResult(True, "ADJUDICATION_VALID", details=adj_res.details)

    def verify_exposure_eligibility_receipt(
        self,
        receipt: Dict[str, Any],
        *,
        required_target_sec: float = 18000.0,
        now_utc: Optional[datetime] = None,
    ) -> VerificationResult:
        res = self.verify_signed_receipt(
            receipt, allowed_roles=("project_owner", "trust_admin", "adjudicator"), now_utc=now_utc
        )
        if not res.valid:
            return res
        p = receipt["payload"]
        errors: List[str] = []
        if p.get("split") != "validation":
            errors.append(f"EXPOSURE_WRONG_SPLIT: {p.get('split')!r}")
        if p.get("rights_verified") is not True:
            errors.append("EXPOSURE_RIGHTS_NOT_VERIFIED")
        if p.get("privacy_cleared") is not True:
            errors.append("EXPOSURE_PRIVACY_NOT_CLEARED")
        if p.get("decode_verified") is not True:
            errors.append("EXPOSURE_DECODE_NOT_VERIFIED")
        intervals = p.get("eligible_intervals")
        if not isinstance(intervals, list) or not intervals:
            errors.append("EXPOSURE_NO_SIGNED_INTERVALS")
            total_sec = 0.0
        else:
            total_sec = 0.0
            for iv in intervals:
                s = float(iv.get("start_sec", 0.0))
                e = float(iv.get("end_sec", 0.0))
                if e <= s:
                    errors.append(f"INVALID_INTERVAL: {iv}")
                else:
                    total_sec += e - s
        if total_sec < required_target_sec:
            errors.append(
                f"EXPOSURE_BELOW_TARGET: {total_sec:.2f}s < {required_target_sec:.2f}s"
            )
        if errors:
            return VerificationResult(
                False,
                "EXPOSURE_INELIGIBLE",
                errors,
                details={"admissible_exposure_sec": round(total_sec, 3)},
            )
        return VerificationResult(
            True,
            "EXPOSURE_ELIGIBLE",
            details={"admissible_exposure_sec": round(total_sec, 3), **res.details},
        )

    def verify_permit(
        self,
        permit: Dict[str, Any],
        *,
        expected_operation: str,
        expected_checkpoint_sha256: str,
        expected_dataset_sha256: str,
        expected_config_sha256: Optional[str] = None,
        now_utc: Optional[datetime] = None,
    ) -> VerificationResult:
        res = self.verify_signed_receipt(
            permit,
            allowed_roles=("permit_issuer", "project_owner"),
            expected_envelope_schema=PERMIT_SCHEMA,
            now_utc=now_utc,
        )
        if not res.valid:
            return res
        p = permit["payload"]
        errors: List[str] = []
        permit_id = str(p.get("permit_id", "")).strip()
        if not permit_id:
            errors.append("PERMIT_ID_MISSING")
        elif permit_id in self.revoked_permit_ids:
            errors.append(f"PERMIT_REVOKED: {permit_id}")
        now = now_utc or datetime.now(timezone.utc)
        exp = parse_utc(p.get("expires_utc"))
        if exp is None or exp <= now:
            errors.append(f"PERMIT_EXPIRED: {p.get('expires_utc')!r}")
        if p.get("operation") != expected_operation:
            errors.append(f"PERMIT_WRONG_OPERATION: expected {expected_operation!r}, got {p.get('operation')!r}")
        if p.get("checkpoint_sha256") != expected_checkpoint_sha256:
            errors.append(
                f"WRONG_CHECKPOINT_HASH: expected {expected_checkpoint_sha256}, got {p.get('checkpoint_sha256')!r}"
            )
        if p.get("dataset_manifest_sha256") != expected_dataset_sha256:
            errors.append(
                f"WRONG_DATASET_HASH: expected {expected_dataset_sha256}, got {p.get('dataset_manifest_sha256')!r}"
            )
        if expected_config_sha256 is not None and p.get("config_sha256") != expected_config_sha256:
            errors.append(
                f"WRONG_CONFIG_HASH: expected {expected_config_sha256}, got {p.get('config_sha256')!r}"
            )
        if errors:
            return VerificationResult(False, "PERMIT_REJECTED", errors)
        return VerificationResult(True, "PERMIT_VALID", details={"permit_id": permit_id, **res.details})


def evaluate_scientific_gate_bundle(
    trust_root_path: Optional[Path],
    bundle_path: Optional[Path],
    *,
    production_mode: bool = True,
    required_positive_events: int = 5,
    required_exposure_sec: float = 18000.0,
    now_utc: Optional[datetime] = None,
    scope_path: Optional[Path] = None,
    scope_sha256: Optional[str] = None,
    trust_root_sha256: Optional[str] = None,
    artifact_paths: Optional[Dict[str, Path]] = None,
) -> Dict[str, Any]:
    """Fail-closed Scientific Gate verification against a provisioned Trust Root."""
    if any(value is not None for value in (scope_path, scope_sha256, trust_root_sha256, artifact_paths)):
        from src.scientific_gate_scope import evaluate_bound_scope

        return evaluate_bound_scope(trust_root_path, bundle_path, scope_path=scope_path,
            scope_sha256=scope_sha256, trust_root_sha256=trust_root_sha256, artifact_paths=artifact_paths,
            production_mode=production_mode, required_positive_events=required_positive_events,
            required_exposure_sec=required_exposure_sec, now_utc=now_utc)
    verifier = TrustVerifier.from_file(trust_root_path, production_mode=production_mode)
    blockers: List[str] = []

    if not verifier.is_provisioned:
        blockers.extend(verifier.init_errors)
        return {
            "status": "BLOCKED",
            "phase_3_eligible": False,
            "trust_verification_status": "TRUST_VERIFIER_NOT_PROVISIONED",
            "blockers": blockers,
            "verified_positive_events": 0,
            "admissible_negative_exposure_sec": 0.0,
        }

    if bundle_path is None or not Path(bundle_path).exists():
        blockers.append("SIGNED_EVIDENCE_BUNDLE_MISSING")
        return {
            "status": "BLOCKED",
            "phase_3_eligible": False,
            "trust_verification_status": "TRUST_ROOT_PROVISIONED_EVIDENCE_INCOMPLETE",
            "blockers": blockers,
            "verified_positive_events": 0,
            "admissible_negative_exposure_sec": 0.0,
        }

    try:
        bundle = json.loads(Path(bundle_path).read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, ValueError):
        bundle = None
    if not isinstance(bundle, dict) or not isinstance(bundle.get("positive_reviews", []), list):
        return {
            "status": "BLOCKED",
            "phase_3_eligible": False,
            "trust_verification_status": "BLOCKED_BY_VERIFIER",
            "blockers": ["SIGNED_EVIDENCE_BUNDLE_INVALID"],
            "verified_positive_events": 0,
            "admissible_negative_exposure_sec": 0.0,
        }

    # 1. Verify positive signed review pairs + canonical source receipts
    verified_pos = 0
    for item in bundle.get("positive_reviews", []):
        src_res = verifier.verify_canonical_source_receipt(
            item.get("canonical_source_receipt", {}),
            expected_video_id=item.get("video_id", ""),
            expected_source_sha256=item.get("expected_source_sha256", ""),
            now_utc=now_utc,
        )
        pair_res = verifier.verify_reviewer_independence(
            item.get("reviewer_a_receipt", {}),
            item.get("reviewer_b_receipt", {}),
            now_utc=now_utc,
        )
        if src_res.valid and pair_res.valid:
            verified_pos += 1
        else:
            blockers.extend(src_res.errors + pair_res.errors)

    if verified_pos < required_positive_events:
        blockers.append(f"INSUFFICIENT_POSITIVE_EVENTS: {verified_pos}/{required_positive_events}")

    # 2. Verify exposure eligibility receipt
    exp_receipt = bundle.get("exposure_receipt")
    exp_sec = 0.0
    if exp_receipt is None:
        blockers.append("EXPOSURE_RECEIPT_MISSING")
    else:
        exp_res = verifier.verify_exposure_eligibility_receipt(
            exp_receipt, required_target_sec=required_exposure_sec, now_utc=now_utc
        )
        exp_sec = float(exp_res.details.get("admissible_exposure_sec", 0.0))
        if not exp_res.valid:
            blockers.extend(exp_res.errors)

    # 3. Verify Phase 3 permit
    permit_bundle = bundle.get("phase3_permit")
    expected_scope = bundle.get("expected_permit_scope", {})
    if permit_bundle is None:
        blockers.append("PHASE3_PERMIT_MISSING")
    else:
        p_res = verifier.verify_permit(
            permit_bundle,
            expected_operation="phase3_evaluation",
            expected_checkpoint_sha256=expected_scope.get("checkpoint_sha256", ""),
            expected_dataset_sha256=expected_scope.get("dataset_manifest_sha256", ""),
            expected_config_sha256=expected_scope.get("config_sha256"),
            now_utc=now_utc,
        )
        if not p_res.valid:
            blockers.extend(p_res.errors)

    # A signed submission is evidence, not the authority for expected scope.
    # Keep these checks diagnostic until evaluation is bound to an independently
    # pinned event set, cohort timeline, and checkpoint/dataset/config scope.
    blockers.append("AUTHORITATIVE_SCIENTIFIC_SCOPE_NOT_BOUND")
    return {
        "status": "BLOCKED",
        "phase_3_eligible": False,
        "trust_verification_status": "BLOCKED_BY_VERIFIER",
        "blockers": blockers,
        "verified_positive_events": 0,
        "admissible_negative_exposure_sec": 0.0,
        "diagnostic_positive_receipt_count": verified_pos,
        "diagnostic_claimed_negative_exposure_sec": exp_sec,
    }
