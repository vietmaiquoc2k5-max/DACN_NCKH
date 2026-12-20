"""Opt-in real browser acceptance on loopback with synthetic media and accounts.

Set GT_STUDIO_BROWSER to a Chromium browser executable and install Playwright.
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from gt_studio_fixtures import StudioCase
from ground_truth_studio.video_service import MediaServer, VideoService


@unittest.skipUnless(os.environ.get("GT_STUDIO_BROWSER"), "Set GT_STUDIO_BROWSER to run browser acceptance")
class TestStudioBrowserV61(StudioCase):
    def test_player_source_switch_and_vfr_presentation(self):
        from playwright.sync_api import expect, sync_playwright

        directory = self.root / "datasets/browser-fixtures"
        directory.mkdir()
        fixture = directory / "vfr.mp4"
        subprocess.run([self.settings.ffmpeg, "-nostdin", "-v", "error", "-i", str(self.negative), "-vf",
                        "setpts=(N+floor(N/3))*0.1/TB", "-fps_mode", "vfr", "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", str(fixture)], check=True)
        metadata = self.videos.inspect({"relative_path": "datasets/browser-fixtures/vfr.mp4"})
        self.assertGreater(len({round(b-a, 3) for a, b in zip(metadata["source_pts"], metadata["source_pts"][1:])}), 1)
        (directory / "player.html").write_bytes(Path("ground_truth_studio/player/index.html").read_bytes())
        (directory / "before.html").write_bytes(subprocess.check_output([
            "git", "show", "2d96ab620cf0a417c5ee8ae928328d849b44223a:ground_truth_studio/player/index.html",
        ]))
        (directory / "host.html").write_text("""
            <iframe src="player.html" width="900" height="520"></iframe>
            <script>window.events=[];addEventListener('message',e=>events.push(e.data));</script>
        """, encoding="utf-8")
        media = MediaServer(self.repository)
        self.addCleanup(media.close)
        with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=directory)) as server:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                with sync_playwright() as pw, pw.chromium.launch(executable_path=os.environ["GT_STUDIO_BROWSER"]) as browser:
                    page = browser.new_page()
                    page.add_init_script("""window.presentationTrace=[];
                        const request=HTMLVideoElement.prototype.requestVideoFrameCallback;
                        HTMLVideoElement.prototype.requestVideoFrameCallback=function(cb){
                            return request.call(this,(now,m)=>{
                                presentationTrace.push([m.mediaTime,this.currentTime,this.seeking]);
                                cb(now,m);
                            });
                        };
                    """)
                    page.goto(f"http://127.0.0.1:{server.server_port}/host.html")
                    frame = page.frame_locator("iframe")
                    def bind(name, seek_time=0):
                        url = media.grant(self.tokens["second"], fixture)
                        page.evaluate("""([name, t, url])=>document.querySelector('iframe').contentWindow.postMessage(
                            {type:'streamlit:render',args:{url,bridge:name,seek_nonce:0,seek_time:t}}, '*')
                        """, [name, seek_time, url])
                    bind("first")
                    expect(frame.locator("#start")).to_be_enabled(timeout=10000)
                    begin = time.monotonic()
                    frame.locator("#seek").fill("0.5")
                    frame.locator("#go").click()
                    try:
                        expect(frame.locator("#start")).to_be_enabled()
                    except AssertionError:
                        print(frame.locator("video").evaluate("""v=>({
                            current:v.currentTime,seeking:v.seeking,ready:v.readyState,
                            displayed,priorFrame,seekFrame,requestedTime,trace:presentationTrace
                        })"""))
                        raise
                    frame.locator("#start").click()
                    page.wait_for_function("events.some(e=>e.value?.bridge==='first')")
                    first = page.evaluate("events.find(e=>e.value?.bridge==='first').value")
                    self.assertEqual(VideoService.presented_index(metadata, first["timestamp"]),
                                     VideoService.index_at_time(metadata, 0.5))
                    print(f"V6.1 VFR seek and mark confirmed: {(time.monotonic()-begin)*1000:.1f} ms")
                    self.assertTrue(frame.locator("video").evaluate("v=>v.paused"))
                    frame.locator("#play").click()
                    self.assertFalse(frame.locator("video").evaluate("v=>v.paused"))
                    bind("second")
                    expect(frame.locator("#start")).to_be_enabled()
                    frame.locator("#end").click()
                    page.wait_for_function("events.some(e=>e.value?.bridge==='second')")
                    second = page.evaluate("events.find(e=>e.value?.bridge==='second').value")
                    self.assertEqual(second["timestamp"], 0)
                    page.evaluate("document.querySelector('iframe').src='before.html'")
                    page.wait_for_function("document.querySelector('iframe').contentWindow.location.pathname.endsWith('/before.html')")
                    frame.locator("#end").wait_for()
                    frame.locator("video").evaluate("""v=> {
                        window.framePresented=false;
                        v.requestVideoFrameCallback(()=>window.framePresented=true);
                    }""")
                    bind("baseline")
                    page.wait_for_function("document.querySelector('iframe').contentWindow.framePresented")
                    before = frame.locator("video").evaluate("""v=>{
                        const start=performance.now();
                        document.getElementById('seek').value='.5';
                        document.getElementById('go').click();
                        document.getElementById('end').click();
                        return performance.now()-start;
                    }""")
                    page.wait_for_function("events.some(e=>e.value?.action==='mark_end' && !e.value.bridge)")
                    old_mark = page.evaluate("events.find(e=>e.value?.action==='mark_end' && !e.value.bridge).value.timestamp")
                    self.assertEqual(old_mark, 0)
                    print(f"Baseline VFR immediate mark: {before:.1f} ms, emitted stale frame {old_mark:.3f} s for seek to 0.5 s")
            finally:
                server.shutdown()
                thread.join()

    @contextmanager
    def app_server(self, entrypoint="ground_truth_studio/app.py"):
        cfg = self.private / "fixture_config.json"
        cfg.write_text(json.dumps({"repo_root": str(self.root), "private_dir": str(self.private)}))
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        # Keep the child log outside the SQLite fixture tree. On Windows its
        # inherited handle must not race cleanup of the review directory.
        with tempfile.TemporaryFile() as log:
            app = subprocess.Popen([
                sys.executable, "-B", "-m", "streamlit", "run", str(entrypoint),
                "--server.address", "127.0.0.1", "--server.port", str(port), "--server.headless", "true",
                "--browser.gatherUsageStats", "false",
            ], env={**os.environ, "GT_STUDIO_CONFIG": str(cfg), "GT_STUDIO_PRIVATE_DIR": str(self.private)},
                stdout=log, stderr=subprocess.STDOUT)
            url = f"http://127.0.0.1:{port}"
            try:
                for _ in range(100):
                    try:
                        urllib.request.urlopen(url + "/_stcore/health", timeout=1).close()
                        break
                    except (OSError, urllib.error.URLError):
                        if app.poll() is not None:
                            self.fail("Fixture Studio process exited before health check")
                        time.sleep(.1)
                else:
                    self.fail("Fixture Studio did not start")
                yield url
            finally:
                app.terminate()
                app.wait(timeout=15)
                if sys.exc_info()[0] is not None:
                    log.seek(0)
                    print(log.read().decode("utf-8", errors="replace"))

    @staticmethod
    def open_negative(page, url, reviewer, *, expect_drafts=True):
        page.goto(url)
        page.get_by_role("textbox", name="Reviewer ID").fill(reviewer)
        page.get_by_label("Mật khẩu").fill("synthetic-password-123")
        page.get_by_role("button", name="Đăng nhập").click()
        page.get_by_text("Negative Review", exact=True).click()
        if expect_drafts:
            page.get_by_role("heading", name="BẢN NHÁP CỦA TÔI — MY SAVED DRAFTS").wait_for()

    def test_legacy_repository_prompts_restart_then_recovers_same_draft(self):
        from playwright.sync_api import expect, sync_playwright

        legacy = self.private / "legacy_repository.txt"
        legacy.write_bytes(subprocess.check_output([
            "git", "show", "2d96ab620cf0a417c5ee8ae928328d849b44223a:ground_truth_studio/review_repository.py",
        ]))
        mixed_app = self.private / "mixed_runtime.py"
        mixed_app.write_text(
            "import runpy\nfrom pathlib import Path\n"
            "import ground_truth_studio.review_repository as repo\n"
            "if hasattr(repo.ReviewRepository, 'own_saved_drafts'):\n"
            f"    exec(compile(Path({str(legacy)!r}).read_bytes(), repo.__file__, 'exec'), vars(repo))\n"
            "assert not hasattr(repo.ReviewRepository, 'own_saved_drafts')\n"
            "runpy.run_path('ground_truth_studio/app.py', run_name='__main__')\n",
            encoding="utf-8",
        )
        token = self.tokens["second"]
        draft = self.repository.start_review(token, "NEG_01")
        payload = dict(draft["payload"], notes="synthetic saved draft before code update")
        saved = self.annotations.save(token, draft["id"], 0, payload)
        with sync_playwright() as pw, pw.chromium.launch(executable_path=os.environ["GT_STUDIO_BROWSER"]) as browser:
            with self.app_server(mixed_app) as url:
                page = browser.new_page()
                self.open_negative(page, url, "second", expect_drafts=False)
                expect(page.get_by_text("đang lệch phiên bản", exact=False)).to_be_visible()
                expect(page.get_by_text("AttributeError", exact=False)).to_have_count(0)
                expect(page.get_by_role("button", name="Save Draft")).to_have_count(0)
                self.assertEqual(self.repository.review(token, draft["id"]), saved)
                page.close()
            with self.app_server() as url:
                page = browser.new_page()
                self.open_negative(page, url, "second")
                page.get_by_role("button", name="Tiếp tục NEG_01").click()
                expect(page.locator("textarea")).to_have_value(payload["notes"], timeout=20000)
                self.assertEqual(self.repository.review(token, draft["id"]), saved)
                print("Mixed UI/backend: restart guidance shown; clean process resumed the identical saved session.")

    def test_seek_mark_draft_restart_and_reviewer_isolation(self):
        from playwright.sync_api import expect, sync_playwright

        first = self.tokens["first"]
        hidden = self.repository.start_review(first, "NEG_01")
        self.repository.save(first, hidden["id"], 0, dict(hidden["payload"], notes="PRIVATE FIRST FIXTURE"), None)
        with sync_playwright() as pw, pw.chromium.launch(executable_path=os.environ["GT_STUDIO_BROWSER"]) as browser:
            with self.app_server() as url:
                page = browser.new_page(color_scheme="dark")
                self.open_negative(page, url, "second")
                expect(page.get_by_role("button", name="Tiếp tục NEG_01")).to_have_count(0)
                page.get_by_role("button", name="Mở / tiếp tục phiên review").click()
                page.get_by_role("button", name="Bật trình phát video").click()
                player = page.frame_locator('iframe[title$="gt_source_player"]')
                expect(player.locator("#start")).to_be_enabled(timeout=20000)
                begin = time.monotonic()
                blocked_inside_seek = player.locator("video").evaluate("""video => {
                    const seek = document.getElementById('seek');
                    for (const second of [1.3, 0.1, 0.4]) {
                        seek.value = second;
                        document.getElementById('go').click();
                        document.getElementById('start').click();
                        document.getElementById('end').click();
                        if (!document.getElementById('start').disabled ||
                            !document.getElementById('end').disabled) return false;
                    }
                    return true;
                }""")
                self.assertTrue(blocked_inside_seek)
                expect(player.locator("#readiness")).to_contain_text("0.400000 s")
                print(f"fixture browser rapid seek to confirmed frame: {(time.monotonic()-begin)*1000:.1f} ms")
                player.locator("#start").click()
                expect(page.get_by_text("Onset: 0.4 · Offset: —", exact=True)).to_be_visible()
                expect(page.get_by_role("button", name="Submit Review")).to_be_disabled()
                for onset, offset in ((None, "0.8"), ("1.0", "1.5")):
                    if onset:
                        player.locator("#seek").fill(onset)
                        player.locator("#go").click()
                        expect(player.locator("#start")).to_be_enabled()
                        player.locator("#start").click()
                        expect(page.get_by_text("Onset: 1.0 · Offset: —", exact=True)).to_be_visible()
                    player.locator("#seek").fill(offset)
                    player.locator("#go").click()
                    try:
                        expect(player.locator("#end")).to_be_enabled()
                    except AssertionError:
                        print(player.locator("video").evaluate("""v => ({
                            ready: v.readyState, seeking: v.seeking, paused: v.paused, current: v.currentTime,
                            rendered: document.getElementById('readiness').textContent,
                            generation, pendingSeek, callback, displayed, seekNonce
                        })"""))
                        raise
                    player.locator("#end").click()
                    expect(page.get_by_text(f"Offset: {float(offset)}", exact=False)).to_be_visible()
                    page.get_by_role("button", name="Add Event").click()
                    expect(page.get_by_role("button", name="Save Draft")).to_be_enabled()
                page.get_by_role("button", name="Save Draft").click()
                expect(page.get_by_text("Đã lưu bền vững bản nháp")).to_be_visible()
                expect(page.get_by_text("Revision 1 · 2 interval", exact=False)).to_be_visible()
                record, = self.repository.own_saved_drafts(self.tokens["second"], "negative")
                saved = self.repository.review(self.tokens["second"], record["id"])["payload"]["events"]
                self.assertEqual([(e["start_sec"], e["end_sec"]) for e in saved], [(0.4, 0.8), (1.0, 1.5)])
                artifacts = os.environ.get("GT_STUDIO_BROWSER_ARTIFACTS")
                if artifacts:
                    page.screenshot(path=str(Path(artifacts)/"fixture_dark_draft.png"))
                self.open_negative(page, url, "second")
                page.get_by_role("button", name="Tiếp tục NEG_01").click()
                expect(page.get_by_text("0.4000 → 0.8000s", exact=False)).to_be_visible()
                page.close()
            with self.app_server() as url:
                page = browser.new_page(color_scheme="light")
                self.open_negative(page, url, "second")
                page.get_by_role("button", name="Tiếp tục NEG_01").click()
                expect(page.get_by_text("1.0000 → 1.5000s", exact=False)).to_be_visible(timeout=20000)
                expect(page.get_by_text("PRIVATE FIRST FIXTURE")).to_have_count(0)
                self.assertEqual(record, self.repository.own_saved_drafts(self.tokens["second"], "negative")[0])
                if artifacts:
                    page.screenshot(path=str(Path(artifacts)/"fixture_light_resume.png"))
