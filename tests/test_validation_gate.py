#!/usr/bin/env python3
"""Comprehensive test suite for the Validation Gate Auditor.

Verifies all 13 mandatory scientific gate conditions:
1. Reviewer identity mismatch / self-verification forbidden.
2. Missing timestamps.
3. Timestamp outside video duration.
4. Event disagreement (timing delta > 0.5s or non-confirm decision).
5. Invalid decision string.
6. Duplicate reviewer / disallowed reviewer identity.
7. Missing full-view attestation.
8. SHA-256 hash mismatch.
9. Truncated video excluded from exposure.
10. Unknown EOF excluded from exposure.
11. Exposure below 5 hours strictly blocks gate.
12. Test split contamination rejected in validation.
13. Invalid provenance detected and flagged.
"""
from __future__ import annotations

import csv
import errno
import hashlib
import json
import os
import shutil
import stat
import sys
import threading
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.validate_week6_gate import (
    DISALLOWED_REVIEWERS,
    EXPECTED_VAL_NEG_VIDEOS,
    SOP_ONSET_TOLERANCE_SEC,
    TARGET_FAR_EXPOSURE_SEC,
    TARGET_POSITIVE_EVENTS,
    ValidationInputError,
    ValidationGateAuditor,
    get_video_duration,
    load_approved_dataset_root,
    sha256_file,
    verify_media_sha256,
)


REAL_VAL_NEG_HASHES = {
    "VN_NEG_03": "25fda9ea2b1ca96ca51b74fa34b6b75e67ffb06daa0fc0cb4f7eeb1f840e6b94",
    "VN_NEG_42": "0ee3d9e16ed5eaedbdbc47afb5f2f3d954e1c154a31ee8f96ffd7c5995655bb6",
    "VN_NEG_43": "b2eb931d53b51f412a7eb40714d193715399fe486fc4343c6dc3603265607ad4",
    "VN_NEG_44": "f258e18b51540801e26ac2e8053aa92a34db8c8daf66ae16f965db83d53bcc4e",
    "VN_NEG_45": "0e6a343c81cea59e54551cee61d30df97d921b9e9c98cf674db91fea57649c28",
    "VN_NEG_46": "346db12914a5f2d51b8681bd33fb494f6f54e84543f071ac281e674d91f65b22",
    "VN_NEG_47": "3b6f4e6cda8b6662072408828e020dc9818f76f394a613e5f810b54f120e9bad",
    "VN_NEG_48": "d1d098b094d507acf1247a25af855d8ee2cd518cb27363f282b774de31354942",
    "VN_NEG_49": "e0a2599f06c7a9774a1ff391b38828e09d36464d58fe8131eb35a27cfaf75b74",
    "VN_NEG_50": "712ab0b474690b047bca2bfc83c30d405f76374dd0add83259ec45145bc9f361",
    "VN_NEG_51": "90c0a880490c9c7219c366355ef46603c219db3c8479d070975d5029d8297339",
    "VN_NEG_52": "273294e4a2c3e2c8ec5902b4c5848e45b7b2a74d3f0079516ac3b68ca44fc160",
    "VN_NEG_53": "2c1a0dababe5a006d657d40b28ddc526f0d8e21da28027f4fd944594241ffadb",
}


@pytest.fixture
def gate_env(tmp_path: Path, monkeypatch):
    """Setup isolated test fixtures for Validation Gate."""
    import scripts.validate_week6_gate as validator

    repo = tmp_path / "gate_fixture_repo"
    (repo / "configs").mkdir(parents=True)
    (repo / "datasets" / "negative_videos").mkdir(parents=True)
    (repo / "configs" / "negative_video_ingestion.yaml").write_text(
        "storage:\n  negative_videos_dir: datasets/negative_videos\n", encoding="utf-8",
    )
    monkeypatch.setattr(validator, "ROOT", repo)
    gt_worksheet = tmp_path / "validation_gt_review_worksheet.csv"
    events_jsonl = tmp_path / "events.jsonl"
    neg_manifest = tmp_path / "validation_negative_review_manifest.csv"
    split_manifest = tmp_path / "split_manifest.csv"
    far_recon = tmp_path / "far_exposure_reconciliation.json"
    output_dir = tmp_path / "runs/audits"
    output_dir.mkdir(parents=True, exist_ok=True)

    # 1. Base events.jsonl
    events_data = [
        {"video_id": "POS_07", "label": "FIRE", "start_sec": 0.1, "end_sec": 70.0, "annotator_01": "annotator_01"},
        {"video_id": "POS_08", "label": "FIRE", "start_sec": 0.4, "end_sec": 10.0, "annotator_01": "annotator_01"},
        {"video_id": "POS_08", "label": "SMOKE", "start_sec": 8.8, "end_sec": 10.0, "annotator_01": "annotator_01"},
        {"video_id": "POS_17", "label": "SMOKE", "start_sec": 0.4, "end_sec": 20.0, "annotator_01": "annotator_01"},
        {"video_id": "POS_18", "label": "SMOKE", "start_sec": 11.2, "end_sec": 70.0, "annotator_01": "annotator_01"},
    ]
    with open(events_jsonl, "w", encoding="utf-8") as f:
        for ev in events_data:
            f.write(json.dumps(ev) + "\n")

    # 2. Base split_manifest.csv
    with open(split_manifest, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["image_name", "video_id", "split", "category"])
        for v in EXPECTED_VAL_NEG_VIDEOS:
            writer.writerow([f"{v}_0001.jpg", v, "val", "negative"])

    # 3. Base GT worksheet
    ws_headers = [
        "event_id", "source_line_no", "video_id", "camera_id", "target_label",
        "video_relative_path", "video_sha256", "annotator_01_id", "annotator_02_id",
        "annotator_02_start_sec", "annotator_02_end_sec", "annotator_02_decision",
        "attest_full_view", "attest_independent", "review_timestamp", "review_notes"
    ]
    ws_rows = [
        {"event_id": "VAL_POS_07_FIRE", "source_line_no": 11, "video_id": "POS_07", "camera_id": "BENCH_POS_07", "target_label": "FIRE", "video_relative_path": "path", "video_sha256": "sha", "annotator_01_id": "annotator_01", "annotator_02_id": "", "annotator_02_start_sec": "", "annotator_02_end_sec": "", "annotator_02_decision": "PENDING_REVIEW", "attest_full_view": "FALSE", "attest_independent": "FALSE", "review_timestamp": "", "review_notes": ""},
        {"event_id": "VAL_POS_08_FIRE", "source_line_no": 12, "video_id": "POS_08", "camera_id": "BENCH_POS_08", "target_label": "FIRE", "video_relative_path": "path", "video_sha256": "sha", "annotator_01_id": "annotator_01", "annotator_02_id": "", "annotator_02_start_sec": "", "annotator_02_end_sec": "", "annotator_02_decision": "PENDING_REVIEW", "attest_full_view": "FALSE", "attest_independent": "FALSE", "review_timestamp": "", "review_notes": ""},
        {"event_id": "VAL_POS_08_SMOKE", "source_line_no": 13, "video_id": "POS_08", "camera_id": "BENCH_POS_08", "target_label": "SMOKE", "video_relative_path": "path", "video_sha256": "sha", "annotator_01_id": "annotator_01", "annotator_02_id": "", "annotator_02_start_sec": "", "annotator_02_end_sec": "", "annotator_02_decision": "PENDING_REVIEW", "attest_full_view": "FALSE", "attest_independent": "FALSE", "review_timestamp": "", "review_notes": ""},
        {"event_id": "VAL_POS_17_SMOKE", "source_line_no": 27, "video_id": "POS_17", "camera_id": "BENCH_POS_17", "target_label": "SMOKE", "video_relative_path": "path", "video_sha256": "sha", "annotator_01_id": "annotator_01", "annotator_02_id": "", "annotator_02_start_sec": "", "annotator_02_end_sec": "", "annotator_02_decision": "PENDING_REVIEW", "attest_full_view": "FALSE", "attest_independent": "FALSE", "review_timestamp": "", "review_notes": ""},
        {"event_id": "VAL_POS_18_SMOKE", "source_line_no": 28, "video_id": "POS_18", "camera_id": "BENCH_POS_18", "target_label": "SMOKE", "video_relative_path": "path", "video_sha256": "sha", "annotator_01_id": "annotator_01", "annotator_02_id": "", "annotator_02_start_sec": "", "annotator_02_end_sec": "", "annotator_02_decision": "PENDING_REVIEW", "attest_full_view": "FALSE", "attest_independent": "FALSE", "review_timestamp": "", "review_notes": ""},
    ]
    with open(gt_worksheet, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=ws_headers)
        writer.writeheader()
        writer.writerows(ws_rows)

    # 4. Base negative manifest
    neg_headers = [
        "video_id", "filename", "file_path", "file_size_bytes", "sha256_actual",
        "sha256_expected", "sha256_match", "split_provenance", "native_fps",
        "resolution", "reported_frames", "duration_seconds", "decode_status",
        "decode_tool", "technical_verdict", "content_decision", "reviewer_name",
        "review_timestamp", "attest_full_video_viewed", "review_notes", "evidence_timestamp_sec"
    ]
    neg_rows = []
    for vid in sorted(list(EXPECTED_VAL_NEG_VIDEOS)):
        is_48 = (vid == "VN_NEG_48")
        h = REAL_VAL_NEG_HASHES.get(vid, hashlib.sha256(vid.encode("utf-8")).hexdigest())
        neg_rows.append({
            "video_id": vid,
            "filename": f"{vid}.mp4",
            "file_path": f"datasets/negative_videos/{vid}.mp4",
            "file_size_bytes": 1000000,
            "sha256_actual": h,
            "sha256_expected": h,
            "sha256_match": "TRUE",
            "split_provenance": "datasets/vn_dataset/split_manifest.csv::val",
            "native_fps": 30.0,
            "resolution": "1920x1080",
            "reported_frames": 3000,
            "duration_seconds": 100.0,
            "decode_status": "TRUNCATED_STREAM" if is_48 else "NORMAL_EOF",
            "decode_tool": "OPENCV",
            "technical_verdict": "FAIL_TRUNCATED_STREAM" if is_48 else "PASS",
            "content_decision": "PENDING_HUMAN_REVIEW",
            "reviewer_name": "",
            "review_timestamp": "",
            "attest_full_video_viewed": "FALSE",
            "review_notes": "",
            "evidence_timestamp_sec": ""
        })
    with open(neg_manifest, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=neg_headers)
        writer.writeheader()
        writer.writerows(neg_rows)

    # 5. Base reconciliation JSON
    far_recon.write_text(json.dumps({"target_exposure_standard": {"required_minimum_seconds": 18000.0}}), encoding="utf-8")

    return {
        "gt_worksheet": gt_worksheet,
        "events_jsonl": events_jsonl,
        "neg_manifest": neg_manifest,
        "split_manifest": split_manifest,
        "far_recon": far_recon,
        "output_dir": output_dir,
    }


