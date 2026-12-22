"""Run in a disposable station with simulated detections and no external I/O."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]


def run(args):
    folder = ROOT / "audit" / "two_level_v11"
    folder.mkdir(parents=True, exist_ok=True)
    log = folder / (args.name + ".log")
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
              for pattern in ("src/*.py", "tests/test_two_level*.py", "tests/test_alarm_response.py",
                              "alert_manager.py", "web_app.py", "scripts/*two_level*.py", "assets/audio/vi/*.*")
              for p in ROOT.glob(pattern)}
    record = dict(run_id=uuid.uuid4().hex, base_sha=sha, command=args.command,
                  source_hashes=hashes, start=time.time(), log=log.name)
    meta = log.with_suffix(".json")
    meta.write_text(json.dumps(record, indent=2))
    with log.open("wb") as stream:
        code = subprocess.call(args.command, executable=sys.executable, stdout=stream, stderr=subprocess.STDOUT,
                               env=dict(os.environ, PYTHONUTF8="1", PYTHONUNBUFFERED="1",
                                        ALERTS_ENABLED="false", WEB_PUSH_ENABLED="false",
                                        SDL_AUDIODRIVER="dummy"))
    record.update(exit_code=code, end=time.time(), sha256=hashlib.sha256(log.read_bytes()).hexdigest())
    meta.write_text(json.dumps(record, indent=2))
    return code


def exercise(seconds, baseline):
    import pytest
    sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
    from test_alarm_response import station, detect
    from unittest.mock import Mock
    with tempfile.TemporaryDirectory() as tmp, pytest.MonkeyPatch.context() as mp:
        fixture = station.__wrapped__(Path(tmp), mp)
        mgr = next(fixture)
        try:
            if seconds:
                # No capture threads in this station. Clip encoding is outside this soak.
                mp.setattr("src.incident_monitor.save_clip", lambda *args: None)
            if not baseline:
                from src.voice_audio import MockAudioBackend
                mgr.voice.backend = MockAudioBackend()
                mgr.incidents.two_level = mgr.two_level
                mgr.alert_manager.operator_tone = Mock()
                mgr.web_accounts = Mock()
                mgr.web_accounts.role.return_value = "admin"
                mgr.two_level.configure(("test",), "DRILL")
            for i, worker in enumerate(mgr.workers.values()):
                worker.running, worker.status = True, "CONNECTED"
                worker.config.source_type = "WEBCAM"
                worker.config.floor = f"Tầng {1 + i // 3}"
            assert len(mgr.workers) == 9
            start = time.monotonic()
            samples = []
            cycle = 0
            while True:
                cycle += 1
                for cid in mgr.workers:
                    mgr.alert_manager.begin_camera_session(cid)
                    t = time.perf_counter()
                    detect(mgr, cid, level="SUSPECT" if seconds and not baseline else "FIRE")
                    samples.append((time.perf_counter()-t)*1000)
                mgr.incidents.events.join()
                assert not mgr.incidents.alert_error
                if seconds:
                    time.sleep(11)
                    rows = mgr.two_level.active()
                    assert len(rows) == 9 and all(r["state"] == "ESCALATED" for r in rows)
                    assert len({r["detection_floor"] for r in rows}) == 3
                    from contextlib import closing
                    with closing(mgr.two_level.store._connect()) as db:
                        lag = db.execute("""SELECT max(decision_at-deadline) FROM two_level_incidents
                                             WHERE escalation_source='AUTO'""").fetchone()[0]
                        assert lag is not None and 0 <= lag < 1, lag
                        counts = dict(db.execute("SELECT status,count(*) FROM fw_outbox GROUP BY status"))
                        assert counts == {"COMPLETED": cycle*9, "SIMULATED": cycle*18}, counts
                    assert not mgr.telegram_alerts.enqueue.called and not mgr.notification_manager.enqueue_event.called
                    for row in rows:
                        mgr.two_level.finish(("test",), row["id"])
                    assert not mgr.two_level.error
                    print(cycle, time.monotonic()-start, len(rows), "max_lag_s", lag, flush=True)
                    if time.monotonic()-start >= seconds:
                        break
                    time.sleep(19)
                elif cycle == 5:
                    break
            print(dict(events=len(samples), elapsed=time.monotonic()-start,
                       median_ms=sorted(samples)[len(samples)//2], max_ms=max(samples)))
        finally:
            next(fixture, None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seconds", type=int, default=0)
    parser.add_argument("--baseline", action="store_true")
    parser.add_argument("--name")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if args.name:
        sys.exit(run(args))
    exercise(args.seconds, args.baseline)
