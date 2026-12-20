import hashlib
import json
import sqlite3
import subprocess
import sys

import pytest

from scripts.week6 import build_human_review_package as builder
from scripts.week6.collect_local_closure_evidence import NEGATIVE, PAIRS, sha, snapshot_drafts


@pytest.fixture
def inventory(tmp_path):
    ids = NEGATIVE | PAIRS.keys() | {pair[0] for pair in PAIRS.values()}
    rows = []
    for video_id in sorted(ids):
        media = tmp_path / (video_id + ".fixture")
        media.write_bytes(video_id.encode("ascii"))
        rows.append({"video_id": video_id, "relative_path": media.name, "sha256": sha(media)})
    return rows


@pytest.mark.parametrize("problem", ["missing_video", "missing_sha", "empty_sha", "invalid_sha", "duplicate_id", "duplicate_sha"])
def test_inventory_rejects_invalid_or_ambiguous_sources(inventory, problem):
    if problem == "missing_video":
        inventory.pop()
    elif problem == "missing_sha":
        del inventory[0]["sha256"]
    elif problem == "empty_sha":
        inventory[0]["sha256"] = ""
    elif problem == "invalid_sha":
        inventory[0]["sha256"] = "G" * 64
    elif problem == "duplicate_id":
        inventory.append(dict(inventory[0]))
    else:
        inventory[0]["sha256"] = inventory[1]["sha256"]
    with pytest.raises(ValueError, match="cohort|media SHA"):
        builder.index_media(inventory)


def test_source_hash_checks_file_bytes(tmp_path, inventory):
    media = builder.index_media(inventory)
    assert len(builder.verify_media_sources(tmp_path, media)) == len(inventory)
    (tmp_path / inventory[0]["relative_path"]).write_bytes(b"changed")
    with pytest.raises(ValueError, match="changed SHA"):
        builder.verify_media_sources(tmp_path, media)


def test_cli_rejects_incomplete_inventory_before_creating_staging(tmp_path, monkeypatch):
    previous = tmp_path / "previous"
    inventory = previous / "cohort_verified" / "media_inventory.csv"
    inventory.parent.mkdir(parents=True)
    inventory.write_text("video_id,relative_path,sha256\n", encoding="utf-8")
    (previous / "artifact_sha256.txt").write_text(
        f"{sha(inventory)}  cohort_verified/media_inventory.csv\n", encoding="utf-8",
    )
    runs = tmp_path / "runs"
    runs.mkdir()
    destination = runs / "review"
    monkeypatch.setattr(builder, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["build_human_review_package.py", str(previous), str(destination)])
    monkeypatch.setattr(subprocess, "run", lambda args, **_: subprocess.CompletedProcess(args, 0))
    monkeypatch.setattr(subprocess, "check_output", lambda args, **_: (
        "week6/technical-closure-20261208" if args[1] == "branch" else "0" * 40
    ))
    with pytest.raises(ValueError, match="exact cohort"):
        builder.main()
    assert not list(runs.iterdir())


@pytest.mark.parametrize("head, expected", [("new", "READ_ONLY_SNAPSHOT"), ("missing", "BLOCKED_INVALID_REVIEW_HEAD"),
                                           ("wrong_slot", "BLOCKED_INVALID_REVIEW_HEAD")])
def test_snapshot_reads_authoritative_head_without_creating_sidecars(tmp_path, head, expected):
    path = tmp_path / "fixture.sqlite3"
    db = sqlite3.connect(path)
    with db:
        db.executescript("""
            CREATE TABLE review_heads (video_id, slot, review_id);
            CREATE TABLE review_sessions (id, video_id, slot, user_id, revision, status, submitted_at, payload, source);
            CREATE TABLE audit_log (id, ref, action, actor, data, created_at);
        """)
        for session_id, slot, revision in [("old", "annotator_01", 0), ("new", "annotator_01", 2),
                                           ("wrong_slot", "annotator_02", 0)]:
            payload = json.dumps({"events": [], "evidence_ref": session_id}, sort_keys=True)
            db.execute("INSERT INTO review_sessions VALUES (?, 'VN_NEG_03', ?, 'fixture-owner', ?, 'DRAFT', NULL, ?, '{}')",
                       (session_id, slot, revision, payload))
            if revision:
                digest = hashlib.sha256(payload.encode()).hexdigest()
                db.execute("INSERT INTO audit_log VALUES (1, ?, 'SAVE_DRAFT', 'fixture-owner', ?, 'fixture-time')",
                           (session_id, json.dumps({"revision": revision, "payload_sha256": digest})))
        db.execute("INSERT INTO review_heads VALUES ('VN_NEG_03', 'annotator_01', ?)", (head,))
    db.close()
    before = sha(path)
    result = snapshot_drafts(path, include_intervals=True)
    assert result["status"] == expected
    if head == "new":
        assert result["total_changes"] == 0
        row, = result["records"]
        assert row["revision"] == 2 and row["matches_save_audit"]
        assert row["evidence_ref"] == "new"
    assert sha(path) == before
    assert list(tmp_path.iterdir()) == [path]


