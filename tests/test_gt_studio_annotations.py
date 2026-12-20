"""Draft persistence, actual intervals, new events and concurrent editing."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

from gt_studio_fixtures import StudioCase
from ground_truth_studio.models import validate_events
from ground_truth_studio.review_repository import ConflictError, ReviewRepository
from ground_truth_studio.config import Settings


def _process_write(folder: Path, worker: str):
    request = json.loads((folder / "request.json").read_text(encoding="utf-8"))
    repository = ReviewRepository(Settings(Path(request["root"]), Path(request["private"])))
    token, review_id = request["token"], request["review_id"]
    review = repository.review(token, review_id)
    (folder / f"{worker}.ready").touch(exist_ok=False)
    deadline = time.monotonic() + 15
    while not (folder / "start").exists():
        if time.monotonic() >= deadline:
            raise TimeoutError("Parent did not release the write barrier")
        time.sleep(.01)
    try:
        payload = dict(review["payload"], notes=worker)
        repository.save(token, review_id, review["revision"], payload, None)
        outcome = "saved"
    except ConflictError:
        outcome = "conflict"
    (folder / f"{worker}.result").write_text(outcome, encoding="utf-8")


class TestStudioAnnotations(StudioCase):
    def test_onset_offset_and_class_validation(self):
        event = self.event()
        for changed in (dict(event, start_sec=1., end_sec=.5), dict(event, start_sec=float("nan")), dict(event, label="AI_FIRE")):
            with self.assertRaises(ValueError):
                validate_events([changed], 2.)
        with self.assertRaises(ValueError):
            validate_events([dict(event, frame_start=None)], 2., submit=True)
        for malformed in ({}, [None], [dict(event, label=[])], [dict(event, start_sec=None)], [dict(event, start_sec=True)]):
            with self.assertRaises(ValueError):
                validate_events(malformed, 2.)

    def test_duplicate_interval_with_different_ids_is_rejected(self):
        first, second = self.event(), self.event()
        with self.assertRaisesRegex(ValueError, "Duplicate class"):
            validate_events([first, second], 2.)

    def test_new_fire_smoke_events_and_resume_after_restart(self):
        token = self.tokens["second"]
        review = self.repository.start_review(token, "POS_01")
        self.assertEqual(review["payload"]["events"], [])
        events = [self.event(label="FIRE"), self.event(label="SMOKE", start=1, end=10)]
        payload = dict(review["payload"], events=events)
        saved = self.annotations.save(token, review["id"], 0, payload)
        reopened = ReviewRepository(self.settings).review(token, review["id"])
        self.assertEqual(reopened["payload"]["events"], events)
        self.assertEqual(saved["status"], "DRAFT")
        self.assertEqual(reopened["revision"], 1)

    def test_submit_requires_explicit_view_and_evidence_and_locks(self):
        token = self.tokens["second"]
        review = self.repository.start_review(token, "POS_01")
        with self.assertRaises(ValueError):
            self.annotations.save(token, review["id"], 0, review["payload"], submit=True)
        submitted = self.submit("second", events=[self.event()])
        self.assertEqual(submitted["status"], "SUBMITTED")
        self.assertNotEqual(submitted["status"], "VERIFIED")
        with self.assertRaises(ConflictError):
            self.annotations.save(token, review["id"], submitted["revision"], submitted["payload"])

    def test_negative_fire_and_contradictory_negative(self):
        event = self.event("NEG_01")
        review = self.repository.start_review(self.tokens["first"], "NEG_01")
        with self.assertRaises(ValueError):
            self.annotations.save(self.tokens["first"], review["id"], 0, dict(review["payload"], events=[event], decision="VERIFIED_NEGATIVE"))
        result = self.submit("first", "NEG_01", [event], "CONTAINS_FIRE")
        self.assertEqual(result["payload"]["decision"], "CONTAINS_FIRE")

    def test_two_process_style_writers_use_compare_and_swap(self):
        token = self.tokens["first"]
        review = self.repository.start_review(token, "POS_01")
        second = ReviewRepository(self.settings)
        barrier = threading.Barrier(2)
        outcomes = []
        def write(repository):
            barrier.wait(timeout=5)
            try:
                repository.save(token, review["id"], 0, review["payload"], None)
                outcomes.append("saved")
            except ConflictError:
                outcomes.append("conflict")
        threads = [threading.Thread(target=write, args=(repository,)) for repository in (self.repository, second)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10)
        self.assertCountEqual(outcomes, ["saved", "conflict"])

    def test_two_actual_processes_cannot_overwrite_each_other(self):
        token = self.tokens["first"]
        review = self.repository.start_review(token, "POS_01")
        folder = self.private / "process-race"
        folder.mkdir()
        (folder / "request.json").write_text(json.dumps({
            "root": str(self.root), "private": str(self.private), "token": token, "review_id": review["id"],
        }), encoding="utf-8")
        module = Path(__file__).resolve()
        env = dict(os.environ, PYTHONPATH=str(module.parent.parent), PYTHONIOENCODING="utf-8")
        workers = ("writer-a", "writer-b")
        processes = {}
        try:
            for worker in workers:
                with (folder / f"{worker}.log").open("xb") as log:
                    processes[worker] = subprocess.Popen(
                        [sys.executable, "-B", str(module), str(folder), worker],
                        env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                    )
            deadline = time.monotonic() + 15
            while not all((folder / f"{worker}.ready").exists() for worker in workers):
                if any(process.poll() is not None for process in processes.values()) or time.monotonic() >= deadline:
                    self.fail("Both writers must reach the start barrier: " +
                              "\n".join((folder / f"{worker}.log").read_text(encoding="utf-8")
                                        for worker in processes))
                time.sleep(.01)
            (folder / "start").touch(exist_ok=False)
            for worker, process in processes.items():
                self.assertEqual(process.wait(timeout=25), 0,
                                 (folder / f"{worker}.log").read_text(encoding="utf-8"))
        finally:
            for process in processes.values():
                if process.poll() is None:
                    process.kill()
                    process.wait(timeout=5)
        outcomes = {worker: (folder / f"{worker}.result").read_text(encoding="utf-8") for worker in workers}
        self.assertCountEqual(outcomes.values(), ["saved", "conflict"])
        stored = self.repository.review(token, review["id"])
        self.assertEqual(stored["revision"], 1)
        self.assertEqual(stored["payload"]["notes"], next(worker for worker in workers if outcomes[worker] == "saved"))


if __name__ == "__main__":
    _process_write(Path(sys.argv[1]), sys.argv[2])
