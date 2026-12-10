"""Tests for FireWatch local human data review store and Streamlit app."""

import csv
import hashlib
import json
from pathlib import Path
import py_compile
import sys
import threading

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.human_data_review import (
    ALLOWED_DECISIONS,
    HumanDataReviewStore,
    safe_resolve_path,
    sha256_file,
)


def _write_sample_env(tmp_path: Path):
    repo = tmp_path / "repo"
    (repo / "val").mkdir(parents=True)
    (repo / "train").mkdir(parents=True)

    val1 = repo / "val" / "v1_frame0.jpg"
    tr1 = repo / "train" / "t1_frame10.jpg"
    tr1_extra = repo / "train" / "t1_frame12.jpg"
    val2 = repo / "val" / "v2_frame0.jpg"
    tr2 = repo / "train" / "t2_frame5.jpg"

    val1.write_bytes(b"val-image-1")
    tr1.write_bytes(b"train-image-1")
    tr1_extra.write_bytes(b"train-image-1-extra")
    val2.write_bytes(b"val-image-2")
    tr2.write_bytes(b"train-image-2")

    csv_path = tmp_path / "review.csv"
    rows = [
        {
            "case_id": "FW-001",
            "provisional_group_id": "G1",
            "validation_source_hint": "v1",
            "train_source_hint": "t1",
            "validation_frame_id": "0",
            "closest_train_frame_id": "10",
            "validation_image": "val/v1_frame0.jpg",
            "validation_sha256": sha256_file(val1),
            "closest_train_image": "train/t1_frame10.jpg",
            "train_sha256": sha256_file(tr1),
            "matched_training_frames": "2",
            "phash_distance": "4",
            "dhash_distance": "3",
            "color_intersection": "0.85",
            "human_status": "PENDING",
        },
        {
            "case_id": "FW-002",
            "provisional_group_id": "G2",
            "validation_source_hint": "v2",
            "train_source_hint": "t2",
            "validation_frame_id": "30",
            "closest_train_frame_id": "5",
            "validation_image": "val/v2_frame0.jpg",
            "validation_sha256": sha256_file(val2),
            "closest_train_image": "train/t2_frame5.jpg",
            "train_sha256": sha256_file(tr2),
            "matched_training_frames": "1",
            "phash_distance": "5",
            "dhash_distance": "6",
            "color_intersection": "0.82",
            "human_status": "PENDING",
        },
    ]
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    state_dir = tmp_path / "state"
    return repo, csv_path, state_dir


def test_missing_image_invalid_path_and_sha_mismatch(tmp_path):
    repo, csv_path, state_dir = _write_sample_env(tmp_path)
    csv_sha = sha256_file(csv_path)

    # 1. Source CSV SHA mismatch raises ValueError
    with pytest.raises(ValueError, match="Source CSV SHA-256 mismatch"):
        HumanDataReviewStore(csv_path, state_dir, repo, expected_csv_sha256="0" * 64)

    store = HumanDataReviewStore(csv_path, state_dir, repo, expected_csv_sha256=csv_sha)

    # 2. Invalid path traversal rejected
    resolved, status = safe_resolve_path(repo, "../outside.jpg")
    assert resolved is None
    assert status == "INVALID_PATH"

    # 3. Missing image detected
    (repo / "val" / "v1_frame0.jpg").unlink()
    media_missing = store.inspect_case_media("FW-001")
    assert media_missing["validation"]["status"] == "MISSING_IMAGE"

    # 4. Image SHA mismatch detected
    (repo / "val" / "v1_frame0.jpg").write_bytes(b"corrupted-bytes")
    media_bad_sha = store.inspect_case_media("FW-001")
    assert media_bad_sha["validation"]["status"] == "SHA_MISMATCH"
    assert media_bad_sha["train"]["status"] == "OK"


