"""Unit tests for FireWatch Ed25519 Trust Verifier and Provisioning CLI (Week 6 V12.2)."""

from __future__ import annotations

import json
import hashlib
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from scripts.week6 import provision_trust_root as cli
from src.scientific_gate_scope import SCOPE_SCHEMA
from src.trust_verifier import (
    PERMIT_SCHEMA,
    TRUST_ROOT_SCHEMA,
    TrustVerifier,
    canonical_payload_sha256,
    evaluate_scientific_gate_bundle,
    generate_ed25519_keypair,
    sign_payload,
)


def _make_trust_env(tmp_path: Path, *, environment: str = "production", is_test_key: bool = False):
    tmp_path.mkdir(parents=True, exist_ok=True)
    keys_meta = []
    privs = {}
    specs = [
        ("kid_owner", "project_owner", "owner_vn"),
        ("kid_rev_a", "reviewer_a", "reviewer_thien"),
        ("kid_rev_b", "reviewer_b", "reviewer_viet"),
        ("kid_adj", "adjudicator", "adjudicator_01"),
        ("kid_permit", "permit_issuer", "permit_admin"),
    ]
    for kid, role, actor in specs:
        priv_pem, pub_pem = generate_ed25519_keypair()
        privs[kid] = (priv_pem, role, actor)
        keys_meta.append({
            "key_id": kid,
            "role": role,
            "actor_id": actor,
            "public_key_pem": pub_pem.decode("utf-8"),
            "status": "active",
            "is_test_key": is_test_key,
            "created_utc": "2026-12-01T00:00:00+00:00",
            "expires_utc": "2027-12-01T00:00:00+00:00",
        })
    root_doc = {
        "schema": TRUST_ROOT_SCHEMA,
        "environment": environment,
        "keys": keys_meta,
        "revoked_key_ids": [],
        "revoked_permit_ids": [],
    }
    root_path = tmp_path / "trust_root.json"
    root_path.write_text(json.dumps(root_doc, indent=2), encoding="utf-8")
    return root_path, root_doc, privs


def _sign(privs, kid: str, payload: dict, *, schema: str = "firewatch-signed-receipt-v1") -> dict:
    priv_pem, role, actor = privs[kid]
    return sign_payload(
        payload,
        private_key_pem=priv_pem,
        key_id=kid,
        role=role,
        actor_id=actor,
        envelope_schema=schema,
    )


