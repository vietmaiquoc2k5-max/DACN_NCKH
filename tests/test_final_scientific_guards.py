"""Contract tests only. Fixtures cannot establish scientific eligibility."""
import hashlib
import importlib
import json
from pathlib import Path

import pytest

from scripts import ablation_validation_recall as ablation
from scripts import run_phase3_to_phase8 as phases
from scripts import verify_and_snapshot_gt as snapshot
from src.negative_video_ingestion import NegativeVideoIngestionPipeline, VideoIngestionRecord
from src.scientific_diagnostics import diagnostic_directory, require_exposure


def test_import_and_old_verified_status_never_write_or_approve(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(phases, "ROOT", tmp_path)
    folder = tmp_path / "data/ground_truth"
    folder.mkdir(parents=True)
    event = {"video_id": "v", "label": "FIRE", "start_sec": 0, "end_sec": 1}
    raw = json.dumps(dict(event, verification_status="verified")).encode()
    (folder / "events.jsonl").write_text(json.dumps(dict(event, verification_status="pending")))
    (folder / "events_v1.0_snapshot.jsonl").write_bytes(raw)
    (folder / "checksums.sha256").write_bytes(b"unchanged")
    before = {file: file.read_bytes() for file in folder.iterdir()}
    importlib.reload(snapshot)
    for source in ["events.jsonl", "events_v1.0_snapshot.jsonl"]:
        target = snapshot.create_candidate(folder / source, tmp_path / "pending")
        row = json.loads(target.read_text())["events"][0]
        assert row["review_status"] == "PENDING_HUMAN_REVIEW"
        assert not any("annotator" in key for key in row)
        with pytest.raises(FileExistsError):
            snapshot.create_candidate(folder / source, tmp_path / "pending")
    packet = phases.run_phase6_independent_ground_truth(tmp_path / "review")
    assert json.loads(packet.read_text())["status"] == "PENDING_HUMAN_REVIEW"
    assert before == {file: file.read_bytes() for file in folder.iterdir()}


@pytest.mark.parametrize("second,valid", [(" A ", False), ("", False), ("B", True)])
def test_receipt_cannot_authorize(second, valid, tmp_path):
    source = tmp_path / "events"
    source.write_text(json.dumps(dict(video_id="v", label="FIRE", start_sec=1, end_sec=2)))
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    receipt = tmp_path / "receipt"
    receipt.write_text(json.dumps({
        "source_sha256": digest,
        "reviews": [{"reviewer_id": name, "decision": "approved"} for name in ["a", second]],
    }))
    assert not snapshot.check_receipt(receipt, "stale")
    target = snapshot.create_candidate(source, tmp_path, receipt)
    result = json.loads(target.read_text())
    assert result["receipt_structure_matches"] is valid
    assert result["status"] == "PENDING_HUMAN_REVIEW"


def test_summaries_never_promote(tmp_path, monkeypatch):
    from scripts import run_week4_complete_validation as legacy

    monkeypatch.setattr(legacy, "ROOT_DIR", tmp_path)
    with pytest.raises(PermissionError, match="BLOCKED"):
        legacy.update_official_operating_point({"total_exposure_hours": 8}, {"far_per_hour_total": 0}, 100)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("hours", [0.0, -1.0, float("inf"), float("nan")])
def test_invalid_far_and_ci(hours):
    from scripts.evaluate_negative_dataset_unified import calculate_poisson_95_ci

    with pytest.raises(ValueError, match="undefined"):
        require_exposure(hours)
    with pytest.raises(ValueError, match="undefined"):
        calculate_poisson_95_ci(0, hours)


def test_run_isolation(tmp_path: Path):
    assert diagnostic_directory(tmp_path) != diagnostic_directory(tmp_path)


def test_incomplete_review_cannot_select(monkeypatch):
    monkeypatch.setattr(ablation, "load_frame_detections", lambda _: [])
    monkeypatch.setattr(ablation, "load_ground_truth_events",
                        lambda **kw: [1] if kw["only_verified"] else [1, 2])
    with pytest.raises(PermissionError):
        ablation.run_ablation()
    assert ablation.validation_candidate([{"verified_recall_delay_ok": False}]) is None


@pytest.mark.parametrize("change", [
    {"current_split": "test"}, {"reviewer_id": "   "}, {"review_timestamp": "x"},
    {"calculated_duration_sec": 17999}, {"declared_duration_sec": float("inf")},
])
def test_cohort_excludes_invalid_evidence(change):
    pipeline = NegativeVideoIngestionPipeline()
    record = VideoIngestionRecord(
        "v", "v.mp4", "v.mp4", "a" * 64, 1000, 25, "1280x720", 1280, 720,
        450000, 450000, 18000, 18000, "NORMAL_EOF", "PASS_NORMAL_EOF",
        "origin", "camera", "day", "ELIGIBLE_FOR_VALIDATION", "val", "UNIQUE",
        human_content_verdict="VERIFIED_NO_FIRE_SMOKE", reviewer_id="person",
        review_timestamp="2026-11-20T10:00:00Z", full_view_attestation=True,
    )
    for key, value in change.items():
        setattr(record, key, value)
    assert not pipeline.calculate_cohort_exposure_summary([record]).phase_3_eligible


def test_missing_reports_never_become_zero_far():
    from scripts.reconcile_scientific_operating_point import diagnostic_far

    with pytest.raises(ValueError):
        diagnostic_far({"far_per_hour": 0})
    with pytest.raises(ValueError):
        diagnostic_far({"test_hours": 5})
    assert diagnostic_far({"test_hours": 5, "far_per_hour": 0}) == 0
