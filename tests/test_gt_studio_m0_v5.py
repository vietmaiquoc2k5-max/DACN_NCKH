"""Focused V5 tests for two-tab review safeguards and pinned metadata."""
import csv
import hashlib
import os
from types import SimpleNamespace

import pytest
from streamlit.testing.v1 import AppTest

from ground_truth_studio import m0_catalog, m0_page, m0_reviews


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    private = tmp_path / "private"
    private.mkdir()
    source = tmp_path / "source"
    still = tmp_path / "image"
    source.write_bytes(b"synthetic video")
    still.write_bytes(b"synthetic still")

    def candidate(number, hold):
        return dict.fromkeys(m0_reviews.EVIDENCE_FIELDS, "") | {
            "case_id": f"ERR_{number:03}", "video_id": "V1", "split_at_archive": "val",
            "frame_index": "0", "pts_seconds": "0", "prediction": "SMOKE",
            "source_video_path": source.name, "source_video_sha256": m0_catalog.sha256(source),
            "evidence_frame_path": still.name, "evidence_frame_sha256": m0_catalog.sha256(still),
            "pts_hold": hold,
        }

    cases = {row["case_id"]: row for row in (candidate(1, False), candidate(2, True), candidate(3, False))}
    monkeypatch.setattr(m0_page, "load_catalog", lambda _: cases)
    monkeypatch.setattr(m0_reviews, "load_catalog", lambda _: cases)
    monkeypatch.setattr(m0_page.st, "image", lambda *args, **kwargs: None)

    def actor(token, roles):
        assert token == "fixture"
        return {"id": "tester", "role": "annotator_01"}

    repository = SimpleNamespace(actor=actor, settings=SimpleNamespace(repo=tmp_path, private=private))
    app = AppTest.from_string(
        "import streamlit as st\n"
        "from types import SimpleNamespace\n"
        "from ground_truth_studio.m0_page import m0_review_page\n"
        "m0_review_page(st.session_state.repo, 'fixture', "
        "lambda: SimpleNamespace(grant=lambda *_: 'http://127.0.0.1:1/fixture.mp4'))\n"
    )
    app.session_state.repo = repository
    return app, m0_reviews.M0Reviews(repository, "fixture")


def button(app, label):
    return next(b for b in app.button if b.label == label)


def test_stale_tab_requires_explicit_reload_and_preserves_new_head(workspace):
    app, reviews = workspace
    app.run()
    button(app, "Verify and open original evidence").click().run()
    reviews.save("ERR_001", 0, "", "UNKNOWN", "saved in another tab", "", False)
    app.text_area[0].set_value("old editor text")
    button(app, "Save Draft").click().run()
    assert not app.exception
    assert "revision 1 is now saved" in app.warning[0].value
    assert reviews.own()["ERR_001"]["revision"] == 1
    assert reviews.own()["ERR_001"]["notes"] == "saved in another tab"
    button(app, "Reload saved revision").click().run()
    assert app.text_area[0].value == "saved in another tab"
    app.text_area[0].set_value("reviewed and updated")
    button(app, "Save Draft").click().run()
    assert reviews.own()["ERR_001"]["revision"] == 2
    assert "revision 2" in app.success[0].value
    assert app.text_area[0].value == "reviewed and updated"


def test_next_eligible_skips_submitted_and_hold_and_refreshes_counts(workspace):
    app, reviews = workspace
    reviews.save("ERR_001", 0, "FP", "UNKNOWN", "", "fixture", True, submit=True)
    app.run()
    button(app, "Next eligible candidate").click().run()
    assert not app.exception
    assert app.selectbox(key="m0_selected").value == "ERR_003"
    assert button(app, "Next eligible candidate").disabled
    assert any("1 submitted by this account · 1 PTS HOLD · 1 available" in x.value for x in app.caption)


def test_warmed_metadata_cache_checks_pins_and_does_not_share_mutable_rows(tmp_path, monkeypatch):
    cases, split, holds = [], [], []
    for i in range(60):
        base = {"case_id": f"ERR_{i:03}", "video_id": "V1", "frame_index": str(i), "pts_seconds": str(i)}
        cases.append(dict(base, checkpoint_sha256=m0_catalog.CHECKPOINT_SHA256,
                          split_at_archive="val", source_video_sha256="fixture"))
        split.append(dict(base, source_sha256="fixture", split="val",
                          pts_status="PTS_HOLD" if i < 38 else "NO_HOLD_IN_V5_LEDGER"))
        if i < 38:
            holds.append({"case_id": base["case_id"]})
    for name, rows, constant in [
        (m0_catalog.MANIFEST, cases, "MANIFEST_SHA256"),
        (m0_catalog.SPLIT_LEDGER, split, "SPLIT_LEDGER_LF_SHA256"),
        (m0_catalog.HOLD_LEDGER, holds, "HOLD_LEDGER_LF_SHA256"),
    ]:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, rows[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        monkeypatch.setattr(m0_catalog, constant, hashlib.sha256(path.read_bytes()).hexdigest())
    first = m0_catalog.load_catalog(tmp_path)
    first["ERR_000"]["pts_hold"] = False
    assert m0_catalog.load_catalog(tmp_path)["ERR_000"]["pts_hold"] is True
    with monkeypatch.context() as policy:
        policy.setattr(m0_catalog, "CHECKPOINT_SHA256", "different-pin")
        with pytest.raises(ValueError, match="Inconsistent M0 archive metadata"):
            m0_catalog.load_catalog(tmp_path)
    ledger = tmp_path / m0_catalog.HOLD_LEDGER
    stat = ledger.stat()
    ledger.write_bytes(ledger.read_bytes().replace(b"ERR_000", b"ERR_999"))
    os.utime(ledger, ns=(stat.st_atime_ns, stat.st_mtime_ns))
    with pytest.raises(ValueError, match="Ledger checksum mismatch"):
        m0_catalog.load_catalog(tmp_path)
