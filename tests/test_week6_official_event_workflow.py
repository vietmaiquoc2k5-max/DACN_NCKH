"""Synthetic acceptance for the opt-in event protocol, including the real Gate."""
import copy
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import serialization

import test_gt_studio_positive_remediation as fixtures
import test_gt_studio_v61_browser as browser_fixtures
from ground_truth_studio.models import utc_now
from ground_truth_studio.official_event_workflow import APPROVED, START, OfficialEventWorkflow
from ground_truth_studio.remediation_workflows import request_pos08_amendment
from ground_truth_studio.v6_review_staging import submitted_statement
from scripts.week6.official_event_receipts import authorize, prepare_adjudicator, prepare_reviewer, sign_prepared
from src.official_event_evidence import EVIDENCE_SCOPE, POLICY, POLICY_ARTIFACT, SLOTS, WITNESS
from src.scientific_gate_scope import digest_file, timeline
from src.trust_verifier import PERMIT_SCHEMA, TRUST_ROOT_SCHEMA, canonical_payload_sha256
from src.trust_verifier import evaluate_scientific_gate_bundle, generate_ed25519_keypair, sign_payload

FIRE = "VAL_POS_08_FIRE"
SMOKE = "VAL_POS_08_SMOKE"


class OfficialCase:
    def __init__(self, studio, *, historical=False):
        self.studio = studio
        self.keys = {}
        metadata = []
        for role, actor in (("project_owner", "owner"), ("reviewer_a", "first"), ("reviewer_b", "second"),
                            ("adjudicator", "judge"), ("permit_issuer", "issuer"), ("trust_admin", "witness")):
            private, public = generate_ed25519_keypair()
            self.keys[role] = (actor, private)
            metadata.append(dict(key_id=role, role=role, actor_id=actor, public_key_pem=public.decode(),
                                 is_test_key=True))
        self.root_doc = {"schema": TRUST_ROOT_SCHEMA, "environment": "test", "keys": metadata}
        self.root_path, self.root_pin = self.document("root", self.root_doc)
        self.policy = dict(schema=POLICY, trust_root_sha256=self.root_pin, split="validation",
                           event_adjudicators={FIRE: ["judge"]}, external_starts={})
        if historical:
            row = studio.repository.start_review(studio.b, "POS_08")
            self.historical_witness = self.sign("trust_admin", dict(schema=WITNESS, event_id=FIRE, video_id="POS_08",
                source_sha256=studio.source, timeline_sha256=studio.timeline_sha, slot="annotator_02",
                reviewer_actor_id="second", person_sha256=canonical_payload_sha256("synthetic-person-second"),
                review_id=row["id"], session_reference=row["id"], independent_blind_start=True,
                started_at=utc_now()))
            self.policy["external_starts"][canonical_payload_sha256(self.historical_witness)] = {
                "archived_at": utc_now(), "archive_ref": "fixture: verified historical session log",
                "witness_actor_id": "witness",
            }
            self.historical = studio.repository.save(studio.b, row["id"], row["revision"], dict(
                row["payload"], events=[studio.event("POS_08", "FIRE")], evidence_ref="synthetic",
                attest_full_view=True, attest_independent=True),
                {"source_sha256": studio.source, "duration": 2}, submit=True)
            self.smoke_b = studio.locked(studio.b, "POS_08", ["SMOKE"], independent_round=True)
            self.smoke_a = studio.locked(studio.a, "POS_08", ["FIRE", "SMOKE"], independent_round=True)
            request_pos08_amendment(studio.repository, studio.b, "fixture historical amendment")
        else:
            self.historical, self.smoke_a, self.smoke_b = studio.pos08()
        self.install_policy()
        self.task = studio.service.assign(studio.judge, FIRE, "fixture assignment")

    def sign(self, role, payload, **kwargs):
        actor, private = self.keys[role]
        return sign_payload(payload, private_key_pem=private, key_id=role, actor_id=actor, role=role, **kwargs)

    def encrypted_sign(self, role, payload):
        actor, private = self.keys[role]
        key = serialization.load_pem_private_key(private, password=None)
        pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                serialization.BestAvailableEncryption(b"isolated fixture"))
        return sign_prepared(self.workflow.verifier, payload, pem, b"isolated fixture",
                             key_id=role, actor=actor, role=role)

    def document(self, name, content):
        path = self.studio.private / (name + ".json")
        path.write_text(json.dumps(content), encoding="utf-8")
        return path, digest_file(path)

    def install_policy(self):
        self.policy_path, self.policy_pin = self.document("policy", self.sign("project_owner", self.policy))
        self.workflow = OfficialEventWorkflow(self.studio.repository, self.studio.service.policy,
            root_path=self.root_path, root_pin=self.root_pin, policy_path=self.policy_path,
            policy_pin=self.policy_pin, production_mode=False)

    def submit_supplement(self, *, start=True):
        if start:
            self.workflow.begin_blind_task(self.studio.b, self.task)
        self.studio.service.submit(self.studio.b, self.task, "FIRE", 2, 8, "fixture supplement",
                                   full_view=True, independent=True)

    def approve(self, **kwargs):
        return self.workflow.approve_event(self.studio.judge, FIRE, [[2, 8]], "fixture disposition",
                                           task_id=self.task, **kwargs)

    def bundle(self, record):
        studio = self.studio
        media = {"POS_08": dict(source_sha256=studio.source, timeline_sha256=studio.timeline_sha)}
        negative = studio.private / "synthetic-negative.media"
        negative.write_bytes(b"separate negative fixture bytes")
        neg_source = digest_file(negative)
        neg_timeline, neg_pin = self.document("negative-timeline",
            dict(source_sha256=neg_source, frame_pts=[0, 10], end_pts=20, time_base=[1, 1]))
        media["NEG"] = dict(source_sha256=neg_source, timeline_sha256=neg_pin)
        artifacts = {}
        files = {POLICY_ARTIFACT:self.policy_path, "source:POS_08":studio.root/"FireSmokeLabeler/videos/source.avi",
                 "timeline:POS_08":studio.tick_path, "source:NEG":negative, "timeline:NEG":neg_timeline}
        for item in ("dataset_manifest", "experiment_config", "checkpoint:m0", "checkpoint:strategy_c"):
            files[item], artifacts[item] = self.document(item.replace(":","-"), {"fixture": item})
        artifacts[POLICY_ARTIFACT] = self.policy_pin
        docs = {slot: self.workflow.export_event(token, FIRE)
                for slot, token in (("annotator_01", studio.a), ("annotator_02", studio.b))}
        scope = self.sign("project_owner", dict(schema=EVIDENCE_SCOPE, split="validation", trust_root_sha256=self.root_pin,
            artifacts=artifacts, media=media, negative_cohort={"NEG": dict(physical_source_group="fixture-negative",
                split_isolated=True, eligible_windows_pts=[[0, 20]])}, positive_events={
                FIRE: dict(video_id="POS_08", label="FIRE", intervals_pts=[[2,8]],
                           official_evidence_sha256=canonical_payload_sha256(record),
                           official_statement_sha256={slot:canonical_payload_sha256(doc) for slot, doc in docs.items()}),
                SMOKE: dict(video_id="POS_08", label="SMOKE", intervals_pts=[[2,8]])}))
        verifier = authorize(self.root_doc, scope, self.root_pin, False)
        clock = timeline(studio.tick_path, studio.timeline_sha, studio.source)
        official = [self.encrypted_sign(role, prepare_reviewer(scope, docs[slot], self.keys[role][0], role, clock))
                    for slot, role in SLOTS.items()]
        a, b = official
        adj = self.encrypted_sign("adjudicator", prepare_adjudicator(verifier, scope, self.policy, record,
                                                                    "judge", a, b, clock))
        receipt_pin = scope["payload_sha256"]

        def old_pair(video, event, label, intervals, docs):
            return {f"reviewer_{suffix}_receipt": self.sign(role, dict(video_id=video, **media[video], event_id=event,
                    scope_payload_sha256=receipt_pin, review_id=doc["review_id"], revision=doc["revision"],
                    reviewer_actor_id=self.keys[role][0], reviewer_slot=slot,
                    review_statement_sha256=canonical_payload_sha256(doc), decision=label,
                    intervals_pts=intervals, blind_attestation=True, full_view_attestation=True))
                    for suffix, (slot, role), doc in zip(("a","b"), SLOTS.items(), docs)}

        bundle = dict(scope_payload_sha256=receipt_pin, positive_reviews={
            FIRE: dict(official_event_evidence=record, reviewer_a_receipt=a, reviewer_b_receipt=b,
                       adjudication_receipt=adj),
            SMOKE: old_pair("POS_08", SMOKE, "SMOKE", [[2,8]], [
                submitted_statement(studio.repository, studio.a, self.smoke_a["id"]),
                submitted_statement(studio.repository, studio.b, self.smoke_b["id"]),
            ])}, negative_reviews={"NEG":old_pair("NEG", None, "VERIFIED_NEGATIVE", [[0,20]],
                 [dict(review_id="fixture-nega", revision=1),dict(review_id="fixture-negb", revision=1)])},
            canonical_sources={video:self.sign("project_owner",dict(video_id=video, **pins, eof_status="NORMAL_EOF",
                rights_verified=True, privacy_cleared=True, split="validation")) for video,pins in media.items()},
            phase3_permit=self.sign("permit_issuer",dict(permit_id="fixture-only", operation="phase3_evaluation",
                split="validation", scope_payload_sha256=receipt_pin, checkpoint_sha256=artifacts["checkpoint:strategy_c"],
                dataset_manifest_sha256=artifacts["dataset_manifest"],config_sha256=artifacts["experiment_config"],
                expires_utc=(datetime.now(timezone.utc)+timedelta(days=1)).isoformat()),envelope_schema=PERMIT_SCHEMA))
        scope_path, scope_pin = self.document("scope", scope)

        def gate(value, **overrides):
            bundle_path, _ = self.document("bundle", value)
            return evaluate_scientific_gate_bundle(self.root_path, bundle_path,
                **(dict(scope_path=scope_path, scope_sha256=scope_pin, trust_root_sha256=self.root_pin,
                   artifact_paths=files, production_mode=False, required_positive_events=2,
                   required_exposure_sec=20) | overrides))
        return bundle, gate


