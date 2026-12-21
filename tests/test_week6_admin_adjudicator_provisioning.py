"""Isolated fixture tests covering AUTH-01..09, POS08-01..05, SOURCE-01..03, ADJ-01..02, DB-01..02, GATE-01."""

from __future__ import annotations

import hashlib
import json
import shutil
import sqlite3
import uuid
from pathlib import Path

import pytest

from ground_truth_studio.adjudication_service import AdjudicationService
from ground_truth_studio.canonical_page import verify_canonical_candidate
from ground_truth_studio.config import Settings
from ground_truth_studio.remediation_workflows import (
    intake_receipts,
    pending_pos08_amendments,
    request_pos08_amendment,
)
from ground_truth_studio.review_repository import ConflictError, ReviewRepository
from src.trust_verifier import evaluate_scientific_gate_bundle

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def isolated_repo():
    """Create a 100% isolated private SQLite repository under .tools/ without touching production DB."""
    private_dir = REPO_ROOT / ".tools" / f"pytest_admin_prov_{uuid.uuid4().hex}"
    settings = Settings(REPO_ROOT, private_dir)
    repo = ReviewRepository(settings)
    repo.provision("rev_a", "PERSON_REAL_A", "annotator_01", "StrongPass_A_2026!", "ID_CHECK_A")
    repo.provision("rev_b", "PERSON_REAL_B", "annotator_02", "StrongPass_B_2026!", "ID_CHECK_B")
    repo.provision("adm_01", "PERSON_REAL_ADMIN", "admin", "StrongPass_Adm_2026!", "ID_CHECK_ADM")
    repo.provision("adj_01", "PERSON_REAL_ADJ", "adjudicator", "StrongPass_Adj_2026!", "ID_CHECK_ADJ")
    try:
        yield repo, private_dir
    finally:
        shutil.rmtree(private_dir, ignore_errors=True)


def _seed_pos08_locked_pair(repo: ReviewRepository, token_b: str) -> tuple[str, str, str]:
    """Seed two locked SUBMITTED Revision 2 rows (FIRE + SMOKE) for POS_08 in isolated fixture."""
    pos08_path = REPO_ROOT / repo.video("POS_08")["relative_path"]
    source_sha = hashlib.sha256(pos08_path.read_bytes()).hexdigest()
    fire_id = "fixture-pos08-fire-rev2"
    smoke_id = "fixture-pos08-smoke-rev2"
    fire_payload = {"events": [{"label": "FIRE", "start_sec": 0.0, "end_sec": 25.7, "provenance": "SOURCE_PTS"}], "notes": "fire"}
    smoke_payload = {"events": [{"label": "SMOKE", "start_sec": 0.0, "end_sec": 25.7, "provenance": "SOURCE_PTS"}], "notes": "fire and smoke"}
    fire_pin = hashlib.sha256(json.dumps(fire_payload, sort_keys=True).encode()).hexdigest()
    smoke_pin = hashlib.sha256(json.dumps(smoke_payload, sort_keys=True).encode()).hexdigest()
    src_json = json.dumps({"source_sha256": source_sha})
    with repo.connection() as db:
        db.execute(
            "INSERT INTO review_sessions VALUES(?,?,?,?,?,?,?,?,?)",
            (fire_id, "POS_08", "rev_b", "annotator_02", "SUBMITTED", 2, src_json, json.dumps(fire_payload), "2026-12-18T04:39:12+00:00"),
        )
        db.execute(
            "INSERT INTO review_sessions VALUES(?,?,?,?,?,?,?,?,?)",
            (smoke_id, "POS_08", "rev_b", "annotator_02", "SUBMITTED", 2, src_json, json.dumps(smoke_payload), "2026-12-18T04:41:46+00:00"),
        )
        db.execute(
            "INSERT OR REPLACE INTO review_heads VALUES('POS_08', 'annotator_02', ?)",
            (smoke_id,),
        )
        repo.log(db, "rev_b", "SUBMIT_REVIEW", fire_id, {"revision": 2, "payload_sha256": fire_pin})
        repo.log(db, "rev_b", "SUBMIT_REVIEW", smoke_id, {"revision": 2, "payload_sha256": smoke_pin})
    return fire_id, smoke_id, source_sha


# --- AUTH-01 .. AUTH-09 ---

