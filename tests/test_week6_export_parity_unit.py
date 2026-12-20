"""Unit tests for Week 6 export parity comparator, NMS consistency, and external work dirs."""
from __future__ import annotations

from pathlib import Path
import threading
import time

import numpy as np
import pytest

from scripts.week6 import run_export_parity_and_bench as runner
from scripts.week6.run_export_parity_and_bench import (
    _bench_batched,
    _bench_batched_async,
    _build_openvino_cpu_properties,
    _compare_outputs,
    _decode_yolo_nms,
    _display_path,
    _letterbox,
)


def _make_raw_tensor(boxes_xywh: list[tuple[float, float, float, float]], scores: list[tuple[float, float]]) -> np.ndarray:
    arr = np.zeros((1, 6, 8400), dtype=np.float32)
    for i, ((x, y, w, h), (s0, s1)) in enumerate(zip(boxes_xywh, scores)):
        arr[0, 0, i] = x
        arr[0, 1, i] = y
        arr[0, 2, i] = w
        arr[0, 3, i] = h
        arr[0, 4, i] = s0
        arr[0, 5, i] = s1
    return arr


def test_compare_outputs_rejects_mismatched_tensor_shape():
    ref = [np.zeros((1, 6, 8400), dtype=np.float32)]
    cand = [np.zeros((1, 6, 3549), dtype=np.float32)]
    res = _compare_outputs(ref, cand)
    assert res["parity_pass_fp32"] is False
    assert res["shape_mismatch"] is True
    assert res["expected_shape"] == [1, 6, 8400]
    assert res["actual_shape"] == [1, 6, 3549]


def test_compare_outputs_rejects_swapped_class_mapping():
    ref = [_make_raw_tensor([(320.0, 320.0, 80.0, 80.0)], [(0.85, 0.05)])]
    cand = [_make_raw_tensor([(320.0, 320.0, 80.0, 80.0)], [(0.05, 0.85)])]
    res = _compare_outputs(ref, cand)
    assert res["parity_pass_fp32"] is False
    assert res["matched_detections"] == 0
    assert res["fully_matched_frames"] == 0


def test_compare_outputs_rejects_shifted_bbox_and_different_nms_iou():
    ref = [_make_raw_tensor([(200.0, 200.0, 60.0, 60.0)], [(0.10, 0.80)])]
    cand_shifted = [_make_raw_tensor([(225.0, 200.0, 60.0, 60.0)], [(0.10, 0.80)])]
    res_shifted = _compare_outputs(ref, cand_shifted)
    assert res_shifted["parity_pass_fp32"] is False
    assert res_shifted["matched_detections"] == 0

    overlapping = _make_raw_tensor(
        [(100.0, 100.0, 80.0, 80.0), (110.0, 100.0, 80.0, 80.0)],
        [(0.90, 0.01), (0.75, 0.01)],
    )
    nms_strict = _decode_yolo_nms(overlapping, conf_thres=0.35, iou_thres=0.50)
    nms_relaxed = _decode_yolo_nms(overlapping, conf_thres=0.35, iou_thres=0.90)
    assert len(nms_strict) == 1
    assert len(nms_relaxed) == 2


def test_display_path_supports_external_work_dir(tmp_path: Path):
    external = tmp_path / "external_export_dir" / "m0.onnx"
    out = _display_path(external)
    assert out.endswith("m0.onnx")


def test_bench_batched_records_four_stream_batch_contract():
    seen_shapes = []

    def fake_infer(batch_inp):
        seen_shapes.append(batch_inp.shape)

    rows = _bench_batched(
        fake_infer,
        backend="synthetic_cpu",
        precision="FP32",
        mode="model_only",
        source_type="SYNTHETIC_TENSOR",
        streams=4,
        videos=[],
        imgsz=64,
        duration_s=0.05,
        repeats=1,
        warmup_iters=2,
    )
    assert len(rows) == 1
    assert rows[0]["batch_size"] == 4
    assert rows[0]["streams"] == 4
    assert rows[0]["queue_depth"] == 4
    assert rows[0]["dropped_frames"] == 0
    assert seen_shapes and all(shape == (4, 3, 64, 64) for shape in seen_shapes)