@pytest.fixture
def studio():
    studio = fixtures.TestPositiveRemediation()
    try:
        studio.setUp()
        yield studio
    finally:
        studio.doCleanups()


@pytest.fixture
def case(studio):
    return OfficialCase(studio)


def test_supplement_adjudication_export_encrypted_signing_and_gate(case):
    studio = case.studio
    protected = studio.protected_state()
    case.submit_supplement()
    with pytest.raises(ValueError, match="No single approved"):
        case.workflow.export_event(studio.b, FIRE)
    with pytest.raises(PermissionError):
        case.workflow.approve_event(studio.b, FIRE, [[2,8]], "wrong role", task_id=case.task)
    with pytest.raises(ValueError, match="COVERAGE"):
        case.workflow.approve_event(studio.judge, FIRE, [[1,9]], "outside pair", task_id=case.task)
    approved = case.approve()
    assert case.workflow.export_event(studio.judge, FIRE) == approved
    with pytest.raises(PermissionError):
        case.workflow.export_event(studio.tokens["owner"], FIRE)
    assert set(case.workflow.export_event(studio.b, FIRE)) & {"side", "sides"} == {"side"}
    assert studio.protected_state() == protected
    bundle, gate = case.bundle(approved)
    result = gate(bundle)
    assert result["phase_3_eligible"] and result["verified_positive_events"] == 2, result
    assert result["admissible_negative_exposure_sec"] == 20
    assert not gate(bundle, production_mode=True)["phase_3_eligible"]
    assert not gate(bundle, required_exposure_sec=21)["phase_3_eligible"]
    for changes in ({"event_id": SMOKE}, {"revision": approved["sides"]["annotator_02"]["lock"]["revision"] + 1},
                    {"source_sha256": "0"*64}, {"intervals_pts": [[2,9]]}, {"review_statement_sha256": "a"*64}):
        altered = copy.deepcopy(bundle)
        current = altered["positive_reviews"][FIRE]
        wrong = current["reviewer_b_receipt"]["payload"] | changes
        current["reviewer_b_receipt"] = case.sign("reviewer_b", wrong)
        current["adjudication_receipt"] = case.sign("adjudicator", current["adjudication_receipt"]["payload"] | {
            "reviewer_b_payload_sha256": current["reviewer_b_receipt"]["payload_sha256"],
        })
        expected = "REVIEWER_INDEPENDENCE_FAILED" if "source_sha256" in changes else "OFFICIAL_EVENT_REVIEW_RECEIPT_MISMATCH"
        assert gate(altered)["blockers"] == [expected], changes
    for bad_field in ("adjudication_receipt", "official_event_evidence"):
        altered = copy.deepcopy(bundle)
        del altered["positive_reviews"][FIRE][bad_field]
        assert not gate(altered)["phase_3_eligible"]
    altered = copy.deepcopy(bundle)
    altered["positive_reviews"][FIRE]["reviewer_b_receipt"]["signature_b64"] = "tampered"
    assert not gate(altered)["phase_3_eligible"]
    altered = copy.deepcopy(bundle)
    altered["positive_reviews"][FIRE]["reviewer_b_receipt"] = case.sign(
        "reviewer_a", altered["positive_reviews"][FIRE]["reviewer_b_receipt"]["payload"])
    assert not gate(altered)["phase_3_eligible"]


