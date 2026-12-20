"""Tests for isolated remediation and preservation; no production data writes."""
import hashlib
import json
from zipfile import ZipFile

import pytest
from streamlit.testing.v1 import AppTest

from ground_truth_studio.canonical_page import DOSSIER, VIDEO_IDS, canonical_source_page, verify_canonical_candidate
from ground_truth_studio.independent_review import IndependentReview
from ground_truth_studio.remediation_workflows import (
    intake_candidate, pending_pos08_amendments, request_pos08_amendment,
)
from ground_truth_studio.review_repository import ConflictError
from gt_studio_fixtures import StudioCase
from scripts.week6.controlled_remediation_v9 import label_counts
from scripts.week6.prepare_remediation_v9_1 import archive_split_index, box_plan, quarantine_groups
from src.training_guard import require_training_permit


class TestAmendmentAndIntake(StudioCase):
    def test_canonical_workspace_is_limited_to_coordinators(self):
        path = self.root / DOSSIER
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps([dict(video_id=vid, path="fixture.avi", source_sha256="a" * 64,
                                        metadata={}) for vid in VIDEO_IDS]))
        for reviewer in ("first", "second"):
            with pytest.raises(PermissionError):
                canonical_source_page(self.repository, self.tokens[reviewer])
        app = AppTest.from_string(
            "import streamlit as st\n"
            "from ground_truth_studio.canonical_page import canonical_source_page\n"
            "canonical_source_page(st.session_state.repo, st.session_state.token)\n")
        app.session_state["repo"] = self.repository
        for reviewer in ("owner", "judge"):
            app.session_state["token"] = self.tokens[reviewer]
            app.run()
            assert not app.exception
            assert app.selectbox[0].options == list(VIDEO_IDS)
            assert any("cấu hình pin trust root" in item.value for item in app.info)

    def test_canonical_receipt_checks_scope_and_leaves_catalog_unchanged(self):
        from src.trust_verifier import TRUST_ROOT_SCHEMA, generate_ed25519_keypair, sign_payload

        path = self.negative.relative_to(self.root).as_posix()
        source = hashlib.sha256(self.negative.read_bytes()).hexdigest()
        clock = self.private / "timeline.json"
        clock.write_text(json.dumps(dict(source_sha256=source, frame_pts=[0, 1], end_pts=2, time_base=[1, 10])))
        clock_pin = hashlib.sha256(clock.read_bytes()).hexdigest()
        root = self.private / "trust.json"
        private, public = generate_ed25519_keypair()
        root.write_text(json.dumps(dict(schema=TRUST_ROOT_SCHEMA, environment="production", keys=[
            dict(key_id="fixture-owner", actor_id="fixture-owner", role="project_owner", public_key_pem=public.decode())
        ])))
        policy = dict(trust_root_path=str(root), trust_root_sha256=hashlib.sha256(root.read_bytes()).hexdigest(),
                      timelines={"POS_08": {"path":str(clock), "sha256":clock_pin}})
        candidate = dict(video_id="POS_08", path=path, source_sha256=source)
        expected = dict(video_id="POS_08", source_sha256=source, timeline_sha256=clock_pin, split="validation",
                        eof_status="NORMAL_EOF", rights_verified=True, privacy_cleared=True)
        before = self.repository.video("POS_08")
        for split in ("validation", "test"):
            receipt = sign_payload(dict(expected, split=split), private_key_pem=private, key_id="fixture-owner",
                                   role="project_owner", actor_id="fixture-owner")
            if split == "test":
                with pytest.raises(PermissionError, match="timeline, split Validation"):
                    verify_canonical_candidate(self.root, candidate, receipt, policy)
            else:
                verify_canonical_candidate(self.root, candidate, receipt, policy)
        assert self.repository.video("POS_08") == before

    def test_pos08_request_preserves_locked_fire_and_smoke(self):
        tok = self.tokens["second"]
        fire = self.submit("second", "POS_08", [self.event("POS_08")])
        draft = IndependentReview(self.repository).start(tok, "POS_08")
        smoke = self.annotations.save(tok, draft["id"], 0, dict(draft["payload"],
            events=[self.event("POS_08", "SMOKE")], attest_full_view=True,
            attest_independent=True, evidence_ref="fixture"), submit=True)
        with pytest.raises(PermissionError):
            request_pos08_amendment(self.repository, self.tokens["first"], "fixture")
        request_pos08_amendment(self.repository, tok, "fixture")
        with pytest.raises(PermissionError):
            pending_pos08_amendments(self.repository, self.tokens["first"])
        assert len(pending_pos08_amendments(self.repository, self.tokens["owner"])) == 1
        assert self.repository.review(tok, fire["id"]) == fire
        assert self.repository.review(tok, smoke["id"]) == smoke
        with self.repository.connection() as db:
            assert db.execute("SELECT COUNT(*) FROM review_sessions WHERE video_id='POS_08'").fetchone()[0] == 2
            recorded = json.loads(db.execute(
                "SELECT data FROM audit_log WHERE action='POS08_AMENDMENT_REQUESTED'"
            ).fetchone()[0])
            assert recorded["locks"]["FIRE"]["review_id"] == fire["id"]
            assert recorded["locks"]["SMOKE"]["review_id"] == smoke["id"]
        with pytest.raises(ConflictError):
            request_pos08_amendment(self.repository, tok, "duplicate")

    def test_studio_intake_admin_only_and_duplicate_sha(self):
        incoming = self.private / "heldout_validation_incoming"
        incoming.mkdir()
        (incoming / "duplicate.avi").write_bytes(self.negative.read_bytes())
        with pytest.raises(PermissionError):
            intake_candidate(self.repository,self.tokens["first"],"duplicate.avi",{})
        with pytest.raises(ValueError,match="SHA-256"):
            intake_candidate(self.repository,self.tokens["owner"],"duplicate.avi",{})
        assert not list((self.private / "heldout_intake_receipts").glob("*/intake_receipt.json"))


