"""Negative coverage and lighting metadata stay tied to independent source revisions."""
import csv
import hashlib
import json

import pytest

from ground_truth_studio.m0_catalog import SPLIT_LEDGER
from ground_truth_studio.negative_exposure import QUEUE_DIR, candidate_queue, own_seconds
from ground_truth_studio.review_repository import ReviewRepository
from ground_truth_studio.single_reviewer import export_single_reviewer
from gt_studio_fixtures import StudioCase


class TestNegativeExposureReview(StudioCase):
    def test_negative_draft_resumes_and_exports_lighting_on_same_source(self):
        token = self.tokens["first"]
        draft = self.repository.start_review(token, "NEG_01")
        payload = dict(draft["payload"], decision="VERIFIED_NEGATIVE", lighting_label="NIGHT",
                       scene_context="VEHICLE_LIGHT", evidence_ref="synthetic-fixture", attest_full_view=True,
                       attest_independent=True)
        saved = self.annotations.save(token, draft["id"], draft["revision"], payload)
        resumed = ReviewRepository(self.settings).start_review(token, "NEG_01")
        assert resumed["id"] == draft["id"]
        assert resumed["payload"]["lighting_label"] == "NIGHT"
        assert resumed["payload"]["scene_context"] == "VEHICLE_LIGHT"
        assert resumed["source"]["source_sha256"] == saved["source"]["source_sha256"]
        with pytest.raises(ValueError, match="supported lighting"):
            self.annotations.save(token, resumed["id"], resumed["revision"], dict(payload, lighting_label="AUTO"))
        peer = self.repository.start_review(self.tokens["second"], "NEG_01")
        assert not peer["payload"].get("lighting_label")
        assert not peer["payload"].get("decision")
        submitted = self.annotations.save(token, resumed["id"], resumed["revision"], payload, submit=True)
        receipt_dir = export_single_reviewer(self.repository, token)
        record, = json.loads((receipt_dir / "single_negative_reviews.json").read_bytes())
        assert record["source_sha256"] == submitted["source"]["source_sha256"]
        assert record["lighting_label"] == "NIGHT"
        assert record["scene_context"] == "VEHICLE_LIGHT"
        assert record["attest_independent"] is True
        assert record["far_eligible"] is False


def test_own_coverage_deduplicates_and_respects_newer_decisions():
    candidates = {"NEG": {"source_sha256": "a", "seconds": 30}}
    payload = {"decision": "VERIFIED_NEGATIVE", "evidence_ref": "fixture", "attest_full_view": True}
    review = {"video_id": "NEG", "source": {"source_sha256": "a", "duration": 40}, "payload": payload}
    draft = dict(review, status="DRAFT")
    submitted = dict(review, status="SUBMITTED")
    stale = dict(submitted, source={"source_sha256": "old", "duration": 90})
    assert own_seconds(candidates, [stale, draft]) == (30, 0)
    assert own_seconds(candidates, [submitted, submitted]) == (30, 30)
    uncertain = dict(submitted, payload=dict(payload, decision="UNCERTAIN"))
    assert own_seconds(candidates, [submitted, uncertain]) == (30, 0)


def test_candidate_queue_requires_matching_path_hash_and_proposal(tmp_path, monkeypatch):
    directory = tmp_path / QUEUE_DIR
    directory.mkdir(parents=True)
    base = {"video_id": "OK", "source_path": "datasets/example.mp4", "source_sha256": "pinned",
            "proposal_status": "AMENDMENT_REVIEW_ONLY", "recorded_candidate_seconds": "10"}
    rows = [
        base,
        dict(base, video_id="STALE_HASH"),
        dict(base, video_id="WRONG_PATH"),
        dict(base, video_id="TEST", proposal_status="TEST_SOURCE_HOLD"),
        dict(base, video_id="TEST_BY_ID", source_sha256="other"),
        dict(base, video_id="TEST_ALIAS", source_sha256="test-media"),
    ]
    with (directory / "NEGATIVE_EXPOSURE_REVIEW_QUEUE.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(base))
        writer.writeheader()
        writer.writerows(rows)
    assert candidate_queue(tmp_path, []) == {}
    ledger = tmp_path / SPLIT_LEDGER
    ledger.parent.mkdir(parents=True)
    with ledger.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["case_id", "video_id", "split", "source_sha256"])
        writer.writerows((f"ERR_{index:03}", "TEST_BY_ID", "test" if index < 19 else "train", "test-media")
                         for index in range(60))
    monkeypatch.setattr("ground_truth_studio.m0_catalog.SPLIT_LEDGER_LF_SHA256",
                        hashlib.sha256(ledger.read_bytes().replace(b"\r\n", b"\n")).hexdigest())
    catalog = [{"video_id": row["video_id"],
                "relative_path": "wrong.mp4" if row["video_id"] == "WRONG_PATH" else row["source_path"],
                "expected_sha256": "stale" if row["video_id"] == "STALE_HASH" else row["source_sha256"]}
               for row in rows]
    assert list(candidate_queue(tmp_path, catalog)) == ["OK"]
