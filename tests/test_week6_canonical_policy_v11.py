"""Targeted tests for V1.1 Trust Root, Native PTS Timelines, Canonical Policy & Receipt Verification."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from ground_truth_studio.canonical_page import verify_canonical_candidate
from scripts.week6 import canonical_policy_tool as cpt
from scripts.week6 import provision_trust_root as ptr
from src.scientific_gate_scope import ScopeError, pinned_json
from src.trust_verifier import evaluate_scientific_gate_bundle, sign_payload

REPO_ROOT = Path("D:/DACN_NCKH")
TIMELINES_DIR = REPO_ROOT / "reports/audits/week6/v1_1_trust_root_canonical_closure/timelines"
UNSIGNED_DIR = REPO_ROOT / "reports/audits/week6/v1_1_trust_root_canonical_closure/unsigned_payloads"
DOSSIER = json.loads(
    (REPO_ROOT / "reports/audits/week6/v12_6_final_execution/CANONICAL_AVI_DOSSIER.json").read_text(encoding="utf-8-sig")
)
CANDIDATES = {item["video_id"]: item for item in DOSSIER}


@pytest.fixture
def canonical_fixture(tmp_path: Path):
    """Build an isolated production-shaped trust root + policy in tmp_path (never touches D:\\FireWatch_Keys)."""
    root_path = tmp_path / "fixture_trust_root.json"
    priv_path = tmp_path / "fixture_owner.pem"
    assert ptr.main(["init-root", "--output", str(root_path), "--environment", "production"]) == 0
    assert ptr.main([
        "keygen",
        "--trust-root", str(root_path),
        "--key-id", "fixture_owner_kid",
        "--role", "project_owner",
        "--actor", "fixture_owner",
        "--private-out", str(priv_path),
        "--allow-test-path",
    ]) == 0
    policy_path = tmp_path / "canonical_policy.json"
    assert cpt.main([
        "build-policy",
        "--trust-root", str(root_path),
        "--timelines-dir", str(TIMELINES_DIR),
        "--output", str(policy_path),
    ]) == 0
    policy_bytes = policy_path.read_bytes()
    policy_pin = hashlib.sha256(policy_bytes).hexdigest()
    policy = pinned_json(policy_path, policy_pin, "CANONICAL_POLICY_PIN_MISMATCH")
    return root_path, priv_path, policy_path, policy_pin, policy


def _sign_pos(priv_path: Path, video_id: str, overrides: dict | None = None) -> dict:
    payload = json.loads((UNSIGNED_DIR / f"{video_id}_canonical_receipt_unsigned.json").read_text(encoding="utf-8-sig"))
    if overrides:
        payload.update(overrides)
    return sign_payload(
        payload,
        private_key_pem=priv_path.read_bytes(),
        key_id="fixture_owner_kid",
        role="project_owner",
        actor_id="fixture_owner",
    )


def test_v11_valid_signed_receipt_accepted_for_all_four_canonical_avis(canonical_fixture):
    _, priv_path, _, _, policy = canonical_fixture
    for vid in ("POS_07", "POS_08", "POS_17", "POS_18"):
        receipt = _sign_pos(priv_path, vid)
        verify_canonical_candidate(REPO_ROOT, CANDIDATES[vid], receipt, policy)


def test_v11_forged_signature_and_tampered_payload_rejected(canonical_fixture):
    _, priv_path, _, _, policy = canonical_fixture
    receipt = _sign_pos(priv_path, "POS_08")

    # Forged signature
    forged = json.loads(json.dumps(receipt))
    forged["signature_b64"] = "A" * 86 + "=="
    with pytest.raises(PermissionError, match="INVALID_SIGNATURE"):
        verify_canonical_candidate(REPO_ROOT, CANDIDATES["POS_08"], forged, policy)

    # Tampered payload
    tampered = json.loads(json.dumps(receipt))
    tampered["payload"]["rights_verified"] = False
    with pytest.raises(PermissionError, match="TAMPERED_PAYLOAD"):
        verify_canonical_candidate(REPO_ROOT, CANDIDATES["POS_08"], tampered, policy)


def test_v11_wrong_source_sha_wrong_timeline_sha_and_wrong_policy_pin_rejected(canonical_fixture):
    _, priv_path, policy_path, _, policy = canonical_fixture

    # Wrong AVI SHA-256
    bad_cand = {**CANDIDATES["POS_08"], "source_sha256": "0" * 64}
    with pytest.raises(ValueError, match="SHA-256"):
        verify_canonical_candidate(REPO_ROOT, bad_cand, _sign_pos(priv_path, "POS_08"), policy)

    # Wrong timeline SHA-256 in signed receipt
    bad_tl_receipt = _sign_pos(priv_path, "POS_08", {"timeline_sha256": "f" * 64})
    with pytest.raises(PermissionError, match="timeline"):
        verify_canonical_candidate(REPO_ROOT, CANDIDATES["POS_08"], bad_tl_receipt, policy)

    # Wrong split or privacy_cleared=False
    bad_split = _sign_pos(priv_path, "POS_08", {"split": "test"})
    with pytest.raises(PermissionError, match="Validation"):
        verify_canonical_candidate(REPO_ROOT, CANDIDATES["POS_08"], bad_split, policy)

    # Wrong policy pin
    with pytest.raises(ScopeError, match="CANONICAL_POLICY_PIN_MISMATCH"):
        pinned_json(policy_path, "a" * 64, "CANONICAL_POLICY_PIN_MISMATCH")


def test_v11_test_trust_root_rejected_and_gate_remains_fail_closed(tmp_path: Path):
    test_root = tmp_path / "test_root.json"
    assert ptr.main(["init-root", "--output", str(test_root), "--environment", "test"]) == 0
    with pytest.raises(ValueError, match="TEST_TRUST_ROOT_REJECTED_IN_PRODUCTION"):
        cpt.main([
            "build-policy",
            "--trust-root", str(test_root),
            "--timelines-dir", str(TIMELINES_DIR),
            "--output", str(tmp_path / "should_fail.json"),
        ])

    gate = evaluate_scientific_gate_bundle(tmp_path / "missing_prod_root.json", None, production_mode=True)
    assert gate["status"] == "BLOCKED"
    assert gate["phase_3_eligible"] is False
