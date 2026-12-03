import hashlib
import importlib
import sys
from types import SimpleNamespace

import numpy as np

from src.detector import InferenceStatus, SharedFireSmokeDetector


class TestSession:
    __test__ = False

    def __init__(self, payload, *, sess_options, providers):
        assert payload == b"firewatch-onnx-test"
        assert providers == ["CPUExecutionProvider"]
        self._fallback_allowed = True

    def disable_fallback(self):
        self._fallback_allowed = False

    def get_providers(self):
        return ["CPUExecutionProvider"]

    def get_inputs(self):
        return [SimpleNamespace(name="images", shape=[1, 3, 416, 416])]

    def get_outputs(self):
        return [SimpleNamespace(name="predictions", shape=[1, 6, 3549])]

    def run(self, output_names, inputs):
        assert not self._fallback_allowed
        assert output_names == ["predictions"]
        assert inputs["images"].shape == (1, 3, 416, 416)
        return [np.zeros((1, 6, 3549), dtype=np.float32)]


def test_explicit_onnx_checkpoint_uses_only_cpu_provider(tmp_path, monkeypatch):
    adapter = importlib.import_module("src.onnx_cpu_model")
    path = tmp_path / "test.onnx"
    data = b"firewatch-onnx-test"
    path.write_bytes(data)
    monkeypatch.setattr(adapter, "VERIFIED_EXPORT_SHA256", hashlib.sha256(data).hexdigest())
    monkeypatch.setattr(adapter, "VERIFIED_EXPORT_SIZE", len(data))
    monkeypatch.setitem(
        sys.modules,
        "onnxruntime",
        SimpleNamespace(SessionOptions=SimpleNamespace, InferenceSession=TestSession),
    )
    detector = SharedFireSmokeDetector(model_path=str(path))
    info = detector.get_model_info()

    assert info["loaded"] is True
    assert info["backend"] == "onnx-cpu"
    assert detector.device == "cpu"
    assert info["names"] == {0: "SMOKE", 1: "FIRE"}
    outcome = detector.detect_frame_result(np.zeros((128, 160, 3), dtype=np.uint8))
    assert outcome.status is InferenceStatus.COMPLETED
    assert outcome.detections == []


def test_never_falls_back_when_onnx_bytes_are_unverified(tmp_path, monkeypatch):
    path = tmp_path / "unverified.onnx"
    path.write_bytes(b"an unverified engine")

    def reject_native(*args, **kwargs):
        raise AssertionError("Native detector should never load after explicit ONNX selection")

    monkeypatch.setattr("src.detector.YOLO", reject_native)
    detector = SharedFireSmokeDetector(model_path=str(path))
    info = detector.get_model_info()

    assert info["loaded"] is False
    assert info["backend"] == "onnx-cpu"
    assert "SHA-256" in info["error"]
    assert detector.detect_frame_result(np.zeros((320, 320, 3), dtype=np.uint8)).status is InferenceStatus.UNAVAILABLE
