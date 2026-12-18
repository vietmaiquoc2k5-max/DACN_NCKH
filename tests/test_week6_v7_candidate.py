"""V7 dry-run guardrails using synthetic Studio databases and media only."""
from __future__ import annotations

import sqlite3
from contextlib import closing

from gt_studio_fixtures import StudioCase
from ground_truth_studio.independent_review import IndependentReview
from ground_truth_studio.integrity_service import sha256
from scripts.week6.prepare_v7_scientific_candidate import build_candidate, write_candidate


class TestV7Candidate(StudioCase):
    def snapshot(self):
        path = self.private / "candidate-input.sqlite3"
        with self.repository.connection() as source, closing(sqlite3.connect(path)) as target:
            source.backup(target)
        return path

    def cohort(self):
        path = self.root / "approved-fixture.csv"
        path.write_text(f"video_id,sha256_expected\nNEG_01,{sha256(self.negative)}\n", encoding="ascii")
        return path

    def candidate(self, snapshot=None, extra=()):
        snapshot = snapshot or self.snapshot()
        cohort = self.cohort()
        return build_candidate(snapshot, sha256(snapshot), cohort, sha256(cohort), self.root, extra)

    def submit_independent(self, who):
        token = self.tokens[who]
        row = IndependentReview(self.repository).start(token, "NEG_01")
        payload = dict(row["payload"], attest_full_view=True, attest_independent=True,
                       evidence_ref="SYNTHETIC", decision="VERIFIED_NEGATIVE")
        return self.annotations.save(token, row["id"], row["revision"], payload, submit=True)

    def test_exact_valid_structural_pair_is_deterministic_and_quarantined(self):
        self.submit_independent("first")
        self.submit_independent("second")
        snapshot = self.snapshot()
        before = sha256(snapshot)
        doc = self.candidate(snapshot)
        self.assertEqual(doc, self.candidate(snapshot))
        row, = doc["records"]
        self.assertTrue(row["comparison"]["exact_observational_agreement"])
        self.assertTrue(all(row["locked_audits_valid"].values()))
        self.assertNotIn("MISSING_INDEPENDENT_ROUND_AUDIT", row["blocking_reasons"])
        self.assertIn("APPROVED_BLIND_EVIDENCE_NOT_INGESTED", row["blocking_reasons"])
        self.assertIn("SIGNED_TRUST_POLICY_NOT_INGESTED", row["blocking_reasons"])
        self.assertFalse(doc["phase_3_eligible"])
        self.assertFalse(doc["official"])
        self.assertIsNone(doc["far_per_hour"])
        self.assertEqual(doc["admissible_exposure_seconds"], 0)
        self.assertEqual(sha256(snapshot), before)
        self.assertEqual(list(self.private.glob("candidate-input.sqlite3-*")), [])

    def test_new_draft_blocks_historical_submission_and_missing_peer(self):
        self.submit_independent("second")
        self.repository.start_blind_rereview(self.tokens["second"], "NEG_01")
        row, = self.candidate()["records"]
        self.assertIn("CURRENT_HEAD_NOT_SUBMITTED", row["blocking_reasons"])
        self.assertIn("MISSING_CURRENT_HEAD", row["blocking_reasons"])
        self.assertIsNone(row["comparison"])
        self.assertIsNone(row["payload_audit_hashes"]["annotator_02"])

    def test_detects_tampered_audit_hash_and_missing_round(self):
        row = self.submit_independent("first")
        second = self.submit_independent("second")
        with self.repository.connection() as db:
            with self.assertRaisesRegex(sqlite3.IntegrityError, "Submitted review is locked"):
                db.execute("UPDATE review_sessions SET payload='{}' WHERE id=?", (row["id"],))
            db.execute("UPDATE audit_log SET data=json_set(data,'$.payload_sha256',?) WHERE ref=? AND action='SUBMIT_REVIEW'",
                       ("0" * 64, row["id"]))
            db.execute("DELETE FROM audit_log WHERE ref=? AND action='INDEPENDENT_REVIEW_ROUND_B'", (second["id"],))
        snap = self.snapshot()
        pin = sha256(snap)
        x, = self.candidate(snap)["records"]
        self.assertFalse(x["locked_audits_valid"]["annotator_01"])
        self.assertIn("INVALID_LOCKED_PAYLOAD_AUDIT", x["blocking_reasons"])
        self.assertIn("MISSING_INDEPENDENT_ROUND_AUDIT", x["blocking_reasons"])
        self.assertEqual(sha256(snap), pin)

    def test_detects_same_person_source_change_and_outside_cohort(self):
        self.submit_independent("first")
        self.submit_independent("second")
        with self.repository.connection() as db:
            db.execute("UPDATE users SET person_id=' SYNTHETIC-PERSON-FIRST ' WHERE id='second'")
        self.negative.write_bytes(self.negative.read_bytes() + b"changed fixture")
        rows = {x["video_id"]: x for x in self.candidate(extra=("NEG_02",))["records"]}
        self.assertIn("SOURCE_IDENTITY_MISMATCH", rows["NEG_01"]["blocking_reasons"])
        self.assertIn("INDEPENDENT_PEOPLE_NOT_ESTABLISHED", rows["NEG_01"]["blocking_reasons"])
        self.assertIn("OUTSIDE_OFFICIAL_COHORT", rows["NEG_02"]["blocking_reasons"])

    def test_pins_and_atomic_no_replace(self):
        snapshot, cohort = self.snapshot(), self.cohort()
        with self.assertRaisesRegex(ValueError, "snapshot"):
            build_candidate(snapshot, "0" * 64, cohort, sha256(cohort), self.root)
        with self.assertRaisesRegex(ValueError, "cohort"):
            build_candidate(snapshot, sha256(snapshot), cohort, "0" * 64, self.root)
        p = self.root / "out.candidate.json"
        x = self.candidate(snapshot)
        write_candidate(p, x)
        before = p.read_bytes()
        write_candidate(p, x)
        official = self.root / "unapproved.candidate.json"
        with self.assertRaisesRegex(ValueError, "non-official"):
            write_candidate(official, {**x, "official": True})
        self.assertFalse(official.exists())
        with self.assertRaisesRegex(ValueError, "different artifact"):
            write_candidate(p, {**x, "snapshot_sha256": "0" * 64})
        self.assertEqual(p.read_bytes(), before)
