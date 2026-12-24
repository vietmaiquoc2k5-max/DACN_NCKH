"""Isolated regression for event-scoped supplements and historical review evidence."""
import copy
import json
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from gt_studio_fixtures import StudioCase

from ground_truth_studio.independent_review import IndependentReview
from ground_truth_studio.integrity_service import sha256
from ground_truth_studio.positive_remediation import PositiveRemediation
from ground_truth_studio.remediation_workflows import request_pos08_amendment
from ground_truth_studio.review_repository import ConflictError
from ground_truth_studio.v6_review_staging import digest, submitted_statement
from src.trust_verifier import TRUST_ROOT_SCHEMA, generate_ed25519_keypair, sign_payload


class TestPositiveRemediation(StudioCase):
    def setUp(self):
        super().setUp()
        self.source = sha256(self.root / "FireSmokeLabeler/videos/source.avi")
        (self.root / "data/video_catalog_local_v2.json").write_text(json.dumps({
            "videos": [{"video_id": "POS_08", "sha256": self.source,
                        "relative_path": "FireSmokeLabeler/videos/source.avi"}],
        }))
        self.tick_path = self.private / "timeline.json"
        self.tick_path.write_text(json.dumps({
            "source_sha256": self.source, "frame_pts": list(range(20)), "end_pts": 20,
            "time_base": [1, 10],
        }))
        self.timeline_sha = sha256(self.tick_path)
        self.service = PositiveRemediation(self.repository, {"timelines": {
            v: {"path": str(self.tick_path), "sha256": self.timeline_sha} for v in ("POS_07", "POS_08")
        }})
        self.a, self.b, self.judge = (self.tokens[name] for name in ("first", "second", "judge"))

    def locked(self, token, video, labels, *, independent_round=False, mutate=None):
        row = (IndependentReview(self.repository).start(token, video) if independent_round
               else self.repository.start_review(token, video))
        events = [self.event(video, label) for label in labels]
        if mutate:
            mutate(events[0])
        payload = dict(row["payload"], events=events, attest_full_view=True,
                       attest_independent=True, evidence_ref="synthetic-fixture")
        return self.repository.save(token, row["id"], row["revision"], payload,
                                    {"source_sha256": self.source, "duration": 2}, submit=True)

    def pos08(self):
        historical = self.locked(self.b, "POS_08", ["FIRE"])
        smoke_b = self.locked(self.b, "POS_08", ["SMOKE"], independent_round=True)
        smoke_a = self.locked(self.a, "POS_08", ["FIRE", "SMOKE"], independent_round=True)
        request_pos08_amendment(self.repository, self.b, "synthetic locked pair")
        return historical, smoke_a, smoke_b

    def protected_state(self):
        with self.repository.connection() as db:
            return {t: [tuple(r) for r in db.execute(f"SELECT * FROM {t} ORDER BY rowid")] for t in (
                "review_sessions", "review_heads", "adjudications", "blind_review_links",
            )}

    def test_fire_reference_and_blind_supplement_keep_both_smoke_heads(self):
        historical, smoke_a, smoke_b = self.pos08()
        before = self.protected_state()
        fire = self.service.inspect(self.judge, "VAL_POS_08_FIRE")
        self.assertEqual(fire["amendment"]["locks"]["FIRE"]["review_id"], historical["id"])
        self.assertFalse(fire["amendment"]["locks"]["FIRE"]["independent"])
        self.assertIn("blocker", fire["reviewers"]["annotator_02"])
        smoke = self.service.inspect(self.judge, "VAL_POS_08_SMOKE")
        self.assertEqual(smoke["reviewers"]["annotator_01"]["review_id"], smoke_a["id"])
        self.assertEqual(smoke["reviewers"]["annotator_02"]["review_id"], smoke_b["id"])
        self.service.retain_pos08_reference(self.judge, "synthetic historical disposition")
        with self.assertRaises(ConflictError):
            self.service.retain_pos08_reference(self.judge, "duplicate")
        task = self.service.assign(self.judge, "VAL_POS_08_FIRE", "private coordinator reason")
        self.assertEqual(self.service.own_tasks(self.a), [])
        self.assertEqual(self.service.own_tasks(self.b), [
            {"task_id": task, "video_id": "POS_08", "submitted": False},
        ])
        with self.assertRaises(PermissionError):
            self.service.task_source(self.a, task)
        with self.assertRaises(ValueError):
            self.service.submit(self.b, task, "FIRE", 2, 30, "synthetic", full_view=True, independent=True)
        self.service.submit(self.b, task, "FIRE", 2, 8, "synthetic", full_view=True, independent=True)
        record = self.service.inspect(self.judge, "VAL_POS_08_FIRE")["workflow_records"][-1]
        self.assertEqual(record["intervals_pts"], [[2, 8]])
        self.assertFalse(record["official"])
        self.service.review_supplement(self.judge, task, "RETAIN_REFERENCE", "synthetic")
        with self.assertRaises(ConflictError):
            self.service.review_supplement(self.judge, task, "RETAIN_REFERENCE", "duplicate")
        self.assertEqual(before, self.protected_state())
        with self.assertRaises(ConflictError):
            self.service.submit(self.b, task, "FIRE", 2, 8, "duplicate", full_view=True, independent=True)

    def test_wrong_actor_and_late_marker_cannot_authenticate_historical_fire(self):
        old, _, _ = self.pos08()
        with self.repository.connection() as db:
            for user in ("first", "second"):
                self.repository.log(db, user, "INDEPENDENT_REVIEW_ROUND_B", old["id"], {})
        report = self.service.inspect(self.judge, "VAL_POS_08_FIRE")
        self.assertFalse(report["amendment"]["locks"]["FIRE"]["independent"])
        with self.assertRaises(PermissionError):
            self.service.inspect(self.b, "VAL_POS_08_FIRE")
        with self.assertRaises(PermissionError):
            self.service.assign(self.tokens["owner"], "VAL_POS_08_FIRE", "synthetic")

    def test_only_missing_reviewer_assigned_and_bad_provenance_rejected(self):
        self.locked(self.a, "POS_07", [])
        self.locked(self.b, "POS_07", ["FIRE"], mutate=lambda e: e.update(start_sec=0.31))
        case = self.service.inspect(self.judge, "VAL_POS_07_FIRE")
        self.assertIn("không khớp native PTS", case["reviewers"]["annotator_02"]["blocker"])
        task = self.service.assign(self.judge, "VAL_POS_07_FIRE", "synthetic")
        self.assertEqual(self.service.own_tasks(self.b), [])
        self.assertEqual(self.service.own_tasks(self.a)[0]["task_id"], task)
        self.tick_path.write_text(self.tick_path.read_text() + " ")
        with self.assertRaisesRegex(ValueError, "NATIVE_TIMELINE_PIN_MISMATCH"):
            self.service.task_source(self.a, task)

    def test_external_receipt_is_verified_reference_only(self):
        old, _, _ = self.pos08()
        owner_private, owner_public = generate_ed25519_keypair()
        reviewer_private, reviewer_public = generate_ed25519_keypair()
        trust_path = self.private / "public_root.json"
        trust_path.write_text(json.dumps({
            "schema": TRUST_ROOT_SCHEMA, "environment": "production",
            "keys": [
                {"key_id": "fixture-owner", "role": "project_owner", "actor_id": "owner",
                 "public_key_pem": owner_public.decode()},
                {"key_id": "fixture-b", "role": "reviewer_b", "actor_id": "second",
                 "public_key_pem": reviewer_public.decode()},
            ],
        }))
        root_sha = sha256(trust_path)
        info = {"source_sha256": self.source, "timeline_sha256": self.timeline_sha}
        scope = sign_payload({
            "schema": "firewatch-scientific-scope-v1", "trust_root_sha256": root_sha, "split": "validation",
            "media": {"POS_08": info}, "positive_events": {
                "VAL_POS_08_FIRE": {"video_id": "POS_08", "label": "FIRE", "intervals_pts": [[2, 8]]},
            },
        }, private_key_pem=owner_private, key_id="fixture-owner", role="project_owner", actor_id="owner")
        scope_path = self.private / "signed_scope.json"
        scope_path.write_text(json.dumps(scope))
        config = {"root_path": trust_path, "root_sha256": root_sha, "scope_path": scope_path,
                  "scope_sha256": sha256(scope_path)}
        statement = submitted_statement(self.repository, self.b, old["id"])
        payload = dict(info, video_id="POS_08", event_id="VAL_POS_08_FIRE", review_id=old["id"],
                       revision=old["revision"], scope_payload_sha256=scope["payload_sha256"], reviewer_actor_id="second",
                       reviewer_slot="annotator_02", decision="FIRE", intervals_pts=[[2, 8]],
                       blind_attestation=True, full_view_attestation=True, review_statement_sha256=digest(statement))

        def signed(body):
            return sign_payload(body, private_key_pem=reviewer_private, key_id="fixture-b",
                                role="reviewer_b", actor_id="second")

        original = self.protected_state()
        result = self.service.verify_external(self.judge, "VAL_POS_08_FIRE", signed(payload), config)
        self.assertFalse(result["official"])
        self.assertFalse(result["marker_present"])
        for changes in ({"intervals_pts": [[2, 9]]}, {"source_sha256": "0" * 64},
                        {"blind_attestation": False}, {"revision": True}):
            with self.subTest(changes=changes), self.assertRaises((ValueError, PermissionError)):
                self.service.verify_external(self.judge, "VAL_POS_08_FIRE", signed(payload | changes), config)
        tampered = copy.deepcopy(signed(payload))
        tampered["payload"]["blind_attestation"] = False
        with self.assertRaisesRegex(ValueError, "TAMPERED_PAYLOAD"):
            self.service.verify_external(self.judge, "VAL_POS_08_FIRE", tampered, config)
        app = AppTest.from_string(f"""
from pathlib import Path
from ground_truth_studio.config import Settings
from ground_truth_studio.review_repository import ReviewRepository
from ground_truth_studio.positive_remediation import PositiveRemediation
from ground_truth_studio.positive_remediation_page import _coordination
repository = ReviewRepository(Settings(Path({str(self.root)!r}), Path({str(self.private)!r})))
_coordination(PositiveRemediation(repository, {self.service.policy!r}), {self.judge!r})
""", default_timeout=20)
        env = {f"GT_REMEDIATION_{name.upper()}": str(value) for name, value in config.items()}
        with patch.dict("os.environ", env | {"GT_REMEDIATION_SCOPE_PATH": "", "GT_REMEDIATION_SCOPE_SHA256": ""}):
            app.run()
            self.assertFalse(app.exception)
            self.assertIn("GT_REMEDIATION_SCOPE_PATH, GT_REMEDIATION_SCOPE_SHA256", app.warning[-1].value)
            self.assertFalse(app.file_uploader)
        with patch.dict("os.environ", env):
            app.selectbox[0].set_value("VAL_POS_08_FIRE").run()
            app.file_uploader[0].set_value(("receipt.json", b"", "application/json")).run()
            next(button for button in app.button if button.label == "Xác minh chữ ký và provenance").click().run()
            self.assertIn("tệp JSON hợp lệ có nội dung", app.error[-1].value)
            app.file_uploader[0].set_value(("receipt.json", json.dumps(signed(payload)).encode(),
                                            "application/json")).run()
            next(button for button in app.button if button.label == "Xác minh chữ ký và provenance").click().run()
            self.assertFalse(app.exception)
            self.assertFalse(app.error)
            self.assertTrue(any("Chữ ký và provenance khớp" in message.value for message in app.info))
            self.assertIn("SIGNATURE_AND_PROVENANCE_ONLY", app.json[-1].value)
        self.assertEqual(original, self.protected_state())

    def test_official_form_explains_blank_invalid_and_empty_intervals(self):
        app = AppTest.from_string("""
from ground_truth_studio.positive_remediation_page import _official_adjudication
class Official:
    def available_exports(self, token):
        return []
    def approve_event(self, *args, **kwargs):
        raise AssertionError("Invalid intervals reached the approval service")
_official_adjudication(Official(), "synthetic", "VAL_POS_07_FIRE", [])
""").run()
        for text, hint in ((" ", "Hãy nhập Khoảng native PTS"), ("[[", "phải là JSON hợp lệ"),
                           ("[]", "Hãy nhập ít nhất một khoảng")):
            with self.subTest(text=text):
                app.text_input[0].set_value(text)
                app.button[0].click().run()
                self.assertFalse(app.exception)
                self.assertIn(hint, app.error[-1].value)

    def test_studio_views_hide_target_label_and_other_review_from_blind_task(self):
        old, smoke_a, smoke_b = self.pos08()
        self.service.assign(self.judge, "VAL_POS_08_FIRE", "restricted-coordinator-reference")
        policy = self.private / "canonical-policy.json"
        policy.write_text(json.dumps(self.service.policy))
        with patch.dict("os.environ", {"GT_CANONICAL_REVIEW_POLICY": str(policy),
                                        "GT_CANONICAL_REVIEW_POLICY_SHA256": sha256(policy)}):
            def render(token):
                return AppTest.from_string(f"""
from pathlib import Path
from ground_truth_studio.config import Settings
from ground_truth_studio.review_repository import ReviewRepository
from ground_truth_studio.positive_remediation_page import positive_remediation_page
settings = Settings(Path({str(self.root)!r}), Path({str(self.private)!r}))
positive_remediation_page(ReviewRepository(settings), {token!r}, None, None)
""", default_timeout=20).run()

            reviewer = render(self.b)
            self.assertFalse(reviewer.exception)
            self.assertEqual(reviewer.selectbox[0].options, ["POS_08"])
            for secret in ("restricted-coordinator-reference", old["id"], smoke_a["id"], smoke_b["id"], "VAL_POS_08_FIRE"):
                self.assertNotIn(secret, str(reviewer))
            judge = render(self.judge)
            self.assertFalse(judge.exception)
            judge.selectbox[0].set_value("VAL_POS_08_FIRE").run()
            self.assertFalse(judge.exception)
            self.assertIn(old["id"], "\n".join(str(widget.proto) for widget in judge.get("json")))


    def test_pos07_final_frame_and_concurrent_submit(self):
        self.locked(self.a, "POS_07", [])
        self.tick_path.write_text(json.dumps({
            "source_sha256": self.source, "frame_pts": [n * 3 + 7 for n in range(2406)],
            "end_pts": 7225, "time_base": [1, 30],
        }))
        self.service.policy["timelines"]["POS_07"]["sha256"] = sha256(self.tick_path)
        task = self.service.assign(self.judge, "VAL_POS_07_FIRE", "synthetic")
        before = self.protected_state()
        args = dict(full_view=True, independent=True)
        with self.assertRaisesRegex(ValueError, "Frame"):
            self.service.submit(self.a, task, "FIRE", 2, 2406, "fixture", **args)
        with self.assertRaises(PermissionError):
            self.service.submit(self.b, task, "FIRE", 2, 2405, "fixture", **args)
        self.assertEqual(len(self.service.inspect(self.judge, "VAL_POS_07_FIRE")["workflow_records"]), 1)

        start = Barrier(2)

        def submit():
            start.wait(timeout=5)
            try:
                self.service.submit(self.a, task, "FIRE", 2, 2405, "fixture", **args)
            except ConflictError:
                return "duplicate"
            return "saved"

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(lambda _: submit(), range(2)))
        self.assertCountEqual(outcomes, ["saved", "duplicate"])
        records = self.service.inspect(self.judge, "VAL_POS_07_FIRE")["workflow_records"]
        self.assertEqual(len(records), 2)
        self.assertEqual(records[-1]["intervals_pts"], [[13, 7222]])
        self.assertFalse(records[-1]["official"])
        self.assertEqual(before, self.protected_state())

    def test_studio_submit_retry_rollback_and_reconnect(self):
        self.locked(self.a, "POS_07", [])
        task = self.service.assign(self.judge, "VAL_POS_07_FIRE", "synthetic")
        before = self.protected_state()
        policy = self.private / "canonical-policy.json"
        policy.write_text(json.dumps(self.service.policy))
        app = f"""
from pathlib import Path
import streamlit as st
from ground_truth_studio.config import Settings
from ground_truth_studio.review_repository import ReviewRepository
from ground_truth_studio.positive_remediation_page import positive_remediation_page
settings = Settings(Path({str(self.root)!r}), Path({str(self.private)!r}))
positive_remediation_page(ReviewRepository(settings), st.session_state.token, None, None)
"""

        def render(token):
            session = AppTest.from_string(app, default_timeout=20)
            session.session_state["token"] = token
            session.run()
            self.assertFalse(session.exception)
            return session

        def button(session, label):
            return next(widget for widget in session.button if widget.label == label)

        with patch.dict("os.environ", {"GT_CANONICAL_REVIEW_POLICY": str(policy),
                                        "GT_CANONICAL_REVIEW_POLICY_SHA256": sha256(policy)}):
            reviewer = render(self.a)
            reviewer.radio[0].set_value("FIRE")
            reviewer.number_input[0].set_value(2)
            reviewer.number_input[1].set_value(19)
            reviewer.text_input[0].set_value("synthetic observation")
            reviewer.checkbox[0].check()
            button(reviewer, "Gửi bằng chứng bổ sung").click().run()
            self.assertFalse(reviewer.exception)
            self.assertIn("Chưa gửi được", reviewer.error[0].value)
            self.assertIn("Đã lưu bản nháp", reviewer.error[0].value)
            self.assertEqual(reviewer.text_input[0].value, "synthetic observation")
            reviewer.run()
            self.assertEqual(reviewer.number_input[1].value, 19)
            self.assertFalse(reviewer.checkbox[1].value)
            self.assertEqual(len(self.service.inspect(self.judge, "VAL_POS_07_FIRE")["workflow_records"]), 1)
            with self.assertRaises(PermissionError):
                self.service.load_draft(self.b, task)

            reviewer = render(self.a)
            self.assertEqual(reviewer.radio[0].value, "FIRE")
            self.assertEqual(reviewer.number_input[0].value, 2)
            self.assertEqual(reviewer.number_input[1].value, 19)
            self.assertEqual(reviewer.text_input[0].value, "synthetic observation")
            self.assertTrue(all(not value.value for value in reviewer.checkbox))
            reviewer.text_input[0].set_value("synthetic modified draft")
            button(reviewer, "Lưu bản nháp").click().run()
            self.assertEqual(reviewer.success[0].value, "Đã lưu bản nháp.")

            with self.repository.connection() as db:
                db.execute("""
                    CREATE TRIGGER verify_supplement_rollback BEFORE DELETE ON positive_supplement_drafts
                    BEGIN SELECT RAISE(ABORT, 'Synthetic rollback after audit insert'); END
                """)
            for checkbox in reviewer.checkbox:
                checkbox.check()
            button(reviewer, "Gửi bằng chứng bổ sung").click().run()
            self.assertFalse(reviewer.exception)
            self.assertIn("SQLite chưa ghi được", reviewer.error[0].value)
            self.assertEqual(len(self.service.inspect(self.judge, "VAL_POS_07_FIRE")["workflow_records"]), 1)
            self.assertEqual(self.service.load_draft(self.a, task), ("FIRE", 2, 19, "synthetic modified draft"))
            with self.repository.connection() as db:
                db.execute("DROP TRIGGER verify_supplement_rollback")

            button(reviewer, "Gửi bằng chứng bổ sung").click().run()
            self.assertFalse(reviewer.exception)
            self.assertIn("Đã gửi bằng chứng bổ sung: POS_07", reviewer.success[0].value)
            self.assertEqual(reviewer.number_input, [])
            self.assertIn("POS_07", render(self.a).success[0].value)
            judge = render(self.judge)
            self.assertIn("POSITIVE_SUPPLEMENT_SUBMITTED", "\n".join(str(widget.proto) for widget in judge.get("json")))
            self.assertIn(task, judge.get("json")[-1].value)
            with self.repository.connection() as db:
                self.assertIsNone(db.execute("SELECT 1 FROM positive_supplement_drafts WHERE task_id=?", (task,)).fetchone())
            self.assertEqual(before, self.protected_state())
