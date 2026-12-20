import hashlib
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.week6 import preflight_scientific_scope as preflight
from scripts.week6.reviewer_receipt_batch import run_batch
from src.scientific_gate_scope import EVENTS, SCOPE_SCHEMA


def test_preflight_distinguishes_missing_wrong_and_matching_artifacts(tmp_path):
    correct = tmp_path / "manifest"
    correct.write_bytes(b"manifest")
    pin = hashlib.sha256(correct.read_bytes()).hexdigest()
    inputs = {"dataset_manifest": correct, "experiment_config": correct}
    artifacts = {name: pin for name in preflight.ARTIFACTS}
    artifacts["experiment_config"] = "0" * 64
    events = {}
    for event in EVENTS:
        video, _, label = event.removeprefix("VAL_").rpartition("_")
        events[event] = {"video_id": video, "label": label, "intervals_pts": [[0, 1]]}
    scope = {"schema": SCOPE_SCHEMA, "split": "validation", "trust_root_sha256": pin,
             "positive_events": events, "negative_cohort": {}, "media": {}, "artifacts": artifacts}
    findings = {row["field"]: row for row in preflight.inspect(scope, inputs, {}, {}, pin)}
    assert findings["dataset_manifest"]["status"] == "VALID"
    assert findings["experiment_config"]["actual_sha256"] == pin
    assert findings["experiment_config"]["status"] == "BLOCKED"
    assert findings["checkpoint:m0"]["actual_sha256"] is None
    assert findings["candidate_exposure"]["candidate_seconds"] == "0"
    assert findings["trust_root"]["status"] == "BLOCKED"
    assert findings["VAL_POS_08_FIRE"]["status"] == "BLOCKED"


@pytest.fixture
def batch(tmp_path):
    row = {"statement": "statement.json", "statement_sha256": "a" * 64, "timeline": "timeline.json",
           "event_id": "VAL_POS_08_SMOKE", "review_event_id": "internal", "out": str(tmp_path / "one.json"),
           "video_id": "POS_08", "review_id": "locked-id", "revision": 2,
           "source_sha256": "b" * 64, "intervals_pts": [[10, 20]]}
    payload = {key: row[key] for key in ("event_id", "video_id", "review_id", "revision",
                                        "source_sha256", "intervals_pts")}
    calls = []

    def check(ok, message):
        if not ok:
            raise ValueError(message)

    def sign(args, actor):
        calls.append(actor)
        with Path(args.out).open("x") as stream:
            stream.write("verified fixture")

    def verify(args, receipt, actor):
        check(receipt == "verified fixture", "invalid receipt")

    portable = SimpleNamespace(check=check, expected_payload=lambda args, actor: ("reviewer_b", payload),
                               read=lambda path: path.read_text(), verify_receipt=verify)
    return row, calls, portable, sign


def test_batch_validates_entire_plan_before_signing_and_rejects_duplicates(batch):
    row, calls, portable, sign = batch
    document = {"actor": "reviewer02", "entries": [row, dict(row, revision=3)]}
    with pytest.raises(ValueError, match="does not match"):
        run_batch(document, {}, "reviewer02", portable, sign)
    document["entries"] = [row, row]
    with pytest.raises(ValueError, match="Duplicate"):
        run_batch(document, {}, "reviewer02", portable, sign)
    with pytest.raises(ValueError, match="actor"):
        run_batch(document, {}, "reviewer01", portable, sign)
    assert calls == []


def test_batch_resume_preserves_verified_output_and_stops_on_invalid_receipt(batch):
    row, calls, portable, sign = batch
    doc = {"actor": "reviewer02", "entries": [row]}
    run_batch(doc, {}, "reviewer02", portable, sign)
    run_batch(doc, {}, "reviewer02", portable, sign)
    assert calls == ["reviewer02"]
    Path(row["out"]).write_text("not a receipt")
    with pytest.raises(ValueError, match="invalid receipt"):
        run_batch(doc, {}, "reviewer02", portable, sign)
    assert Path(row["out"]).read_text() == "not a receipt"
