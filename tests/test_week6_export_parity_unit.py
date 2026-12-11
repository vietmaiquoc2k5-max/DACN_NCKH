"""Unit tests for Week 6 export parity comparator, NMS consistency, and external work dirs."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from scripts.week6.run_export_parity_and_bench import (
    _bench_batched,
    _bench_batched_async,
    _compare_outputs,
    _decode_yolo_nms,
    _display_path,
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
    assert rows[0]["queue_depth"] == 8
    assert rows[0]["dropped_frames"] == 0
    assert rows[0]["frames_processed"] >= 4
    assert seen_shapes and all(shape == (4, 3, 64, 64) for shape in seen_shapes)
