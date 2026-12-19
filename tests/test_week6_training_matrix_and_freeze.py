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
from src.domain_adaptation.train_da import (
    STRATEGIES_CONFIG,
    apply_backbone_freeze,
    build_trainable_optimizer,
    register_trainer_freeze_callbacks,
    resolve_backbone_freeze_count,
    verify_freeze_layers,
)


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

    # Dynamic resolution MUST match architecture backbone length (10 for YOLOv8/RT-DETR, 11 for YOLO11)
    assert resolve_backbone_freeze_count(model, "auto_backbone") == expected_bb_layers
    assert resolve_backbone_freeze_count(model, None) is None

    # Applying dynamic freeze MUST set actual requires_grad=False on backbone and True on neck/head
    applied_info = apply_backbone_freeze(model, "auto_backbone")
    assert applied_info["freeze_count"] == expected_bb_layers
    assert applied_info["frozen_param_count"] > 0
    assert applied_info["trainable_param_count"] > 0
    assert applied_info["frozen_param_count"] + applied_info["trainable_param_count"] == applied_info["total_param_count"]

    freeze_prefixes = tuple(f"model.{i}." for i in range(backbone_layers))
    for name, param in model.model.named_parameters():
        if name.startswith(freeze_prefixes):
            assert param.requires_grad is False, f"Backbone param {name} remained trainable"
        else:
            assert param.requires_grad is True, f"Neck/head param {name} was unexpectedly frozen"

    # Explicitly verify freeze=10 vs actual backbone length
    freeze10_info = verify_freeze_layers(model, 10)
    if expected_bb_layers == 10:
        assert freeze10_info["frozen_param_count"] == applied_info["frozen_param_count"]
    else:
        # YOLO11n/s have layer 10 (C2PSA) inside backbone; freeze=10 under-freezes the backbone!
        assert freeze10_info["frozen_param_count"] < applied_info["frozen_param_count"]

    # Optimizer built after freeze MUST exclude every backbone parameter
    optimizer = build_trainable_optimizer(model, lr=1e-2)
    opt_param_ids = {id(p) for group in optimizer.param_groups for p in group["params"]}
    for name, param in model.model.named_parameters():
        if name.startswith(freeze_prefixes):
            assert id(param) not in opt_param_ids, f"Frozen backbone param {name} leaked into optimizer"
        else:
            assert id(param) in opt_param_ids, f"Trainable neck/head param {name} missing from optimizer"

    # Verify head parameters remain trainable when applying exact backbone freeze mask
    head_idx = len(model.model.model) - 1
    head_params = [
        name for name, _ in model.model.named_parameters() if name.startswith(f"model.{head_idx}.")
    ]
    assert head_params, "Expected non-empty head parameter list"
    assert all(not name.startswith(freeze_prefixes) for name in head_params)


@pytest.mark.parametrize("yaml_name,expected_bb", [("yolov8n.yaml", 10), ("yolo11n.yaml", 11)])
def test_optimizer_step_does_not_update_frozen_backbone_weights(yaml_name: str, expected_bb: int) -> None:
    from ultralytics import YOLO

    model = YOLO(yaml_name)
    info = apply_backbone_freeze(model, "auto_backbone")
    assert info["freeze_count"] == expected_bb

    freeze_prefixes = tuple(f"model.{i}." for i in range(expected_bb))
    bb_before = {
        name: param.detach().clone()
        for name, param in model.model.named_parameters()
        if name.startswith(freeze_prefixes)
    }
    head_before = {
        name: param.detach().clone()
        for name, param in model.model.named_parameters()
        if not name.startswith(freeze_prefixes)
    }

    optimizer = build_trainable_optimizer(model, lr=0.1)
    x = torch.randn(1, 3, 64, 64)
    model.model.train()
    # Re-freeze backbone BN eval mode after .train()
    apply_backbone_freeze(model, "auto_backbone")
    out = model.model(x)
    # Sum all differentiable tensor outputs for a synthetic loss
    tensors = []
    def _collect(obj):
        if isinstance(obj, torch.Tensor) and obj.requires_grad:
            tensors.append(obj.float().mean())
        elif isinstance(obj, (list, tuple)):
            for item in obj:
                _collect(item)
        elif isinstance(obj, dict):
            for val in obj.values():
                _collect(val)
    _collect(out)
    assert tensors, "Expected differentiable head outputs"
    loss = sum(tensors)
    optimizer.zero_grad()
    loss.backward()
    optimizer.step()

    for name, param in model.model.named_parameters():
        if name.startswith(freeze_prefixes):
            assert param.grad is None, f"Frozen backbone param {name} received gradient"
            assert torch.equal(param.detach(), bb_before[name]), (
                f"Frozen backbone param {name} changed after optimizer.step()"
            )

    changed_head = sum(
        1
        for name, param in model.model.named_parameters()
        if (not name.startswith(freeze_prefixes)) and (not torch.equal(param.detach(), head_before[name]))
    )
    assert changed_head > 0, "Expected trainable neck/head parameters to update after optimizer.step()"