def test_save_resume_duplicate_and_uncertain_stays_pending(tmp_path):
    repo, csv_path, state_dir = _write_sample_env(tmp_path)
    orig_bytes = csv_path.read_bytes()
    store = HumanDataReviewStore(csv_path, state_dir, repo)

    # Initial progress: 0 reviewed, 2 pending
    prog0 = store.get_progress("reviewer_a")
    assert prog0 == {"total_cases": 2, "reviewed_cases": 0, "uncertain_cases": 0, "pending_cases": 2}
    assert store.get_resume_index("reviewer_a") == 0

    # Save UNCERTAIN on FW-001 -> must remain pending!
    rec1 = store.save_decision(
        case_id="FW-001",
        reviewer="reviewer_a",
        decision="UNCERTAIN",
        evidence_ref="pending-video",
        reason="Need original clip",
    )
    assert rec1["status"] == "PENDING"
    prog1 = store.get_progress("reviewer_a")
    assert prog1 == {"total_cases": 2, "reviewed_cases": 0, "uncertain_cases": 1, "pending_cases": 2}
    assert store.get_resume_index("reviewer_a") == 0

    # Strict duplicate rejection when allow_update=False
    with pytest.raises(ValueError, match="Duplicate submission"):
        store.save_decision(
            case_id="FW-001",
            reviewer="reviewer_a",
            decision="DISTINCT",
            allow_update=False,
        )

    # Explicit update resolves FW-001 cleanly without duplicate entries
    rec1_v2 = store.save_decision(
        case_id="FW-001",
        reviewer="reviewer_a",
        decision="SAME_SOURCE",
        source_video_ids="val=v1; train=t1",
        confirmed_scene_group="SCENE-01",
        evidence_ref="frame-match",
        reason="Confirmed same source",
        allow_update=True,
    )
    assert rec1_v2["revision"] == 2
    assert rec1_v2["status"] == "REVIEWED"

    # Resume across fresh store instance points to FW-002 (index 1)
    restarted = HumanDataReviewStore(csv_path, state_dir, repo)
    assert restarted.get_resume_index("reviewer_a") == 1
    assert restarted.get_progress("reviewer_a") == {
        "total_cases": 2,
        "reviewed_cases": 1,
        "uncertain_cases": 0,
        "pending_cases": 1,
    }
    # Original CSV never modified
    assert csv_path.read_bytes() == orig_bytes


def test_reviewer_isolation_adjudication_and_exports(tmp_path):
    repo, csv_path, state_dir = _write_sample_env(tmp_path)
    store = HumanDataReviewStore(csv_path, state_dir, repo)

    store.save_decision(
        case_id="FW-001",
        reviewer="reviewer_a",
        decision="SAME_SOURCE",
        evidence_ref="evA",
        reason="Same camera",
    )
    # Reviewer B has no visibility of Reviewer A's decisions in its own store
    assert store.get_reviewer_decisions("reviewer_b") == {}
    # Adjudication comparison blocked until Reviewer B also submits
    with pytest.raises(PermissionError, match="Both independent reviewers must submit"):
        store.get_adjudication_comparison("FW-001", "reviewer_a", "reviewer_b")
    assert store.list_ready_adjudications("reviewer_a", "reviewer_b") == []

    # Same reviewer cannot adjudicate against themselves
    with pytest.raises(ValueError, match="Two distinct reviewers"):
        store.get_adjudication_comparison("FW-001", "reviewer_a", "reviewer_a")

    # Reviewer B submits a disagreeing decision
    store.save_decision(
        case_id="FW-001",
        reviewer="reviewer_b",
        decision="DISTINCT",
        evidence_ref="evB",
        reason="Different angle",
    )
    comp = store.get_adjudication_comparison("FW-001", "reviewer_a", "reviewer_b")
    assert comp["comparison_status"] == "DISAGREED"

    # Adjudication requires reason + evidence_ref when resolved
    with pytest.raises(ValueError, match="requires non-empty reason and evidence_ref"):
        store.save_adjudication(
            case_id="FW-001",
            adjudicator="adj_01",
            reviewer_a="reviewer_a",
            reviewer_b="reviewer_b",
            final_decision="SAME_SCENE",
            evidence_ref="",
            reason="",
        )

    adj = store.save_adjudication(
        case_id="FW-001",
        adjudicator="adj_01",
        reviewer_a="reviewer_a",
        reviewer_b="reviewer_b",
        final_decision="SAME_SCENE",
        source_video_ids="val=v1; train=t1",
        confirmed_scene_group="SCENE-01",
        evidence_ref="clip-check-01",
        reason="Same site, different camera",
    )
    assert adj["adjudication_status"] == "RESOLVED"

    # Exports produce valid CSV and JSON files
    exp_dir = tmp_path / "exports"
    rev_exp = store.export_reviewer_results("reviewer_a", exp_dir)
    adj_exp = store.export_adjudications(exp_dir)
    assert rev_exp["csv"].is_file() and rev_exp["json"].is_file()
    assert adj_exp["csv"].is_file() and adj_exp["json"].is_file()
    adj_payload = json.loads(adj_exp["json"].read_text(encoding="utf-8"))
    assert adj_payload["adjudications"][0]["final_decision"] == "SAME_SCENE"


