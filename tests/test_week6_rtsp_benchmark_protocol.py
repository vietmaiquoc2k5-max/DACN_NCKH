"""Regression tests for Week 6 RTSP benchmark protocol hardening (V19 + V20)."""
from __future__ import annotations

import math
import subprocess
import pytest
import torch
import torch.nn as nn

from scripts.verify_week7_rtsp_metrics import (
    _parse_rate_fraction,
    check_memory_preflight,
    collect_dependency_provenance,
    detect_actual_precision,
    evaluate_statuses,
    git_provenance,
    reconcile_frame_counters,
    validate_benchmark_config,
)


def _four_valid_rows(fps_values=(16.0, 16.5, 17.0, 15.5)):
    return [
        {"camera_id": f"CAM-{i}", "decoded_frames": 900, "inference_frames": 480, "inference_fps": fps}
        for i, fps in enumerate(fps_values, 1)
    ]


def test_metrics_pass_is_strictly_separate_from_threshold_pass():
    rows_below = _four_valid_rows((7.9, 7.87, 7.91, 7.89))
    res_fail = evaluate_statuses(rows_below, target_min_fps=15.0)
    assert res_fail["metrics_status"] == "PASS_METRICS"
    assert res_fail["threshold_status"] == "FAIL_THRESHOLD"
    assert res_fail["exit_code"] == 2
    assert res_fail["slowest_stream_inference_fps"] == 7.87

    res_pass = evaluate_statuses(rows_below, target_min_fps=5.0)
    assert res_pass["metrics_status"] == "PASS_METRICS"
    assert res_pass["threshold_status"] == "PASS_THRESHOLD"
    assert res_pass["exit_code"] == 0

    res_unrated = evaluate_statuses(rows_below, target_min_fps=None)
    assert res_unrated["threshold_status"] == "NOT_EVALUATED"
    assert res_unrated["exit_code"] == 0


def test_pass_threshold_requires_exactly_four_unique_camera_ids():
    # Only 3 streams -> must FAIL_METRICS and FAIL_THRESHOLD
    three = _four_valid_rows()[:3]
    res3 = evaluate_statuses(three, target_min_fps=15.0)
    assert res3["metrics_status"] == "FAIL_METRICS"
    assert res3["threshold_status"] == "FAIL_THRESHOLD"
    assert res3["unique_camera_ids_count"] == 3

    # Duplicate camera_id among 4 rows -> must FAIL
    dup = _four_valid_rows()
    dup[3]["camera_id"] = "CAM-1"
    res_dup = evaluate_statuses(dup, target_min_fps=15.0)
    assert res_dup["metrics_status"] == "FAIL_METRICS"
    assert res_dup["threshold_status"] == "FAIL_THRESHOLD"
    assert res_dup["unique_camera_ids_count"] == 3


@pytest.mark.parametrize("bad_fps", [None, float("nan"), float("inf"), float("-inf"), 0.0, -5.0, "bad"])
def test_rejects_missing_nan_inf_or_non_positive_fps(bad_fps):
    rows = _four_valid_rows()
    rows[2]["inference_fps"] = bad_fps
    res = evaluate_statuses(rows, target_min_fps=15.0)
    assert res["metrics_status"] == "FAIL_METRICS"
    assert res["threshold_status"] == "FAIL_THRESHOLD"
    assert res["exit_code"] != 0


def test_acceptance_mode_and_cap_and_source_fps_validation():
    with pytest.raises(ValueError, match="acceptance_mode"):
        validate_benchmark_config(inference_fps=25, target_min_fps=None, acceptance_mode=True)
    with pytest.raises(ValueError, match="inference_fps"):
        validate_benchmark_config(inference_fps=8, target_min_fps=15.0, acceptance_mode=True)
    with pytest.raises(ValueError, match="source_fps"):
        validate_benchmark_config(inference_fps=25, target_min_fps=15.0, acceptance_mode=True, source_fps=12.0)
    validate_benchmark_config(inference_fps=25, target_min_fps=15.0, acceptance_mode=True, source_fps=30.0)


def test_ffprobe_rate_fraction_parser_rejects_invalid():
    assert math.isclose(_parse_rate_fraction("30/1"), 30.0)
    assert math.isclose(_parse_rate_fraction("30000/1001"), 29.97002997, rel_tol=1e-5)
    for bad in ("0/0", "30/0", "N/A", "", "-10/1"):
        with pytest.raises(ValueError):
            _parse_rate_fraction(bad)


