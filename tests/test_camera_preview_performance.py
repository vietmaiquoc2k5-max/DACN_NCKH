import threading
import time

import numpy as np

from src.camera_manager import MultiCameraManager, prepare_display_frame
from src.config import CameraConfig
from src.temporal_verifier import DetectionBox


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
