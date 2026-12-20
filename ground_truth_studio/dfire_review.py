"""Private, append-only review for the D-Fire geometry remediation queue."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import uuid4

import cv2
import numpy as np

from ground_truth_studio.bbox_service import validate_boxes
from ground_truth_studio.config import confined
from ground_truth_studio.dfire_geometry import GEOMETRY, clip_proposals
from ground_truth_studio.dfire_rounding import (
    EQUIVALENT, analyze_rounding, bbox_statistics, compare_draft, serialize_review_boxes,
)
from ground_truth_studio.models import utc_now
from ground_truth_studio.review_repository import ConflictError
from scripts.week6.controlled_remediation_v9 import label_counts
from scripts.week6.prepare_remediation_v9_1 import box_plan

EVIDENCE = Path("reports/audits/week6/direct_remediation_v9_1_20261218T125000Z")
ROLES = {"annotator_01", "annotator_02", "adjudicator"}
ROUNDING = "ROUNDING_PROPOSAL_REVIEW_REQUIRED"
BUCKETS = {
    ROUNDING: "Đề xuất làm tròn",
    GEOMETRY: "Kiểm định hình học",
    "LOCKED_TEST_REQUIRES_POLICY": "Test · chờ chính sách",
}
DECISIONS = {"DRAFT", "CONFIRM", "REJECT", "UNCERTAIN"}
QUEUE_STATUSES = {"PENDING": "Chưa kiểm định", "DRAFT": "Đã lưu bản nháp",
                  "DECIDED": "Đã quyết định", "ALL": "Tất cả"}
TECHNICAL = "TECHNICAL_ROUNDING_ONLY"
VISUAL = "HUMAN_VISUAL_REVIEW_REQUIRED"
CONFLICT = "DRAFT_CONFLICT"
BLOCKED = "BLOCKED"
SCHEMA = ("CREATE TABLE IF NOT EXISTS decisions(case_id TEXT, reviewer TEXT, revision INTEGER, "
          "decision TEXT, payload TEXT, created_at TEXT, PRIMARY KEY (case_id,reviewer,revision))")


def draft_equivalence(draft, evidence):
    return compare_draft(
        draft.get("boxes"), evidence["boxes"], legacy=evidence.get("legacy_boxes"),
        dimensions=(evidence["width"], evidence["height"]), shifts=evidence["edge_shifts_px"],
        source_matches=draft.get("source_matches", True),
    )


def rounding_queue(evidence, history):
    """Apply the current reviewer's latest revision to the source-only analysis."""
    cases = {}
    for case, result in evidence.items():
        visits = history.get(case, ())
        latest = visits[-1] if visits else {}
        state = latest.get("decision", "PENDING")
        classification = result["classification"]
        equivalence = None
        if not latest.get("source_matches", True):
            classification, equivalence = BLOCKED, "SOURCE_MISMATCH"
        elif classification == TECHNICAL and state == "DRAFT":
            equivalence = draft_equivalence(latest, result)
            if equivalence not in EQUIVALENT:
                classification = CONFLICT
        cases[case] = {**result, "classification": classification, "state": state,
                       "revision": latest.get("revision", 0), "equivalence": equivalence}
    return cases


def review_queue(cases, history):
    """Group the current reviewer's cases by their latest source-bound revision."""
    queue = {bucket: {status: [] for status in QUEUE_STATUSES} for bucket in BUCKETS}
    for case, row in sorted(cases.items()):
        revisions = history.get(case)
        status = "PENDING" if not revisions else "DRAFT" if revisions[-1]["decision"] == "DRAFT" else "DECIDED"
        group = queue[row["bucket"]]
        group[status].append(case)
        group["ALL"].append(case)
    return queue


def pending_queue_csv(queue):
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(("nhom", "duong_dan", "chi_doc"))
    for bucket, group in queue.items():
        for case in group["PENDING"]:
            writer.writerow((BUCKETS[bucket], f"datasets/dfire/{case}", "Có" if case.startswith("test/") else "Không"))
    return output.getvalue().encode("utf-8-sig")


