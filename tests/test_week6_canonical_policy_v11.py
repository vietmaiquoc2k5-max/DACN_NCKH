"""Portable trust root, native PTS, canonical policy and receipt regression tests."""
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


@pytest.fixture
def canonical_fixture(tmp_path: Path, monkeypatch):
    """Supply synthetic source bytes to the real builder and verifier."""
    timelines = tmp_path / "timelines"
    timelines.mkdir()
    candidates, payloads = {}, {}
    for video_id in cpt.VIDEO_IDS:
        source = tmp_path / f"{video_id}.avi"
        source.write_bytes(f"Synthetic canonical hash fixture {video_id}".encode())
        source_sha = hashlib.sha256(source.read_bytes()).hexdigest()
        native = json.dumps({"source_sha256": source_sha, "frame_pts": [0, 1, 3, 4],
                             "end_pts": 5, "time_base": [1, 10]}).encode()
        (timelines / f"{video_id}_native_timeline.json").write_bytes(native)
        candidates[video_id] = {"video_id": video_id, "path": source.name, "source_sha256": source_sha}
        payloads[video_id] = {"video_id": video_id, "source_sha256": source_sha,
                              "timeline_sha256": hashlib.sha256(native).hexdigest(),
                              "eof_status": "NORMAL_EOF", "rights_verified": True,
                              "privacy_cleared": True, "split": "validation"}
    monkeypatch.setattr(cpt, "_load_dossier", lambda: candidates)
    root_path = tmp_path / "fixture_trust_root.json"
    priv_path = tmp_path / "fixture_owner.pem"
    assert ptr.main(["init-root", "--output", str(root_path), "--environment", "production"]) == 0
    assert ptr.main([
        "keygen", "--trust-root", str(root_path), "--key-id", "fixture_owner_kid",
        "--role", "project_owner", "--actor", "fixture_owner",
        "--private-out", str(priv_path), "--allow-test-path",
    ]) == 0
    policy_path = tmp_path / "canonical_policy.json"
    assert cpt.main([
        "build-policy", "--trust-root", str(root_path),
        "--timelines-dir", str(timelines), "--output", str(policy_path),
    ]) == 0
    policy_pin = hashlib.sha256(policy_path.read_bytes()).hexdigest()
    policy = pinned_json(policy_path, policy_pin, "CANONICAL_POLICY_PIN_MISMATCH")
    return tmp_path, candidates, payloads, priv_path, policy_path, policy


def _sign_pos(priv_path: Path, payload: dict, overrides: dict | None = None) -> dict:
    return sign_payload(
        payload | (overrides or {}),
        private_key_pem=priv_path.read_bytes(),
        key_id="fixture_owner_kid",
        role="project_owner",
        actor_id="fixture_owner",
    )


def test_v11_valid_signed_receipt_accepted_for_all_four_canonical_avis(canonical_fixture):
    root, candidates, payloads, priv_path, _, policy = canonical_fixture
    for vid in ("POS_07", "POS_08", "POS_17", "POS_18"):
        receipt = _sign_pos(priv_path, payloads[vid])
        verify_canonical_candidate(root, candidates[vid], receipt, policy)


def test_v11_forged_signature_and_tampered_payload_rejected(canonical_fixture):
    root, candidates, payloads, priv_path, _, policy = canonical_fixture
    receipt = _sign_pos(priv_path, payloads["POS_08"])
    forged = json.loads(json.dumps(receipt))
    forged["signature_b64"] = "A" * 86 + "=="
    with pytest.raises(PermissionError, match="INVALID_SIGNATURE"):
        verify_canonical_candidate(root, candidates["POS_08"], forged, policy)

    tampered = json.loads(json.dumps(receipt))
    tampered["payload"]["rights_verified"] = False
    with pytest.raises(PermissionError, match="TAMPERED_PAYLOAD"):
        verify_canonical_candidate(root, candidates["POS_08"], tampered, policy)


def test_v11_wrong_source_sha_wrong_timeline_sha_and_wrong_policy_pin_rejected(canonical_fixture):
    root, candidates, payloads, priv_path, policy_path, policy = canonical_fixture
    payload = payloads["POS_08"]
    bad_cand = {**candidates["POS_08"], "source_sha256": "0" * 64}
    with pytest.raises(ValueError, match="SHA-256"):
        verify_canonical_candidate(root, bad_cand, _sign_pos(priv_path, payload), policy)

    bad_tl_receipt = _sign_pos(priv_path, payload, {"timeline_sha256": "f" * 64})
    with pytest.raises(PermissionError, match="timeline"):
        verify_canonical_candidate(root, candidates["POS_08"], bad_tl_receipt, policy)

    bad_split = _sign_pos(priv_path, payload, {"split": "test"})
    with pytest.raises(PermissionError, match="Validation"):
        verify_canonical_candidate(root, candidates["POS_08"], bad_split, policy)

    with pytest.raises(ScopeError, match="CANONICAL_POLICY_PIN_MISMATCH"):
        pinned_json(policy_path, "a" * 64, "CANONICAL_POLICY_PIN_MISMATCH")


def test_v11_test_trust_root_rejected_and_gate_remains_fail_closed(tmp_path: Path):
    test_root = tmp_path / "test_root.json"
    assert ptr.main(["init-root", "--output", str(test_root), "--environment", "test"]) == 0
    with pytest.raises(ValueError, match="TEST_TRUST_ROOT_REJECTED_IN_PRODUCTION"):
        cpt.main([
            "build-policy", "--trust-root", str(test_root), "--timelines-dir", str(tmp_path),
            "--output", str(tmp_path / "should_fail.json"),
        ])
    gate = evaluate_scientific_gate_bundle(tmp_path / "missing_prod_root.json", None, production_mode=True)
    assert gate["status"] == "BLOCKED"
    assert gate["phase_3_eligible"] is False


def test_canonical_page_uses_application_dossier_with_separate_media_root(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest
    from ground_truth_studio import canonical_page

    app_root = tmp_path / "application"
    media_root = tmp_path / "media"
    media_root.mkdir()
    dossier = app_root / canonical_page.DOSSIER
    dossier.parent.mkdir(parents=True)
    dossier.write_text(json.dumps([
        {"video_id": vid, "path": f"{vid}.avi", "source_sha256": "0" * 64, "metadata": {}}
        for vid in canonical_page.VIDEO_IDS
    ]), encoding="utf-8")
    monkeypatch.setattr(canonical_page, "ROOT", app_root)
    monkeypatch.delenv("GT_CANONICAL_REVIEW_POLICY", raising=False)
    monkeypatch.delenv("GT_CANONICAL_REVIEW_POLICY_SHA256", raising=False)
    app = AppTest.from_string(f"""
from pathlib import Path
from types import SimpleNamespace
from ground_truth_studio.canonical_page import canonical_source_page
repo = SimpleNamespace(settings=SimpleNamespace(repo=Path({str(media_root)!r})), actor=lambda *_: None)
canonical_source_page(repo, 'fixture-only')
""").run()
    assert list(app.selectbox[0].options) == list(canonical_page.VIDEO_IDS)
    assert not app.error and not app.exception