def test_bench_batched_async_records_bounded_queue_contract():
    seen_shapes = []

    def fake_infer(batch_inp):
        seen_shapes.append(batch_inp.shape)

    rows = _bench_batched_async(
        fake_infer,
        backend="synthetic_cpu_async",
        precision="FP32",
        mode="file_end_to_end_async",
        source_type="SYNTHETIC_TENSOR",
        streams=4,
        videos=[],
        imgsz=64,
        duration_s=0.08,
        repeats=1,
        warmup_iters=2,
        queue_maxsize=2,
        synthetic_mode=True,
    )
    assert len(rows) == 1
    assert rows[0]["batch_size"] == 4
    assert rows[0]["streams"] == 4
    assert 0 < rows[0]["queue_depth"] <= rows[0]["queue_capacity"] == 8
    assert rows[0]["dropped_frames"] == sum(row["dropped_frames"] for row in rows[0]["stream_metrics"])
    assert rows[0]["frames_processed"] >= 4
    assert seen_shapes and all(shape == (4, 3, 64, 64) for shape in seen_shapes)


def _run_file_batch(monkeypatch, sources, *, infer=lambda batch: None, release_delay=0, **overrides):
    released = []

    class Capture:
        def __init__(self, path, *_args):
            self.path = path
            self.delay, self.count, self.fail = sources[path]
            self.index = 0

        def isOpened(self):
            return True

        def get(self, _prop):
            return self.count

        def read(self):
            time.sleep(self.delay)
            if self.index == self.fail:
                raise ValueError("test decode error")
            if self.index == self.count:
                return False, None
            self.index += 1
            return True, np.full((4, 4, 3), self.index, dtype=np.uint8)

        def release(self):
            time.sleep(release_delay)
            released.append(self.path)

    monkeypatch.setattr(runner.cv2, "VideoCapture", Capture)
    options = dict(
        backend="test_cpu", precision="FP32", mode="file_end_to_end_async",
        source_type="TEST_FIXTURE", streams=len(sources), videos=list(sources), imgsz=4,
        duration_s=0.5, repeats=1, warmup_iters=0, queue_maxsize=1,
        loop_files=False, stream_timeout_s=0.2,
    )
    try:
        return _bench_batched_async(infer, **(options | overrides))[0]
    finally:
        assert sorted(released) == sorted(sources)
        assert not any(t.name.startswith("week6-decode-") for t in threading.enumerate())


def test_async_measurement_excludes_release_and_counts_first_and_last_frames(monkeypatch):
    seen = []

    def infer(batch):
        seen.append(round(float(batch[0, 0, 0, 0]) * 255))

    row = _run_file_batch(monkeypatch, {"short": (0, 3, None)}, infer=infer, release_delay=0.2)
    assert seen == [1, 2, 3]
    assert row["cleanup_sec"] > row["elapsed_sec"]
    assert row["frames_processed"] == 3
    assert row["total_fps"] == pytest.approx(3 / row["elapsed_sec"])
    assert row["stream_metrics"][0]["eof_count"] == 1


def test_async_unequal_decoder_and_eof_keep_other_stream_processing(monkeypatch):
    row = _run_file_batch(monkeypatch, {"fast": (0, 5, None), "slow": (0.015, 2, None)})
    fast, slow = row["stream_metrics"]
    assert [fast["frames_processed"], slow["frames_processed"]] == [5, 2]
    assert fast["last_completion"] > slow["last_completion"]
    assert fast["decode_ms"] < slow["decode_ms"]
    assert all(r["measurement_start_monotonic_sec"] <= r["first_completion"] for r in (fast, slow))
    assert row["slowest_stream_fps"] == pytest.approx(2 / row["elapsed_sec"])
    assert row["total_fps"] == pytest.approx(sum(row["per_stream_fps"]))
    assert row["padding_slots"] == 3


