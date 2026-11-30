"""Domain Adaptation module for Fire and Smoke Detection (Week 5 - MT4).

This module provides tools for:
- Creating experience replay datasets mixing D-Fire and Vietnam camera data.
- Fine-tuning models under 3 adaptation strategies (Full, Freeze Backbone, Freeze + Replay).
- Evaluating domain adaptation performance and catastrophic forgetting against MT4 goals.
"""

__version__ = "1.0.0"

from .contracts import (
    DFIRE_EXPECTED_TO_LOCAL_HASHES,
    STRATEGIES,
    backbone_prefixes,
    configure_parameters,
    extract_map,
    freeze_backbone_statistics,
    map_delta,
    read_yolo_boxes,
    replay_selection,
    restrict_optimizer,
    select_adapted_model,
    state_digest,
    validate_class_mapping,
    validate_dataset_rows,
    validate_resume,
    verify_file_hash,
    verify_video_comparison,
)

__all__ = [
    "DFIRE_EXPECTED_TO_LOCAL_HASHES",
    "STRATEGIES",
    "backbone_prefixes",
    "configure_parameters",
    "extract_map",
    "freeze_backbone_statistics",
    "map_delta",
    "read_yolo_boxes",
    "replay_selection",
    "restrict_optimizer",
    "select_adapted_model",
    "state_digest",
    "validate_class_mapping",
    "validate_dataset_rows",
    "validate_resume",
    "verify_file_hash",
    "verify_video_comparison",
]