def test_quarantine_keeps_test_and_preserves_split_names():
    rows = [{"path":"train/a","split":"train","pixel_sha256":"1"},
            {"path":"val/a","split":"val","pixel_sha256":"2"},
            {"path":"test/a","split":"test","pixel_sha256":"3"}]
    held, queue = quarantine_groups(rows,dict.fromkeys("123","candidate"))
    assert held == {"train/a","val/a"}
    assert queue[0]["retained_split"] == "test"
    assert queue[0]["status"] == "QUARANTINE_PROPOSAL_NO_EQUIVALENCE_INFERRED"


def test_geometry_small_rounding_proposal_does_not_change_test():
    source=b"0 .2 .5 .400001 .2\n"
    status, margin, result=box_plan(source,1000,1000,"val")
    assert 0 < margin <= 1 and status == "ROUNDING_PROPOSAL_REVIEW_REQUIRED"
    assert label_counts(result)=={"0":1}
    assert box_plan(source,1000,1000,"test")[2] is None
    assert box_plan(b"0 .1 .5 .4 .2\n",1000,1000,"train")[0]=="MANUAL_GEOMETRY"


def test_archive_index_reads_original_split_without_extracting(tmp_path):
    archive=tmp_path/"data.zip"
    with ZipFile(archive,"w") as zipped:
        zipped.writestr("data/val/images/example.jpg",b"image")
        zipped.writestr("data/val/labels/example.txt",b"")
    assert archive_split_index(archive)["val/images/example.jpg"]==hashlib.sha256(b"image").hexdigest()
    assert list(tmp_path.iterdir())==[archive]


def test_training_operator_pin_checks_inputs_output_and_arguments(monkeypatch,tmp_path):
    dataset=tmp_path/"data.json"
    dataset.write_bytes(b"example")
    output=tmp_path/"output"
    permit=tmp_path/"permit.json"
    raw=json.dumps({"schema":"firewatch-training-permit-v1","operation":"fixture",
                    "parameters":{"seed":42},"resume":False,
                    "output":str(output.resolve()),"expires_utc":"2099-01-01T00:00:00+00:00",
                    "dataset_fingerprint":"a"*64,"input_sha256":{"dataset":hashlib.sha256(b"example").hexdigest()}}).encode()
    permit.write_bytes(raw)
    monkeypatch.delenv("FIREWATCH_TRAINING_PERMIT",raising=False)
    monkeypatch.delenv("FIREWATCH_TRAINING_PERMIT_SHA256",raising=False)
    with pytest.raises(PermissionError):
        require_training_permit("fixture",output,{"dataset":dataset},{"seed":42})
    monkeypatch.setenv("FIREWATCH_TRAINING_PERMIT",str(permit))
    monkeypatch.setenv("FIREWATCH_TRAINING_PERMIT_SHA256",hashlib.sha256(raw).hexdigest())
    require_training_permit("fixture",output,{"dataset":dataset},{"seed":42})
    with pytest.raises(PermissionError):
        require_training_permit("fixture",output,{"dataset":dataset},{"seed":44})
    with pytest.raises(PermissionError):
        require_training_permit("fixture",output,{"dataset":dataset},{"seed":42},require_replay=True)
    output.mkdir()
    with pytest.raises(FileExistsError):
        require_training_permit("fixture",output,{"dataset":dataset},{"seed":42})
