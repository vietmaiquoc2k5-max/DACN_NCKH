import threading
import time
from unittest.mock import Mock

import numpy as np
import pytest
from src.ui_state import preview_send_fps

from src.camera_manager import (CameraStreamWorker, FramePacket, InferenceStatus,
                                MultiCameraManager, focused_camera_id, prepare_display_frame)
from src.config import CameraConfig, SystemSettings
from src.temporal_verifier import DetectionBox


def test_preview_rate_counts_distinct_images_and_resets_on_reconnect():
    history = {}
    snap = dict(cam_id="CAM-01", capture_generation=1, jpeg_b64="jpg", display_frame_id=1)
    assert preview_send_fps(history, snap, 0) is None
    assert preview_send_fps(history, snap, .025) is None
    snap["display_frame_id"] = 2
    assert preview_send_fps(history, snap, .05) == 20
    snap["capture_generation"] = 2
    assert preview_send_fps(history, snap, .1) is None


def test_webcam_preview_budget_ignores_stopped_tiles():
    workers = {"a": Mock(running=True), "b": Mock(running=False)}
    workers["a"].config.source_type = "WEBCAM"
    assert focused_camera_id(workers, workers) == "a"
    workers["a"].config.source_type = "DROIDCAM"
    assert focused_camera_id(workers, workers) == "a"
    workers["b"].running = True
    assert focused_camera_id(workers, workers) is None
    workers["a"].config.source_type = "VIDEO_TEST"
    assert focused_camera_id(workers, ["a"]) is None


def test_three_camera_grid_keeps_ai_resolution_and_restores_focus(monkeypatch):
    import src.camera_manager as cm

    manager = MultiCameraManager.__new__(MultiCameraManager)
    settings = SystemSettings(capture_width=800, display_width=960, display_fps_cap=8)
    manager.workers = {}
    for index in range(3):
        cid = f"CAM-0{index + 1}"
        config = CameraConfig(cam_id=cid, name=cid, source=str(index), source_type="WEBCAM")
        worker = CameraStreamWorker(config, Mock(), Mock(), settings)
        worker.running = True
        manager.workers[cid] = worker
    manager._apply_preview_visibility(set(manager.workers))
    source = np.zeros((540, 960, 3), np.uint8)
    clock = Mock(wraps=time)
    monkeypatch.setattr(cm, "time", clock)
    for worker in manager.workers.values():
        assert worker.grid_preview and not worker.focused_preview
        cap = Mock()
        clock.perf_counter.side_effect = lambda: 100 + worker.frame_count / 30

        def read():
            if worker.frame_count >= 30:
                worker.running = False
            return True, source

        cap.read.side_effect = read
        monkeypatch.setattr(cm, "open_opencv_capture", lambda **kw: (cap, False, ""))
        encode = Mock(return_value="jpeg")
        monkeypatch.setattr(cm, "encode_bgr_to_jpeg_b64", encode)
        worker._run_loop()
        assert encode.call_count == 8, worker.error_detail
        assert encode.call_args.args[0].shape == (360, 640, 3)
        assert encode.call_args.kwargs["quality"] == 75
        assert worker.latest_raw_bgr.shape == (450, 800, 3)

    worker.running = True
    manager._apply_preview_visibility(set(manager.workers))
    assert worker.focused_preview and not worker.grid_preview


@pytest.mark.parametrize("source", ["WEBCAM", "DROIDCAM"])
def test_webcam_preview_30hz_capture_with_slower_ai(monkeypatch, source):
    import src.camera_manager as cm
    config = CameraConfig(cam_id="CAM-02", name="Test", source="0", source_type=source)
    worker = CameraStreamWorker(config, Mock(), Mock(), SystemSettings(display_fps_cap=8))
    worker.running = worker.focused_preview = True
    cap = Mock()
    frames = []
    clock = Mock(wraps=time)
    clock.perf_counter.side_effect = lambda: 100 + worker.frame_count / 30
    monkeypatch.setattr(cm, "time", clock)
    monkeypatch.setattr(cm, "open_opencv_capture", lambda **kw: (cap, False, ""))

    def read():
        i = worker.frame_count
        if i == 60:
            worker.running = False
        if i >= 30 and i % 6 == 0:
            worker._annotated_packet = FramePacket(np.zeros((120, 160, 3), np.uint8),
                                                   i, time.monotonic())
            worker._result_generation = worker._inference_generation()
            worker._last_inference_status = InferenceStatus.COMPLETED
        worker.last_boxes = [] if i < 30 else [DetectionBox(
            cls_id=0, label="FIRE", confidence=.9, xyxy=(1, 1, 20, 20),
            norm_xywh=(.1, .1, .1, .1))]
        return True, np.full((120, 160, 3), i + 1, np.uint8)

    cap.read.side_effect = read
    def encode(frame, quality):
        frames.append((worker.frame_count, int(frame[-1, -1, 0])))
        return "jpeg"

    monkeypatch.setattr(cm, "encode_bgr_to_jpeg_b64", encode)
    worker._run_loop()
    assert worker.frame_count == 60, worker.error_detail
    preview = [(i, pixel) for i, pixel in frames if i <= 30]
    assert 19 <= len(preview) <= 21
    assert all(i == pixel for i, pixel in preview)
    overlays = [pixel for i, pixel in frames if i > 30]
    assert overlays == [0] * 5


def test_portrait_preview_keeps_source_detail_and_scales_ai_boxes():
    source = np.zeros((1024, 576, 3), dtype=np.uint8)
    box = DetectionBox(
        cls_id=0,
        label="FIRE",
        confidence=0.9,
        xyxy=(10, 20, 100, 200),
        norm_xywh=(0.2, 0.3, 0.4, 0.5),
    )

    display, display_boxes = prepare_display_frame(
        source,
        inference_shape=(480, 270),
        boxes=[box],
        max_side=960,
    )

    assert display.shape[:2] == (960, 540)
    assert display_boxes[0].xyxy == (20, 40, 200, 400)
    assert box.xyxy == (10, 20, 100, 200)


def test_camera_config_persistence_does_not_block_connect_action():
    manager = object.__new__(MultiCameraManager)
    entered = threading.Event()
    release = threading.Event()
    persisted = []

    def blocked_persist(config):
        persisted.append(config)
        entered.set()
        release.wait(timeout=1.0)
        return True

    manager._persist_camera_config = blocked_persist
    config = CameraConfig(
        cam_id="CAM-01",
        name="Test",
        source="video.mp4",
        exclusion_zones=[(0.1, 0.1, 0.2, 0.2)],
    )

    started = time.perf_counter()
    try:
        manager._persist_camera_configs_async([config])
        assert time.perf_counter() - started < 0.5
        assert entered.wait(timeout=1.0)
        assert persisted[0] is not config
        assert persisted[0].exclusion_zones == config.exclusion_zones
    finally:
        release.set()
