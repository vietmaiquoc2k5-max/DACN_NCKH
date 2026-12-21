"""Private D-Fire review tests on synthetic images and the real Studio browser."""
from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import socket
import sqlite3
import subprocess
import sys
import time
import urllib.request
from contextlib import closing, contextmanager
from unittest import skipUnless
from unittest.mock import patch

import cv2
import numpy as np
import pytest

from ground_truth_studio.dfire_review import (
    CONFLICT, DFireReview, EVIDENCE, parse_boxes, pending_queue_csv, review_queue, rounding_queue,
)
from ground_truth_studio.bbox_service import validate_boxes
from ground_truth_studio.dfire_geometry import clip_proposals
from ground_truth_studio.dfire_rounding import analyze_rounding, bbox_statistics, compare_draft, serialize_review_boxes
from ground_truth_studio.review_repository import ConflictError
from gt_studio_fixtures import StudioCase
from scripts.week6.analyze_dfire_v9_2 import transitive_leads
from scripts.week6.controlled_remediation_v9 import label_counts
from scripts.week6.prepare_remediation_v9_1 import box_plan


def test_restoration_leads_exclude_direct_overlap_and_test_groups():
    rows = [{"path": p, "split": s, "pixel_sha256": p} for p, s in (
        ("a","train"),("b","train"),("c","val"),("d","train"),("locked","test"),
    )]
    groups = [{"pixel_sha256":p,"group_id":g} for p,g in zip("abcd", "xxxy")]
    groups.append({"pixel_sha256":"locked","group_id":"y"})
    queue = [{"group_id":"x","retained_split":"val"},{"group_id":"y","retained_split":"test"}]
    edges = [{"path_a":"a","path_b":"b"},{"path_a":"b","path_b":"c"}]
    result = transitive_leads(rows,{"c","locked"},groups,queue,edges)
    assert [r["path"] for r in result] == ["a"]


@pytest.mark.parametrize(("raw", "reason"), [
    (b"1 .199999 .5 .400000 .300000\n", "OUTSIDE_ROUNDING_BOUND"),
    (b"1 .199999 .5 -.4 .3\n", "INVALID_CENTER_OR_SIZE"),
    (b"1 .199999 .5 0 .3\n", "INVALID_CENTER_OR_SIZE"),
    (b"2 .199999 .5 .4 .3\n", "INVALID_CLASS_OR_ROW"),
    (b"0 NaN .5 .4 .3\n", "INVALID_COORDINATE"),
    (b"0 Inf .5 .4 .3\n", "INVALID_COORDINATE"),
    (b"1 .2 .5 .4 .3\n", "NO_OUT_OF_BOUNDS_CORRECTION"),
    (b"1 .199 .5 .4 .3\n", "OUTSIDE_ROUNDING_BOUND"),
])
def test_rounding_rejects_insufficient_evidence(raw, reason):
    assert analyze_rounding(raw, 640, 480)[:2] == (reason, None)


def test_rounding_candidate_preserves_class_count_and_is_idempotent():
    raw = b"1 .199999 .5 .4 .3\n0 .5 .6 .2 .4\n"
    reason, proposal, shifts = analyze_rounding(raw, 640, 480)
    assert reason == "WITHIN_DECIMAL_AND_PIXEL_BOUNDS"
    assert proposal == b"1 0.1999995 0.5 0.399999 0.3\n0 0.5 0.6 0.2 0.4\n"
    assert max(max(pair) for pair in shifts) < 0.5
    assert analyze_rounding(raw, 640, 480) == (reason, proposal, shifts)
    assert analyze_rounding(proposal, 640, 480)[1] is None


def test_bbox_equivalence_rejects_class_geometry_and_ambiguous_matches():
    a, b, c = parse_boxes(b"1 .25 .4 .2 .3\n1 .75 .4 .2 .3\n0 .5 .8 .2 .3\n")
    assert compare_draft([a, b], [a, b]) == "EXACT_MATCH"
    assert compare_draft([{**a, "x": math.nextafter(a["x"], 1)}, b], [a, b]) == "NUMERIC_REPRESENTATION_ONLY"
    assert compare_draft([b, a], [a, b]) == "ORDER_ONLY"
    assert compare_draft([b, a, a], [a, a, b]) == "AMBIGUOUS_MATCH"
    assert compare_draft([c, a], [a, b]) == "CLASS_CHANGE"
    assert compare_draft([{**a, "class_id": 0}, {**c, "class_id": 1}], [a, c]) == "CLASS_CHANGE"
    assert compare_draft([a], [a, b]) == "BOX_COUNT_CHANGE"
    assert compare_draft([{**a, "x": .250001}, b], [a, b]) == "MATERIAL_GEOMETRY_CHANGE"
    assert compare_draft([{**a, "x": .01}], [a]) == "INVALID_DRAFT"
    assert compare_draft([{**a, "h": 0}], [a]) == "INVALID_DRAFT"
    assert compare_draft([{**a, "x": math.nan}], [a]) == "INVALID_DRAFT"
    assert compare_draft([{**a, "w": math.inf}], [a]) == "INVALID_DRAFT"
    assert compare_draft([a], [a], source_matches=False) == "SOURCE_MISMATCH"


def test_legacy_equivalence_requires_exact_source_reconstruction():
    raw = b"1 0.97421875 0.5347222222222222 0.051562500000000004 0.08055555555555556\n"
    _, source, shifts = analyze_rounding(raw, 640, 480)
    _, _, old = box_plan(raw, 640, 480, "val")
    original, candidate = parse_boxes(old), parse_boxes(source)
    assert original != candidate
    evidence = {"legacy": original, "dimensions": (640, 480), "shifts": shifts}
    assert compare_draft(original, candidate, **evidence) == "TECHNICALLY_EQUIVALENT_GEOMETRY"
    edited = [{**original[0], "y": original[0]["y"] - 1e-8}]
    assert compare_draft(edited, candidate, **evidence) == "MATERIAL_GEOMETRY_CHANGE"