def test_missing_draft_in_both_snapshots_fails(inventory):
    media = builder.index_media(inventory)
    snapshot = {"status": "READ_ONLY_SNAPSHOT", "total_changes": 0, "records": []}
    with pytest.raises(ValueError, match="Missing authoritative"):
        builder.validate_drafts(snapshot, snapshot, media)


def test_positive_events_keep_pos08_identities_separate():
    rows = [{"event_id": event} for _, events, _ in PAIRS.values() for event in events.split(" / ")]
    events = builder.index_positive_events(rows)
    assert {"VAL_POS_08_FIRE", "VAL_POS_08_SMOKE"} <= events.keys()
    del events["VAL_POS_08_SMOKE"]
    with pytest.raises(ValueError, match="each event exactly once"):
        builder.index_positive_events([*events.values(), events["VAL_POS_08_FIRE"]])


def test_gate_snapshot_requires_corresponding_hash_and_blocked_state(tmp_path, monkeypatch):
    path = tmp_path / "gate.json"
    path.write_text('{"validation_gate_status":"BLOCKED","phase_3_eligible":false}', encoding="utf-8")
    with pytest.raises(ValueError, match="Unrecognized Gate snapshot"):
        builder.read_gate_snapshot(path)
    monkeypatch.setattr(builder, "GATE_SNAPSHOT_SHA256", sha(path))
    assert builder.read_gate_snapshot(path)["phase_3_eligible"] is False
    path.write_text('{"validation_gate_status":"BLOCKED","phase_3_eligible":true}', encoding="utf-8")
    monkeypatch.setattr(builder, "GATE_SNAPSHOT_SHA256", sha(path))
    with pytest.raises(ValueError, match="Check the Gate snapshot"):
        builder.read_gate_snapshot(path)


def write_fixture_package(staging):
    report = staging / "README.md"
    report.write_bytes(b"fixture bytes")
    manifest = staging / "manifest.json"
    files = {report.name: sha(report)}
    manifest.write_text(json.dumps({"files": files}), encoding="utf-8")
    files[manifest.name] = sha(manifest)
    (staging / "SHA256SUMS").write_text(
        "".join(f"{digest}  {name}\n" for name, digest in sorted(files.items())), encoding="utf-8",
    )


@pytest.mark.parametrize("scenario", ["valid", "interrupted", "tampered", "preexisting", "publication_race"])
def test_staging_publishes_only_verified_package(tmp_path, scenario):
    out = tmp_path / "package"
    if scenario == "valid":
        with builder.staged_package(out) as staging:
            assert not out.exists()
            write_fixture_package(staging)
        builder.verify_package(out)
    elif scenario == "preexisting":
        out.mkdir()
        with pytest.raises(FileExistsError), builder.staged_package(out):
            pytest.fail("Build started with an existing destination")
        assert not list(out.iterdir())
    else:
        expected = {"interrupted": RuntimeError, "tampered": ValueError, "publication_race": OSError}[scenario]
        with pytest.raises(expected), builder.staged_package(out) as staging:
            write_fixture_package(staging)
            if scenario == "interrupted":
                raise RuntimeError("Injected interruption")
            if scenario == "tampered":
                (staging / "README.md").write_bytes(b"tampered")
            if scenario == "publication_race":
                out.mkdir()
                (out / "owner-file").write_bytes(b"preserve")
        if scenario == "publication_race":
            assert list(out.iterdir()) == [out / "owner-file"]
            assert (out / "owner-file").read_bytes() == b"preserve"
        else:
            assert not out.exists()
    assert not list(tmp_path.glob(".review-staging-*"))
