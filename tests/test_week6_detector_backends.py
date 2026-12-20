"""Comprehensive regression, concurrency, lifecycle, and numerical parity tests
for src/detector_backends.py (OpenVINO Shared Batch & TensorRT Native).
"""

from __future__ import annotations

import builtins
from contextlib import nullcontext
import hashlib
import json
import os
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Optional
from unittest import mock

import cv2
import numpy as np
import pytest
import torch

os.environ.setdefault("YOLO_CONFIG_DIR", tempfile.gettempdir())

from src.detector_backends import (
    BackendStatus,
    BatchInferenceBackend,
    BatchRequest,
    EngineCompatibilitySpec,
    MicroBatchBackendScheduler,
    OpenVINOSharedBatchBackend,
    TensorRTNativeBatchBackend,
    decode_and_nms_single,
    letterbox_bgr,
    verify_tensorrt_engine_binding,
)


class _SyntheticSharedTensorBackend(BatchInferenceBackend):
    """Deterministic fake backend that simulates a shared tensor buffer & configurable delay."""

    def __init__(
        self,
        max_batch: int = 4,
        delay_sec: float = 0.0,
        fail_on_call: Optional[int] = None,
    ) -> None:
        super().__init__()
        self.backend_name = "synthetic_shared_batch"
        self.device_target = "CPU"
        self.max_batch = max_batch
        self.fixed_imgsz = 640
        self._delay_sec = delay_sec
        self._fail_on_call = fail_on_call
        self._call_count = 0
        self._lock = threading.Lock()
        self._shared_buffer = np.zeros((max_batch, 4), dtype=np.float32)
        self.released = False
        self.in_flight_peak = 0
        self.batch_sizes_seen: List[int] = []

    def _infer_batch_impl(
        self,
        frames_bgr: List[np.ndarray],
        conf_thresholds: List[float],
        iou_thresholds: List[float],
        max_dets: List[int],
    ) -> List[List[Dict[str, Any]]]:
        with self._lock:
            self._call_count += 1
            call_id = self._call_count
            self.batch_sizes_seen.append(len(frames_bgr))
        if self._delay_sec > 0:
            time.sleep(self._delay_sec)
        if self._fail_on_call is not None and call_id == self._fail_on_call:
            raise RuntimeError("Simulated mid-batch backend execution failure")

        results: List[List[Dict[str, Any]]] = []
        with self._lock:
            for i, frame in enumerate(frames_bgr):
                # Encode unique frame signature (mean blue channel) into shared buffer
                sig = float(frame[0, 0, 0])
                self._shared_buffer[i] = [sig, sig + 1.0, sig + 10.0, sig + 11.0]
                # Copy off shared buffer into independent Python dict before unlocking
                box = [float(x) for x in self._shared_buffer[i].tolist()]
                results.append(
                    [
                        {
                            "class_id": 1,
                            "class_name": "fire",
                            "confidence": 0.9,
                            "bbox": box,
                        }
                    ]
                )
            # Immediately poison shared buffer to prove returned dicts do not alias it
            self._shared_buffer.fill(-999.0)
        return results

    def _release_resources(self) -> None:
        self.released = True


def _make_tagged_frame(tag: int, h: int = 120, w: int = 160) -> np.ndarray:
    frame = np.zeros((h, w, 3), dtype=np.uint8)
    frame[:, :, 0] = tag % 255
    return frame


def test_async_scheduler_owns_non_preprocessed_frame_until_inference() -> None:
    backend = _GateControlledBackend(max_batch=1)
    backend.allow_finish.clear()
    scheduler = MicroBatchBackendScheduler(backend, preprocess_on_submit=False)
    try:
        frame = _make_tagged_frame(42)
        future = scheduler.submit_async(BatchRequest("camera", 7, frame))
        assert backend.entered_infer.wait(2)
        frame.fill(99)
        backend.allow_finish.set()
        item = future.result()
        assert item.status == BackendStatus.OK
        assert item.detections[0]["bbox"][0] == 42
    finally:
        backend.allow_finish.set()
        scheduler.shutdown()


