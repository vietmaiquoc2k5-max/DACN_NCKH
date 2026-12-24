"""Event-scoped supplements and evidence review without replacing locked reviews."""
from __future__ import annotations

import hashlib
import json
import uuid
from fractions import Fraction
from pathlib import Path

from ground_truth_studio.config import confined
from ground_truth_studio.review_repository import ConflictError
from ground_truth_studio.v6_review_staging import NAMESPACE, digest
from src.scientific_gate_scope import SCOPE_SCHEMA, digest_file, pinned_json, timeline, verified, windows
from src.trust_verifier import TrustVerifier

TASKS = {
    "VAL_POS_07_FIRE": ("POS_07", "FIRE", "annotator_01"),
    "VAL_POS_08_FIRE": ("POS_08", "FIRE", "annotator_02"),
    "VAL_POS_08_SMOKE": ("POS_08", "SMOKE", None),
    "VAL_POS_17_SMOKE": ("POS_17", "SMOKE", "annotator_01"),
    "VAL_POS_18_SMOKE": ("POS_18", "SMOKE", "annotator_01"),
}
REVIEW_ROLES = {"annotator_01", "annotator_02"}
ASSIGNED = "POSITIVE_SUPPLEMENT_ASSIGNED"
SUBMITTED = "POSITIVE_SUPPLEMENT_SUBMITTED"
REVIEWED = "POSITIVE_SUPPLEMENT_REVIEWED"
REFERENCE = "POS08_FIRE_HISTORICAL_REFERENCE_RETAINED"


