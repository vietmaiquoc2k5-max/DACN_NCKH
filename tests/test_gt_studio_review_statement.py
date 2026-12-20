"""Check locked review exports with synthetic media and accounts."""
import csv
import hashlib
import json
import os
from pathlib import Path
import unittest

from gt_studio_fixtures import StudioCase
import test_gt_studio_v61_browser as studio_browser

from ground_truth_studio.integrity_service import sha256
from ground_truth_studio.v6_review_staging import NAMESPACE, canonical_bytes, submitted_statement


class TestReviewStatement(StudioCase):
    app_server = studio_browser.TestStudioBrowserV61.app_server

    def locked_positive(self):
        # Mirror POS_08: the inventory pins the same video under a historical alias.
        video = self.repository.video("POS_08")
        alias = video["relative_path"]
        path = self.root / "datasets/missing/pos08.avi"
        path.parent.mkdir()
        path.write_bytes(self.negative.read_bytes())
        listing = self.root / "data/video_dataset_list.csv"
        with listing.open(newline="", encoding="utf-8") as stream:
            reader = csv.DictReader(stream)
            rows, fields = list(reader), reader.fieldnames
        for row in rows:
            if row["video_id"] == "POS_08":
                row["relative_path"] = path.relative_to(self.root).as_posix()
            else:
                row["file_name"] = row["video_id"] + ".avi"
        with listing.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        source_sha = sha256(path)
        inventory = self.root / "data/video_catalog_local_v2.json"
        inventory.write_text(json.dumps({"videos": [
            {"video_id": "POS_08", "relative_path": alias, "sha256": source_sha}
        ]}), encoding="utf-8")
        video.update(relative_path=path.relative_to(self.root).as_posix(), expected_sha256=None, available=True)
        with self.repository.connection() as db:
            db.execute("UPDATE videos SET data=? WHERE id='POS_08'", (json.dumps(video),))
        token = self.tokens["second"]
        draft = self.repository.start_review(token, "POS_08")
        event = {
            "event_id": "synthetic-smoke", "label": "SMOKE", "start_sec": 0.0, "end_sec": 1.9,
            "frame_start": 0, "frame_end": 19, "timestamp_provenance": "SOURCE_PTS",
            "source_sha256": source_sha,
        }
        payload = dict(draft["payload"], events=[event], notes="Quan sát thấy khói, không thấy lửa.",
                       evidence_ref="SYNTHETIC", attest_independent=True, attest_full_view=True)
        source = {"source_sha256": source_sha}
        self.repository.save(token, draft["id"], 0, payload, source)
        locked = self.repository.save(token, draft["id"], 1, payload, source, submit=True)
        return locked, path, inventory

    def review_snapshot(self):
        with self.repository.connection() as db:
            return tuple([tuple(row) for row in db.execute(query)] for query in (
                "SELECT * FROM review_sessions ORDER BY id",
                "SELECT * FROM review_heads ORDER BY video_id,slot",
                "SELECT * FROM adjudications ORDER BY id",
                "SELECT * FROM audit_log WHERE action<>'LOGIN' ORDER BY id",
            ))

    def test_alias_export_binds_locked_revision_and_requires_own_account(self):
        locked, _, _ = self.locked_positive()
        before = self.review_snapshot()
        statement = submitted_statement(self.repository, self.tokens["second"], locked["id"])
        self.assertEqual(statement, {
            "schema": NAMESPACE, "video_id": "POS_08", "source_sha256": locked["source"]["source_sha256"],
            "review_id": locked["id"], "revision": 2, "slot": "annotator_02",
            "reviewer_id": "second", "person_id": "synthetic-person-second",
            "submitted_at": locked["submitted_at"], "payload": locked["payload"],
        })
        for owner in ("first", "judge", "owner"):
            with self.assertRaises(PermissionError):
                submitted_statement(self.repository, self.tokens[owner], locked["id"])
        self.assertEqual(self.review_snapshot(), before)

    def test_source_pin_and_audit_must_match(self):
        locked, path, inventory = self.locked_positive()
        token = self.tokens["second"]
        def check():
            return submitted_statement(self.repository, token, locked["id"])
        original = inventory.read_bytes()
        items = json.loads(original)
        pin = items["videos"][0]
        for rows in ([], [dict(pin, sha256="a" * 64)], [pin, pin]):
            inventory.write_text(json.dumps({"videos": rows}), encoding="utf-8")
            with self.assertRaises(ValueError):
                check()
        inventory.write_bytes(original)
        video = self.repository.video("POS_08")
        with self.repository.connection() as db:
            db.execute("UPDATE videos SET data=? WHERE id='POS_08'", (json.dumps(dict(video, expected_sha256="a" * 64)),))
        with self.assertRaises(ValueError):
            check()
        with self.repository.connection() as db:
            db.execute("UPDATE videos SET data=? WHERE id='POS_08'", (json.dumps(video),))
        media = path.read_bytes()
        path.write_bytes(media + b"changed")
        with self.assertRaises(ValueError):
            check()
        path.write_bytes(media)
        with self.repository.connection() as db:
            db.execute("DELETE FROM audit_log WHERE ref=? AND action='SUBMIT_REVIEW'", (locked["id"],))
        with self.assertRaisesRegex(ValueError, "Submission audit"):
            check()

    @unittest.skipUnless(os.environ.get("GT_STUDIO_BROWSER"), "Set GT_STUDIO_BROWSER for real browser download")
    def test_browser_downloads_locked_pos08_and_negative_statement(self):
        from playwright.sync_api import expect, sync_playwright

        locked, _, _ = self.locked_positive()
        token = self.tokens["second"]
        draft = self.repository.start_review(token, "NEG_01")
        negative = self.repository.save(token, draft["id"], 0, dict(
            draft["payload"], decision="VERIFIED_NEGATIVE", evidence_ref="SYNTHETIC",
            attest_full_view=True, attest_independent=True,
        ), {"source_sha256": sha256(self.negative)}, submit=True)
        before = self.review_snapshot()
        with self.app_server() as url, sync_playwright() as pw, pw.chromium.launch(
            executable_path=os.environ["GT_STUDIO_BROWSER"]
        ) as browser:
            context = browser.new_context(accept_downloads=True)
            page = context.new_page()
            page.on("console", lambda msg: print(f"Browser console {msg.type}: {msg.text}") if msg.type == "error" else None)
            page.on("pageerror", lambda error: print(f"Browser page exception: {error}"))

            def watch(socket):
                def received(frame):
                    message = "Failed to generate file for download"
                    if message in (frame.decode("utf-8", "ignore") if isinstance(frame, bytes) else frame):
                        print(f"Streamlit WebSocket response: {message}")
                socket.on("framereceived", received)

            page.on("websocket", watch)
            page.goto(url)
            page.get_by_role("textbox", name="Reviewer ID").fill("second")
            page.get_by_label("Mật khẩu").fill("synthetic-password-123")
            page.get_by_role("button", name="Đăng nhập").click()
            for menu, review in (("Positive Review", locked), ("Negative Review", negative)):
                page.get_by_text(menu, exact=True).click()
                page.get_by_role("button", name="Mở / tiếp tục phiên review").click()
                expect(page.get_by_text(f"Trạng thái: SUBMITTED · Revision {review['revision']}", exact=False)).to_be_visible()
                button = page.get_by_role("button", name="Tải bản review để ký độc lập")
                with page.expect_download(timeout=12000) as transfer:
                    button.click()
                download = transfer.value
                self.assertEqual(download.suggested_filename, f"{review['video_id']}_review_statement.json")
                self.assertIsNone(download.failure())
                content = Path(download.path()).read_bytes()
                statement = json.loads(content.decode("utf-8"))
                self.assertEqual(statement, submitted_statement(self.repository, self.tokens["second"], review["id"]))
                self.assertEqual(statement["payload"], review["payload"])
                self.assertEqual(content, canonical_bytes(statement))
                if menu == "Positive Review":
                    self.assertIn(review["payload"]["notes"].encode("utf-8"), content)
                response = context.request.get(download.url)
                self.assertEqual(response.status, 200)
                self.assertEqual(response.headers["content-type"], "application/json")
                self.assertEqual(response.body(), content)
                print(f"{download.suggested_filename}: HTTP 200 application/json, {len(content)} bytes, "
                      f"SHA-256 {hashlib.sha256(content).hexdigest()}, browser {browser.version}")
        self.assertEqual(self.review_snapshot(), before)