def test_scheduler_reconnect_during_preprocess_cannot_retag_stale_frame() -> None:
    backend = _SyntheticSharedTensorBackend(max_batch=1)
    entered, release = threading.Event(), threading.Event()

    def paused_preprocessing(*args, **kwargs):
        entered.set()
        assert release.wait(2)
        return letterbox_bgr(*args, **kwargs)

    with mock.patch.object(backend, "supports_preprocessed_input", return_value=True):
        scheduler = MicroBatchBackendScheduler(backend)
    try:
        with mock.patch("src.detector_backends.letterbox_bgr", side_effect=paused_preprocessing):
            with ThreadPoolExecutor(1) as pool:
                job = pool.submit(scheduler.submit, BatchRequest("camera", 1, _make_tagged_frame(33)))
                try:
                    assert entered.wait(2)
                    assert scheduler.reconnect_camera("camera") == 1
                finally:
                    release.set()
                item = job.result(3)
        assert item.status == BackendStatus.CANCELLED
        assert item.camera_generation == 0 and item.detections == ()
        assert backend.batch_sizes_seen == []
    finally:
        scheduler.shutdown()


def test_scheduler_reconnect_invalidates_completed_uncollected_result() -> None:
    backend = _SyntheticSharedTensorBackend(max_batch=1)
    scheduler = MicroBatchBackendScheduler(backend)
    try:
        future = scheduler.submit_async(BatchRequest("camera", 1, _make_tagged_frame(11)))
        deadline = time.monotonic() + 2
        while not future.done() and time.monotonic() < deadline:
            time.sleep(.001)
        assert future.done()
        assert scheduler.reconnect_camera("camera") == 1
        result = future.result()
        assert result.status == BackendStatus.CANCELLED and result.detections == ()
        assert future.result() == result
        assert scheduler.get_metrics()["cancelled_inflight_count"] == 1
        assert scheduler.submit(BatchRequest("camera", 1, _make_tagged_frame(77))).status == BackendStatus.OK
    finally:
        scheduler.shutdown()


@pytest.mark.parametrize("sync_error", [None, RuntimeError("CUDA synchronization failed")])
def test_tensorrt_launch_failure_drains_stream_before_buffer_reuse(sync_error) -> None:
    backend = object.__new__(TensorRTNativeBatchBackend)
    backend._engine_batch = 1
    backend._is_dynamic_batch = False
    backend._stream_failed = False
    backend._device = "mock CUDA device"
    backend._torch = mock.Mock()
    backend._torch.cuda.device.side_effect = lambda _: nullcontext()
    backend._torch.cuda.stream.side_effect = lambda _: nullcontext()
    backend._stream = mock.Mock(cuda_stream=1)
    backend._stream.synchronize.side_effect = sync_error
    backend._d_input = mock.MagicMock()
    backend._h_input_pinned = mock.MagicMock()
    backend._h_output_pinned = mock.MagicMock()
    backend._h2d_event = mock.Mock()
    backend._context = mock.Mock()
    backend._context.execute_async_v3.return_value = False

    with pytest.raises(RuntimeError, match="synchronization failed" if sync_error else "returned False"):
        backend._execute_locked(1)

    backend._h2d_event.record.assert_called_once_with(backend._stream)
    backend._stream.synchronize.assert_called_once_with()
    assert backend._stream_failed is bool(sync_error)


def test_letterbox_and_coordinate_restoration_accuracy() -> None:
    frame = np.full((360, 640, 3), 50, dtype=np.uint8)
    chw, meta = letterbox_bgr(frame, target_size=640)
    assert chw.shape == (3, 640, 640)
    assert chw.dtype == np.float32
    assert meta.orig_w == 640 and meta.orig_h == 360
    assert meta.scale == pytest.approx(1.0)
    assert meta.pad_top == 140 and meta.pad_left == 0

    # Construct a synthetic YOLO raw output (6, 10) with 1 high-conf fire box in letterbox coords
    raw = np.zeros((6, 10), dtype=np.float32)
    # Center (320, 320) in letterbox -> (320, 180) in original 640x360 frame, size 100x60
    raw[:, 0] = [320.0, 320.0, 100.0, 60.0, 0.05, 0.88]
    raw[:, 1] = [322.0, 320.0, 100.0, 60.0, 0.05, 0.70]  # overlapping lower conf -> suppressed by NMS
    dets = decode_and_nms_single(raw, meta, conf_thresh=0.35, iou_thresh=0.70)
    assert len(dets) == 1
    assert dets[0]["class_id"] == 1
    assert dets[0]["class_name"] == "fire"
    assert dets[0]["bbox"] == pytest.approx([270.0, 150.0, 370.0, 210.0], abs=1e-3)