def test_bound_scientific_gate(tmp_path):
    root_path, _, keys = _make_trust_env(tmp_path, environment="test", is_test_key=True)
    files = {}

    def add(name, data):
        path = tmp_path / name.replace(":", "_")
        path.write_bytes(data)
        files[name] = path
        return hashlib.sha256(data).hexdigest()

    def document(name, payload):
        path = tmp_path / name
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path, hashlib.sha256(path.read_bytes()).hexdigest()

    docs = {}
    for video in ("P", "N"):
        source = add("source:" + video, video.encode())
        timeline = add("timeline:" + video, json.dumps({
            "source_sha256": source, "frame_pts": [0, 1, 4, 8], "end_pts": 10, "time_base": [1, 1],
        }).encode())
        docs[video] = {"source_sha256": source, "timeline_sha256": timeline}
    artifacts = {name: add(name, name.encode()) for name in (
        "dataset_manifest", "experiment_config", "checkpoint:m0", "checkpoint:strategy_c",
    )}
    root_pin = hashlib.sha256(root_path.read_bytes()).hexdigest()
    scope = _sign(keys, "kid_owner", {
        "schema": SCOPE_SCHEMA, "trust_root_sha256": root_pin, "split": "validation",
        "media": docs, "artifacts": artifacts,
        "positive_events": {"E": {"video_id": "P", "label": "FIRE", "intervals_pts": [[1, 8]]}},
        "negative_cohort": {"N": {"physical_source_group": "negative-camera", "split_isolated": True,
                                 "eligible_windows_pts": [[0, 10]]}},
    })
    scope_path, scope_pin = document("scope.json", scope)
    scope_payload_pin = scope["payload_sha256"]

    def pair(video, event, decision, windows):
        shared = {"video_id": video, **docs[video], "event_id": event,
                  "scope_payload_sha256": scope_payload_pin, "blind_attestation": True,
                  "full_view_attestation": True, "decision": decision, "intervals_pts": windows, "revision": 1}
        return {f"reviewer_{slot}_receipt": _sign(keys, f"kid_rev_{slot}",
                     {**shared, "review_id": video + slot, "reviewer_actor_id": keys[f"kid_rev_{slot}"][2],
                      "reviewer_slot": reviewer_slot, "review_statement_sha256": "a" * 64})
                for slot, reviewer_slot in (("a", "annotator_01"), ("b", "annotator_02"))}

    permit_payload = {"permit_id": "FIXTURE", "operation": "phase3_evaluation", "split": "validation",
                      "scope_payload_sha256": scope_payload_pin,
                      "expires_utc": (datetime.now(timezone.utc) + timedelta(days=2)).isoformat(),
                      "checkpoint_sha256": artifacts["checkpoint:strategy_c"],
                      "dataset_manifest_sha256": artifacts["dataset_manifest"],
                      "config_sha256": artifacts["experiment_config"]}
    bundle = {
        "scope_payload_sha256": scope_payload_pin,
        "canonical_sources": {video: _sign(keys, "kid_owner", {
            "video_id": video, **info, "eof_status": "NORMAL_EOF", "rights_verified": True,
            "privacy_cleared": True, "split": "validation"}) for video, info in docs.items()},
        "positive_reviews": {"E": pair("P", "E", "FIRE", [[1, 8]])},
        "negative_reviews": {"N": pair("N", None, "VERIFIED_NEGATIVE", [[0, 8], [4, 10], [0, 8]])},
        "phase3_permit": _sign(keys, "kid_permit", permit_payload, schema=PERMIT_SCHEMA),
    }

    def evaluate(payload, **options):
        bundle_path, _ = document("bundle.json", payload)
        args = dict(scope_path=scope_path, scope_sha256=scope_pin, trust_root_sha256=root_pin,
                    artifact_paths=files, production_mode=False, required_positive_events=1,
                    required_exposure_sec=10)
        return evaluate_scientific_gate_bundle(root_path, bundle_path, **(args | options))

    result = evaluate(bundle)
    assert result["phase_3_eligible"] is True
    assert result["verified_positive_events"] == 1
    assert result["admissible_negative_exposure_sec"] == 10
    assert evaluate(bundle, required_exposure_sec=11)["blockers"] == ["EXPOSURE_BELOW_TARGET"]
    assert evaluate(bundle, production_mode=True)["phase_3_eligible"] is False
    assert evaluate(bundle, scope_sha256="0" * 64)["blockers"] == ["SCIENTIFIC_SCOPE_PIN_MISMATCH"]
    assert evaluate(bundle, trust_root_sha256="0" * 64)["blockers"] == ["TRUST_ROOT_PIN_MISMATCH"]
    assert evaluate({**bundle, "expected_permit_scope": {}})["blockers"] == ["BUNDLE_SCOPE_MISMATCH"]
    assert evaluate({**bundle, "positive_reviews": {}})["blockers"] == ["REVIEW_COHORT_MISMATCH"]

    wrong = _sign(keys, "kid_permit", {**permit_payload, "scope_payload_sha256": "e" * 64}, schema=PERMIT_SCHEMA)
    assert evaluate({**bundle, "phase3_permit": wrong})["blockers"] == ["PERMIT_SCIENTIFIC_SCOPE_MISMATCH"]
    invalid_negative = pair("N", None, "VERIFIED_NEGATIVE", [[0, 9]])
    assert evaluate({**bundle, "negative_reviews": {"N": invalid_negative}})["blockers"] == ["INVALID_NATIVE_INTERVALS"]
    files["source:P"].write_bytes(b"changed")
    assert evaluate(bundle)["blockers"] == ["ARTIFACT_PIN_MISMATCH:source:P"]
    root = json.loads(root_path.read_bytes())
    root["keys"][2]["public_key_pem"] = root["keys"][1]["public_key_pem"]
    _, duplicated_pin = document("trust_root.json", root)
    assert evaluate(bundle, trust_root_sha256=duplicated_pin)["blockers"] == ["DUPLICATE_TRUST_PUBLIC_KEY"]