def test_unwitnessed_and_retroactive_start_rejected(case):
    studio = case.studio
    protected = studio.protected_state()
    case.submit_supplement(start=False)
    with pytest.raises(ValueError, match="Contemporaneous"):
        case.approve()
    with pytest.raises(ValueError):
        case.workflow.begin_blind_task(studio.b, case.task)
    with studio.repository.connection() as db:
        studio.repository.log(db, "second", START, case.task, {})
    with pytest.raises(ValueError, match="Contemporaneous"):
        case.approve()
    with studio.repository.connection() as db:
        assert not db.execute("SELECT 1 FROM audit_log WHERE action=?", (APPROVED,)).fetchone()
    assert studio.protected_state() == protected


def test_owner_pinned_contemporaneous_external_start(case):
    studio = case.studio
    started = utc_now()
    witness = case.sign("trust_admin", dict(schema=WITNESS, event_id=FIRE, video_id="POS_08",
        source_sha256=studio.source, timeline_sha256=studio.timeline_sha, slot="annotator_02",
        reviewer_actor_id="second", person_sha256=canonical_payload_sha256("synthetic-person-second"),
        review_id=case.smoke_b["id"], session_reference=case.task, independent_blind_start=True,
        started_at=started))
    dated_archive = utc_now()
    case.submit_supplement(start=False)
    with pytest.raises(ValueError, match="EXTERNAL_START_UNVERIFIED"):
        case.approve(external={"annotator_02": witness})
    case.policy["external_starts"][canonical_payload_sha256(witness)] = {
        "archived_at": dated_archive, "archive_ref": "fixture: verified external log",
        "witness_actor_id": "witness",
    }
    case.install_policy()
    record = case.approve(external={"annotator_02": witness})
    result, gate = case.bundle(record)
    verdict = gate(result)
    assert verdict["phase_3_eligible"], verdict