class TestValidationGateAuditor:
    """Test suite covering the 13 Validation Gate conditions."""

    @staticmethod
    def _positive_report(gate_env) -> dict[str, Any]:
        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        return auditor.audit_positive_events()

    @staticmethod
    def _negative_report(gate_env) -> dict[str, Any]:
        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        return auditor.audit_negative_videos()

    @staticmethod
    def _write_negative_rows(path: Path, rows: list[dict[str, str]]) -> None:
        with path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

    def test_missing_dataset_root_config_fails_closed(self, tmp_path: Path):
        with pytest.raises(ValidationInputError) as caught:
            load_approved_dataset_root(tmp_path)
        assert caught.value.issue["code"] == "DATASET_ROOT_CONFIG_MISSING"

    def test_configured_dataset_root_must_resolve_inside_repository(self, tmp_path: Path):
        config = tmp_path / "configs" / "negative_video_ingestion.yaml"
        config.parent.mkdir()
        external = tmp_path / "external-negative-data"
        external.mkdir()
        config.write_text(
            f"storage:\n  negative_videos_dir: '{external.as_posix()}'\n", encoding="utf-8"
        )
        with pytest.raises(ValidationInputError) as caught:
            load_approved_dataset_root(tmp_path)
        assert caught.value.issue["code"] == "DATASET_ROOT_INVALID"

    @pytest.mark.parametrize("config_text,expected_code", [
        ("storage: []\n", "DATASET_ROOT_NOT_CONFIGURED"),
        ("storage:\n  negative_videos_dir: 7\n", "DATASET_ROOT_NOT_CONFIGURED"),
        ("storage:\n  negative_videos_dir: datasets/missing\n", "DATASET_ROOT_INVALID"),
        ("storage: [\n", "DATASET_ROOT_CONFIG_UNREADABLE"),
    ])
    def test_dataset_root_config_shape_errors_fail_closed(
        self, tmp_path: Path, config_text: str, expected_code: str
    ):
        config = tmp_path / "configs" / "negative_video_ingestion.yaml"
        config.parent.mkdir()
        (tmp_path / "datasets").mkdir()
        config.write_text(config_text, encoding="utf-8")
        with pytest.raises(ValidationInputError) as caught:
            load_approved_dataset_root(tmp_path)
        assert caught.value.issue["code"] == expected_code

    @pytest.mark.parametrize("config_text", [
        "storage:\n  negative_videos_dir: datasets/file-root\n",
    ])
    def test_dataset_root_config_rejects_non_directory(self, tmp_path: Path, config_text: str):
        from scripts.validate_week6_gate import ValidationInputError

        (tmp_path / "datasets").mkdir()
        (tmp_path / "datasets" / "file-root").write_text("not a directory", encoding="utf-8")
        config = tmp_path / "configs" / "negative_video_ingestion.yaml"
        config.parent.mkdir()
        config.write_text(config_text, encoding="utf-8")
        with pytest.raises(ValidationInputError) as caught:
            load_approved_dataset_root(tmp_path)
        assert caught.value.issue["code"] == "DATASET_ROOT_INVALID"

    @pytest.mark.parametrize("case,expected_code,expected_row,expected_field", [
        ("missing", "CSV_FILE_MISSING", None, None),
        ("encoding", "CSV_ENCODING_INVALID", None, None),
        ("header", "CSV_HEADER_MISSING", 1, None),
        ("missing_column", "CSV_REQUIRED_COLUMN_MISSING", 1, "content_decision|human_content_verdict"),
        ("duplicate_header", "CSV_DUPLICATE_HEADER", 1, None),
        ("malformed", "CSV_MALFORMED", None, None),
        ("empty", "CSV_WORKSHEET_EMPTY", 2, None),
        ("null", "CSV_NULL_FIELD", 2, "filename"),
        ("extra", "CSV_EXTRA_FIELDS", 2, None),
        ("empty_field", "CSV_REQUIRED_FIELD_EMPTY", 2, "duration_seconds"),
        ("duration_text", "CSV_INVALID_NUMBER", 2, "duration_seconds"),
        ("duration_nan", "CSV_INVALID_NUMBER", 2, "duration_seconds"),
        ("duration_infinity", "CSV_INVALID_NUMBER", 2, "duration_seconds"),
        ("duration_overflow", "CSV_INVALID_NUMBER", 2, "duration_seconds"),
        ("duration_negative", "CSV_INVALID_NUMBER", 2, "duration_seconds"),
        ("file_size_nan", "CSV_INVALID_NUMBER", 2, "file_size_bytes"),
        ("native_fps_infinity", "CSV_INVALID_NUMBER", 2, "native_fps"),
        ("reported_frames_fraction", "CSV_INVALID_NUMBER", 2, "reported_frames"),
        ("evidence_timestamp_nan", "CSV_INVALID_NUMBER", 2, "evidence_timestamp_sec"),
        ("invalid_boolean", "CSV_INVALID_BOOLEAN", 2, "sha256_match"),
        ("invalid_enum", "CSV_INVALID_ENUM", 2, "content_decision|human_content_verdict"),
        ("invalid_timestamp", "CSV_INVALID_TIMESTAMP", 2, "review_timestamp"),
        ("duplicate_id", "DUPLICATE_VIDEO_ID", 3, "video_id"),
        ("missing_id", "MISSING_VALIDATION_VIDEOS", None, "video_id"),
        ("invalid_split", "CSV_INVALID_SPLIT_PROVENANCE", 2, "split_provenance"),
        ("duplicate_sha", "DUPLICATE_SHA256", 3, "sha256_actual"),
        ("inconsistent_alias", "CONFLICTING_DECISION_ALIASES", 2, "content_decision/human_content_verdict"),
        ("blank_header", "CSV_INVALID_HEADER", 1, None),
        ("whitespace_duplicate_header", "CSV_DUPLICATE_HEADER", 1, None),
        ("duration_zero", "CSV_INVALID_NUMBER", 2, "duration_seconds"),
        ("evidence_timestamp_exceeds_duration", "CSV_INVALID_INTERVAL", 2, "evidence_timestamp_sec"),
        ("conflicting_attestation_aliases", "CONFLICTING_ATTESTATION_ALIASES", 2, "attest_full_video_viewed/full_view_attestation"),
        ("missing_attestation_on_verified", "CSV_REQUIRED_FIELD_EMPTY", 2, "attest_full_video_viewed|full_view_attestation"),
    ])
    def test_negative_manifest_malformed_inputs_fail_closed(
        self, gate_env, case: str, expected_code: str,
        expected_row: int | None, expected_field: str | None,
    ):
        path = gate_env["neg_manifest"]
        rows = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
        if case == "missing":
            path.unlink()
        elif case == "encoding":
            path.write_bytes(b"\xff\xfe")
        elif case == "header":
            path.write_text("\n", encoding="utf-8")
        elif case == "missing_column":
            for row in rows:
                row.pop("content_decision")
                row.pop("reviewer_name")
                row.pop("attest_full_video_viewed")
            self._write_negative_rows(path, rows)
        elif case == "duplicate_header":
            header = path.read_text(encoding="utf-8").splitlines()[0]
            path.write_text(header + ",video_id\n", encoding="utf-8")
        elif case == "blank_header":
            header = path.read_text(encoding="utf-8").splitlines()[0]
            path.write_text(header + ",\n", encoding="utf-8")
        elif case == "whitespace_duplicate_header":
            header = path.read_text(encoding="utf-8").splitlines()[0]
            path.write_text(header + ", video_id \n", encoding="utf-8")
        elif case == "malformed":
            header = path.read_text(encoding="utf-8").splitlines()[0]
            path.write_text(header + '\n"unterminated field\ncontinued field\n', encoding="utf-8")
        elif case == "empty":
            path.write_text(path.read_text(encoding="utf-8").splitlines()[0] + "\n", encoding="utf-8")
        elif case == "null":
            header = path.read_text(encoding="utf-8").splitlines()[0]
            path.write_text(header + "\nVN_NEG_03\n", encoding="utf-8")
        elif case == "extra":
            header = path.read_text(encoding="utf-8").splitlines()[0]
            path.write_text(header + "\nVN_NEG_03," + ",".join([""] * 20) + ",extra\n", encoding="utf-8")
        else:
            first = rows[0]
            if case == "empty_field":
                first["duration_seconds"] = ""
            elif case == "duration_text":
                first["duration_seconds"] = "soon"
            elif case == "duration_nan":
                first["duration_seconds"] = "NaN"
            elif case == "duration_infinity":
                first["duration_seconds"] = "Infinity"
            elif case == "duration_overflow":
                first["duration_seconds"] = "1e999"
            elif case == "duration_negative":
                first["duration_seconds"] = "-1"
            elif case == "file_size_nan":
                first["file_size_bytes"] = "NaN"
            elif case == "native_fps_infinity":
                first["native_fps"] = "Infinity"
            elif case == "reported_frames_fraction":
                first["reported_frames"] = "3.5"
            elif case == "evidence_timestamp_nan":
                first["evidence_timestamp_sec"] = "NaN"
            elif case == "invalid_boolean":
                first["sha256_match"] = "perhaps"
            elif case == "invalid_enum":
                first["content_decision"] = "MAYBE"
            elif case == "invalid_timestamp":
                first["content_decision"] = "VERIFIED_NEGATIVE"
                first["reviewer_name"] = "reviewer_1"
                first["attest_full_video_viewed"] = "TRUE"
                first["review_timestamp"] = "yesterday"
            elif case == "duplicate_id":
                rows[1]["video_id"] = first["video_id"]
            elif case == "missing_id":
                rows.pop()
            elif case == "invalid_split":
                first["split_provenance"] = "datasets/vn_dataset/split_manifest.csv::test"
            elif case == "duplicate_sha":
                rows[1]["sha256_actual"] = first["sha256_actual"]
            elif case == "inconsistent_alias":
                first["human_content_verdict"] = "VERIFIED_NEGATIVE"
            elif case == "duration_zero":
                first["duration_seconds"] = "0"
            elif case == "evidence_timestamp_exceeds_duration":
                first["evidence_timestamp_sec"] = "150.0"
            elif case == "conflicting_attestation_aliases":
                first["attest_full_video_viewed"] = "TRUE"
                first["full_view_attestation"] = "FALSE"
            elif case == "missing_attestation_on_verified":
                first["content_decision"] = "VERIFIED_NEGATIVE"
                first["reviewer_name"] = "reviewer_1"
                first["review_timestamp"] = "2026-12-01T10:00:00Z"
                first["attest_full_video_viewed"] = ""
            self._write_negative_rows(path, rows)

        report = self._negative_report(gate_env)
        assert report["status"] == "BLOCKED"
        assert report["records"] == []
        assert report["verified_count"] == 0
        assert report["total_exposure_sec"] == 0.0
        issue = report["input_errors"][0]
        assert issue["code"] == expected_code
        assert issue["file"] == str(path)
        assert issue["row"] == expected_row
        assert issue["field"] == expected_field

    def test_unexpected_negative_validator_exception_becomes_structured_block(self, gate_env, monkeypatch):
        import scripts.validate_week6_gate as validator

        rows = list(csv.DictReader(gate_env["neg_manifest"].open(encoding="utf-8", newline="")))
        rows[0]["review_timestamp"] = "2026-12-01T10:00:00Z"
        self._write_negative_rows(gate_env["neg_manifest"], rows)
        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )

        def explode_timestamp(_value: str) -> bool:
            raise RuntimeError("injected parser failure")

        monkeypatch.setattr(validator, "parse_iso_timestamp", explode_timestamp)
        report = auditor.audit_negative_videos()
        assert report["status"] == "BLOCKED"
        assert report["input_errors"][0]["code"] == "NEGATIVE_VALIDATION_ERROR"
        assert report["verified_count"] == 0
        assert report["total_exposure_sec"] == 0.0

    def test_unreadable_negative_manifest_becomes_structured_block(self, gate_env, monkeypatch):
        import scripts.validate_week6_gate as validator

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )

        def deny_read(_path: Path):
            raise PermissionError("permission denied by test fixture")

        monkeypatch.setattr(validator, "_open_negative_manifest", deny_read)
        report = auditor.audit_negative_videos()
        assert report["status"] == "BLOCKED"
        assert report["input_errors"][0]["code"] == "CSV_READ_ERROR"
        assert report["verified_count"] == 0
        assert report["total_exposure_sec"] == 0.0

    @pytest.mark.parametrize("error_on_first_row,expected_row", [
        (True, 2),
        (False, 4),
    ], ids=["multiline-row-itself", "row-after-multiline"])
    def test_negative_manifest_multiline_csv_reports_exact_source_rows(
        self, gate_env, error_on_first_row: bool, expected_row: int
    ):
        path = gate_env["neg_manifest"]
        rows = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
        rows[0]["review_notes"] = "first line of note\nsecond line of note"
        if error_on_first_row:
            rows[0]["duration_seconds"] = "not-a-number"
        else:
            rows[1]["duration_seconds"] = "not-a-number"
        self._write_negative_rows(path, rows)
        report = self._negative_report(gate_env)
        assert report["status"] == "BLOCKED"
        assert report["records"] == []
        assert report["verified_count"] == 0
        assert report["total_exposure_sec"] == 0.0
        issue = report["input_errors"][0]
        assert issue["code"] == "CSV_INVALID_NUMBER"
        assert issue["file"] == str(path)
        assert issue["row"] == expected_row
        assert issue["field"] == "duration_seconds"

    @pytest.mark.parametrize("bad_root", ["__DELETE__", None, "datasets/negative_videos", 42])
    def test_negative_manifest_missing_or_wrong_type_dataset_root_fails_closed(
        self, gate_env, bad_root: Any
    ):
        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        if bad_root == "__DELETE__":
            del auditor.dataset_root
        else:
            auditor.dataset_root = bad_root
        report = auditor.audit_negative_videos()
        assert report["status"] == "BLOCKED"
        assert report["records"] == []
        assert report["verified_count"] == 0
        assert report["total_exposure_sec"] == 0.0
        assert report["input_errors"][0]["code"] == "DATASET_ROOT_INVALID"

    @pytest.mark.parametrize(("payload", "code", "row", "field"), [
        ("{bad json}\n", "JSONL_INVALID_JSON", 1, None),
        ('{"video_id":"POS_07","label":"FIRE","start_sec":NaN,"end_sec":2}\n',
         "JSONL_INVALID_JSON", 1, None),
        ('{"video_id":"POS_07","label":"FIRE","start_sec":Infinity,"end_sec":2}\n',
         "JSONL_INVALID_JSON", 1, None),
        ('{"video_id":"POS_07","label":"FIRE","start_sec":-Infinity,"end_sec":2}\n',
         "JSONL_INVALID_JSON", 1, None),
        ("[1,2,3]\n", "JSONL_RECORD_NOT_OBJECT", 1, None),
        (json.dumps({"video_id": 7, "label": "FIRE", "start_sec": 1, "end_sec": 2}) + "\n",
         "JSONL_INVALID_FIELD", 1, "video_id"),
        (json.dumps({"video_id": "POS_07", "label": " ", "start_sec": 1, "end_sec": 2}) + "\n",
         "JSONL_INVALID_FIELD", 1, "label"),
        (json.dumps({"video_id": "POS_07", "label": "FLAME", "start_sec": 1, "end_sec": 2}) + "\n",
         "JSONL_INVALID_ENUM", 1, "label"),
        ('{"video_id":"POS_07","label":"FIRE","start_sec":1e999,"end_sec":2}\n',
         "JSONL_INVALID_NUMBER", 1, "start_sec_annotator_01"),
        ('{"video_id":"POS_07","label":"FIRE","end_sec":2}\n',
         "JSONL_INVALID_NUMBER", 1, "start_sec_annotator_01"),
        ('{"video_id":"POS_07","label":"FIRE","start_sec":1}\n',
         "JSONL_INVALID_NUMBER", 1, "end_sec_annotator_01"),
        ('{"video_id":"POS_07","label":"FIRE","start_sec":"1","end_sec":2}\n',
         "JSONL_INVALID_NUMBER", 1, "start_sec_annotator_01"),
        ('{"video_id":"POS_07","label":"FIRE","start_sec":true,"end_sec":2}\n',
         "JSONL_INVALID_NUMBER", 1, "start_sec_annotator_01"),
        ('{"video_id":"POS_07","label":"FIRE","start_sec":1,"end_sec":"2"}\n',
         "JSONL_INVALID_NUMBER", 1, "end_sec_annotator_01"),
        ('{"video_id":"POS_07","label":"FIRE","start_sec":1,"end_sec":false}\n',
         "JSONL_INVALID_NUMBER", 1, "end_sec_annotator_01"),
        ('{"video_id":"POS_07","label":"FIRE","start_sec_annotator_01":null,"start_sec":1,"end_sec":2}\n',
         "JSONL_INVALID_NUMBER", 1, "start_sec_annotator_01"),
        ('{"video_id":"POS_07","label":"FIRE","start_sec":2,"end_sec":1}\n',
         "JSONL_INVALID_INTERVAL", 1, "start_sec_annotator_01/end_sec_annotator_01"),
        ('{"video_id":"POS_07","label":"FIRE","start_sec":2,"end_sec":2}\n',
         "JSONL_INVALID_INTERVAL", 1, "start_sec_annotator_01/end_sec_annotator_01"),
        ('{"video_id":"POS_07","label":"FIRE","start_sec":-0.5,"end_sec":2}\n',
         "JSONL_INVALID_INTERVAL", 1, "start_sec_annotator_01/end_sec_annotator_01"),
        ('{"video_id":"POS_07","label":"FIRE","start_sec":1,"end_sec":2,"confidence":"high"}\n',
         "JSONL_INVALID_NUMBER", 1, "confidence"),
        ('{"video_id":"POS_07","label":"FIRE","start_sec":1,"end_sec":2,"confidence":null}\n',
         "JSONL_INVALID_NUMBER", 1, "confidence"),
        ('{"video_id":"POS_07","label":"FIRE","start_sec":1,"end_sec":2,"confidence":true}\n',
         "JSONL_INVALID_NUMBER", 1, "confidence"),
        ('{"video_id":"POS_07","label":"FIRE","start_sec":1,"end_sec":2,"confidence":[0.9]}\n',
         "JSONL_INVALID_NUMBER", 1, "confidence"),
        ('{"video_id":"POS_07","label":"FIRE","start_sec":1,"end_sec":2,"confidence":NaN}\n',
         "JSONL_INVALID_JSON", 1, None),
        ('{"video_id":"POS_07","label":"FIRE","start_sec":1,"end_sec":2,"confidence":Infinity}\n',
         "JSONL_INVALID_JSON", 1, None),
        ('{"video_id":"POS_07","label":"FIRE","start_sec":1,"end_sec":2,"confidence":-Infinity}\n',
         "JSONL_INVALID_JSON", 1, None),
        ('{"video_id":"POS_07","label":"FIRE","start_sec":1,"end_sec":2,"confidence":1e999}\n',
         "JSONL_INVALID_NUMBER", 1, "confidence"),
        ('{"video_id":"POS_07","label":"FIRE","start_sec":1,"end_sec":2,"annotator_01":[]}\n',
         "JSONL_INVALID_FIELD", 1, "annotator_01"),
        ((json.dumps({"video_id": "POS_07", "label": "FIRE", "start_sec": 1, "end_sec": 2}) + "\n") * 2,
         "JSONL_DUPLICATE_EVENT_ID", 2, "video_id/label"),
        ("\xff\xfe\n", "JSONL_ENCODING_INVALID", None, None),
    ])
    def test_malformed_positive_jsonl_blocks_with_structured_location(
        self, gate_env, payload: str, code: str, row: int | None, field: str | None
    ):
        gate_env["events_jsonl"].write_bytes(payload.encode("latin-1"))
        report = self._positive_report(gate_env)
        assert report["status"] == "BLOCKED"
        assert report["records"] == []
        issue = report["input_errors"][0]
        assert issue["code"] == code
        assert issue["file"] == str(gate_env["events_jsonl"])
        assert issue["row"] == row
        assert issue["field"] == field

    def test_missing_positive_jsonl_blocks_without_records(self, gate_env):
        gate_env["events_jsonl"].unlink()
        report = self._positive_report(gate_env)
        assert report["status"] == "BLOCKED"
        assert report["records"] == []
        assert report["input_errors"][0]["code"] == "JSONL_FILE_MISSING"

    @pytest.mark.parametrize("case,expected_code", [
        ("missing", "CSV_FILE_MISSING"),
        ("encoding", "CSV_ENCODING_INVALID"),
        ("missing_column", "CSV_REQUIRED_COLUMN_MISSING"),
        ("null", "CSV_NULL_FIELD"),
        ("extra", "CSV_EXTRA_FIELDS"),
        ("malformed", "CSV_MALFORMED"),
        ("empty", "CSV_WORKSHEET_EMPTY"),
        ("invalid_boolean", "CSV_INVALID_BOOLEAN"),
        ("invalid_enum", "CSV_INVALID_ENUM"),
        ("duplicate_header", "CSV_DUPLICATE_HEADER"),
    ])
    def test_malformed_positive_worksheet_blocks_with_structured_error(
        self, gate_env, case: str, expected_code: str
    ):
        path = gate_env["gt_worksheet"]
        if case == "missing":
            path.unlink()
        elif case == "encoding":
            path.write_bytes(b"\xff\xfe")
        elif case == "missing_column":
            path.write_text("event_id,video_id\nE1,POS_07\n", encoding="utf-8")
        elif case == "duplicate_header":
            path.write_text("event_id,event_id,video_id\nE1,E2,POS_07\n", encoding="utf-8")
        elif case == "null":
            path.write_text("event_id,video_id,target_label,annotator_01_id,annotator_02_id,annotator_02_start_sec,annotator_02_end_sec,annotator_02_decision,attest_full_view,attest_independent,review_timestamp\nE1,POS_07,FIRE,A\n", encoding="utf-8")
        elif case == "extra":
            path.write_text("event_id,video_id,target_label,annotator_01_id,annotator_02_id,annotator_02_start_sec,annotator_02_end_sec,annotator_02_decision,attest_full_view,attest_independent,review_timestamp\nE1,POS_07,FIRE,A,,,,,,,,,EXTRA\n", encoding="utf-8")
        elif case == "malformed":
            path.write_text("event_id,video_id,target_label,annotator_01_id,annotator_02_id,annotator_02_start_sec,annotator_02_end_sec,annotator_02_decision,attest_full_view,attest_independent,review_timestamp\n\"unterminated field\ncontinued field\n", encoding="utf-8")
        elif case == "invalid_boolean":
            rows = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
            rows[0]["attest_independent"] = "perhaps"
            with path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
        elif case == "invalid_enum":
            rows = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
            rows[0]["target_label"] = "FLAME"
            with path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
        else:
            path.write_text("event_id,video_id,target_label,annotator_01_id,annotator_02_id,annotator_02_start_sec,annotator_02_end_sec,annotator_02_decision,attest_full_view,attest_independent,review_timestamp\n", encoding="utf-8")
        report = self._positive_report(gate_env)
        assert report["status"] == "BLOCKED"
        assert report["records"] == []
        issue = report["input_errors"][0]
        assert issue["code"] == expected_code
        assert issue["file"] == str(path)
        if case == "null":
            assert issue["row"] == 2
            assert issue["field"] == "annotator_02_id"
        if case == "extra":
            assert issue["row"] == 2
            assert issue["field"] is None
        if case == "malformed":
            assert issue["row"] is None
        if case == "missing_column":
            assert issue["row"] == 1
            assert "annotator_02_start_sec" in issue["field"]
        if case == "invalid_boolean":
            assert issue["row"] == 2
            assert issue["field"] == "attest_independent"
        if case == "invalid_enum":
            assert issue["row"] == 2
            assert issue["field"] == "target_label"
        assert report["agreed_count"] == 0

    @pytest.mark.parametrize("case,expected_code", [
        ("duplicate_id", "CSV_DUPLICATE_EVENT_ID"),
        ("empty_required", "CSV_REQUIRED_FIELD_EMPTY"),
        ("invalid_timestamp", "CSV_INVALID_TIMESTAMP"),
        ("invalid_number", "CSV_INVALID_NUMBER"),
    ])
    def test_invalid_positive_submission_fields_block_before_scoring(
        self, gate_env, case: str, expected_code: str
    ):
        rows = list(csv.DictReader(gate_env["gt_worksheet"].open(encoding="utf-8")))
        rows[0].update({
            "annotator_02_id": "reviewer_02", "annotator_02_start_sec": "0.1",
            "annotator_02_end_sec": "1.0", "annotator_02_decision": "CONFIRM_EVENT",
            "attest_full_view": "TRUE", "attest_independent": "TRUE",
            "review_timestamp": "2026-12-01T10:00:00Z",
        })
        if case == "duplicate_id":
            rows[1]["event_id"] = rows[0]["event_id"]
        elif case == "empty_required":
            rows[0]["video_id"] = ""
        elif case == "invalid_timestamp":
            rows[0]["review_timestamp"] = "not-a-timestamp"
        else:
            rows[0]["annotator_02_start_sec"] = "NaN"
        with gate_env["gt_worksheet"].open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        report = self._positive_report(gate_env)
        assert report["status"] == "BLOCKED"
        assert report["records"] == []
        issue = report["input_errors"][0]
        assert issue["code"] == expected_code
        assert issue["file"] == str(gate_env["gt_worksheet"])
        assert issue["row"] == (3 if case == "duplicate_id" else 2)
        if case == "duplicate_id":
            assert issue["field"] == "event_id"
        elif case == "empty_required":
            assert issue["field"] == "video_id"
        elif case == "invalid_timestamp":
            assert issue["field"] == "review_timestamp"
        else:
            assert issue["field"] == "annotator_02_start_sec"

    @pytest.mark.parametrize("case,expected_code,expected_field", [
        ("invalid_boolean", "CSV_INVALID_BOOLEAN", "attest_full_view"),
        ("invalid_enum", "CSV_INVALID_ENUM", "target_label"),
        ("extra_fields", "CSV_EXTRA_FIELDS", None),
        ("null_field", "CSV_NULL_FIELD", "annotator_02_id"),
    ])
    def test_positive_worksheet_multiline_csv_source_rows_and_full_gate_block(
        self, gate_env, case: str, expected_code: str, expected_field: str | None
    ):
        path = gate_env["gt_worksheet"]
        rows = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
        headers = list(rows[0])
        rows[0]["review_notes"] = "multiline line 1\nmultiline line 2"
        if case == "invalid_boolean":
            rows[1]["attest_full_view"] = "maybe"
            with path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=headers)
                writer.writeheader()
                writer.writerows(rows)
        elif case == "invalid_enum":
            rows[1]["target_label"] = "EXPLOSION"
            with path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=headers)
                writer.writeheader()
                writer.writerows(rows)
        else:
            with path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=headers)
                writer.writeheader()
                writer.writerow(rows[0])
                if case == "extra_fields":
                    stream.write(",".join([rows[1][h] for h in headers] + ["EXTRA_COL"]) + "\n")
                else:
                    stream.write("VAL_POS_08_FIRE,12,POS_08,BENCH_POS_08,FIRE,path,sha,annotator_01\n")

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        gate_result = auditor.run_full_validation_gate()
        pos_report = gate_result["positive_events_gate"]
        assert pos_report["status"] == "BLOCKED"
        assert pos_report["agreed_count"] == 0
        assert pos_report["records"] == []
        issue = pos_report["input_errors"][0]
        assert issue["code"] == expected_code
        assert issue["file"] == str(path)
        assert issue["row"] == 4
        assert issue["field"] == expected_field
        assert gate_result["validation_gate_status"] == "BLOCKED"
        assert gate_result["phase_3_eligible"] is False
        assert gate_result["summary_metrics"]["positive_events_agreed"] == 0

    @pytest.mark.parametrize("end_val", ["Infinity", "-Infinity", "1e999", "not-a-float"])
    def test_positive_worksheet_end_sec_non_finite_or_wrong_type_blocks(
        self, gate_env, end_val: str
    ):
        path = gate_env["gt_worksheet"]
        rows = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
        rows[0].update({
            "annotator_02_id": "reviewer_02",
            "annotator_02_start_sec": "0.1",
            "annotator_02_end_sec": end_val,
            "annotator_02_decision": "CONFIRM_EVENT",
            "attest_full_view": "TRUE",
            "attest_independent": "TRUE",
            "review_timestamp": "2026-12-01T10:00:00Z",
        })
        with path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        report = self._positive_report(gate_env)
        assert report["status"] == "BLOCKED"
        assert report["agreed_count"] == 0
        assert report["records"] == []
        issue = report["input_errors"][0]
        assert issue["code"] == "CSV_INVALID_NUMBER"
        assert issue["row"] == 2
        assert issue["field"] == "annotator_02_end_sec"

    @pytest.mark.parametrize("case,expected_code,expected_field", [
        ("reversed_interval", "CSV_INVALID_INTERVAL", "annotator_02_start_sec/annotator_02_end_sec"),
        ("negative_start", "CSV_INVALID_INTERVAL", "annotator_02_start_sec"),
        ("invalid_decision", "CSV_INVALID_ENUM", "annotator_02_decision"),
    ])
    def test_positive_submission_records_structured_error_location_without_agreement(
        self, gate_env, case: str, expected_code: str, expected_field: str
    ):
        path = gate_env["gt_worksheet"]
        rows = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
        rows[0].update({
            "annotator_02_id": "reviewer_02",
            "annotator_02_start_sec": "0.1",
            "annotator_02_end_sec": "5.0",
            "annotator_02_decision": "CONFIRM_EVENT",
            "attest_full_view": "TRUE",
            "attest_independent": "TRUE",
            "review_timestamp": "2026-12-01T10:00:00Z",
        })
        if case == "reversed_interval":
            rows[0]["annotator_02_start_sec"] = "10.0"
            rows[0]["annotator_02_end_sec"] = "5.0"
        elif case == "negative_start":
            rows[0]["annotator_02_start_sec"] = "-1.0"
        else:
            rows[0]["annotator_02_decision"] = "MAYBE_FIRE"
        with path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        report = self._positive_report(gate_env)
        assert report["status"] == "BLOCKED"
        assert report["agreed_count"] == 0
        assert report["records"][0]["status"] == "INVALID_SUBMISSION"
        assert any(
            err["code"] == expected_code and err["row"] == 2 and err["field"] == expected_field
            for err in report["input_errors"]
        )

    def test_positive_worksheet_with_permitted_headers_is_blind_intact(self, gate_env):
        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        report = auditor.audit_positive_events()
        assert report["blind_intact"] is True
        assert not any("POSITIVE_REVIEW_BLIND_PROTOCOL_BREACH" in error for error in report["errors"])

    @pytest.mark.parametrize("forbidden_headers", [
        ["start_sec"],
        ["start_sec_annotator_01", "end_sec_annotator_01", "start_sec", "end_sec"],
    ], ids=["single-forbidden-header", "all-forbidden-headers"])
    def test_positive_forbidden_worksheet_headers_return_controlled_block(self, gate_env, forbidden_headers):
        with open(gate_env["gt_worksheet"], "r", encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            fieldnames = list(reader.fieldnames or []) + forbidden_headers
            rows = list(reader)
        with open(gate_env["gt_worksheet"], "w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        report = auditor.audit_positive_events()
        assert report["status"] == "BLOCKED"
        assert report["blind_intact"] is False
        assert any("POSITIVE_REVIEW_BLIND_PROTOCOL_BREACH" in error for error in report["errors"])

    def test_case_01_reviewer_identity_mismatch_or_self_verification(self, gate_env):
        """Case 1: Reviewer 2 identical to Reviewer 1 is rejected as self-verification."""
        # Set annotator_02_id == annotator_01_id
        rows = list(csv.DictReader(open(gate_env["gt_worksheet"], "r", encoding="utf-8")))
        rows[0]["annotator_02_id"] = "annotator_01"
        rows[0]["annotator_02_start_sec"] = "0.2"
        rows[0]["annotator_02_end_sec"] = "70.0"
        rows[0]["annotator_02_decision"] = "CONFIRM_EVENT"
        rows[0]["attest_full_view"] = "TRUE"
        rows[0]["attest_independent"] = "TRUE"
        rows[0]["review_timestamp"] = "2026-11-17T18:00:00Z"

        with open(gate_env["gt_worksheet"], "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        report = auditor.audit_positive_events()
        assert report["records"][0]["status"] == "INVALID_SUBMISSION"
        assert "Self-verification forbidden" in report["records"][0]["notes"]

    def test_case_02_missing_timestamps(self, gate_env):
        """Case 2: Missing or non-numeric timestamps trigger INVALID_SUBMISSION."""
        rows = list(csv.DictReader(open(gate_env["gt_worksheet"], "r", encoding="utf-8")))
        rows[0]["annotator_02_id"] = "annotator_02"
        rows[0]["annotator_02_start_sec"] = ""  # Missing start
        rows[0]["annotator_02_end_sec"] = "70.0"
        rows[0]["annotator_02_decision"] = "CONFIRM_EVENT"
        rows[0]["attest_full_view"] = "TRUE"
        rows[0]["attest_independent"] = "TRUE"
        rows[0]["review_timestamp"] = "2026-11-17T18:00:00Z"

        with open(gate_env["gt_worksheet"], "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        report = auditor.audit_positive_events()
        assert report["records"][0]["status"] == "INVALID_SUBMISSION"
        assert "Invalid numeric timestamps" in report["records"][0]["notes"]

    def test_case_03_timestamp_outside_video_duration(self, gate_env):
        """Case 3: Timestamps outside bounds or start >= end trigger boundary violation."""
        rows = list(csv.DictReader(open(gate_env["gt_worksheet"], "r", encoding="utf-8")))
        rows[0]["annotator_02_id"] = "annotator_02"
        rows[0]["annotator_02_start_sec"] = "50.0"
        rows[0]["annotator_02_end_sec"] = "30.0"  # start >= end
        rows[0]["annotator_02_decision"] = "CONFIRM_EVENT"
        rows[0]["attest_full_view"] = "TRUE"
        rows[0]["attest_independent"] = "TRUE"
        rows[0]["review_timestamp"] = "2026-11-17T18:00:00Z"

        with open(gate_env["gt_worksheet"], "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        report = auditor.audit_positive_events()
        assert report["records"][0]["status"] == "INVALID_SUBMISSION"
        assert ">= end timestamp" in report["records"][0]["notes"]

    def test_case_04_event_disagreement(self, gate_env):
        """Case 4: Timing delta > 0.5s or non-confirm decision is flagged as DISPUTED."""
        rows = list(csv.DictReader(open(gate_env["gt_worksheet"], "r", encoding="utf-8")))
        # Event 1: Delta start 1.5s > 0.5s tolerance
        rows[0]["annotator_02_id"] = "annotator_02"
        rows[0]["annotator_02_start_sec"] = "1.6"  # Annotator 1 is 0.1s -> delta = 1.5s
        rows[0]["annotator_02_end_sec"] = "70.0"
        rows[0]["annotator_02_decision"] = "CONFIRM_EVENT"
        rows[0]["attest_full_view"] = "TRUE"
        rows[0]["attest_independent"] = "TRUE"
        rows[0]["review_timestamp"] = "2026-11-17T18:00:00Z"

        with open(gate_env["gt_worksheet"], "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        report = auditor.audit_positive_events()
        assert report["records"][0]["status"] == "DISPUTED_NEEDS_ADJUDICATION"
        assert report["disputed_count"] >= 1

    def test_case_05_invalid_decision(self, gate_env):
        """Case 5: Unrecognized decision string triggers INVALID_SUBMISSION."""
        rows = list(csv.DictReader(open(gate_env["gt_worksheet"], "r", encoding="utf-8")))
        rows[0]["annotator_02_id"] = "annotator_02"
        rows[0]["annotator_02_start_sec"] = "0.2"
        rows[0]["annotator_02_end_sec"] = "70.0"
        rows[0]["annotator_02_decision"] = "MAYBE_FIRE"  # Invalid
        rows[0]["attest_full_view"] = "TRUE"
        rows[0]["attest_independent"] = "TRUE"
        rows[0]["review_timestamp"] = "2026-11-17T18:00:00Z"

        with open(gate_env["gt_worksheet"], "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        report = auditor.audit_positive_events()
        assert report["records"][0]["status"] == "INVALID_SUBMISSION"
        assert "Invalid decision" in report["records"][0]["notes"]

    def test_case_06_duplicate_reviewer_or_disallowed(self, gate_env):
        """Case 6: Disallowed reviewer identity (e.g. SYSTEM, AUTO) is rejected."""
        rows = list(csv.DictReader(open(gate_env["gt_worksheet"], "r", encoding="utf-8")))
        rows[0]["annotator_02_id"] = "SYSTEM"  # Disallowed
        rows[0]["annotator_02_start_sec"] = "0.2"
        rows[0]["annotator_02_end_sec"] = "70.0"
        rows[0]["annotator_02_decision"] = "CONFIRM_EVENT"
        rows[0]["attest_full_view"] = "TRUE"
        rows[0]["attest_independent"] = "TRUE"
        rows[0]["review_timestamp"] = "2026-11-17T18:00:00Z"

        with open(gate_env["gt_worksheet"], "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        report = auditor.audit_positive_events()
        assert report["records"][0]["status"] == "INVALID_SUBMISSION"
        assert "Invalid Annotator 2 identity" in report["records"][0]["notes"]

    def test_case_07_missing_full_view_attestation(self, gate_env):
        """Case 7: Missing full view attestation triggers INVALID_SUBMISSION."""
        rows = list(csv.DictReader(open(gate_env["gt_worksheet"], "r", encoding="utf-8")))
        rows[0]["annotator_02_id"] = "annotator_02"
        rows[0]["annotator_02_start_sec"] = "0.2"
        rows[0]["annotator_02_end_sec"] = "70.0"
        rows[0]["annotator_02_decision"] = "CONFIRM_EVENT"
        rows[0]["attest_full_view"] = "FALSE"  # Missing full view
        rows[0]["attest_independent"] = "TRUE"
        rows[0]["review_timestamp"] = "2026-11-17T18:00:00Z"

        with open(gate_env["gt_worksheet"], "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        report = auditor.audit_positive_events()
        assert report["records"][0]["status"] == "INVALID_SUBMISSION"
        assert "attest viewing full video" in report["records"][0]["notes"]

    def test_case_08_sha256_mismatch(self, gate_env):
        """Case 8: Hash mismatch in negative review manifest fails technical integrity."""
        rows = list(csv.DictReader(open(gate_env["neg_manifest"], "r", encoding="utf-8")))
        rows[0]["sha256_expected"] = "f" * 64
        rows[0]["sha256_match"] = "FALSE"
        rows[0]["content_decision"] = "VERIFIED_NEGATIVE"
        rows[0]["reviewer_name"] = "researcher_01"
        rows[0]["review_timestamp"] = "2026-11-17T18:00:00Z"
        rows[0]["attest_full_video_viewed"] = "TRUE"

        with open(gate_env["neg_manifest"], "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        report = auditor.audit_negative_videos()
        assert report["records"][0]["admissible_far"] is False
        assert any("SHA256_MISMATCH" in err for err in report["errors"])

    def test_case_09_truncated_video_excluded(self, gate_env):
        """Case 9: VN_NEG_48 (truncated stream) is strictly excluded from FAR exposure."""
        rows = list(csv.DictReader(open(gate_env["neg_manifest"], "r", encoding="utf-8")))
        # Try to make VN_NEG_48 appear verified
        for r in rows:
            if r["video_id"] == "VN_NEG_48":
                r["content_decision"] = "VERIFIED_NEGATIVE"
                r["reviewer_name"] = "researcher_01"
                r["review_timestamp"] = "2026-11-17T18:00:00Z"
                r["attest_full_video_viewed"] = "TRUE"

        with open(gate_env["neg_manifest"], "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        report = auditor.audit_negative_videos()
        neg_48_rec = next(r for r in report["records"] if r["video_id"] == "VN_NEG_48")
        assert neg_48_rec["admissible_far"] is False
        assert report["technical_fail_count"] >= 1

    def test_case_10_unknown_eof_excluded(self, gate_env):
        """Case 10: Video with UNKNOWN_EOF or decode error is excluded from exposure."""
        rows = list(csv.DictReader(open(gate_env["neg_manifest"], "r", encoding="utf-8")))
        rows[0]["decode_status"] = "UNKNOWN_EOF"
        rows[0]["technical_verdict"] = "FAIL_UNKNOWN_EOF"
        rows[0]["content_decision"] = "VERIFIED_NEGATIVE"
        rows[0]["reviewer_name"] = "researcher_01"
        rows[0]["review_timestamp"] = "2026-11-17T18:00:00Z"
        rows[0]["attest_full_video_viewed"] = "TRUE"
        rows[0]["sha256_match"] = "TRUE"

        with open(gate_env["neg_manifest"], "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        report = auditor.audit_negative_videos()
        assert report["records"][0]["admissible_far"] is False

    def test_case_11_exposure_below_5_hours_blocks_gate(self, gate_env):
        """Case 11: FAR exposure below 5.0h (18000s) strictly blocks gate passed status."""
        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        result = auditor.run_full_validation_gate()
        assert result["validation_gate_status"] == "BLOCKED"
        assert result["phase_3_eligible"] is False
        assert result["summary_metrics"]["shortfall_exposure_hours"] == 5.0

    def test_case_12_test_split_contamination(self, gate_env):
        """Case 12: Negative video from test split injected into validation is rejected."""
        rows = list(csv.DictReader(open(gate_env["neg_manifest"], "r", encoding="utf-8")))
        rows.append({
            "video_id": "VN_NEG_04",  # TEST split video
            "filename": "VN_NEG_04.mp4",
            "file_path": "datasets/negative_videos/VN_NEG_04.mp4",
            "file_size_bytes": 1000000,
            "sha256_actual": hashlib.sha256(b"VN_NEG_04").hexdigest(),
            "sha256_expected": hashlib.sha256(b"VN_NEG_04").hexdigest(),
            "sha256_match": "TRUE",
            "split_provenance": "datasets/vn_dataset/split_manifest.csv::test",
            "native_fps": 30.0,
            "resolution": "1920x1080",
            "reported_frames": 3000,
            "duration_seconds": 100.0,
            "decode_status": "NORMAL_EOF",
            "decode_tool": "OPENCV",
            "technical_verdict": "PASS",
            "content_decision": "PENDING_HUMAN_REVIEW",
            "reviewer_name": "",
            "review_timestamp": "",
            "attest_full_video_viewed": "FALSE",
            "review_notes": "",
            "evidence_timestamp_sec": ""
        })

        with open(gate_env["neg_manifest"], "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        report = auditor.audit_negative_videos()
        assert any("SPLIT_CONTAMINATION" in err for err in report["errors"])

    def test_case_13_invalid_provenance_detected(self, gate_env):
        """Case 13: Missing provenance source artifact flags provenance gate as INVALID."""
        missing_events_path = gate_env["events_jsonl"].parent / "non_existent_events.jsonl"
        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], missing_events_path,
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        prov = auditor.audit_provenance()
        assert prov["status"] == "INVALID"
        assert len(prov["errors"]) >= 1

    # --- Task 7.1 Follow-up Hardening: SHA-256 Tests ---

    def test_sha256_missing_actual_hash(self, gate_env):
        """Negative video manifest with empty sha256_actual is blocked."""
        rows = list(csv.DictReader(open(gate_env["neg_manifest"], "r", encoding="utf-8")))
        rows[0]["sha256_actual"] = ""
        rows[0]["content_decision"] = "VERIFIED_NEGATIVE"
        rows[0]["reviewer_name"] = "researcher_01"
        rows[0]["review_timestamp"] = "2026-11-17T18:00:00Z"
        rows[0]["attest_full_video_viewed"] = "TRUE"
        rows[0]["sha256_match"] = "TRUE"

        with open(gate_env["neg_manifest"], "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        report = auditor.audit_negative_videos()
        assert report["status"] == "BLOCKED"
        assert report["records"] == []
        assert report["input_errors"][0]["code"] == "CSV_REQUIRED_FIELD_EMPTY"
        assert report["input_errors"][0]["field"] == "sha256_actual"
        assert report["verified_count"] == 0
        assert report["total_exposure_sec"] == 0.0

    def test_sha256_missing_expected_hash(self, gate_env):
        """Negative video manifest with empty sha256_expected is blocked."""
        rows = list(csv.DictReader(open(gate_env["neg_manifest"], "r", encoding="utf-8")))
        rows[0]["sha256_expected"] = ""
        rows[0]["content_decision"] = "VERIFIED_NEGATIVE"
        rows[0]["reviewer_name"] = "researcher_01"
        rows[0]["review_timestamp"] = "2026-11-17T18:00:00Z"
        rows[0]["attest_full_video_viewed"] = "TRUE"
        rows[0]["sha256_match"] = "TRUE"

        with open(gate_env["neg_manifest"], "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        report = auditor.audit_negative_videos()
        assert report["status"] == "BLOCKED"
        assert report["records"] == []
        assert report["input_errors"][0]["code"] == "CSV_REQUIRED_FIELD_EMPTY"
        assert report["input_errors"][0]["field"] == "sha256_expected"
        assert report["verified_count"] == 0
        assert report["total_exposure_sec"] == 0.0

    def test_sha256_invalid_length(self, gate_env):
        """Negative video manifest with non-64-character hash is blocked."""
        rows = list(csv.DictReader(open(gate_env["neg_manifest"], "r", encoding="utf-8")))
        rows[0]["sha256_actual"] = "abcd1234ef"  # 10 chars
        rows[0]["content_decision"] = "VERIFIED_NEGATIVE"
        rows[0]["reviewer_name"] = "researcher_01"
        rows[0]["review_timestamp"] = "2026-11-17T18:00:00Z"
        rows[0]["attest_full_video_viewed"] = "TRUE"
        rows[0]["sha256_match"] = "TRUE"

        with open(gate_env["neg_manifest"], "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        report = auditor.audit_negative_videos()
        assert report["records"][0]["admissible_far"] is False
        assert any("INVALID_ACTUAL_SHA256_FORMAT" in err for err in report["errors"])

    def test_sha256_non_hexadecimal(self, gate_env):
        """Negative video manifest with non-hexadecimal characters in hash is blocked."""
        rows = list(csv.DictReader(open(gate_env["neg_manifest"], "r", encoding="utf-8")))
        rows[0]["sha256_actual"] = "g" * 64
        rows[0]["content_decision"] = "VERIFIED_NEGATIVE"
        rows[0]["reviewer_name"] = "researcher_01"
        rows[0]["review_timestamp"] = "2026-11-17T18:00:00Z"
        rows[0]["attest_full_video_viewed"] = "TRUE"
        rows[0]["sha256_match"] = "TRUE"

        with open(gate_env["neg_manifest"], "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        report = auditor.audit_negative_videos()
        assert report["records"][0]["admissible_far"] is False
        assert any("INVALID_ACTUAL_SHA256_FORMAT" in err for err in report["errors"])

    def test_sha256_hashes_do_not_match(self, gate_env):
        """Negative video manifest where actual != expected hash is blocked."""
        rows = list(csv.DictReader(open(gate_env["neg_manifest"], "r", encoding="utf-8")))
        rows[0]["sha256_actual"] = "0" * 64
        rows[0]["sha256_expected"] = "1" * 64
        rows[0]["content_decision"] = "VERIFIED_NEGATIVE"
        rows[0]["reviewer_name"] = "researcher_01"
        rows[0]["review_timestamp"] = "2026-11-17T18:00:00Z"
        rows[0]["attest_full_video_viewed"] = "TRUE"
        rows[0]["sha256_match"] = "TRUE"

        with open(gate_env["neg_manifest"], "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        report = auditor.audit_negative_videos()
        assert report["records"][0]["admissible_far"] is False
        assert any("SHA256_MISMATCH" in err for err in report["errors"])

    def test_sha256_on_disk_file_mismatch(self, gate_env, tmp_path: Path, monkeypatch):
        """A physical media hash mismatch is reported for an in-root source (portable tmp_path fixture)."""
        import scripts.validate_week6_gate as validator

        iso_root = tmp_path / "repo_sha_mismatch"
        (iso_root / "configs").mkdir(parents=True, exist_ok=True)
        (iso_root / "configs" / "negative_video_ingestion.yaml").write_text(
            "storage:\n  negative_videos_dir: datasets/negative_videos\n",
            encoding="utf-8",
        )
        media_dir = iso_root / "datasets" / "negative_videos"
        media_dir.mkdir(parents=True, exist_ok=True)
        (media_dir / "fixture_mismatch.mp4").write_bytes(b"fixture-in-root-media-bytes-1")
        monkeypatch.setattr(validator, "ROOT", iso_root)

        rows = list(csv.DictReader(open(gate_env["neg_manifest"], "r", encoding="utf-8")))
        rows[0]["filename"] = "fixture_mismatch.mp4"
        rows[0]["file_path"] = "datasets/negative_videos/fixture_mismatch.mp4"
        rows[0]["sha256_actual"] = "a" * 64
        rows[0]["sha256_expected"] = "a" * 64
        rows[0]["content_decision"] = "VERIFIED_NEGATIVE"
        rows[0]["reviewer_name"] = "researcher_01"
        rows[0]["review_timestamp"] = "2026-11-17T18:00:00Z"
        rows[0]["attest_full_video_viewed"] = "TRUE"
        rows[0]["sha256_match"] = "TRUE"

        with open(gate_env["neg_manifest"], "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        report = auditor.audit_negative_videos()
        assert report["records"][0]["admissible_far"] is False
        assert report["records"][0]["sha_verification_status"] == "HASH_MISMATCH"
        assert any("HASH_MISMATCH" in err for err in report["errors"])

    def test_sha256_valid_file_outside_approved_root_is_rejected(self, gate_env, tmp_path: Path):
        """A matching SHA cannot authorize a media path outside configured storage."""
        dummy_video = tmp_path / "dummy_matching.mp4"
        dummy_video.write_bytes(b"verified physical video bytes")
        matching_sha = hashlib.sha256(b"verified physical video bytes").hexdigest()

        rows = list(csv.DictReader(open(gate_env["neg_manifest"], "r", encoding="utf-8")))
        rows[0]["filename"] = "dummy_matching.mp4"
        rows[0]["file_path"] = str(dummy_video).replace("\\", "/")
        rows[0]["sha256_actual"] = matching_sha
        rows[0]["sha256_expected"] = matching_sha
        rows[0]["decode_status"] = "NORMAL_EOF"
        rows[0]["technical_verdict"] = "PASS_NORMAL_EOF"
        rows[0]["content_decision"] = "VERIFIED_NEGATIVE"
        rows[0]["reviewer_name"] = "researcher_01"
        rows[0]["review_timestamp"] = "2026-11-17T18:00:00Z"
        rows[0]["attest_full_video_viewed"] = "TRUE"
        rows[0]["sha256_match"] = "TRUE"
        rows[0]["sha256_match"] = "TRUE"

        with open(gate_env["neg_manifest"], "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        report = auditor.audit_negative_videos()
        assert report["records"][0]["admissible_far"] is False
        assert report["records"][0]["sha_verification_status"] == "INVALID_PATH"
        assert any("INVALID_PATH" in err for err in report["errors"])
        assert any("SIGNED_ELIGIBLE_INTERVALS_NOT_BOUND" in err for err in report["errors"])
        assert any("INFERENCE_COVERAGE_RECEIPT_NOT_BOUND" in err for err in report["errors"])

    @pytest.mark.parametrize("path_kind,expected_status", [
        ("missing", "MISSING_FILE"),
        ("traversal", "INVALID_PATH"),
    ])
    def test_negative_sha_claim_never_passes_without_valid_media_file(
        self, gate_env, tmp_path: Path, path_kind: str, expected_status: str
    ):
        rows = list(csv.DictReader(open(gate_env["neg_manifest"], "r", encoding="utf-8")))
        rows[0]["filename"] = "firewatch-never-created.mp4"
        rows[0]["file_path"] = (
            "firewatch-never-created.mp4" if path_kind == "missing"
            else "../../outside/firewatch-invalid-path.mp4"
        )
        claim = hashlib.sha256(b"claimed bytes, no file").hexdigest()
        rows[0]["sha256_actual"] = claim
        rows[0]["sha256_expected"] = claim
        rows[0]["sha256_match"] = "TRUE"
        rows[0]["decode_status"] = "NORMAL_EOF"
        rows[0]["technical_verdict"] = "PASS_NORMAL_EOF"
        rows[0]["content_decision"] = "VERIFIED_NEGATIVE"
        rows[0]["reviewer_name"] = "researcher_01"
        rows[0]["review_timestamp"] = "2026-11-17T18:00:00Z"
        rows[0]["attest_full_video_viewed"] = "TRUE"
        with open(gate_env["neg_manifest"], "w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        report = auditor.audit_negative_videos()
        record = next(item for item in report["records"] if item["video_id"] == rows[0]["video_id"])
        assert record["sha_verification_status"] == expected_status
        assert record["admissible_far"] is False
        assert report["verified_count"] == 0
        assert report["technical_fail_count"] >= 1

    def test_negative_existing_file_with_wrong_sha_is_hash_mismatch(self, gate_env, tmp_path: Path, monkeypatch):
        """Existing in-root file with wrong claimed SHA fails closed as HASH_MISMATCH (portable tmp_path fixture)."""
        import scripts.validate_week6_gate as validator

        iso_root = tmp_path / "repo_wrong_sha"
        (iso_root / "configs").mkdir(parents=True, exist_ok=True)
        (iso_root / "configs" / "negative_video_ingestion.yaml").write_text(
            "storage:\n  negative_videos_dir: datasets/negative_videos\n",
            encoding="utf-8",
        )
        media_dir = iso_root / "datasets" / "negative_videos"
        media_dir.mkdir(parents=True, exist_ok=True)
        (media_dir / "fixture_wrong_sha.mp4").write_bytes(b"fixture-in-root-media-bytes-2")
        monkeypatch.setattr(validator, "ROOT", iso_root)

        rows = list(csv.DictReader(open(gate_env["neg_manifest"], "r", encoding="utf-8")))
        rows[0]["filename"] = "fixture_wrong_sha.mp4"
        rows[0]["file_path"] = "datasets/negative_videos/fixture_wrong_sha.mp4"
        rows[0]["sha256_actual"] = "0" * 64
        rows[0]["sha256_expected"] = "0" * 64
        rows[0]["sha256_match"] = "TRUE"
        with open(gate_env["neg_manifest"], "w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        report = auditor.audit_negative_videos()
        record = next(item for item in report["records"] if item["video_id"] == rows[0]["video_id"])
        assert record["sha_verification_status"] == "HASH_MISMATCH"
        assert report["verified_count"] == 0
        assert any("HASH_MISMATCH" in error for error in report["errors"])

    def test_valid_file_outside_configured_root_is_rejected(self, gate_env, tmp_path: Path):
        media = tmp_path / "outside-root.mp4"
        media.write_bytes(b"outside configured dataset root")
        claim = hashlib.sha256(media.read_bytes()).hexdigest()
        rows = list(csv.DictReader(open(gate_env["neg_manifest"], "r", encoding="utf-8")))
        rows[0]["filename"] = media.name
        rows[0]["file_path"] = str(media)
        rows[0]["sha256_actual"] = claim
        rows[0]["sha256_expected"] = claim
        with open(gate_env["neg_manifest"], "w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        report = auditor.audit_negative_videos()
        record = next(item for item in report["records"] if item["video_id"] == rows[0]["video_id"])
        assert record["sha_verification_status"] == "INVALID_PATH"
        assert report["verified_count"] == 0

    @pytest.mark.parametrize("case,expected", [
        ("absolute_inside", "HASH_MATCH"),
        ("absolute_outside", "INVALID_PATH"),
        ("relative_traversal", "INVALID_PATH"),
        ("directory", "INVALID_PATH"),
        ("missing", "MISSING_FILE"),
        ("wrong_sha", "HASH_MISMATCH"),
    ])
    def test_media_hash_requires_regular_file_inside_configured_root(
        self, tmp_path: Path, case: str, expected: str
    ):
        approved = tmp_path / "datasets" / "negative_videos"
        approved.mkdir(parents=True)
        inside = approved / "clip.mp4"
        inside.write_bytes(b"approved-root media bytes")
        outside = tmp_path / "outside.mp4"
        outside.write_bytes(b"outside media bytes")
        good = hashlib.sha256(inside.read_bytes()).hexdigest()
        bad = "0" * 64
        paths = {
            "absolute_inside": str(inside),
            "absolute_outside": str(outside),
            "relative_traversal": "../../outside.mp4",
            "directory": str(approved),
            "missing": "missing.mp4",
            "wrong_sha": str(inside),
        }
        claim = bad if case == "wrong_sha" else good
        result = verify_media_sha256(paths[case], approved, claim, claim, repo_root=tmp_path)
        assert result["status"] == expected
        assert (result["status"] == "HASH_MATCH") == (case == "absolute_inside")

    @pytest.mark.parametrize("escape", [False, True], ids=["symlink-within-root", "symlink-escape"])
    def test_symlink_resolution_is_checked_against_approved_root(self, tmp_path: Path, escape: bool):
        approved = tmp_path / "datasets" / "negative_videos"
        approved.mkdir(parents=True)
        target = tmp_path / ("outside.mp4" if escape else "datasets/negative_videos/target.mp4")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"symlink target bytes")
        link = approved / "link.mp4"
        try:
            link.symlink_to(target)
        except (OSError, NotImplementedError) as exc:
            pytest.fail(f"symlink scenario not executed because this host cannot create symlinks: {exc}")
        claim = hashlib.sha256(target.read_bytes()).hexdigest()
        result = verify_media_sha256(str(link), approved, claim, claim, repo_root=tmp_path)
        assert result["status"] == ("INVALID_PATH" if escape else "HASH_MATCH")

    def test_symlink_loop_is_invalid_path(self, tmp_path: Path):
        approved = tmp_path / "datasets" / "negative_videos"
        approved.mkdir(parents=True)
        loop = approved / "loop.mp4"
        try:
            loop.symlink_to(loop)
        except (OSError, NotImplementedError) as exc:
            pytest.fail(f"symlink-loop scenario not executed because this host cannot create symlinks: {exc}")
        claim = hashlib.sha256(b"unused").hexdigest()
        result = verify_media_sha256(str(loop), approved, claim, claim, repo_root=tmp_path)
        assert result["status"] == "INVALID_PATH"
        assert result["sha256"] is None

    def test_symlink_swap_to_outside_between_resolve_and_open_fails_closed(
        self, tmp_path: Path, monkeypatch
    ):
        import scripts.validate_week6_gate as validator

        approved = tmp_path / "datasets" / "negative_videos"
        approved.mkdir(parents=True)
        media = approved / "target.mp4"
        media.write_bytes(b"approved bytes")
        outside = tmp_path / "outside.mp4"
        outside.write_bytes(b"external bytes")
        claim = hashlib.sha256(b"approved bytes").hexdigest()
        original_open = validator._open_media_file

        def replace_with_escape(path: Path, approved_root: Path | None = None):
            path.unlink()
            try:
                path.symlink_to(outside)
            except (OSError, NotImplementedError) as exc:
                symlink_error.append(str(exc))
            return original_open(path, approved_root)

        symlink_error: list[str] = []
        monkeypatch.setattr(validator, "_open_media_file", replace_with_escape)
        result = verify_media_sha256(str(media), approved, claim, claim, repo_root=tmp_path)
        if symlink_error:
            pytest.fail(f"symlink-swap scenario not executed because this host cannot create symlinks: {symlink_error[0]}")
        assert result["status"] == "INVALID_PATH"
        assert result["sha256"] is None

    def test_media_replaced_between_resolution_and_open_fails_closed(self, tmp_path: Path, monkeypatch):
        import scripts.validate_week6_gate as validator

        approved = tmp_path / "datasets" / "negative_videos"
        approved.mkdir(parents=True)
        media = approved / "replaced.mp4"
        original_bytes = b"original handle bytes"
        replacement = approved / "replacement.tmp"
        media.write_bytes(original_bytes)
        claim = hashlib.sha256(original_bytes).hexdigest()
        hash_calls = {"count": 0}
        original_hash_stream = validator._sha256_stream

        def replace_before_open(path: Path, approved_root: Path | None = None):
            path.unlink()
            replacement.write_bytes(b"replacement path bytes")
            replacement.replace(path)
            return original_open(path, approved_root)

        def spy_hash(stream):
            hash_calls["count"] += 1
            return original_hash_stream(stream)

        original_open = validator._open_media_file
        monkeypatch.setattr(validator, "_open_media_file", replace_before_open)
        monkeypatch.setattr(validator, "_sha256_stream", spy_hash)
        result = verify_media_sha256(str(media), approved, claim, claim, repo_root=tmp_path)
        assert result["status"] == "FILE_CHANGED_DURING_READ"
        assert result["sha256"] is None
        assert hash_calls["count"] == 0

    def test_media_replaced_with_same_bytes_before_open_fails_closed(self, tmp_path: Path, monkeypatch):
        import scripts.validate_week6_gate as validator

        approved = tmp_path / "datasets" / "negative_videos"
        approved.mkdir(parents=True)
        media = approved / "replaced_same.mp4"
        original_bytes = b"identical bytes replacement"
        replacement = approved / "replacement_same.tmp"
        media.write_bytes(original_bytes)
        claim = hashlib.sha256(original_bytes).hexdigest()
        original_open = validator._open_media_file

        def replace_with_new_inode(path: Path, approved_root: Path | None = None):
            replacement.write_bytes(original_bytes)
            replacement.replace(path)
            return original_open(path, approved_root)

        monkeypatch.setattr(validator, "_open_media_file", replace_with_new_inode)
        result = verify_media_sha256(str(media), approved, claim, claim, repo_root=tmp_path)
        assert result["status"] == "FILE_CHANGED_DURING_READ"
        assert result["sha256"] is None

    @pytest.mark.parametrize("failure,status", [
        ("open", "UNREADABLE_FILE"),
        ("open_oserror", "UNREADABLE_FILE"),
        ("stat", "UNREADABLE_FILE"),
        ("stat_after_open", "UNREADABLE_FILE"),
        ("resolve", "INVALID_PATH"),
        ("resolve_after_open", "INVALID_PATH"),
        ("eloop_pre_open", "INVALID_PATH"),
        ("eloop_after_open", "INVALID_PATH"),
    ])
    def test_filesystem_exceptions_are_classified_without_hash_match(
        self, tmp_path: Path, monkeypatch, failure: str, status: str
    ):
        import scripts.validate_week6_gate as validator

        approved = tmp_path / "datasets" / "negative_videos"
        approved.mkdir(parents=True)
        media = approved / "exception.mp4"
        payload = b"exception fixture"
        media.write_bytes(payload)
        claim = hashlib.sha256(payload).hexdigest()
        state = {"opened": False}
        original_open = validator._open_media_file
        original_stat = validator._stat_media_path
        original_resolve = validator._resolve_media_path

        def track_open(path: Path, approved_root: Path | None = None):
            state["opened"] = True
            return original_open(path, approved_root)

        def explode_open(*_args, **_kwargs):
            if failure == "open_oserror":
                raise OSError(errno.EIO, "injected I/O error")
            raise PermissionError("injected filesystem failure")

        def explode_stat(*args, **kwargs):
            if failure == "stat_after_open" and not state["opened"]:
                return original_stat(*args, **kwargs)
            raise PermissionError("injected stat failure")

        def explode_resolve(*args, **kwargs):
            if failure in ("resolve_after_open", "eloop_after_open") and not state["opened"]:
                return original_resolve(*args, **kwargs)
            if failure in ("eloop_pre_open", "eloop_after_open"):
                raise OSError(errno.ELOOP, "Too many levels of symbolic links")
            raise RuntimeError("injected resolution failure")

        if failure in ("open", "open_oserror"):
            monkeypatch.setattr(validator, "_open_media_file", explode_open)
        elif failure in ("stat", "stat_after_open"):
            monkeypatch.setattr(validator, "_open_media_file", track_open)
            monkeypatch.setattr(validator, "_stat_media_path", explode_stat)
        else:
            monkeypatch.setattr(validator, "_open_media_file", track_open)
            monkeypatch.setattr(validator, "_resolve_media_path", explode_resolve)

        result = verify_media_sha256(str(media), approved, claim, claim, repo_root=tmp_path)
        assert result["status"] == status
        assert result["sha256"] is None

    @pytest.mark.parametrize("bad_repo", [None, "D:/DACN_NCKH", 123])
    def test_load_approved_dataset_root_rejects_wrong_type_repo_root(self, bad_repo: Any):
        with pytest.raises(ValidationInputError) as caught:
            load_approved_dataset_root(bad_repo)
        assert caught.value.issue["code"] == "DATASET_ROOT_INVALID"

    @pytest.mark.parametrize("root_case", [
        "none", "string", "int", "missing_dir", "file_as_root", "outside_repo",
    ])
    def test_verify_media_sha256_rejects_missing_or_invalid_approved_root(
        self, tmp_path: Path, root_case: str
    ):
        repo = tmp_path / "repo"
        repo.mkdir()
        outside_dir = tmp_path / "outside_root"
        outside_dir.mkdir()
        file_root = repo / "not_a_dir"
        file_root.write_text("file", encoding="utf-8")
        claim = hashlib.sha256(b"payload").hexdigest()

        roots: dict[str, Any] = {
            "none": None,
            "string": str(repo),
            "int": 123,
            "missing_dir": repo / "does_not_exist",
            "file_as_root": file_root,
            "outside_repo": outside_dir,
        }
        result = verify_media_sha256("clip.mp4", roots[root_case], claim, claim, repo_root=repo)
        assert result["status"] == "INVALID_ROOT"
        assert result["error"] == "INVALID_ROOT"
        assert result["sha256"] is None

    def test_verify_media_sha256_rejects_special_file_mode(self, tmp_path: Path, monkeypatch):
        import scripts.validate_week6_gate as validator

        approved = tmp_path / "datasets" / "negative_videos"
        approved.mkdir(parents=True)
        media = approved / "fifo_stub.mp4"
        media.write_bytes(b"stub")
        claim = hashlib.sha256(b"stub").hexdigest()
        real_stat = media.stat()

        class FakeFifoStat:
            st_mode = stat.S_IFIFO | 0o600
            st_dev = real_stat.st_dev
            st_ino = real_stat.st_ino
            st_size = real_stat.st_size
            st_mtime_ns = real_stat.st_mtime_ns
            st_ctime_ns = real_stat.st_ctime_ns

        monkeypatch.setattr(validator, "_stat_media_path", lambda _p: FakeFifoStat())
        result = verify_media_sha256(str(media), approved, claim, claim, repo_root=tmp_path)
        assert result["status"] == "INVALID_PATH"
        assert result["error"] == "NOT_REGULAR_FILE"
        assert result["sha256"] is None

    def test_threaded_in_place_mutation_during_read_fails_closed(self, tmp_path: Path, monkeypatch):
        """Real OS-level concurrent in-place write during read (executes genuinely on Windows & POSIX)."""
        import scripts.validate_week6_gate as validator

        approved = tmp_path / "datasets" / "negative_videos"
        approved.mkdir(parents=True)
        media = approved / "mutated_in_place.mp4"
        original_bytes = b"deterministic threaded in-place payload"
        media.write_bytes(original_bytes)
        claim = hashlib.sha256(original_bytes).hexdigest()
        original_hash_stream = validator._sha256_stream

        entered_read = threading.Event()
        mutation_done = threading.Event()
        worker_error: list[BaseException] = []

        def worker():
            try:
                assert entered_read.wait(timeout=5.0)
                media.write_bytes(b"mutated bytes from concurrent writer thread")
            except BaseException as exc:
                worker_error.append(exc)
            finally:
                mutation_done.set()

        def synchronized_hash(stream):
            entered_read.set()
            assert mutation_done.wait(timeout=5.0)
            return original_hash_stream(stream)

        monkeypatch.setattr(validator, "_sha256_stream", synchronized_hash)
        thread = threading.Thread(target=worker, daemon=True)
        thread.start()
        result = verify_media_sha256(str(media), approved, claim, claim, repo_root=tmp_path)
        thread.join(timeout=5.0)
        assert not thread.is_alive()
        assert worker_error == []
        assert result["status"] == "FILE_CHANGED_DURING_READ"
        assert result["sha256"] is None

    @pytest.mark.parametrize("race_action,expected_status", [
        ("os_replace", "FILE_CHANGED_DURING_READ"),
        ("os_unlink", "MISSING_FILE"),
    ])
    def test_os_level_threaded_open_handle_replace_and_unlink_during_read(
        self, tmp_path: Path, monkeypatch, race_action: str, expected_status: str
    ):
        """Exercise either the actual mutation or the Windows sharing denial and release."""
        import scripts.validate_week6_gate as validator

        approved = tmp_path / "datasets" / "negative_videos"
        approved.mkdir(parents=True)
        media = approved / "raced_os.mp4"
        original_bytes = b"deterministic os-level open-handle race payload"
        media.write_bytes(original_bytes)
        claim = hashlib.sha256(original_bytes).hexdigest()
        original_hash_stream = validator._sha256_stream
        staged = approved / "raced_os_new.tmp"
        replacement = b"replaced inode bytes from concurrent writer"
        if race_action == "os_replace":
            staged.write_bytes(replacement)

        def mutate():
            if race_action == "os_replace":
                os.replace(staged, media)
            else:
                media.unlink()

        entered_read = threading.Event()
        mutation_done = threading.Event()
        os_lock_errors: list[PermissionError] = []
        unexpected_worker_errors: list[BaseException] = []

        def worker():
            try:
                assert entered_read.wait(timeout=5.0)
                try:
                    mutate()
                except PermissionError as exc:
                    os_lock_errors.append(exc)
            except BaseException as exc:
                unexpected_worker_errors.append(exc)
            finally:
                mutation_done.set()

        def synchronized_hash(stream):
            entered_read.set()
            assert mutation_done.wait(timeout=5.0)
            return original_hash_stream(stream)

        monkeypatch.setattr(validator, "_sha256_stream", synchronized_hash)
        thread = threading.Thread(target=worker, daemon=True)
        thread.start()
        result = verify_media_sha256(str(media), approved, claim, claim, repo_root=tmp_path)
        thread.join(timeout=5.0)
        assert not thread.is_alive()
        assert unexpected_worker_errors == []
        if os_lock_errors:
            assert os.name == "nt" and os_lock_errors[0].winerror in (5, 32), os_lock_errors
            assert result == {"status": "HASH_MATCH", "sha256": claim, "error": None}
            assert media.read_bytes() == original_bytes
            if race_action == "os_replace":
                assert staged.read_bytes() == replacement
            mutate()  # The exact denied operation must succeed once the verifier closes its handle.
            if race_action == "os_replace":
                assert not staged.exists()
                assert media.read_bytes() == replacement
            else:
                assert not media.exists()
            return
        assert result["status"] == expected_status
        assert result["sha256"] is None

    @pytest.mark.parametrize("status", ["HASH_MATCH", "HASH_MISMATCH"])
    def test_media_verification_releases_handles_before_returning(self, tmp_path: Path, status: str):
        approved = tmp_path / "approved"
        nested = approved / "nested"
        nested.mkdir(parents=True)
        media = nested / "clip.mp4"
        media.write_bytes(b"synthetic media bytes")
        expected = hashlib.sha256(media.read_bytes() if status == "HASH_MATCH" else b"other bytes").hexdigest()
        result = verify_media_sha256(str(media), approved, expected, expected, repo_root=tmp_path)
        assert result["status"] == status

        replacement = nested / "replacement.tmp"
        replacement.write_bytes(b"replacement after verification")
        os.replace(replacement, media)
        moved = nested.rename(approved / "moved")
        assert (moved / media.name).read_bytes() == b"replacement after verification"
        (moved / media.name).unlink()
        assert not list(moved.iterdir())

    @pytest.mark.parametrize(("failure", "expected"), [
        ("read", "UNREADABLE_FILE"),
        ("post_read_stat", "MISSING_FILE"),
        ("close", "UNREADABLE_FILE"),
        ("read_and_close", "UNREADABLE_FILE"),
        ("stat_and_close", "MISSING_FILE"),
    ])
    def test_media_error_lifecycle(self, tmp_path, monkeypatch, caplog, failure, expected):
        import scripts.validate_week6_gate as validator

        approved = tmp_path / "approved"
        approved.mkdir()
        media = approved / "clip.mp4"
        payload = b"synthetic media bytes"
        media.write_bytes(payload)
        digest = hashlib.sha256(payload).hexdigest()
        original_open = validator._open_media_file
        original_stat = validator._stat_media_path
        opened = []
        stats = 0
        closes = 0

        class FaultedStream:
            def __init__(self, stream):
                self.stream = stream
                self.fd = stream.fileno()

            def fileno(self):
                return self.fd

            def read(self, size):
                if failure in {"read", "read_and_close"}:
                    raise OSError(errno.EIO, "primary read failure")
                return self.stream.read(size)

            def close(self):
                nonlocal closes
                closes += 1
                self.stream.close()
                if failure in {"close", "read_and_close", "stat_and_close"}:
                    raise OSError(errno.ELOOP, "secondary close failure")

            def __enter__(self):
                return self

            def __exit__(self, *_):
                self.close()

        def open_stream(*args):
            stream = FaultedStream(original_open(*args))
            opened.append(stream)
            return stream

        def stat_path(path):
            nonlocal stats
            stats += 1
            if stats == 2 and failure in {"post_read_stat", "stat_and_close"}:
                raise FileNotFoundError(errno.ENOENT, "primary post-read stat failure")
            return original_stat(path)

        monkeypatch.setattr(validator, "_open_media_file", open_stream)
        monkeypatch.setattr(validator, "_stat_media_path", stat_path)
        result = verify_media_sha256(str(media), approved, digest, digest, repo_root=tmp_path)

        assert result == {"status": expected, "sha256": None, "error": expected}
        if failure in {"close", "read_and_close", "stat_and_close"}:
            assert "secondary close failure" in caplog.text
        stream, = opened
        assert closes == 1
        assert stream.stream.closed
        with pytest.raises(OSError) as closed:
            os.fstat(stream.fd)
        assert closed.value.errno == errno.EBADF
        assert media.rename(approved / "after.mp4").read_bytes() == payload

    def test_media_fd_cleanup_reports_secondary_failure_and_preserves_primary(self, tmp_path, monkeypatch, caplog):
        import scripts.validate_week6_gate as validator

        approved = tmp_path / "approved"
        approved.mkdir()
        media = approved / "clip.mp4"
        media.write_bytes(b"fixture")
        real_close = os.close
        opened = []
        closed = []

        def fail_fdopen(fd, *_):
            opened.append(fd)
            raise OSError(errno.EMFILE, "primary fdopen failure")

        def fault_after_close(fd):
            real_close(fd)
            if fd in opened:
                closed.append(fd)
                raise OSError(errno.EIO, "secondary descriptor cleanup failure")

        with monkeypatch.context() as m:
            m.setattr(os, "fdopen", fail_fdopen)
            m.setattr(os, "close", fault_after_close)
            with pytest.raises(OSError) as primary:
                validator._open_media_file(media.resolve(), approved.resolve())
        assert primary.value.errno == errno.EMFILE
        fd, = opened
        assert closed == [fd]
        assert "secondary descriptor cleanup failure" in caplog.text
        with pytest.raises(OSError) as already_closed:
            os.fstat(fd)
        assert already_closed.value.errno == errno.EBADF

    def test_unit_post_read_disappearance_hook_classifies_missing_file(self, tmp_path: Path, monkeypatch):
        """Unit-level hook test (not OS-level unlink): FileNotFoundError on post-read stat fails closed."""
        import scripts.validate_week6_gate as validator

        approved = tmp_path / "datasets" / "negative_videos"
        approved.mkdir(parents=True)
        media = approved / "unit_disappear.mp4"
        payload = b"unit post-read disappearance payload"
        media.write_bytes(payload)
        claim = hashlib.sha256(payload).hexdigest()
        state = {"hashed": False}
        original_hash_stream = validator._sha256_stream
        original_stat = validator._stat_media_path

        def track_hash(stream):
            digest = original_hash_stream(stream)
            state["hashed"] = True
            return digest

        def missing_after_hash(path: Path):
            if state["hashed"]:
                raise FileNotFoundError(errno.ENOENT, "simulated post-read unlink", str(path))
            return original_stat(path)

        monkeypatch.setattr(validator, "_sha256_stream", track_hash)
        monkeypatch.setattr(validator, "_stat_media_path", missing_after_hash)
        result = verify_media_sha256(str(media), approved, claim, claim, repo_root=tmp_path)
        assert state["hashed"] is True
        assert result["status"] == "MISSING_FILE"
        assert result["error"] == "MISSING_FILE"
        assert result["sha256"] is None

    @pytest.mark.parametrize("scenario,expected_status,expected_error", [
        ("eloop_on_open", "INVALID_PATH", "INVALID_PATH"),
        ("fifo_fd_stat", "INVALID_PATH", "NOT_REGULAR_FILE"),
        ("fstat_error", "UNREADABLE_FILE", "UNREADABLE_FILE"),
        ("fdopen_error", "UNREADABLE_FILE", "UNREADABLE_FILE"),
    ])
    def test_open_media_file_posix_uses_o_nofollow_o_nonblock_and_closes_fd_on_error(
        self, tmp_path: Path, monkeypatch, scenario: str, expected_status: str, expected_error: str
    ):
        """Unit mock of POSIX dir_fd + O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC error & fd-cleanup paths."""
        import scripts.validate_week6_gate as validator

        approved = tmp_path / "datasets" / "negative_videos"
        approved.mkdir(parents=True)
        media = approved / "posix_safe_open.mp4"
        payload = b"posix safe open test bytes"
        media.write_bytes(payload)
        claim = hashlib.sha256(payload).hexdigest()
        real_stat = media.stat()
        root_real_stat = approved.stat()

        fake_nofollow = 0x20000
        fake_directory = 0x10000
        fake_nonblock = 0x00800
        fake_cloexec = 0x80000
        root_fd = 98001
        leaf_fd = 98765
        root_raw = os.fspath(approved.resolve(strict=True))
        original_open = os.open
        original_fstat = os.fstat
        original_fdopen = os.fdopen
        original_close = os.close
        original_hash_stream = validator._sha256_stream
        open_calls: list[tuple[str, int, int | None]] = []
        closed_fds: list[int] = []
        hash_calls = {"count": 0}

        class FakeFifoStat:
            st_mode = stat.S_IFIFO | 0o600
            st_dev = real_stat.st_dev
            st_ino = real_stat.st_ino
            st_size = real_stat.st_size
            st_mtime_ns = real_stat.st_mtime_ns
            st_ctime_ns = real_stat.st_ctime_ns

        def fake_os_open(raw_path: str, flags: int, *args, dir_fd=None, **kwargs):
            if raw_path == root_raw and dir_fd is None:
                open_calls.append((raw_path, flags, dir_fd))
                return root_fd
            if raw_path == media.name and dir_fd == root_fd:
                open_calls.append((raw_path, flags, dir_fd))
                if scenario == "eloop_on_open":
                    raise OSError(errno.ELOOP, "Too many levels of symbolic links", raw_path)
                return leaf_fd
            return original_open(raw_path, flags, *args, **kwargs)

        def fake_os_fstat(fd: int):
            if fd == root_fd:
                return root_real_stat
            if fd != leaf_fd:
                return original_fstat(fd)
            if scenario == "fifo_fd_stat":
                return FakeFifoStat()
            if scenario == "fstat_error":
                raise OSError(errno.EIO, "fstat I/O failure")
            return real_stat

        def fake_os_fdopen(fd: int, mode: str, *args, **kwargs):
            if fd != leaf_fd:
                return original_fdopen(fd, mode, *args, **kwargs)
            assert mode == "rb"
            raise OSError(errno.EMFILE, "fdopen failure")

        def fake_os_close(fd: int):
            if fd in (root_fd, leaf_fd):
                closed_fds.append(fd)
                return
            original_close(fd)

        def spy_hash(stream):
            hash_calls["count"] += 1
            return original_hash_stream(stream)

        monkeypatch.setattr(validator, "_media_platform_name", lambda: "posix")
        monkeypatch.setattr(validator, "_supports_dir_fd_open", lambda: True)
        monkeypatch.setattr(os, "O_NOFOLLOW", fake_nofollow, raising=False)
        monkeypatch.setattr(os, "O_DIRECTORY", fake_directory, raising=False)
        monkeypatch.setattr(os, "O_NONBLOCK", fake_nonblock, raising=False)
        monkeypatch.setattr(os, "O_CLOEXEC", fake_cloexec, raising=False)
        monkeypatch.setattr(os, "open", fake_os_open)
        monkeypatch.setattr(os, "fstat", fake_os_fstat)
        monkeypatch.setattr(os, "fdopen", fake_os_fdopen)
        monkeypatch.setattr(os, "close", fake_os_close)
        monkeypatch.setattr(validator, "_sha256_stream", spy_hash)

        result = verify_media_sha256(str(media), approved, claim, claim, repo_root=tmp_path)
        assert result["status"] == expected_status
        assert result["error"] == expected_error
        assert result["sha256"] is None
        assert hash_calls["count"] == 0
        assert len(open_calls) == 2
        expected_root_flags = os.O_RDONLY | fake_directory | fake_nofollow | fake_cloexec
        expected_leaf_flags = os.O_RDONLY | fake_nofollow | fake_nonblock | fake_cloexec
        assert open_calls[0] == (root_raw, expected_root_flags, None)
        assert open_calls[1] == (media.name, expected_leaf_flags, root_fd)
        assert not (open_calls[0][1] & (os.O_WRONLY | os.O_RDWR))
        assert not (open_calls[1][1] & (os.O_WRONLY | os.O_RDWR))
        assert closed_fds.count(root_fd) == 1
        if scenario == "eloop_on_open":
            assert leaf_fd not in closed_fds
        else:
            assert closed_fds.count(leaf_fd) == 1

    def test_open_media_file_posix_dir_fd_traversal_happy_path_and_closes_intermediate_fds(
        self, tmp_path: Path, monkeypatch
    ):
        """Unit mock of POSIX multi-level dir_fd traversal happy path (not POSIX kernel verification)."""
        import io
        import scripts.validate_week6_gate as validator

        approved = tmp_path / "datasets" / "negative_videos"
        nested = approved / "sub1" / "sub2"
        nested.mkdir(parents=True)
        media = nested / "clip.mp4"
        payload = b"nested posix dir_fd happy path bytes"
        media.write_bytes(payload)
        claim = hashlib.sha256(payload).hexdigest()
        media_stat = media.stat()
        root_stat = approved.stat()
        root_raw = os.fspath(approved.resolve(strict=True))

        fake_nofollow = 0x20000
        fake_directory = 0x10000
        fake_nonblock = 0x00800
        fake_cloexec = 0x80000
        root_fd, sub1_fd, sub2_fd, leaf_fd = 91001, 91002, 91003, 91004
        original_open = os.open
        original_fstat = os.fstat
        original_fdopen = os.fdopen
        original_close = os.close
        open_calls: list[tuple[str, int, int | None]] = []
        closed_fds: list[int] = []

        class FakeStream(io.BytesIO):
            def fileno(self) -> int:
                return leaf_fd

        def fake_os_open(raw_path: str, flags: int, *args, dir_fd=None, **kwargs):
            if raw_path == root_raw and dir_fd is None:
                open_calls.append((raw_path, flags, dir_fd))
                return root_fd
            if raw_path == "sub1" and dir_fd == root_fd:
                open_calls.append((raw_path, flags, dir_fd))
                return sub1_fd
            if raw_path == "sub2" and dir_fd == sub1_fd:
                open_calls.append((raw_path, flags, dir_fd))
                return sub2_fd
            if raw_path == "clip.mp4" and dir_fd == sub2_fd:
                open_calls.append((raw_path, flags, dir_fd))
                return leaf_fd
            return original_open(raw_path, flags, *args, **kwargs)

        def fake_os_fstat(fd: int):
            if fd == root_fd:
                return root_stat
            if fd == leaf_fd:
                return media_stat
            return original_fstat(fd)

        def fake_os_fdopen(fd: int, mode: str, *args, **kwargs):
            if fd == leaf_fd:
                assert mode == "rb"
                return FakeStream(payload)
            return original_fdopen(fd, mode, *args, **kwargs)

        def fake_os_close(fd: int):
            if fd in (root_fd, sub1_fd, sub2_fd, leaf_fd):
                closed_fds.append(fd)
                return
            original_close(fd)

        monkeypatch.setattr(validator, "_media_platform_name", lambda: "posix")
        monkeypatch.setattr(validator, "_supports_dir_fd_open", lambda: True)
        monkeypatch.setattr(os, "O_NOFOLLOW", fake_nofollow, raising=False)
        monkeypatch.setattr(os, "O_DIRECTORY", fake_directory, raising=False)
        monkeypatch.setattr(os, "O_NONBLOCK", fake_nonblock, raising=False)
        monkeypatch.setattr(os, "O_CLOEXEC", fake_cloexec, raising=False)
        monkeypatch.setattr(os, "open", fake_os_open)
        monkeypatch.setattr(os, "fstat", fake_os_fstat)
        monkeypatch.setattr(os, "fdopen", fake_os_fdopen)
        monkeypatch.setattr(os, "close", fake_os_close)

        result = verify_media_sha256(str(media), approved, claim, claim, repo_root=tmp_path)
        assert result["status"] == "HASH_MATCH"
        assert result["sha256"] == claim
        assert result["error"] is None
        expected_root = os.O_RDONLY | fake_directory | fake_nofollow | fake_cloexec
        expected_dir = os.O_RDONLY | fake_directory | fake_nofollow | fake_cloexec
        expected_leaf = os.O_RDONLY | fake_nofollow | fake_nonblock | fake_cloexec
        assert open_calls == [
            (root_raw, expected_root, None),
            ("sub1", expected_dir, root_fd),
            ("sub2", expected_dir, sub1_fd),
            ("clip.mp4", expected_leaf, sub2_fd),
        ]
        assert all(not (f & (os.O_WRONLY | os.O_RDWR)) for _, f, _ in open_calls)
        assert closed_fds == [root_fd, sub1_fd, sub2_fd]

    def test_open_media_file_posix_parent_dir_symlink_swap_rejected_before_leaf_open(
        self, tmp_path: Path, monkeypatch
    ):
        """Unit mock: ELOOP on intermediate directory rejects traversal before leaf is ever opened."""
        import scripts.validate_week6_gate as validator

        approved = tmp_path / "datasets" / "negative_videos"
        nested = approved / "sub1" / "sub2"
        nested.mkdir(parents=True)
        media = nested / "clip.mp4"
        payload = b"must not open leaf if parent is symlink"
        media.write_bytes(payload)
        claim = hashlib.sha256(payload).hexdigest()
        root_stat = approved.stat()
        root_raw = os.fspath(approved.resolve(strict=True))

        fake_nofollow = 0x20000
        fake_directory = 0x10000
        fake_nonblock = 0x00800
        fake_cloexec = 0x80000
        root_fd = 92001
        original_open = os.open
        original_fstat = os.fstat
        original_close = os.close
        original_hash_stream = validator._sha256_stream
        open_calls: list[tuple[str, int, int | None]] = []
        closed_fds: list[int] = []
        hash_calls = {"count": 0}

        def fake_os_open(raw_path: str, flags: int, *args, dir_fd=None, **kwargs):
            if raw_path == root_raw and dir_fd is None:
                open_calls.append((raw_path, flags, dir_fd))
                return root_fd
            if raw_path == "sub1" and dir_fd == root_fd:
                open_calls.append((raw_path, flags, dir_fd))
                raise OSError(errno.ELOOP, "parent directory swapped to symlink", raw_path)
            if raw_path in ("sub2", "clip.mp4"):
                raise AssertionError(f"must not descend into {raw_path} after parent ELOOP")
            return original_open(raw_path, flags, *args, **kwargs)

        def fake_os_fstat(fd: int):
            if fd == root_fd:
                return root_stat
            return original_fstat(fd)

        def fake_os_close(fd: int):
            if fd == root_fd:
                closed_fds.append(fd)
                return
            original_close(fd)

        def spy_hash(stream):
            hash_calls["count"] += 1
            return original_hash_stream(stream)

        monkeypatch.setattr(validator, "_media_platform_name", lambda: "posix")
        monkeypatch.setattr(validator, "_supports_dir_fd_open", lambda: True)
        monkeypatch.setattr(os, "O_NOFOLLOW", fake_nofollow, raising=False)
        monkeypatch.setattr(os, "O_DIRECTORY", fake_directory, raising=False)
        monkeypatch.setattr(os, "O_NONBLOCK", fake_nonblock, raising=False)
        monkeypatch.setattr(os, "O_CLOEXEC", fake_cloexec, raising=False)
        monkeypatch.setattr(os, "open", fake_os_open)
        monkeypatch.setattr(os, "fstat", fake_os_fstat)
        monkeypatch.setattr(os, "close", fake_os_close)
        monkeypatch.setattr(validator, "_sha256_stream", spy_hash)

        result = verify_media_sha256(str(media), approved, claim, claim, repo_root=tmp_path)
        assert result["status"] == "INVALID_PATH"
        assert result["error"] == "INVALID_PATH"
        assert result["sha256"] is None
        assert hash_calls["count"] == 0
        assert len(open_calls) == 2
        assert open_calls[1][0] == "sub1"
        assert open_calls[1][1] == (os.O_RDONLY | fake_directory | fake_nofollow | fake_cloexec)
        assert closed_fds == [root_fd]

    def test_open_media_file_fdopen_ebadf_cleanup_does_not_mask_original_exception(
        self, tmp_path: Path, monkeypatch
    ):
        """SEC-F2: if os.fdopen fails after closing fd internally, EBADF from cleanup must not mask it."""
        import scripts.validate_week6_gate as validator

        approved = tmp_path / "datasets" / "negative_videos"
        approved.mkdir(parents=True)
        media = approved / "ebadf_cleanup.mp4"
        media.write_bytes(b"cleanup payload")
        real_stat = media.stat()
        fake_fd = 93001
        target_raw = os.fspath(media.resolve(strict=True))
        original_open = os.open
        original_fstat = os.fstat
        original_fdopen = os.fdopen
        original_close = os.close
        close_attempts = {"count": 0}

        def fake_os_open(raw_path: str, flags: int, *args, **kwargs):
            if raw_path != target_raw:
                return original_open(raw_path, flags, *args, **kwargs)
            return fake_fd

        def fake_os_fstat(fd: int):
            if fd != fake_fd:
                return original_fstat(fd)
            return real_stat

        def fake_os_fdopen(fd: int, mode: str, *args, **kwargs):
            if fd != fake_fd:
                return original_fdopen(fd, mode, *args, **kwargs)
            raise OSError(errno.EMFILE, "original fdopen error")

        def fake_os_close(fd: int):
            if fd != fake_fd:
                return original_close(fd)
            close_attempts["count"] += 1
            raise OSError(errno.EBADF, "Bad file descriptor")

        monkeypatch.setattr(validator, "_media_platform_name", lambda: "nt")
        monkeypatch.setattr(os, "open", fake_os_open)
        monkeypatch.setattr(os, "fstat", fake_os_fstat)
        monkeypatch.setattr(os, "fdopen", fake_os_fdopen)
        monkeypatch.setattr(os, "close", fake_os_close)

        with pytest.raises(OSError) as caught:
            validator._open_media_file(media.resolve(strict=True), approved.resolve(strict=True))
        assert caught.value.errno == errno.EMFILE
        assert "original fdopen error" in str(caught.value)
        assert close_attempts["count"] == 1

    @pytest.mark.parametrize("case", [
        "missing_o_nofollow",
        "missing_o_directory",
        "dir_fd_unsupported",
        "unknown_os",
    ])
    def test_open_media_file_refuses_insecure_fallback_when_nofollow_unsupported(
        self, tmp_path: Path, monkeypatch, case: str
    ):
        import scripts.validate_week6_gate as validator

        approved = tmp_path / "datasets" / "negative_videos"
        approved.mkdir(parents=True)
        media = approved / "no_fallback.mp4"
        payload = b"must never be opened via fallback"
        media.write_bytes(payload)
        claim = hashlib.sha256(payload).hexdigest()
        open_called = {"count": 0}
        path_open_called = {"count": 0}
        hash_called = {"count": 0}
        original_path_open = Path.open
        target_resolved = media.resolve(strict=True)

        def fail_if_open_called(*_args, **_kwargs):
            open_called["count"] += 1
            raise AssertionError("os.open must not be called when safe no-follow open is unavailable")

        def spy_path_open(self_path: Path, *args, **kwargs):
            if self_path.resolve(strict=False) == target_resolved:
                path_open_called["count"] += 1
                raise AssertionError("Path.open fallback must not be used")
            return original_path_open(self_path, *args, **kwargs)

        def fail_if_hash_called(*_args, **_kwargs):
            hash_called["count"] += 1
            raise AssertionError("_sha256_stream must not be called when safe open fails")

        monkeypatch.setattr(
            validator,
            "_media_platform_name",
            lambda: "unknown_os" if case == "unknown_os" else "posix",
        )
        if case == "missing_o_nofollow":
            monkeypatch.delattr(os, "O_NOFOLLOW", raising=False)
            monkeypatch.setattr(os, "O_DIRECTORY", 0x10000, raising=False)
            monkeypatch.setattr(validator, "_supports_dir_fd_open", lambda: True)
        elif case == "missing_o_directory":
            monkeypatch.setattr(os, "O_NOFOLLOW", 0x20000, raising=False)
            monkeypatch.delattr(os, "O_DIRECTORY", raising=False)
            monkeypatch.setattr(validator, "_supports_dir_fd_open", lambda: True)
        elif case == "dir_fd_unsupported":
            monkeypatch.setattr(os, "O_NOFOLLOW", 0x20000, raising=False)
            monkeypatch.setattr(os, "O_DIRECTORY", 0x10000, raising=False)
            monkeypatch.setattr(validator, "_supports_dir_fd_open", lambda: False)
        monkeypatch.setattr(os, "open", fail_if_open_called)
        monkeypatch.setattr(Path, "open", spy_path_open)
        monkeypatch.setattr(validator, "_sha256_stream", fail_if_hash_called)

        result = verify_media_sha256(str(media), approved, claim, claim, repo_root=tmp_path)
        assert result["status"] == "UNREADABLE_FILE"
        assert result["error"] == "UNREADABLE_FILE"
        assert result["sha256"] is None
        assert open_called["count"] == 0
        assert path_open_called["count"] == 0
        assert hash_called["count"] == 0

    @pytest.mark.parametrize("win_case,expected_status,expected_error,expect_fd_close", [
        ("lstat_symlink", "INVALID_PATH", "INVALID_PATH", False),
        ("parent_lstat_symlink", "INVALID_PATH", "INVALID_PATH", False),
        ("fd_non_regular", "INVALID_PATH", "NOT_REGULAR_FILE", True),
    ])
    def test_open_media_file_windows_refuses_symlink_lstat_and_closes_fd_on_non_regular(
        self, tmp_path: Path, monkeypatch, win_case: str,
        expected_status: str, expected_error: str, expect_fd_close: bool
    ):
        import scripts.validate_week6_gate as validator

        approved = tmp_path / "datasets" / "negative_videos"
        sub = approved / "sub"
        sub.mkdir(parents=True)
        media = sub / "win_safe_open.mp4"
        payload = b"windows safe open check"
        media.write_bytes(payload)
        claim = hashlib.sha256(payload).hexdigest()
        real_stat = media.stat()
        fake_fd = 87654
        target_raw = os.fspath(media.resolve(strict=True))
        parent_raw = os.fspath(sub.resolve(strict=True))
        original_lstat = os.lstat
        original_open = os.open
        original_fstat = os.fstat
        original_close = os.close
        open_called = {"count": 0}
        closed_fds: list[int] = []
        hash_called = {"count": 0}

        class FakeStat:
            st_mode = (
                (stat.S_IFLNK | 0o777)
                if win_case in ("lstat_symlink", "parent_lstat_symlink")
                else (stat.S_IFIFO | 0o600)
            )
            st_dev = real_stat.st_dev
            st_ino = real_stat.st_ino
            st_size = real_stat.st_size
            st_mtime_ns = real_stat.st_mtime_ns
            st_ctime_ns = real_stat.st_ctime_ns

        def fake_lstat(raw_path: str, *args, **kwargs):
            raw = os.fspath(raw_path)
            if win_case == "parent_lstat_symlink" and raw == parent_raw:
                return FakeStat()
            if win_case == "lstat_symlink" and raw == target_raw:
                return FakeStat()
            return original_lstat(raw_path, *args, **kwargs)

        def fake_os_open(raw_path: str, flags: int, *args, **kwargs):
            if raw_path != target_raw:
                return original_open(raw_path, flags, *args, **kwargs)
            open_called["count"] += 1
            return fake_fd

        def fake_os_fstat(fd: int):
            if fd != fake_fd:
                return original_fstat(fd)
            return FakeStat()

        def fake_os_close(fd: int):
            if fd != fake_fd:
                return original_close(fd)
            closed_fds.append(fd)

        def fail_if_hash_called(*_args, **_kwargs):
            hash_called["count"] += 1
            raise AssertionError("_sha256_stream must not run on rejected file")

        monkeypatch.setattr(validator, "_media_platform_name", lambda: "nt")
        monkeypatch.setattr(os, "lstat", fake_lstat)
        monkeypatch.setattr(os, "open", fake_os_open)
        monkeypatch.setattr(os, "fstat", fake_os_fstat)
        monkeypatch.setattr(os, "close", fake_os_close)
        monkeypatch.setattr(validator, "_sha256_stream", fail_if_hash_called)

        result = verify_media_sha256(str(media), approved, claim, claim, repo_root=tmp_path)
        assert result["status"] == expected_status
        assert result["error"] == expected_error
        assert result["sha256"] is None
        assert hash_called["count"] == 0
        if expect_fd_close:
            assert open_called["count"] == 1
            assert closed_fds == [fake_fd]
        else:
            assert open_called["count"] == 0
            assert closed_fds == []

    def test_verify_media_sha256_never_reads_external_bytes_on_pre_open_escape(
        self, tmp_path: Path, monkeypatch
    ):
        """Containment re-check after open rejects escape BEFORE _sha256_stream reads any byte."""
        import scripts.validate_week6_gate as validator

        approved = tmp_path / "datasets" / "negative_videos"
        approved.mkdir(parents=True)
        media = approved / "escape_before_read.mp4"
        outside = tmp_path / "outside_secret.mp4"
        payload = b"approved payload"
        media.write_bytes(payload)
        outside.write_bytes(payload)
        claim = hashlib.sha256(payload).hexdigest()
        state = {"opened": False, "hash_calls": 0}
        original_open = validator._open_media_file
        original_resolve = validator._resolve_media_path
        original_hash_stream = validator._sha256_stream

        def track_open(path: Path, approved_root: Path | None = None):
            state["opened"] = True
            return original_open(path, approved_root)

        def escape_after_open(path: Path) -> Path:
            if state["opened"]:
                return outside.resolve(strict=True)
            return original_resolve(path)

        def spy_hash(stream):
            state["hash_calls"] += 1
            return original_hash_stream(stream)

        monkeypatch.setattr(validator, "_open_media_file", track_open)
        monkeypatch.setattr(validator, "_resolve_media_path", escape_after_open)
        monkeypatch.setattr(validator, "_sha256_stream", spy_hash)

        result = verify_media_sha256(str(media), approved, claim, claim, repo_root=tmp_path)
        assert result["status"] == "INVALID_PATH"
        assert result["error"] == "INVALID_PATH"
        assert result["sha256"] is None
        assert state["hash_calls"] == 0

    def test_relative_symlink_escape_is_invalid_path(self, tmp_path: Path):
        """OS-level relative symlink escape (approved/sub/link.mp4 -> ../../../outside_rel.mp4)."""
        approved = tmp_path / "datasets" / "negative_videos"
        sub = approved / "sub"
        sub.mkdir(parents=True)
        outside = tmp_path / "outside_rel.mp4"
        outside.write_bytes(b"outside relative target bytes")
        link = sub / "link.mp4"
        try:
            link.symlink_to(Path("..") / ".." / ".." / "outside_rel.mp4")
        except (OSError, NotImplementedError) as exc:
            pytest.fail(f"relative-symlink scenario not executed because this host cannot create symlinks: {exc}")
        claim = hashlib.sha256(outside.read_bytes()).hexdigest()
        result = verify_media_sha256(str(link), approved, claim, claim, repo_root=tmp_path)
        assert result["status"] == "INVALID_PATH"
        assert result["sha256"] is None

    @pytest.mark.parametrize("swap_stage", ["pre_read", "post_read"])
    def test_candidate_in_root_symlink_swap_to_outside_fails_closed(
        self, tmp_path: Path, monkeypatch, swap_stage: str
    ):
        """Unit test: candidate != resolved swapped to outside same-content target fails closed."""
        import scripts.validate_week6_gate as validator

        approved = tmp_path / "datasets" / "negative_videos"
        approved.mkdir(parents=True)
        target = approved / "real_target.mp4"
        candidate_alias = approved / "alias_link.mp4"
        outside = tmp_path / "outside_same_sha.mp4"
        payload = b"identical bytes for candidate symlink swap"
        target.write_bytes(payload)
        outside.write_bytes(payload)
        claim = hashlib.sha256(payload).hexdigest()

        state = {"opened": False, "hashed": False, "hash_calls": 0}
        original_open = validator._open_media_file
        original_resolve = validator._resolve_media_path
        original_hash_stream = validator._sha256_stream

        def track_open(path: Path, approved_root: Path | None = None):
            state["opened"] = True
            return original_open(path, approved_root)

        def swap_candidate_resolve(path: Path) -> Path:
            if path == candidate_alias:
                if swap_stage == "pre_read" and state["opened"]:
                    return outside.resolve(strict=True)
                if swap_stage == "post_read" and state["hashed"]:
                    return outside.resolve(strict=True)
                return target.resolve(strict=True)
            return original_resolve(path)

        def track_hash(stream):
            state["hash_calls"] += 1
            digest = original_hash_stream(stream)
            state["hashed"] = True
            return digest

        monkeypatch.setattr(validator, "_open_media_file", track_open)
        monkeypatch.setattr(validator, "_resolve_media_path", swap_candidate_resolve)
        monkeypatch.setattr(validator, "_sha256_stream", track_hash)

        result = verify_media_sha256(str(candidate_alias), approved, claim, claim, repo_root=tmp_path)
        assert result["status"] == "INVALID_PATH"
        assert result["sha256"] is None
        if swap_stage == "pre_read":
            assert state["hash_calls"] == 0
        else:
            assert state["hash_calls"] == 1

    @pytest.mark.parametrize("rename_case,expected_status", [
        ("pre_open_move_out", "MISSING_FILE"),
        ("pre_open_move_and_decoy", "FILE_CHANGED_DURING_READ"),
        ("during_read_move_out", "MISSING_FILE"),
    ])
    def test_directory_rename_race_before_open_and_during_read(
        self, tmp_path: Path, monkeypatch, rename_case: str, expected_status: str
    ):
        """Exercise directory moves before open or verify actual open-handle behavior."""
        import scripts.validate_week6_gate as validator

        approved = tmp_path / "datasets" / "negative_videos"
        sub = approved / "sub_dir"
        sub.mkdir(parents=True)
        media = sub / "clip.mp4"
        payload = b"directory rename race bytes"
        media.write_bytes(payload)
        claim = hashlib.sha256(payload).hexdigest()
        moved_sub = tmp_path / "moved_outside_sub"

        original_open = validator._open_media_file
        original_hash_stream = validator._sha256_stream
        hash_calls = {"count": 0}

        if rename_case in ("pre_open_move_out", "pre_open_move_and_decoy"):
            def rename_before_open(path: Path, approved_root: Path | None = None):
                os.replace(sub, moved_sub)
                if rename_case == "pre_open_move_and_decoy":
                    sub.mkdir()
                    (sub / "clip.mp4").write_bytes(payload)
                return original_open(path, approved_root)

            def spy_hash(stream):
                hash_calls["count"] += 1
                return original_hash_stream(stream)

            monkeypatch.setattr(validator, "_open_media_file", rename_before_open)
            monkeypatch.setattr(validator, "_sha256_stream", spy_hash)
            result = verify_media_sha256(str(media), approved, claim, claim, repo_root=tmp_path)
            assert result["status"] == expected_status
            assert result["sha256"] is None
            assert hash_calls["count"] == 0
        else:
            entered_read = threading.Event()
            rename_done = threading.Event()
            os_lock_errors: list[PermissionError] = []
            unexpected_errors: list[BaseException] = []

            def worker():
                try:
                    assert entered_read.wait(timeout=5.0)
                    try:
                        os.replace(sub, moved_sub)
                    except PermissionError as exc:
                        os_lock_errors.append(exc)
                except BaseException as exc:
                    unexpected_errors.append(exc)
                finally:
                    rename_done.set()

            def sync_hash(stream):
                entered_read.set()
                assert rename_done.wait(timeout=5.0)
                return original_hash_stream(stream)

            monkeypatch.setattr(validator, "_sha256_stream", sync_hash)
            thread = threading.Thread(target=worker, daemon=True)
            thread.start()
            result = verify_media_sha256(str(media), approved, claim, claim, repo_root=tmp_path)
            thread.join(timeout=5.0)
            assert not thread.is_alive()
            assert unexpected_errors == []
            if os_lock_errors:
                assert os.name == "nt" and os_lock_errors[0].winerror in (5, 32), os_lock_errors
                assert result == {"status": "HASH_MATCH", "sha256": claim, "error": None}
                assert media.read_bytes() == payload
                assert not moved_sub.exists()
                os.replace(sub, moved_sub)
                assert not sub.exists()
                assert (moved_sub / media.name).read_bytes() == payload
                return
            assert result["status"] == expected_status
            assert result["sha256"] is None

    @pytest.mark.parametrize("root_case,expected_status", [
        ("windows_root_lstat_symlink", "INVALID_ROOT"),
        ("root_identity_changed_before_read", "INVALID_ROOT"),
        ("root_identity_changed_during_containment_check", "INVALID_ROOT"),
        ("root_identity_changed_during_read", "INVALID_ROOT"),
    ])
    def test_approved_root_symlink_and_identity_change_fail_closed(
        self, tmp_path: Path, monkeypatch, root_case: str, expected_status: str
    ):
        """Unit test: approved_root swapped to symlink or different inode fails closed."""
        import scripts.validate_week6_gate as validator

        approved = tmp_path / "datasets" / "negative_videos"
        approved.mkdir(parents=True)
        media = approved / "root_check.mp4"
        payload = b"approved root identity test bytes"
        media.write_bytes(payload)
        claim = hashlib.sha256(payload).hexdigest()
        root_raw = os.fspath(approved.resolve(strict=True))
        real_root_stat = os.lstat(root_raw)
        original_lstat = os.lstat
        original_open = validator._open_media_file
        original_resolve = validator._resolve_media_path
        original_hash_stream = validator._sha256_stream
        phase = "initial"
        injected = False
        hash_calls = 0
        mutation_phase = {
            "windows_root_lstat_symlink": "opening",
            "root_identity_changed_before_read": "opened",
            "root_identity_changed_during_containment_check": "resolved_after_open",
            "root_identity_changed_during_read": "hashed",
        }[root_case]

        class FakeRootStat:
            st_mode = (stat.S_IFLNK | 0o777) if root_case == "windows_root_lstat_symlink" else real_root_stat.st_mode
            st_dev = real_root_stat.st_dev
            st_ino = real_root_stat.st_ino + 999999
            st_size = real_root_stat.st_size
            st_mtime_ns = real_root_stat.st_mtime_ns
            st_ctime_ns = real_root_stat.st_ctime_ns

        def intercept_lstat(raw_path: str, *args, **kwargs):
            nonlocal injected
            if os.fspath(raw_path) == root_raw and phase == mutation_phase:
                injected = True
                return FakeRootStat()
            return original_lstat(raw_path, *args, **kwargs)

        def track_open(path, approved_root):
            nonlocal phase
            phase = "opening"
            stream = original_open(path, approved_root)
            phase = "opened"
            return stream

        def track_resolve(path):
            nonlocal phase
            resolved = original_resolve(path)
            if phase == "opened":
                phase = "resolved_after_open"
            return resolved

        def track_hash(stream):
            nonlocal phase, hash_calls
            hash_calls += 1
            digest = original_hash_stream(stream)
            phase = "hashed"
            return digest

        if root_case == "windows_root_lstat_symlink":
            monkeypatch.setattr(validator, "_media_platform_name", lambda: "nt")
        monkeypatch.setattr(os, "lstat", intercept_lstat)
        monkeypatch.setattr(validator, "_open_media_file", track_open)
        monkeypatch.setattr(validator, "_resolve_media_path", track_resolve)
        monkeypatch.setattr(validator, "_sha256_stream", track_hash)

        result = verify_media_sha256(str(media), approved, claim, claim, repo_root=tmp_path)
        assert injected
        assert result == {"status": expected_status, "sha256": None, "error": expected_status}
        assert hash_calls == (1 if root_case == "root_identity_changed_during_read" else 0)

    @pytest.mark.parametrize("race_mode", [
        "w3_rename_before_first_byte",
        "w4_rename_mid_chunk",
        "w3_w4_double_rename_out_and_back",
    ])
    def test_directory_rename_w3_w4_before_first_byte_mid_chunk_and_double_rename(
        self, tmp_path: Path, monkeypatch, race_mode: str
    ):
        """Measure real reads during a directory move or verify Windows prevents the move."""
        import scripts.validate_week6_gate as validator

        approved = tmp_path / "datasets" / "negative_videos"
        sub = approved / "sub_w3w4"
        sub.mkdir(parents=True)
        media = sub / "large_clip.mp4"
        # > 2 MiB so _sha256_stream reads at least 3 chunks (1 MiB, 1 MiB, 17 bytes)
        payload = (b"FIREWATCH_CHUNK_" * 65536) + (b"SECOND_MEGABYTE_" * 65536) + b"TAIL_17_BYTES_END"
        media.write_bytes(payload)
        claim = hashlib.sha256(payload).hexdigest()
        moved_sub = tmp_path / "moved_outside_w3w4"

        trigger_move_out = threading.Event()
        move_out_done = threading.Event()
        trigger_move_back = threading.Event()
        move_back_done = threading.Event()
        os_lock_errors: list[PermissionError] = []
        unexpected_errors: list[BaseException] = []
        metrics = {
            "total_bytes_read": 0,
            "bytes_read_while_outside": 0,
            "chunks_read": 0,
            "moved_out_ok": False,
            "moved_back_ok": False,
        }

        def worker():
            try:
                assert trigger_move_out.wait(timeout=5.0)
                try:
                    os.replace(sub, moved_sub)
                    metrics["moved_out_ok"] = True
                except PermissionError as exc:
                    os_lock_errors.append(exc)
                finally:
                    move_out_done.set()

                if race_mode == "w3_w4_double_rename_out_and_back":
                    assert trigger_move_back.wait(timeout=5.0)
                    if metrics["moved_out_ok"]:
                        try:
                            os.replace(moved_sub, sub)
                            metrics["moved_back_ok"] = True
                        except PermissionError as exc:
                            os_lock_errors.append(exc)
                    move_back_done.set()
            except BaseException as exc:
                unexpected_errors.append(exc)
                move_out_done.set()
                move_back_done.set()

        def instrumented_sha256_stream(stream) -> str:
            digest = hashlib.sha256()
            if race_mode in ("w3_rename_before_first_byte", "w3_w4_double_rename_out_and_back"):
                trigger_move_out.set()
                assert move_out_done.wait(timeout=5.0)
            while True:
                chunk = stream.read(1024 * 1024)
                if not chunk:
                    break
                metrics["chunks_read"] += 1
                metrics["total_bytes_read"] += len(chunk)
                if metrics["moved_out_ok"] and not metrics["moved_back_ok"]:
                    metrics["bytes_read_while_outside"] += len(chunk)
                digest.update(chunk)
                if race_mode == "w4_rename_mid_chunk" and metrics["chunks_read"] == 1:
                    trigger_move_out.set()
                    assert move_out_done.wait(timeout=5.0)
            if race_mode == "w3_w4_double_rename_out_and_back":
                trigger_move_back.set()
                assert move_back_done.wait(timeout=5.0)
            return digest.hexdigest()

        monkeypatch.setattr(validator, "_sha256_stream", instrumented_sha256_stream)
        thread = threading.Thread(target=worker, daemon=True)
        thread.start()
        result = verify_media_sha256(str(media), approved, claim, claim, repo_root=tmp_path)
        thread.join(timeout=5.0)
        assert not thread.is_alive()
        assert unexpected_errors == []

        if os_lock_errors:
            assert os.name == "nt" and os_lock_errors[0].winerror in (5, 32), os_lock_errors
            assert not metrics["moved_out_ok"] and not metrics["moved_back_ok"]
            assert metrics["bytes_read_while_outside"] == 0
            assert metrics["chunks_read"] >= 3
            assert metrics["total_bytes_read"] == len(payload)
            assert result == {"status": "HASH_MATCH", "sha256": claim, "error": None}
            assert not moved_sub.exists()
            os.replace(sub, moved_sub)
            assert not sub.exists()
            assert (moved_sub / media.name).read_bytes() == payload
            if race_mode == "w3_w4_double_rename_out_and_back":
                os.replace(moved_sub, sub)
                assert not moved_sub.exists()
                assert media.read_bytes() == payload
            return

        assert metrics["moved_out_ok"] is True
        assert metrics["chunks_read"] >= 3
        assert metrics["total_bytes_read"] == len(payload)
        assert metrics["bytes_read_while_outside"] > 0

        if race_mode in ("w3_rename_before_first_byte", "w4_rename_mid_chunk"):
            # Proves W3/W4 bytes were read after rename, then T6 post-read rejected the result.
            assert result["status"] == "MISSING_FILE"
            assert result["sha256"] is None
        else:
            # Proves documented Direction 1 boundary: without OS write/rename isolation,
            # a same-inode double-rename (out after T4, back before T6) is not detected by T6.
            assert metrics["moved_back_ok"] is True
            assert result["status"] == "HASH_MATCH"
            assert result["sha256"] == claim

    @pytest.mark.parametrize("err_no,expected_status,expected_error", [
        (errno.ELOOP, "INVALID_PATH", "INVALID_PATH"),
        (errno.ENOENT, "MISSING_FILE", "MISSING_FILE"),
        (errno.EACCES, "UNREADABLE_FILE", "UNREADABLE_FILE"),
        (errno.EPERM, "UNREADABLE_FILE", "UNREADABLE_FILE"),
        (errno.EISDIR, "INVALID_PATH", "NOT_REGULAR_FILE"),
        (errno.ENOTDIR, "INVALID_PATH", "INVALID_PATH"),
        (errno.ENOTSUP, "UNREADABLE_FILE", "UNREADABLE_FILE"),
    ])
    def test_verify_media_sha256_classifies_structured_open_errno_codes(
        self, tmp_path: Path, monkeypatch, err_no: int, expected_status: str, expected_error: str
    ):
        import scripts.validate_week6_gate as validator

        approved = tmp_path / "datasets" / "negative_videos"
        approved.mkdir(parents=True)
        media = approved / "errno_case.mp4"
        payload = b"errno payload"
        media.write_bytes(payload)
        claim = hashlib.sha256(payload).hexdigest()

        def raise_errno(_path: Path, _approved_root: Path | None = None):
            raise OSError(err_no, "injected structured errno")

        monkeypatch.setattr(validator, "_open_media_file", raise_errno)
        result = verify_media_sha256(str(media), approved, claim, claim, repo_root=tmp_path)
        assert result["status"] == expected_status
        assert result["error"] == expected_error
        assert result["sha256"] is None

    @pytest.mark.parametrize("media_status", [
        "MISSING_FILE",
        "INVALID_PATH",
        "UNREADABLE_FILE",
        "FILE_CHANGED_DURING_READ",
        "INVALID_ROOT",
    ])
    def test_auditor_never_increments_verified_count_or_misclassifies_media_errors(
        self, gate_env, monkeypatch, media_status: str
    ):
        import scripts.validate_week6_gate as validator

        rows = list(csv.DictReader(gate_env["neg_manifest"].open(encoding="utf-8", newline="")))
        rows[0].update({
            "content_decision": "VERIFIED_NEGATIVE",
            "reviewer_name": "researcher_01",
            "review_timestamp": "2026-12-01T10:00:00Z",
            "attest_full_video_viewed": "TRUE",
            "decode_status": "NORMAL_EOF",
            "technical_verdict": "PASS_NORMAL_EOF",
            "sha256_match": "TRUE",
        })
        self._write_negative_rows(gate_env["neg_manifest"], rows)
        monkeypatch.setattr(
            validator,
            "verify_media_sha256",
            lambda *_args, **_kwargs: {
                "status": media_status,
                "sha256": None,
                "error": media_status,
            },
        )
        report = self._negative_report(gate_env)
        assert report["status"] == "BLOCKED"
        assert report["verified_count"] == 0
        record = report["records"][0]
        assert record["sha_verification_status"] == media_status
        assert record["verified_media_sha256"] is None
        assert record["admissible_far"] is False
        assert any(media_status in err for err in report["errors"])
        assert not any("SHA256_MISMATCH" in err or "HASH_MISMATCH" in err for err in report["errors"])

    def test_media_disappearing_between_resolution_and_open_fails_closed(self, tmp_path: Path, monkeypatch):
        import scripts.validate_week6_gate as validator

        approved = tmp_path / "datasets" / "negative_videos"
        approved.mkdir(parents=True)
        media = approved / "vanishing.mp4"
        media.write_bytes(b"file disappears before open")
        claim = hashlib.sha256(media.read_bytes()).hexdigest()
        original_open = validator._open_media_file

        def remove_then_open(path: Path, approved_root: Path | None = None):
            path.unlink()
            return original_open(path, approved_root)

        monkeypatch.setattr(validator, "_open_media_file", remove_then_open)
        result = verify_media_sha256(str(media), approved, claim, claim, repo_root=tmp_path)
        assert result["status"] == "MISSING_FILE"
        assert result["sha256"] is None

    def test_media_changed_during_open_handle_hash_fails_closed(self, tmp_path: Path, monkeypatch):
        import scripts.validate_week6_gate as validator

        approved = tmp_path / "datasets" / "negative_videos"
        approved.mkdir(parents=True)
        media = approved / "changing.mp4"
        original_bytes = b"before bytes"
        media.write_bytes(original_bytes)
        claim = hashlib.sha256(original_bytes).hexdigest()
        original_hash_stream = validator._sha256_stream

        def mutate_during_read(stream):
            media.write_bytes(b"different bytes after open")
            return original_hash_stream(stream)

        monkeypatch.setattr(validator, "_sha256_stream", mutate_during_read)
        result = verify_media_sha256(str(media), approved, claim, claim, repo_root=tmp_path)
        assert result["status"] == "FILE_CHANGED_DURING_READ"
        assert result["sha256"] is None

    # --- Task 7.1 Follow-up Hardening: EOF & Technical Integrity Tests ---

    def test_eof_truncated_stream_with_pass_verdict_blocked(self, gate_env):
        """Contradictory state: TRUNCATED_STREAM with PASS_NORMAL_EOF verdict is rejected."""
        rows = list(csv.DictReader(open(gate_env["neg_manifest"], "r", encoding="utf-8")))
        rows[0]["decode_status"] = "TRUNCATED_STREAM"
        rows[0]["technical_verdict"] = "PASS_NORMAL_EOF"
        rows[0]["content_decision"] = "VERIFIED_NEGATIVE"
        rows[0]["reviewer_name"] = "researcher_01"
        rows[0]["review_timestamp"] = "2026-11-17T18:00:00Z"
        rows[0]["attest_full_video_viewed"] = "TRUE"
        rows[0]["sha256_match"] = "TRUE"

        with open(gate_env["neg_manifest"], "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        report = auditor.audit_negative_videos()
        assert report["records"][0]["admissible_far"] is False
        assert any("FAIL_STATUS_TRUNCATED_STREAM" in err or "INVALID_STATUS_VERDICT_COMBINATION" in err for err in report["errors"])

    def test_eof_normal_eof_with_fail_truncated_verdict_blocked(self, gate_env):
        """Contradictory state: NORMAL_EOF with FAIL_TRUNCATED_STREAM verdict is rejected."""
        rows = list(csv.DictReader(open(gate_env["neg_manifest"], "r", encoding="utf-8")))
        rows[0]["decode_status"] = "NORMAL_EOF"
        rows[0]["technical_verdict"] = "FAIL_TRUNCATED_STREAM"
        rows[0]["content_decision"] = "VERIFIED_NEGATIVE"
        rows[0]["reviewer_name"] = "researcher_01"
        rows[0]["review_timestamp"] = "2026-11-17T18:00:00Z"
        rows[0]["attest_full_video_viewed"] = "TRUE"
        rows[0]["sha256_match"] = "TRUE"

        with open(gate_env["neg_manifest"], "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        report = auditor.audit_negative_videos()
        assert report["records"][0]["admissible_far"] is False
        assert any("FAIL_VERDICT_FAIL_TRUNCATED_STREAM" in err or "INVALID_STATUS_VERDICT_COMBINATION" in err for err in report["errors"])

    def test_eof_unknown_eof_blocked(self, gate_env):
        """Video with UNKNOWN_EOF status is rejected from FAR admissibility."""
        rows = list(csv.DictReader(open(gate_env["neg_manifest"], "r", encoding="utf-8")))
        rows[0]["decode_status"] = "UNKNOWN_EOF"
        rows[0]["technical_verdict"] = "FAIL_UNKNOWN_EOF"
        rows[0]["content_decision"] = "VERIFIED_NEGATIVE"
        rows[0]["reviewer_name"] = "researcher_01"
        rows[0]["review_timestamp"] = "2026-11-17T18:00:00Z"
        rows[0]["attest_full_video_viewed"] = "TRUE"
        rows[0]["sha256_match"] = "TRUE"

        with open(gate_env["neg_manifest"], "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        report = auditor.audit_negative_videos()
        assert report["records"][0]["admissible_far"] is False
        assert any("FAIL_STATUS_UNKNOWN_EOF" in err for err in report["errors"])

    def test_eof_decode_error_blocked(self, gate_env):
        """Video with DECODE_ERROR status is rejected from FAR admissibility."""
        rows = list(csv.DictReader(open(gate_env["neg_manifest"], "r", encoding="utf-8")))
        rows[0]["decode_status"] = "DECODE_ERROR"
        rows[0]["technical_verdict"] = "FAIL_DECODE_ERROR"
        rows[0]["content_decision"] = "VERIFIED_NEGATIVE"
        rows[0]["reviewer_name"] = "researcher_01"
        rows[0]["review_timestamp"] = "2026-11-17T18:00:00Z"
        rows[0]["attest_full_video_viewed"] = "TRUE"
        rows[0]["sha256_match"] = "TRUE"

        with open(gate_env["neg_manifest"], "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        report = auditor.audit_negative_videos()
        assert report["records"][0]["admissible_far"] is False
        assert any("FAIL_STATUS_DECODE_ERROR" in err for err in report["errors"])

    def test_eof_normal_eof_pass_verdict_passes_decode_but_not_legacy_admissibility(self, gate_env):
        """NORMAL_EOF is required decode evidence but cannot admit unsigned exposure."""
        rows = list(csv.DictReader(open(gate_env["neg_manifest"], "r", encoding="utf-8")))
        rows[0]["decode_status"] = "NORMAL_EOF"
        rows[0]["technical_verdict"] = "PASS_NORMAL_EOF"
        rows[0]["content_decision"] = "VERIFIED_NEGATIVE"
        rows[0]["reviewer_name"] = "researcher_01"
        rows[0]["review_timestamp"] = "2026-11-17T18:00:00Z"
        rows[0]["attest_full_video_viewed"] = "TRUE"
        rows[0]["sha256_match"] = "TRUE"

        with open(gate_env["neg_manifest"], "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

        auditor = ValidationGateAuditor(
            gate_env["gt_worksheet"], gate_env["events_jsonl"],
            gate_env["neg_manifest"], gate_env["split_manifest"],
            gate_env["far_recon"], gate_env["output_dir"]
        )
        report = auditor.audit_negative_videos()
        assert report["records"][0]["admissible_far"] is False
        assert not any(
            f"INVALID_DECODE_STATUS: Video {rows[0]['video_id']}" in err
            for err in report["errors"]
        )
        assert any("APPROVED_NEGATIVE_COHORT_PROTOCOL_NOT_BOUND" in err for err in report["errors"])