def read_pinned_csv(path, expected):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("Manifest D-Fire không khớp SHA-256.")
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8"), newline="")))


def load_cases(repo):
    evidence = repo / EVIDENCE
    pins = json.loads((evidence / "RUN_MANIFEST.json").read_text(encoding="utf-8"))["artifact_sha256"]
    images = {r["path"]: r for r in read_pinned_csv(
        evidence / "STRICT_CANDIDATE_MANIFEST.csv", pins["STRICT_CANDIDATE_MANIFEST.csv"],
    )}
    cases = {}
    for hold in read_pinned_csv(evidence / "GEOMETRY_PROPOSALS.csv", pins["GEOMETRY_PROPOSALS.csv"]):
        path = hold["path"]
        if path not in images:
            continue
        row = images[path]
        if hold["split"] != row["split"] or hold["state"] not in BUCKETS:
            raise ValueError("Phân vùng hoặc nhóm kiểm định không nhất quán.")
        if (row["split"] == "test") != (hold["state"] == "LOCKED_TEST_REQUIRES_POLICY") or path in cases:
            raise ValueError("Phát hiện hồ sơ Test hoặc ảnh trùng khóa.")
        cases[path] = {**row, "bucket": hold["state"], "max_overrun_px": float(hold["max_overrun_px"])}
    return cases


def parse_boxes(raw, *, coordinate=float):
    result = []
    for line in raw.decode("ascii").splitlines():
        if line.strip():
            c, x, y, w, h = line.split()
            result.append(dict(class_id=int(c), x=coordinate(x), y=coordinate(y), w=coordinate(w), h=coordinate(h)))
    return result


