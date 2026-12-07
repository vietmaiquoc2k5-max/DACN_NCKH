"""Unit and integration tests for FireWatch V2 performance optimization."""

from pathlib import Path
import sys
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import SystemSettings, CameraConfig, resolve_effective_profile
from src.detector import SharedFireSmokeDetector
from src.onnx_cpu_model import OnnxCpuModel
from src.temporal_verifier import DetectionBox, TemporalVerifier
from src.camera_manager import CameraStreamWorker, MultiCameraManager


ONNX_MODEL = Path(
    r"D:\workspace\FIREWATCH_PRIVATE_ARCHIVE\firewatch-onnx-416-internal-v1\firewatch-best-416.onnx"
)


def test_resolve_effective_profile_and_legacy_aliases():
    prof = resolve_effective_profile("Low Resource", backend="ultralytics_pt")
    assert prof["profile_name"] == "CPU_ECO"
    assert prof["frame_skip"] == 3

    prof = resolve_effective_profile("High Performance", backend="ultralytics_pt")
    assert prof["profile_name"] == "GPU_REALTIME"
    assert prof["imgsz"] == 416

    prof = resolve_effective_profile("GPU_HIGH_ACCURACY", backend="onnx", fixed_input_size=416)
    assert prof["profile_name"] == "GPU_HIGH_ACCURACY"
    assert prof["imgsz"] == 416
    assert prof["imgsz_locked"] is True


@pytest.mark.skipif(not ONNX_MODEL.exists(), reason="ONNX model artifact not present")
def test_onnx_preprocess_parity_and_threads():
    import cv2

    model = OnnxCpuModel(
        ONNX_MODEL,
        intra_op_num_threads=4,
        inter_op_num_threads=1,
    )
    assert model.intra_op_num_threads == 4
    assert model.inter_op_num_threads == 1

    rng = np.random.default_rng(42)
    img = rng.integers(0, 256, size=(360, 640, 3), dtype=np.uint8)
    letterboxed = model._letterbox(image=img)
    blob = cv2.dnn.blobFromImage(letterboxed, scalefactor=1.0 / 255.0, swapRB=True, crop=False)
    ref = np.ascontiguousarray(letterboxed[:, :, ::-1].transpose(2, 0, 1))[None].astype(np.float32) / 255.0

    assert blob.shape == ref.shape
    assert float(np.max(np.abs(blob - ref))) < 1e-6

    # Verify predict accepts iou kwarg without TypeError
    results = model.predict(img, imgsz=416, conf=0.35, device="cpu", iou=0.45, verbose=False)
    assert isinstance(results, list) and len(results) == 1


@pytest.mark.skipif(not ONNX_MODEL.exists(), reason="ONNX model artifact not present")
def test_detector_fixed_input_size_and_video_test_imgsz(tmp_path):
    det = SharedFireSmokeDetector(
        model_path=str(ONNX_MODEL),
        backend="ultralytics_pt",
        device="cpu",
        imgsz=416,
        onnx_intra_op_threads=4,
    )
    assert det.get_fixed_input_size() == 416

    mgr = MultiCameraManager(
        model_path=str(ONNX_MODEL),
        detector=det,
        db_path=str(tmp_path / "test_onnx.db"),
        auto_assign_videos=False,
    )
    cid = mgr.add_camera(
        name="TestVideo",
        source=str(tmp_path / "missing.mp4"),
        source_type="VIDEO_TEST",
        camera_id="CAM-99",
        telegram_enabled=False,
    )
    # Fixed ONNX 416 must NOT be overridden to 832 on VIDEO_TEST
    assert mgr.workers[cid].inference_imgsz == 416

    # Snapshot exposes V2 latency percentiles and skip counters
    snap = mgr.workers[cid].get_snapshot()
    for key in (
        "latency_p50_ms",
        "latency_p95_ms",
        "lock_wait_ms",
        "is_displayed",
        "skips_sampling",
        "skips_rate_limit",
        "skips_busy",
        "skips_queue_overwrite",
        "skips_decode",
    ):
        assert key in snap


def test_set_displayed_cameras_toggles_worker_flag(tmp_path):
    det = SharedFireSmokeDetector(model_path=str(ROOT / "best.pt"), backend="ultralytics_pt", device="cpu")
    mgr = MultiCameraManager(
        model_path=str(ROOT / "best.pt"),
        detector=det,
        db_path=str(tmp_path / "test_disp.db"),
        auto_assign_videos=False,
    )
    mgr.set_displayed_cameras(["CAM-01", "CAM-02"])
    assert mgr.workers["CAM-01"].is_displayed is True
    assert mgr.workers["CAM-02"].is_displayed is True
    assert mgr.workers["CAM-03"].is_displayed is False


def test_temporal_verifier_timestamp_aware_opt_in():
    box = DetectionBox(
        cls_id=1,
        label="FIRE",
        confidence=0.8,
        xyxy=(10, 10, 50, 50),
        norm_xywh=(0.2, 0.2, 0.1, 0.1),
        track_id=1,
    )
    # Default mode (timestamp_aware=False) uses K/N frame window
    v_default = TemporalVerifier(window_size_n=8, confirm_frames_k=2, suspect_frames_k=1)
    r1 = v_default.update([box], tracks_assigned=True, timestamp_sec=0.0)
    r2 = v_default.update([box], tracks_assigned=True, timestamp_sec=100.0)
    assert r1["alert_level"] == "SUSPECT"
    assert r2["alert_level"] == "FIRE"

    # Opt-in timestamp_aware=True prunes stale timestamps beyond window_duration_sec
    v_ts = TemporalVerifier(
        window_size_n=8,
        confirm_frames_k=2,
        suspect_frames_k=1,
        timestamp_aware=True,
        window_duration_sec=1.5,
    )
    t1 = v_ts.update([box], tracks_assigned=True, timestamp_sec=0.0)
    t2 = v_ts.update([box], tracks_assigned=True, timestamp_sec=5.0)
    assert t1["active_hits"] == 1
    assert t2["active_hits"] == 1
    assert t2["alert_level"] == "SUSPECT"
    t3 = v_ts.update([box], tracks_assigned=True, timestamp_sec=5.4)
    assert t3["active_hits"] == 2
    assert t3["alert_level"] == "FIRE"
