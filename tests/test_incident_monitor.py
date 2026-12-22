from contextlib import closing
import sqlite3
import threading
import time
from types import SimpleNamespace
from unittest.mock import Mock
from urllib.parse import parse_qs

import cv2
import numpy as np
import pytest

from alert_manager import AlertManager
from src.database import EventDatabase
from src.incident_monitor import Feed, IncidentMonitor, group_events, save_clip
from src.telegram_alerts import TelegramAlertDispatcher


@pytest.fixture
def station(tmp_path, monkeypatch):
    monkeypatch.setenv("ALERTS_ENABLED", "false")
    monkeypatch.setenv("FIREWATCH_ESCALATION_CHAT_ID", "backup")
    monkeypatch.setenv("FIREWATCH_ESCALATE_SECONDS", "60")
    monkeypatch.setattr("src.telegram_alerts.urlopen", Mock(side_effect=AssertionError("No network")))
    path = str(tmp_path / "data.db")
    alarm = AlertManager(db_path=path, alerts_dir=str(tmp_path / "images"))
    alarm._play_loop = Mock()
    alarm._stop_devices = Mock()
    target = SimpleNamespace(config=SimpleNamespace(cam_id="A", telegram_enabled=True), thread=None)
    telegram = TelegramAlertDispatcher(path)
    manager = SimpleNamespace(alert_manager=alarm, event_db=EventDatabase(alarm), add_log=Mock(),
                              telegram_alerts=telegram, workers={"A": target})
    monitor = IncidentMonitor(manager)
    manager.monitor = monitor
    yield manager
    monitor.close()
    telegram.close()


def test_distinct_alarms_and_rearm(station):
    db, alarm = station.event_db, station.alert_manager
    a = db.record_event(None, "A", "FIRE", .9)
    b = db.record_event(None, "B", "FIRE", .9)
    alarm.start_incident_alarm(a)
    alarm.start_incident_alarm(b)
    assert db.confirm_event(a["id"])
    assert alarm.alarm_playing and alarm.sounding_incidents == {b["id"]}
    assert db.dismiss_event(b["id"])
    assert not alarm.alarm_playing
    alarm.start_incident_alarm(a)
    assert not alarm.alarm_playing
    new = db.record_event(None, "A", "FIRE", .9)
    assert new["incident_id"] != a["id"]
    alarm.start_incident_alarm(new)
    assert alarm.alarm_playing
    alarm.silence_current()
    other = db.record_event(None, "B", "FIRE", .9)
    alarm.start_incident_alarm(other)
    assert alarm.alarm_playing


def test_group_only_matching_unresolved_events(station):
    db = station.event_db
    a = db.record_event(None, "A", "SMOKE", .91)
    b = db.record_event(None, "A", "SMOKE", .96)
    fire = db.record_event(None, "A", "FIRE", .97)
    mock = db.record_event(None, "A", "FIRE", .98, is_demo=1)
    assert a["incident_id"] == b["incident_id"] != fire["incident_id"]
    assert mock["incident_id"] != fire["incident_id"]
    assert [g["sightings"] for g in group_events(db.query_events())] == [1, 2]
    assert db.dismiss_event(b["id"])
    assert [r["status"] for r in db.query_events()] == ["UNREAD", "DISMISSED", "DISMISSED"]
    with closing(sqlite3.connect(db.db_path)) as con, con:
        con.execute("UPDATE alert_logs SET recorded_at=recorded_at-121")
    assert db.record_event(None, "A", "FIRE", .91)["incident_id"] != fire["id"]


def test_signal_ai_occlusion_freeze_and_recovery():
    feed = Feed()
    bad = {"capture_healthy": False, "ai_health": "INACTIVE"}
    assert not feed.assess(bad, None, 0)
    assert "Mất tín hiệu" in feed.assess(bad, None, 5)[0]
    snap = {"capture_healthy": True, "ai_health": "AI_STALLED"}
    black = np.zeros((54, 96, 3), np.uint8)
    assert not feed.assess(snap, black, 6)
    assert not feed.assess(snap, black, 6.25)
    assert len(feed.assess(snap, black, 16)) == 2
    assert len(feed.assess(snap, black, 37)) == 3
    snap["ai_health"] = "AI_HEALTHY"
    assert not feed.assess(snap, np.random.default_rng(0).integers(256, size=black.shape, dtype=np.uint8), 38)