@pytest.mark.parametrize("batch_size", [1, 2, 3, 4])
def test_batch_sizes_1_to_4_and_tensor_lifetime_isolation(batch_size: int) -> None:
    backend = _SyntheticSharedTensorBackend(max_batch=4)
    frames = [_make_tagged_frame(10 * (i + 1)) for i in range(batch_size)]
    confs = [0.35] * batch_size
    outputs = backend.infer_batch(frames, confs)
    assert len(outputs) == batch_size

    # Mutating original frames after inference must not alter returned detections
    for f in frames:
        f.fill(0)

    for i, dets in enumerate(outputs):
        expected_sig = float(10 * (i + 1))
        assert dets[0]["bbox"][0] == pytest.approx(expected_sig)
    backend.close()
    assert backend.is_closed()


def test_concurrent_4_camera_isolation_and_mapping() -> None:
    backend = _SyntheticSharedTensorBackend(max_batch=4, delay_sec=0.005)
    scheduler = MicroBatchBackendScheduler(backend, max_batch_wait_ms=8.0)
    try:
        def run_cam(cam_idx: int) -> List[str]:
            errors: List[str] = []
            cam_id = f"cam_{cam_idx}"
            for seq in range(1, 9):
                tag = cam_idx * 30 + seq
                res = scheduler.submit(
                    BatchRequest(
                        camera_id=cam_id,
                        frame_seq=seq,
                        frame_bgr=_make_tagged_frame(tag),
                    )
                )
                if res.status != BackendStatus.OK:
                    errors.append(f"{cam_id}#{seq} status={res.status} err={res.error}")
                elif res.camera_id != cam_id or res.frame_seq != seq:
                    errors.append(f"Mismatch: got {res.camera_id}#{res.frame_seq}")
                elif abs(res.detections[0]["bbox"][0] - float(tag)) > 1e-4:
                    errors.append(f"Cross-camera bleed: expected {tag}, got {res.detections[0]['bbox'][0]}")
            return errors

        with ThreadPoolExecutor(max_workers=4) as pool:
            futs = [pool.submit(run_cam, i) for i in range(1, 5)]
            all_errors = [err for f in futs for err in f.result()]
        assert not all_errors, all_errors
    finally:
        scheduler.shutdown(timeout=5.0)
    assert backend.released is True


def test_mid_batch_corrupt_frame_isolation_and_backend_exception() -> None:
    # 1) Corrupt frame in same batch does not poison healthy camera
    backend = _SyntheticSharedTensorBackend(max_batch=4, delay_sec=0.01)
    scheduler = MicroBatchBackendScheduler(backend, max_batch_wait_ms=15.0)
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            f_bad = pool.submit(
                scheduler.submit,
                BatchRequest(camera_id="cam_bad", frame_seq=1, frame_bgr=np.zeros((10, 10), dtype=np.uint8)),
            )
            f_good = pool.submit(
                scheduler.submit,
                BatchRequest(camera_id="cam_good", frame_seq=2, frame_bgr=_make_tagged_frame(77)),
            )
            r_bad, r_good = f_bad.result(), f_good.result()
        assert r_bad.status == BackendStatus.ERROR
        assert r_good.status == BackendStatus.OK
        assert r_good.detections[0]["bbox"][0] == pytest.approx(77.0)
    finally:
        scheduler.shutdown(timeout=5.0)

    # 2) Exception inside backend returns BackendStatus.ERROR without killing worker
    flaky = _SyntheticSharedTensorBackend(max_batch=2, fail_on_call=1)
    sched2 = MicroBatchBackendScheduler(flaky, max_batch_wait_ms=2.0)
    try:
        r1 = sched2.submit(BatchRequest(camera_id="cam_1", frame_seq=1, frame_bgr=_make_tagged_frame(11)))
        assert r1.status == BackendStatus.ERROR
        assert "RuntimeError" in (r1.error or "")
        # Worker must still be alive for next request
        r2 = sched2.submit(BatchRequest(camera_id="cam_1", frame_seq=2, frame_bgr=_make_tagged_frame(22)))
        assert r2.status == BackendStatus.OK
        assert r2.detections[0]["bbox"][0] == pytest.approx(22.0)
    finally:
        sched2.shutdown(timeout=5.0)


