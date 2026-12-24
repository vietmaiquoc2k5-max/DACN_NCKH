"""M0 checks use isolated archives, roles, media and a separate review database."""
import hashlib
from pathlib import Path
from types import SimpleNamespace

import pytest
from streamlit.testing.v1 import AppTest

from ground_truth_studio import m0_catalog, m0_page, m0_reviews


@pytest.fixture
def setup_reviews(tmp_path, monkeypatch):
    private = tmp_path / "private"
    private.mkdir()
    media = tmp_path / "source.mp4"
    frame = tmp_path / "frame.jpg"
    media.write_bytes(b"synthetic source")
    frame.write_bytes(b"synthetic frame")
    case = dict.fromkeys(m0_reviews.EVIDENCE_FIELDS, "")
    case.update(
        case_id="ERR_034", video_id="VN_NEG_04", split_at_archive="test", frame_index="128802",
        pts_seconds="4293.4", source_video_path=media.name, evidence_frame_path=frame.name,
        source_video_sha256=m0_catalog.sha256(media), evidence_frame_sha256=m0_catalog.sha256(frame),
        pts_hold=False,
    )

    def actor(token, roles):
        role = {"one": "annotator_01", "two": "annotator_02"}.get(token)
        if role not in roles:
            raise PermissionError("unauthorized")
        return {"id": token, "role": role}

    repository = SimpleNamespace(settings=SimpleNamespace(repo=tmp_path, private=private), actor=actor)
    monkeypatch.setattr(m0_reviews, "load_catalog", lambda _: {"ERR_034": case})
    return m0_reviews.M0Reviews(repository, "one"), m0_reviews.M0Reviews(repository, "two"), case


def test_explicit_submit_optimistic_revision_and_isolated_export(setup_reviews):
    reviewer, peer, case = setup_reviews
    case["prediction"] = "FIXTURE_DETECTOR_PREDICTION"
    attrs = ("FP", "VEHICLE_LIGHT", "my observation", "test evidence", True)
    assert reviewer.own() == {}
    assert not reviewer.path.exists()
    draft = reviewer.save("ERR_034", 0, *attrs)
    assert reviewer.own()["ERR_034"] == draft
    assert draft["status"] == "DRAFT"
    assert peer.own() == {}
    assert "my observation" not in peer.export()
    with pytest.raises(ValueError, match="Review changed"):
        reviewer.save("ERR_034", 0, *attrs)
    assert reviewer.save("ERR_034", 1, *attrs, submit=True)["status"] == "SUBMITTED"
    with pytest.raises(ValueError, match="locked"):
        reviewer.save("ERR_034", 2, *attrs)
    peer_draft = peer.save("ERR_034", 0, *attrs)
    assert peer_draft["revision"] == 1
    assert "prediction" not in peer_draft
    assert "prediction" not in peer.own()["ERR_034"]
    assert "FIXTURE_DETECTOR_PREDICTION" not in peer.export()
    assert reviewer.own()["ERR_034"]["prediction"] == "FIXTURE_DETECTOR_PREDICTION"
    assert reviewer.own()["ERR_034"]["revision"] == 2
    with pytest.raises(PermissionError):
        m0_reviews.M0Reviews(reviewer.repository, "admin").export()


def test_hold_metadata_and_fn_fail_closed(setup_reviews):
    reviewer, _, case = setup_reviews
    case["pts_hold"] = True
    draft = reviewer.save("ERR_034", 0, "", "UNKNOWN", "", "", False)
    assert draft["pts_hold"] is True
    with pytest.raises(ValueError, match="PTS HOLD"):
        reviewer.save("ERR_034", 1, "FP", "UNKNOWN", "", "reference", True, submit=True)
    case["pts_hold"] = False
    with pytest.raises(ValueError, match="independent context"):
        reviewer.save("ERR_034", 1, "FP", "UNKNOWN", "", "", False, submit=True)
    with pytest.raises(ValueError, match="aligned GT"):
        reviewer.save("ERR_034", 1, "FN", "UNKNOWN", "", "reference", True, submit=True)
    assert reviewer.own()["ERR_034"] == draft


@pytest.mark.parametrize("key", ["source_video_path", "evidence_frame_path"])
def test_changed_evidence_prevents_persistence(setup_reviews, key):
    reviewer, _, case = setup_reviews
    (reviewer.repository.settings.repo / case[key]).write_bytes(b"changed")
    with pytest.raises(ValueError, match="checksum mismatch"):
        reviewer.save("ERR_034", 0, "TP", "UNKNOWN", "", "reference", True)
    assert not reviewer.path.exists()


