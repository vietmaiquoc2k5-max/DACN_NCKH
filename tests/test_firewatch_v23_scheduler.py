"""Request lifecycle and isolation tests for the CUDA scheduler with a fake model."""

from concurrent.futures import ThreadPoolExecutor
from threading import Event
import time
from types import SimpleNamespace

import numpy as np
import pytest

from src.camera_manager import MultiCameraManager
from src.detector import DetectionResult, GpuMicroBatchScheduler, InferenceStatus, SharedFireSmokeDetector


FRAME = np.zeros((8, 8, 3), dtype=np.uint8)


def completed(frames):
    return [DetectionResult(InferenceStatus.COMPLETED, [], float(frame[0, 0, 0])) for frame in frames]


def submit(scheduler, camera, frame_id=1):
    return scheduler.submit(
        cam_id=camera, frame_id=frame_id, frame=np.full_like(FRAME, frame_id),
        conf_threshold=0.35, imgsz=640,
    )


def test_batch_exception_keeps_worker_live():
    class Model:
        calls = 0

        def detect_batch_result(self, frames, **kwargs):
            self.calls += 1
            if self.calls == 1:
                raise RuntimeError("injected batch failure")
            return completed(frames)

    scheduler = GpuMicroBatchScheduler(Model(), max_wait_ms=0)
    try:
        failure = submit(scheduler, "A")
        assert scheduler._thread.is_alive()
        assert failure.status.value == "FAILED"
        assert submit(scheduler, "A").status is InferenceStatus.COMPLETED
    finally:
        scheduler.stop()


def test_result_count_mismatch_fails_entire_batch():
    class Model:
        def detect_batch_result(self, frames, **kwargs):
            return completed(frames)[:-1]

    scheduler = GpuMicroBatchScheduler(Model(), max_wait_ms=0)
    try:
        assert submit(scheduler, "A").status.value == "FAILED"
        assert scheduler._thread.is_alive()
    finally:
        scheduler.stop()


def test_nine_cameras_keep_frame_mapping_and_make_progress():
    class Model:
        def detect_batch_result(self, frames, **kwargs):
            return completed(frames)

    scheduler = GpuMicroBatchScheduler(Model())
    try:
        with ThreadPoolExecutor(max_workers=9) as pool:
            for _ in range(8):
                futures = [pool.submit(submit, scheduler, str(i), i) for i in range(1, 10)]
                results = [future.result(timeout=3) for future in futures]
                assert [result.inference_ms for result in results] == list(range(1, 10))
                assert [result.frame_id for result in results] == list(range(1, 10))
                assert all(result.status is InferenceStatus.COMPLETED for result in results)
    finally:
        scheduler.stop()


@pytest.fixture
def blocked_model():
    started, release = Event(), Event()

    class Model:
        seen = []

        def detect_batch_result(self, frames, **kwargs):
            self.seen.extend(int(frame[0, 0, 0]) for frame in frames)
            started.set()
            assert release.wait(3)
            return completed(frames)

    return Model(), started, release


def test_pending_deadline_prevents_inference_and_inflight_is_timed_out(blocked_model):
    model, started, release = blocked_model
    scheduler = GpuMicroBatchScheduler(model, max_wait_ms=0, request_timeout=0.15)
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            a = pool.submit(submit, scheduler, "A", 1)
            assert started.wait(1)
            b = pool.submit(submit, scheduler, "B", 2)
            assert a.result(timeout=1).status is InferenceStatus.TIMED_OUT
            assert b.result(timeout=1).status is InferenceStatus.TIMED_OUT
            assert scheduler.snapshot()["queue_depth"] == 0
            assert scheduler.snapshot()["stalled"]
            release.set()
        assert scheduler.stop()
        assert model.seen == [1]
    finally:
        release.set()
        scheduler.stop()


def test_queue_bound_supersession_cancellation_and_shutdown(blocked_model):
    model, started, release = blocked_model
    scheduler = GpuMicroBatchScheduler(model, max_wait_ms=0, queue_capacity=1)
    try:
        with ThreadPoolExecutor(max_workers=4) as pool:
            active = pool.submit(submit, scheduler, "A", 1)
            assert started.wait(1)
            pending = pool.submit(submit, scheduler, "B", 2)
            with scheduler._cond:
                assert scheduler._cond.wait_for(lambda: scheduler.snapshot()["queue_depth"] == 1, 1)
            assert submit(scheduler, "C", 3).status is InferenceStatus.BUSY
            latest = pool.submit(submit, scheduler, "B", 4)
            assert pending.result(timeout=1).status is InferenceStatus.SUPERSEDED
            scheduler.cancel_camera("B")
            assert latest.result(timeout=1).status is InferenceStatus.CANCELLED
            assert not scheduler.stop(timeout=0)
            assert active.result(timeout=1).status is InferenceStatus.CANCELLED
            release.set()
            assert scheduler.stop()
        assert model.seen == [1]
    finally:
        release.set()
        scheduler.stop()