def test_real_video_includes_ten_before_twenty_after(tmp_path):
    feed = Feed()
    for i in range(141):
        feed.sample(np.full((48, 64, 3), i, np.uint8), i / 4 + 1)
        if i == 60:
            feed.begin(1, 16)
    end, samples = feed.recording[1]
    assert samples[0][0] == 6 and samples[-1][0] == end == 36
    path = tmp_path / "clip.webm"
    save_clip(path, samples)
    cap = cv2.VideoCapture(str(path))
    try:
        assert cap.isOpened()
        assert cap.get(cv2.CAP_PROP_FPS) == 4
        values = []
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            values.append(frame.mean())
        assert len(values) == 121 and values[-1] > values[0] + 90
    finally:
        cap.release()


def test_escalation_dedup_and_cancel_before_send(station):
    mon, tg = station.monitor, station.telegram_alerts
    tg.enabled = tg.service_credentials_tested = True
    tg.chat_id, tg.token = "primary", "mock"
    event = station.event_db.record_event(None, "A", "FIRE", .9)
    mon.event(station.workers["A"], event)
    mon.escalate(time.time())
    assert tg._claim_next() is None
    mon.escalate(time.time() + 62)
    mon.escalate(time.time() + 65)
    claim = tg._claim_next()
    assert claim[1]["escalation"] and tg._claim_next() is None
    station.event_db.confirm_event(event["id"])
    tg._deliver(*claim)
    assert mon.detail(event["id"])[2] == "CANCELLED"


@pytest.mark.parametrize("reason", ["demo", "acknowledged", "disabled"])
def test_no_escalation(station, reason):
    mon, tg = station.monitor, station.telegram_alerts
    tg.enabled = tg.service_credentials_tested = True
    tg.chat_id, tg.token = "primary", "mock"
    event = station.event_db.record_event(None, "A", "FIRE", .9, is_demo=reason == "demo")
    mon.event(station.workers["A"], event)
    if reason == "acknowledged":
        station.event_db.confirm_event(event["id"])
    if reason == "disabled":
        station.workers["A"].config.telegram_enabled = False
    mon.escalate(time.time() + 62)
    assert tg._claim_next() is None


def test_backup_destination_with_simulated_response(station, monkeypatch):
    from unittest.mock import MagicMock

    mon, tg = station.monitor, station.telegram_alerts
    tg.enabled = tg.service_credentials_tested = True
    tg.chat_id, tg.token = "primary", "mock"
    event = station.event_db.record_event(None, "A", "FIRE", .9)
    assert tg.enqueue(event)
    mon.event(station.workers["A"], event)
    mon.escalate(time.time() + 70)
    request = MagicMock()
    response = request.return_value.__enter__.return_value
    response.status = 200
    response.read.return_value = b'{"ok":true,"result":{"message_id":123}}'
    monkeypatch.setattr("src.telegram_alerts.urlopen", request)
    for _ in range(2):
        tg._deliver(*tg._claim_next())
    payloads = [parse_qs(call.args[0].data.decode()) for call in request.call_args_list]
    assert [p["chat_id"][0] for p in payloads] == ["primary", "backup"]
    assert "CHUYỂN TIẾP" in payloads[1]["text"][0]
    assert mon.detail(event["id"])[2] == "DELIVERED"


def test_monitor_records_and_closes_after_disconnect(station):
    worker, mon = station.workers["A"], station.monitor
    worker.config.source_type = "WEBCAM"
    worker.running, worker.paused = True, False
    worker.lock = threading.Lock()
    worker.latest_raw_bgr = np.zeros((48, 64, 3), np.uint8)
    worker.get_snapshot = lambda: dict(capture_healthy=True, ai_health="AI_HEALTHY")
    now = time.monotonic()
    for i in range(41):
        worker.latest_capture_monotonic = now - 10 + i / 4
        mon.tick(worker.latest_capture_monotonic)
    assert "A" in mon.faults
    event = station.event_db.record_event(None, "A", "FIRE", .9)
    mon.event(worker, event)
    mon.tick(now)
    worker.running, worker.status = False, "STOPPED"
    mon.tick(now + 1)
    assert not mon.faults
    mon.writes.put(None)
    mon._writer()
    assert mon.detail(event["id"])[0] == "ready"
    assert (mon.folder / f"{event['id']}.webm").exists()