class DFireReview:
    def __init__(self, repository):
        self.repository = repository
        self.cases = load_cases(repository.settings.repo)
        self.root = repository.settings.repo / "datasets/dfire"
        self.storage = repository.settings.private / "dfire_bbox_review.sqlite3"
        if self.storage.resolve() != self.storage or (self.storage.exists() and self.storage.stat().st_nlink != 1):
            raise PermissionError("Kho đề xuất D-Fire không được liên kết với tệp khác.")

    def inspect(self, token, case, *, include_statistics=False, include_clipping=False):
        self.repository.actor(token, ROLES)
        row, pixels, raw_label = self._read_source(case)
        h, w = pixels.shape[:2]
        proposal = None
        if row["bucket"] == ROUNDING:
            _, _, proposal = box_plan(raw_label, w, h, row["split"])
            if include_statistics:
                row = {**row, "source_statistics": bbox_statistics(parse_boxes(raw_label, coordinate=str), w, h)}
        if include_clipping and row["bucket"] == GEOMETRY and row["split"] != "test":
            exact = parse_boxes(raw_label, coordinate=str)
            measurements, clipping = clip_proposals(exact, w, h)
            row = {**row, "source_statistics": bbox_statistics(exact, w, h),
                   "clipping_measurements": measurements, "clipping_boxes": clipping}
        return row, pixels, parse_boxes(raw_label), parse_boxes(proposal) if proposal else None

    def _read_source(self, case):
        row = self.cases[case]
        image = confined(self.root, row["path"])
        split, _, *relative = Path(row["path"]).parts
        label_name = Path(split, "labels", *relative).with_suffix(".txt").as_posix()
        label = confined(self.root, label_name)
        raw_image, raw_label = image.read_bytes(), label.read_bytes()
        if (hashlib.sha256(raw_image).hexdigest() != row["raw_sha256"]
                or hashlib.sha256(raw_label).hexdigest() != row["annotation_sha256"]):
            raise ValueError("Ảnh hoặc nhãn đã đổi so với manifest.")
        pixels = cv2.imdecode(np.frombuffer(raw_image, dtype=np.uint8),
                              cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
        if pixels is None:
            raise ValueError("Ảnh không giải mã được.")
        return row, pixels, raw_label

    def _rounding_evidence(self, case):
        row = self.cases[case]
        if row["bucket"] != ROUNDING or row["split"] not in ("train", "val"):
            raise PermissionError("Chỉ áp dụng cho nhóm làm tròn Train/Validation.")
        try:
            _, pixels, raw = self._read_source(case)
            h, w = pixels.shape[:2]
            reason, candidate, shifts = analyze_rounding(raw, w, h)
            _, _, legacy = box_plan(raw, w, h, row["split"]) if candidate else (None, None, None)
        except (OSError, ValueError, cv2.error):
            return {"classification": BLOCKED, "reason": "SOURCE_OR_PROVENANCE_UNVERIFIED"}
        classification = TECHNICAL if candidate else VISUAL
        if reason in {"INVALID_COORDINATE", "INVALID_CLASS_OR_ROW", "INVALID_BOX_COUNT"}:
            classification = BLOCKED
        result = {"classification": classification, "reason": reason,
                  "width": w, "height": h, "edge_shifts_px": shifts}
        if candidate:
            result.update(boxes=parse_boxes(candidate), label=candidate.decode("ascii"),
                          legacy_boxes=parse_boxes(legacy) if legacy else None,
                          proposal_sha256=hashlib.sha256(candidate).hexdigest())
        return result

    def rounding_evidence(self, token):
        self.repository.actor(token, ROLES)
        return {case: self._rounding_evidence(case) for case, row in sorted(self.cases.items())
                if row["bucket"] == ROUNDING}

    def approve_rounding_batch(self, token, requests, confirmation_count, attested):
        """Atomically append geometry-only approvals for the explicitly previewed revisions."""
        actor = self.repository.actor(token, ROLES)
        if (attested is not True or not requests or type(confirmation_count) is not int
                or confirmation_count != len(requests)):
            raise ValueError("Xác nhận số lượng ảnh và phạm vi duyệt kỹ thuật trước khi lưu.")
        if any(case not in self.cases or self.cases[case]["bucket"] != ROUNDING
               or self.cases[case]["split"] not in ("train", "val") for case in requests):
            raise PermissionError("Chỉ áp dụng cho nhóm làm tròn Train/Validation.")
        entries = []
        batch_id = str(uuid4())
        stamp = utc_now()
        with closing(sqlite3.connect(self.storage, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(SCHEMA)
            for case, (revision, expected_hash) in sorted(requests.items()):
                row = self.cases[case]
                result = self._rounding_evidence(case)
                if result["classification"] != TECHNICAL or result["proposal_sha256"] != expected_hash:
                    raise ValueError(f"Đề xuất kỹ thuật không còn hợp lệ: {case}")
                head = db.execute(
                    "SELECT revision,decision,payload FROM decisions WHERE case_id=? AND reviewer=? "
                    "ORDER BY revision DESC LIMIT 1", (case, actor["id"]),
                ).fetchone()
                if type(revision) is not int or revision != (head[0] if head else 0):
                    raise ConflictError(f"Revision đã thay đổi: {case}")
                equivalence = None
                if head:
                    draft = json.loads(head[2])
                    draft["source_matches"] = (draft.get("source_image_sha256") == row["raw_sha256"]
                                               and draft.get("source_label_sha256") == row["annotation_sha256"])
                    equivalence = draft_equivalence(draft, result)
                    if head[1] != "DRAFT" or equivalence not in EQUIVALENT:
                        raise ConflictError(f"Ảnh đã quyết định hoặc bản nháp khác đề xuất: {case}")
                payload = {"boxes": result["boxes"], "note": "Reviewer xác nhận sửa tọa độ kỹ thuật.",
                           "attested": True, "source_image_sha256": row["raw_sha256"],
                           "source_label_sha256": row["annotation_sha256"],
                           "rounding_batch": {"id": batch_id, "size": confirmation_count,
                                              "scope": "TECHNICAL_COORDINATES_ONLY",
                                              "reason": result["reason"],
                                              "reviewed_revision": revision,
                                              "draft_equivalence": equivalence,
                                              "proposal_sha256": result["proposal_sha256"],
                                              "proposal_label": result["label"]}}
                entries.append((case, actor["id"], revision + 1, "CONFIRM",
                                json.dumps(payload, ensure_ascii=False, allow_nan=False), stamp))
            db.executemany("INSERT INTO decisions VALUES (?,?,?,?,?,?)", entries)
        return batch_id

    def history(self, token, *, include_rounding_mismatches=False):
        reviewer = self.repository.actor(token, ROLES)["id"]
        if not self.storage.exists():
            return {}
        groups = {}
        with closing(sqlite3.connect(self.storage.as_uri() + "?mode=ro", uri=True)) as db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='decisions'").fetchone():
                return {}
            for case, revision, decision, payload, created_at in db.execute(
                "SELECT case_id,revision,decision,payload,created_at FROM decisions "
                "WHERE reviewer=? ORDER BY revision", (reviewer,),
            ):
                item = json.loads(payload)
                row = self.cases.get(case)
                if not row:
                    continue
                matches = (item.get("source_image_sha256") == row["raw_sha256"]
                           and item.get("source_label_sha256") == row["annotation_sha256"])
                if matches or (include_rounding_mismatches and row["bucket"] == ROUNDING):
                    groups.setdefault(case, []).append(
                        {**item, "revision": revision, "decision": decision, "created_at": created_at,
                         "source_matches": matches},
                    )
        return groups

    def save(self, token, case, revision, decision, boxes, note, attested):
        actor = self.repository.actor(token, ROLES)
        row = self.cases[case]
        if row["split"] == "test":
            raise PermissionError("Test chỉ được xem; mục này chưa có phê duyệt chỉnh sửa.")
        if decision not in DECISIONS or type(revision) is not int or revision < 0:
            raise ValueError("Quyết định hoặc revision không hợp lệ.")
        note = note.strip()
        if len(note) > 1000 or (decision != "DRAFT" and not (attested and note)):
            raise ValueError("Ghi lý do và xác nhận đã kiểm tra ảnh trước khi lưu quyết định.")
        if not isinstance(boxes, list) or len(boxes) > 500:
            raise ValueError("Danh sách box không hợp lệ.")
        fields = {"class_id", "x", "y", "w", "h"}
        if any(not isinstance(box, dict) or set(box) != fields or type(box["class_id"]) is not int
               or box["class_id"] not in {0, 1}
               or any(type(box[key]) not in {int, float} or not math.isfinite(box[key])
                      for key in fields - {"class_id"}) for box in boxes):
            raise ValueError("Class hoặc tọa độ box không hợp lệ.")
        self.inspect(token, case)
        if decision == "CONFIRM":
            if not boxes:
                raise ValueError("Không thể xác nhận ảnh Fire/Smoke với danh sách box rỗng.")
            if row["bucket"] in (ROUNDING, GEOMETRY):
                serialize_review_boxes(boxes)
            else:
                label_counts(validate_boxes(boxes).encode("ascii"))
        payload = {"boxes": boxes, "note": note, "attested": bool(attested),
                   "source_image_sha256": row["raw_sha256"], "source_label_sha256": row["annotation_sha256"]}
        with closing(sqlite3.connect(self.storage, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(SCHEMA)
            current = db.execute("SELECT max(revision) FROM decisions WHERE case_id=? AND reviewer=?",
                                 (case, actor["id"])).fetchone()[0] or 0
            if current != revision:
                raise ConflictError("Phiên đã được cập nhật. Tải lại trước khi lưu.")
            db.execute("INSERT INTO decisions VALUES (?,?,?,?,?,?)",
                       (case, actor["id"], current + 1, decision,
                        json.dumps(payload, ensure_ascii=False, allow_nan=False), utc_now()))
