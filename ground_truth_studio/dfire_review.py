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

import cv2
import numpy as np

from ground_truth_studio.bbox_service import validate_boxes
from ground_truth_studio.config import confined
from ground_truth_studio.models import utc_now
from ground_truth_studio.review_repository import ConflictError
from scripts.week6.controlled_remediation_v9 import label_counts
from scripts.week6.prepare_remediation_v9_1 import box_plan

EVIDENCE = Path("reports/audits/week6/direct_remediation_v9_1_20261218T125000Z")
ROLES = {"annotator_01", "annotator_02", "adjudicator"}
BUCKETS = {
    "ROUNDING_PROPOSAL_REVIEW_REQUIRED": "Đề xuất làm tròn",
    "MANUAL_GEOMETRY": "Kiểm định hình học",
    "LOCKED_TEST_REQUIRES_POLICY": "Test · chờ chính sách",
}
DECISIONS = {"DRAFT", "CONFIRM", "REJECT", "UNCERTAIN"}
QUEUE_STATUSES = {"PENDING": "Chưa kiểm định", "DRAFT": "Đã lưu bản nháp",
                  "DECIDED": "Đã quyết định", "ALL": "Tất cả"}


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


def parse_boxes(raw):
    result = []
    for line in raw.decode("ascii").splitlines():
        if line.strip():
            c, x, y, w, h = line.split()
            result.append(dict(class_id=int(c), x=float(x), y=float(y), w=float(w), h=float(h)))
    return result


class DFireReview:
    def __init__(self, repository):
        self.repository = repository
        self.cases = load_cases(repository.settings.repo)
        self.root = repository.settings.repo / "datasets/dfire"
        self.storage = repository.settings.private / "dfire_bbox_review.sqlite3"
        if self.storage.resolve() != self.storage or (self.storage.exists() and self.storage.stat().st_nlink != 1):
            raise PermissionError("Kho đề xuất D-Fire không được liên kết với tệp khác.")

    def inspect(self, token, case):
        self.repository.actor(token, ROLES)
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
        h, w = pixels.shape[:2]
        proposal = None
        if row["bucket"] == "ROUNDING_PROPOSAL_REVIEW_REQUIRED":
            _, _, proposal = box_plan(raw_label, w, h, split)
        return row, pixels, parse_boxes(raw_label), parse_boxes(proposal) if proposal else None

    def history(self, token):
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
                if row and item["source_image_sha256"] == row["raw_sha256"] and item["source_label_sha256"] == row["annotation_sha256"]:
                    groups.setdefault(case, []).append(
                        {**item, "revision": revision, "decision": decision, "created_at": created_at},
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
            label_counts(validate_boxes(boxes).encode("ascii"))
        payload = {"boxes": boxes, "note": note, "attested": bool(attested),
                   "source_image_sha256": row["raw_sha256"], "source_label_sha256": row["annotation_sha256"]}
        with closing(sqlite3.connect(self.storage, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS decisions(case_id TEXT, reviewer TEXT, revision INTEGER, "
                       "decision TEXT, payload TEXT, created_at TEXT, PRIMARY KEY (case_id,reviewer,revision))")
            current = db.execute("SELECT max(revision) FROM decisions WHERE case_id=? AND reviewer=?",
                                 (case, actor["id"])).fetchone()[0] or 0
            if current != revision:
                raise ConflictError("Phiên đã được cập nhật. Tải lại trước khi lưu.")
            db.execute("INSERT INTO decisions VALUES (?,?,?,?,?,?)",
                       (case, actor["id"], current + 1, decision,
                        json.dumps(payload, ensure_ascii=False, allow_nan=False), utc_now()))
