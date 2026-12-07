"""Fail-closed tests for provenance-bound, unverified failure candidates."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
import pytest

from scripts.build_week6_failure_catalog import build_catalog


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _fixture(tmp_path: Path) -> tuple[Path, Path, Path]:
    run_dir = tmp_path / "runs" / "fixture_run"
    run_dir.mkdir(parents=True)
    events_path = run_dir / "temporal_confirmed_events.json"
    events_path.write_text(json.dumps({"pipeline_b2_events": [
        {"video_id": f"VID_{i}", "label": "FIRE", "start_sec": i + .1,
         "end_sec": i + .2, "confidence": .6}
        for i in range(50)
    ]}), encoding="utf-8")

    checkpoint_path = tmp_path / "checkpoints" / "model.pt"
    checkpoint_path.parent.mkdir()
    checkpoint_path.write_bytes(b"synthetic checkpoint fixture")
    checkpoint_sha = _sha(checkpoint_path)

    media_dir = tmp_path / "media"
    evidence_dir = tmp_path / "evidence"
    media_dir.mkdir()
    evidence_dir.mkdir()
    manifest_videos = []
    queue_rows = []
    jpg_ok, jpg = cv2.imencode(".jpg", np.zeros((8, 8, 3), dtype=np.uint8))
    assert jpg_ok
    for i in range(50):
        video_path = media_dir / f"video_{i}.mp4"
        video_path.write_bytes(f"synthetic video bytes {i}".encode())
        image_path = evidence_dir / f"image_{i}.jpg"
        image_path.write_bytes(jpg.tobytes())
        video_rel = video_path.relative_to(tmp_path).as_posix()
        image_rel = image_path.relative_to(tmp_path).as_posix()
        video_sha = _sha(video_path)
        manifest_videos.append({
            "video_id": f"VID_{i}", "relative_path": video_rel,
            "sha256": video_sha, "duration_seconds": 100.0,
        })
        queue_rows.append({
            "case_id": f"ERR_{i:03}",
            "archive_match": f"runs/fixture_run/temporal_confirmed_events.json#pipeline_b2_events[{i}]",
            "checkpoint_sha256": checkpoint_sha,
            "source": video_rel,
            "source_sha256": video_sha,
            "video_id": f"VID_{i}",
            "prediction": "FIRE (peak_conf: 0.6)",
            "archive_start_seconds": str(i + .1),
            "archive_end_seconds": str(i + .2),
            "decoded_pts_seconds": str(i + .15),
            "packet_display_rank_zero_based": str(i),
            "existing_image_path": image_rel,
            "confidence": "0.6",
            "proposed_error_category": "POTENTIAL_FP_REQUIRES_HUMAN_LABEL",
        })

    dataset_manifest_path = tmp_path / "data" / "negative_videos_manifest.json"
    dataset_manifest_path.parent.mkdir()
    dataset_manifest_path.write_text(json.dumps({"version": "2.3", "videos": manifest_videos}), encoding="utf-8")
    run_manifest = {
        "run_id": "fixture_run",
        "checkpoint_sha256": checkpoint_sha,
        "model_checkpoint": checkpoint_path.relative_to(tmp_path).as_posix(),
        "manifest_sha256": _sha(dataset_manifest_path),
    }
    (run_dir / "run_manifest.json").write_text(json.dumps(run_manifest), encoding="utf-8")

    queue_path = tmp_path / "queue.csv"
    fields = list(queue_rows[0])
    with queue_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(queue_rows)
    return queue_path, dataset_manifest_path, tmp_path


def _read_queue(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        return list(reader.fieldnames or []), list(reader)


def _write_queue(path: Path, fields: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def test_catalog_keeps_50_candidates_pending_and_provenance_bound(tmp_path: Path):
    queue, manifest, root = _fixture(tmp_path)
    output = tmp_path / "catalog.csv"
    rows = build_catalog(queue, manifest, output, root)
    assert len(rows) == 50
    assert len({row["case_id"] for row in rows}) == 50
    assert len({row["event_id"] for row in rows}) == 50
    assert rows[0]["source_run_id"] == "fixture_run"
    assert rows[0]["dataset_manifest_sha256"] == _sha(manifest)
    assert rows[0]["image_sha256"]
    assert all(row["verification_status"] == "UNVERIFIED" for row in rows)
    assert all(row["reviewer_status"] == "PENDING_REVIEW" for row in rows)


@pytest.mark.parametrize("mutation,expected", [
    ("duplicate_case", "DUPLICATE_CASE_ID"),
    ("duplicate_event", "DUPLICATE_EVENT_REFERENCE"),
    ("source_sha", "SOURCE_VIDEO_SHA_MISMATCH"),
    ("missing_image", "EVIDENCE_IMAGE_MISSING"),
    ("unreadable_image", "EVIDENCE_IMAGE_UNREADABLE"),
    ("schema", "REQUIRED_INPUT_FIELD_MISSING"),
    ("pts_out_of_range", "DECODED_PTS_OUT_OF_RANGE"),
    ("checkpoint_sha", "CHECKPOINT_LINEAGE_MISMATCH"),
    ("checkpoint_file", "CHECKPOINT_FILE_SHA_MISMATCH"),
])
def test_catalog_rejects_invalid_rows_without_writing(tmp_path: Path, mutation: str, expected: str):
    queue, manifest, root = _fixture(tmp_path)
    fields, rows = _read_queue(queue)
    if mutation == "duplicate_case":
        rows[1]["case_id"] = rows[0]["case_id"]
    elif mutation == "duplicate_event":
        rows[1]["archive_match"] = rows[0]["archive_match"]
    elif mutation == "source_sha":
        rows[0]["source_sha256"] = "0" * 64
    elif mutation == "missing_image":
        rows[0]["existing_image_path"] = "evidence/missing.jpg"
    elif mutation == "unreadable_image":
        (root / rows[0]["existing_image_path"]).write_bytes(b"not an image")
    elif mutation == "schema":
        fields.remove("confidence")
        for row in rows:
            row.pop("confidence")
    elif mutation == "pts_out_of_range":
        rows[0]["decoded_pts_seconds"] = "100.0"
    elif mutation == "checkpoint_sha":
        rows[0]["checkpoint_sha256"] = "c" * 64
    elif mutation == "checkpoint_file":
        run_manifest_path = root / "runs/fixture_run/run_manifest.json"
        data = json.loads(run_manifest_path.read_text(encoding="utf-8"))
        data["checkpoint_sha256"] = "0" * 64
        run_manifest_path.write_text(json.dumps(data), encoding="utf-8")
        for row in rows:
            row["checkpoint_sha256"] = "0" * 64
    _write_queue(queue, fields, rows)

    output = tmp_path / "catalog.csv"
    with pytest.raises(ValueError, match=expected):
        build_catalog(queue, manifest, output, root)
    assert not output.exists()


def test_catalog_rejects_missing_dataset_manifest_provenance(tmp_path: Path):
    queue, manifest, root = _fixture(tmp_path)
    manifest.unlink()
    output = tmp_path / "catalog.csv"
    with pytest.raises(ValueError, match="DATASET_MANIFEST_NOT_FOUND"):
        build_catalog(queue, manifest, output, root)
    assert not output.exists()


def test_catalog_rejects_manifest_digest_mismatch(tmp_path: Path):
    queue, manifest, root = _fixture(tmp_path)
    manifest.write_text(manifest.read_text(encoding="utf-8") + " ", encoding="utf-8")
    output = tmp_path / "catalog.csv"
    with pytest.raises(ValueError, match="DATASET_MANIFEST_SHA_MISMATCH"):
        build_catalog(queue, manifest, output, root)
    assert not output.exists()


def test_catalog_rejects_missing_required_checkpoint_provenance(tmp_path: Path):
    queue, manifest, root = _fixture(tmp_path)
    run_manifest_path = root / "runs/fixture_run/run_manifest.json"
    data = json.loads(run_manifest_path.read_text(encoding="utf-8"))
    data.pop("model_checkpoint")
    run_manifest_path.write_text(json.dumps(data), encoding="utf-8")
    output = tmp_path / "catalog.csv"
    with pytest.raises(ValueError, match="CHECKPOINT_PROVENANCE_MISSING"):
        build_catalog(queue, manifest, output, root)
    assert not output.exists()
