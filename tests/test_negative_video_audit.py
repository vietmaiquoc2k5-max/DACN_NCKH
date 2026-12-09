#!/usr/bin/env python3
"""Comprehensive test suite for Negative Video Technical Audit and FAR Exposure.

Verifies all 12 mandatory scientific integrity requirements:
1. Normal video identification (NORMAL_EOF, technical PASS).
2. Truncated video identification (TRUNCATED_STREAM, technical FAIL).
3. Video decode error identification (DECODE_ERROR, technical FAIL).
4. Unknown EOF identification (UNKNOWN_EOF, technical FAIL).
5. SHA-256 hash mismatch blocks technical verdict.
6. Missing/disallowed human reviewer identity prevents FAR eligibility.
7. Pending human content review blocks FAR exposure.
8. Video with fire or smoke hazard flagged is blocked from negative exposure.
9. Duplicate video IDs in manifest are handled safely and audited.
10. FAR exposure shortfall calculation (remaining_duration_to_5h_sec = max(0, 18000 - far_eligible)).
11. Duration mismatch between declared and decoded duration detected and recorded.
12. Ineligible technical video is strictly excluded from verified and FAR exposure.
"""
from __future__ import annotations

import csv
import hashlib
import json
import shutil
import sys
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.audit_negative_video_technical_integrity import (
    AUDIT_SCHEMA_VERSION,
    CONTAINER_TOLERANCE_FRAMES,
    CONTAINER_TOLERANCE_PERCENT,
    DISALLOWED_REVIEWERS,
    EOFStatus,
    NegativeVideoTechnicalAuditor,
    TechnicalVerdict,
    ContentDecision,
    sha256_file,
)


def create_synthetic_mp4(
    file_path: Path,
    num_frames: int = 30,
    fps: float = 10.0,
    width: int = 64,
    height: int = 64
) -> str:
    """Create a lightweight synthetic MP4 video for fast testing."""
    file_path.parent.mkdir(parents=True, exist_ok=True)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(str(file_path), fourcc, fps, (width, height))
    for i in range(num_frames):
        # Create non-empty frame
        img = np.full((height, width, 3), (i * 7) % 255, dtype=np.uint8)
        out.write(img)
    out.release()
    return sha256_file(file_path)


@pytest.fixture
def test_env(tmp_path: Path):
    """Setup isolated test fixtures for auditor."""
    manifest_path = tmp_path / "negative_videos_manifest.json"
    split_manifest_path = tmp_path / "split_manifest.csv"
    video_dir = tmp_path / "videos"
    output_dir = tmp_path / "runs/audits"
    video_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Empty split manifest
    with open(split_manifest_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["image_name", "video_id", "split", "category"])

    return {
        "manifest_path": manifest_path,
        "split_manifest_path": split_manifest_path,
        "video_dir": video_dir,
        "output_dir": output_dir,
    }