def test_worker_lifecycle_close_waits_for_inflight_and_handles_cancel_timeout() -> None:
    backend = _SyntheticSharedTensorBackend(max_batch=2, delay_sec=0.15)
    started = threading.Event()
    finished = threading.Event()
    orig_impl = backend._infer_batch_impl

    def wrapped_impl(*args, **kwargs):
        started.set()
        try:
            return orig_impl(*args, **kwargs)
        finally:
            finished.set()

    backend._infer_batch_impl = wrapped_impl  # type: ignore[method-assign]

    # Start an in-flight call on worker thread, then call close() on main thread
    def call_infer():
        backend.infer_batch([_make_tagged_frame(5)], [0.35])

    t = threading.Thread(target=call_infer)
    t.start()
    assert started.wait(timeout=2.0)
    backend.close(timeout=3.0)
    # close() MUST NOT have released resources before in-flight inference finished
    assert finished.is_set()
    assert backend.released is True
    t.join(timeout=2.0)

    # New calls after close must fail explicitly
    with pytest.raises(RuntimeError, match="closed"):
        backend.infer_batch([_make_tagged_frame(5)], [0.35])

    # Cancel event & timeout on scheduler
    slow_backend = _SyntheticSharedTensorBackend(max_batch=2, delay_sec=0.25)
    scheduler = MicroBatchBackendScheduler(slow_backend, max_batch_wait_ms=2.0)
    try:
        ev = threading.Event()
        ev.set()
        r_cancel = scheduler.submit(
            BatchRequest(camera_id="cam_c", frame_seq=1, frame_bgr=_make_tagged_frame(1), cancel_event=ev)
        )
        assert r_cancel.status == BackendStatus.CANCELLED

        r_timeout = scheduler.submit(
            BatchRequest(camera_id="cam_t", frame_seq=1, frame_bgr=_make_tagged_frame(2), timeout_sec=0.03)
        )
        assert r_timeout.status == BackendStatus.TIMEOUT
        assert scheduler.reconnect_camera("cam_t") >= 0
    finally:
        scheduler.shutdown(timeout=5.0)


def test_tensorrt_engine_compatibility_binding_fail_closed(tmp_path: Path) -> None:
    eng = tmp_path / "m0_fp32_b4.engine"
    eng.write_bytes(b"FAKE_TRT_ENGINE_BYTES")
    eng_sha = hashlib.sha256(eng.read_bytes()).hexdigest()
    meta = tmp_path / "m0_fp32_b4.engine.meta.json"

    base_meta = {
        "gpu_name": "NVIDIA GeForce RTX 4050 Laptop GPU",
        "cuda_compute_capability": "8.9",
        "tensorrt_version": "11.2.1.2",
        "engine_sha256": eng_sha,
        "checkpoint_sha256": "f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6",
        "precision": "fp32",
        "max_batch": 4,
        "imgsz": 640,
    }
    meta.write_text(json.dumps(base_meta), encoding="utf-8")

    # Exact match passes
    spec = verify_tensorrt_engine_binding(
        eng,
        meta,
        runtime_gpu_name="NVIDIA GeForce RTX 4050 Laptop GPU",
        runtime_compute_cap="8.9",
        runtime_trt_version="11.2.9.0",
        expected_checkpoint_sha256=base_meta["checkpoint_sha256"],
    )
    assert isinstance(spec, EngineCompatibilitySpec)

    # Official deployment MUST require explicit expected_checkpoint_sha256 by default
    with pytest.raises(RuntimeError, match="expected_checkpoint_sha256"):
        verify_tensorrt_engine_binding(eng, meta, "NVIDIA GeForce RTX 4050 Laptop GPU", "8.9", "11.2.1.2")

    ckpt_sha = base_meta["checkpoint_sha256"]

    # Wrong GPU -> RuntimeError (NO silent fallback)
    with pytest.raises(RuntimeError, match="GPU mismatch"):
        verify_tensorrt_engine_binding(
            eng, meta, "NVIDIA GeForce RTX 4060 Laptop GPU", "8.9", "11.2.1.2", expected_checkpoint_sha256=ckpt_sha
        )

    # Wrong compute capability -> RuntimeError
    with pytest.raises(RuntimeError, match="compute capability mismatch"):
        verify_tensorrt_engine_binding(
            eng, meta, "NVIDIA GeForce RTX 4050 Laptop GPU", "8.6", "11.2.1.2", expected_checkpoint_sha256=ckpt_sha
        )

    # Wrong TensorRT major.minor -> RuntimeError
    with pytest.raises(RuntimeError, match="major.minor runtime mismatch"):
        verify_tensorrt_engine_binding(
            eng, meta, "NVIDIA GeForce RTX 4050 Laptop GPU", "8.9", "10.9.0.0", expected_checkpoint_sha256=ckpt_sha
        )

    # Wrong checkpoint binding -> RuntimeError
    with pytest.raises(RuntimeError, match="checkpoint binding mismatch"):
        verify_tensorrt_engine_binding(
            eng, meta, "NVIDIA GeForce RTX 4050 Laptop GPU", "8.9", "11.2.1.2", expected_checkpoint_sha256="0" * 64
        )

    # Tampered engine bytes -> SHA-256 mismatch
    eng.write_bytes(b"TAMPERED_BYTES")
    with pytest.raises(RuntimeError, match="SHA-256 mismatch"):
        verify_tensorrt_engine_binding(
            eng, meta, "NVIDIA GeForce RTX 4050 Laptop GPU", "8.9", "11.2.1.2", expected_checkpoint_sha256=ckpt_sha
        )

    # Missing sidecar -> FileNotFoundError
    meta.unlink()
    with pytest.raises(FileNotFoundError, match="sidecar metadata missing"):
        verify_tensorrt_engine_binding(
            eng, meta, "NVIDIA GeForce RTX 4050 Laptop GPU", "8.9", "11.2.1.2", expected_checkpoint_sha256=ckpt_sha
        )