def test_missing_trust_root_fails_closed(tmp_path: Path):
    res = evaluate_scientific_gate_bundle(tmp_path / "missing_root.json", None, production_mode=True)
    assert res["status"] == "BLOCKED"
    assert res["phase_3_eligible"] is False
    assert res["trust_verification_status"] == "TRUST_VERIFIER_NOT_PROVISIONED"


def test_pts_approval_payload_pins_exact_ledger_and_unique_cases(tmp_path):
    ledger = tmp_path / "pts.csv"
    ledger.write_text("case_id,proposed_native_pts_s\nERR_001,1\nERR_002,2\n")
    pinned = cli.pts_approval_payload(ledger, ["ERR_002", "ERR_001"])
    assert pinned["approved_case_ids"] == ["ERR_001", "ERR_002"]
    with pytest.raises(ValueError, match="INVALID_PTS_APPROVAL_CASE_SET"):
        cli.pts_approval_payload(ledger, ["ERR_001", "ERR_001"])
    ledger.write_text("case_id,proposed_native_pts_s\nERR_001,3\nERR_002,2\n")
    assert cli.pts_approval_payload(ledger, ["ERR_001", "ERR_002"]) != pinned


def test_test_trust_root_and_test_keys_rejected_in_production(tmp_path: Path):
    test_root, _, privs = _make_trust_env(tmp_path / "env_test", environment="test", is_test_key=False)
    v = TrustVerifier.from_file(test_root, production_mode=True)
    assert not v.is_provisioned
    assert any("TEST_TRUST_ROOT_REJECTED_IN_PRODUCTION" in e for e in v.init_errors)

    tk_root, _, tk_privs = _make_trust_env(tmp_path / "key_test", environment="production", is_test_key=True)
    v2 = TrustVerifier.from_file(tk_root, production_mode=True)
    rec = _sign(tk_privs, "kid_owner", {"video_id": "POS_07"})
    r = v2.verify_signed_receipt(rec)
    assert not r.valid and r.code == "TEST_KEY_REJECTED_IN_PRODUCTION"


def test_valid_signed_receipt_and_tampered_payload_and_invalid_signature(tmp_path: Path):
    root_path, _, privs = _make_trust_env(tmp_path)
    verifier = TrustVerifier.from_file(root_path, production_mode=True)

    payload = {"video_id": "POS_07", "source_sha256": "a" * 64, "rights_verified": True, "eof_status": "NORMAL_EOF"}
    rec = _sign(privs, "kid_owner", payload)

    ok = verifier.verify_canonical_source_receipt(rec, expected_video_id="POS_07", expected_source_sha256="a" * 64)
    assert ok.valid and ok.code == "CANONICAL_SOURCE_VALID"

    # Tampered payload
    tampered = json.loads(json.dumps(rec))
    tampered["payload"]["rights_verified"] = False
    r_tamp = verifier.verify_signed_receipt(tampered)
    assert not r_tamp.valid and r_tamp.code == "TAMPERED_PAYLOAD"

    # Invalid signature
    bad_sig = json.loads(json.dumps(rec))
    bad_sig["signature_b64"] = "A" * 86 + "=="
    r_sig = verifier.verify_signed_receipt(bad_sig)
    assert not r_sig.valid and r_sig.code == "INVALID_SIGNATURE"


