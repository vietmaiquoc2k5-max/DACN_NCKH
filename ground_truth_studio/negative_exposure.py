"""Read-only queue and own-account progress for the negative exposure review."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

from ground_truth_studio.m0_catalog import protected_test_sources


QUEUE_DIR = Path("reports/audits/week6/negative_exposure_review_20261216")
LIGHTING = ("", "DAY", "NIGHT", "MIXED", "UNKNOWN")
SCENES = (
    "", "VEHICLE_LIGHT", "REFLECTION", "LED_DISPLAY", "SUNSET_OR_SUNRISE",
    "DUST_OR_HAZE", "STEAM", "CLOUD_OR_FOG", "BRIGHT_OBJECT", "CAMERA_ARTIFACT",
    "OTHER", "UNKNOWN",
)
REVIEWABLE = {"EXISTING_COHORT_REVIEW", "AMENDMENT_REVIEW_ONLY"}


def candidate_queue(repo: Path, videos: list[dict]) -> dict[str, dict]:
    """Only expose candidates that still match the Studio catalog identity."""
    queue = repo / QUEUE_DIR / "NEGATIVE_EXPOSURE_REVIEW_QUEUE.csv"
    if not queue.is_file():
        return {}
    try:
        test_ids, test_hashes = protected_test_sources(repo)
    except (OSError, ValueError, KeyError):
        return {}
    catalog = {row["video_id"]: row for row in videos}
    candidates = {}
    with queue.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            vid = row["video_id"]
            source = catalog.get(vid)
            if (source is None or row["proposal_status"] not in REVIEWABLE
                    or test_source(row, test_ids, test_hashes)
                    or row["source_sha256"] != source.get("expected_sha256")
                    or row["source_path"] != source["relative_path"]):
                continue
            seconds = float(row["recorded_candidate_seconds"])
            if math.isfinite(seconds) and seconds > 0:
                candidates[vid] = {**row, "seconds": seconds}
    return candidates


def test_source(row: dict, test_ids: set[str], test_hashes: set[str]) -> bool:
    """Keep archived Test identities protected even when their path lacks a split."""
    return (row["video_id"] in test_ids or row["source_sha256"] in test_hashes
            or row.get("split_snapshot", "").casefold() == "test"
            or row["source_path"].casefold().startswith("datasets/test_videos/"))


def own_seconds(candidates: dict[str, dict], reviews: list[dict]) -> tuple[float, float]:
    """Count matching, attested sources once even if the reviewer has multiple rounds."""
    reviewed: dict[str, float] = {}
    submitted_negative: dict[str, float] = {}
    for review in reviews:
        row = candidates.get(review["video_id"])
        source = review.get("source") or {}
        payload = review["payload"]
        digest = source.get("source_sha256")
        if (row is None or row["source_sha256"] != digest or not payload.get("evidence_ref")
                or payload.get("attest_full_view") is not True or not payload.get("decision")):
            continue
        duration = source.get("duration")
        if type(duration) not in (int, float) or not math.isfinite(duration) or duration <= 0:
            continue
        seconds = min(duration, row["seconds"])
        reviewed[digest] = seconds
        if review["status"] == "SUBMITTED":
            # A later submitted hazard or uncertain result supersedes prior negative work.
            submitted_negative.pop(digest, None)
            if (payload["decision"] == "VERIFIED_NEGATIVE" and not payload.get("events")
                    and not payload.get("uncertain_intervals")):
                submitted_negative[digest] = seconds
    return sum(reviewed.values()), sum(submitted_negative.values())


def snapshot_progress(repo: Path) -> tuple[float, float]:
    """Read the Recovery V1 receipt as a dated snapshot, outside the review workflow."""
    receipt = (repo / "reports/audits/week6/gt_recovery_v1_20261212T025600Z"
               / "raw/gate_audit/validation_gate_result.json")
    exposure = json.loads(receipt.read_bytes())["exposure_reconciliation_gate"]
    return exposure["admissible_exposure_sec"], exposure["required_target_sec"]


def review_context(review: dict) -> dict:
    """Receipt metadata from the same immutable revision as the semantic decision."""
    source = review.get("source") or {}
    payload = review["payload"]
    return {
        "lighting_label": payload.get("lighting_label") or None,
        "scene_context": payload.get("scene_context") or None,
        "attest_independent": payload.get("attest_independent") is True,
        "source_timestamp_provenance": source.get("timestamp_provenance"),
        "source_first_pts_seconds": source.get("source_first_pts_seconds"),
        "source_last_pts_seconds": source.get("source_last_pts_seconds"),
    }
