"""Append-only event adjudication backed by a separately pinned owner policy."""
import json

from ground_truth_studio.positive_remediation import ASSIGNED, REVIEW_ROLES, SUBMITTED, TASKS, PositiveRemediation, required_text
from ground_truth_studio.review_repository import ConflictError
from ground_truth_studio.models import utc_now
from src.official_event_evidence import EVIDENCE, evidence_identity, statement, validate_evidence, verify_policy
from src.scientific_gate_scope import pinned_json
from src.trust_verifier import TrustVerifier, canonical_payload_sha256

START = "OFFICIAL_EVENT_BLIND_START"
APPROVED = "OFFICIAL_EVENT_EVIDENCE_APPROVED"


class OfficialEventWorkflow(PositiveRemediation):
    def __init__(self, repository, canonical_policy, *, root_path, root_pin, policy_path, policy_pin,
                 production_mode=True):
        super().__init__(repository, canonical_policy)
        root = pinned_json(root_path, root_pin, "TRUST_ROOT_PIN_MISMATCH")
        self.verifier = TrustVerifier(root, production_mode=production_mode)
        owner_envelope = pinned_json(policy_path, policy_pin, "OFFICIAL_EVENT_POLICY_PIN_MISMATCH")
        self.authority = verify_policy(self.verifier, owner_envelope, root_pin)
        self.policy_pin = policy_pin

    @staticmethod
    def _audit(db, action, ref, actor=None):
        return db.execute(
            "SELECT id,actor,action,ref,data,created_at FROM audit_log WHERE action=? AND ref=? "
            "AND (actor=? OR ? IS NULL) ORDER BY id",
            (action, ref, actor, actor),
        ).fetchall()

    @staticmethod
    def _row_digest(row):
        return canonical_payload_sha256(dict(row))

    @staticmethod
    def _person(db, actor_id):
        person = db.execute("SELECT person_id FROM users WHERE id=?", (actor_id,)).fetchone()
        if person is None:
            raise PermissionError("Account identity unavailable")
        return canonical_payload_sha256(person["person_id"])

    def begin_blind_task(self, token, task_id):
        actor = self.repo.actor(token, REVIEW_ROLES)
        with self.repo.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            task = self._own_task(db, actor, task_id)
            if task["event_id"] not in self.authority["event_adjudicators"]:
                return
            starts = self._audit(db, START, task_id)
            details = {key: task[key] for key in ("event_id", "video_id", "slot", "base_lock",
                                                   "source_sha256", "timeline_sha256")}
            details["policy_sha256"] = self.policy_pin
            if starts:
                if len(starts) != 1 or starts[0]["actor"] != actor["id"] or json.loads(starts[0]["data"]) != details:
                    raise ConflictError("Existing blind start differs from this task")
                return
            self.repo.log(db, actor["id"], START, task_id, details)

    def playback_required(self, token, task_id):
        actor = self.repo.actor(token, REVIEW_ROLES)
        with self.repo.connection() as db:
            task = self._own_task(db, actor, task_id)
            return (task["event_id"] in self.authority["event_adjudicators"]
                    and not self._audit(db, START, task_id, actor["id"]))

    def _side(self, db, ident, slot, row, head_lock, clock, label, task_id, external):
        lock, review = self._lock(db, row, ident["source_sha256"])
        actor = row["user_id"]
        submit = next(item for item in self._audit(db, "SUBMIT_REVIEW", row["id"], actor)
                      if item["id"] == lock["submit_audit_id"])
        if task_id:
            assigned, supplements = (self._audit(db, action, task_id) for action in (ASSIGNED, SUBMITTED))
            if len(assigned) != 1 or len(supplements) != 1:
                raise ValueError("Exactly one matching assigned and submitted supplement required")
            task = json.loads(assigned[0]["data"])
            supplement = json.loads(supplements[0]["data"])
            fields = {**ident, "assignee": actor, "base_lock": lock}
            if (any(task.get(k) != v or supplement.get(k) != v for k, v in fields.items())
                    or task["slot"] != slot or supplement["observed_label"] != label
                    or supplements[0]["actor"] != actor or assigned[0]["id"] >= supplements[0]["id"]
                    or supplement["official"] is not False):
                raise ValueError("Supplement provenance mismatch")
            submit = supplements[0]
            starts = self._audit(db, START, task_id, actor)
            expected_start = {**ident, "slot": slot, "base_lock": lock, "policy_sha256": self.policy_pin}
            start = next((item for item in starts if assigned[0]["id"] < item["id"] < submit["id"]
                          and json.loads(item["data"]) == expected_start), None) if len(starts) == 1 else None
            observed = supplement["intervals_pts"]
            full, blind = supplement["full_view_attested"], supplement["independence_attested"]
            event_ref = task_id
        else:
            observed_event = self._event(review, label, ident["source_sha256"], clock)
            observed, event_ref = observed_event["intervals_pts"], observed_event["event_id"]
            marker = "INDEPENDENT_REVIEW_ROUND_" + ("A" if slot == "annotator_01" else "B")
            start = next((item for item in self._audit(db, marker, row["id"], actor)
                          if item["id"] < submit["id"]), None) if lock["independent"] else None
            full, blind = review.get("attest_full_view"), review.get("attest_independent")
        if start:
            proof = {"kind": "studio", "audit_id": start["id"], "audit_sha256": self._row_digest(start),
                     "started_at": start["created_at"]}
        elif external is not None:
            proof = {"kind": "external", "receipt": external}
        else:
            raise ValueError("Contemporaneous independent start evidence required")
        return {"slot": slot, "actor_id": actor, "person_sha256": self._person(db, actor), "lock": lock,
                "head_lock": head_lock,
                "source_kind": "supplement" if task_id else "locked" if head_lock == lock else "historical",
                "session_reference": task_id or row["id"], "event_reference": event_ref,
                "submitted_at": submit["created_at"], "submission_audit_id": submit["id"],
                "submission_sha256": self._row_digest(submit), "independence": proof, "label": label,
                "intervals_pts": observed, "full_view_attestation": full, "blind_attestation": blind}

    def approve_event(self, token, event_id, intervals_pts, evidence_ref, *, task_id=None,
                      historical_fire=False, external=None):
        actor = self.repo.actor(token, {"adjudicator"})
        if actor["id"] not in self.authority["event_adjudicators"].get(event_id, ()):
            raise PermissionError("Adjudicator outside the owner-approved event policy")
        if historical_fire and (task_id or event_id != "VAL_POS_08_FIRE"):
            raise ValueError("Historical lock is only available for the pinned POS_08 FIRE amendment")
        video_id, label, assigned_slot = TASKS[event_id]
        source, timeline_pin, clock = self._clock(video_id)
        ident = dict(event_id=event_id, video_id=video_id, source_sha256=source, timeline_sha256=timeline_pin)
        with self.repo.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            if any(json.loads(r["data"])["policy_sha256"] == self.policy_pin
                   for r in self._audit(db, APPROVED, event_id)):
                raise ConflictError("An approval already exists for this event and policy")
            history = self._historical(db, source, clock) if event_id == "VAL_POS_08_FIRE" else None
            if event_id == "VAL_POS_08_FIRE" and history is None:
                raise ValueError("The pinned POS_08 amendment is required")
            sides = {}
            for slot in sorted(REVIEW_ROLES):
                row = self._head(db, video_id, slot)
                head_lock, _ = self._lock(db, row, source)
                if historical_fire and slot == assigned_slot and row is not None:
                    row = db.execute("SELECT * FROM review_sessions WHERE id=? AND user_id=? AND slot=?",
                                     (history["locks"]["FIRE"]["review_id"], row["user_id"], slot)).fetchone()
                sides[slot] = self._side(db, ident, slot, row, head_lock, clock, label,
                                         task_id if slot == assigned_slot else None, (external or {}).get(slot))
            if not self._distinct(db, actor["id"], *(side["actor_id"] for side in sides.values())):
                raise PermissionError("The adjudicator and both reviewers must be different people")
            record = {"schema": EVIDENCE, **ident, "label": label, "intervals_pts": intervals_pts,
                      "time_base": [clock[2].numerator, clock[2].denominator],
                      "adjudicator": {"actor_id": actor["id"], "person_sha256": self._person(db, actor["id"])},
                      "approved_at": utc_now(), "evidence_ref": required_text(evidence_ref),
                      "amendment_audit_id": history["request_id"] if history else None,
                      "disposition": "APPROVE_EVIDENCE", "policy_sha256": self.policy_pin, "sides": sides}
            validate_evidence(self.verifier, self.authority, record, evidence_identity(record), clock, label)
            self.repo.log(db, actor["id"], APPROVED, event_id,
                          {"policy_sha256": self.policy_pin, "evidence_sha256": canonical_payload_sha256(record),
                           "record": record})
        return record

    def export_event(self, token, event_id):
        actor = self.repo.actor(token, REVIEW_ROLES | {"adjudicator"})
        with self.repo.connection() as db:
            stored = [(row, json.loads(row["data"])) for row in self._audit(db, APPROVED, event_id)]
            stored = [(row, data) for row, data in stored if data["policy_sha256"] == self.policy_pin]
            if len(stored) != 1:
                raise ValueError("No single approved event for this policy")
            audit, data = stored[0]
            record = data["record"]
            if (canonical_payload_sha256(record) != data["evidence_sha256"]
                    or audit["actor"] != record["adjudicator"]["actor_id"] or record["event_id"] != event_id):
                raise ValueError("Approved audit digest mismatch")
            for slot, side in record["sides"].items():
                head_lock, _ = self._lock(db, self._head(db, record["video_id"], slot), record["source_sha256"])
                if head_lock != side["head_lock"]:
                    raise ConflictError("A locked head changed after event approval")
        if actor["role"] == "adjudicator" and actor["id"] == record["adjudicator"]["actor_id"]:
            return record
        if record["sides"].get(actor["role"], {}).get("actor_id") == actor["id"]:
            return statement(record, actor["role"])
        raise PermissionError("Only the responsible reviewer or adjudicator can export this evidence")

    def available_exports(self, token):
        return [event for event in self.authority["event_adjudicators"] if self._can_export(token, event)]

    def _can_export(self, token, event):
        try:
            self.export_event(token, event)
        except (ValueError, PermissionError):
            return False
        return True