def test_pinned_historical_fire_can_be_used_without_rotating_smoke_heads(studio):
    case = OfficialCase(studio, historical=True)
    protected = studio.protected_state()
    with pytest.raises(ValueError, match="Contemporaneous"):
        case.workflow.approve_event(studio.judge, FIRE, [[2,8]], "historical fixture", historical_fire=True)
    record = case.workflow.approve_event(studio.judge, FIRE, [[2,8]], "historical fixture", historical_fire=True,
                                         external={"annotator_02":case.historical_witness})
    assert record["sides"]["annotator_02"]["lock"]["review_id"] == case.historical["id"]
    assert record["sides"]["annotator_02"]["head_lock"]["review_id"] == case.smoke_b["id"]
    assert record["sides"]["annotator_02"]["lock"]["independent"] is False
    bundle, gate = case.bundle(record)
    verdict = gate(bundle)
    assert verdict["phase_3_eligible"], verdict["blockers"]
    assert studio.protected_state() == protected


@pytest.mark.skipif(not os.environ.get("GT_STUDIO_BROWSER"), reason="Set GT_STUDIO_BROWSER for real event export")
def test_browser_approves_and_downloads_role_specific_event_evidence(case):
    from playwright.sync_api import expect, sync_playwright

    studio = case.studio
    case.submit_supplement()
    protected = studio.protected_state()
    entrypoint = studio.private / "official_browser_app.py"
    entrypoint.write_text(f"""
import streamlit as st
from ground_truth_studio.config import Settings
from ground_truth_studio.official_event_workflow import OfficialEventWorkflow
from ground_truth_studio.positive_remediation_page import _official_adjudication, _official_downloads
from ground_truth_studio.review_repository import ReviewRepository

@st.cache_resource
def service():
    return OfficialEventWorkflow(ReviewRepository(Settings.load()), {studio.service.policy!r},
        root_path={str(case.root_path)!r}, root_pin={case.root_pin!r},
        policy_path={str(case.policy_path)!r}, policy_pin={case.policy_pin!r}, production_mode=False)

workflow = service()
token = st.session_state.get('token')
if not token:
    with st.form('fixture-login'):
        reviewer = st.text_input('Reviewer ID')
        password = st.text_input('Mật khẩu', type='password')
        login = st.form_submit_button('Đăng nhập')
    if login:
        st.session_state.token = workflow.repo.login(reviewer, password)
        st.rerun()
    st.stop()
if workflow.repo.actor(token)['role'] == 'adjudicator':
    _official_adjudication(workflow, token, {FIRE!r}, workflow.inspect(token, {FIRE!r})['workflow_records'])
else:
    _official_downloads(workflow, token)
""", encoding="utf-8")

    def login(context, url, actor):
        page = context.new_page()
        page.goto(url)
        page.get_by_role("textbox", name="Reviewer ID").fill(actor)
        page.get_by_label("Mật khẩu").fill("synthetic-password-123")
        page.get_by_role("button", name="Đăng nhập").click()
        return page

    def download(page):
        with page.expect_download() as transfer:
            page.get_by_role("button", name=f"Tải hồ sơ đã phân xử · {FIRE}").click()
        artifact = transfer.value
        assert artifact.failure() is None
        assert artifact.suggested_filename == f"{FIRE}_official_evidence.json"
        response = page.context.request.get(artifact.url)
        assert response.status == 200 and response.headers["content-type"] == "application/json"
        body = Path(artifact.path()).read_bytes()
        assert response.body() == body
        print(f"{artifact.suggested_filename} HTTP 200 SHA-256 {digest_file(artifact.path())}")
        return json.loads(body)

    with (
        browser_fixtures.TestStudioBrowserV61.app_server(studio, entrypoint) as url,
        sync_playwright() as pw,
        pw.chromium.launch(executable_path=os.environ["GT_STUDIO_BROWSER"]) as browser,
    ):
        judge_context = browser.new_context(accept_downloads=True)
        page = login(judge_context, url, "judge")
        page.get_by_role("combobox", name="Bổ sung dùng để phân xử").click()
        page.get_by_text(case.task, exact=True).click()
        page.get_by_role("textbox", name="Khoảng native PTS (JSON)").fill("[[2,8]]")
        page.get_by_role("textbox", name="Tham chiếu phân xử chính thức").fill("synthetic browser disposition")
        page.get_by_role("button", name="Ghi phân xử bằng chứng theo sự kiện").click()
        record = download(page)
        assert record == case.workflow.export_event(studio.judge, FIRE)
        judge_context.close()
        reviewer_context = browser.new_context(accept_downloads=True)
        reviewer = login(reviewer_context, url, "second")
        own = download(reviewer)
        assert own == case.workflow.export_event(studio.b, FIRE)
        assert "sides" not in own and own["side"]["actor_id"] == "second"
        print(f"Role-specific event evidence verified on Edge {browser.version}")
        expect(reviewer.get_by_text("Ghi phân xử bằng chứng theo sự kiện")).to_have_count(0)
        reviewer_context.close()
    assert studio.protected_state() == protected