def test_resolve_backbone_freeze_rejects_missing_yaml_no_silent_fallback() -> None:
    class DummyModel(torch.nn.Module):
        pass

    with pytest.raises(ValueError, match="yaml"):
        resolve_backbone_freeze_count(DummyModel(), "auto_backbone")


def test_mt4_strategies_config_uses_dynamic_backbone_freeze() -> None:
    assert set(STRATEGIES_CONFIG.keys()) == {"full", "freeze", "replay"}
    assert STRATEGIES_CONFIG["full"]["freeze"] is None
    assert STRATEGIES_CONFIG["freeze"]["freeze"] == "auto_backbone"
    assert STRATEGIES_CONFIG["replay"]["freeze"] == "auto_backbone"
    assert STRATEGIES_CONFIG["replay"]["data_yaml"] == "vn_replay_20.yaml"


@pytest.mark.parametrize("yaml_name,expected_bb", [("yolov8n.yaml", 10), ("yolo11n.yaml", 11)])
def test_actual_ultralytics_trainer_freeze_and_bn_invariance(
    tmp_path: Path, yaml_name: str, expected_bb: int
) -> None:
    """End-to-end verification on actual Ultralytics DetectionTrainer with a tiny synthetic fixture.

    Proves without touching official datasets or bypassing training permits:
    1. resolved_freeze (10 for YOLOv8n, 11 for YOLO11n) is applied after trainer setup.
    2. register_trainer_freeze_callbacks strips 100% of frozen params from trainer.optimizer.param_groups.
    3. Frozen backbone BatchNorm modules stay .eval() even after trainer calls model.train().
    4. Backbone weights AND BatchNorm running buffers remain bit-for-bit identical after trainer steps,
       while neck/head weights actually update.
    """
    import cv2
    import yaml
    from ultralytics import YOLO

    ds_root = tmp_path / f"syn_ds_{yaml_name.replace('.', '_')}"
    img_dir = ds_root / "images" / "train"
    lbl_dir = ds_root / "labels" / "train"
    img_dir.mkdir(parents=True, exist_ok=True)
    lbl_dir.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(12345)
    for idx in range(4):
        img = rng.integers(0, 255, size=(64, 64, 3), dtype=np.uint8)
        cv2.imwrite(str(img_dir / f"syn_{idx}.jpg"), img)
        cls_id = idx % 2
        (lbl_dir / f"syn_{idx}.txt").write_text(f"{cls_id} 0.5 0.5 0.4 0.4\n", encoding="utf-8")

    data_yaml = ds_root / "syn_data.yaml"
    data_yaml.write_text(
        yaml.safe_dump(
            {
                "path": str(ds_root),
                "train": "images/train",
                "val": "images/train",
                "names": {0: "smoke", 1: "fire"},
            }
        ),
        encoding="utf-8",
    )

    model = YOLO(yaml_name)
    resolved_freeze = resolve_backbone_freeze_count(model, STRATEGIES_CONFIG["freeze"]["freeze"])
    assert resolved_freeze == expected_bb

    apply_backbone_freeze(model, resolved_freeze)
    audit = register_trainer_freeze_callbacks(model, resolved_freeze)

    model.train(
        data=str(data_yaml),
        epochs=1,
        imgsz=64,
        batch=2,
        device="cpu",
        workers=0,
        freeze=resolved_freeze,
        lr0=0.05,
        optimizer="SGD",
        val=False,
        plots=False,
        save=False,
        amp=False,
        project=str(tmp_path / "runs"),
        name=f"run_{expected_bb}",
        exist_ok=True,
        verbose=False,
    )

    assert audit["resolved_freeze"] == expected_bb
    assert audit["callbacks_triggered"] == ["on_train_start", "on_train_end"]
    assert audit["optimizer_restricted"] is True
    assert audit["optimizer_frozen_leak_count"] == 0
    assert audit["backbone_norm_all_eval"] is True
    assert audit["backbone_invariant"] is True
    assert audit["backbone_digest_before"] == audit["backbone_digest_after"]
    assert audit["neck_head_updated"] is True

    # Also verify calling trainer.model.train() + re-enforcing freeze keeps backbone BN in eval()
    from ultralytics.utils.torch_utils import unwrap_model
    from src.domain_adaptation.contracts import freeze_backbone_statistics, state_digest

    prefixes = tuple(f"model.{i}." for i in range(expected_bb))
    raw_model = unwrap_model(model.trainer.model)
    digest_pre_forward = state_digest(raw_model, prefixes)
    assert digest_pre_forward == audit["backbone_digest_after"]
    raw_model.train()
    freeze_backbone_statistics(raw_model, prefixes)
    with torch.no_grad():
        _ = raw_model(torch.randn(2, 3, 64, 64))
    assert state_digest(raw_model, prefixes) == audit["backbone_digest_after"]