def test_missing_runtime_raises_explicitly_no_silent_fallback(tmp_path: Path) -> None:
    real_import = builtins.__import__

    def block_openvino(name, *args, **kwargs):
        if name == "openvino":
            raise ImportError("simulated missing openvino")
        return real_import(name, *args, **kwargs)

    with mock.patch.object(builtins, "__import__", side_effect=block_openvino):
        with pytest.raises(RuntimeError, match="no silent fallback"):
            OpenVINOSharedBatchBackend(tmp_path / "missing.xml")

    with mock.patch("torch.cuda.is_available", return_value=False):
        with pytest.raises(RuntimeError, match="no silent fallback|CUDA is unavailable"):
            TensorRTNativeBatchBackend(tmp_path / "m.engine", tmp_path / "m.engine.meta.json")


def test_real_openvino_shared_batch_numerical_parity_against_locked_checkpoint() -> None:
    """Real numerical parity of OpenVINOSharedBatchBackend against locked best.pt on real video frames."""
    pytest.importorskip("openvino")
    pt_path = Path("runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt")
    ov_b1_xml = Path("runs/benchmarks/week6_closure_20261208_r1/m0_fp32_b1_fresh.xml")
    ov_b4_xml = Path("runs/week6_blocker_closure/closure_20261203_ebf22804_02/m0_fp32_b4.xml")
    vid_path = Path("datasets/test_videos/pos/posVideo1.868.avi")

    if not (pt_path.exists() and ov_b1_xml.exists() and vid_path.exists()):
        pytest.skip("Locked local checkpoint / OpenVINO IR / parity video not present")

    # Verify locked checkpoint SHA-256
    expected_sha = "f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6"
    actual_sha = hashlib.sha256(pt_path.read_bytes()).hexdigest()
    assert actual_sha == expected_sha

    cap = cv2.VideoCapture(str(vid_path))
    frames: List[np.ndarray] = []
    for _ in range(4):
        ok, fr = cap.read()
        if ok and fr is not None:
            frames.append(fr)
    cap.release()
    assert len(frames) == 4

    # 1) Exact PyTorch vs OpenVINO numerical parity on B=1 fresh IR bound to yolov8n_seed42
    from ultralytics import YOLO

    yolo = YOLO(str(pt_path))
    yolo.model.eval()
    chw0, _ = letterbox_bgr(frames[0], target_size=640)
    batch1_np = chw0[None, ...]
    with torch.no_grad():
        pt_out = yolo.model(torch.from_numpy(batch1_np).float())
        pt_raw = (pt_out[0] if isinstance(pt_out, (tuple, list)) else pt_out).cpu().numpy()

    ov_b1 = OpenVINOSharedBatchBackend(ov_b1_xml, max_batch=1, imgsz=640, num_threads=4)
    try:
        ov_raw = ov_b1.infer_raw_tensor(batch1_np)
        max_abs_diff_box = float(np.max(np.abs(pt_raw[:, :4, :] - ov_raw[:, :4, :])))
        max_abs_diff_cls = float(np.max(np.abs(pt_raw[:, 4:, :] - ov_raw[:, 4:, :])))
        assert max_abs_diff_box <= 5e-3, f"Box coord max_abs_diff={max_abs_diff_box} > 5e-3 px"
        assert max_abs_diff_cls <= 1e-3, f"Class score max_abs_diff={max_abs_diff_cls} > 1e-3"
    finally:
        ov_b1.close(timeout=5.0)
    assert ov_b1.is_closed()

    # 2) Partial batch consistency (B=1, 2, 3 vs full B=4) on real static-B4 OpenVINO IR
    if ov_b4_xml.exists():
        ov_b4 = OpenVINOSharedBatchBackend(ov_b4_xml, max_batch=4, imgsz=640, num_threads=4)
        try:
            dets_b4 = ov_b4.infer_batch(frames, [0.35] * 4)
            assert len(dets_b4) == 4
            for partial_b in (1, 2, 3):
                dets_partial = ov_b4.infer_batch(frames[:partial_b], [0.35] * partial_b)
                assert len(dets_partial) == partial_b
                for i in range(partial_b):
                    assert len(dets_partial[i]) == len(dets_b4[i])
                    for d1, d2 in zip(dets_partial[i], dets_b4[i]):
                        assert d1["class_id"] == d2["class_id"]
                        assert d1["confidence"] == pytest.approx(d2["confidence"], abs=1e-4)
                        assert d1["bbox"] == pytest.approx(d2["bbox"], abs=1e-2)
        finally:
            ov_b4.close(timeout=5.0)
        assert ov_b4.is_closed()


