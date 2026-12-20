"""Import and recheck M0 PTS approvals without changing archived annotations."""
import csv
import hashlib
import io
import json
import os
import sqlite3
from contextlib import closing
from decimal import Decimal
from pathlib import Path

from ground_truth_studio.config import confined
from src.scientific_gate_scope import pinned_json
from src.trust_verifier import TrustVerifier

KIND = "firewatch-m0-pts-approval-v1"


def policy():
    path = os.environ.get("GT_M0_PTS_POLICY")
    if not path:
        return None
    return pinned_json(path, os.environ.get("GT_M0_PTS_POLICY_SHA256"), "M0_PTS_POLICY_PIN_MISMATCH")


def verified_rows(config, cases):
    raw = Path(config["ledger_path"]).read_bytes()
    pin = hashlib.sha256(raw).hexdigest()
    if pin != config["ledger_sha256"]:
        raise ValueError("M0 PTS ledger hash mismatch")
    entries = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    rows = {row["case_id"]: row for row in entries}
    if len(rows) != len(entries) or set(rows) != {k for k, item in cases.items() if item["pts_hold"]}:
        raise ValueError("M0 PTS ledger does not cover exactly the held catalog cases")
    for case_id, row in rows.items():
        case = cases[case_id]
        original = Decimal(row["archived_pts_s"])
        native = Decimal(row["proposed_native_pts_s"])
        if (row["source_sha256"] != case["source_video_sha256"] or row["video_id"] != case["video_id"]
                or row["split"] != case["split_at_archive"] or row["archived_frame"] != case["frame_index"]
                or row["evidence_frame_sha256"] != case["evidence_frame_sha256"]
                or original != Decimal(case["pts_seconds"])
                or not native.is_finite() or native < 0):
            raise ValueError(f"M0 PTS evidence mismatch: {case_id}")
    return rows


def approved_ids(config, receipt, rows):
    trust = pinned_json(config["trust_root_path"], config["trust_root_sha256"], "M0_TRUST_ROOT_PIN_MISMATCH")
    result = TrustVerifier(trust, production_mode=True).verify_signed_receipt(receipt, allowed_roles=("pts_approver",))
    if not result.valid:
        raise PermissionError(result.code)
    payload = receipt["payload"]
    ids = payload.get("approved_case_ids")
    if (payload.get("kind") != KIND or payload.get("ledger_sha256") != config["ledger_sha256"]
            or not isinstance(ids, list) or not ids or not all(isinstance(i, str) for i in ids)
            or len(set(ids)) != len(ids) or not set(ids) <= rows.keys()):
        raise PermissionError("M0 PTS approval scope or case set mismatch")
    return ids


def import_receipt(repository, token, cases, receipt, config):
    actor = repository.actor(token, {"admin"})
    rows = verified_rows(config, cases)
    ids = approved_ids(config, receipt, rows)
    raw = json.dumps(receipt, sort_keys=True)
    digest = hashlib.sha256(raw.encode()).hexdigest()
    path = confined(repository.settings.private, "m0_pts_approvals.sqlite3")
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS approval_audit (
            ledger_sha TEXT, case_id TEXT, receipt_sha TEXT, receipt TEXT,
            imported_by TEXT, imported_utc TEXT DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (ledger_sha, case_id))""")
        try:
            db.executemany("INSERT INTO approval_audit (ledger_sha,case_id,receipt_sha,receipt,imported_by) VALUES (?,?,?,?,?)",
                           [(config["ledger_sha256"], item, digest, raw, actor["id"]) for item in ids])
        except sqlite3.IntegrityError as error:
            raise ValueError("Receipt replay or already imported case; no approvals changed") from error
    return ids


def effective_cases(repository, cases):
    config = policy()
    path = confined(repository.settings.private, "m0_pts_approvals.sqlite3")
    if not config or not path.is_file():
        return cases
    rows = verified_rows(config, cases)
    effective = dict(cases)
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        approvals = db.execute("SELECT case_id,receipt_sha,receipt FROM approval_audit WHERE ledger_sha=?",
                               (config["ledger_sha256"],)).fetchall()
    for case, digest, raw in approvals:
        try:
            if hashlib.sha256(raw.encode()).hexdigest() != digest:
                continue
            if case not in approved_ids(config, json.loads(raw), rows):
                continue
        except (PermissionError, ValueError, OSError):
            continue
        effective[case] = {**cases[case], "pts_hold": False, "pts_approval_sha256": digest,
                           "approved_native_pts_s": rows[case]["proposed_native_pts_s"]}
    return effective

