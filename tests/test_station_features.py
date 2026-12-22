from types import SimpleNamespace as NS
from unittest.mock import Mock
import time

import numpy as np
from PIL import Image
from test_alarm_response import station, detect
from test_operations import monitor
from test_two_level_integration import service, users
from test_voice_v1 import wait
from src.incident_reports import pdf_report, incident_counts, with_handlers
from src.operations import save_startup, startup_cameras
from src.station_resume import resume_telegram
from src.incident_monitor import Feed


def test_camera_choice(tmp_path, monkeypatch):
    monkeypatch.delenv("FIREWATCH_START_CAMERAS", raising=False)
    manager = NS(event_db=NS(db_path=str(tmp_path / "settings.db")), workers={
        name: NS(config=NS(enabled=True, source_type=name, source="x"))
        for name in ("WEBCAM", "VIDEO_TEST", "IP_CAMERA")})
    save_startup(manager, ["WEBCAM", "VIDEO_TEST"])
    assert startup_cameras(manager) == ["WEBCAM"]
    save_startup(manager, [])
    assert startup_cameras(manager) == []


def test_reconnect_no_message(monitor, monkeypatch, tmp_path):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    tg = monitor.manager.telegram_alerts
    tg._start_worker = Mock()
    probe = Mock(side_effect=[OSError(), None])
    monkeypatch.setattr("src.station_resume._probe", probe)
    monkeypatch.setattr(tg.stop_event, "wait", Mock(return_value=False))
    resume_telegram(tg)
    wait(lambda: tg._start_worker.called)
    assert tg.service_credentials_tested and probe.call_count == 2
    resume_telegram(tg)
    tg._start_worker.assert_called_once()


def test_fault_priority(monitor):
    tg = monitor.manager.telegram_alerts
    tg.enqueue_equipment = Mock(return_value=True)
    feed = Feed()
    missing = dict(capture_healthy=False)
    feed.assess(missing, None, 0)
    monitor.faults = {"A": feed.assess(missing, None, 5)}
    monitor.notify_faults(5)
    broken = dict(capture_healthy=True, ai_health="AI_STALLED")
    frame = np.zeros((32, 32, 3), np.uint8)
    feed.assess(broken, frame, 6)
    monitor.faults = {"A": feed.assess(broken, frame, 14)}
    monitor.notify_faults(14)
    monitor.notify_faults(15)
    assert tg.enqueue_equipment.call_count == 2


def test_photo_and_periods(tmp_path):
    path = tmp_path / "photo.jpg"
    Image.new("RGB", (60, 30)).save(path)
    first = dict(id=1, camera_name="A", label="FIRE", status="UNREAD", image_path=str(path),
                 timestamp="2026-01-31 18:01:02", detection_area="Sảnh", decision_by="operator")
    rows = [first, dict(first, id=2, incident_id=1), dict(first, id=3, status="DISMISSED"),
            dict(first, id=4, is_demo=True), dict(first, id=5, label="SMOKE")]
    assert incident_counts(rows) == {"2026-02-01": {"Cháy": 1, "Khói": 1, "Báo giả": 1}}
    assert list(incident_counts(rows, True)) == ["2026-02"]
    assert b"/Subtype /Image" in pdf_report(rows, "", tmp_path)
    assert b"/Subtype /Image" not in pdf_report(rows, "", tmp_path / "other")


def test_repeated_fire_and_new_camera(station, service, users):
    detect(station, level="SUSPECT")
    station.incidents.events.join()
    key = service.active()[0]["id"]
    service.decide(users[1], key, "FALSE_ALARM", "test")
    assert with_handlers([dict(id=key)], station.event_db.db_path)[0]["decision_by"] == users[1][0]
    for cid in ("CAM-01", "CAM-01", "CAM-02"):
        worker = station.workers[cid]
        if service.active():
            station.alert_manager.begin_camera_session(cid)
        worker._respond_to_detection(
            dict(alert_level="FIRE", primary_label="FIRE", should_trigger_db_alert=True, max_confidence=.96),
            "SAFE", worker._inference_generation(), time.monotonic(), np.zeros((96,128,3), np.uint8), [], 10)
        station.incidents.events.join()
        assert not station.incidents.alert_error
    assert len(service.active()) == 2
    wait(lambda: station.telegram_alerts.enqueue.call_count >= 2)
    assert station.telegram_alerts.enqueue.call_count == 2