def test_model_reload_discards_active_generation(monkeypatch, blocked_model):
    model, started, release = blocked_model
    detector = SharedFireSmokeDetector(model_path="no-checkpoint-for-fixture.pt", device="cpu")
    detector.device = "cuda:0"
    detector.model_loaded = True
    monkeypatch.setattr(detector, "_detect_scheduled_batch", lambda packets: model.detect_batch_result([p.frame for p in packets]))
    monkeypatch.setattr(detector, "_load_model", lambda _: (True, "fixture loaded"))
    scheduler = GpuMicroBatchScheduler(detector, max_wait_ms=0)
    detector._batch_scheduler = scheduler
    try:
        with ThreadPoolExecutor() as pool:
            old = pool.submit(detector.submit_frame_result, FRAME, cam_id="A", frame_id=1)
            assert started.wait(1)
            assert detector.load_model("replacement.pt")[0]
            assert old.result(timeout=1).status is InferenceStatus.CANCELLED
            release.set()
            new = detector.submit_frame_result(FRAME, cam_id="A", frame_id=2)
            assert (new.status, new.frame_id, new.model_generation) == (InferenceStatus.COMPLETED, 2, 1)
    finally:
        release.set()
        assert detector.close()


def wait_until(predicate, timeout=4.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.02)
    return False


def test_camera_health_reports_stall_and_suppresses_stale_labels(tmp_path):
    detector = SimpleNamespace(model_loaded=True, get_model_info=lambda: {"loaded": True, "path": "fixture.pt", "device": "cpu", "names": {}})
    manager = MultiCameraManager(detector=detector, db_path=str(tmp_path / "health.db"), auto_assign_videos=False)
    try:
        worker = manager.workers["CAM-01"]
        with worker.lock:
            worker.status = "CONNECTED"
            worker.lifecycle_state = "RUNNING"
            worker.latest_capture_monotonic = time.monotonic()
            worker._connected_at = time.monotonic() - 8
            worker.alert_level = "FIRE"
        worker.record_displayed_frame("client-a", 5)
        worker.record_displayed_frame("client-b", 5)
        worker.record_displayed_frame("client-b", 6)
        snapshot = worker.get_snapshot()
        assert snapshot["displayed_frames"] == 2
        assert snapshot["capture_healthy"]
        assert snapshot["ai_health"] == "AI_STALLED"
        assert snapshot["alert_level"] == "UNKNOWN"
        assert snapshot["actual_inference_fps"] is None
        assert manager.get_system_metrics()["overall_level"] == "UNKNOWN"
        detector.model_loaded = False
        assert worker.get_snapshot()["ai_health"] == "MODEL_UNAVAILABLE"
    finally:
        manager.close()


def test_nine_camera_workers_hidden_capture_and_reconnect(monkeypatch, tmp_path):
    monkeypatch.setenv("FIREWATCH_RTSP_HOSTS", "127.0.0.1")

    class Capture:
        def isOpened(self):
            return True

        def read(self):
            time.sleep(0.018)
            return True, FRAME

        def release(self):
            pass

    class Model:
        model_loaded = True
        model_generation = 1

        def get_model_info(self):
            return {"loaded": True, "path": "fixture.pt", "names": {}, "backend": "pytorch", "device": "cuda:0", "has_cuda": True}

        def uses_gpu_micro_batch(self):
            return True

        def detect_batch_result(self, frames, **kwargs):
            return completed(frames)

        def submit_frame_result(self, frame, **kwargs):
            return self.scheduler.submit(frame=frame, generation=self.model_generation, **kwargs)

        def cancel_camera_inference(self, cam_id):
            self.scheduler.cancel_camera(cam_id)

        def close(self):
            self.scheduler.stop()

    monkeypatch.setattr("src.camera_manager.open_opencv_capture", lambda **kwargs: (Capture(), False, None))
    model = Model()
    model.scheduler = GpuMicroBatchScheduler(model)
    manager = MultiCameraManager(detector=model, db_path=str(tmp_path / "nine.db"), auto_assign_videos=False)
    try:
        ids = [manager.add_camera(f"camera {i}", f"rtsp://127.0.0.1/cam{i}", "IP_CAMERA",
                                  camera_id=f"CAM-{i+10}") for i in range(9)]
        manager.set_displayed_cameras(ids[:1], client_id="client-a")
        manager.set_displayed_cameras(ids[1:2], client_id="client-b")
        manager.start_monitoring(ids)
        assert wait_until(lambda: all(manager.workers[c].get_snapshot()["processed_frames"] >= 3 for c in ids))
        baseline = {c: manager.workers[c].get_snapshot() for c in ids}
        for cam in ids[2:]:
            assert baseline[cam]["is_displayed"] is False
            assert baseline[cam]["inference_worker_alive"]
        manager.reconnect_camera(ids[0])
        assert wait_until(lambda: manager.workers[ids[0]].get_snapshot()["processed_frames"] >= 2)
        assert manager.workers[ids[0]].get_snapshot()["capture_generation"] > baseline[ids[0]]["capture_generation"]
        assert all(manager.workers[c].get_snapshot()["processed_frames"] > baseline[c]["processed_frames"] for c in ids[1:])
    finally:
        manager.close()
