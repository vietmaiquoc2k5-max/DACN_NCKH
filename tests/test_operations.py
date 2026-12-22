import json
import os
import sqlite3
import threading
import time
from contextlib import closing
from types import SimpleNamespace as NS
from unittest.mock import MagicMock, Mock
from urllib.parse import parse_qs

import pytest
import firewatch
from src.operations import expired_clips, startup_cameras, retention_days
from src.incident_monitor import IncidentMonitor
from src.telegram_alerts import TelegramAlertDispatcher


def test_start_is_explicit_and_skips_tests_and_disabled(monkeypatch):
    manager = NS(workers={cid: NS(config=NS(source_type=kind, enabled=enabled, source=src))
                          for cid, kind, enabled, src in (
                              ("A", "WEBCAM", True, ""), ("B", "VIDEO_TEST", True, "test.mp4"),
                              ("C", "IP_CAMERA", False, "url"), ("D", "IP_CAMERA", True, ""))})
    monkeypatch.delenv("FIREWATCH_START_CAMERAS", raising=False)
    assert not startup_cameras(manager)
    monkeypatch.setenv("FIREWATCH_START_CAMERAS", "A,A,B,C,D,MISSING")
    assert startup_cameras(manager) == ["A"]


def test_retention_previews_then_only_removes_expired_resolved_clip(tmp_path, monkeypatch):
    monitor = NS(folder=tmp_path, db=str(tmp_path / "test.db"))
    old = time.time() - 32 * 86400
    with closing(sqlite3.connect(monitor.db)) as db, db:
        db.execute("CREATE TABLE alert_logs(id, incident_id, recorded_at, status)")
        db.execute("CREATE TABLE incident_followup(incident,clip)")
        for key, status in enumerate(["ACKNOWLEDGED", "UNREAD", "DISMISSED", "ACKNOWLEDGED"], 1):
            db.execute("INSERT INTO alert_logs VALUES(?,?,?,?)", (key, key, old, status))
            db.execute("INSERT INTO incident_followup VALUES(?,?)", (key, "pending" if key == 4 else "ready"))
            path = tmp_path / f"{key}.webm"
            path.write_bytes(b"clip")
            if key != 3:
                os.utime(path, (old, old))
    extra = tmp_path / "other.webm"
    extra.write_bytes(b"unrelated")
    os.utime(extra, (old, old))
    monkeypatch.setenv("FIREWATCH_CLIP_DAYS", "invalid")
    assert expired_clips(monitor, retention_days(), remove=True) == (0, 0)
    assert expired_clips(monitor, 30) == (1, 4)
    assert (tmp_path / "1.webm").exists()
    assert expired_clips(monitor, 30, remove=True) == (1, 4)
    assert {p.name for p in tmp_path.glob("*.webm")} == {"2.webm", "3.webm", "4.webm", "other.webm"}


@pytest.fixture
def monitor(tmp_path, monkeypatch):
    monkeypatch.setenv("ALERTS_ENABLED", "false")
    db = str(tmp_path / "test.db")
    tg = TelegramAlertDispatcher(db)
    tg.enabled = True
    tg.token, tg.chat_id = "mock", "primary"
    config = NS(source_type="WEBCAM", auto_reconnect=True, telegram_enabled=True)
    worker = NS(running=True, paused=False, status="CONNECTED", config=config, reconnect=Mock(),
                lifecycle_lock=threading.RLock(), stop_event=threading.Event(),
                get_snapshot=Mock(return_value=dict(ai_health="AI_HEALTHY", capture_healthy=True)))
    manager = NS(event_db=NS(db_path=db), alert_manager=NS(alerts_dir=tmp_path),
                 add_log=Mock(), workers={"A": worker}, telegram_alerts=tg)
    mon = IncidentMonitor(manager)
    yield mon
    mon.close()
    tg.close()


def test_ai_recovery_respects_manual_stop_cooldown_and_recording(monitor):
    w = monitor.manager.workers["A"]
    w.get_snapshot.return_value["ai_health"] = "AI_STALLED"
    monitor.recover_ai(0)
    w.stop_event.set()
    monitor.recover_ai(61)
    w.stop_event.clear()
    monitor.pending_clips.add(1)
    monitor.recover_ai(62)
    w.reconnect.assert_not_called()
    monitor.pending_clips.clear()
    monitor.recover_ai(63)
    monitor.recover_ai(64)
    monitor.recover_ai(130)
    w.reconnect.assert_called_once()
    w.running = False
    monitor.recover_ai(900)
    w.reconnect.assert_called_once()


def test_equipment_notice_recovery_and_no_fake_fire(monitor, monkeypatch):
    tg = monitor.manager.telegram_alerts
    monitor.faults = {"A": ("Mất tín hiệu hình ảnh",)}
    monitor.notify_faults(1)
    assert tg._claim_next() is None
    tg.service_credentials_tested = True
    monitor.notify_faults(2)
    monitor.notify_faults(100)
    claim = tg._claim_next()
    assert tg._claim_next() is None
    sender = MagicMock()
    response = sender.return_value.__enter__.return_value
    response.status = 200
    response.read.return_value = json.dumps({"ok": True, "result": {"message_id": 1}}).encode()
    monkeypatch.setattr("src.telegram_alerts.urlopen", sender)
    tg._deliver(*claim)
    text = parse_qs(sender.call_args.args[0].data.decode())["text"][0]
    assert "Mất tín hiệu" in text
    assert tg.equipment_history()[0][1].endswith("Mất tín hiệu hình ảnh")
    with tg._connection() as conn:
        assert conn.execute("SELECT count(*) FROM alert_deliveries").fetchone()[0] == 0
        assert conn.execute("SELECT status FROM equipment_deliveries").fetchone()[0] == "DELIVERED"
    monitor.faults = {}
    monitor.notify_faults(105)
    assert "phục hồi" in tg._claim_next()[1]["equipment"]
    monitor.manager.workers["A"].config.telegram_enabled = False
    monitor.faults = {"A": ("Test",)}
    monitor.notify_faults(200)
    assert tg._claim_next() is None


@pytest.mark.parametrize("crash", [True, False])
def test_web_supervisor_restarts_with_budget(crash, monkeypatch):
    monkeypatch.setattr(firewatch.socket, "socket", MagicMock())
    launch = MagicMock()
    launch.return_value.poll.return_value = 1 if crash else None
    monkeypatch.setattr(firewatch.subprocess, "Popen", launch)
    monkeypatch.setattr(firewatch.time, "sleep", lambda _: None)
    clock = iter(range(0, 2000, 11))
    monkeypatch.setattr(firewatch.time, "monotonic", lambda: next(clock))
    monkeypatch.setattr(firewatch, "healthy", Mock(side_effect=[True, False, False, False] * 4))
    with pytest.raises(RuntimeError, match="three restarts"):
        firewatch.run("web", True)
    assert launch.call_count == 4

