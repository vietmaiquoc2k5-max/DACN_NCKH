import importlib
from pathlib import Path
import subprocess
import sys

import pytest

from src.event_eval import evaluate, grid_search


ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(("script", "reason"), [
    ("verify_and_snapshot_gt", "GT_APPROVAL_REQUIRED"),
    ("register_negative_videos", "COHORT_APPROVAL_REQUIRED"),
    ("update_negative_manifest_full_sha256", "COHORT_APPROVAL_REQUIRED"),
    ("sync_week4_metrics", "MEASURED_RECEIPT_REQUIRED"),
    ("export_locked_test_evaluation", "LOCKED_OP_RECEIPT_REQUIRED"),
    ("reconcile_scientific_operating_point", "LOCKED_OP_RECEIPT_REQUIRED"),
])
def test_legacy_cli_is_import_safe_and_cannot_publish(tmp_path, script, reason):
    path = ROOT / "scripts" / f"{script}.py"
    imported = subprocess.run(
        [sys.executable, "-B", "-c", "import runpy, sys; runpy.run_path(sys.argv[1])", str(path)],
        cwd=tmp_path, text=True, capture_output=True, check=False,
    )
    assert imported.returncode == 0, imported.stderr
    invoked = subprocess.run(
        [sys.executable, "-B", str(path)], cwd=tmp_path, text=True, capture_output=True, check=False,
    )
    assert invoked.returncode != 0
    assert reason in invoked.stderr
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(("module", "call", "args", "reason"), [
    ("run_week4_complete_validation", "update_official_operating_point", ({"total_exposure_hours": 8}, {}, 80),
     "LOCKED_OP_RECEIPT_REQUIRED"),
    ("run_phase3_to_phase8", "run_phase6_independent_ground_truth", (), "INDEPENDENT_REVIEW_REQUIRED"),
    ("run_phase3_to_phase8", "run_phase5_far_recomputation", (), "MATCHED_COVERAGE_REQUIRED"),
])
def test_legacy_publication_api_rejects_direct_calls(module, call, args, reason):
    with pytest.raises(PermissionError, match=reason):
        getattr(importlib.import_module(f"scripts.{module}"), call)(*args)


@pytest.mark.parametrize("hours", [float("inf"), float("nan")])
def test_far_rejects_nonfinite_exposure(hours):
    with pytest.raises(ValueError, match="must be finite"):
        evaluate([], [], {"positive"}, {"negative"}, hours, allow_missing_negative=True)


def test_far_rejects_overlap_and_grid_search_leaves_zero_baseline_undefined():
    with pytest.raises(ValueError, match="scopes overlap"):
        evaluate([], [], {"shared"}, {"shared"}, 5)
    candidates = grid_search([], [], {"positive"}, {"negative"}, 5, [.35], [1], [1])
    assert candidates[0]["far_reduction_vs_frame_baseline"] is None
    assert candidates[0]["feasible"] is False


def test_error_candidate_rejects_altered_or_out_of_root_evidence(tmp_path, monkeypatch):
    from scripts.week6 import inspect_m0_candidate

    root = tmp_path / "repo"
    root.mkdir()
    image = root / "frame.jpg"
    image.write_bytes(b"changed")
    monkeypatch.setattr(inspect_m0_candidate, "ROOT", root)
    with pytest.raises(ValueError, match="checksum mismatch"):
        inspect_m0_candidate.verified_file("frame.jpg", "0" * 64)
    with pytest.raises(ValueError, match="out-of-root"):
        inspect_m0_candidate.verified_file("../frame.jpg", "0" * 64)


def test_cuda_prediction_output_rejects_ambiguous_detection_head():
    from types import SimpleNamespace

    from scripts.week6.verify_m0_cuda import prediction_output

    prediction = SimpleNamespace(name="detections", type="tensor(float)", shape=[4, 6, 8400])
    auxiliary = SimpleNamespace(name="aux", type="tensor(float)", shape=[4, 32, 20, 20])
    assert prediction_output(SimpleNamespace(get_outputs=lambda: [auxiliary, prediction])) == "detections"
    with pytest.raises(ValueError, match="Expected one FP32 detection head"):
        prediction_output(SimpleNamespace(get_outputs=lambda: [prediction, prediction]))
