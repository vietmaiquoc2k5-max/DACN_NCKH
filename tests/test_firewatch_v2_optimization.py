"""Portable unit, parity, multi-client, telemetry, and temporal tests for FireWatch V2.1."""

import os
from pathlib import Path
import sys
import time
from types import SimpleNamespace
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import SystemSettings, resolve_effective_profile
from src.detector import DetectionResult, InferenceStatus, SharedFireSmokeDetector
from src.onnx_cpu_model import OnnxCpuModel
from src.temporal_verifier import DetectionBox, TemporalVerifier
from src.camera_manager import MultiCameraManager


def _resolve_onnx_model_path() -> Path | None:
    env_val = os.environ.get("FIREWATCH_ONNX_MODEL_PATH", "").strip()
    candidates = [Path(env_val)] if env_val else []
    candidates.extend([
        ROOT / "firewatch-best-416.onnx",
        ROOT.parent / "FIREWATCH_PRIVATE_ARCHIVE" / "firewatch-onnx-416-internal-v1" / "firewatch-best-416.onnx",
    ])
    for cand in candidates:
        if cand and cand.is_file():
            return cand
    return None


ONNX_MODEL = _resolve_onnx_model_path()


def _make_mock_detector(*, backend: str = "pytorch", device: str = "cpu", has_cuda: bool = False, fixed_size: int | None = None):
    info = {
        "loaded": True,
        "path": "mock.pt",
        "names": {0: "SMOKE", 1: "FIRE"},
        "backend": backend,
        "device": device,
        "device_id": device,
        "has_cuda": has_cuda,
        "onnx_intra_op_threads": 4 if backend == "onnx-cpu" else None,
        "onnx_inter_op_threads": 1 if backend == "onnx-cpu" else None,
        "fixed_input_size": fixed_size,
    }
    ns = SimpleNamespace(
        model_loaded=True,
        reconfigure_calls=[],
        get_model_info=lambda: dict(info),
        get_fixed_input_size=lambda: fixed_size,
        detect_frame_result=lambda frame, **kw: DetectionResult(InferenceStatus.COMPLETED, [], 1.0, 0.25),
    )

    def _reconf(intra, inter=None):
        ns.reconfigure_calls.append((intra, inter))
        info["onnx_intra_op_threads"] = intra
        return True

    ns.reconfigure_onnx_threads = _reconf
    return ns


def test_unified_profile_schema_and_gpu_downgrade():
    prof = resolve_effective_profile("Low Resource", backend="pytorch", device="cpu", has_cuda=False)
    assert prof["requested_profile"] == "Low Resource"
    assert prof["effective_profile"] == "CPU_ECO"
    assert prof["effective_backend"] == "pytorch"
    assert prof["effective_device"] == "cpu"

    gpu_on_cpu = resolve_effective_profile("GPU_REALTIME", backend="pytorch", device="cpu", has_cuda=False)
    assert gpu_on_cpu["requested_profile"] == "GPU_REALTIME"
    assert gpu_on_cpu["effective_profile"] == "CPU_MAX_THROUGHPUT"
    assert gpu_on_cpu["effective_device"] == "cpu"
    assert gpu_on_cpu["warnings"]

    gpu_on_cuda = resolve_effective_profile("GPU_REALTIME", backend="pytorch", device="cuda:0", has_cuda=True)
    assert gpu_on_cuda["effective_profile"] == "GPU_REALTIME"
    assert gpu_on_cuda["effective_device"] == "cuda:0"
    assert gpu_on_cuda["imgsz"] == 416

    fixed = resolve_effective_profile("GPU_HIGH_ACCURACY", backend="onnx-cpu", device="cpu", has_cuda=False, fixed_input_size=416)
    assert fixed["effective_profile"] == "CPU_MAX_THROUGHPUT"
    assert fixed["imgsz"] == 416
    assert fixed["imgsz_locked"] is True