class _GateControlledBackend(_SyntheticSharedTensorBackend):
    """Backend with explicit synchronization gates to deterministically test mid-inference races."""

    def __init__(self, max_batch: int = 4) -> None:
        super().__init__(max_batch=max_batch, delay_sec=0.0)
        self.entered_infer = threading.Event()
        self.allow_finish = threading.Event()
        self.allow_finish.set()

    def _infer_batch_impl(
        self,
        frames_bgr: List[np.ndarray],
        conf_thresholds: List[float],
        iou_thresholds: List[float],
        max_dets: List[int],
    ) -> List[List[Dict[str, Any]]]:
        self.entered_infer.set()
        assert self.allow_finish.wait(timeout=3.0), "Gate timeout in _GateControlledBackend"
        return super()._infer_batch_impl(frames_bgr, conf_thresholds, iou_thresholds, max_dets)


def test_scheduler_reconnect_while_inference_running_and_frame_seq_reuse() -> None:
    """Covers: (1) reconnect during active inference, (5) camera reuses frame_seq=1 after reconnect,
    and zero disruption to sibling cameras in the same batch.
    """
    backend = _GateControlledBackend(max_batch=4)
    backend.allow_finish.clear()
    scheduler = MicroBatchBackendScheduler(backend, max_batch_wait_ms=25.0, max_queue_size=16)
    try:
        with ThreadPoolExecutor(max_workers=3) as pool:
            # Submit frame_seq=1 for cam_reconnect (gen 0) and cam_healthy (gen 0) into the SAME batch
            f_old = pool.submit(
                scheduler.submit,
                BatchRequest(camera_id="cam_reconnect", frame_seq=1, frame_bgr=_make_tagged_frame(11)),
            )
            f_healthy = pool.submit(
                scheduler.submit,
                BatchRequest(camera_id="cam_healthy", frame_seq=1, frame_bgr=_make_tagged_frame(88)),
            )
            assert backend.entered_infer.wait(timeout=2.0)

            # Reconnect cam_reconnect WHILE inference is actively executing!
            new_gen = scheduler.reconnect_camera("cam_reconnect")
            assert new_gen == 1

            # Explicit submission with stale generation=0 MUST be rejected immediately
            stale_res = scheduler.submit(
                BatchRequest(
                    camera_id="cam_reconnect",
                    frame_seq=2,
                    frame_bgr=_make_tagged_frame(12),
                    camera_generation=0,
                )
            )
            assert stale_res.status == BackendStatus.CANCELLED
            assert stale_res.detections == ()

            # Submit fresh frame_seq=1 (reusing frame_seq=1!) for cam_reconnect under new generation=1
            f_new = pool.submit(
                scheduler.submit,
                BatchRequest(
                    camera_id="cam_reconnect",
                    frame_seq=1,
                    frame_bgr=_make_tagged_frame(99),
                    camera_generation=new_gen,
                ),
            )

            # Release the in-flight batch
            backend.allow_finish.set()
            r_old = f_old.result(timeout=3.0)
            r_healthy = f_healthy.result(timeout=3.0)
            r_new = f_new.result(timeout=3.0)

        # In-flight old session result MUST be invalidated with empty detections!
        assert r_old.status == BackendStatus.CANCELLED
        assert r_old.detections == ()
        assert r_old.camera_generation == 0

        # Sibling healthy camera in the exact same batch MUST succeed untouched!
        assert r_healthy.status == BackendStatus.OK
        assert r_healthy.detections[0]["bbox"][0] == pytest.approx(88.0)

        # Reused frame_seq=1 under generation=1 MUST succeed cleanly with new tag!
        assert r_new.status == BackendStatus.OK
        assert r_new.frame_seq == 1
        assert r_new.camera_generation == 1
        assert r_new.detections[0]["bbox"][0] == pytest.approx(99.0)

        metrics = scheduler.get_metrics()
        assert metrics["cancelled_inflight_count"] >= 1
        assert metrics["completed_ok"] == 2
    finally:
        backend.allow_finish.set()
        scheduler.shutdown(timeout=5.0)