@pytest.mark.parametrize(("axis","extent","center"), [
    ("y", "h", .89999999965),  # WEB04188 failure shape: bottom
    ("y", "h", .10000000035),  # WEB05110 failure shape: top
    ("x", "w", .10000000035),
    ("x", "w", .89999999965),
])
def test_review_serialization_round_trips_boundary_boxes(axis, extent, center):
    box = {**parse_boxes(b"1 .5 .5 .2 .2\n")[0], axis: center, extent: .2000000006}
    other = parse_boxes(b"0 .5 .5 .2 .2\n")[0]
    with pytest.raises(ValueError, match="outside normalized image"):
        label_counts(validate_boxes([box, other]).encode("ascii"))
    encoded = serialize_review_boxes([box, other])
    assert parse_boxes(encoded) == [box, other]
    assert label_counts(encoded) == {"0": 1, "1": 1}
    assert serialize_review_boxes(parse_boxes(encoded)) == encoded


def test_review_serialization_fails_closed_and_counts_each_overlay_separately():
    raw = b"1 .1 .5 .4 .2\n1 .5 .5 .2 .2\n0 .5 .5 .2 .2\n"
    original = parse_boxes(raw, coordinate=str)
    current = parse_boxes(b"0 .5 .5 .2 .2\n1 .2 .5 .4 .2\n")
    assert bbox_statistics(original, 640, 480) == {
        "smoke": 1, "fire": 2, "total": 3, "violations": 1, "max_overrun_px": 64.,
    }
    assert bbox_statistics(current, 640, 480) == {
        "smoke": 1, "fire": 1, "total": 2, "violations": 0, "max_overrun_px": 0.,
    }
    with pytest.raises(ValueError, match="outside normalized image"):
        serialize_review_boxes(parse_boxes(raw))
    # A sub-nanounit real overrun still fails the unchanged exact validator.
    with pytest.raises(ValueError, match="outside normalized image"):
        serialize_review_boxes([{**current[1], "x": .19999999999}])


def test_review_serialization_uses_exact_binary_fallback_at_the_edge():
    # The exact float center is half the width, but the shortest decimals
    # 0.30000000000000004 and 0.6000000000000001 would cross x=0.
    box = {"class_id": 0, "x": .30000000000000004, "y": .5, "w": .6000000000000001, "h": .2}
    with pytest.raises(ValueError, match="outside normalized image"):
        label_counts(b"0 .30000000000000004 .5 .6000000000000001 .2\n")
    encoded = serialize_review_boxes([box])
    assert label_counts(encoded) == {"0": 1}
    assert parse_boxes(encoded) == [box]
    assert bbox_statistics([box], 640, 480)["violations"] == 0


def test_geometry_clipping_measures_exact_intersection_and_retains_class():
    source = parse_boxes(b"1 .1 .9 .4 .4\n0 .5 .5 .2 .2\n", coordinate=str)
    measures, candidate = clip_proposals(source, 100, 200)
    assert measures[0]["outside_edges"] == ("left", "bottom")
    assert measures[0]["overrun_px"] == (10, 0, 0, 20)
    assert measures[0]["intersection_xyxy_px"] == (0, 140, 30, 200)
    assert measures[0]["intersection_area_px2"] == 1800
    assert measures[0]["intersection_iou"] == .5625
    assert [box["class_id"] for box in candidate] == [1, 0]
    assert parse_boxes(serialize_review_boxes(candidate)) == candidate
    assert bbox_statistics(candidate, 100, 200)["violations"] == 0


def test_geometry_clipping_fails_closed_when_any_box_is_entirely_outside():
    source = parse_boxes(b"1 -1 .5 .4 .4\n0 .5 .5 .2 .2\n", coordinate=str)
    measures, candidate = clip_proposals(source, 100, 200)
    assert measures[0]["intersection_area_px2"] == 0
    assert measures[0]["proposal_xywh"] is None
    assert candidate is None