def test_wrong_reviewer_role_and_duplicate_reviewer_identity(tmp_path: Path):
    root_path, root_doc, privs = _make_trust_env(tmp_path)
    verifier = TrustVerifier.from_file(root_path, production_mode=True)

    # Wrong role (reviewer_a trying to sign canonical source)
    rec_wrong_role = _sign(privs, "kid_rev_a", {"video_id": "POS_07", "source_sha256": "a" * 64, "rights_verified": True, "eof_status": "NORMAL_EOF"})
    r_role = verifier.verify_canonical_source_receipt(rec_wrong_role, expected_video_id="POS_07", expected_source_sha256="a" * 64)
    assert not r_role.valid and r_role.code == "WRONG_REVIEWER_ROLE"

    # Duplicate reviewer identity (two keys with same actor_id)
    dup_priv, dup_pub = generate_ed25519_keypair()
    root_doc["keys"].append({
        "key_id": "kid_rev_b_dup",
        "role": "reviewer_b",
        "actor_id": "reviewer_thien",  # SAME actor as reviewer_a!
        "public_key_pem": dup_pub.decode("utf-8"),
        "status": "active",
        "is_test_key": False,
    })
    root_path.write_text(json.dumps(root_doc, indent=2), encoding="utf-8")
    v_dup = TrustVerifier.from_file(root_path, production_mode=True)

    rec_a = _sign(privs, "kid_rev_a", {"video_id": "POS_07", "source_sha256": "a" * 64, "blind_attestation": True})
    rec_b_dup = sign_payload(
        {"video_id": "POS_07", "source_sha256": "a" * 64, "blind_attestation": True},
        private_key_pem=dup_priv,
        key_id="kid_rev_b_dup",
        role="reviewer_b",
        actor_id="reviewer_thien",
    )
    r_dup = v_dup.verify_reviewer_independence(rec_a, rec_b_dup)
    assert not r_dup.valid and r_dup.code == "REVIEWER_INDEPENDENCE_FAILED"
    assert any("DUPLICATE_REVIEWER_IDENTITY" in e for e in r_dup.errors)


def test_wrong_source_hash_and_adjudication_validation(tmp_path: Path):
    root_path, _, privs = _make_trust_env(tmp_path)
    verifier = TrustVerifier.from_file(root_path, production_mode=True)

    rec_src = _sign(privs, "kid_owner", {"video_id": "POS_07", "source_sha256": "a" * 64, "rights_verified": True, "eof_status": "NORMAL_EOF"})
    bad_src = verifier.verify_canonical_source_receipt(rec_src, expected_video_id="POS_07", expected_source_sha256="b" * 64)
    assert not bad_src.valid and any("WRONG_SOURCE_HASH" in e for e in bad_src.errors)

    rec_a = _sign(privs, "kid_rev_a", {"video_id": "VN_NEG_42", "source_sha256": "c" * 64, "blind_attestation": True})
    rec_b = _sign(privs, "kid_rev_b", {"video_id": "VN_NEG_42", "source_sha256": "c" * 64, "blind_attestation": True})
    rec_adj = _sign(privs, "kid_adj", {
        "video_id": "VN_NEG_42",
        "reviewer_a_payload_sha256": rec_a["payload_sha256"],
        "reviewer_b_payload_sha256": rec_b["payload_sha256"],
        "decision": "VERIFIED_NEGATIVE",
    })
    ok_adj = verifier.verify_adjudication_receipt(rec_adj, rec_a, rec_b)
    assert ok_adj.valid and ok_adj.code == "ADJUDICATION_VALID"


def test_permit_wrong_checkpoint_expired_and_revoked(tmp_path: Path):
    root_path, root_doc, privs = _make_trust_env(tmp_path)
    ckpt = "f" * 64
    ds = "d" * 64
    cfg = "e" * 64
    future = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    past = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()

    valid_permit = _sign(
        privs, "kid_permit",
        {"permit_id": "PRM_001", "operation": "phase3_evaluation", "checkpoint_sha256": ckpt, "dataset_manifest_sha256": ds, "config_sha256": cfg, "expires_utc": future},
        schema=PERMIT_SCHEMA,
    )
    verifier = TrustVerifier.from_file(root_path, production_mode=True)
    assert verifier.verify_permit(valid_permit, expected_operation="phase3_evaluation", expected_checkpoint_sha256=ckpt, expected_dataset_sha256=ds, expected_config_sha256=cfg).valid

    # Wrong checkpoint hash
    bad_ckpt = verifier.verify_permit(valid_permit, expected_operation="phase3_evaluation", expected_checkpoint_sha256="1" * 64, expected_dataset_sha256=ds, expected_config_sha256=cfg)
    assert not bad_ckpt.valid and any("WRONG_CHECKPOINT_HASH" in e for e in bad_ckpt.errors)

    # Expired permit
    exp_permit = _sign(
        privs, "kid_permit",
        {"permit_id": "PRM_002", "operation": "phase3_evaluation", "checkpoint_sha256": ckpt, "dataset_manifest_sha256": ds, "config_sha256": cfg, "expires_utc": past},
        schema=PERMIT_SCHEMA,
    )
    bad_exp = verifier.verify_permit(exp_permit, expected_operation="phase3_evaluation", expected_checkpoint_sha256=ckpt, expected_dataset_sha256=ds, expected_config_sha256=cfg)
    assert not bad_exp.valid and any("PERMIT_EXPIRED" in e for e in bad_exp.errors)

    # Revoked permit
    root_doc["revoked_permit_ids"].append("PRM_001")
    root_path.write_text(json.dumps(root_doc, indent=2), encoding="utf-8")
    verifier_rev = TrustVerifier.from_file(root_path, production_mode=True)
    bad_rev = verifier_rev.verify_permit(valid_permit, expected_operation="phase3_evaluation", expected_checkpoint_sha256=ckpt, expected_dataset_sha256=ds, expected_config_sha256=cfg)
    assert not bad_rev.valid and any("PERMIT_REVOKED" in e for e in bad_rev.errors)