def test_scheduler_cancel_mid_batch_isolates_sibling_camera() -> None:
    """Covers: (2) cancel_event / cancel_camera mid-batch invalidates only target camera."""
    backend = _GateControlledBackend(max_batch=4)
    backend.allow_finish.clear()
    scheduler = MicroBatchBackendScheduler(backend, max_batch_wait_ms=25.0)
    cancel_ev = threading.Event()
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            f_target = pool.submit(
                scheduler.submit,
                BatchRequest(
                    camera_id="cam_a",
                    frame_seq=10,
                    frame_bgr=_make_tagged_frame(41),
                    cancel_event=cancel_ev,
                ),
            )
            f_sibling = pool.submit(
                scheduler.submit,
                BatchRequest(camera_id="cam_b", frame_seq=10, frame_bgr=_make_tagged_frame(42)),
            )
            assert backend.entered_infer.wait(timeout=2.0)
            cancel_ev.set()
            backend.allow_finish.set()

            r_target = f_target.result(timeout=3.0)
            r_sibling = f_sibling.result(timeout=3.0)

        assert r_target.status == BackendStatus.CANCELLED
        assert r_target.detections == ()
        assert r_sibling.status == BackendStatus.OK
        assert r_sibling.detections[0]["bbox"][0] == pytest.approx(42.0)
    finally:
        backend.allow_finish.set()
        scheduler.shutdown(timeout=5.0)