def test_async_slow_inference_backpressures_and_cancels_full_queues(monkeypatch):
    row = _run_file_batch(
        monkeypatch, {"a": (0, 100, None), "b": (0, 100, None)},
        infer=lambda batch: time.sleep(0.025), duration_s=0.08,
    )
    assert row["queue_depth"] == row["queue_capacity"] == 2
    assert row["dropped_frames"] == 2
    # Windows sleep and perf_counter use different clock resolutions.
    assert row["stage_ms_total"]["inference"] >= 20 * row["batches_processed"]
    assert all(s["backpressure_waits"] and s["queued_unprocessed_at_stop"] == 1 for s in row["stream_metrics"])


def test_async_decode_exception_is_recorded_while_other_stream_continues(monkeypatch):
    row = _run_file_batch(monkeypatch, {"bad": (0, 4, 1), "good": (0.005, 4, None)})
    bad, good = row["stream_metrics"]
    assert row["status"] == "STREAM_FAILURE"
    assert row["decode_errors"] == bad["decode_errors"] == 1
    assert bad["frames_processed"] == 1
    assert good["frames_processed"] == 4
    assert good["source_status"] == "eof"


def test_async_timeout_cancels_slow_source_and_continues_other_stream(monkeypatch):
    row = _run_file_batch(
        monkeypatch, {"fast": (0, 4, None), "stall": (0.2, 4, None)}, stream_timeout_s=0.05,
    )
    assert row["status"] == "STREAM_FAILURE"
    assert row["timed_out_streams"] == 1
    assert row["stream_metrics"][0]["frames_processed"] == 4
    assert row["stream_metrics"][1]["source_status"] == "timeout"
    assert row["stream_metrics"][1]["frames_processed"] == 0
    assert row["cleanup_sec"] > 0.05


def test_async_inference_exception_cleans_up_backpressured_workers(monkeypatch):
    def fail(_batch):
        raise ValueError("test inference error")

    with pytest.raises(ValueError, match="test inference error"):
        _run_file_batch(monkeypatch, {"a": (0, 100, None), "b": (0, 100, None)}, infer=fail)


def test_letterbox_fast_blob_matches_reference():
    rng = np.random.default_rng(7)
    sample = rng.integers(0, 256, size=(480, 640, 3), dtype=np.uint8)
    ref = _letterbox(sample, 640, fast_blob=False)
    fast = _letterbox(sample, 640, fast_blob=True)
    assert fast.shape == (1, 3, 640, 640)
    assert fast.dtype == np.float32
    assert float(np.max(np.abs(ref - fast))) <= 1e-6


def test_build_openvino_cpu_properties_and_validation():
    props = _build_openvino_cpu_properties("THROUGHPUT", num_streams=1, num_threads=11)
    assert props == {"PERFORMANCE_HINT": "THROUGHPUT", "NUM_STREAMS": 1, "INFERENCE_NUM_THREADS": 11}
    with pytest.raises(ValueError):
        _build_openvino_cpu_properties("THROUGHPUT", num_streams=0)
    with pytest.raises(ValueError):
        _build_openvino_cpu_properties("THROUGHPUT", num_threads=0)


def test_async_batched_nms_stage_tracking_with_fast_letterbox(monkeypatch):
    def infer_with_box(batch):
        arr = np.zeros((batch.shape[0], 6, 8400), dtype=np.float32)
        arr[:, 0, 0] = 320.0
        arr[:, 1, 0] = 320.0
        arr[:, 2, 0] = 50.0
        arr[:, 3, 0] = 50.0
        arr[:, 5, 0] = 0.85
        return arr

    seen_counts = []

    def nms_cb(out, indices):
        for i in indices:
            seen_counts.append(len(_decode_yolo_nms(out[i : i + 1], conf_thres=0.35, iou_thres=0.70, max_det=25)))

    row = _run_file_batch(
        monkeypatch,
        {"a": (0, 2, None), "b": (0, 2, None)},
        infer=infer_with_box,
        postprocess=nms_cb,
        fast_blob=True,
    )
    assert row["status"] == "COMPLETED"
    assert row["stage_ms_total"]["nms"] is not None
    assert seen_counts == [1, 1, 1, 1]
