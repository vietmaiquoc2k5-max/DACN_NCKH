"""Private, append-only M0 reviews, isolated from Ground Truth and the Gate."""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
import sqlite3

from ground_truth_studio.config import confined
from ground_truth_studio.m0_catalog import evidence_paths, load_catalog
from ground_truth_studio.m0_pts_approval import effective_cases
from scripts.week6.validate_failure_catalog import APPROVED_TAXONOMY, ARCHIVED_CAUSE_GROUPS

ROLES = {"annotator_01", "annotator_02"}
DECISIONS = {"FP": "FALSE_POSITIVE", "FN": "FALSE_NEGATIVE", "TP": "TRUE_POSITIVE", "AMBIGUOUS": "UNCERTAIN"}
CAUSES = sorted(APPROVED_TAXONOMY | ARCHIVED_CAUSE_GROUPS.keys() | {"UNKNOWN"})
EVIDENCE_FIELDS = (
    "video_id", "split_at_archive", "source_video_path", "source_video_sha256",
    "frame_index", "pts_seconds", "evidence_frame_path", "evidence_frame_sha256",
    "checkpoint_name", "checkpoint_sha256", "prediction", "peak_confidence",
)
PREDICTION_FIELDS = {"prediction", "peak_confidence", "prediction_provenance"}


def _review_view(record: dict, role: str) -> dict:
    if role == "annotator_02":
        return {key: value for key, value in record.items() if key not in PREDICTION_FIELDS}
    return record


class M0RevisionConflict(ValueError):
    """The author's saved revision advanced after the editor opened."""


class M0ReviewLocked(ValueError):
    """The author's submitted review is immutable."""


class M0Reviews:
    def __init__(self, repository, token: str):
        self.repository = repository
        self.token = token
        self.path = confined(repository.settings.private, "m0_error_reviews.sqlite3")

    def own(self) -> dict[str, dict]:
        actor = self.repository.actor(self.token, ROLES)
        if not self.path.is_file():
            return {}
        with closing(sqlite3.connect(self.path.as_uri() + "?mode=ro", uri=True)) as db:
            rows = db.execute(
                """SELECT r.case_id,r.payload,r.payload_sha256 FROM revisions r
                   WHERE r.reviewer=? AND r.revision=(SELECT max(h.revision) FROM revisions h
                       WHERE h.case_id=r.case_id AND h.reviewer=r.reviewer) ORDER BY r.case_id""",
                (actor["id"],),
            )
            result = {}
            for case_id, raw, digest in rows:
                if hashlib.sha256(raw.encode()).hexdigest() != digest:
                    raise ValueError(f"Stored M0 review checksum mismatch: {case_id}")
                result[case_id] = _review_view({**json.loads(raw), "payload_sha256": digest}, actor["role"])
            return result

    def save(self, case_id: str, revision: int, decision: str, cause: str,
             notes: str, evidence_ref: str, independent_context: bool, *, submit: bool = False) -> dict:
        actor = self.repository.actor(self.token, ROLES)
        repo = self.repository.settings.repo
        case = effective_cases(self.repository, load_catalog(repo)).get(case_id)
        if case is None:
            raise ValueError("Unknown M0 case")
        if decision not in ("", *DECISIONS) or cause not in CAUSES:
            raise ValueError("Unsupported review decision or cause")
        if submit:
            if case["pts_hold"]:
                raise ValueError("PTS HOLD requires independent frame reconciliation before submission")
            if decision == "FN":
                raise ValueError("False negative requires aligned GT and separate missed-event evidence")
            if not decision or not evidence_ref.strip() or independent_context is not True:
                raise ValueError("Decision, evidence reference and independent context confirmation are required")
            if cause == "OTHER_DOCUMENTED" and not notes.strip():
                raise ValueError("Document the cause in reviewer notes")
        evidence_paths(repo, case)
        record = {
            **{key: case[key] for key in EVIDENCE_FIELDS},
            "case_id": case_id, "reviewer_id": actor["id"], "reviewer_role": actor["role"],
            "revision": revision + 1, "reviewed_at_utc": datetime.now(timezone.utc).isoformat(),
            "semantic_decision": decision, "error_classification": DECISIONS.get(decision),
            "confounder": cause, "notes": notes, "evidence_ref": evidence_ref.strip(),
            "attest_independent_context": independent_context, "pts_hold": case["pts_hold"],
            "prediction_provenance": "ORIGINAL_ARCHIVED_SUMMARY",
            "bbox_status": "ORIGINAL_BBOX_NOT_AVAILABLE",
            "status": "SUBMITTED" if submit else "DRAFT",
        }
        if "pts_approval_sha256" in case:
            record.update(pts_approval_sha256=case["pts_approval_sha256"],
                          approved_native_pts_s=case["approved_native_pts_s"])
        raw = json.dumps(record, sort_keys=True, ensure_ascii=False)
        digest = hashlib.sha256(raw.encode()).hexdigest()
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""
                CREATE TABLE IF NOT EXISTS revisions (
                    reviewer TEXT NOT NULL, case_id TEXT NOT NULL, revision INTEGER NOT NULL,
                    status TEXT NOT NULL, payload TEXT NOT NULL, payload_sha256 TEXT NOT NULL,
                    PRIMARY KEY (reviewer, case_id, revision)
                )
            """)
            head = db.execute(
                "SELECT revision,status FROM revisions WHERE reviewer=? AND case_id=? ORDER BY revision DESC LIMIT 1",
                (actor["id"], case_id),
            ).fetchone()
            if head and head[1] == "SUBMITTED":
                raise M0ReviewLocked("Submitted review is locked")
            if revision != (head[0] if head else 0):
                raise M0RevisionConflict("Review changed. Reload the saved revision before editing.")
            db.execute("INSERT INTO revisions VALUES (?,?,?,?,?,?)",
                       (actor["id"], case_id, record["revision"], record["status"], raw, digest))
        return _review_view({**record, "payload_sha256": digest}, actor["role"])

    def export(self) -> str:
        return json.dumps({
            "kind": "PRIVATE_PROVISIONAL_M0_REVIEWS",
            "scientific_acceptance": False,
            "reviews": list(self.own().values()),
        }, ensure_ascii=False, indent=2)