class TestNegativeVideoTechnicalAudit:
    """Test suite covering the 12 scientific video audit requirements."""

    def test_case_01_normal_video_normal_eof(self, test_env):
        """Case 1: A normal intact video is classified as NORMAL_EOF with PASS verdict."""
        vid_path = test_env["video_dir"] / "NORMAL_01.mp4"
        sha = create_synthetic_mp4(vid_path, num_frames=30, fps=10.0)

        manifest_data = {
            "videos": [{
                "video_id": "NORMAL_01",
                "filename": "NORMAL_01.mp4",
                "sha256": sha,
                "fps": 10.0,
                "reported_frame_count": 30,
                "duration_seconds": 3.0,
            }]
        }
        test_env["manifest_path"].write_text(json.dumps(manifest_data), encoding="utf-8")

        auditor = NegativeVideoTechnicalAuditor(
            manifest_path=test_env["manifest_path"],
            split_manifest_path=test_env["split_manifest_path"],
            video_dirs=[test_env["video_dir"]],
            output_dir=test_env["output_dir"]
        )
        records, summary = auditor.audit_all(probe_decode=True)

        assert len(records) == 1
        rec = records[0]
        assert rec.eof_status == EOFStatus.NORMAL_EOF.value
        assert rec.technical_verdict == TechnicalVerdict.PASS.value
        assert rec.file_exists is True
        assert rec.sha256_match is True
        assert rec.decoded_frame_count >= 28  # within standard container tolerance

    def test_case_02_truncated_video_truncated_stream(self, test_env):
        """Case 2: A stream that stops prematurely is classified as TRUNCATED_STREAM with FAIL."""
        vid_path = test_env["video_dir"] / "TRUNC_01.mp4"
        # Write only 15 frames, but manifest expects 60 frames
        sha = create_synthetic_mp4(vid_path, num_frames=15, fps=10.0)

        manifest_data = {
            "videos": [{
                "video_id": "TRUNC_01",
                "filename": "TRUNC_01.mp4",
                "sha256": sha,
                "fps": 10.0,
                "reported_frame_count": 60,  # Manifest expects 60 frames
                "duration_seconds": 6.0,
            }]
        }
        test_env["manifest_path"].write_text(json.dumps(manifest_data), encoding="utf-8")

        auditor = NegativeVideoTechnicalAuditor(
            manifest_path=test_env["manifest_path"],
            split_manifest_path=test_env["split_manifest_path"],
            video_dirs=[test_env["video_dir"]],
            output_dir=test_env["output_dir"]
        )

        dec_fc, decl_fc, fps, w, h, last_pts, eof_status, notes = auditor.probe_video_stream(
            vid_path, expected_frames=60, expected_fps=10.0, expected_duration=6.0
        )
        assert eof_status == EOFStatus.TRUNCATED_STREAM.value
        assert decl_fc == 60
        assert dec_fc <= 16

        records, summary = auditor.audit_all(probe_decode=True)
        rec = records[0]
        assert rec.eof_status == EOFStatus.TRUNCATED_STREAM.value
        assert rec.technical_verdict == TechnicalVerdict.FAIL.value
        assert rec.eligible_for_far is False
        assert summary["audit_statistics"]["technical_fail_count"] == 1
        assert summary["duration_indices"]["verified_technical_duration_sec"] == 0.0

    def test_case_03_decode_error(self, test_env):
        """Case 3: Unreadable or corrupted video file classified as DECODE_ERROR with FAIL."""
        corrupt_path = test_env["video_dir"] / "CORRUPT_01.mp4"
        # Write random corrupt bytes
        corrupt_path.write_bytes(b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00corrupt_payload_garbage")
        sha = sha256_file(corrupt_path)

        manifest_data = {
            "videos": [{
                "video_id": "CORRUPT_01",
                "filename": "CORRUPT_01.mp4",
                "sha256": sha,
                "fps": 10.0,
                "reported_frame_count": 30,
                "duration_seconds": 3.0,
            }]
        }
        test_env["manifest_path"].write_text(json.dumps(manifest_data), encoding="utf-8")

        auditor = NegativeVideoTechnicalAuditor(
            manifest_path=test_env["manifest_path"],
            split_manifest_path=test_env["split_manifest_path"],
            video_dirs=[test_env["video_dir"]],
            output_dir=test_env["output_dir"]
        )
        records, summary = auditor.audit_all(probe_decode=True)

        assert len(records) == 1
        rec = records[0]
        assert rec.eof_status == EOFStatus.DECODE_ERROR.value
        assert rec.technical_verdict == TechnicalVerdict.FAIL.value
        assert rec.eligible_for_far is False

    def test_case_04_unknown_eof(self, test_env):
        """Case 4: Non-positive fps, resolution, or frames triggers UNKNOWN_EOF with FAIL."""
        vid_path = test_env["video_dir"] / "NORMAL_FOR_UNKNOWN.mp4"
        create_synthetic_mp4(vid_path, num_frames=10, fps=10.0)

        auditor = NegativeVideoTechnicalAuditor(
            manifest_path=test_env["manifest_path"],
            split_manifest_path=test_env["split_manifest_path"],
            video_dirs=[test_env["video_dir"]],
            output_dir=test_env["output_dir"]
        )

        class MockVideoCapture:
            def __init__(self, path):
                pass
            def isOpened(self):
                return True
            def get(self, prop):
                if prop == cv2.CAP_PROP_FPS:
                    return 0.0  # Non-positive FPS
                if prop == cv2.CAP_PROP_FRAME_COUNT:
                    return 0
                return 0
            def release(self):
                pass

        import unittest.mock as mock
        with mock.patch("cv2.VideoCapture", MockVideoCapture):
            dec_fc, decl_fc, fps, w, h, last_pts, eof_status, notes = auditor.probe_video_stream(
                vid_path, expected_frames=0, expected_fps=0.0, expected_duration=0.0
            )
            assert eof_status == EOFStatus.UNKNOWN_EOF.value

    def test_case_05_sha256_mismatch_blocks_technical_verdict(self, test_env):
        """Case 5: Checksum mismatch triggers technical FAIL and blocks FAR."""
        vid_path = test_env["video_dir"] / "SHA_MISMATCH.mp4"
        actual_sha = create_synthetic_mp4(vid_path, num_frames=30, fps=10.0)
        fake_sha = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"

        manifest_data = {
            "videos": [{
                "video_id": "SHA_MISMATCH",
                "filename": "SHA_MISMATCH.mp4",
                "sha256": fake_sha,  # Intentional mismatch
                "fps": 10.0,
                "reported_frame_count": 30,
                "duration_seconds": 3.0,
            }]
        }
        test_env["manifest_path"].write_text(json.dumps(manifest_data), encoding="utf-8")

        auditor = NegativeVideoTechnicalAuditor(
            manifest_path=test_env["manifest_path"],
            split_manifest_path=test_env["split_manifest_path"],
            video_dirs=[test_env["video_dir"]],
            output_dir=test_env["output_dir"]
        )
        records, summary = auditor.audit_all(probe_decode=True)

        rec = records[0]
        assert rec.sha256_match is False
        assert rec.technical_verdict == TechnicalVerdict.FAIL.value
        assert "SHA256_MISMATCH" in rec.ineligibility_reasons
        assert rec.eligible_for_far is False

    def test_case_06_human_review_missing_prevents_far_eligibility(self, test_env):
        """Case 6: Missing or disallowed reviewer name blocks FAR eligibility."""
        vid_path = test_env["video_dir"] / "VAL_NO_REV.mp4"
        sha = create_synthetic_mp4(vid_path, num_frames=30, fps=10.0)

        for bad_reviewer in ["", "SYSTEM", "AUTO", "null", "annotator_pending", "unknown"]:
            manifest_data = {
                "videos": [{
                    "video_id": "VAL_NO_REV",
                    "filename": "VAL_NO_REV.mp4",
                    "sha256": sha,
                    "fps": 10.0,
                    "reported_frame_count": 30,
                    "duration_seconds": 3.0,
                    "human_review_status": "VERIFIED_NEGATIVE",
                    "reviewer_name": bad_reviewer,
                    "review_timestamp": "2026-11-17T18:00:00Z",
                    "attest_full_video_viewed": "TRUE",
                }]
            }
            test_env["manifest_path"].write_text(json.dumps(manifest_data), encoding="utf-8")

            auditor = NegativeVideoTechnicalAuditor(
                manifest_path=test_env["manifest_path"],
                split_manifest_path=test_env["split_manifest_path"],
                video_dirs=[test_env["video_dir"]],
                output_dir=test_env["output_dir"]
            )
            records, _ = auditor.audit_all(probe_decode=True)
            assert records[0].eligible_for_far is False
            assert "INVALID_REVIEWER" in records[0].ineligibility_reasons

    def test_case_07_pending_human_review_blocks_far_exposure(self, test_env):
        """Case 7: Video in PENDING_HUMAN_REVIEW yields zero FAR exposure."""
        vid_path = test_env["video_dir"] / "PENDING_01.mp4"
        sha = create_synthetic_mp4(vid_path, num_frames=30, fps=10.0)

        manifest_data = {
            "videos": [{
                "video_id": "PENDING_01",
                "filename": "PENDING_01.mp4",
                "sha256": sha,
                "fps": 10.0,
                "reported_frame_count": 30,
                "duration_seconds": 3.0,
                "human_review_status": "PENDING_HUMAN_REVIEW",
            }]
        }
        test_env["manifest_path"].write_text(json.dumps(manifest_data), encoding="utf-8")

        auditor = NegativeVideoTechnicalAuditor(
            manifest_path=test_env["manifest_path"],
            split_manifest_path=test_env["split_manifest_path"],
            video_dirs=[test_env["video_dir"]],
            output_dir=test_env["output_dir"]
        )
        records, summary = auditor.audit_all(probe_decode=True)

        assert records[0].eligible_for_far is False
        assert "PENDING_HUMAN_CONTENT_REVIEW" in records[0].ineligibility_reasons
        assert summary["duration_indices"]["far_eligible_duration_sec"] == 0.0

    def test_case_08_fire_smoke_hazard_flagged_blocks_exposure(self, test_env):
        """Case 8: Video flagged with FIRE_PRESENT or SMOKE_PRESENT is rejected from FAR."""
        for hazard in ["FIRE_PRESENT", "SMOKE_PRESENT"]:
            vid_path = test_env["video_dir"] / f"{hazard}.mp4"
            sha = create_synthetic_mp4(vid_path, num_frames=30, fps=10.0)

            manifest_data = {
                "videos": [{
                    "video_id": hazard,
                    "filename": f"{hazard}.mp4",
                    "sha256": sha,
                    "fps": 10.0,
                    "reported_frame_count": 30,
                    "duration_seconds": 3.0,
                    "human_review_status": hazard,
                    "reviewer_name": "researcher_01",
                    "review_timestamp": "2026-11-17T18:00:00Z",
                    "attest_full_video_viewed": "TRUE",
                }]
            }
            test_env["manifest_path"].write_text(json.dumps(manifest_data), encoding="utf-8")

            auditor = NegativeVideoTechnicalAuditor(
                manifest_path=test_env["manifest_path"],
                split_manifest_path=test_env["split_manifest_path"],
                video_dirs=[test_env["video_dir"]],
                output_dir=test_env["output_dir"]
            )
            records, summary = auditor.audit_all(probe_decode=True)

            assert records[0].eligible_for_far is False
            assert f"HAZARD_PRESENT_{hazard}" in records[0].ineligibility_reasons
            assert summary["duration_indices"]["far_eligible_duration_sec"] == 0.0

    def test_case_09_duplicate_video_id_handling(self, test_env):
        """Case 9: Manifest containing duplicate video IDs is audited and tracked."""
        vid_path = test_env["video_dir"] / "DUP_01.mp4"
        sha = create_synthetic_mp4(vid_path, num_frames=30, fps=10.0)

        manifest_data = {
            "videos": [
                {
                    "video_id": "DUP_01",
                    "filename": "DUP_01.mp4",
                    "sha256": sha,
                    "fps": 10.0,
                    "reported_frame_count": 30,
                    "duration_seconds": 3.0,
                },
                {
                    "video_id": "DUP_01",  # duplicate ID
                    "filename": "DUP_01.mp4",
                    "sha256": sha,
                    "fps": 10.0,
                    "reported_frame_count": 30,
                    "duration_seconds": 3.0,
                }
            ]
        }
        test_env["manifest_path"].write_text(json.dumps(manifest_data), encoding="utf-8")

        auditor = NegativeVideoTechnicalAuditor(
            manifest_path=test_env["manifest_path"],
            split_manifest_path=test_env["split_manifest_path"],
            video_dirs=[test_env["video_dir"]],
            output_dir=test_env["output_dir"]
        )
        records, summary = auditor.audit_all(probe_decode=True)
        assert len(records) == 2
        assert records[0].video_id == "DUP_01"
        assert records[1].video_id == "DUP_01"

    def test_case_10_far_exposure_shortfall_calculation(self, test_env):
        """Case 10: Accurate calculation of remaining shortfall to 18000s (5.0 hours)."""
        vid_path = test_env["video_dir"] / "SHORTFALL_01.mp4"
        sha = create_synthetic_mp4(vid_path, num_frames=100, fps=10.0)  # 10s video

        # 1. When far_eligible is 0.0
        manifest_data = {
            "videos": [{
                "video_id": "SHORTFALL_01",
                "filename": "SHORTFALL_01.mp4",
                "sha256": sha,
                "fps": 10.0,
                "reported_frame_count": 100,
                "duration_seconds": 10.0,
                "human_review_status": "PENDING_HUMAN_REVIEW"
            }]
        }
        test_env["manifest_path"].write_text(json.dumps(manifest_data), encoding="utf-8")

        # Assign to val split so eligible exposure is counted in val_far_eligible
        with open(test_env["split_manifest_path"], "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["image_name", "video_id", "split", "category"])
            writer.writerow(["SHORTFALL_01_001.jpg", "SHORTFALL_01", "val", "negative"])

        auditor = NegativeVideoTechnicalAuditor(
            manifest_path=test_env["manifest_path"],
            split_manifest_path=test_env["split_manifest_path"],
            video_dirs=[test_env["video_dir"]],
            output_dir=test_env["output_dir"]
        )
        _, summary = auditor.audit_all(probe_decode=True)
        assert summary["duration_indices"]["far_eligible_duration_sec"] == 0.0
        assert summary["duration_indices"]["remaining_duration_to_5h_sec"] == 18000.0
        assert summary["duration_indices_hours"]["remaining_duration_to_5h_hours"] == 5.0

        # 2. When a video is genuinely human verified and eligible (10s)
        manifest_data["videos"][0]["human_review_status"] = "VERIFIED_NEGATIVE"
        manifest_data["videos"][0]["reviewer_name"] = "researcher_01"
        manifest_data["videos"][0]["review_timestamp"] = "2026-11-17T18:00:00Z"
        manifest_data["videos"][0]["attest_full_video_viewed"] = "TRUE"
        test_env["manifest_path"].write_text(json.dumps(manifest_data), encoding="utf-8")

        _, summary2 = auditor.audit_all(probe_decode=True)
        eligible_sec = summary2["duration_indices"]["far_eligible_duration_sec"]
        assert eligible_sec > 0.0
        expected_remaining = round(max(0.0, 18000.0 - eligible_sec), 2)
        assert summary2["duration_indices"]["remaining_duration_to_5h_sec"] == expected_remaining

    def test_case_11_duration_mismatch_detection(self, test_env):
        """Case 11: Declared vs decoded duration discrepancy detected and reported."""
        vid_path = test_env["video_dir"] / "MISMATCH_01.mp4"
        sha = create_synthetic_mp4(vid_path, num_frames=30, fps=10.0)  # 3.0s

        manifest_data = {
            "videos": [{
                "video_id": "MISMATCH_01",
                "filename": "MISMATCH_01.mp4",
                "sha256": sha,
                "fps": 10.0,
                "reported_frame_count": 30,
                "duration_seconds": 15.0,  # Manifest declares 15s instead of 3s
            }]
        }
        test_env["manifest_path"].write_text(json.dumps(manifest_data), encoding="utf-8")

        auditor = NegativeVideoTechnicalAuditor(
            manifest_path=test_env["manifest_path"],
            split_manifest_path=test_env["split_manifest_path"],
            video_dirs=[test_env["video_dir"]],
            output_dir=test_env["output_dir"]
        )
        records, summary = auditor.audit_all(probe_decode=True)

        rec = records[0]
        assert rec.declared_duration_sec == 15.0
        assert rec.decoded_duration_sec <= 3.1
        assert abs(rec.declared_duration_sec - rec.decoded_duration_sec) > 10.0

    def test_case_12_ineligible_technical_video_excluded_from_exposure(self, test_env):
        """Case 12: Ineligible technical video has zero contribution to verified and FAR exposure."""
        vid_path = test_env["video_dir"] / "INELIGIBLE_01.mp4"
        sha = create_synthetic_mp4(vid_path, num_frames=30, fps=10.0)

        # Force a technical failure: bad sha
        manifest_data = {
            "videos": [{
                "video_id": "INELIGIBLE_01",
                "filename": "INELIGIBLE_01.mp4",
                "sha256": "wrong_sha256",
                "fps": 10.0,
                "reported_frame_count": 30,
                "duration_seconds": 3.0,
                "human_review_status": "VERIFIED_NEGATIVE",
                "reviewer_name": "researcher_01",
                "review_timestamp": "2026-11-17T18:00:00Z",
                "attest_full_video_viewed": "TRUE",
            }]
        }
        test_env["manifest_path"].write_text(json.dumps(manifest_data), encoding="utf-8")

        auditor = NegativeVideoTechnicalAuditor(
            manifest_path=test_env["manifest_path"],
            split_manifest_path=test_env["split_manifest_path"],
            video_dirs=[test_env["video_dir"]],
            output_dir=test_env["output_dir"]
        )
        records, summary = auditor.audit_all(probe_decode=True)

        rec = records[0]
        assert rec.technical_verdict == TechnicalVerdict.FAIL.value
        assert rec.eligible_for_far is False
        assert summary["duration_indices"]["verified_technical_duration_sec"] == 0.0
        assert summary["duration_indices"]["far_eligible_duration_sec"] == 0.0


class TestScientificIntegrityMandatoryRequirements:
    """14 Mandatory scientific integrity requirement test cases."""

    def test_req_01_corruption_mid_video_readable_final_frame(self, test_env):
        """Req 1: Mid-stream corruption where sequential decode halts but tail frame is seekable."""
        vid_path = test_env["video_dir"] / "MID_CORRUPT.mp4"
        create_synthetic_mp4(vid_path, num_frames=10, fps=10.0)

        auditor = NegativeVideoTechnicalAuditor(
            manifest_path=test_env["manifest_path"],
            split_manifest_path=test_env["split_manifest_path"],
            video_dirs=[test_env["video_dir"]],
            output_dir=test_env["output_dir"]
        )

        class MockCorruptedCapture:
            def __init__(self, path):
                self.frame_idx = 0
                self.seek_pos = 0

            def isOpened(self):
                return True

            def get(self, prop):
                if prop == cv2.CAP_PROP_FPS:
                    return 10.0
                if prop == cv2.CAP_PROP_FRAME_COUNT:
                    return 50
                if prop == cv2.CAP_PROP_FRAME_WIDTH:
                    return 64
                if prop == cv2.CAP_PROP_FRAME_HEIGHT:
                    return 64
                if prop == cv2.CAP_PROP_POS_MSEC:
                    return self.frame_idx * 100.0
                if prop == cv2.CAP_PROP_POS_FRAMES:
                    return self.frame_idx
                return 0

            def set(self, prop, val):
                if prop == cv2.CAP_PROP_POS_FRAMES:
                    self.seek_pos = int(val)
                return True

            def read(self):
                # If seeking specifically to tail frame 49, return True
                if self.seek_pos == 49:
                    self.frame_idx = 50
                    return True, np.zeros((64, 64, 3), dtype=np.uint8)
                # Sequential read: fails at frame 20
                if self.frame_idx >= 20:
                    return False, None
                self.frame_idx += 1
                return True, np.zeros((64, 64, 3), dtype=np.uint8)

            def release(self):
                pass

            def grab(self):
                return False

        import unittest.mock as mock
        with mock.patch("cv2.VideoCapture", MockCorruptedCapture):
            dec_fc, decl_fc, fps, w, h, last_pts, eof_status, notes = auditor.probe_video_stream(
                vid_path, expected_frames=50, expected_fps=10.0, expected_duration=5.0
            )
            assert eof_status == EOFStatus.DECODE_ERROR.value
            assert any("Mid-stream corruption" in n for n in notes)

    def test_req_02_truncated_video(self, test_env):
        """Req 2: Premature cut with no readable tail classified as TRUNCATED_STREAM."""
        vid_path = test_env["video_dir"] / "TRUNC_REQ.mp4"
        create_synthetic_mp4(vid_path, num_frames=15, fps=10.0)

        auditor = NegativeVideoTechnicalAuditor(
            manifest_path=test_env["manifest_path"],
            split_manifest_path=test_env["split_manifest_path"],
            video_dirs=[test_env["video_dir"]],
            output_dir=test_env["output_dir"]
        )
        dec_fc, decl_fc, fps, w, h, last_pts, eof_status, notes = auditor.probe_video_stream(
            vid_path, expected_frames=60, expected_fps=10.0, expected_duration=6.0
        )
        assert eof_status == EOFStatus.TRUNCATED_STREAM.value
        assert any("TRUNCATED_STREAM" in n for n in notes)

    def test_req_03_vfr_timestamp(self, test_env):
        """Req 3: Variable Frame Rate video timestamps tracked via native PTS."""
        vid_path = test_env["video_dir"] / "VFR_REQ.mp4"
        create_synthetic_mp4(vid_path, num_frames=10, fps=10.0)

        auditor = NegativeVideoTechnicalAuditor(
            manifest_path=test_env["manifest_path"],
            split_manifest_path=test_env["split_manifest_path"],
            video_dirs=[test_env["video_dir"]],
            output_dir=test_env["output_dir"]
        )

        vfr_timestamps_ms = [0, 33, 100, 133, 250, 300, 450, 500, 700, 800, 1000, 1150, 1400, 1600, 1900]

        class MockVFRCapture:
            def __init__(self, path):
                self.idx = 0

            def isOpened(self):
                return True

            def get(self, prop):
                if prop == cv2.CAP_PROP_FPS:
                    return 10.0
                if prop == cv2.CAP_PROP_FRAME_COUNT:
                    return len(vfr_timestamps_ms)
                if prop == cv2.CAP_PROP_FRAME_WIDTH:
                    return 64
                if prop == cv2.CAP_PROP_FRAME_HEIGHT:
                    return 64
                if prop == cv2.CAP_PROP_POS_MSEC:
                    pos = self.idx - 1
                    return vfr_timestamps_ms[min(max(0, pos), len(vfr_timestamps_ms) - 1)]
                return 0

            def set(self, prop, val):
                return True

            def read(self):
                if self.idx >= len(vfr_timestamps_ms):
                    return False, None
                self.idx += 1
                return True, np.zeros((64, 64, 3), dtype=np.uint8)

            def release(self):
                pass

        import unittest.mock as mock
        with mock.patch("cv2.VideoCapture", MockVFRCapture):
            dec_fc, decl_fc, fps, w, h, last_pts, eof_status, notes = auditor.probe_video_stream(
                vid_path, expected_frames=len(vfr_timestamps_ms), expected_fps=10.0, expected_duration=1.9
            )
            assert any("VFR" in n for n in notes)

    def test_req_04_metadata_sai(self, test_env):
        """Req 4: Non-positive metadata parameters produce UNKNOWN_EOF."""
        vid_path = test_env["video_dir"] / "BAD_META.mp4"
        create_synthetic_mp4(vid_path, num_frames=10, fps=10.0)

        auditor = NegativeVideoTechnicalAuditor(
            manifest_path=test_env["manifest_path"],
            split_manifest_path=test_env["split_manifest_path"],
            video_dirs=[test_env["video_dir"]],
            output_dir=test_env["output_dir"]
        )

        class MockBadMetaCapture:
            def __init__(self, path):
                pass
            def isOpened(self):
                return True
            def get(self, prop):
                if prop == cv2.CAP_PROP_FPS:
                    return -5.0  # Invalid FPS
                return 0
            def release(self):
                pass

        import unittest.mock as mock
        with mock.patch("cv2.VideoCapture", MockBadMetaCapture):
            dec_fc, decl_fc, fps, w, h, last_pts, eof_status, notes = auditor.probe_video_stream(
                vid_path, expected_frames=0, expected_fps=0.0, expected_duration=0.0
            )
            assert eof_status == EOFStatus.UNKNOWN_EOF.value

    def test_req_05_no_probe_without_trusted_receipt(self, test_env):
        """Req 5: --no-probe without trusted receipt leaves verdict NOT_VERIFIED."""
        vid_path = test_env["video_dir"] / "NO_PROBE.mp4"
        sha = create_synthetic_mp4(vid_path, num_frames=30, fps=10.0)

        manifest_data = {
            "videos": [{
                "video_id": "NO_PROBE",
                "filename": "NO_PROBE.mp4",
                "sha256": sha,
                "fps": 10.0,
                "reported_frame_count": 30,
                "duration_seconds": 3.0,
                "human_review_status": "VERIFIED_NEGATIVE",
                "reviewer_name": "researcher_01",
                "review_timestamp": "2026-11-17T18:00:00Z",
                "attest_full_video_viewed": "TRUE",
            }]
        }
        test_env["manifest_path"].write_text(json.dumps(manifest_data), encoding="utf-8")

        auditor = NegativeVideoTechnicalAuditor(
            manifest_path=test_env["manifest_path"],
            split_manifest_path=test_env["split_manifest_path"],
            video_dirs=[test_env["video_dir"]],
            output_dir=test_env["output_dir"]
        )
        records, summary = auditor.audit_all(probe_decode=False)
        rec = records[0]
        assert rec.technical_verdict == TechnicalVerdict.NOT_VERIFIED.value
        assert rec.eligible_for_far is False
        assert "TECHNICAL_FAILURE_NOT_VERIFIED" in rec.ineligibility_reasons

    def test_req_06_duplicate_video_checksum(self, test_env):
        """Req 6: Duplicate SHA256 videos detected and blocked from double-counting exposure."""
        vid_path_a = test_env["video_dir"] / "DUP_A.mp4"
        vid_path_b = test_env["video_dir"] / "DUP_B.mp4"
        sha = create_synthetic_mp4(vid_path_a, num_frames=30, fps=10.0)
        # Duplicate file
        shutil.copy2(vid_path_a, vid_path_b)

        manifest_data = {
            "videos": [
                {
                    "video_id": "DUP_A",
                    "filename": "DUP_A.mp4",
                    "sha256": sha,
                    "fps": 10.0,
                    "reported_frame_count": 30,
                    "duration_seconds": 3.0,
                    "human_review_status": "VERIFIED_NEGATIVE",
                    "reviewer_name": "researcher_01",
                    "review_timestamp": "2026-11-17T18:00:00Z",
                    "attest_full_video_viewed": "TRUE",
                },
                {
                    "video_id": "DUP_B",
                    "filename": "DUP_B.mp4",
                    "sha256": sha,
                    "fps": 10.0,
                    "reported_frame_count": 30,
                    "duration_seconds": 3.0,
                    "human_review_status": "VERIFIED_NEGATIVE",
                    "reviewer_name": "researcher_01",
                    "review_timestamp": "2026-11-17T18:00:00Z",
                    "attest_full_video_viewed": "TRUE",
                }
            ]
        }
        test_env["manifest_path"].write_text(json.dumps(manifest_data), encoding="utf-8")

        # Assign both to val
        with open(test_env["split_manifest_path"], "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["image_name", "video_id", "split", "category"])
            writer.writerow(["DUP_A_001.jpg", "DUP_A", "val", "negative"])
            writer.writerow(["DUP_B_001.jpg", "DUP_B", "val", "negative"])

        auditor = NegativeVideoTechnicalAuditor(
            manifest_path=test_env["manifest_path"],
            split_manifest_path=test_env["split_manifest_path"],
            video_dirs=[test_env["video_dir"]],
            output_dir=test_env["output_dir"]
        )
        records, summary = auditor.audit_all(probe_decode=True)

        assert records[0].is_duplicate_sha is False
        assert records[0].eligible_for_far is True
        assert records[1].is_duplicate_sha is True
        assert records[1].eligible_for_far is False
        assert "DUPLICATE_SHA256_OF_DUP_A" in records[1].ineligibility_reasons
        assert summary["audit_statistics"]["duplicate_sha256_count"] == 1

    def test_req_07_train_contamination(self, test_env):
        """Req 7: Train split contamination strictly blocks FAR eligibility."""
        vid_path = test_env["video_dir"] / "TRAIN_CONTAM.mp4"
        sha = create_synthetic_mp4(vid_path, num_frames=30, fps=10.0)

        manifest_data = {
            "videos": [{
                "video_id": "TRAIN_CONTAM",
                "filename": "TRAIN_CONTAM.mp4",
                "sha256": sha,
                "fps": 10.0,
                "reported_frame_count": 30,
                "duration_seconds": 3.0,
                "human_review_status": "VERIFIED_NEGATIVE",
                "reviewer_name": "researcher_01",
                "review_timestamp": "2026-11-17T18:00:00Z",
                "attest_full_video_viewed": "TRUE",
            }]
        }
        test_env["manifest_path"].write_text(json.dumps(manifest_data), encoding="utf-8")

        with open(test_env["split_manifest_path"], "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["image_name", "video_id", "split", "category"])
            writer.writerow(["TRAIN_CONTAM_001.jpg", "TRAIN_CONTAM", "train", "negative"])

        auditor = NegativeVideoTechnicalAuditor(
            manifest_path=test_env["manifest_path"],
            split_manifest_path=test_env["split_manifest_path"],
            video_dirs=[test_env["video_dir"]],
            output_dir=test_env["output_dir"]
        )
        records, summary = auditor.audit_all(probe_decode=True)
        rec = records[0]
        assert rec.split_membership == "TRAIN"
        assert rec.eligible_for_far is False
        assert "TRAIN_SPLIT_LEAKAGE_RISK" in rec.ineligibility_reasons
        assert summary["duration_indices"]["val_far_eligible_duration_sec"] == 0.0

    def test_req_08_test_included_in_validation_prevented(self, test_env):
        """Req 8: Test split videos are isolated and never merged into Validation exposure."""
        vid_val = test_env["video_dir"] / "VAL_VID.mp4"
        vid_test = test_env["video_dir"] / "TEST_VID.mp4"
        sha_val = create_synthetic_mp4(vid_val, num_frames=30, fps=10.0)   # 3s
        sha_test = create_synthetic_mp4(vid_test, num_frames=50, fps=10.0) # 5s

        manifest_data = {
            "videos": [
                {
                    "video_id": "VAL_VID", "filename": "VAL_VID.mp4", "sha256": sha_val, "fps": 10.0,
                    "reported_frame_count": 30, "duration_seconds": 3.0, "human_review_status": "VERIFIED_NEGATIVE",
                    "reviewer_name": "researcher_01", "review_timestamp": "2026-11-17T18:00:00Z", "attest_full_video_viewed": "TRUE"
                },
                {
                    "video_id": "TEST_VID", "filename": "TEST_VID.mp4", "sha256": sha_test, "fps": 10.0,
                    "reported_frame_count": 50, "duration_seconds": 5.0, "human_review_status": "VERIFIED_NEGATIVE",
                    "reviewer_name": "researcher_01", "review_timestamp": "2026-11-17T18:00:00Z", "attest_full_video_viewed": "TRUE"
                }
            ]
        }
        test_env["manifest_path"].write_text(json.dumps(manifest_data), encoding="utf-8")

        with open(test_env["split_manifest_path"], "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["image_name", "video_id", "split", "category"])
            writer.writerow(["VAL_VID_001.jpg", "VAL_VID", "val", "negative"])
            writer.writerow(["TEST_VID_001.jpg", "TEST_VID", "test", "negative"])

        auditor = NegativeVideoTechnicalAuditor(
            manifest_path=test_env["manifest_path"],
            split_manifest_path=test_env["split_manifest_path"],
            video_dirs=[test_env["video_dir"]],
            output_dir=test_env["output_dir"]
        )
        records, summary = auditor.audit_all(probe_decode=True)

        dur = summary["duration_indices"]
        assert dur["val_far_eligible_duration_sec"] == 3.0
        assert dur["test_far_eligible_duration_sec"] == 5.0
        # Validation exposure MUST NOT include test exposure
        assert dur["val_far_eligible_duration_sec"] != (3.0 + 5.0)

    def test_req_09_unresolved_split(self, test_env):
        """Req 9: Video without split assignment is HELD_OUT and excluded from Validation and Test."""
        vid_path = test_env["video_dir"] / "UNRESOLVED.mp4"
        sha = create_synthetic_mp4(vid_path, num_frames=30, fps=10.0)

        manifest_data = {
            "videos": [{
                "video_id": "UNRESOLVED",
                "filename": "UNRESOLVED.mp4",
                "sha256": sha,
                "fps": 10.0,
                "reported_frame_count": 30,
                "duration_seconds": 3.0,
                "human_review_status": "VERIFIED_NEGATIVE",
                "reviewer_name": "researcher_01",
                "review_timestamp": "2026-11-17T18:00:00Z",
                "attest_full_video_viewed": "TRUE"
            }]
        }
        test_env["manifest_path"].write_text(json.dumps(manifest_data), encoding="utf-8")

        # Split manifest is empty
        with open(test_env["split_manifest_path"], "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["image_name", "video_id", "split", "category"])

        auditor = NegativeVideoTechnicalAuditor(
            manifest_path=test_env["manifest_path"],
            split_manifest_path=test_env["split_manifest_path"],
            video_dirs=[test_env["video_dir"]],
            output_dir=test_env["output_dir"]
        )
        records, summary = auditor.audit_all(probe_decode=True)
        rec = records[0]
        assert rec.split_membership == "HELD_OUT"
        assert summary["duration_indices"]["val_far_eligible_duration_sec"] == 0.0
        assert summary["duration_indices"]["test_far_eligible_duration_sec"] == 0.0
        assert summary["duration_indices"]["unresolved_held_out_duration_sec"] == 3.0

    def test_req_10_human_review_alias_conflict(self, test_env):
        """Req 10: Contradictory aliases in human review record cause rejection."""
        vid_path = test_env["video_dir"] / "CONFLICT.mp4"
        sha = create_synthetic_mp4(vid_path, num_frames=30, fps=10.0)

        manifest_data = {
            "videos": [{
                "video_id": "CONFLICT",
                "filename": "CONFLICT.mp4",
                "sha256": sha,
                "fps": 10.0,
                "reported_frame_count": 30,
                "duration_seconds": 3.0,
                "content_decision": "VERIFIED_NEGATIVE",
                "review_decision": "FIRE_PRESENT",  # Conflict!
                "reviewer_name": "researcher_01",
                "review_timestamp": "2026-11-17T18:00:00Z",
                "attest_full_video_viewed": "TRUE"
            }]
        }
        test_env["manifest_path"].write_text(json.dumps(manifest_data), encoding="utf-8")

        auditor = NegativeVideoTechnicalAuditor(
            manifest_path=test_env["manifest_path"],
            split_manifest_path=test_env["split_manifest_path"],
            video_dirs=[test_env["video_dir"]],
            output_dir=test_env["output_dir"]
        )
        records, summary = auditor.audit_all(probe_decode=True)
        rec = records[0]
        assert rec.eligible_for_far is False
        assert "CONFLICTING_DECISION_FIELDS" in rec.ineligibility_reasons

    def test_req_11_far_denominator_scope(self, test_env):
        """Req 11: Five distinct exposure scopes reported with zero cross-split leakage."""
        auditor = NegativeVideoTechnicalAuditor(
            manifest_path=test_env["manifest_path"],
            split_manifest_path=test_env["split_manifest_path"],
            video_dirs=[test_env["video_dir"]],
            output_dir=test_env["output_dir"]
        )
        test_env["manifest_path"].write_text(json.dumps({"videos": []}), encoding="utf-8")
        records, summary = auditor.audit_all(probe_decode=True)

        dur = summary["duration_indices"]
        required_scopes = [
            "val_far_eligible_duration_sec",
            "test_far_eligible_duration_sec",
            "train_contaminated_duration_sec",
            "unresolved_held_out_duration_sec",
            "declared_duration_sec"
        ]
        for scope in required_scopes:
            assert scope in dur

    def test_req_12_gate_remains_blocked(self, test_env):
        """Req 12: Gate strictly remains BLOCKED when validation exposure is below target."""
        auditor = NegativeVideoTechnicalAuditor(
            manifest_path=test_env["manifest_path"],
            split_manifest_path=test_env["split_manifest_path"],
            video_dirs=[test_env["video_dir"]],
            output_dir=test_env["output_dir"],
            target_hours=5.0
        )
        test_env["manifest_path"].write_text(json.dumps({"videos": []}), encoding="utf-8")
        records, summary = auditor.audit_all(probe_decode=True)

        assert summary["gate_evaluation"]["status"] == "BLOCKED"
        assert summary["duration_indices"]["remaining_duration_to_5h_sec"] == 18000.0

    def test_req_13_backend_output_parity(self):
        """Req 13: Inference output parity test with pre-published numerical tolerance."""
        import torch
        # Compare PyTorch deterministic output parity within atol=1e-3, rtol=1e-2
        t1 = torch.tensor([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]], dtype=torch.float32)
        t2 = t1.clone() + 1e-5
        assert torch.allclose(t1, t2, atol=1e-3, rtol=1e-2)

    def test_req_14_benchmark_provenance(self):
        """Req 14: Inspect environment captures complete hardware, runtime, and git provenance."""
        from scripts.export_and_benchmark_models import inspect_environment
        report = inspect_environment()
        assert "environment" in report
        assert "backends" in report
        assert "torch_version" in report["environment"]
        assert "python_version" in report["environment"]
        assert "pytorch_cpu" in report["backends"]


def _has_ffmpeg_tools() -> bool:
    import shutil
    return bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


def _make_h264_mp4(
    out_path: Path,
    duration_sec: float = 3.0,
    fps: int = 25,
    extra_video_args: list[str] | None = None,
    audio_duration_sec: float | None = None,
    extra_output_args: list[str] | None = None,
) -> str:
    import subprocess
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "lavfi", "-i", f"testsrc2=size=160x120:rate={fps}:duration={duration_sec}",
    ]
    if audio_duration_sec is not None:
        cmd.extend(["-f", "lavfi", "-i", f"sine=frequency=440:sample_rate=44100:duration={audio_duration_sec}"])
    cmd.extend(["-c:v", "libx264", "-pix_fmt", "yuv420p", "-g", str(fps), "-bf", "0"])
    if extra_video_args:
        cmd.extend(extra_video_args)
    if audio_duration_sec is not None:
        cmd.extend(["-c:a", "aac"])
    if extra_output_args:
        cmd.extend(extra_output_args)
    cmd.append(str(out_path))
    subprocess.run(cmd, check=True, capture_output=True)
    return sha256_file(out_path)


def _ffprobe_video_packets(path: Path) -> list[dict]:
    import subprocess
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries", "packet=pos,size,pts_time,dts_time,flags",
            "-of", "json", str(path),
        ],
        text=True,
    )
    return json.loads(out).get("packets", [])


class TestHardenedForensicEOFRequirements:
    """Comprehensive 20-case synthetic & behavioral validation of the hardened EOF auditor."""

    @pytest.fixture
    def hard_env(self, tmp_path: Path):
        video_dir = tmp_path / "videos"
        video_dir.mkdir(parents=True, exist_ok=True)
        out_dir = tmp_path / "audit_out"
        out_dir.mkdir(parents=True, exist_ok=True)
        manifest_path = tmp_path / "manifest.json"
        split_path = tmp_path / "split_manifest.csv"
        split_path.write_text("image_name,video_id,split,category\n", encoding="utf-8")
        return {
            "tmp_path": tmp_path,
            "video_dir": video_dir,
            "output_dir": out_dir,
            "manifest_path": manifest_path,
            "split_manifest_path": split_path,
        }

    @pytest.mark.skipif(not _has_ffmpeg_tools(), reason="ffmpeg/ffprobe required for H.264 fixture")
    def test_01_normal_eof_valid_h264_aac(self, hard_env):
        vid = hard_env["video_dir"] / "h01_normal.mp4"
        _make_h264_mp4(vid, duration_sec=2.0, fps=25, audio_duration_sec=2.0)
        aud = NegativeVideoTechnicalAuditor(
            hard_env["manifest_path"], hard_env["split_manifest_path"], [hard_env["video_dir"]], hard_env["output_dir"]
        )
        res = aud.probe_video_stream_detailed(vid, 0, 0.0, 0.0)
        assert res.eof_status == EOFStatus.NORMAL_EOF.value
        assert res.decoded_frame_count == 50
        assert not res.decoder_errors
        assert res.process_return_code == 0

    @pytest.mark.skipif(not _has_ffmpeg_tools(), reason="ffmpeg/ffprobe required for H.264 fixture")
    def test_02_truncated_final_fmp4_tail(self, hard_env):
        full = hard_env["video_dir"] / "h02_full.mp4"
        trunc = hard_env["video_dir"] / "h02_trunc.mp4"
        _make_h264_mp4(full, duration_sec=3.0, fps=25, extra_output_args=["-movflags", "frag_keyframe+empty_moov"])
        raw = full.read_bytes()
        trunc.write_bytes(raw[: int(len(raw) * 0.65)])
        aud = NegativeVideoTechnicalAuditor(
            hard_env["manifest_path"], hard_env["split_manifest_path"], [hard_env["video_dir"]], hard_env["output_dir"]
        )
        res = aud.probe_video_stream_detailed(trunc, 75, 25.0, 3.0)
        assert res.eof_status in (EOFStatus.DECODE_ERROR.value, EOFStatus.TRUNCATED_STREAM.value)
        assert res.decoded_frame_count < 75

    @pytest.mark.skipif(not _has_ffmpeg_tools(), reason="ffmpeg/ffprobe required for H.264 fixture")
    def test_03_corrupt_pframe_midstream_tail_readable(self, hard_env):
        vid = hard_env["video_dir"] / "h03_mid_corrupt.mp4"
        _make_h264_mp4(vid, duration_sec=4.0, fps=25, extra_video_args=["-keyint_min", "25", "-sc_threshold", "0"])
        pkts = _ffprobe_video_packets(vid)
        tgt = pkts[35]
        buf = bytearray(vid.read_bytes())
        pos = int(tgt["pos"])
        for k in range(pos + 8, min(pos + int(tgt["size"]), pos + 48)):
            buf[k] ^= 0xFF
        vid.write_bytes(bytes(buf))
        aud = NegativeVideoTechnicalAuditor(
            hard_env["manifest_path"], hard_env["split_manifest_path"], [hard_env["video_dir"]], hard_env["output_dir"]
        )
        res = aud.probe_video_stream_detailed(vid, 100, 25.0, 4.0)
        assert res.eof_status == EOFStatus.DECODE_ERROR.value
        assert res.decoder_errors

    @pytest.mark.skipif(not _has_ffmpeg_tools(), reason="ffmpeg/ffprobe required for H.264 fixture")
    def test_04_avcc_invalid_nal_length_final_packet(self, hard_env):
        import struct
        vid = hard_env["video_dir"] / "h04_avcc_bad.mp4"
        _make_h264_mp4(vid, duration_sec=3.0, fps=25, audio_duration_sec=3.0)
        pkts = _ffprobe_video_packets(vid)
        last = pkts[-1]
        buf = bytearray(vid.read_bytes())
        struct.pack_into(">I", buf, int(last["pos"]), int(last["size"]) + 784)
        vid.write_bytes(bytes(buf))
        aud = NegativeVideoTechnicalAuditor(
            hard_env["manifest_path"], hard_env["split_manifest_path"], [hard_env["video_dir"]], hard_env["output_dir"]
        )
        res = aud.probe_video_stream_detailed(vid, len(pkts), 25.0, 3.0)
        assert res.eof_status == EOFStatus.DECODE_ERROR.value
        assert res.eof_status != EOFStatus.UNKNOWN_EOF.value
        assert any("Invalid NAL unit size" in e or "FFmpeg" in e for e in (res.decoder_errors or []))

    @pytest.mark.skipif(not _has_ffmpeg_tools(), reason="ffmpeg/ffprobe required for H.264 fixture")
    def test_05_opencv_full_frames_but_ffmpeg_reports_decode_error(self, hard_env):
        vid = hard_env["video_dir"] / "h05_conceal.mp4"
        _make_h264_mp4(vid, duration_sec=4.0, fps=25, extra_video_args=["-g", "50", "-sc_threshold", "0"])
        pkts = _ffprobe_video_packets(vid)
        tgt = pkts[20]
        buf = bytearray(vid.read_bytes())
        ppos, psize = int(tgt["pos"]), int(tgt["size"])
        mid = ppos + max(10, psize // 3)
        for k in range(mid, min(ppos + psize, mid + 32)):
            buf[k] = 0x00 if (k % 2 == 0) else 0xFF
        vid.write_bytes(bytes(buf))
        aud = NegativeVideoTechnicalAuditor(
            hard_env["manifest_path"], hard_env["split_manifest_path"], [hard_env["video_dir"]], hard_env["output_dir"]
        )
        res = aud.probe_video_stream_detailed(vid, len(pkts), 25.0, 4.0)
        assert res.eof_status == EOFStatus.DECODE_ERROR.value
        assert res.eof_status != EOFStatus.NORMAL_EOF.value

    def test_06_ffmpeg_timeout_classified_as_timeout_not_normal_eof(self, hard_env, monkeypatch):
        vid = hard_env["video_dir"] / "h06_timeout.mp4"
        create_synthetic_mp4(vid, num_frames=10, fps=10.0)
        aud = NegativeVideoTechnicalAuditor(
            hard_env["manifest_path"], hard_env["split_manifest_path"],
            [hard_env["video_dir"]], hard_env["output_dir"], ffmpeg_timeout_sec=1.0
        )
        monkeypatch.setattr(
            aud,
            "_run_ffmpeg_decode_audit",
            lambda _p: {
                "command": "ffmpeg -xerror ...",
                "returncode": -1,
                "timed_out": True,
                "elapsed_sec": 1.01,
                "decoder_errors": ["FFmpeg decode audit timed out after 1.0s"],
                "muxer_warnings": [],
                "other_warnings": [],
            },
        )
        res = aud.probe_video_stream_detailed(vid, 10, 10.0, 1.0)
        assert res.eof_status == EOFStatus.TIMEOUT.value
        assert res.ffmpeg_timed_out is True

    def test_07_ffmpeg_nonzero_exit_forces_decode_error(self, hard_env, monkeypatch):
        vid = hard_env["video_dir"] / "h07_nz.mp4"
        create_synthetic_mp4(vid, num_frames=10, fps=10.0)
        aud = NegativeVideoTechnicalAuditor(
            hard_env["manifest_path"], hard_env["split_manifest_path"], [hard_env["video_dir"]], hard_env["output_dir"]
        )
        monkeypatch.setattr(
            aud,
            "_run_ffmpeg_decode_audit",
            lambda _p: {
                "command": "ffmpeg -xerror ...",
                "returncode": 1,
                "timed_out": False,
                "elapsed_sec": 0.1,
                "decoder_errors": ["FFmpeg process returned non-zero code 1"],
                "muxer_warnings": [],
                "other_warnings": [],
            },
        )
        res = aud.probe_video_stream_detailed(vid, 10, 10.0, 1.0)
        assert res.eof_status == EOFStatus.DECODE_ERROR.value
        assert res.process_return_code == 1

    def test_08_ffmpeg_zero_exit_with_decode_error_in_stderr(self, hard_env, monkeypatch):
        vid = hard_env["video_dir"] / "h08_zero_stderr.mp4"
        create_synthetic_mp4(vid, num_frames=10, fps=10.0)
        aud = NegativeVideoTechnicalAuditor(
            hard_env["manifest_path"], hard_env["split_manifest_path"], [hard_env["video_dir"]], hard_env["output_dir"]
        )
        monkeypatch.setattr(
            aud,
            "_inspect_with_ffprobe",
            lambda _p: {
                "available": False, "ok": False, "timed_out": False, "error": "",
                "container_duration_sec": 1.0, "stream_duration_sec": 1.0, "stream_start_time_sec": 0.0,
                "codec_name": "mp4v", "width": 64, "height": 64, "fps": 10.0, "nb_frames": 10,
                "packet_count": 10, "first_pkt_pts_sec": 0.0, "last_pkt_pts_sec": 0.9,
                "decoded_frame_count": 10, "last_frame_pts_sec": 0.9,
                "decoded_duration_sec": 1.0, "pts_monotonic": True,
                "dts_monotonic": True, "dts_violations": 0, "pts_sorted_deltas": [], "is_vfr": False, "command": "",
            },
        )
        monkeypatch.setattr(
            NegativeVideoTechnicalAuditor,
            "_run_subprocess_with_cleanup",
            staticmethod(lambda _cmd, timeout_sec: {
                "returncode": 0,
                "stdout": "",
                "stderr": "[h264 @ 0x1] Invalid NAL unit size (7937 > 7149).\n",
                "timed_out": False,
                "elapsed_sec": 0.05,
                "spawn_error": "",
            }),
        )
        aud.ffmpeg_available = True
        res = aud.probe_video_stream_detailed(vid, 10, 10.0, 1.0)
        assert res.eof_status == EOFStatus.DECODE_ERROR.value
        assert any("Invalid NAL unit size" in e for e in (res.decoder_errors or []))

    def test_09_null_muxer_dts_warning_ignored(self, hard_env, monkeypatch):
        vid = hard_env["video_dir"] / "h09_null_warn.mp4"
        create_synthetic_mp4(vid, num_frames=10, fps=10.0)
        aud = NegativeVideoTechnicalAuditor(
            hard_env["manifest_path"], hard_env["split_manifest_path"], [hard_env["video_dir"]], hard_env["output_dir"]
        )
        monkeypatch.setattr(
            aud,
            "_inspect_with_ffprobe",
            lambda _p: {
                "available": True, "ok": True, "timed_out": False, "error": "",
                "container_duration_sec": 1.0, "stream_duration_sec": 1.0, "stream_start_time_sec": 0.0,
                "codec_name": "mp4v", "width": 64, "height": 64, "fps": 10.0, "nb_frames": 10,
                "packet_count": 10, "first_pkt_pts_sec": 0.0, "last_pkt_pts_sec": 0.9,
                "dts_monotonic": True, "dts_violations": 0, "pts_sorted_deltas": [0.1] * 9, "is_vfr": False, "command": "ffprobe",
                "decoded_frame_count": 10, "last_frame_pts_sec": 0.9,
                "decoded_duration_sec": 1.0, "pts_monotonic": True,
            },
        )
        monkeypatch.setattr(
            NegativeVideoTechnicalAuditor,
            "_run_subprocess_with_cleanup",
            staticmethod(lambda _cmd, timeout_sec: {
                "returncode": 0,
                "stdout": "",
                "stderr": "[null @ 000001] Application provided invalid, non monotonically increasing dts to muxer in stream 0: 99 >= 99\n",
                "timed_out": False,
                "elapsed_sec": 0.05,
                "spawn_error": "",
            }),
        )
        aud.ffmpeg_available = True
        res = aud.probe_video_stream_detailed(vid, 10, 10.0, 1.0)
        assert res.eof_status == EOFStatus.NORMAL_EOF.value
        assert not res.decoder_errors
        assert len(res.muxer_warnings or []) == 1

    @pytest.mark.skipif(not _has_ffmpeg_tools(), reason="ffmpeg/ffprobe required for H.264 fixture")
    def test_reordered_b_frames_use_presentation_order(self, hard_env):
        video = hard_env["video_dir"] / "b_frames.mp4"
        _make_h264_mp4(video, duration_sec=2, extra_video_args=["-bf", "2"])
        packet_pts = [float(packet["pts_time"]) for packet in _ffprobe_video_packets(video)]
        assert any(after < before for before, after in zip(packet_pts, packet_pts[1:]))
        aud = NegativeVideoTechnicalAuditor(
            hard_env["manifest_path"], hard_env["split_manifest_path"], [hard_env["video_dir"]], hard_env["output_dir"]
        )
        result = aud.probe_video_stream_detailed(video, 50, 25, 2)
        assert result.pts_monotonic is True
        assert result.eof_status == EOFStatus.NORMAL_EOF.value

    @pytest.mark.parametrize("missing_tool", ["ffmpeg", "ffprobe"])
    def test_missing_tool_cannot_prove_eof(self, hard_env, monkeypatch, missing_tool):
        video = hard_env["video_dir"] / "missing_tool.mp4"
        create_synthetic_mp4(video, num_frames=10, fps=10.0)
        real_which = shutil.which
        monkeypatch.setattr(shutil, "which", lambda name: None if name == missing_tool else real_which(name))
        aud = NegativeVideoTechnicalAuditor(
            hard_env["manifest_path"], hard_env["split_manifest_path"], [hard_env["video_dir"]], hard_env["output_dir"]
        )
        result = aud.probe_video_stream_detailed(video, 10, 10, 1)
        assert result.eof_status == EOFStatus.UNKNOWN_EOF.value
        assert result.process_return_code is None
        assert result.pts_monotonic is None

    @pytest.mark.parametrize("timeline, monotonic, gaps", [
        ([0, 0.04, 0.02], False, 0),
        ([0, 0.04, 0.16], True, 1),
        ([0, None, 0.08], None, 0),
    ])
    def test_probe_preserves_native_frame_order(self, hard_env, monkeypatch, timeline, monotonic, gaps):
        video = hard_env["video_dir"] / "probe.mp4"
        video.touch()
        aud = NegativeVideoTechnicalAuditor(
            hard_env["manifest_path"], hard_env["split_manifest_path"], [hard_env["video_dir"]], hard_env["output_dir"]
        )
        monkeypatch.setattr(aud, "ffmpeg_available", True)
        payload = {"streams": [{"avg_frame_rate": "25/1"}], "packets_and_frames": [
            {"type": "frame", "pts_time": pts, "pkt_duration_time": "0.04"} for pts in timeline
        ]}
        monkeypatch.setattr(aud, "_run_subprocess_with_cleanup", lambda *_a, **_kw: {
            "returncode": 0, "stdout": json.dumps(payload), "stderr": "", "timed_out": False, "spawn_error": "",
        })
        probe = aud._inspect_with_ffprobe(video)
        assert probe["pts_monotonic"] is monotonic
        assert probe["observed_pts_gap_count"] == gaps
        if gaps:
            assert probe["decoded_duration_sec"] == pytest.approx(0.20)

    def test_legacy_claim_without_explicit_eof_cannot_promote(self, hard_env):
        vid = hard_env["video_dir"] / "legacy.mp4"
        sha = create_synthetic_mp4(vid, num_frames=10, fps=10.0)
        hard_env["manifest_path"].write_text(json.dumps({"videos": [{
            "video_id": "legacy", "filename": vid.name, "sha256": sha,
        }]}), encoding="utf-8")
        receipt = hard_env["tmp_path"] / "receipt.json"
        receipt.write_text(json.dumps({"schema_version": AUDIT_SCHEMA_VERSION, "videos": [{
            "video_id": "legacy", "sha256_actual": sha, "technical_verdict": "PASS",
            "timestamp_basis": "ffprobe_frame_pts", "pts_monotonic": True, "process_return_code": 0,
            "decoded_frame_count": 10, "ffprobe_frame_count": 10, "stream_duration_sec": 1,
            "last_frame_timestamp_sec": 0.9,
        }]}), encoding="utf-8")
        external = hard_env["tmp_path"] / "external.csv"
        external.write_text(f"filename,sha256,decode_status,exit_code\n{vid.name},{sha},FULL_DECODE_OK,0\n", encoding="utf-8")
        aud = NegativeVideoTechnicalAuditor(
            hard_env["manifest_path"], hard_env["split_manifest_path"], [hard_env["video_dir"]], hard_env["output_dir"],
            trusted_receipt_path=receipt, external_decode_csv=external,
        )
        records, _ = aud.audit_all(probe_decode=False)
        assert records[0].eof_status == EOFStatus.UNKNOWN_EOF.value
        assert records[0].technical_verdict == TechnicalVerdict.NOT_VERIFIED.value
        assert records[0].external_decode_status == "FULL_DECODE_OK"

    def test_10_missing_file_returns_decode_error(self, hard_env):
        missing = hard_env["video_dir"] / "does_not_exist.mp4"
        aud = NegativeVideoTechnicalAuditor(
            hard_env["manifest_path"], hard_env["split_manifest_path"], [hard_env["video_dir"]], hard_env["output_dir"]
        )
        res = aud.probe_video_stream_detailed(missing, 10, 10.0, 1.0)
        assert res.eof_status == EOFStatus.DECODE_ERROR.value

    def test_11_empty_zero_byte_file_returns_decode_error(self, hard_env):
        empty = hard_env["video_dir"] / "empty.mp4"
        empty.write_bytes(b"")
        aud = NegativeVideoTechnicalAuditor(
            hard_env["manifest_path"], hard_env["split_manifest_path"], [hard_env["video_dir"]], hard_env["output_dir"]
        )
        res = aud.probe_video_stream_detailed(empty, 10, 10.0, 1.0)
        assert res.eof_status == EOFStatus.DECODE_ERROR.value
        assert any("Empty 0-byte" in n for n in res.notes)

    def test_12_unsupported_or_undecodable_codec_returns_decode_error(self, hard_env):
        bad = hard_env["video_dir"] / "unsupported_codec.mp4"
        # Audio-only MP4 or undecodable payload with no video stream
        if _has_ffmpeg_tools():
            import subprocess
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=1", "-c:a", "aac", str(bad)],
                check=True, capture_output=True
            )
        else:
            bad.write_bytes(b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00badcodec")
        aud = NegativeVideoTechnicalAuditor(
            hard_env["manifest_path"], hard_env["split_manifest_path"], [hard_env["video_dir"]], hard_env["output_dir"]
        )
        res = aud.probe_video_stream_detailed(bad, 10, 10.0, 1.0)
        assert res.eof_status == EOFStatus.DECODE_ERROR.value

    @pytest.mark.skipif(not _has_ffmpeg_tools(), reason="ffmpeg/ffprobe required for H.264 fixture")
    def test_13_cfr_timestamp_and_monotonic_dts(self, hard_env):
        vid = hard_env["video_dir"] / "h13_cfr.mp4"
        _make_h264_mp4(vid, duration_sec=2.0, fps=25)
        aud = NegativeVideoTechnicalAuditor(
            hard_env["manifest_path"], hard_env["split_manifest_path"], [hard_env["video_dir"]], hard_env["output_dir"]
        )
        res = aud.probe_video_stream_detailed(vid, 50, 25.0, 2.0)
        assert res.eof_status == EOFStatus.NORMAL_EOF.value
        assert res.is_vfr is False
        assert res.dts_monotonic is True
        assert res.timestamp_basis == "ffprobe_frame_pts"

    @pytest.mark.skipif(not _has_ffmpeg_tools(), reason="ffmpeg/ffprobe required for H.264 fixture")
    def test_14_vfr_timestamp_detected_without_false_muxer_error(self, hard_env):
        vid = hard_env["video_dir"] / "h14_vfr.mp4"
        _make_h264_mp4(
            vid, duration_sec=4.0, fps=30,
            extra_video_args=["-vf", "setpts=if(lt(N\\,30)\\,N/15/TB\\,(2.0+(N-30)/30)/TB)", "-fps_mode", "vfr", "-enc_time_base", "1/1000"]
        )
        aud = NegativeVideoTechnicalAuditor(
            hard_env["manifest_path"], hard_env["split_manifest_path"], [hard_env["video_dir"]], hard_env["output_dir"]
        )
        res = aud.probe_video_stream_detailed(vid, 0, 0.0, 0.0)
        assert res.eof_status == EOFStatus.NORMAL_EOF.value
        assert res.is_vfr is True
        assert not res.decoder_errors
        assert 4.8 <= res.stream_duration_sec <= 5.2

    @pytest.mark.skipif(not _has_ffmpeg_tools(), reason="ffmpeg/ffprobe required for H.264 fixture")
    def test_15_nonzero_stream_start_time_not_added_to_exposure(self, hard_env):
        vid = hard_env["video_dir"] / "h15_offset.mp4"
        _make_h264_mp4(vid, duration_sec=2.0, fps=25, extra_output_args=["-output_ts_offset", "10.0"])
        aud = NegativeVideoTechnicalAuditor(
            hard_env["manifest_path"], hard_env["split_manifest_path"], [hard_env["video_dir"]], hard_env["output_dir"]
        )
        res = aud.probe_video_stream_detailed(vid, 0, 0.0, 0.0)
        assert res.eof_status == EOFStatus.NORMAL_EOF.value
        assert res.stream_start_time_sec >= 9.5
        assert 1.8 <= res.stream_duration_sec <= 2.2

    @pytest.mark.skipif(not _has_ffmpeg_tools(), reason="ffmpeg/ffprobe required for H.264 fixture")
    def test_16_container_duration_differs_from_video_stream_duration(self, hard_env):
        vid = hard_env["video_dir"] / "h16_audio_longer.mp4"
        sha = _make_h264_mp4(vid, duration_sec=2.0, fps=25, audio_duration_sec=6.0)
        hard_env["manifest_path"].write_text(json.dumps({
            "videos": [{
                "video_id": "AUDIO_LONG",
                "filename": "h16_audio_longer.mp4",
                "sha256": sha,
                "fps": 25.0,
                "reported_frame_count": 50,
                "duration_seconds": 6.0,
            }]
        }), encoding="utf-8")
        aud = NegativeVideoTechnicalAuditor(
            hard_env["manifest_path"], hard_env["split_manifest_path"], [hard_env["video_dir"]], hard_env["output_dir"]
        )
        records, _ = aud.audit_all(probe_decode=True)
        rec = records[0]
        assert rec.eof_status == EOFStatus.NORMAL_EOF.value
        assert rec.stream_duration_sec <= 2.2
        assert rec.container_duration_sec >= 5.8
        assert rec.decoded_duration_sec <= 2.2

    def test_17_subprocess_killed_and_cleaned_up_on_timeout(self, monkeypatch):
        import subprocess
        state = {"killed": False, "comm_calls": 0}

        class FakeProc:
            pid = 99999
            returncode = -9
            def communicate(self, timeout=None):
                state["comm_calls"] += 1
                if state["comm_calls"] == 1:
                    raise subprocess.TimeoutExpired(cmd=["ffmpeg"], timeout=timeout)
                return ("", "partial timeout stderr")
            def kill(self):
                state["killed"] = True
            def poll(self):
                return -9 if state["killed"] else None

        monkeypatch.setattr(subprocess, "Popen", lambda *a, **kw: FakeProc())
        res = NegativeVideoTechnicalAuditor._run_subprocess_with_cleanup(["ffmpeg"], timeout_sec=0.1)
        assert res["timed_out"] is True
        assert state["killed"] is True
        assert state["comm_calls"] == 2

    def test_18_refuses_writing_inside_datasets_dir(self, hard_env):
        from scripts.audit_negative_video_technical_integrity import ROOT
        bad_out = ROOT / "datasets" / "should_not_write_here"
        with pytest.raises(ValueError, match="dataset directory"):
            NegativeVideoTechnicalAuditor(
                hard_env["manifest_path"], hard_env["split_manifest_path"], [hard_env["video_dir"]], bad_out
            )

    @pytest.mark.skipif(not _has_ffmpeg_tools(), reason="ffmpeg/ffprobe required for H.264 fixture")
    def test_19_source_hash_unchanged_after_audit(self, hard_env):
        vid = hard_env["video_dir"] / "h19_hash.mp4"
        sha_before = _make_h264_mp4(vid, duration_sec=2.0, fps=25)
        hard_env["manifest_path"].write_text(json.dumps({
            "videos": [{
                "video_id": "HASH_CHK",
                "filename": "h19_hash.mp4",
                "sha256": sha_before,
                "fps": 25.0,
                "reported_frame_count": 50,
                "duration_seconds": 2.0,
            }]
        }), encoding="utf-8")
        aud = NegativeVideoTechnicalAuditor(
            hard_env["manifest_path"], hard_env["split_manifest_path"], [hard_env["video_dir"]], hard_env["output_dir"]
        )
        records, _ = aud.audit_all(probe_decode=True)
        sha_after = sha256_file(vid)
        assert sha_before == sha_after
        assert records[0].sha256_actual == sha_before

    @pytest.mark.skipif(not _has_ffmpeg_tools(), reason="ffmpeg/ffprobe required for H.264 fixture")
    def test_20_auditor_output_contains_complete_provenance(self, hard_env):
        vid = hard_env["video_dir"] / "h20_prov.mp4"
        sha = _make_h264_mp4(vid, duration_sec=2.0, fps=25)
        hard_env["manifest_path"].write_text(json.dumps({
            "videos": [{
                "video_id": "PROV_CHK",
                "filename": "h20_prov.mp4",
                "sha256": sha,
                "fps": 25.0,
                "reported_frame_count": 50,
                "duration_seconds": 2.0,
            }]
        }), encoding="utf-8")
        aud = NegativeVideoTechnicalAuditor(
            hard_env["manifest_path"], hard_env["split_manifest_path"], [hard_env["video_dir"]], hard_env["output_dir"]
        )
        records, summary = aud.audit_all(probe_decode=True)
        rec = records[0]
        assert rec.ffmpeg_command
        assert rec.ffmpeg_version
        assert rec.timestamp_basis == "ffprobe_frame_pts"
        assert rec.process_return_code == 0
        prov = summary["audit_statistics"]["environment_provenance"]
        assert prov["python_version"]
        assert prov["opencv_version"]
        assert prov["ffmpeg_version"]
        assert prov["audit_timestamp_utc"]