def test_path_traversal_is_refused(setup_reviews):
    reviewer, _, case = setup_reviews
    case["source_video_path"] = "../source.mp4"
    with pytest.raises(ValueError, match="Unsafe relative path"):
        reviewer.save("ERR_034", 0, "AMBIGUOUS", "UNKNOWN", "", "", False)


def test_manifest_checksum_fails_closed(tmp_path, monkeypatch):
    data = b"case_id\nERR_034\n"
    manifest = tmp_path / Path(m0_catalog.MANIFEST)
    manifest.parent.mkdir(parents=True)
    manifest.write_bytes(data)
    monkeypatch.setattr(m0_catalog, "MANIFEST_SHA256", hashlib.sha256(data + b"old").hexdigest())
    with pytest.raises(ValueError, match="manifest checksum mismatch"):
        m0_catalog.load_catalog(tmp_path)


def test_studio_m0_page_saves_draft_and_keeps_hold_locked(setup_reviews, monkeypatch):
    reviewer, _, case = setup_reviews
    case["pts_hold"] = True
    case["prediction"] = "SMOKE (peak_conf: 0.7866, count: 1)"
    monkeypatch.setattr(m0_page, "load_catalog", lambda _: {case["case_id"]: case})
    # The page receives synthetic media only. The review and receipt are persisted in SQLite.
    monkeypatch.setattr(m0_page.st, "image", lambda *args, **kwargs: None)
    app = AppTest.from_string(
        "import streamlit as st\n"
        "from types import SimpleNamespace\n"
        "from ground_truth_studio.m0_page import m0_review_page\n"
        "m0_review_page(st.session_state.repo, 'one', "
        "lambda: SimpleNamespace(grant=lambda *_: 'http://127.0.0.1:1/fixture.mp4'))\n"
    )
    app.session_state.repo = reviewer.repository
    app.run()
    assert not app.exception
    assert not reviewer.path.exists()
    next(b for b in app.button if b.label == "Verify and open original evidence").click().run()
    assert not app.exception
    assert next(b for b in app.button if b.label == "Submit Review").disabled
    app.text_area[0].set_value("fixture observation")
    next(b for b in app.button if b.label == "Save Draft").click().run()
    assert not app.exception
    app.run()
    assert app.text_area[0].value == "fixture observation"
    assert reviewer.own()["ERR_034"]["status"] == "DRAFT"


def test_pinned_m0_ledger_uses_application_root_only_when_media_copy_is_absent(tmp_path, monkeypatch):
    from hashlib import sha256
    import pytest
    from ground_truth_studio import m0_catalog

    app_root = tmp_path / "app"
    media_root = tmp_path / "media"
    app_root.mkdir()
    media_root.mkdir()
    trusted = b"case_id,split\nfixture,val\n"
    (app_root / "ledger.csv").write_bytes(trusted)
    monkeypatch.setattr(m0_catalog, "ROOT", app_root)
    pin = sha256(trusted).hexdigest()

    assert m0_catalog._verified_ledger_bytes(media_root, "ledger.csv", pin) == trusted
    (media_root / "ledger.csv").write_bytes(b"tampered")
    with pytest.raises(ValueError, match="Ledger checksum mismatch"):
        m0_catalog._verified_ledger_bytes(media_root, "ledger.csv", pin)

def test_linked_error_queue_preserves_order_and_excludes_test_and_hold(setup_reviews, monkeypatch):
    reviewer, _, fixture = setup_reviews
    cases = {
        "ERR_011": {**fixture, "case_id": "ERR_011", "split_at_archive": "train"},
        "ERR_013": {**fixture, "case_id": "ERR_013", "split_at_archive": "val"},
        "ERR_034": fixture,
        "ERR_038": {**fixture, "case_id": "ERR_038", "split_at_archive": "train", "pts_hold": True},
    }
    monkeypatch.setattr(m0_page, "load_catalog", lambda _: cases)
    monkeypatch.setattr(m0_page, "effective_cases", lambda repository, rows: rows)
    app = AppTest.from_string(
        "import streamlit as st\n"
        "from ground_truth_studio.m0_page import m0_review_page\n"
        "m0_review_page(st.session_state.repo, 'one', lambda: None)\n",
        default_timeout=20,
    )
    app.session_state.repo = reviewer.repository
    app.query_params["view"] = "error-catalog"
    app.query_params["queue"] = "ERR_034,ERR_013,ERR_038,ERR_011,ERR_013,UNKNOWN"
    app.run()

    assert not app.exception
    selector = app.selectbox(key="m0_selected")
    assert selector.options == ["ERR_013", "ERR_011"]
    assert selector.value == "ERR_013"
    assert reviewer.own() == {}
