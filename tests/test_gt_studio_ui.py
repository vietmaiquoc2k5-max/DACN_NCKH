"""Execute Streamlit login, blind source frame navigation and marking on synthetic media."""
from __future__ import annotations

import json
import time
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest
from ground_truth_studio.independent_review import IndependentReview
from gt_studio_fixtures import StudioCase


class TestStudioUI(StudioCase):
    def settle(self, app):
        deadline = time.monotonic() + 15
        while any("PREPARING_SOURCE" in item.value for item in app.info):
            if time.monotonic() > deadline:
                self.fail("Background source preparation exceeded fixture timeout")
            time.sleep(.05)
            app.run()

    def draft_fixture(self, reviewer="second", video_id="NEG_01", revision=3):
        token = self.tokens[reviewer]
        draft = self.repository.start_review(token, video_id)
        payload = dict(draft["payload"], notes=f"fixture {reviewer} {video_id}", evidence_ref="FIXTURE_ONLY")
        for current_revision in range(revision):
            draft = self.repository.save(token, draft["id"], current_revision, payload, None)
        return draft

    def draft_snapshot(self):
        with self.repository.connection() as db:
            drafts = [
                (row["id"], row["revision"], json.loads(row["payload"]), sha256(row["payload"].encode()).hexdigest())
                for row in db.execute("SELECT id, revision, payload FROM review_sessions ORDER BY id")
            ]
            heads = [tuple(row) for row in db.execute("SELECT * FROM review_heads ORDER BY video_id, slot")]
            audit_count = db.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0]
        return drafts, heads, audit_count

    def fixture_editor(self):
        app = AppTest.from_string(
            "import streamlit as st\n"
            "from ground_truth_studio.app import review_page\n"
            "state = st.session_state\n"
            "review_page(state.fixture_repository, state.fixture_videos, state.fixture_token, state.fixture_kind)\n",
            default_timeout=60,
        )
        app.session_state["fixture_repository"] = self.repository
        app.session_state["fixture_videos"] = self.videos
        app.session_state["fixture_token"] = self.tokens["second"]
        app.session_state["fixture_kind"] = "negative"
        return app

    @contextmanager
    def read_only_editor(self):
        connection = self.repository.connection

        @contextmanager
        def query_only_connection():
            with connection() as db:
                db.execute("PRAGMA query_only=ON")
                yield db

        app = self.fixture_editor()
        before = self.draft_snapshot()
        with patch.object(self.repository, "connection", query_only_connection):
            yield app
        self.assertEqual(self.draft_snapshot(), before)

    def open_draft(self, app):
        next(button for button in app.button if button.label == "Mở / tiếp tục phiên review").click().run()
        self.settle(app)
        self.assertFalse(app.exception)
        self.assertFalse(app.error)

    def test_locked_pos08_shows_amendment_only_to_annotator_02(self):
        first = self.submit("first", "POS_08", [self.event("POS_08")])
        fire = self.submit("second", "POS_08", [self.event("POS_08")])
        other_positive = self.submit("second", "POS_01", [self.event("POS_01")])
        token = self.tokens["second"]
        draft = IndependentReview(self.repository).start(token, "POS_08")
        payload = dict(draft["payload"], events=[self.event("POS_08", "SMOKE")],
                       attest_full_view=True, attest_independent=True, evidence_ref="fixture")
        draft = self.annotations.save(token, draft["id"], draft["revision"], payload, submit=False)
        smoke = self.annotations.save(token, draft["id"], draft["revision"], payload, submit=True)
        assert smoke["revision"] == 2
        before = self.draft_snapshot()

        app = self.fixture_editor()
        app.session_state["fixture_kind"] = "positive"
        app.session_state["active_review"] = smoke["id"]
        app.run()
        assert not app.exception
        form = next(expander for expander in app.expander if expander.label == "Đề nghị chỉnh lý POS_08")
        assert self.draft_snapshot() == before
        form.text_area[0].set_value("Đối chiếu hai bản khóa trong fixture.")
        form.button[0].click().run()
        assert not app.exception
        assert any("Đã lưu yêu cầu" in item.value for item in app.success)
        records, heads, audits = self.draft_snapshot()
        assert (records, heads, audits) == (before[0], before[1], before[2] + 1)
        assert self.repository.review(token, fire["id"]) == fire
        assert self.repository.review(token, smoke["id"]) == smoke

        for reviewer, review in (("first", first), ("second", other_positive)):
            app.session_state["fixture_token"] = self.tokens[reviewer]
            app.session_state["active_review"] = review["id"]
            app.run()
            assert not app.exception
            assert not any(expander.label == "Đề nghị chỉnh lý POS_08" for expander in app.expander)

    def test_review_session_resume_without_payload(self):
        draft = self.draft_fixture()
        with self.read_only_editor() as app:
            app.run()
            self.open_draft(app)
            del app.session_state["editing_payload"]
            self.assertEqual(app.session_state["editing_review"], draft["id"])
            self.open_draft(app)
            self.assertEqual(app.session_state["editing_payload"], dict(draft["payload"], attest_independent=False))

    def test_review_session_resume_preserves_pending_payload(self):
        draft = self.draft_fixture()
        with self.read_only_editor() as app:
            app.run()
            self.open_draft(app)
            app.text_area[0].set_value("unsaved fixture note").run()
            pending_payload = app.session_state["editing_payload"]
            self.open_draft(app)
            self.assertEqual(app.session_state["editing_review"], draft["id"])
            self.assertIs(app.session_state["editing_payload"], pending_payload)
            self.assertEqual(app.session_state["editing_payload"]["notes"], "unsaved fixture note")

    def test_review_session_switch_loads_other_review(self):
        previous = self.draft_fixture()
        target = self.draft_fixture(video_id="POS_01", revision=1)
        with self.read_only_editor() as app:
            app.run()
            self.open_draft(app)
            self.assertEqual(app.session_state["editing_review"], previous["id"])
            app.session_state["fixture_kind"] = "positive"
            app.run()
            self.open_draft(app)
            self.assertEqual(app.session_state["editing_review"], target["id"])
            self.assertEqual(app.session_state["editing_payload"], dict(target["payload"], attest_independent=False))

    def assert_editor_rejects(self, app, review_id):
        app.session_state["active_review"] = review_id
        app.run()
        self.assertFalse(app.exception)
        self.assertEqual([error.value for error in app.error], ["Only your own review is visible here"])
        for key in ("active_review", "editing_review", "editing_payload"):
            self.assertNotIn(key, app.session_state)
        self.assertFalse(any(button.label == "Save Draft" for button in app.button))

    def test_review_session_missing_review_is_rejected(self):
        self.draft_fixture()
        with self.read_only_editor() as app:
            app.run()
            self.open_draft(app)
            self.assert_editor_rejects(app, "missing-review")

    def test_review_session_other_owner_is_rejected(self):
        other = self.draft_fixture(reviewer="first")
        self.draft_fixture()
        with self.read_only_editor() as app:
            app.run()
            self.open_draft(app)
            self.assert_editor_rejects(app, other["id"])

    def test_review_session_open_resume_does_not_write_revision_three(self):
        draft = self.draft_fixture()
        self.assertEqual(draft["revision"], 3)
        with self.read_only_editor() as app:
            app.run()
            self.open_draft(app)
            self.open_draft(app)
            self.assertTrue(any("Revision 3" in caption.value for caption in app.caption))
            self.assertEqual(app.session_state["editing_payload"], dict(draft["payload"], attest_independent=False))

    def test_stale_editor_cannot_overwrite_newer_draft(self):
        draft = self.draft_fixture()
        app = self.fixture_editor().run()
        self.open_draft(app)
        app.text_area[0].set_value("older unsaved note").run()
        latest = self.repository.save(
            self.tokens["second"], draft["id"], draft["revision"],
            dict(draft["payload"], notes="newer saved note"), None,
        )
        before = self.draft_snapshot()

        next(button for button in app.button if button.label == "Save Draft").click().run()

        self.assertFalse(app.exception)
        self.assertEqual(self.draft_snapshot(), before)
        self.assertEqual(app.session_state["editing_payload"]["notes"], "older unsaved note")
        next(button for button in app.button if button.label == "Nạp lại draft đã lưu").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.text_area[0].value, "newer saved note")
        self.assertEqual(app.session_state["editing_revision"], latest["revision"])
        self.assertEqual(self.draft_snapshot(), before)

    def test_save_keeps_its_revision_if_readback_sees_another_writer(self):
        draft = self.draft_fixture()
        app = self.fixture_editor().run()
        self.open_draft(app)
        app.text_area[0].set_value("note saved by editor").run()
        original_save = self.annotations.save

        def save_with_later_readback(token, review_id, revision, payload):
            saved = original_save(token, review_id, revision, payload)
            return self.repository.save(
                token, review_id, saved["revision"], dict(payload, notes="later writer"), saved["source"],
            )

        with patch("ground_truth_studio.app.AnnotationService.save", side_effect=save_with_later_readback):
            next(button for button in app.button if button.label == "Save Draft").click().run()

        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["editing_revision"], draft["revision"] + 1)
        self.assertEqual(app.session_state["editing_payload"]["notes"], "note saved by editor")
        self.assertTrue(any(button.label == "Nạp lại draft đã lưu" for button in app.button))

    def test_pending_marks_require_add_before_persisting_interval(self):
        token = self.tokens["second"]
        draft = self.repository.start_review(token, "NEG_01")
        app = self.fixture_editor().run()
        self.open_draft(app)

        def button(label):
            return next(item for item in app.button if item.label == label)

        def saved():
            return self.repository.review(token, draft["id"])

        next(item for item in app.selectbox if item.label == "Nhãn").set_value("SMOKE").run()
        next(item for item in app.selectbox if item.label == "Quyết định semantic").set_value("CONTAINS_SMOKE").run()
        app.number_input[0].set_value(2).run()
        button("Mark Start").click().run()
        self.assertTrue(button("Save Draft").disabled)
        app.number_input[0].set_value(8).run()
        button("Mark End").click().run()
        self.assertTrue(button("Save Draft").disabled)
        self.assertTrue(button("Submit Review").disabled)
        self.assertEqual(saved(), draft)

        button("Bỏ mốc chưa thêm").click().run()
        self.assertFalse(button("Save Draft").disabled)
        self.assertEqual(saved(), draft)
        app.number_input[0].set_value(2).run()
        button("Mark Start").click().run()
        app.number_input[0].set_value(8).run()
        button("Mark End").click().run()
        button("Add Event").click().run()
        self.assertFalse(button("Save Draft").disabled)
        self.assertEqual(saved(), draft)

        button("Save Draft").click().run()
        persisted = saved()
        self.assertEqual((persisted["status"], persisted["revision"]), ("DRAFT", 1))
        event, = persisted["payload"]["events"]
        self.assertEqual((event["label"], event["frame_start"], event["frame_end"]), ("SMOKE", 2, 8))

        app = self.fixture_editor().run()
        self.open_draft(app)
        self.assertEqual(app.session_state["editing_payload"]["events"], [event])
        next(item for item in app.text_input if item.label == "Evidence reference").set_value("SYNTHETIC_ONLY")
        next(item for item in app.checkbox if item.label.startswith("Tôi đã xem")).check()
        button("Submit Review").click().run()
        submitted = saved()
        self.assertEqual((submitted["status"], submitted["revision"]), ("SUBMITTED", 2))
        self.assertEqual(submitted["payload"]["events"], [event])
        self.assertFalse(app.exception)

    def test_login_frame_seek_mark_and_save_draft(self):
        config = self.private / "ui_test_settings.json"
        config.write_text(json.dumps({"repo_root": str(self.root), "private_dir": str(self.private)}))
        entry = Path(__file__).resolve().parent.parent / "ground_truth_studio/app.py"
        with patch.dict("os.environ", {"GT_STUDIO_CONFIG": str(config), "GT_STUDIO_PRIVATE_DIR": str(self.private)}):
            app = AppTest.from_file(entry, default_timeout=60).run()
            self.assertFalse(app.exception)
            app.text_input[0].set_value("second")
            app.text_input[1].set_value("synthetic-password-123")
            app.button[0].click().run()
            self.assertNotIn("Adjudication", app.radio[0].options)
            app.radio[0].set_value("Positive Review").run()
            next(button for button in app.button if button.label == "Mở / tiếp tục phiên review").click().run()
            self.settle(app)
            try:
                self.assertFalse(app.exception)
                self.assertFalse(app.error)
                # AppTest exposes ImageList as imgs in 1.50 and image in 1.66.
                images = app.get("image") + app.get("imgs")
                self.assertEqual(len(images), 1)
                self.assertTrue(images[0].proto.imgs[0].url)
                next(button for button in app.button if button.label == "Next Frame →").click().run()
                self.assertEqual(app.number_input[0].value, 1)
                next(button for button in app.button if button.label == "Mark Start").click().run()
                app.number_input[0].set_value(8).run()
                next(button for button in app.button if button.label == "Mark End").click().run()
                next(button for button in app.button if button.label == "Add Event").click().run()
                next(button for button in app.button if button.label == "Save Draft").click().run()
                self.assertFalse(app.exception)
                self.assertFalse(app.error)
                review = self.repository.own_reviews(self.tokens["second"])[0]
                self.assertEqual(review["status"], "DRAFT")
                self.assertEqual(len(review["payload"]["events"]), 1)
                self.assertEqual(review["payload"]["events"][0]["frame_start"], 1)
                self.assertEqual(review["payload"]["events"][0]["frame_end"], 8)
                stable_id = review["payload"]["events"][0]["event_id"]
                next(button for button in app.button if button.label == "Edit").click().run()
                app.number_input[0].set_value(2).run()
                next(button for button in app.button if button.label == "Mark Start").click().run()
                app.number_input[0].set_value(9).run()
                next(button for button in app.button if button.label == "Mark End").click().run()
                next(button for button in app.button if button.label == "Cập nhật interval").click().run()
                next(button for button in app.button if button.label == "Save Draft").click().run()
                event = self.repository.own_reviews(self.tokens["second"])[0]["payload"]["events"][0]
                self.assertEqual(event["event_id"], stable_id)
                self.assertEqual((event["frame_start"], event["frame_end"]), (2, 9))
                next(button for button in app.button if button.label == "Delete").click().run()
                next(button for button in app.button if button.label == "Save Draft").click().run()
                self.assertEqual(self.repository.own_reviews(self.tokens["second"])[0]["payload"]["events"], [])
                app.radio[0].set_value("Negative Review").run()
                next(button for button in app.button if button.label == "Mở / tiếp tục phiên review").click().run()
                self.settle(app)
                app.number_input[0].set_value(2).run()
                next(button for button in app.button if button.label == "Mark Start").click().run()
                app.number_input[0].set_value(8).run()
                next(button for button in app.button if button.label == "Mark End").click().run()
                next(button for button in app.button if button.label == "Add Event").click().run()
                next(box for box in app.selectbox if box.label == "Quyết định semantic").set_value("CONTAINS_FIRE").run()
                next(box for box in app.selectbox if box.label == "Ánh sáng trong video").set_value("MIXED").run()
                next(box for box in app.selectbox if box.label == "Tình huống gây nhiễu chính").set_value("REFLECTION").run()
                next(item for item in app.text_input if item.label == "Evidence reference").set_value("SYNTHETIC_UI_FIXTURE_ONLY")
                next(item for item in app.checkbox if item.label == "Tôi đã xem toàn bộ nguồn gốc và chịu trách nhiệm cho review này").check()
                next(button for button in app.button if button.label == "Submit Review").click().run()
                self.assertFalse(app.error)
                negative = next(row for row in self.repository.own_reviews(self.tokens["second"]) if row["video_id"] == "NEG_01")
                self.assertEqual(negative["payload"]["lighting_label"], "MIXED")
                self.assertEqual(negative["payload"]["scene_context"], "REFLECTION")
                self.submit("first", "NEG_01", [self.event("NEG_01")], "CONTAINS_FIRE")
                next(button for button in app.button if button.label == "Đăng xuất").click().run()
                app.text_input[0].set_value("judge")
                app.text_input[1].set_value("synthetic-password-123")
                app.button[0].click().run()
                app.radio[0].set_value("Adjudication").run()
                self.assertFalse(app.error)
                next(box for box in app.selectbox if box.label == "Quyết định cuối").set_value("ACCEPT").run()
                next(item for item in app.text_area if item.label == "Lý do phân xử").set_value("SYNTHETIC_UI_FIXTURE_ONLY")
                next(item for item in app.text_input if item.label == "Bằng chứng phân xử").set_value("SYNTHETIC_UI_FIXTURE_ONLY")
                next(button for button in app.button if button.label == "Ghi quyết định phân xử").click().run()
                self.assertFalse(app.error)
                self.assertFalse(app.exception)
                next(radio for radio in app.radio if radio.label == "Điều hướng").set_value("Export Report").run()
                next(button for button in app.button if button.label == "Xuất bundle mới trong private directory").click().run()
                self.assertFalse(app.error)
                self.assertFalse(app.exception)
                self.assertTrue(list((self.private / "exports").glob("*/ground_truth_provenance.json")))
            finally:
                next(button for button in app.button if button.label == "Đăng xuất").click().run()
