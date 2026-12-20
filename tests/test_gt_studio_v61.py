"""Hotfix V6.1 regression coverage using synthetic reviews and source timestamps."""
from __future__ import annotations

from unittest.mock import patch

from gt_studio_fixtures import StudioCase
from streamlit.testing.v1 import AppTest
from ground_truth_studio.app import accept_player_mark
from ground_truth_studio.review_repository import ReviewRepository
from ground_truth_studio.video_service import VideoService


class TestDraftAccess(StudioCase):
    def test_owner_recovers_exact_session_and_intervals_after_reopen(self):
        first, second = self.tokens["first"], self.tokens["second"]
        hidden = self.repository.start_review(first, "NEG_01")
        draft = self.repository.start_review(second, "NEG_01")
        events = [self.event("NEG_01", "SMOKE", 2, 5), self.event("NEG_01", "SMOKE", 8, 11)]
        payload = dict(draft["payload"], events=events, decision="CONTAINS_SMOKE",
                       notes="synthetic private note", evidence_ref="SYNTHETIC", attest_full_view=True)
        self.annotations.save(second, draft["id"], 0, payload)
        reopened = ReviewRepository(self.settings)
        rows = reopened.own_saved_drafts(second, "negative")
        self.assertEqual([(r["id"], r["revision"], r["intervals"]) for r in rows], [(draft["id"], 1, 2)])
        self.assertTrue(rows[0]["saved_at"])
        self.assertEqual(reopened.review(second, draft["id"])["payload"], payload)
        with self.assertRaises(PermissionError):
            reopened.review(second, hidden["id"])
        submitted = self.annotations.save(second, draft["id"], 1, payload, submit=True)
        self.assertEqual(reopened.own_saved_drafts(second, "negative"), [])
        with self.assertRaises(ValueError):
            self.annotations.save(second, draft["id"], 2, payload)
        self.assertEqual(reopened.review(second, draft["id"]), submitted)

    def test_rolled_back_save_has_no_receipt(self):
        token = self.tokens["second"]
        review = self.repository.start_review(token, "NEG_01")
        with patch.object(self.repository, "log", side_effect=OSError("synthetic audit failure")):
            with self.assertRaises(OSError):
                self.annotations.save(token, review["id"], 0, review["payload"])
        row, = self.repository.own_saved_drafts(token, "negative")
        self.assertEqual(row["revision"], 0)
        self.assertIsNone(row["saved_at"])

    def test_editor_keeps_marks_on_duplicate_and_no_receipt_on_save_failure(self):
        token = self.tokens["second"]
        review = self.repository.start_review(token, "NEG_01")
        event = self.event("NEG_01", "FIRE", 2, 8)
        self.annotations.save(token, review["id"], 0, dict(review["payload"], events=[event]))
        self.videos.inspect(self.repository.video("NEG_01"))
        app = AppTest.from_string("""
import streamlit as st
from ground_truth_studio.app import review_page
review_page(st.session_state.fixture_repo, st.session_state.fixture_videos,
            st.session_state.fixture_token, 'negative')
""", default_timeout=40)
        app.session_state["fixture_repo"] = self.repository
        app.session_state["fixture_videos"] = self.videos
        app.session_state["fixture_token"] = token
        app.session_state["active_review"] = review["id"]
        app.run()
        button = lambda label: next(w for w in app.button if w.label == label)
        for index, label in ((2, "Mark Start"), (8, "Mark End")):
            app.number_input[0].set_value(index).run()
            button(label).click().run()
        self.assertTrue(button("Submit Review").disabled)
        button("Add Event").click().run()
        self.assertEqual(app.session_state["editing_payload"]["events"], [event])
        self.assertTrue(any("interval trùng" in el.value for el in app.error))
        button("Bỏ mốc chưa thêm").click().run()
        with patch.object(self.repository, "log", side_effect=OSError("synthetic audit failure")):
            button("Save Draft").click().run()
        self.assertFalse(app.success)
        self.assertTrue(any("Không xác nhận được lần lưu" in el.value for el in app.error))
        self.assertEqual(self.repository.review(token, review["id"])["revision"], 1)


def test_player_bridge_rejects_previous_session_seek_and_out_of_order_marks():
    action = {"action": "mark_end", "bridge": "a", "seek_nonce": 3,
              "timestamp": 1.6, "instance": 100.0, "sequence": 4}
    assert accept_player_mark(action, "a", 3, (100, 3))
    assert not accept_player_mark(action, "a", 3, (100, 4))
    assert not accept_player_mark(action, "a", 3, (101, 1))
    assert not accept_player_mark(action, "b", 3, (0, 0))
    assert not accept_player_mark(action, "a", 4, (0, 0))


def test_confirmed_cfr_and_vfr_pts_require_source_frame():
    for points in ([0.04, .08, .12, .16], [.04, .08, .17, .21]):
        metadata = {"source_pts": points, "playback_time_offset_sec": points[0]}
        assert VideoService.presented_index(metadata, points[2]) == 2
        for seconds in (-1, .05, 8):
            try:
                VideoService.presented_index(metadata, seconds)
            except ValueError:
                continue
            raise AssertionError("No source frame at this presentation timestamp")