def test_profile_persistence_worker_fps_sync_and_video_test_policy(tmp_path):
    db_path = str(tmp_path / "persist.db")
    det = _make_mock_detector(backend="onnx-cpu", device="cpu", has_cuda=False, fixed_size=416)
    mgr = MultiCameraManager(model_path="mock.onnx", detector=det, db_path=db_path, auto_assign_videos=False)

    # Custom FPS override on CAM-02 must be preserved when applying a global profile
    mgr.update_camera_inference_fps("CAM-02", 7)
    mgr.apply_performance_preset("CPU_MAX_THROUGHPUT")
    assert mgr.effective_profile == "CPU_MAX_THROUGHPUT"
    assert mgr.workers["CAM-01"].config.inference_fps == 30
    assert mgr.workers["CAM-02"].config.inference_fps == 7
    assert det.reconfigure_calls[-1] == (8, None)

    # Fixed 416 ONNX is never overridden to 832 on VIDEO_TEST
    cid = mgr.add_camera(name="V", source=str(tmp_path / "v.mp4"), source_type="VIDEO_TEST", camera_id="CAM-90")
    assert mgr.workers[cid].inference_imgsz == 416

    # Restarting manager with same SQLite DB restores performance profile
    det2 = _make_mock_detector(backend="onnx-cpu", device="cpu", has_cuda=False, fixed_size=416)
    mgr2 = MultiCameraManager(model_path="mock.onnx", detector=det2, db_path=db_path, auto_assign_videos=False)
    assert mgr2.effective_profile == "CPU_MAX_THROUGHPUT"
    assert mgr2.settings.frame_skip == 1

    # PyTorch VIDEO_TEST respects high_res_video_test_demo flag
    det_pt = _make_mock_detector(backend="pytorch", device="cuda:0", has_cuda=True, fixed_size=None)
    mgr_pt = MultiCameraManager(model_path="mock.pt", detector=det_pt, db_path=str(tmp_path / "pt.db"), auto_assign_videos=False)
    cid_pt = mgr_pt.add_camera(name="VP", source=str(tmp_path / "v.mp4"), source_type="VIDEO_TEST", camera_id="CAM-91")
    mgr_pt.settings.imgsz = 416
    mgr_pt.settings.high_res_video_test_demo = True
    assert mgr_pt.workers[cid_pt].inference_imgsz == 832
    mgr_pt.settings.high_res_video_test_demo = False
    assert mgr_pt.workers[cid_pt].inference_imgsz == 416


def test_multiclient_display_visibility_and_ttl(tmp_path):
    det = _make_mock_detector()
    mgr = MultiCameraManager(model_path="mock.pt", detector=det, db_path=str(tmp_path / "disp.db"), auto_assign_videos=False)

    # Client A watches CAM-01, Client B watches CAM-02 -> union keeps both displayed
    mgr.set_displayed_cameras(["CAM-01"], client_id="clientA", ttl_sec=30.0)
    mgr.set_displayed_cameras(["CAM-02"], client_id="clientB", ttl_sec=30.0)
    assert mgr.workers["CAM-01"].is_displayed is True
    assert mgr.workers["CAM-02"].is_displayed is True
    assert mgr.workers["CAM-03"].is_displayed is False

    # Client A disconnects -> CAM-02 stays displayed for Client B
    mgr.clear_display_client("clientA")
    assert mgr.workers["CAM-01"].is_displayed is False
    assert mgr.workers["CAM-02"].is_displayed is True

    # Simulate stale Client B TTL expiry
    with mgr._display_clients_lock:
        cams, _ = mgr._display_clients["clientB"]
        mgr._display_clients["clientB"] = (cams, time.monotonic() - 60.0)
    mgr.set_displayed_cameras(["CAM-03"], client_id="clientC", ttl_sec=5.0)
    assert mgr.workers["CAM-02"].is_displayed is False
    assert mgr.workers["CAM-03"].is_displayed is True


def test_frame_ownership_draw_annotations_non_mutating():
    frame = np.zeros((120, 160, 3), dtype=np.uint8)
    original = frame.copy()
    box = DetectionBox(cls_id=1, label="FIRE", confidence=0.9, xyxy=(10, 10, 50, 50), norm_xywh=(0.2, 0.2, 0.25, 0.33), track_id=1)
    out = SharedFireSmokeDetector.draw_annotations(
        frame=frame,
        boxes=[box],
        cam_name="CAM-01",
        alert_level="FIRE",
        fps=30.0,
        inplace=False,
    )
    assert np.array_equal(frame, original)
    assert not np.array_equal(out, original)


def test_telemetry_snapshot_fields_and_detection_result_lock_wait(tmp_path):
    det = _make_mock_detector()
    mgr = MultiCameraManager(model_path="mock.pt", detector=det, db_path=str(tmp_path / "tel.db"), auto_assign_videos=False)
    snap = mgr.workers["CAM-01"].get_snapshot()
    for key in (
        "latency_p50_ms",
        "latency_p95_ms",
        "latency_sampling_method",
        "lock_wait_ms",
        "is_displayed",
        "effective_imgsz",
        "skips_sampling",
        "skips_rate_limit",
        "skips_busy",
        "skips_queue_overwrite",
        "skips_decode",
        "normal_eof_loops",
    ):
        assert key in snap
    assert snap["latency_sampling_method"] == "completed_inference_rolling_deque_120"

    res = DetectionResult(InferenceStatus.COMPLETED, [], 2.5, lock_wait_ms=1.75)
    assert res.lock_wait_ms == 1.75


