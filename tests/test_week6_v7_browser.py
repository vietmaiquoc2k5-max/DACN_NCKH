"""Opt-in real-browser proof that a submitted reviewer cannot export both locks."""
import os
import unittest

from gt_studio_fixtures import StudioCase
import test_gt_studio_v61_browser as studio_browser

from ground_truth_studio.independent_review import IndependentReview


@unittest.skipUnless(os.environ.get("GT_STUDIO_BROWSER"), "Set GT_STUDIO_BROWSER to run browser acceptance")
class TestV7PairAccessBrowser(StudioCase):
    app_server = studio_browser.TestStudioBrowserV61.app_server
    open_negative = staticmethod(studio_browser.TestStudioBrowserV61.open_negative)

    def test_reviewer_cannot_export_competing_locked_payload(self):
        from playwright.sync_api import expect, sync_playwright

        for owner in ("first", "second"):
            token = self.tokens[owner]
            row = IndependentReview(self.repository).start(token, "NEG_01")
            payload = dict(row["payload"], attest_full_view=True, attest_independent=True, decision="VERIFIED_NEGATIVE",
                           evidence_ref="SYNTHETIC", notes=f"private synthetic annotation of {owner}")
            self.annotations.save(token, row["id"], row["revision"], payload, submit=True)
        with self.app_server() as url, sync_playwright() as pw, pw.chromium.launch(
            executable_path=os.environ["GT_STUDIO_BROWSER"]
        ) as browser:
            page = browser.new_page()
            self.open_negative(page, url, "second")
            page.get_by_role("button", name="Mở / tiếp tục phiên review").click()
            page.get_by_text("Đánh giá độc lập A/B — giữ nguyên nhãn chung cũ", exact=True).click()
            export = page.get_by_role("button", name="Xuất hai lượt độc lập đã Submit")
            expect(export).to_be_visible(timeout=30000)
            expect(page.get_by_test_id("stApp")).to_have_attribute(
                "data-test-script-state", "notRunning", timeout=30000,
            )
            export.click()
            expect(page.get_by_text("This session is not authorized", exact=True)).to_be_visible(timeout=30000)
            expect(page.get_by_text("private synthetic annotation of first", exact=False)).to_have_count(0)
            self.assertEqual(list((self.private / "exports").glob("independent_dual_*")), [])