def test_auth_01_admin_login_succeeds(isolated_repo):
    repo, _ = isolated_repo
    tok = repo.login("adm_01", "StrongPass_Adm_2026!")
    actor = repo.actor(tok, {"admin"})
    assert actor["id"] == "adm_01" and actor["role"] == "admin"


def test_auth_02_adjudicator_login_succeeds(isolated_repo):
    repo, _ = isolated_repo
    tok = repo.login("adj_01", "StrongPass_Adj_2026!")
    actor = repo.actor(tok, {"adjudicator"})
    assert actor["id"] == "adj_01" and actor["role"] == "adjudicator"


def test_auth_03_reviewer_cannot_access_admin_functions(isolated_repo):
    repo, _ = isolated_repo
    tok_a = repo.login("rev_a", "StrongPass_A_2026!")
    with pytest.raises(PermissionError):
        repo.actor(tok_a, {"admin"})
    with pytest.raises(PermissionError):
        intake_receipts(repo, tok_a)
    with pytest.raises(PermissionError):
        pending_pos08_amendments(repo, tok_a)


def test_auth_04_reviewer_cannot_self_escalate(isolated_repo):
    repo, _ = isolated_repo
    tok_b = repo.login("rev_b", "StrongPass_B_2026!")
    # Even if an account attempts to request an unauthorized role, server-side actor() denies it
    for forbidden_role in ("admin", "adjudicator"):
        with pytest.raises(PermissionError):
            repo.actor(tok_b, {forbidden_role})


def test_auth_05_user_cannot_spoof_role_or_token(isolated_repo):
    repo, _ = isolated_repo
    with pytest.raises(PermissionError):
        repo.actor("forged-token-admin", {"admin"})
    with pytest.raises(ValueError):
        repo.provision("bad_role_user", "PERSON_BAD", "superadmin", "StrongPass_Bad_2026!", "ID_BAD")


def test_auth_06_invalid_credentials_rejected(isolated_repo):
    repo, _ = isolated_repo
    with pytest.raises(PermissionError):
        repo.login("adm_01", "WrongPassword_2026!")
    with pytest.raises(PermissionError):
        repo.login("nonexistent_admin", "StrongPass_Adm_2026!")


def test_auth_07_session_and_logout_enforced(isolated_repo):
    repo, _ = isolated_repo
    tok = repo.login("adm_01", "StrongPass_Adm_2026!")
    assert repo.actor(tok)["id"] == "adm_01"
    repo.logout(tok)
    with pytest.raises(PermissionError):
        repo.actor(tok)


def test_auth_08_provisioning_writes_audit_log(isolated_repo):
    repo, _ = isolated_repo
    with repo.connection() as db:
        rows = [
            dict(r)
            for r in db.execute(
                "SELECT actor, action, ref, data FROM audit_log WHERE action='PROVISION_ACCOUNT'"
            )
        ]
    refs = {r["ref"] for r in rows}
    assert {"rev_a", "rev_b", "adm_01", "adj_01"} <= refs


def test_auth_09_person_id_uniqueness_enforced(isolated_repo):
    repo, _ = isolated_repo
    # Same real person cannot silently create a second account to fake independence
    with pytest.raises(sqlite3.IntegrityError):
        repo.provision("fake_adj", "PERSON_REAL_A", "adjudicator", "StrongPass_Dup_2026!", "ID_DUP")


# --- POS08-01 .. POS08-05 ---

def test_pos08_01_to_05_amendment_lifecycle_and_immutability(isolated_repo):
    repo, _ = isolated_repo
    tok_b = repo.login("rev_b", "StrongPass_B_2026!")
    tok_adm = repo.login("adm_01", "StrongPass_Adm_2026!")
    tok_adj = repo.login("adj_01", "StrongPass_Adj_2026!")
    fire_id, smoke_id, source_sha = _seed_pos08_locked_pair(repo, tok_b)

    # POS08-01: Request saved & preserved
    request_pos08_amendment(repo, tok_b, "Fixture amendment preserving FIRE and SMOKE locked rev 2")

    # POS08-02: Admin and Adjudicator can inspect enriched request
    for tok in (tok_adm, tok_adj):
        reqs = pending_pos08_amendments(repo, tok)
        assert len(reqs) == 1
        req = reqs[0]
        assert req["actor"] == "rev_b"
        assert req["source_sha256"] == source_sha
        assert req["video_source"].endswith("posVideo6.875.avi")
        assert set(req["locked_revisions_detail"].keys()) == {"FIRE", "SMOKE"}
        assert len(req["audit_history"]) >= 3

    # POS08-03: Reviewer cannot read/approve coordinator tracking view
    with pytest.raises(PermissionError):
        pending_pos08_amendments(repo, tok_b)

    # POS08-04: Duplicate request blocked
    with pytest.raises(ConflictError):
        request_pos08_amendment(repo, tok_b, "Duplicate amendment attempt")

    # POS08-05: Locked Revision 2 cannot be mutated (SQLite trigger immutable_submission)
    with pytest.raises(sqlite3.IntegrityError, match="Submitted review is locked"):
        with repo.connection() as db:
            db.execute("UPDATE review_sessions SET payload='{}' WHERE id=?", (smoke_id,))


