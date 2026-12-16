"""Legacy Week 4 diagnostics. Canonical writes and measured runs are retired."""
from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.video_audit import VideoDecodeCacheManager, audit_single_video

LOGGER = logging.getLogger("week4_validation")


def classify_scenario(fname: str, notes: str) -> str:
    """Phân loại bối cảnh cảnh nhiễu thực tế."""
    text = (fname + " " + notes).lower()
    if any(k in text for k in ("đèn", "pha", "traffic", "xe", "đường", "night", "hậu")):
        return "traffic_night_headlights"
    if any(k in text for k in ("led", "neon", "quảng cáo", "biển")):
        return "led_neon_signs"
    if any(k in text for k in ("nắng", "hoàng hôn", "sunset", "mặt trời", "chiếu")):
        return "sunset_solar_reflection"
    if any(k in text for k in ("bụi", "sương", "dust", "fog", "steam", "hơi nước")):
        return "steam_dust_fog"
    if any(k in text for k in ("bếp", "nấu", "kitchen", "cooking")):
        return "kitchen_cooking_activity"
    return "general_surveillance_activity"


def audit_negative_videos_dir(dir_path: Path, cache_manager: VideoDecodeCacheManager | None = None) -> list[dict[str, Any]]:
    """Quét toàn bộ thư mục video âm tính và kiểm định giải mã bằng src.video_audit."""
    supported_exts = {".mp4", ".avi", ".mov", ".mkv", ".webm", ".mpeg", ".mpg"}
    records: list[dict[str, Any]] = []

    if not dir_path.exists():
        return records

    video_files = sorted([p for p in dir_path.rglob("*.*") if p.suffix.lower() in supported_exts])
    LOGGER.info("Tìm thấy %d file video trong %s", len(video_files), dir_path)

    for vpath in video_files:
        rec = audit_single_video(
            filepath=vpath,
            root_dir=ROOT_DIR,
            full_decode=True,
            probe_frames=5,
            chunk_size=1048576,
            cache_manager=cache_manager,
        )
        rec["scenario_category"] = classify_scenario(vpath.name, "")
        records.append(rec)

    return records


def update_negative_manifest():
    """Retired legacy entry point. Historical artifacts remain available for inspection."""
    raise PermissionError("COHORT_APPROVAL_REQUIRED: Legacy manifest publication is disabled.")


def run_full_inference_on_negative_videos(valid_records: list[dict[str, Any]]):
    """Retired legacy entry point. Historical artifacts remain available for inspection."""
    raise PermissionError("PHASE3_TRUSTED_PERMIT_REQUIRED: Use the authorized Week 6 experiment entry point.")


def update_official_operating_point(exposure_summary: dict[str, Any], far_b2: dict[str, Any], far_red_pct: float):
    """Retired legacy entry point. Historical artifacts remain available for inspection."""
    raise PermissionError("LOCKED_OP_RECEIPT_REQUIRED: Legacy Operating Point promotion is disabled.")


if __name__ == "__main__":
    update_negative_manifest()