class TestDFireReview(StudioCase):
    @contextmanager
    def app_server(self):
        config = self.private / "fixture_config.json"
        config.write_text(json.dumps({"repo_root": str(self.root), "private_dir": str(self.private)}), encoding="utf-8")
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        url = f"http://127.0.0.1:{port}"
        app = subprocess.Popen([
            sys.executable, "-B", "-m", "streamlit", "run", "ground_truth_studio/app.py",
            "--server.address", "127.0.0.1", "--server.port", str(port), "--server.headless", "true",
            "--browser.gatherUsageStats", "false", "--theme.base", "dark",
        ], env={**os.environ, "GT_STUDIO_CONFIG": str(config), "GT_STUDIO_PRIVATE_DIR": str(self.private)},
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            deadline = time.monotonic() + 35
            while True:
                try:
                    urllib.request.urlopen(url + "/_stcore/health", timeout=1).close()
                    break
                except OSError:
                    if app.poll() is not None or time.monotonic() > deadline:
                        self.fail("Fixture Studio did not start")
                    time.sleep(.2)
            yield url
        finally:
            app.terminate()
            app.wait(timeout=15)

    def setUp(self):
        super().setUp()
        evidence = self.root / EVIDENCE
        evidence.mkdir(parents=True)
        images, geometry = [], []
        for split, status, cx in (
            ("train", "ROUNDING_PROPOSAL_REVIEW_REQUIRED", ".199999"),
            ("val", "MANUAL_GEOMETRY", ".1"),
            ("test", "LOCKED_TEST_REQUIRES_POLICY", ".1"),
        ):
            source = self.root / "datasets/dfire" / split
            (source / "images").mkdir(parents=True)
            (source / "labels").mkdir()
            image = source / "images" / "fixture.png"
            annotation = source / "labels" / "fixture.txt"
            assert cv2.imwrite(str(image), np.full((480, 640, 3), 180, dtype=np.uint8))
            annotation.write_bytes(f"1 {cx} .5 .4 .3\n".encode())
            case = f"{split}/images/fixture.png"
            images.append({"path": case, "split": split, "raw_sha256": self.sha(image),
                           "annotation_sha256": self.sha(annotation)})
            geometry.append({"path": case,"split": split,"state": status,"max_overrun_px": .00064 if split == "train" else 64})
        for filename, rows in (("GEOMETRY_PROPOSALS.csv",geometry),("STRICT_CANDIDATE_MANIFEST.csv",images)):
            with (evidence/filename).open("w", encoding="utf-8", newline="") as stream:
                writer=csv.DictWriter(stream, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
        (evidence/"RUN_MANIFEST.json").write_text(json.dumps({"artifact_sha256": {
            p.name:self.sha(p) for p in evidence.iterdir()}}),encoding="utf-8")

    @staticmethod
    def sha(p):
        return hashlib.sha256(p.read_bytes()).hexdigest()

    def add_rounding_cases(self, *names):
        self.add_review_cases("train", *names)

    def add_review_cases(self, split, *names):
        evidence = self.root / EVIDENCE
        for path in evidence.glob("*.csv"):
            with path.open(encoding="utf-8", newline="") as stream:
                rows = list(csv.DictReader(stream))
            template = next(row for row in rows if row["split"] == split)
            rows.extend({**template, "path": f"{split}/images/{name}.png"} for name in names)
            with path.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(template))
                writer.writeheader()
                writer.writerows(rows)
        (evidence / "RUN_MANIFEST.json").write_text(json.dumps({"artifact_sha256": {
            p.name: self.sha(p) for p in evidence.glob("*.csv")}}), encoding="utf-8")
        dataset = self.root / "datasets/dfire" / split
        for directory, suffix in (("images", ".png"), ("labels", ".txt")):
            original = dataset / directory / f"fixture{suffix}"
            for name in names:
                original.with_name(f"{name}{suffix}").write_bytes(original.read_bytes())

    def test_clipping_proposal_read_only_until_explicit_authorized_save(self):
        service = DFireReview(self.repository)
        first = self.tokens["first"]
        case = "val/images/fixture.png"
        source = self.root / "datasets/dfire/val/labels/fixture.txt"
        before = source.read_bytes()
        row, _, original, _ = service.inspect(first, case, include_clipping=True)
        candidate = row["clipping_boxes"]
        assert candidate != original and len(candidate) == len(original)
        assert not service.history(first)
        test, _, _, _ = service.inspect(first, "test/images/fixture.png", include_clipping=True)
        assert "clipping_boxes" not in test
        with pytest.raises(PermissionError):
            service.save(first,"test/images/fixture.png",0,"DRAFT",candidate,"fixture",False)
        with pytest.raises(ValueError):
            service.save(first,case,0,"CONFIRM",original,"fixture",True)
        service.save(first,case,0,"DRAFT",candidate,"fixture",False)
        service.save(first,case,1,"CONFIRM",candidate,"fixture",True)
        with pytest.raises(ConflictError):
            service.save(first,case,1,"CONFIRM",candidate,"fixture",True)
        assert [r["decision"] for r in service.history(first)[case]] == ["DRAFT","CONFIRM"]
        assert not service.history(self.tokens["second"])
        assert source.read_bytes() == before

    @skipUnless(os.environ.get("GT_DFIRE_BROWSER"), "Run the Studio browser acceptance job to enable D-Fire browser tests")
    def test_browser_geometry_clipping_explicit_save_next_and_refresh(self):
        from playwright.sync_api import expect, sync_playwright

        self.add_review_cases("val", "other")
        service = DFireReview(self.repository)
        first = self.tokens["first"]
        case = "val/images/fixture.png"
        following = "val/images/other.png"
        source = self.root / "datasets/dfire/val/labels/fixture.txt"
        before = source.read_bytes()
        with patch.dict(os.environ, {"GT_DFIRE_GEOMETRY_ASSIST":"1"}), self.app_server() as url, sync_playwright() as pw, pw.chromium.launch(
            executable_path=os.environ["GT_DFIRE_BROWSER"]
        ) as browser:
            page = browser.new_page()

            def login():
                page.get_by_label("Mật khẩu").fill("synthetic-password-123")
                page.get_by_role("textbox", name="Reviewer ID").fill("first")
                page.get_by_role("button", name="Đăng nhập").click()
                page.get_by_text("Kiểm định bbox D-Fire", exact=True).first.click()

            page.goto(url)
            login()
            page.locator(".st-key-dfire_bucket").get_by_role("combobox").click()
            page.get_by_role("option",name="Kiểm định hình học",exact=True).click()
            expect(page.get_by_text(f"Ảnh đang kiểm định: {case}",exact=True)).to_be_visible()
            clipping = page.get_by_text("Dùng đề xuất clipping",exact=True)
            clipping.click()
            expect(page.get_by_role("radio",name="Dùng đề xuất clipping")).to_be_checked()
            assert not service.history(first)
            form = page.get_by_test_id("stForm").filter(has_text="Đang chỉnh sửa từ đề xuất clipping")
            expect(form).to_be_visible()
            note = form.get_by_role("textbox", name="Ghi chú kiểm định")
            note.fill("fixture geometry")
            note.press("Tab")
            expect(note).to_have_value("fixture geometry")
            form.get_by_text("Tôi đã kiểm tra ảnh và các box",exact=True).click()
            expect(form.get_by_role("checkbox",name="Tôi đã kiểm tra ảnh và các box")).to_be_checked()
            form.get_by_role("button",name="Xác nhận và chuyển ảnh tiếp theo").click()
            expect(page.get_by_text(f"Ảnh đang kiểm định: {following}",exact=True)).to_be_visible()
            saved = service.history(first)[case]
            assert len(saved)==1 and saved[0]["decision"]=="CONFIRM"
            assert saved[0]["boxes"]==service.inspect(first,case,include_clipping=True)[0]["clipping_boxes"]
            page.reload()
            login()
            expect(page.get_by_text(f"Ảnh đang kiểm định: {following}",exact=True)).to_be_visible()
        assert source.read_bytes()==before and service.history(first)[case]==saved

    def test_atomic_batch_preserves_drafts_and_rolls_back(self):
        self.add_rounding_cases("other")
        first, second = self.tokens["first"], self.tokens["second"]
        service = DFireReview(self.repository)
        evidence = service.rounding_evidence(first)
        one, two = evidence
        pin = evidence[one]["proposal_sha256"]
        requests = {one: (0, pin), two: (0, pin)}
        with pytest.raises(ValueError, match="số lượng"):
            service.approve_rounding_batch(first, requests, 1, True)
        with pytest.raises(ValueError, match="phạm vi"):
            service.approve_rounding_batch(first, requests, 2, False)
        with pytest.raises(PermissionError):
            service.approve_rounding_batch(self.tokens["owner"], requests, 2, True)
        for split in ("val", "test"):
            with pytest.raises(PermissionError):
                service.approve_rounding_batch(first, {f"{split}/images/fixture.png": (0, pin)}, 1, True)
        assert service.history(first) == {}

        wrong = [{**evidence[one]["boxes"][0], "y": 0.55}]
        service.save(first, one, 0, "DRAFT", wrong, "keep this draft", False)
        initial = service.history(first)
        assert rounding_queue(evidence, initial)[one]["classification"] == CONFLICT
        with pytest.raises(ConflictError, match="Revision"):
            service.approve_rounding_batch(first, requests, 2, True)
        with pytest.raises(ConflictError, match="bản nháp"):
            service.approve_rounding_batch(first, {**requests, one: (1, pin)}, 2, True)
        with pytest.raises(ValueError, match="không còn hợp lệ"):
            service.approve_rounding_batch(second, {**requests, two: (0, "stale proposal hash")}, 2, True)
        with closing(sqlite3.connect(service.storage)) as db, db:
            db.execute("CREATE TRIGGER fixture_abort BEFORE INSERT ON decisions "
                       "WHEN NEW.case_id='train/images/other.png' "
                       "BEGIN SELECT RAISE(ABORT, 'fixture rollback'); END")
        with pytest.raises(sqlite3.IntegrityError, match="fixture rollback"):
            service.approve_rounding_batch(second, requests, 2, True)
        assert service.history(second) == {}
        assert service.history(first) == initial
        with closing(sqlite3.connect(service.storage)) as db, db:
            db.execute("DROP TRIGGER fixture_abort")

        service.save(second, one, 0, "DRAFT", evidence[one]["boxes"], "matching draft", False)
        batch_id = service.approve_rounding_batch(second, {**requests, one: (1, pin)}, 2, True)
        restarted = DFireReview(self.repository)
        assert restarted.history(first) == initial
        saved = restarted.history(second)
        assert [item["decision"] for item in saved[one]] == ["DRAFT", "CONFIRM"]
        assert saved[one][0]["note"] == "matching draft"
        for case in requests:
            audit = saved[case][-1]["rounding_batch"]
            assert (audit["id"], audit["size"], audit["scope"]) == (batch_id, 2, "TECHNICAL_COORDINATES_ONLY")
            assert hashlib.sha256(audit["proposal_label"].encode()).hexdigest() == pin
        assert self.sha(service.root / "train/labels/fixture.txt") == service.cases[one]["annotation_sha256"]
        with pytest.raises(ConflictError):
            restarted.approve_rounding_batch(second, requests, 2, True)
        (service.root / "train/labels/other.txt").write_bytes(b"1 .6 .6 .2 .2\n")
        with pytest.raises(ValueError, match="không còn hợp lệ"):
            restarted.approve_rounding_batch(first, {two: (0, pin)}, 1, True)
        assert restarted.history(first) == initial

    @skipUnless(os.environ.get("GT_DFIRE_BROWSER"), "Run the Studio browser acceptance job to enable D-Fire browser tests")
    def test_browser_rounding_batch_requires_confirmation(self):
        from playwright.sync_api import expect, sync_playwright

        self.add_rounding_cases("other", "saved")
        owner = self.tokens["first"]
        service = DFireReview(self.repository)
        saved_case = "train/images/saved.png"
        proposal = service.rounding_evidence(owner)[saved_case]["boxes"]
        service.save(owner, saved_case, 0, "DRAFT", [{**proposal[0], "y": 0.55}], "keep this draft", False)
        with self.app_server() as url, sync_playwright() as pw, pw.chromium.launch(
            executable_path=os.environ["GT_DFIRE_BROWSER"]
        ) as browser:
            page = browser.new_page()
            page.goto(url)
            page.get_by_role("textbox", name="Reviewer ID").fill("first")
            page.get_by_label("Mật khẩu").fill("synthetic-password-123")
            page.get_by_role("button", name="Đăng nhập").click()
            navigation = page.get_by_test_id("stSidebar").get_by_role("radio", name="Kiểm định bbox D-Fire", exact=True)
            self.expect_review_rendered(page, navigation)
            navigation.locator("xpath=ancestor::label[1]").click()
            expect(navigation).to_be_checked()
            rounding = page.get_by_text("Phân tích làm tròn và duyệt theo lô", exact=True)
            self.expect_review_rendered(page, rounding)
            rounding.click()
            preview_button = page.get_by_role("button", name="Kiểm tra phạm vi lô")
            page.get_by_role("button", name="Chọn tất cả ảnh đủ điều kiện").click()
            expect(page.get_by_text("Đã chọn 2 ảnh.", exact=True)).to_be_visible()
            for case in ("train/images/fixture.png", "train/images/other.png"):
                expect(page.get_by_test_id("stMultiSelectTagsContainer").get_by_text(case, exact=True)).to_be_visible()
            preview_button.click()
            expect(page.get_by_text("Lô sẽ lưu quyết định tọa độ cho 2 ảnh đã chọn.")).to_be_visible()
            page.get_by_role("button", name="Lưu quyết định cho cả lô").click()
            expect(page.get_by_text("Không lưu lô.", exact=False)).to_be_visible()
            assert list(service.history(owner)) == [saved_case]
            page.get_by_text("Tôi xác nhận sửa tọa độ kỹ thuật cho đúng 2 ảnh trong danh sách này.", exact=True).click()
            page.get_by_role("button", name="Lưu quyết định cho cả lô").click()
            expect(page.get_by_text("Đã lưu 2 quyết định kỹ thuật.", exact=False)).to_be_visible()
            saved = DFireReview(self.repository).history(owner)
            approvals = [head[-1] for head in saved.values() if head[-1]["decision"] == "CONFIRM"]
            assert len(approvals) == 2
            assert len({head["rounding_batch"]["id"] for head in approvals}) == 1
            assert saved[saved_case][-1]["note"] == "keep this draft"
            assert not service.history(self.tokens["second"])
            page.get_by_text("Bản nháp của tôi", exact=True).click()
            page.get_by_role("button", name="Tiếp tục bản nháp").click()
            expect(page.get_by_role("textbox", name="Ghi chú kiểm định")).to_have_value("keep this draft")

    @skipUnless(os.environ.get("GT_DFIRE_BROWSER"), "Run the Studio browser acceptance job to enable D-Fire browser tests")
    def test_browser_manual_confirm_next_and_restore_position(self):
        from playwright.sync_api import expect, sync_playwright

        self.add_rounding_cases("other")
        service = DFireReview(self.repository)
        token = self.tokens["first"]
        cases = ("train/images/fixture.png", "train/images/other.png")
        proof = service.rounding_evidence(token)
        for case in cases:
            draft = [{**proof[case]["boxes"][0], "y": .55}]
            service.save(token, case, 0, "DRAFT", draft, "original draft", False)

        with self.app_server() as url, sync_playwright() as pw, pw.chromium.launch(
            executable_path=os.environ["GT_DFIRE_BROWSER"]
        ) as browser:
            page = browser.new_page()

            def login():
                page.get_by_role("textbox", name="Reviewer ID").fill("first")
                page.get_by_label("Mật khẩu").fill("synthetic-password-123")
                page.get_by_role("button", name="Đăng nhập").click()
                page.get_by_text("Kiểm định bbox D-Fire", exact=True).first.click()

            page.goto(url)
            login()
            page.get_by_text("Phân tích làm tròn và duyệt theo lô", exact=True).click()
            review_views = page.locator(".st-key-dfire_rounding_view")
            conflict_view = review_views.get_by_text("Xung đột với bản nháp", exact=True)
            expect(conflict_view).to_be_visible()
            conflict_view.click()
            expect(review_views.get_by_role("radio", name="Xung đột với bản nháp", exact=True)).to_be_checked()
            self.expect_review_rendered(page, page.get_by_text(f"Ảnh đang kiểm định: {cases[0]}", exact=True))
            page.get_by_text("Giữ bản nháp", exact=True).click()
            expect(page.get_by_role("radio", name="Giữ bản nháp", exact=True)).to_be_checked()
            # The choice remounts the canvas and form while the old form can
            # still be visible. Wait for the read-only canvas before attesting.
            frame = page.frame_locator('iframe[title*="human_bbox_canvas"]')
            expect(frame.locator("#c")).to_have_css("cursor", "default", timeout=30000)
            form = page.get_by_test_id("stForm")
            self.expect_review_rendered(page, form)
            note = form.get_by_role("textbox", name="Ghi chú kiểm định")
            expect(note).to_have_value("original draft")
            note.fill("Reviewed the saved draft")
            form.get_by_text("Tôi đã kiểm tra ảnh và các box", exact=True).click()
            expect(form.get_by_role("checkbox", name="Tôi đã kiểm tra ảnh và các box")).to_be_checked()
            form.get_by_role("button", name="Xác nhận và chuyển ảnh tiếp theo", exact=True).click()
            self.expect_review_rendered(page, page.get_by_text(f"Ảnh đang kiểm định: {cases[1]}", exact=True))
            first_history = service.history(token)[cases[0]]
            assert [r["decision"] for r in first_history] == ["DRAFT", "CONFIRM"]
            assert first_history[-1]["note"] == "Reviewed the saved draft"
            page.reload()
            login()
            self.expect_review_rendered(page, page.get_by_text(f"Ảnh đang kiểm định: {cases[1]}", exact=True))
            expect(page.get_by_role("textbox", name="Ghi chú kiểm định")).to_have_value("original draft")

    @staticmethod
    def expect_review_rendered(page, locator):
        from playwright.sync_api import expect

        # A heading or widget can arrive while Streamlit is still rendering the
        # rest of the script. Wait for the requested UI and the rerun boundary.
        expect(locator).to_be_visible(timeout=30000)
        expect(page.get_by_test_id("stApp")).to_have_attribute(
            "data-test-script-state", "notRunning", timeout=30000,
        )

    @skipUnless(os.environ.get("GT_DFIRE_BROWSER"), "Run the Studio browser acceptance job to enable D-Fire browser tests")
    def test_browser_fast_gallery_requires_individual_decision_and_reopens_full_image(self):
        from playwright.sync_api import expect, sync_playwright

        self.add_rounding_cases("other")
        source = self.root / "datasets/dfire/train/images/other.png"
        assert cv2.imwrite(str(source), np.full((960, 1280, 3), 180, dtype=np.uint8))
        evidence = self.root / EVIDENCE
        manifest = evidence / "STRICT_CANDIDATE_MANIFEST.csv"
        with manifest.open(encoding="utf8", newline="") as stream:
            entries = list(csv.DictReader(stream))
        draft_case, uncertain_case = "train/images/fixture.png", "train/images/other.png"
        next(row for row in entries if row["path"] == uncertain_case)["raw_sha256"] = self.sha(source)
        with manifest.open("w", encoding="utf8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(entries[0]))
            writer.writeheader()
            writer.writerows(entries)
        (evidence / "RUN_MANIFEST.json").write_text(json.dumps({"artifact_sha256": {
            p.name: self.sha(p) for p in evidence.glob("*.csv")}}), encoding="utf8")
        service = DFireReview(self.repository)
        token = self.tokens["first"]
        boxes = [{"class_id": 1, "x": .5, "y": .55, "w": .2, "h": .2},
                 {"class_id": 0, "x": .7, "y": .4, "w": .2, "h": .2}]
        service.save(token, draft_case, 0, "DRAFT", boxes, "gallery draft", False)
        service.save(token, uncertain_case, 0, "UNCERTAIN", boxes, "keep uncertain note", True)
        before = service.history(token)

        with self.app_server() as url, sync_playwright() as pw, pw.chromium.launch(
            executable_path=os.environ["GT_DFIRE_BROWSER"]
        ) as browser:
            page = browser.new_page()
            page.goto(url)
            page.get_by_role("textbox", name="Reviewer ID").fill("first")
            page.get_by_label("Mật khẩu").fill("synthetic-password-123")
            page.get_by_role("button", name="Đăng nhập").click()
            page.get_by_text("Kiểm định bbox D-Fire", exact=True).first.click()
            page.get_by_text("Phân tích làm tròn và duyệt theo lô", exact=True).click()
            page.locator(".st-key-dfire_rounding_view").get_by_text("Kiểm định nhanh", exact=True).click()
            self.expect_review_rendered(page, page.get_by_text("Còn 2 ảnh cần quyết định nội dung.", exact=True))
            page.get_by_text("Thư viện ảnh", exact=True).click()
            self.expect_review_rendered(page, page.get_by_text("Trang 1/1 · 2 ảnh cần quyết định nội dung", exact=True))
            expect(page.get_by_role("button", name="Trang trước")).to_be_disabled()
            expect(page.get_by_role("button", name="Trang sau")).to_be_disabled()
            expect(page.get_by_text("1 Khói · 1 Lửa · 2 bbox", exact=True)).to_have_count(2)
            form = page.get_by_test_id("stForm").first
            expect(form.get_by_role("textbox", name="Ghi chú kiểm định")).to_have_value("gallery draft")
            for decision in ("Xác nhận", "Từ chối", "Chưa chắc chắn"):
                expect(form.get_by_role("radio", name=decision, exact=True)).not_to_be_checked()
            form.get_by_role("button", name="Lưu quyết định ảnh này").click()
            self.expect_review_rendered(page, page.get_by_text("Chọn quyết định và xác nhận đã kiểm tra riêng ảnh này."))
            assert service.history(token) == before
            form.get_by_text("Từ chối", exact=True).click()
            form.get_by_text("Tôi đã trực tiếp xem và kiểm tra ảnh này", exact=True).click()
            form.get_by_role("button", name="Lưu quyết định ảnh này").click()
            self.expect_review_rendered(page, page.get_by_text("Trang 1/1 · 1 ảnh cần quyết định nội dung", exact=True))
            latest = service.history(token)
            assert latest[draft_case][:-1] == before[draft_case]
            assert latest[draft_case][-1]["decision"] == "REJECT"
            assert latest[uncertain_case] == before[uncertain_case]
            assert not service.history(self.tokens["second"])
            page.get_by_role("button", name="Mở ảnh đầy đủ").click()
            self.expect_review_rendered(page, page.get_by_text(f"Ảnh đang kiểm định: {uncertain_case}", exact=True))
            expect(page.get_by_role("textbox", name="Ghi chú kiểm định")).to_have_value("keep uncertain note")
            frame = page.frame_locator('iframe[title*="human_bbox_canvas"]')
            expect(frame.locator("#c")).to_have_attribute("width", "1280", timeout=30000)
            assert service.history(token)[uncertain_case] == before[uncertain_case]

    def test_uncertain_reopening_appends_only_after_reviewer_action(self):
        service = DFireReview(self.repository)
        token = self.tokens["first"]
        case = "train/images/fixture.png"
        boxes = [{"class_id": 0, "x": .5, "y": .10000000035, "w": .2, "h": .2000000006}]
        service.save(token, case, 0, "DRAFT", boxes, "fixture draft", False)
        service.save(token, case, 1, "UNCERTAIN", boxes, "preserve uncertain note", True)
        before = service.history(token)[case]
        assert before[-1]["decision"] == "UNCERTAIN"
        assert not service.history(self.tokens["second"])
        service.save(token, case, 2, "CONFIRM", before[-1]["boxes"], "fixture second view", True)
        after = service.history(token)[case]
        assert after[:-1] == before
        assert after[-1]["decision"] == "CONFIRM" and after[-1]["boxes"] == boxes

    def test_private_history_source_locks_and_concurrent_edit(self):
        first, second = self.tokens["first"], self.tokens["second"]
        service = DFireReview(self.repository)
        key = "train/images/fixture.png"
        _, _, original, proposal = service.inspect(first,key)
        assert original != proposal and proposal[0]["class_id"] == 1
        with pytest.raises(PermissionError):
            service.inspect(self.tokens["owner"],key)
        service.save(first,key,0,"DRAFT",proposal,"fixture",False)
        bucket = service.cases[key]["bucket"]
        first_queue = review_queue(service.cases, service.history(first))
        assert first_queue[bucket]["DRAFT"] == [key]
        assert first_queue[bucket]["PENDING"] == []
        assert f"datasets/dfire/{key}" not in pending_queue_csv(first_queue).decode("utf-8-sig")
        service.save(first,key,1,"CONFIRM",proposal,"fixture",True)
        assert [r["decision"] for r in service.history(first)[key]] == ["DRAFT","CONFIRM"]
        assert review_queue(service.cases, service.history(first))[bucket]["DECIDED"] == [key]
        assert not service.history(second)
        assert review_queue(service.cases, service.history(second))[bucket]["PENDING"] == [key]
        with pytest.raises(ConflictError):
            service.save(first,key,1,"UNCERTAIN",proposal,"fixture",True)
        with pytest.raises(PermissionError):
            service.save(first,"test/images/fixture.png",0,"DRAFT",proposal,"fixture",False)
        assert self.sha(service.root/"train/labels/fixture.txt") == service.cases[key]["annotation_sha256"]
        (service.root/"train/labels/fixture.txt").write_bytes(b"")
        with pytest.raises(ValueError,match="manifest"):
            service.inspect(first,key)

    def open_conflict_drafts(self):
        from streamlit.testing.v1 import AppTest

        self.add_rounding_cases("other")
        service = DFireReview(self.repository)
        first, second = self.tokens["first"], self.tokens["second"]
        cases = ["train/images/fixture.png", "train/images/other.png"]
        draft = parse_boxes(b"1 .45 .5 .2 .3\n")
        for case in cases:
            service.save(first, case, 0, "DRAFT", draft, "original draft", False)
        service.save(second, cases[0], 0, "DRAFT", draft, "other reviewer draft", False)
        source = f"""
from pathlib import Path
from ground_truth_studio.config import Settings
from ground_truth_studio.dfire_page import dfire_bbox_page
from ground_truth_studio.review_repository import ReviewRepository
dfire_bbox_page(ReviewRepository(Settings(Path({str(self.root)!r}), Path({str(self.private)!r}))), {first!r})
"""
        app = AppTest.from_string(source, default_timeout=15).run()
        app.toggle(key="dfire_rounding_workspace").set_value(True).run()
        app.radio(key="dfire_rounding_view").set_value(CONFLICT).run()
        assert not app.exception
        return app, service, first, second, cases

    def test_commit_visible_when_next_image_cannot_open_and_refresh_does_not_submit(self):
        app, service, first, second, (current, following) = self.open_conflict_drafts()
        before, other_reviewer = service.history(first), service.history(second)
        inspect = DFireReview.inspect

        def unavailable_next(review, token, case, **options):
            if case == following:
                raise OSError("Synthetic next image failure")
            return inspect(review, token, case, **options)

        with patch.object(DFireReview, "inspect", unavailable_next):
            app.checkbox[0].check()
            next(button for button in app.button if button.label == "Xác nhận và chuyển ảnh tiếp theo").click().run()
        assert any("Đã lưu revision 2" in message.value for message in app.success)
        assert any("Synthetic next image failure" in message.value for message in app.error)
        after = service.history(first)
        assert after[current][:-1] == before[current]
        assert after[current][-1]["decision"] == "CONFIRM"
        assert after[following] == before[following]
        app.run()
        assert app.selectbox(key="dfire_case_ROUNDING_PROPOSAL_REVIEW_REQUIRED_ROUNDING_MANUAL").value == following
        assert service.history(first) == after
        assert service.history(second) == other_reviewer
        saved = after[current][-1]
        with pytest.raises(ConflictError):
            service.save(first, current, 1, "CONFIRM", saved["boxes"], saved["note"], True)
        assert service.history(first) == after

    def test_coordinate_choice_rerun_requires_attestation_for_current_form(self):
        app, service, first, second, (current, _) = self.open_conflict_drafts()
        before, other_reviewer = service.history(first), service.history(second)
        app.checkbox[0].check()
        next(radio for radio in app.radio if radio.label == "Tọa độ để kiểm định").set_value("Giữ bản nháp").run()
        assert not app.checkbox[0].value
        next(button for button in app.button if button.label == "Xác nhận và chuyển ảnh tiếp theo").click().run()
        assert any("Ghi lý do và xác nhận" in message.value for message in app.error)
        assert app.selectbox(key="dfire_case_ROUNDING_PROPOSAL_REVIEW_REQUIRED_ROUNDING_MANUAL").value == current
        assert service.history(first) == before
        assert service.history(second) == other_reviewer

    @skipUnless(os.environ.get("GT_DFIRE_BROWSER"), "Run the Studio browser acceptance job to enable D-Fire browser tests")
    def test_browser_reopen_draft_decide_and_preserve_test(self):
        from playwright.sync_api import expect, sync_playwright

        test_case = "test/images/fixture.png"
        test_label = self.root / "datasets/dfire/test/labels/fixture.txt"
        test_image = self.root / "datasets/dfire" / test_case
        test_source = self.sha(test_label), self.sha(test_image)
        with self.app_server() as url, sync_playwright() as pw, pw.chromium.launch(
            executable_path=os.environ["GT_DFIRE_BROWSER"]
        ) as browser:
            context = browser.new_context(color_scheme="dark")
            page = context.new_page()

            def open_queue():
                page.goto(url)
                page.get_by_role("textbox", name="Reviewer ID").fill("first")
                page.get_by_label("Mật khẩu").fill("synthetic-password-123")
                page.get_by_role("button", name="Đăng nhập").click()
                page.get_by_text("Kiểm định bbox D-Fire", exact=True).first.click()
                self.expect_review_rendered(page, page.get_by_role("heading", name="Kiểm định bbox D-Fire"))

            open_queue()
            self.expect_review_rendered(page, page.get_by_text("Mã lớp YOLO: 0 = Khói; 1 = Lửa.", exact=True))
            expect(page.get_by_text("Nhãn gốc · 0 Khói, 1 Lửa, tổng 1 bbox · 1 vi phạm hình học",
                                    exact=False)).to_be_visible()
            frame = page.frame_locator('iframe[title*="human_bbox_canvas"]')
            expect(frame.locator("#zoom")).to_be_visible(timeout=20000)
            frame.locator("#zoom").focus()
            frame.locator("#zoom").press("ArrowRight")
            expect(frame.locator("#zoom-value")).to_have_text("110%")
            canvas = frame.locator("#c")
            def add_box():
                canvas.hover(position={"x": 30, "y": 30})
                area = canvas.bounding_box()
                assert area is not None
                page.mouse.down()
                page.mouse.move(area["x"] + 90, area["y"] + 100, steps=5)
                page.mouse.up()

            add_box()
            self.expect_review_rendered(page, page.get_by_text("BBox đang xem · 1 Khói, 1 Lửa, tổng 2 bbox", exact=False))
            frame.locator("#cls").select_option("1")
            self.expect_review_rendered(page, page.get_by_text("BBox đang xem · 0 Khói, 2 Lửa, tổng 2 bbox", exact=False))
            frame.locator("#remove").click()
            self.expect_review_rendered(page, page.get_by_text("BBox đang xem · 0 Khói, 1 Lửa, tổng 1 bbox", exact=False))
            expect(page.get_by_text("Nhãn gốc · 0 Khói, 1 Lửa, tổng 1 bbox · 1 vi phạm hình học",
                                    exact=False)).to_be_visible()
            add_box()
            self.expect_review_rendered(page, page.get_by_text("BBox đang xem · 0 Khói, 2 Lửa, tổng 2 bbox", exact=False))
            page.get_by_role("textbox", name="Ghi chú kiểm định").fill("fixture draft")
            page.get_by_role("button", name="Lưu nháp", exact=True).click()
            self.expect_review_rendered(page, page.get_by_text("Bản nháp 1", exact=False))
            history = DFireReview(self.repository).history(self.tokens["first"])
            assert len(history["train/images/fixture.png"][-1]["boxes"]) == 2
            page.close()
            page = context.new_page()
            open_queue()
            self.expect_review_rendered(page, page.get_by_text("Không còn ảnh ở trạng thái «Chưa kiểm định»", exact=False))
            page.get_by_text("Bản nháp của tôi", exact=True).click()
            page.get_by_role("button", name="Tiếp tục bản nháp").click()
            self.expect_review_rendered(page, page.get_by_text("Ảnh đang kiểm định: train/images/fixture.png", exact=True))
            expect(page.get_by_role("textbox", name="Ghi chú kiểm định")).to_have_value("fixture draft")
            expect(page.get_by_text("BBox đang xem · 0 Khói, 2 Lửa, tổng 2 bbox", exact=False)).to_be_visible()
            page.get_by_text("Tôi đã kiểm tra ảnh và các box", exact=True).click()
            page.get_by_role("button", name="Xác nhận", exact=True).click()
            self.expect_review_rendered(page, page.get_by_text("Đã quyết định 1/1", exact=False))
            page.close()
            page = context.new_page()
            open_queue()
            bucket = page.locator(".st-key-dfire_bucket").get_by_role("combobox")
            bucket.press("ArrowDown")
            page.get_by_role("option", name="Test · chờ chính sách", exact=True).click()
            self.expect_review_rendered(page, page.get_by_text("Ảnh Test chỉ để xem.", exact=False))
            expect(page.get_by_role("button", name="Lưu nháp")).to_have_count(0)
            page.wait_for_function("""() => Array.from(document.querySelectorAll('iframe[title*="human_bbox_canvas"]'))
                .some(frame => frame.contentDocument?.getElementById('clear')?.hidden === true)""", timeout=20000)
        final = DFireReview(self.repository).history(self.tokens["first"])
        assert [(r["revision"], r["decision"]) for r in final["train/images/fixture.png"]] == [
            (1, "DRAFT"), (2, "CONFIRM"),
        ]
        assert test_case not in final
        assert (self.sha(test_label), self.sha(test_image)) == test_source

    @skipUnless(os.environ.get("GT_DFIRE_BROWSER"), "Run the Studio browser acceptance job to enable D-Fire browser tests")
    def test_browser_save_next_skips_previous_draft_and_survives_restart(self):
        from playwright.sync_api import expect, sync_playwright

        evidence = self.root / EVIDENCE
        for filename in ("GEOMETRY_PROPOSALS.csv", "STRICT_CANDIDATE_MANIFEST.csv"):
            path = evidence / filename
            with path.open(encoding="utf-8", newline="") as stream:
                rows = list(csv.DictReader(stream))
            train = next(row for row in rows if row["split"] == "train")
            for name in ("next", "other"):
                rows.append({**train, "path": f"train/images/{name}.png"})
            with path.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(train))
                writer.writeheader()
                writer.writerows(rows)
        (evidence / "RUN_MANIFEST.json").write_text(json.dumps({"artifact_sha256": {
            p.name: self.sha(p) for p in evidence.glob("*.csv")}}), encoding="utf-8")
        dataset = self.root / "datasets/dfire/train"
        for directory, suffix in (("images", ".png"), ("labels", ".txt")):
            source = dataset / directory / f"fixture{suffix}"
            for name in ("next", "other"):
                (source.parent / f"{name}{suffix}").write_bytes(source.read_bytes())
        service = DFireReview(self.repository)
        first = self.tokens["first"]
        _, _, _, proposal = service.inspect(first, "train/images/next.png")
        service.save(first, "train/images/next.png", 0, "DRAFT", proposal, "old draft", False)

        def open_page(page, url, account):
            page.goto(url)
            page.get_by_role("textbox", name="Reviewer ID").fill(account)
            page.get_by_label("Mật khẩu").fill("synthetic-password-123")
            page.get_by_role("button", name="Đăng nhập").click()
            page.get_by_text("Kiểm định bbox D-Fire", exact=True).first.click()
            self.expect_review_rendered(page, page.get_by_role("heading", name="Kiểm định bbox D-Fire"))

        def save_next(page, expected_case):
            self.expect_review_rendered(page, page.get_by_text(f"Ảnh đang kiểm định: {expected_case}", exact=True))
            page.get_by_role("button", name="Lưu nháp và chuyển ảnh tiếp theo", exact=True).click()

        with sync_playwright() as pw, pw.chromium.launch(executable_path=os.environ["GT_DFIRE_BROWSER"]) as browser:
            with self.app_server() as url:
                page = browser.new_page()
                open_page(page, url, "first")
                save_next(page, "train/images/fixture.png")
                save_next(page, "train/images/other.png")
                self.expect_review_rendered(page, page.get_by_text("Không còn ảnh ở trạng thái «Chưa kiểm định»", exact=False))
                page.get_by_role("button", name="Chuyển sang nhóm tiếp theo").click()
                self.expect_review_rendered(page, page.get_by_text("Ảnh đang kiểm định: val/images/fixture.png", exact=True))
                page.close()
            with self.app_server() as url:
                page = browser.new_page()
                open_page(page, url, "first")
                self.expect_review_rendered(page, page.get_by_text("Không còn ảnh ở trạng thái «Chưa kiểm định»", exact=False))
                expect(page.get_by_text("Bản nháp 3", exact=False)).to_be_visible()
                page.get_by_text("Bản nháp của tôi", exact=True).click()
                page.get_by_role("button", name="Tiếp tục bản nháp").click()
                self.expect_review_rendered(page, page.get_by_role("textbox", name="Ghi chú kiểm định"))
                page.close()
                other = browser.new_page()
                open_page(other, url, "second")
                self.expect_review_rendered(other, other.get_by_text("Ảnh đang kiểm định: train/images/fixture.png", exact=True))
                expect(other.get_by_text("Bản nháp 0", exact=False)).to_be_visible()
        history = service.history(first)
        revisions_by_case = {
            case: [(r["revision"], r["decision"]) for r in revisions]
            for case, revisions in history.items()
        }
        assert revisions_by_case == {
            f"train/images/{name}.png": [(1, "DRAFT")] for name in ("fixture", "next", "other")
        }
        assert history["train/images/next.png"][-1]["note"] == "old draft"
        assert not service.history(self.tokens["second"])