# --- SOURCE-01 .. SOURCE-03 ---

def test_source_01_to_03_canonical_role_sha_and_gate_preservation(isolated_repo, tmp_path: Path):
    repo, _ = isolated_repo
    tok_a = repo.login("rev_a", "StrongPass_A_2026!")
    # SOURCE-01: Reviewer cannot access canonical coordinator roles
    with pytest.raises(PermissionError):
        repo.actor(tok_a, {"admin", "adjudicator"})

    # SOURCE-02: Verify bytes before timeline parsing without private footage.
    source = tmp_path / "canonical-fixture.avi"
    source.write_bytes(b"synthetic source for the SHA-256 mismatch test")
    bad_candidate = {
        "video_id": "POS_08",
        "path": source.name,
        "source_sha256": "0" * 64,
    }
    with pytest.raises(ValueError, match="SHA-256"):
        verify_canonical_candidate(tmp_path, bad_candidate, {}, {})

    # SOURCE-03 & GATE-01: Gate stays strictly fail-closed without provisioned production trust root
    gate = evaluate_scientific_gate_bundle(tmp_path / "nonexistent_trust_root.json", None, production_mode=True)
    assert gate["status"] == "BLOCKED"
    assert gate["phase_3_eligible"] is False


# --- ADJ-01 .. ADJ-02 ---

def test_adj_01_and_02_adjudication_role_and_missing_evidence(isolated_repo):
    repo, _ = isolated_repo
    svc = AdjudicationService(repo)
    tok_a = repo.login("rev_a", "StrongPass_A_2026!")
    tok_adm = repo.login("adm_01", "StrongPass_Adm_2026!")
    tok_adj = repo.login("adj_01", "StrongPass_Adj_2026!")

    # ADJ-01: Non-adjudicator (reviewer or admin) denied
    for bad_tok in (tok_a, tok_adm):
        with pytest.raises(PermissionError):
            svc.decide(bad_tok, "VN_NEG_42", "ACCEPT", "reason", "evidence_ref", [], {})

    # ADJ-02: Adjudicator blocked when independent reviewer submissions are missing
    with pytest.raises((ValueError, ConflictError, PermissionError)):
        svc.decide(tok_adj, "VN_NEG_42", "ACCEPT", "reason", "evidence_ref", [], {})


# --- DB-01 .. DB-02 ---

def test_db_01_and_02_drafts_submissions_and_audit_preserved(isolated_repo):
    repo, private_dir = isolated_repo
    tok_b = repo.login("rev_b", "StrongPass_B_2026!")
    _seed_pos08_locked_pair(repo, tok_b)
    with repo.connection() as db:
        db.execute(
            "INSERT INTO review_sessions VALUES(?,?,?,?,?,?,?,?,?)",
            ("draft-keep-1", "POS_07", "rev_b", "annotator_02", "DRAFT", 1, "{}", "{}", None),
        )
        before_audit = db.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0]

    # Reopen repository and provision another account -> zero loss of drafts, submissions, or audit log
    reopened = ReviewRepository(Settings(REPO_ROOT, private_dir))
    reopened.provision("adm_02", "PERSON_REAL_ADM2", "admin", "StrongPass_Adm2_2026!", "ID_ADM2")
    with reopened.connection() as db:
        drafts = db.execute("SELECT COUNT(*) FROM review_sessions WHERE status='DRAFT'").fetchone()[0]
        subs = db.execute("SELECT COUNT(*) FROM review_sessions WHERE status='SUBMITTED'").fetchone()[0]
        after_audit = db.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0]
    assert drafts == 1
    assert subs == 2
    assert after_audit > before_audit