def test_temporal_verifier_timestamp_aware_edge_cases():
    box1 = DetectionBox(cls_id=1, label="FIRE", confidence=0.85, xyxy=(10, 10, 50, 50), norm_xywh=(0.2, 0.2, 0.1, 0.1), track_id=1)
    box2 = DetectionBox(cls_id=0, label="SMOKE", confidence=0.75, xyxy=(100, 100, 140, 140), norm_xywh=(0.6, 0.6, 0.1, 0.1), track_id=2)

    # Legacy K/N equivalence when timestamp_aware=False
    v_legacy = TemporalVerifier(window_size_n=8, confirm_frames_k=2, suspect_frames_k=1, timestamp_aware=False)
    assert v_legacy.update([box1], tracks_assigned=True, timestamp_sec=0.0)["alert_level"] == "SUSPECT"
    assert v_legacy.update([box1], tracks_assigned=True, timestamp_sec=500.0)["alert_level"] == "FIRE"

    # Experimental timestamp_aware=True edge cases
    v_ts = TemporalVerifier(
        window_size_n=8,
        confirm_frames_k=2,
        suspect_frames_k=1,
        timestamp_aware=True,
        window_duration_sec=1.5,
    )
    # Duplicate & out-of-order timestamps + multiple tracks
    r1 = v_ts.update([box1, box2], tracks_assigned=True, timestamp_sec=10.0)
    assert r1["active_hits"] == 1
    r_dup = v_ts.update([box1], tracks_assigned=True, timestamp_sec=10.0)
    assert r_dup["active_hits"] == 2
    assert len(v_ts.tracks[1].seen_frames) <= 8

    # Long gap expires old hits
    r_gap = v_ts.update([box1], tracks_assigned=True, timestamp_sec=20.0)
    assert r_gap["active_hits"] == 1
    assert r_gap["alert_level"] == "SUSPECT"

    # Out-of-order older timestamp does not crash
    r_ooo = v_ts.update([box1], tracks_assigned=True, timestamp_sec=19.8)
    assert r_ooo["active_hits"] == 2

    # Reconnect resets state cleanly
    v_ts.reset()
    assert len(v_ts.tracks) == 0


@pytest.mark.skipif(ONNX_MODEL is None, reason="ONNX model not provided via FIREWATCH_ONNX_MODEL_PATH or local path")
def test_onnx_full_output_parity_and_nms_semantics():
    import cv2
    import torch
    from ultralytics.utils.nms import non_max_suppression

    model = OnnxCpuModel(ONNX_MODEL, intra_op_num_threads=4, inter_op_num_threads=1)
    assert model.intra_op_num_threads == 4

    # 1. Empty / synthetic noise image + synthetic fire-colored pattern
    rng = np.random.default_rng(42)
    img_noise = rng.integers(0, 256, size=(360, 640, 3), dtype=np.uint8)
    img_fire = np.zeros((360, 640, 3), dtype=np.uint8)
    cv2.rectangle(img_fire, (200, 120), (340, 260), (0, 140, 255), -1)

    for img in (img_noise, img_fire):
        letterboxed = model._letterbox(image=img)
        blob_cv = cv2.dnn.blobFromImage(letterboxed, scalefactor=1.0 / 255.0, swapRB=True, crop=False)
        blob_np = np.ascontiguousarray(letterboxed[:, :, ::-1].transpose(2, 0, 1))[None].astype(np.float32) / 255.0
        assert float(np.max(np.abs(blob_cv - blob_np))) < 1e-6

        raw_cv = model._session.run(["predictions"], {"images": blob_cv})[0]
        raw_np = model._session.run(["predictions"], {"images": blob_np})[0]
        # Coords are in [0, 416] pixel scale (~5e-4 px max float32 rounding diff); class probs in [0, 1] (< 1e-5)
        assert float(np.max(np.abs(raw_cv[:, :4, :] - raw_np[:, :4, :]))) < 1e-3
        assert float(np.max(np.abs(raw_cv[:, 4:, :] - raw_np[:, 4:, :]))) < 1e-5

        nms_cv = non_max_suppression(torch.from_numpy(raw_cv), conf_thres=0.35, iou_thres=0.7, nc=2, max_det=25)[0]
        nms_np = non_max_suppression(torch.from_numpy(raw_np), conf_thres=0.35, iou_thres=0.7, nc=2, max_det=25)[0]
        assert nms_cv.shape == nms_np.shape
        if len(nms_cv):
            assert torch.allclose(nms_cv, nms_np, atol=1e-3)

    # 2. Overlapping synthetic prediction tensor: verify iou=0.7 (old implicit) vs iou=0.45 (configured)
    pred = torch.zeros((1, 6, 3549), dtype=torch.float32)
    # Two overlapping FIRE (cls 1 -> row 5) boxes with IoU ~0.55
    pred[0, :4, 0] = torch.tensor([100.0, 100.0, 60.0, 60.0])
    pred[0, 5, 0] = 0.90
    pred[0, :4, 1] = torch.tensor([112.0, 100.0, 60.0, 60.0])
    pred[0, 5, 1] = 0.80
    out_07 = non_max_suppression(pred.clone(), conf_thres=0.35, iou_thres=0.7, nc=2, max_det=25)[0]
    out_45 = non_max_suppression(pred.clone(), conf_thres=0.35, iou_thres=0.45, nc=2, max_det=25)[0]
    assert len(out_07) == 2
    assert len(out_45) == 1
