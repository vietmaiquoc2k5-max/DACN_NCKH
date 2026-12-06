"""Validated, opt-in inference configuration for Week 7 runtime deployments.

The runtime profile is deliberately separate from the Week 6 package contract:
it names the exact checkpoint and operating point the application should use.
No profile is loaded unless ``FIREWATCH_RUNTIME_CONFIG`` is set.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RUNTIME_CONFIG_ENV = "FIREWATCH_RUNTIME_CONFIG"
SUPPORTED_SCHEMA = "firewatch.runtime-config/v1"
SUPPORTED_BACKEND = "ultralytics_pt"
EXPECTED_CLASS_MAPPING = {0: "SMOKE", 1: "FIRE"}


class RuntimeConfigError(ValueError):
    """Raised when a requested external runtime profile is invalid."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _mapping(value: Any, key: str) -> dict:
    result = value.get(key) if isinstance(value, dict) else None
    if not isinstance(result, dict):
        raise RuntimeConfigError("Runtime config section '%s' must be an object" % key)
    return result


def _finite_number(value: Any, key: str, low: float, high: Optional[float] = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise RuntimeConfigError("Runtime config '%s' must be a number" % key)
    number = float(value)
    if number != number or number in (float("inf"), float("-inf")):
        raise RuntimeConfigError("Runtime config '%s' must be finite" % key)
    if number < low or (high is not None and number > high):
        raise RuntimeConfigError("Runtime config '%s' is outside the supported range" % key)
    return number


@dataclass(frozen=True)
class RuntimeInferenceConfig:
    config_path: Path
    checkpoint_path: Path
    checkpoint_sha256: str
    architecture: str
    class_mapping: Dict[int, str]
    backend: str
    device: str
    imgsz: int
    confidence_threshold: float
    nms_iou_threshold: float
    operating_point_version: str
    operating_point_status: str
    window_n: int
    confirm_k: int
    feature_threshold: float
    cooldown_sec: float
    event_gap_sec: float

    @classmethod
    def from_file(cls, config_path: str) -> "RuntimeInferenceConfig":
        path = Path(config_path).expanduser()
        if not path.is_absolute():
            path = PROJECT_ROOT / path
        path = path.resolve()
        if not path.is_file():
            raise FileNotFoundError("Configured runtime profile does not exist: %s" % path)
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise RuntimeConfigError("Could not read runtime profile %s: %s" % (path, exc)) from exc
        if not isinstance(data, dict) or data.get("schema_version") != SUPPORTED_SCHEMA:
            raise RuntimeConfigError("Unsupported runtime profile schema_version")
        if set(data) != {"schema_version", "model", "inference", "operating_point"}:
            raise RuntimeConfigError("Runtime profile has missing or unknown top-level fields")

        model = _mapping(data, "model")
        inference = _mapping(data, "inference")
        operating_point = _mapping(data, "operating_point")
        if set(model) != {"checkpoint_path", "sha256", "architecture", "class_mapping"}:
            raise RuntimeConfigError("Runtime model section has missing or unknown fields")
        if set(inference) != {
            "backend", "device", "image_size", "confidence_threshold", "nms_iou_threshold"
        }:
            raise RuntimeConfigError("Runtime inference section has missing or unknown fields")
        if set(operating_point) != {
            "version", "status", "window_n", "confirm_k", "feature_threshold",
            "cooldown_sec", "event_gap_sec",
        }:
            raise RuntimeConfigError("Operating point section has missing or unknown fields")

        checkpoint_value = model.get("checkpoint_path")
        if not isinstance(checkpoint_value, str) or not checkpoint_value.strip():
            raise RuntimeConfigError("Runtime checkpoint_path must be a non-empty path")
        checkpoint = Path(checkpoint_value).expanduser()
        if not checkpoint.is_absolute():
            checkpoint = PROJECT_ROOT / checkpoint
        checkpoint = checkpoint.resolve()
        if not checkpoint.is_file():
            raise FileNotFoundError("Configured checkpoint does not exist: %s" % checkpoint)

        expected_hash = model.get("sha256")
        if not isinstance(expected_hash, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", expected_hash):
            raise RuntimeConfigError("Runtime checkpoint sha256 must contain 64 hexadecimal characters")
        actual_hash = sha256_file(checkpoint)
        if actual_hash.lower() != expected_hash.lower():
            raise RuntimeConfigError(
                "Configured checkpoint SHA-256 mismatch for %s (expected %s, found %s)"
                % (checkpoint, expected_hash.lower(), actual_hash)
            )

        architecture = model.get("architecture")
        if not isinstance(architecture, str) or not architecture.strip():
            raise RuntimeConfigError("Runtime model architecture must be a non-empty string")
        raw_mapping = model.get("class_mapping")
        if not isinstance(raw_mapping, dict):
            raise RuntimeConfigError("Runtime class_mapping must be an object")
        try:
            class_mapping = {int(key): str(value).upper() for key, value in raw_mapping.items()}
        except (TypeError, ValueError) as exc:
            raise RuntimeConfigError("Runtime class_mapping keys must be integer class IDs") from exc
        if class_mapping != EXPECTED_CLASS_MAPPING:
            raise RuntimeConfigError("Runtime class mapping must be 0=SMOKE and 1=FIRE")

        backend = inference.get("backend")
        if backend != SUPPORTED_BACKEND:
            raise RuntimeConfigError(
                "Inference backend '%s' is not implemented; supported backend is '%s'"
                % (backend, SUPPORTED_BACKEND)
            )
        device = inference.get("device")
        if not isinstance(device, str) or not re.fullmatch(r"(?:auto|cpu|cuda(?::\d+)?)", device):
            raise RuntimeConfigError("Runtime device must be auto, cpu, cuda, or cuda:N")

        imgsz = inference.get("image_size")
        if isinstance(imgsz, bool) or not isinstance(imgsz, int) or imgsz < 32 or imgsz > 4096 or imgsz % 32:
            raise RuntimeConfigError("Runtime image_size must be a multiple of 32 between 32 and 4096")
        confidence = _finite_number(inference.get("confidence_threshold"), "confidence_threshold", 0.0, 1.0)
        nms_iou = _finite_number(inference.get("nms_iou_threshold"), "nms_iou_threshold", 0.0, 1.0)

        op_version = operating_point.get("version")
        if not isinstance(op_version, str) or not op_version.strip():
            raise RuntimeConfigError("Operating point version must be a non-empty string")
        if operating_point.get("status") != "PROVISIONAL":
            raise RuntimeConfigError("Runtime profile cannot promote an operating point beyond PROVISIONAL")
        window_n = operating_point.get("window_n")
        confirm_k = operating_point.get("confirm_k")
        if isinstance(window_n, bool) or not isinstance(window_n, int) or window_n < 2:
            raise RuntimeConfigError("Operating point window_n must be an integer >= 2")
        if isinstance(confirm_k, bool) or not isinstance(confirm_k, int) or not 1 <= confirm_k <= window_n:
            raise RuntimeConfigError("Operating point confirm_k must be an integer in [1, window_n]")

        return cls(
            config_path=path,
            checkpoint_path=checkpoint,
            checkpoint_sha256=actual_hash,
            architecture=architecture.strip(),
            class_mapping=class_mapping,
            backend=backend,
            device=device,
            imgsz=imgsz,
            confidence_threshold=confidence,
            nms_iou_threshold=nms_iou,
            operating_point_version=op_version.strip(),
            operating_point_status="PROVISIONAL",
            window_n=window_n,
            confirm_k=confirm_k,
            feature_threshold=_finite_number(
                operating_point.get("feature_threshold"), "feature_threshold", 0.0
            ),
            cooldown_sec=_finite_number(operating_point.get("cooldown_sec"), "cooldown_sec", 0.0),
            event_gap_sec=_finite_number(operating_point.get("event_gap_sec"), "event_gap_sec", 0.0),
        )

    def apply_to(self, settings: Any) -> None:
        """Apply the validated values to a fresh ``SystemSettings`` instance."""
        settings.model_path = str(self.checkpoint_path)
        settings.checkpoint_sha256 = self.checkpoint_sha256
        settings.model_architecture = self.architecture
        settings.class_mapping = dict(self.class_mapping)
        settings.inference_backend = self.backend
        settings.device = self.device
        settings.imgsz = self.imgsz
        settings.conf_threshold = self.confidence_threshold
        settings.iou_threshold = self.nms_iou_threshold
        settings.window_size_n = self.window_n
        settings.confirm_frames_k = self.confirm_k
        settings.feature_threshold = self.feature_threshold
        settings.alert_cooldown_sec = self.cooldown_sec
        settings.event_gap_sec = self.event_gap_sec
        settings.operating_point_version = self.operating_point_version
        settings.operating_point_status = self.operating_point_status


def load_runtime_config(path: Optional[str] = None) -> Optional[RuntimeInferenceConfig]:
    """Load the opt-in profile path from the environment or an explicit argument."""
    configured = path if path is not None else os.getenv(RUNTIME_CONFIG_ENV, "")
    if not str(configured).strip():
        return None
    return RuntimeInferenceConfig.from_file(str(configured).strip())
