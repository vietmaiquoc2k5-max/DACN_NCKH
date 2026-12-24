"""Read the pinned M0 archive without promoting its preliminary observations."""
from __future__ import annotations

import csv
from functools import lru_cache
import hashlib
import io
import math
from pathlib import Path

from ground_truth_studio.config import ROOT, confined
from ground_truth_studio.integrity_service import sha256

MANIFEST = "runs/week6_m0_error_catalog_20261206_ebf22804/human_review_manifest.csv"
MANIFEST_SHA256 = "f90ff33a6213c18e0bd84b1a457ad19ff38bc3e38331c17eac3ff4d49c66682d"
HOLD_LEDGER = "reports/audits/week6/week6_closure_v5_20261211T082124Z/raw/catalog_pts_holds.csv"
SPLIT_LEDGER = "reports/audits/week6/final_blocker_closure_v3_20261216T155930Z/ERROR_REVIEW_QUEUE.csv"
HOLD_LEDGER_LF_SHA256 = "96c67c37bcac389a1545f1876ef737659b00c5e2723542b04cddbd38d062650b"
SPLIT_LEDGER_LF_SHA256 = "19e3ecca7d7779681ea37858713a0938447c2c6333840dafe850ec477d819913"
CHECKPOINT_SHA256 = "f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6"


def verified_file(repo: Path, relative: str, expected: str) -> Path:
    path = confined(repo, relative)
    before = path.stat()
    actual = sha256(path)
    after = path.stat()
    if actual != expected or (before.st_ino, before.st_size, before.st_mtime_ns) != (
        after.st_ino, after.st_size, after.st_mtime_ns
    ):
        raise ValueError(f"Evidence checksum mismatch or source changed: {relative}")
    return path


def _verified_ledger_bytes(repo: Path, relative: str, expected: str) -> bytes:
    try:
        raw = confined(repo, relative).read_bytes()
    except FileNotFoundError:
        # The application checkout owns these pinned ledgers when the data root is separate.
        raw = confined(ROOT, relative).read_bytes()
    raw = raw.replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"Ledger checksum mismatch: {relative}")
    return raw


def _ledger_rows(raw: bytes) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))


def protected_test_sources(repo: Path) -> tuple[set[str], set[str]]:
    rows = _ledger_rows(_verified_ledger_bytes(repo, SPLIT_LEDGER, SPLIT_LEDGER_LF_SHA256))
    if len(rows) != 60 or len({row["case_id"] for row in rows}) != 60:
        raise ValueError("Incomplete archived split ledger")
    test = [row for row in rows if row["split"] == "test"]
    if len(test) != 19:
        raise ValueError("Unexpected archived test count")
    return {row["video_id"] for row in test}, {row["source_sha256"] for row in test}


def load_catalog(repo: Path) -> dict[str, dict]:
    """Recheck every metadata pin, then reuse parsing for identical bytes."""
    raw = confined(repo, MANIFEST).read_bytes()
    if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA256:
        raise ValueError("M0 archive manifest checksum mismatch")
    split_raw = _verified_ledger_bytes(repo, SPLIT_LEDGER, SPLIT_LEDGER_LF_SHA256)
    hold_raw = _verified_ledger_bytes(repo, HOLD_LEDGER, HOLD_LEDGER_LF_SHA256)
    parsed = _parse_catalog(raw, split_raw, hold_raw, CHECKPOINT_SHA256)
    return {key: dict(row) for key, row in parsed.items()}


@lru_cache(maxsize=1)
def _parse_catalog(raw: bytes, split_raw: bytes, hold_raw: bytes, checkpoint_sha: str) -> dict[str, dict]:
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline="")))
    ledger = {row["case_id"]: row for row in _ledger_rows(split_raw)}
    holds = {row["case_id"]: row for row in _ledger_rows(hold_raw)}
    if len(rows) != 60 or len(ledger) != 60 or len(holds) != 38 or not holds.keys() <= ledger.keys():
        raise ValueError("M0 archive or HOLD ledger is incomplete")
    cases = {}
    for row in rows:
        case_id = row["case_id"]
        archived = ledger.get(case_id)
        pts = float(row["pts_seconds"])
        if (case_id in cases or archived is None or not math.isfinite(pts) or pts < 0
                or int(row["frame_index"]) < 0 or row["checkpoint_sha256"] != checkpoint_sha
                or archived["source_sha256"] != row["source_video_sha256"]
                or archived["video_id"] != row["video_id"]
                or archived["split"] != row["split_at_archive"]
                or archived["frame_index"] != row["frame_index"]
                or archived["pts_seconds"] != row["pts_seconds"]
                or (archived["pts_status"] != "NO_HOLD_IN_V5_LEDGER") != (case_id in holds)):
            raise ValueError(f"Inconsistent M0 archive metadata: {case_id}")
        cases[case_id] = {**row, "pts_hold": case_id in holds}
    return cases


def evidence_paths(repo: Path, case: dict) -> tuple[Path, Path]:
    return (
        verified_file(repo, case["source_video_path"], case["source_video_sha256"]),
        verified_file(repo, case["evidence_frame_path"], case["evidence_frame_sha256"]),
    )
