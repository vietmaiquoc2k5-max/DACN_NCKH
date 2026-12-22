"""Exercise the real camera response path without microphones, cameras or external delivery."""
import threading
import time
from unittest.mock import MagicMock, Mock

import numpy as np
import pytest

from src.camera_manager import MultiCameraManager


@pytest.fixture
def station(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("ALERTS_ENABLED", "false")
    monkeypatch.setenv("WEB_PUSH_ENABLED", "false")
    monkeypatch.setenv("FIREWATCH_ESCALATE_SECONDS", "15")
    monkeypatch.setenv("FIREWATCH_ESCALATION_CHAT_ID", "simulated")
    monkeypatch.setenv("FIREWATCH_CLIP_DAYS", "0")
    monkeypatch.setattr("src.camera_manager.ByteTrackAdapter", lambda **kw: MagicMock())
    detector = MagicMock()
    detector.get_model_info.return_value = {"loaded": False, "error": "fixture"}
    mgr = MultiCameraManager(db_path=str(tmp_path / "test.db"), detector=detector, auto_assign_videos=False)
    mgr.alert_manager._play_loop = Mock()
    mgr.alert_manager._stop_devices = Mock()
    mgr.settings.mute_audio = False
    mgr.telegram_alerts.enqueue = Mock()
    mgr.telegram_alerts.enqueue_suspect = Mock()
    mgr.notification_manager.enqueue_event = Mock()
    for cid in ("CAM-01", "CAM-02"):
        worker = mgr.workers[cid]
        worker.running, worker.status = True, "CONNECTED"
        worker.config.source_type = "WEBCAM"
        worker.config.telegram_enabled = True
    yield mgr
    mgr.close()


def test_overview_groups_live_alerts_and_excludes_simulation(station):
    import sqlite3
    from contextlib import closing
    db = station.event_db
    with closing(sqlite3.connect(db.db_path)) as conn, conn:
        conn.executemany("""INSERT INTO alert_logs
            (timestamp,camera_name,label,confidence,status,is_demo,incident_id,event_confirmed_at)
            VALUES ('2026-01-01 01:00:00','CAM-01',?,0.9,?,?,?,?)""", [
                ("FIRE", "UNREAD", 0, 1, "2026-01-01T02:59:00+00:00"),
                ("FIRE", "RECEIVED", 0, 1, "2026-01-01T02:59:12+00:00"),
                ("SMOKE", "ACKNOWLEDGED", 0, 3, None),
                ("DEMO FIRE", "UNREAD", 0, 4, None),
                ("FIRE", "UNREAD", 1, 5, None),
            ])
    pending, recent = db.overview_snapshot()
    assert pending == 1
    assert [(r["id"], r["sightings"]) for r in recent] == [(3, 1), (2, 2)]
    start = 1767225600 // 3600
    assert db.hourly_events(start, start + 3) == {"FIRE": [0, 0, 2], "SMOKE": [0, 1, 0]}


def detect(mgr, cid="CAM-01", level="FIRE", previous="SAFE", age=0):
    worker = mgr.workers[cid]
    worker.alert_level = level
    frame = np.zeros((96, 128, 3), dtype=np.uint8)
    result = {"alert_level": level, "should_trigger_db_alert": level == "FIRE",
              "primary_label": "SMOKE", "max_confidence": .91}
    worker._respond_to_detection(result, previous, worker._inference_generation(),
                                 time.monotonic() - age, frame, [], 10)


def test_audio_before_blocking_evidence_and_second_camera(station, monkeypatch):
    entered, unblock = threading.Event(), threading.Event()
    alarm = station.alert_manager

    def slow_image(**kwargs):
        entered.set()
        assert unblock.wait(5)
        return kwargs["frame"]

    monkeypatch.setattr("src.camera_manager.SharedFireSmokeDetector.draw_annotations", slow_image)
    try:
        with alarm.db_lock:
            detect(station)
            assert entered.wait(2)
            assert alarm.alarm_playing and list(alarm.active_sirens().values()) == ["CAM-01"]
            assert alarm.last_alarm_ms["CAM-01"] >= 0
            assert not station.telegram_alerts.enqueue.called
            detect(station, "CAM-02")
            assert set(alarm.active_sirens().values()) == {"CAM-01", "CAM-02"}
            first = next(iter(alarm.active_sirens()))
            assert first < 0 and alarm.silence_incident(first)
            assert alarm.alarm_playing
    finally:
        unblock.set()
    station.incidents.events.join()
    rows = station.event_db.query_events()
    assert len(rows) == 2 and alarm.active_sirens() == {rows[0]["id"]: "CAM-02"}
    assert station.telegram_alerts.enqueue.call_count == 2
    assert station.notification_manager.enqueue_event.call_count == 2
    assert not station.incidents.alert_error


def test_zone_saved_at_detection(station):
    station.set_camera_floors(["CAM-01"], "Tầng 2")
    original = station.workers["CAM-01"].config.zone_name
    detect(station)
    station.set_camera_floors(["CAM-01"], "Tầng 3")
    station.incidents.events.join()
    assert station.event_db.query_events()[0]["zone_name"] == original
    snapshot = station.event_db.alarm_locations(list(station.alert_manager.active_sirens()))
    assert next(iter(snapshot.values()))["detection_floor"] == "Tầng 2"
    assert station.telegram_alerts.enqueue.call_args.args[0]["detection_floor"] == "Tầng 2"
    assert station.telegram_alerts.enqueue.call_args.args[0]["camera_display_name"] == original


def test_receive_confirm_and_mute_independent(station):
    tg = station.telegram_alerts
    tg.token, tg.chat_id = "test", "fake"
    tg.enabled = tg.service_credentials_tested = True
    alarm = station.alert_manager
    detect(station)
    station.incidents.events.join()
    key = station.event_db.query_events()[0]["id"]
    assert station.incidents.detail(key)[1] is not None
    assert alarm.update_alert_action(key, "Đã tiếp nhận", status="RECEIVED", actor="mailan")
    assert alarm.alarm_playing
    assert not alarm.update_alert_action(key, "Trùng", status="RECEIVED", actor="another")
    detect(station, previous="FIRE")
    station.incidents.events.join()
    rows = station.event_db.query_events(status_filter="OPEN")
    assert len(rows) == 2 and all(r["received_by"] == "mailan" and r["status"] == "RECEIVED" for r in rows)
    station.incidents.escalate(time.time() + 70)
    assert tg.enqueue.call_count == 1
    assert alarm.update_alert_action(key, "Xác nhận cháy", status="ACKNOWLEDGED", keep_audio=True)
    assert alarm.alarm_playing and alarm.silence_incident(key)
    assert not alarm.alarm_playing and not station.event_db.query_events(status_filter="OPEN")
    assert not alarm.update_alert_action(key, "Báo giả", status="DISMISSED")
    detect(station, previous="FIRE")
    station.incidents.events.join()
    assert not alarm.alarm_playing
    alarm.begin_camera_session("CAM-01")
    detect(station)
    station.incidents.events.join()
    assert alarm.alarm_playing
    new_key = station.event_db.query_events()[0]["id"]
    assert new_key != key
    assert station.event_db.dismiss_event(new_key)
    assert not alarm.alarm_playing


def test_suspect_only_warns_once_and_no_demo_delivery(station):
    detect(station, level="SUSPECT")
    station.incidents.events.join()
    detect(station, level="SUSPECT")
    detect(station, age=300)
    station.telegram_alerts.enqueue_suspect.assert_called_once_with("CAM-01", "SMOKE")
    assert not station.alert_manager.alarm_playing and not station.event_db.query_events()
    station.workers["CAM-01"].config.source_type = "VIDEO_TEST"
    detect(station)
    station.incidents.events.join()
    assert station.event_db.query_events(include_demo=True)[0]["is_demo"] == 1
    assert not station.alert_manager.alarm_playing
    station.telegram_alerts.enqueue.assert_not_called()
    station.notification_manager.enqueue_event.assert_not_called()


def test_demo_channels_are_independent_and_limited(station):
    demo = station.event_db.demo_alerts
    tg = station.telegram_alerts
    tg.service_credentials_tested = True
    for cid in ("CAM-01", "CAM-02"):
        station.workers[cid].config.source_type = "VIDEO_TEST"
    demo.set_enabled("telegram", True)
    detect(station)
    detect(station)
    station.incidents.events.join()
    assert tg.enqueue.call_count == 1 and tg.enqueue.call_args.args[0]["is_demo"]
    assert not station.alert_manager.active_sirens()
    demo.set_enabled("siren", True)
    detect(station)
    detect(station)
    detect(station, "CAM-02")
    station.incidents.events.join()
    assert len(station.alert_manager.active_sirens()) == 2
    assert tg.enqueue.call_count == 2
    demo.last["CAM-01", "telegram"] -= 61
    detect(station)
    station.incidents.events.join()
    assert tg.enqueue.call_count == 3
    station.notification_manager.enqueue_event.assert_not_called()
    station.workers["CAM-01"].config.source_type = "WEBCAM"
    detect(station)
    station.incidents.events.join()
    demo.set_enabled("siren", False)
    assert list(station.alert_manager.active_sirens().values()) == ["CAM-01"]


def test_demo_telegram_payload_and_cancellation(station):
    from src.telegram_alerts import format_telegram_alert
    tg = station.telegram_alerts
    tg.token, tg.chat_id = "fake", "fake"
    tg.enabled = tg.service_credentials_tested = True
    event = station.event_db.record_event(None, "CAM-01", "FIRE", .97, is_demo=1)
    enqueue = type(tg).enqueue
    assert not enqueue(tg, event)
    station.event_db.demo_alerts.set_enabled("telegram", True)
    assert enqueue(tg, event)
    key, payload, attempt = tg._claim_next()
    assert "[KIỂM THỬ]" in format_telegram_alert(payload)
    assert not payload["location"]
    station.event_db.demo_alerts.set_enabled("telegram", False)
    tg._update = Mock()
    tg._read_snapshot = Mock(side_effect=AssertionError("cancel before sending"))
    tg._deliver(key, payload, attempt)
    tg._update.assert_called_once_with(key, "CANCELLED")


def test_live_priority_and_demo_photo(station, monkeypatch):
    tg = station.telegram_alerts
    tg.token, tg.chat_id = "fake", "fake"
    tg.enabled = tg.service_credentials_tested = True
    tg.max_pending = 1
    station.event_db.demo_alerts.set_enabled("telegram", True)
    enqueue = type(tg).enqueue
    for demo in (1, 0):
        event = station.event_db.record_event(None, "CAM-01", "FIRE", .97, is_demo=demo,
                                              detection_floor="Tầng 2", detection_area="Kho")
        assert enqueue(tg, event)
    assert not tg._claim_next()[1].get("is_demo")
    key, payload, attempt = tg._claim_next()
    response = MagicMock()
    response.__enter__.return_value.status = 200
    response.__enter__.return_value.read.return_value = b'{"ok":true,"result":{"message_id":7}}'
    send = Mock(return_value=response)
    monkeypatch.setattr("src.telegram_alerts.urlopen", send)
    tg._read_snapshot = Mock(return_value=b"test-photo")
    station.floor_plans.set_route("Tầng 2", "Lối A hoặc B", "Điểm C")
    tg._deliver(key, payload, attempt)
    request = send.call_args.args[0]
    assert request.full_url.endswith("/sendPhoto")
    assert b"test-photo" in request.data and "[KIỂM THỬ]".encode() in request.data
    assert all(s.encode() in request.data for s in ("Tầng 2", "Kho", "Lối A hoặc B", "Điểm C"))


def test_cancel_outdated_suspect_and_reject_demo(station, monkeypatch):
    tg = station.telegram_alerts
    tg.token, tg.chat_id = "test", "fake"
    tg.enabled = tg.service_credentials_tested = True
    send = Mock()
    monkeypatch.setattr("src.telegram_alerts.urlopen", send)
    from src.telegram_alerts import TelegramAlertDispatcher
    assert TelegramAlertDispatcher.enqueue_suspect(tg, "CAM-01", "FIRE")
    station.workers["CAM-01"].alert_level = "FIRE"
    tg._deliver(*tg._claim_next())
    send.assert_not_called()
    assert tg.equipment_history()[0][2] == "CANCELLED"


def test_muted_camera_still_records_and_notifies(station):
    station.settings.mute_audio = True
    detect(station)
    station.incidents.events.join()
    station.telegram_alerts.enqueue.assert_called_once()
    assert not station.alert_manager.active_sirens()
    assert not station.alert_manager.alarm_playing


def test_storage_failure_does_not_silence_alarm(station):
    station.event_db.record_event = Mock(side_effect=OSError("disk unavailable"))
    detect(station)
    station.incidents.events.join()
    assert station.incidents.alert_error and station.alert_manager.alarm_playing
    assert station.alert_manager.silence_incident(next(iter(station.alert_manager.active_sirens())))

