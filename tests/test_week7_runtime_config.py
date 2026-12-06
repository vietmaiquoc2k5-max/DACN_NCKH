import hashlib
import json

import pytest

from src.config import SystemSettings
from src.camera_manager import MultiCameraManager
from src.runtime_config import RuntimeConfigError, RuntimeInferenceConfig, load_runtime_config


def write_profile(tmp_path, **overrides):
    checkpoint = tmp_path / "checkpoint.pt"
    checkpoint.write_bytes(b"checkpoint fixture")
    profile = {
        "schema_version": "firewatch.runtime-config/v1",
        "model": {
            "checkpoint_path": str(checkpoint),
            "sha256": hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
            "architecture": "YOLOv8n",
            "class_mapping": {"0": "SMOKE", "1": "FIRE"},
        },
        "inference": {
            "backend": "ultralytics_pt",
            "device": "cpu",
            "image_size": 640,
            "confidence_threshold": 0.35,
            "nms_iou_threshold": 0.7,
        },
        "operating_point": {
            "version": "test-provisional-v1",
            "status": "PROVISIONAL",
            "window_n": 8,
            "confirm_k": 3,
            "feature_threshold": 0.02,
            "cooldown_sec": 5.0,
            "event_gap_sec": 2.0,
        },
    }
    for section, values in overrides.items():
        profile[section].update(values)
    path = tmp_path / "runtime.json"
    path.write_text(json.dumps(profile), encoding="utf-8")
    return path, checkpoint, profile


def test_external_runtime_profile_is_hash_bound_and_applies_provisional_settings(tmp_path):
    path, checkpoint, _ = write_profile(tmp_path)

    config = load_runtime_config(str(path))
    settings = SystemSettings()
    config.apply_to(settings)

    assert config.checkpoint_path == checkpoint
    assert config.backend == "ultralytics_pt"
    assert config.device == "cpu"
    assert settings.model_path == str(checkpoint)
    assert settings.checkpoint_sha256 == config.checkpoint_sha256
    assert settings.imgsz == 640
    assert settings.iou_threshold == 0.7
    assert settings.window_size_n == 8
    assert settings.confirm_frames_k == 3
    assert settings.operating_point_status == "PROVISIONAL"
    assert settings.event_gap_sec == 2.0


def test_manager_loads_opt_in_profile_and_exposes_provisional_status(monkeypatch, tmp_path):
    path, checkpoint, _ = write_profile(tmp_path)
    monkeypatch.setenv("FIREWATCH_RUNTIME_CONFIG", str(path))
    detector = type(
        "StubDetector",
        (),
        {"get_model_info": lambda self: {"loaded": False, "error": "not loaded", "path": "", "names": {}}},
    )()
    manager = MultiCameraManager(
        db_path=str(tmp_path / "events.sqlite"),
        model_path="best.pt",
        auto_assign_videos=False,
        detector=detector,
    )
    try:
        metrics = manager.get_system_metrics([])
        assert manager.settings.model_path == str(checkpoint)
        assert metrics["operating_point_status"] == "PROVISIONAL"
        assert metrics["operating_point"]["confirm_k"] == 3
        assert metrics["operating_point"]["event_gap_sec"] == 2.0
    finally:
        manager.close()


def test_missing_explicit_profile_and_missing_checkpoint_fail_without_fallback(tmp_path):
    with pytest.raises(FileNotFoundError):
        RuntimeInferenceConfig.from_file(str(tmp_path / "missing-profile.json"))

    path, checkpoint, profile = write_profile(tmp_path)
    checkpoint.unlink()
    with pytest.raises(FileNotFoundError, match="Configured checkpoint does not exist"):
        RuntimeInferenceConfig.from_file(str(path))


def test_checkpoint_hash_mismatch_is_rejected(tmp_path):
    path, _, _ = write_profile(tmp_path, model={"sha256": "0" * 64})

    with pytest.raises(RuntimeConfigError, match="SHA-256 mismatch"):
        RuntimeInferenceConfig.from_file(str(path))


@pytest.mark.parametrize(
    "section,values,error",
    [
        ("inference", {"backend": "onnxruntime"}, "not implemented"),
        ("inference", {"device": "cuda:invalid"}, "Runtime device"),
        ("model", {"class_mapping": {"0": "FIRE", "1": "SMOKE"}}, "class mapping"),
        ("operating_point", {"status": "LOCKED"}, "cannot promote"),
        ("operating_point", {"confirm_k": 9}, "confirm_k"),
    ],
)
def test_unsupported_or_incompatible_profile_is_rejected(tmp_path, section, values, error):
    path, _, _ = write_profile(tmp_path, **{section: values})

    with pytest.raises(RuntimeConfigError, match=error):
        RuntimeInferenceConfig.from_file(str(path))


def test_profile_unknown_fields_are_rejected(tmp_path):
    path, _, profile = write_profile(tmp_path)
    profile["inference"]["silent_fallback"] = True
    path.write_text(json.dumps(profile), encoding="utf-8")

    with pytest.raises(RuntimeConfigError, match="unknown fields"):
        RuntimeInferenceConfig.from_file(str(path))