def test_backend_mismatch_blocks_pass():
    rows = _four_valid_rows((20.0, 21.0, 20.5, 19.5))
    res = evaluate_statuses(rows, target_min_fps=15.0, expected_backend="tensorrt", actual_backend="pytorch")
    assert res["backend_match"] is False
    assert res["threshold_status"] == "FAIL_BACKEND_MISMATCH"
    assert res["exit_code"] == 3


def test_frame_counter_reconciliation_separates_observed_from_estimated():
    rec = reconcile_frame_counters(
        decoded_frames=900,
        inference_frames=240,
        dropped_counter_delta=660,
        inference_target_fps=25,
        duration_seconds=30.0,
    )
    assert rec["observed_counters"]["capture_minus_inference"] == 660
    assert rec["observed_counters"]["dropped_counter_delta"] == 660
    assert rec["estimated_sampling_breakdown"]["is_estimate"] is True
    assert rec["estimated_sampling_breakdown"]["intentional_sampling_skipped"] == 150
    assert rec["estimated_sampling_breakdown"]["contention_or_lag_unprocessed"] == 510


def test_detect_actual_precision_inspects_real_parameter_dtype_and_onnx_providers():
    class FakeTorchDetector:
        def __init__(self, dtype, flag):
            self.model = nn.Linear(4, 2).to(dtype=dtype)
            self._flag = flag

        def get_model_info(self):
            return {"backend": "pytorch", "half_precision": self._flag, "device_id": "cpu"}

    fp32_misleading = detect_actual_precision(FakeTorchDetector(torch.float32, True))
    assert fp32_misleading["reported_half_precision"] is True
    assert fp32_misleading["actual_parameter_dtype"] == "torch.float32"

    fp16_real = detect_actual_precision(FakeTorchDetector(torch.float16, True))
    assert fp16_real["actual_parameter_dtype"] == "torch.float16"

    class FakeOnnxDetector:
        class _Inner:
            def get_providers(self):
                return ["CPUExecutionProvider"]

        model = _Inner()

        def get_model_info(self):
            return {"backend": "onnx-cpu", "half_precision": False, "device_id": "cpu"}

    ort_info = detect_actual_precision(FakeOnnxDetector())
    assert ort_info["actual_parameter_device"] == "CPUExecutionProvider"
    assert ort_info["verification_method"] == "onnxruntime.InferenceSession.get_providers"


def test_git_provenance_records_staged_unstaged_and_checks_exit_code(tmp_path, monkeypatch):
    # Prevent git from walking up to parent repo when basetemp is inside workspace/.tools
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    # Non-git directory must fail closed on git exit code != 0
    with pytest.raises(RuntimeError, match="failed"):
        git_provenance(tmp_path)

    subprocess.run(["git", "init"], cwd=tmp_path, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=tmp_path, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=tmp_path, check=True)
    f = tmp_path / "a.txt"
    f.write_text("v1\n", encoding="utf-8")
    subprocess.run(["git", "add", "a.txt"], cwd=tmp_path, check=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=tmp_path, check=True, capture_output=True)

    clean = git_provenance(tmp_path)
    assert len(clean["commit"]) == 40
    assert clean["git_clean"] is True
    assert clean["git_staged_diff_sha256"] == ""
    assert clean["git_unstaged_diff_sha256"] == ""

    f.write_text("v2\n", encoding="utf-8")
    subprocess.run(["git", "add", "a.txt"], cwd=tmp_path, check=True)
    f.write_text("v3\n", encoding="utf-8")
    dirty = git_provenance(tmp_path)
    assert dirty["git_clean"] is False
    assert len(dirty["git_staged_diff_sha256"]) == 64
    assert len(dirty["git_unstaged_diff_sha256"]) == 64
    assert dirty["git_staged_diff_sha256"] != dirty["git_unstaged_diff_sha256"]


def test_memory_preflight_and_dependency_provenance():
    preflight_impossible = check_memory_preflight(min_free_commit_gb=999999.0)
    assert preflight_impossible["passed"] is False
    assert preflight_impossible["free_commit_gb"] >= 0.0

    deps = collect_dependency_provenance()
    assert deps["torch"] is not None
    assert "openvino" in deps and "tensorrt" in deps and "onnxruntime" in deps
