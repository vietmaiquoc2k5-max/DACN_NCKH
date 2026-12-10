"""Verification suite for the rebuilt M0 error catalog (10 mandatory test cases).

Validates runs/week6_m0_error_catalog_20261206_ebf22804/ without modifying any
raw input, legacy catalog, GT, checkpoint, or reviewer_status.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.private_catalog

ROOT = Path(__file__).resolve().parent.parent
RUN_DIR = ROOT / "runs/week6_m0_error_catalog_20261206_ebf22804"
M0_SHA = "f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6"
STRAT_C_SHA = "356a288f045dcc3dfe4f9984e86dffc8b854627327370198edc015672265e5df"
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


@pytest.fixture(scope="module")
def summary() -> dict:
    return json.loads((RUN_DIR / "provenance_summary.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def catalog_rows() -> list[dict]:
    with (RUN_DIR / "error_cases_catalog_m0.csv").open("r", encoding="utf-8", newline="") as fp:
        return list(csv.DictReader(fp))


@pytest.fixture(scope="module")
def mapping_rows() -> list[dict]:
    with (RUN_DIR / "candidate_mapping.csv").open("r", encoding="utf-8", newline="") as fp:
        return list(csv.DictReader(fp))


@pytest.fixture(scope="module")
def review_rows() -> list[dict]:
    with (RUN_DIR / "human_review_manifest.csv").open("r", encoding="utf-8", newline="") as fp:
        return list(csv.DictReader(fp))


def test_01_m0_checkpoint_sha_exact_64_hex(summary):
    m0_path = ROOT / "runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt"
    actual = _sha256(m0_path)
    assert HEX64.fullmatch(actual)
    assert actual == M0_SHA
    assert summary["checkpoint_verified"]["sha256"] == M0_SHA


def test_02_no_candidate_carries_strategy_c_sha(catalog_rows, review_rows):
    assert len(catalog_rows) == 60
    assert len(review_rows) == 60
    for r in catalog_rows:
        sha = r["model_sha256"].strip().lower()
        assert sha == M0_SHA
        assert sha != STRAT_C_SHA
    for r in review_rows:
        sha = r["checkpoint_sha256"].strip().lower()
        assert sha == M0_SHA
        assert sha != STRAT_C_SHA


def test_03_raw_events_sha_unchanged(summary):
    raw_p = ROOT / "runs/benchmarks/week4_full_inference/run_20261111_233035_neg_full/temporal_confirmed_events.json"
    cur = _sha256(raw_p)
    assert cur == summary["input_sha256_before"]["raw_events"]
    assert cur == summary["input_sha256_after"]["raw_events"]


def test_04_source_video_shas_unchanged(summary):
    neg_manifest = json.loads((ROOT / "data/negative_videos_manifest.json").read_text(encoding="utf-8"))
    by_vid = {v["video_id"]: v["sha256"].lower() for v in neg_manifest["videos"]}
    vids = summary["source_videos_verified"]
    assert len(vids) == 17
    for vid, info in vids.items():
        assert info["sha256"] == by_vid[vid]
        assert (ROOT / info["relative_path"]).exists()


def test_05_old_new_candidate_mapping_complete(mapping_rows):
    assert len(mapping_rows) == 60
    assert all(r["key_fields_match_legacy"] == "True" for r in mapping_rows)
    assert all(r["new_checkpoint_sha256"] == M0_SHA for r in mapping_rows)
    assert all(r["legacy_checkpoint_sha256"] == STRAT_C_SHA for r in mapping_rows)
    assert all(r["new_ground_truth_field"] == "" for r in mapping_rows)


def test_06_timestamps_and_frame_indices_valid_against_actual_fps(mapping_rows, summary):
    vids = summary["source_videos_verified"]
    for r in mapping_rows:
        vid = r["video_id_new"]
        vi = vids[vid]
        m = re.match(r"([0-9.]+)s", r["timestamp_new"])
        assert m is not None
        start_sec = float(m.group(1))
        fidx = int(r["frame_index_new"])
        assert 0.0 <= start_sec < vi["duration_seconds"]
        assert 0 <= fidx < vi["opencv_frames"]
        assert abs(float(r["manifest_fps"]) - float(r["opencv_actual_fps"])) <= 0.05


def test_07_no_unexpected_duplicate_candidates(catalog_rows):
    ids = [r["error_id"] for r in catalog_rows]
    keys = [(r["video_id"], r["timestamp"], r["frame_index"], r["prediction"]) for r in catalog_rows]
    assert len(ids) == len(set(ids)) == 60
    assert len(keys) == len(set(keys)) == 60


def test_08_all_reviewer_statuses_remain_pending(catalog_rows, review_rows):
    assert all(r["reviewer_status"] == "PENDING_REVIEW" for r in catalog_rows)
    assert all(r["ground_truth"] == "" for r in catalog_rows)
    assert all(r["reviewer_status"] == "PENDING_REVIEW" for r in review_rows)
    assert all(r["ground_truth"] == "" for r in review_rows)


def test_09_dual_independent_reviewer_schema_present(review_rows):
    required_cols = {
        "reviewer_1_id", "reviewer_1_decision", "reviewer_1_cause", "reviewer_1_timestamp_utc",
        "reviewer_1_full_video_context_viewed", "reviewer_1_notes",
        "reviewer_2_id", "reviewer_2_decision", "reviewer_2_cause", "reviewer_2_timestamp_utc",
        "reviewer_2_full_video_context_viewed", "reviewer_2_notes",
        "independent_reviewers_required", "disagreement_flag",
        "adjudicator_id", "adjudicated_decision", "adjudicated_timestamp_utc",
    }
    assert required_cols.issubset(set(review_rows[0].keys()))
    assert all("reviewer_1_id != reviewer_2_id" in r["independent_reviewers_required"] for r in review_rows)


def test_10_manifest_and_artifacts_have_verified_sha256():
    sha_file = RUN_DIR / "artifact_sha256.txt"
    assert sha_file.exists()
    entries = [
        line.split() for line in sha_file.read_text(encoding="utf-8").splitlines()
        if line and not line.startswith("#")
    ]
    assert len(entries) >= 8
    for expected_h, expected_sz, rel in entries:
        p = ROOT / rel
        assert p.exists(), f"Missing hashed artifact: {rel}"
        assert p.stat().st_size == int(expected_sz)
        assert _sha256(p) == expected_h
