"""Independent-fixture unit tests for MT2 training matrix, B1/B2 baselines, and freeze masks.

Verifies without training on official datasets:
1. Baseline B1 combines color rules (RGB/YCbCr/HSV) with MOG2 motion subtraction.
2. Baseline B2 (MobileNetV3-Small) is a frame-level classifier and is NOT counted as an object detector.
3. MT2 detector matrix provides >= 4 distinct detector architectures and uses official seeds [42, 123, 456].
4. Backbone / neck / head boundaries and freeze masks are verified per architecture
   (proving freeze=10 matches YOLOv8n/s and RT-DETR-L backbone, whereas YOLO11n/s have 11 backbone layers).
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import numpy as np
import pytest
import torch

os.environ.setdefault("YOLO_CONFIG_DIR", tempfile.gettempdir())

from baselines.baseline_b1 import RuleBasedFireSmokeDetector
from baselines.baseline_b2_mobilenet import FireSmokeClassifierB2, MobileNetV3FireClassifier
from scripts.train_benchmarks import DEFAULT_SEEDS, SUPPORTED_MODELS
from src.domain_adaptation.train_da import STRATEGIES_CONFIG, verify_freeze_layers


def test_b1_combines_color_and_motion_on_synthetic_frames() -> None:
    detector = RuleBasedFireSmokeDetector(use_motion=True, min_area=50)
    assert detector.use_motion is True
    assert detector.bg_subtractor is not None

    # Warm up background on dark static frames
    bg = np.zeros((160, 160, 3), dtype=np.uint8)
    for _ in range(5):
        detector.detect(bg)

    # Inject a bright orange-red moving region (BGR: low B, mid G, high R)
    fire_frame = bg.copy()
    fire_frame[40:100, 50:110] = (10, 140, 250)
    fire_mask = detector.extract_fire_color_mask(fire_frame)
    assert int(np.count_nonzero(fire_mask)) > 1000

    detections = detector.detect(fire_frame)
    assert isinstance(detections, list)
    assert any(d.get("class_name") == "fire" for d in detections), (
        f"Expected B1 color+motion detection on moving fire synthetic patch, got {detections}"
    )


def test_b2_mobilenetv3_is_frame_classifier_not_object_detector() -> None:
    model = MobileNetV3FireClassifier(num_classes=2, pretrained=False)
    model.eval()
    x = torch.randn(2, 3, 224, 224)
    with torch.no_grad():
        logits = model(x)

    assert logits.shape == (2, 2)
    assert FireSmokeClassifierB2.CLASS_NAMES == {0: "smoke", 1: "fire"}
    # B2 must never be listed as an object detector in SUPPORTED_MODELS
    assert all("mobilenet" not in k.lower() and "b2" not in k.lower() for k in SUPPORTED_MODELS)


def test_mt2_detector_matrix_has_at_least_four_distinct_detectors_and_official_seeds() -> None:
    assert DEFAULT_SEEDS == [42, 123, 456]
    detectors = [k for k, v in SUPPORTED_MODELS.items() if v.get("type") in {"yolo", "rtdetr"}]
    assert len(detectors) >= 4, f"Expected >= 4 distinct detectors, got {detectors}"
    assert set(detectors) >= {"yolov8n", "yolov8s", "yolo11n", "yolo11s", "rtdetr-l"}


@pytest.mark.parametrize(
    "yaml_name,cls_name,expected_bb_layers,expected_head_type",
    [
        ("yolov8n.yaml", "YOLO", 10, "Detect"),
        ("yolov8s.yaml", "YOLO", 10, "Detect"),
        ("yolo11n.yaml", "YOLO", 11, "Detect"),
        ("yolo11s.yaml", "YOLO", 11, "Detect"),
        ("rtdetr-l.yaml", "RTDETR", 10, "RTDETRDecoder"),
    ],
)
def test_architecture_backbone_boundary_and_freeze_mask(
    yaml_name: str,
    cls_name: str,
    expected_bb_layers: int,
    expected_head_type: str,
) -> None:
    from ultralytics import RTDETR, YOLO

    cls = YOLO if cls_name == "YOLO" else RTDETR
    model = cls(yaml_name)

    backbone_layers = len(model.model.yaml["backbone"])
    head_neck_layers = len(model.model.yaml["head"])
    assert backbone_layers == expected_bb_layers
    assert len(model.model.model) == backbone_layers + head_neck_layers
    assert type(model.model.model[-1]).__name__ == expected_head_type

    # Exact backbone freeze must account for every backbone parameter while keeping neck/head trainable
    exact_info = verify_freeze_layers(model, backbone_layers)
    assert exact_info["frozen_param_count"] > 0
    assert exact_info["trainable_param_count"] > 0
    assert exact_info["frozen_param_count"] + exact_info["trainable_param_count"] == exact_info["total_param_count"]

    # Explicitly verify freeze=10 vs actual backbone length
    freeze10_info = verify_freeze_layers(model, 10)
    if expected_bb_layers == 10:
        assert freeze10_info["frozen_param_count"] == exact_info["frozen_param_count"]
    else:
        # YOLO11n/s have layer 10 (C2PSA) inside backbone; freeze=10 under-freezes the backbone!
        assert freeze10_info["frozen_param_count"] < exact_info["frozen_param_count"]

    # Verify head parameters remain trainable when applying exact backbone freeze mask
    freeze_prefixes = tuple(f"model.{i}." for i in range(backbone_layers))
    head_idx = len(model.model.model) - 1
    head_params = [
        name for name, _ in model.model.named_parameters() if name.startswith(f"model.{head_idx}.")
    ]
    assert head_params, "Expected non-empty head parameter list"
    assert all(not name.startswith(freeze_prefixes) for name in head_params)


def test_mt4_strategies_config_matches_protocol() -> None:
    assert set(STRATEGIES_CONFIG.keys()) == {"full", "freeze", "replay"}
    assert STRATEGIES_CONFIG["full"]["freeze"] is None
    assert STRATEGIES_CONFIG["freeze"]["freeze"] == 10
    assert STRATEGIES_CONFIG["replay"]["freeze"] == 10
    assert STRATEGIES_CONFIG["replay"]["data_yaml"] == "vn_replay_20.yaml"