def test_gate_remains_blocked_when_evidence_incomplete(tmp_path: Path):
    root_path, _, privs = _make_trust_env(tmp_path)
    # Only 1 positive event (needs 5) and exposure below 18000s
    bundle = {
        "positive_reviews": [{
            "video_id": "POS_07",
            "expected_source_sha256": "a" * 64,
            "canonical_source_receipt": _sign(privs, "kid_owner", {"video_id": "POS_07", "source_sha256": "a" * 64, "rights_verified": True, "eof_status": "NORMAL_EOF"}),
            "reviewer_a_receipt": _sign(privs, "kid_rev_a", {"video_id": "POS_07", "source_sha256": "a" * 64, "blind_attestation": True}),
            "reviewer_b_receipt": _sign(privs, "kid_rev_b", {"video_id": "POS_07", "source_sha256": "a" * 64, "blind_attestation": True}),
        }],
        "exposure_receipt": _sign(privs, "kid_owner", {
            "split": "validation",
            "rights_verified": True,
            "privacy_cleared": True,
            "decode_verified": True,
            "eligible_intervals": [{"video_id": "VN_NEG_03", "start_sec": 0.0, "end_sec": 1200.0}],
        }),
    }
    bpath = tmp_path / "bundle.json"
    bpath.write_text(json.dumps(bundle, indent=2), encoding="utf-8")
    res = evaluate_scientific_gate_bundle(root_path, bpath, production_mode=True)
    assert res["status"] == "BLOCKED"
    assert res["phase_3_eligible"] is False
    assert res["verified_positive_events"] == 0
    assert res["admissible_negative_exposure_sec"] == 0.0
    assert res["diagnostic_positive_receipt_count"] == 1
    assert res["diagnostic_claimed_negative_exposure_sec"] == 1200.0
    assert "AUTHORITATIVE_SCIENTIFIC_SCOPE_NOT_BOUND" in res["blockers"]
    assert any("INSUFFICIENT_POSITIVE_EVENTS" in b for b in res["blockers"])
    assert any("EXPOSURE_BELOW_TARGET" in b for b in res["blockers"])
    assert any("PHASE3_PERMIT_MISSING" in b for b in res["blockers"])


def test_gate_rejects_malformed_bundle(tmp_path: Path):
    root_path, _, _ = _make_trust_env(tmp_path)
    bundle = tmp_path / "bundle.json"
    for contents in ("[]", "{", '{"positive_reviews": {}}'):
        bundle.write_text(contents, encoding="utf-8")
        result = evaluate_scientific_gate_bundle(root_path, bundle)
        assert result["phase_3_eligible"] is False
        assert result["blockers"] == ["SIGNED_EVIDENCE_BUNDLE_INVALID"]


def test_cli_refuses_private_key_inside_repo(tmp_path: Path):
    root_path = tmp_path / "root.json"
    assert cli.main(["init-root", "--output", str(root_path), "--environment", "production"]) == 0
    repo_priv = Path(__file__).resolve().parents[1] / "temp_forbidden_priv.pem"
    with pytest.raises(PermissionError, match="Refusing to write private key inside repository"):
        cli.main([
            "keygen",
            "--trust-root", str(root_path),
            "--key-id", "kid_test_block",
            "--role", "project_owner",
            "--actor", "owner",
            "--private-out", str(repo_priv),
        ])
    assert not repo_priv.exists()