def test_scheduler_bounded_queue_overload_policies_and_metrics() -> None:
    """Covers: (3) bounded queue overload under both reject_new and drop_oldest_per_camera."""
    # Policy A: reject_new
    b1 = _GateControlledBackend(max_batch=1)
    b1.allow_finish.clear()
    s1 = MicroBatchBackendScheduler(b1, max_batch_wait_ms=1.0, max_queue_size=2, overflow_policy="reject_new")
    try:
        pool = ThreadPoolExecutor(max_workers=5)
        # 1st enters inference, 2nd & 3rd fill queue (size=2), 4th overflows immediately!
        f1 = pool.submit(s1.submit, BatchRequest(camera_id="c1", frame_seq=1, frame_bgr=_make_tagged_frame(1)))
        assert b1.entered_infer.wait(timeout=2.0)
        f2 = pool.submit(s1.submit, BatchRequest(camera_id="c1", frame_seq=2, frame_bgr=_make_tagged_frame(2)))
        f3 = pool.submit(s1.submit, BatchRequest(camera_id="c1", frame_seq=3, frame_bgr=_make_tagged_frame(3)))
        time.sleep(0.03)
        r4 = s1.submit(BatchRequest(camera_id="c1", frame_seq=4, frame_bgr=_make_tagged_frame(4)))
        assert r4.status == BackendStatus.OVERFLOW

        b1.allow_finish.set()
        assert f1.result(timeout=3.0).status == BackendStatus.OK
        assert f2.result(timeout=3.0).status == BackendStatus.OK
        assert f3.result(timeout=3.0).status == BackendStatus.OK
        m1 = s1.get_metrics()
        assert m1["queue_overflow_count"] == 1
        assert m1["dropped_frames_count"] >= 1
        pool.shutdown(wait=True)
    finally:
        b1.allow_finish.set()
        s1.shutdown(timeout=5.0)

    # Policy B: drop_oldest_per_camera evicts oldest queued frame for same camera
    b2 = _GateControlledBackend(max_batch=1)
    b2.allow_finish.clear()
    s2 = MicroBatchBackendScheduler(
        b2, max_batch_wait_ms=1.0, max_queue_size=2, overflow_policy="drop_oldest_per_camera"
    )
    try:
        pool = ThreadPoolExecutor(max_workers=5)
        f1 = pool.submit(s2.submit, BatchRequest(camera_id="c1", frame_seq=1, frame_bgr=_make_tagged_frame(10)))
        assert b2.entered_infer.wait(timeout=2.0)
        f2 = pool.submit(s2.submit, BatchRequest(camera_id="c1", frame_seq=2, frame_bgr=_make_tagged_frame(20)))
        f3 = pool.submit(s2.submit, BatchRequest(camera_id="c2", frame_seq=1, frame_bgr=_make_tagged_frame(30)))
        time.sleep(0.03)
        # Submitting newer frame_seq=3 for c1 must evict c1#2 (NOT c2#1!)
        f4 = pool.submit(s2.submit, BatchRequest(camera_id="c1", frame_seq=3, frame_bgr=_make_tagged_frame(40)))
        r2_evicted = f2.result(timeout=2.0)
        assert r2_evicted.status == BackendStatus.OVERFLOW

        b2.allow_finish.set()
        assert f1.result(timeout=3.0).status == BackendStatus.OK
        assert f3.result(timeout=3.0).detections[0]["bbox"][0] == pytest.approx(30.0)
        assert f4.result(timeout=3.0).detections[0]["bbox"][0] == pytest.approx(40.0)
        assert s2.get_metrics()["queue_overflow_count"] == 1
        pool.shutdown(wait=True)
    finally:
        b2.allow_finish.set()
        s2.shutdown(timeout=5.0)


def test_scheduler_timeout_mid_inference_and_concurrent_shutdown() -> None:
    """Covers: (4) request timeout during active inference & (6) concurrent shutdown while processing."""
    backend = _GateControlledBackend(max_batch=2)
    backend.allow_finish.clear()
    scheduler = MicroBatchBackendScheduler(backend, max_batch_wait_ms=2.0)
    try:
        with ThreadPoolExecutor(max_workers=5) as pool:
            f_short = pool.submit(
                scheduler.submit,
                BatchRequest(
                    camera_id="cam_timeout",
                    frame_seq=1,
                    frame_bgr=_make_tagged_frame(55),
                    timeout_sec=0.04,
                ),
            )
            f_long = pool.submit(
                scheduler.submit,
                BatchRequest(
                    camera_id="cam_wait",
                    frame_seq=1,
                    frame_bgr=_make_tagged_frame(66),
                    timeout_sec=3.0,
                ),
            )
            assert backend.entered_infer.wait(timeout=2.0)
            # f_short times out WHILE inference is blocked
            r_short = f_short.result(timeout=2.0)
            assert r_short.status == BackendStatus.TIMEOUT
            assert r_short.detections == ()

            # Launch 3 concurrent shutdown calls while backend is STILL mid-inference
            def release_soon() -> None:
                time.sleep(0.05)
                backend.allow_finish.set()

            releaser = threading.Thread(target=release_soon)
            releaser.start()
            sd_futs = [pool.submit(scheduler.shutdown, 3.0) for _ in range(3)]
            for sf in sd_futs:
                sf.result(timeout=4.0)
            releaser.join(timeout=2.0)
            r_long = f_long.result(timeout=2.0)
            assert r_long.status in {BackendStatus.OK, BackendStatus.CANCELLED}

        m = scheduler.get_metrics()
        assert m["timeout_during_infer_count"] >= 1
        assert backend.released is True
    finally:
        backend.allow_finish.set()
        scheduler.shutdown(timeout=5.0)
