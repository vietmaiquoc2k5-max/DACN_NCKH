import hashlib
import threading
from types import SimpleNamespace

import pytest

import src.detector as detector_module
from src.detector import SharedFireSmokeDetector


class FakeYOLO:
    def __init__(self, names):
        self.names = names
        self.fused = False
        self.predict_calls = []

    def fuse(self):
        self.fused = True

    def predict(self, frame, **kwargs):
        self.predict_calls.append(kwargs)
        return []


def initialized_detector(active_path, active_model):
    detector = SharedFireSmokeDetector.__new__(SharedFireSmokeDetector)
    detector.requested_path = str(active_path)
    detector.resolved_path = str(active_path.resolve())
    detector.conf_threshold = 0.35
    detector.imgsz = 640
    detector.iou_threshold = 0.7
    detector.backend = "ultralytics_pt"
    detector.requested_device = "cpu"
    detector.expected_sha256 = None
    detector.expected_class_mapping = None
    detector.architecture = "YOLOv8n"
    detector.checkpoint_sha256 = hashlib.sha256(active_path.read_bytes()).hexdigest()
    detector.precision_fallback_reason = ""
    detector.has_cuda = False
    detector.device = "cpu"
    detector.use_half = False
    detector.device_label = "CPU"
    detector.model = active_model
    detector.model_loaded = True
    detector.error_message = ""
    detector.class_map = {0: "SMOKE", 1: "FIRE"}
    detector.infer_lock = threading.Lock()
    detector._model_reload_lock = threading.Lock()
    detector._scheduler_state_lock = threading.Lock()
    detector._batch_scheduler = None
    detector._closed = False
    detector._uses_onnx_cpu = False
    detector.model_generation = 1
    detector._inference_condition = threading.Condition()
    detector._inference_waiters = []
    detector.last_infer_ms = 0.0
    return detector


def test_failed_checkpoint_load_keeps_last_known_good_model(monkeypatch, tmp_path):
    active_path = tmp_path / "active.pt"
    active_path.write_bytes(b"active checkpoint")
    candidate_path = tmp_path / "candidate.pt"
    candidate_path.write_bytes(b"candidate checkpoint")
    active_model = FakeYOLO({0: "smoke", 1: "fire"})
    detector = initialized_detector(active_path, active_model)

    def fail_load(_path):
        raise RuntimeError("injected model load failure")

    monkeypatch.setattr(detector_module, "YOLO", fail_load)
    ok, message = detector.load_model(str(candidate_path))

    assert not ok
    assert "injected model load failure" in message
    assert detector.model is active_model
    assert detector.model_loaded
    assert detector.resolved_path == str(active_path.resolve())
    assert detector.requested_path == str(active_path)
    assert detector.checkpoint_sha256 == hashlib.sha256(active_path.read_bytes()).hexdigest()


def test_failed_hash_check_does_not_replace_active_model(monkeypatch, tmp_path):
    active_path = tmp_path / "active.pt"
    active_path.write_bytes(b"active checkpoint")
    candidate_path = tmp_path / "candidate.pt"
    candidate_path.write_bytes(b"candidate checkpoint")
    active_model = FakeYOLO({0: "smoke", 1: "fire"})
    detector = initialized_detector(active_path, active_model)
    detector.expected_sha256 = hashlib.sha256(active_path.read_bytes()).hexdigest()
    monkeypatch.setattr(detector_module, "YOLO", lambda _path: pytest.fail("must reject before loading"))

    ok, message = detector.load_model(str(candidate_path))

    assert not ok
    assert "SHA-256 mismatch" in message
    assert detector.model is active_model
    assert detector.resolved_path == str(active_path.resolve())


def test_successful_profile_load_records_hash_and_explicit_nms(monkeypatch, tmp_path):
    active_path = tmp_path / "active.pt"
    active_path.write_bytes(b"active checkpoint")
    replacement_path = tmp_path / "replacement.pt"
    replacement_path.write_bytes(b"replacement checkpoint")
    replacement = FakeYOLO({0: "smoke", 1: "fire"})
    detector = initialized_detector(active_path, FakeYOLO({0: "smoke", 1: "fire"}))
    detector.expected_sha256 = hashlib.sha256(replacement_path.read_bytes()).hexdigest()
    detector.expected_class_mapping = {0: "SMOKE", 1: "FIRE"}
    monkeypatch.setattr(detector_module, "YOLO", lambda _path: replacement)

    ok, _ = detector.load_model(str(replacement_path))

    assert ok
    assert detector.model is replacement
    assert detector.resolved_path == str(replacement_path.resolve())
    assert detector.checkpoint_sha256 == hashlib.sha256(replacement_path.read_bytes()).hexdigest()
    assert replacement.predict_calls[0]["iou"] == 0.7