def required_text(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 1000:
        raise ValueError("Cần tham chiếu bằng chứng từ 1 đến 1.000 ký tự.")
    return value.strip()


class PositiveRemediation:
    """Append evidence workflow records to the existing private audit log only."""

    def __init__(self, repository, canonical_policy):
        self.repo = repository
        self.policy = canonical_policy

    def _clock(self, video_id):
        row = self.repo.video(video_id)
        if row["kind"] != "positive":
            raise ValueError("Nhiệm vụ chỉ áp dụng cho video dương tính.")
        configured = self.policy["timelines"][video_id]
        path = confined(self.repo.settings.repo, row["relative_path"])
        source = digest_file(path)
        clock = timeline(Path(configured["path"]), configured["sha256"], source)
        return source, configured["sha256"], clock

    @staticmethod
    def _head(db, video_id, slot):
        return db.execute(
            "SELECT r.* FROM review_heads h JOIN review_sessions r ON r.id=h.review_id "
            "WHERE h.video_id=? AND h.slot=?",
            (video_id, slot),
        ).fetchone()

    @staticmethod
    def _lock(db, row, source):
        if row is None or row["status"] != "SUBMITTED" or not row["submitted_at"]:
            raise ValueError("Cần bản review đã khóa.")
        review = json.loads(row["payload"])
        if json.loads(row["source"] or "{}").get("source_sha256") != source:
            raise ValueError("SHA-256 nguồn của review không khớp.")
        pin = hashlib.sha256(json.dumps(review, sort_keys=True).encode()).hexdigest()
        submit = next((
            record["id"] for record in db.execute(
                "SELECT id,data FROM audit_log WHERE actor=? AND ref=? AND action='SUBMIT_REVIEW' ORDER BY id",
                (row["user_id"], row["id"]),
            ) if json.loads(record["data"]) == {"revision": row["revision"], "payload_sha256": pin}
        ), None)
        if submit is None:
            raise ValueError("Thiếu audit SUBMIT khớp revision và payload.")
        marker = "INDEPENDENT_REVIEW_ROUND_" + ("A" if row["slot"] == "annotator_01" else "B")
        # The marker must have been recorded for this actor and review before the matching submit.
        round_row = db.execute(
            "SELECT id FROM audit_log WHERE actor=? AND ref=? AND action=? AND id<? ORDER BY id LIMIT 1",
            (row["user_id"], row["id"], marker, submit),
        ).fetchone()
        independent = bool(round_row and review.get("attest_independent") is True
                           and review.get("attest_full_view") is True)
        return {"review_id": row["id"], "revision": row["revision"], "payload_sha256": pin,
                "submit_audit_id": submit, "independent": independent}, review

    @staticmethod
    def _event(review, label, source, clock):
        selected = [row for row in review.get("events", []) if row.get("label") == label]
        if len(selected) != 1:
            raise ValueError("Cần đúng một sự kiện cùng nhãn trong review đã khóa.")
        row = selected[0]
        ticks = sorted(clock[0])
        a, b = row.get("frame_start"), row.get("frame_end")
        if (row.get("source_sha256") != source or row.get("timestamp_provenance") != "SOURCE_PTS"
                or type(a) is not int or type(b) is not int or not 0 <= a < b < len(ticks)
                or not row.get("event_id")):
            raise ValueError("Event không khớp source hoặc frame native PTS.")
        for n, name in ((a, "start_sec"), (b, "end_sec")):
            if abs(Fraction(str(row.get(name))) - (ticks[n] - ticks[0]) * clock[2]) > Fraction(1, 1000000):
                raise ValueError("Thời điểm trong event không khớp native PTS.")
        return {"event_id": row["event_id"], "label": label, "intervals_pts": [[ticks[a], ticks[b]]]}

    @staticmethod
    def _distinct(db, *actors):
        ids = {db.execute("SELECT person_id FROM users WHERE id=?", (actor,)).fetchone()[0] for actor in actors}
        return len(ids) == len(actors)

    def _historical(self, db, source, clock):
        request = db.execute(
            "SELECT id,actor,ref,data FROM audit_log WHERE action='POS08_AMENDMENT_REQUESTED' ORDER BY id DESC LIMIT 1"
        ).fetchone()
        if request is None:
            return None
        data = json.loads(request["data"])
        if data["source_sha256"] != source:
            raise ValueError("Nguồn của yêu cầu chỉnh lý không khớp canonical.")
        locks = {}
        for label in ("FIRE", "SMOKE"):
            expected = data["locks"][label]
            row = db.execute(
                "SELECT * FROM review_sessions WHERE id=? AND video_id='POS_08' AND user_id=? AND slot='annotator_02'",
                (expected["review_id"], request["actor"]),
            ).fetchone()
            lock, review = self._lock(db, row, source)
            if any(lock[key] != expected[key] for key in ("review_id", "revision", "payload_sha256")):
                raise ValueError("Pin bản khóa trong yêu cầu đã thay đổi.")
            locks[label] = lock | self._event(review, label, source, clock)
        if request["ref"] != locks["SMOKE"]["review_id"]:
            raise ValueError("Tham chiếu SMOKE của yêu cầu không khớp.")
        return {"request_id": request["id"], "locks": locks}

    def inspect(self, token, event_id):
        actor = self.repo.actor(token, {"adjudicator"})
        video_id, label, assigned_slot = TASKS[event_id]
        source, pin, clock = self._clock(video_id)
        with self.repo.connection() as db:
            pair = {slot: self._head(db, video_id, slot) for slot in sorted(REVIEW_ROLES)}
            distinct = all(row is not None for row in pair.values()) and self._distinct(
                db, actor["id"], *(row["user_id"] for row in pair.values())
            )
            sides = {}
            for slot, row in pair.items():
                side = {"actor": row["user_id"] if row is not None else None}
                try:
                    lock, review = self._lock(db, row, source)
                    side.update(lock)
                    side.update(self._event(review, label, source, clock))
                except ValueError as exc:
                    side["blocker"] = str(exc)
                sides[slot] = side
            history = self._historical(db, source, clock) if event_id == "VAL_POS_08_FIRE" else None
            records = self._records(db, event_id=event_id)
        return {"video_id": video_id, "label": label, "assigned_slot": assigned_slot, "source_sha256": source,
                "timeline_sha256": pin, "distinct_people_registered": bool(distinct),
                "reviewers": sides, "amendment": history, "workflow_records": records,
                "scientific_status": "REQUIRES_OFFICIAL_SCOPE_AND_RECEIPTS"}

    @staticmethod
    def _records(db, *, event_id=None, assignee=None):
        results = []
        for row in db.execute(
            "SELECT id,actor,action,ref,data FROM audit_log WHERE action IN (?,?,?,?) ORDER BY id",
            (ASSIGNED, SUBMITTED, REVIEWED, REFERENCE),
        ):
            data = json.loads(row["data"])
            if (event_id is None or data.get("event_id") == event_id) and (
                assignee is None or data.get("assignee") == assignee
            ):
                results.append({"audit_id": row["id"], "actor": row["actor"], "action": row["action"],
                                "task_id": row["ref"], **data})
        return results

    def assign(self, token, event_id, evidence_ref):
        actor = self.repo.actor(token, {"adjudicator"})
        ref = required_text(evidence_ref)
        video_id, label, slot = TASKS[event_id]
        if slot is None:
            raise ValueError("Cặp SMOKE hiện hành được giữ nguyên.")
        source, pin, clock = self._clock(video_id)
        with self.repo.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            if event_id == "VAL_POS_08_FIRE" and self._historical(db, source, clock) is None:
                raise ValueError("Chưa có yêu cầu chỉnh lý POS_08 đã đối chiếu.")
            row = self._head(db, video_id, slot)
            lock, review = self._lock(db, row, source)
            if not self._distinct(db, actor["id"], row["user_id"]):
                raise PermissionError("Người phân xử phải khác reviewer.")
            if lock["independent"]:
                try:
                    self._event(review, label, source, clock)
                except ValueError:
                    pass
                else:
                    raise ConflictError("Bản khóa độc lập đã có event này.")
            records = self._records(db, event_id=event_id)
            retry = {item["task_id"] for item in records if item["action"] == REVIEWED
                     and item["disposition"] == "NEEDS_MORE_EVIDENCE"}
            if any(item["action"] == ASSIGNED and item["base_lock"] == lock
                   and item["task_id"] not in retry for item in records):
                raise ConflictError("Đã có nhiệm vụ cho bản khóa này.")
            task_id = str(uuid.uuid4())
            self.repo.log(db, actor["id"], ASSIGNED, task_id, dict(
                event_id=event_id, video_id=video_id, assignee=row["user_id"], slot=slot,
                base_lock=lock, source_sha256=source, timeline_sha256=pin, evidence_ref=ref,
            ))
        return task_id

    def _own_task(self, db, actor, task_id):
        records = self._records(db, assignee=actor["id"])
        task = next((r for r in records if r["action"] == ASSIGNED and r["task_id"] == task_id), None)
        if task is None or task["slot"] != actor["role"]:
            raise PermissionError("Nhiệm vụ không thuộc tài khoản đang đăng nhập.")
        if any(r["action"] == SUBMITTED and r["task_id"] == task_id for r in records):
            raise ConflictError("Bổ sung này đã được gửi.")
        return task

    def own_tasks(self, token):
        actor = self.repo.actor(token, REVIEW_ROLES)
        with self.repo.connection() as db:
            records = self._records(db, assignee=actor["id"])
        complete = {item["task_id"] for item in records if item["action"] == SUBMITTED}
        # No event target, coordinator note, historical evidence or second reviewer data.
        return [{"task_id": item["task_id"], "video_id": item["video_id"],
                 "submitted": item["task_id"] in complete} for item in records
                if item["action"] == ASSIGNED and item["slot"] == actor["role"]]

    def task_source(self, token, task_id):
        actor = self.repo.actor(token, REVIEW_ROLES)
        with self.repo.connection() as db:
            task = self._own_task(db, actor, task_id)
        source, pin, clock = self._clock(task["video_id"])
        if (source, pin) != (task["source_sha256"], task["timeline_sha256"]):
            raise ConflictError("Nguồn hoặc timeline thay đổi sau khi giao.")
        return task["video_id"], source, sorted(clock[0])

    def load_draft(self, token, task_id):
        actor = self.repo.actor(token, REVIEW_ROLES)
        with self.repo.connection() as db:
            self._own_task(db, actor, task_id)
            row = db.execute(
                "SELECT observed_label, first_frame, last_frame, evidence_ref "
                "FROM positive_supplement_drafts WHERE task_id=? AND assignee=?",
                (task_id, actor["id"]),
            ).fetchone()
        return tuple(row) if row is not None else None

    def save_draft(self, token, task_id, label, first, last, evidence_ref):
        actor = self.repo.actor(token, REVIEW_ROLES)
        with self.repo.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            self._own_task(db, actor, task_id)
            db.execute(
                "INSERT INTO positive_supplement_drafts VALUES(?,?,?,?,?,?) "
                "ON CONFLICT(task_id) DO UPDATE SET observed_label=excluded.observed_label, "
                "first_frame=excluded.first_frame, last_frame=excluded.last_frame, "
                "evidence_ref=excluded.evidence_ref WHERE assignee=excluded.assignee",
                (task_id, actor["id"], label, first, last, evidence_ref),
            )

    def submit(self, token, task_id, label, first, last, evidence_ref, *, full_view, independent):
        actor = self.repo.actor(token, REVIEW_ROLES)
        if full_view is not True or independent is not True:
            raise ValueError("Reviewer phải tự xác nhận xem đầy đủ và làm việc độc lập.")
        ref = required_text(evidence_ref)
        video_id, source, ticks = self.task_source(token, task_id)
        with self.repo.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            task = self._own_task(db, actor, task_id)
            lock, _ = self._lock(db, self._head(db, video_id, actor["role"]), source)
            if lock != task["base_lock"]:
                raise ConflictError("Bản khóa gốc đã đổi sau khi giao nhiệm vụ.")
            if label == "UNRESOLVED":
                interval = []
            elif label in {"FIRE", "SMOKE"} and type(first) is int and type(last) is int and 0 <= first < last < len(ticks):
                interval = [[ticks[first], ticks[last]]]
            else:
                raise ValueError("Frame phải là hai thứ tự native tăng dần trong video.")
            self.repo.log(db, actor["id"], SUBMITTED, task_id, dict(
                event_id=task["event_id"], assignee=actor["id"], video_id=video_id,
                observed_label=label, intervals_pts=interval, source_sha256=source,
                timeline_sha256=task["timeline_sha256"], base_lock=lock, evidence_ref=ref,
                full_view_attested=True, independence_attested=True, official=False,
            ))
            db.execute("DELETE FROM positive_supplement_drafts WHERE task_id=? AND assignee=?",
                       (task_id, actor["id"]))

    def review_supplement(self, token, task_id, disposition, evidence_ref):
        actor = self.repo.actor(token, {"adjudicator"})
        ref = required_text(evidence_ref)
        if disposition not in {"RETAIN_REFERENCE", "NEEDS_MORE_EVIDENCE"}:
            raise ValueError("Chọn xử lý bằng chứng hợp lệ.")
        with self.repo.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            records = [item for item in self._records(db) if item["task_id"] == task_id]
            entry = next((item for item in records if item["action"] == SUBMITTED), None)
            if entry is None or any(item["action"] == REVIEWED for item in records):
                raise ConflictError("Bổ sung chưa gửi hoặc đã được xử lý.")
            if not self._distinct(db, actor["id"], entry["assignee"]):
                raise PermissionError("Người phân xử phải khác reviewer.")
            self.repo.log(db, actor["id"], REVIEWED, task_id, dict(
                event_id=entry["event_id"], submission_audit_id=entry["audit_id"],
                evidence_ref=ref, disposition=disposition, official=False,
            ))

    def retain_pos08_reference(self, token, evidence_ref):
        actor = self.repo.actor(token, {"adjudicator"})
        ref = required_text(evidence_ref)
        source, _, clock = self._clock("POS_08")
        with self.repo.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            history = self._historical(db, source, clock)
            if history is None:
                raise ValueError("Không có yêu cầu chỉnh lý POS_08.")
            request = str(history["request_id"])
            if db.execute("SELECT 1 FROM audit_log WHERE action=? AND ref=?", (REFERENCE, request)).fetchone():
                raise ConflictError("Đã ghi disposition cho yêu cầu này.")
            heads = [self._head(db, "POS_08", slot) for slot in sorted(REVIEW_ROLES)]
            if any(row is None for row in heads):
                raise ValueError("Cần hai head hiện hành để đối chiếu yêu cầu.")
            owners = [row["user_id"] for row in heads]
            if not self._distinct(db, actor["id"], *owners):
                raise PermissionError("Người phân xử phải độc lập với hai reviewer.")
            self.repo.log(db, actor["id"], REFERENCE, request, dict(
                event_id="VAL_POS_08_FIRE", evidence_ref=ref, history=history,
                disposition="HISTORICAL_REFERENCE_ONLY", official=False,
            ))

    def verify_external(self, token, event_id, receipt, trust_config):
        """Verify signed provenance for adjudicator review, with no promotion or writes."""
        actor = self.repo.actor(token, {"adjudicator"})
        video_id, label, _ = TASKS[event_id]
        source, pin, clock = self._clock(video_id)
        root_sha256 = trust_config["root_sha256"]
        root = pinned_json(trust_config["root_path"], root_sha256, "TRUST_ROOT_PIN_MISMATCH")
        scope = pinned_json(trust_config["scope_path"], trust_config["scope_sha256"], "SCIENTIFIC_SCOPE_PIN_MISMATCH")
        if (scope.get("payload", {}).get("schema") != SCOPE_SCHEMA
                or scope["payload"].get("trust_root_sha256") != root_sha256):
            raise ValueError("Scope không khớp root đã ghim.")
        verifier = TrustVerifier(root)
        verified(verifier.verify_signed_receipt(scope, allowed_roles=("project_owner",)))
        verified(verifier.verify_signed_receipt(receipt, allowed_roles=("reviewer_a", "reviewer_b")))
        value = receipt["payload"]
        approved = scope["payload"]
        event = approved["positive_events"][event_id]
        media = approved["media"][video_id]
        if (event["video_id"] != video_id or event["label"] != label or media["source_sha256"] != source
                or media["timeline_sha256"] != pin or approved["split"] != "validation"):
            raise ValueError("Nguồn, timeline hoặc event không có trong scope.")
        slot = "annotator_01" if receipt["role"] == "reviewer_a" else "annotator_02"
        with self.repo.connection() as db:
            row = db.execute(
                "SELECT r.*,u.person_id FROM review_sessions r JOIN users u ON u.id=r.user_id "
                "WHERE r.id=? AND r.video_id=? AND r.slot=? AND r.user_id=?",
                (value.get("review_id"), video_id, slot, receipt["actor_id"]),
            ).fetchone()
            lock, review = self._lock(db, row, source)
            heads = [self._head(db, video_id, role) for role in sorted(REVIEW_ROLES)]
            if any(head is None for head in heads):
                raise ValueError("Cần hai head hiện hành để đối chiếu quyền sở hữu review.")
            owners = [head["user_id"] for head in heads]
            if row["user_id"] not in owners or not self._distinct(db, actor["id"], *owners):
                raise PermissionError("Không đối chiếu được các danh tính reviewer và adjudicator.")
            observed = self._event(review, label, source, clock)
            statement = {"schema": NAMESPACE, "video_id": video_id, "source_sha256": source,
                         "review_id": row["id"], "revision": row["revision"], "slot": slot,
                         "reviewer_id": row["user_id"], "person_id": row["person_id"],
                         "submitted_at": row["submitted_at"], "payload": review}
        expected = {"video_id": video_id, "event_id": event_id, "source_sha256": source, "timeline_sha256": pin,
                    "scope_payload_sha256": scope["payload_sha256"], "review_id": row["id"], "revision": row["revision"],
                    "reviewer_actor_id": row["user_id"], "reviewer_slot": slot, "decision": label,
                    "review_statement_sha256": digest(statement)}
        if (any(value.get(key) != val for key, val in expected.items()) or type(value.get("revision")) is not int
                or value.get("blind_attestation") is not True or value.get("full_view_attestation") is not True
                or review.get("attest_independent") is not True or review.get("attest_full_view") is not True
                or windows(value["intervals_pts"], clock) != observed["intervals_pts"]
                or windows(event["intervals_pts"], clock) != observed["intervals_pts"]):
            raise ValueError("Receipt không khớp lock, attestation, scope hoặc native PTS.")
        return {"status": "SIGNATURE_AND_PROVENANCE_ONLY", "review_id": row["id"],
                "marker_present": lock["independent"], "official": False}