def test_concurrent_saves_thread_safety(tmp_path):
    repo, csv_path, state_dir = _write_sample_env(tmp_path)
    store = HumanDataReviewStore(csv_path, state_dir, repo)
    errors = []

    def _worker(reviewer: str, cid: str):
        try:
            for i in range(15):
                dec = ALLOWED_DECISIONS[i % len(ALLOWED_DECISIONS)]
                store.save_decision(
                    case_id=cid,
                    reviewer=reviewer,
                    decision=dec,
                    evidence_ref=f"ref-{i}",
                    reason=f"iter-{i}",
                    allow_update=True,
                )
        except Exception as exc:
            errors.append(exc)

    threads = [
        threading.Thread(target=_worker, args=("reviewer_a", "FW-001")),
        threading.Thread(target=_worker, args=("reviewer_a", "FW-002")),
        threading.Thread(target=_worker, args=("reviewer_b", "FW-001")),
        threading.Thread(target=_worker, args=("reviewer_b", "FW-002")),
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert not errors
    assert len(store.get_reviewer_decisions("reviewer_a")) == 2
    assert len(store.get_reviewer_decisions("reviewer_b")) == 2


def test_data_rights_no_autofill_and_app_compiles(tmp_path):
    repo, csv_path, state_dir = _write_sample_env(tmp_path)
    store = HumanDataReviewStore(csv_path, state_dir, repo)

    entries = store.load_data_rights()
    assert [e["dataset"] for e in entries] == ["D-Fire", "VN", "FireSmokeLabeler"]
    for e in entries:
        assert e["review_status"] == "PENDING"
        assert e["license"] == ""
        assert e["evidence_ref"] == ""

    with pytest.raises(ValueError, match="Cannot mark data rights APPROVED without license and evidence_ref"):
        store.save_data_rights_entry({"dataset": "D-Fire", "review_status": "APPROVED"})

    saved = store.save_data_rights_entry({
        "dataset": "D-Fire",
        "source_url": "https://github.com/gaia-solutions-on-demand/DFireDataset",
        "owner_or_provider": "Gaia Solutions",
        "license": "CC0 1.0",
        "research_permission": "YES",
        "training_permission": "YES",
        "redistribution_permission": "CHECK_THIRD_PARTY",
        "evidence_ref": "REPRODUCIBLE_TRAINING_PROTOCOL.md",
        "review_status": "APPROVED",
    })
    assert saved["review_status"] == "APPROVED"

    dr_exp = store.export_data_rights(tmp_path / "exports")
    assert dr_exp["csv"].is_file() and dr_exp["json"].is_file()

    # Streamlit UI file compiles cleanly
    py_compile.compile(str(ROOT / "tools" / "human_data_review_app.py"), doraise=True)

