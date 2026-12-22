"""Use production station persistence, simulated frames and isolated output devices."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
import time
from unittest.mock import Mock

import pytest

from src.config import VoiceSettings
from src.two_level import StationClock, TwoLevel
from src.voice_audio import MockAudioBackend, prepare
from src.voice_policy import two_level_message
from test_alarm_response import detect, station
from test_voice_v1 import users, wait


@pytest.fixture
def service(station, users):
    station.incidents.two_level = station.two_level
    station.alert_manager.operator_tone = Mock()
    station.voice.backend = MockAudioBackend()
    return station.two_level


def test_drill_gates_all_paths_and_receipt(station, service, users):
    admin, operator = users
    assert service.mode == "DRILL"
    detect(station, level="SUSPECT")
    detect(station)
    detect(station)
    detect(station, "CAM-02")
    station.incidents.events.join()
    rows = service.active()
    assert len(rows) == 2
    first, other = [r["id"] for r in rows]
    assert Path(rows[0]["image_path"]).is_file()
    assert station.alert_manager.operator_tone.called
    assert not station.telegram_alerts.enqueue_suspect.called
    assert not station.telegram_alerts.enqueue.called and not station.notification_manager.enqueue_event.called
    assert not station.alert_manager.active_sirens() and not station.voice.backend.starts
    assert not station.alert_manager.update_alert_action(first)
    assert not station.alert_manager.acknowledge_all_pending()
    assert station.incidents.detail(first)[1] is None
    assert service.decide(operator, first, "RECEIVED") == "PENDING"
    assert service.store.get(first)["deadline"] == rows[0]["deadline"]
    with pytest.raises(ValueError):
        service.decide(operator, other, "FALSE_ALARM", "  ")
    service.decide(operator, other, "FALSE_ALARM", "reflection")
    assert service.store.get(other)["decision_by"] == operator[0]
    assert service.decide(operator, first, "CONFIRM") == "ESCALATED"
    wait(lambda: len(station.voice.backend.starts) == 2)
    assert len(service.active()) == 1 and service.active()[0]["status"] == "ACKNOWLEDGED"
    assert not station.voice.store.restore()
    assert not station.telegram_alerts.enqueue.called and not station.notification_manager.enqueue_event.called


def test_access_and_live_mock(station, service, users):
    admin, operator = users
    with pytest.raises(PermissionError):
        service.configure(operator, "LIVE", "fixture")
    with pytest.raises(PermissionError):
        service.configure(admin, "LIVE", "fixture")
    station.voice.settings = VoiceSettings(enabled=True, approved=True, auto_operational_playback=True)
    with pytest.raises(PermissionError):
        service.configure(admin, "LIVE")
    service.configure(admin, "LIVE", b"mock-only")
    detect(station)
    station.incidents.events.join()
    key = service.active()[0]["id"]
    with pytest.raises(PermissionError):
        service.decide(None, key, "CONFIRM")
    assert not service.outcomes()
    service.decide(operator, key, "CONFIRM")
    service.decide(admin, key, "CONFIRM")
    wait(lambda: station.notification_manager.enqueue_event.called and station.telegram_alerts.enqueue.called)
    assert station.telegram_alerts.enqueue.call_count == station.notification_manager.enqueue_event.call_count == 1
    assert station.telegram_alerts.enqueue.call_args.args[0]["escalation_source"] == "HUMAN"
    with pytest.raises(PermissionError):
        service.finish(operator, key)
    service.finish(admin, key)
    assert not service.active()


@pytest.mark.parametrize("label", ["FIRE", "SMOKE"])
def test_operator_only_then_automatic_broadcast(station, service, users, label):
    import numpy as np
    station.voice.settings = VoiceSettings(enabled=True, approved=True, auto_operational_playback=True)
    service.configure(users[0], "LIVE", b"mock-only")
    now = [service.clock()]
    service.clock = service.store.clock = lambda: now[0]
    worker = station.workers["CAM-01"]
    worker._respond_to_detection(
        dict(alert_level="FIRE", primary_label=label, should_trigger_db_alert=True, max_confidence=.95),
        "SAFE", worker._inference_generation(), time.monotonic(), np.zeros((96, 128, 3), dtype=np.uint8), [], 10)
    station.incidents.events.join()
    wait(lambda: station.alert_manager.operator_tone.called)
    row = service.active()[0]
    assert row["label"] == label and row["deadline"] == now[0] + 10
    now[0] += 9.99
    service.tick()
    assert not service.outcomes() and not station.voice.backend.starts
    assert not station.telegram_alerts.enqueue.called and not station.notification_manager.enqueue_event.called
    now[0] = row["deadline"]
    wait(lambda: len(station.voice.backend.starts) == 2 and station.telegram_alerts.enqueue.called
         and station.notification_manager.enqueue_event.called)
    assert station.telegram_alerts.enqueue.call_args.args[0]["escalation_source"] == "AUTO"


def test_expiry_race_and_recovery(station, service, users):
    detect(station)
    station.incidents.events.join()
    service.close()
    row = service.active()[0]
    key = row["id"]
    service.store.clock = lambda: row["deadline"]
    with ThreadPoolExecutor(3) as pool:
        futures = [pool.submit(service.decide, users[1], key, action, "reason")
                   for action in ("CONFIRM", "FALSE_ALARM")]
        futures.append(pool.submit(service.store.escalate_due))
        for f in futures:
            f.result()
    assert service.store.get(key)["escalation_source"] == "AUTO"
    with closing(service.store._connect()) as db:
        assert db.execute("SELECT count(*) FROM two_level_audit WHERE action LIKE 'ESCALATED_%'").fetchone()[0] == 1
        assert db.execute("SELECT count(*) FROM fw_outbox WHERE status='READY'").fetchone()[0] == 3
        db.execute("UPDATE fw_outbox SET status='SENDING' WHERE channel='audio'")
    restarted = TwoLevel(station)
    try:
        wait(lambda: sorted(r["status"] for r in restarted.outcomes()) == ["SIMULATED","SIMULATED","UNKNOWN"])
        assert not station.voice.backend.starts
    finally:
        restarted.close()


def test_restart_without_browser(station, service, users):
    detect(station)
    station.incidents.events.join()
    service.close()
    row = service.active()[0]
    service.decide(users[1], row["id"], "RECEIVED")
    restarted = TwoLevel(station)
    try:
        assert restarted.active()[0]["deadline"] == row["deadline"]
        while restarted.clock() < row["deadline"]:
            assert not station.voice.backend.starts
            time.sleep(.025)
        wait(lambda: len(station.voice.backend.starts) == 2)
        result = restarted.store.get(row["id"])
        assert result["escalation_source"] == "AUTO"
        assert 0 <= result["decision_at"]-row["deadline"] < 1
    finally:
        restarted.close()


def test_station_clock_survives_wall_clock_jump(monkeypatch):
    monkeypatch.setattr(time, "time", lambda: 1234)
    monkeypatch.setattr(time, "monotonic", lambda: 10)
    clock = StationClock()
    for jump in (-3600, 3600):
        monkeypatch.setattr(time, "time", lambda: 1234+jump)
        monkeypatch.setattr(time, "monotonic", lambda: 19)
        assert clock() == 1243


def test_v11_pcm_and_floor_list():
    single = two_level_message(["Tầng 1", "Tầng 1"])
    multi = two_level_message(["Tầng 1", "Tầng 2", "Tầng 3", None])
    assert "tại tầng một. Đề nghị mọi người" in single.text
    assert "tại các tầng một tầng hai và tầng ba" in multi.text
    assert "chưa xác định được tầng" in multi.text
    assert "Không đi vào khu vực có khói hoặc lửa." in multi.text
    assert "Chưa xác định được tầng" in two_level_message([""]).text
    for msg in (single, multi):
        assert prepare(msg.parts).startswith(b"RIFF")
        assert "cầu thang" not in msg.text


def test_dashboard_refresh_and_false_alarm(station, service, users):
    from streamlit.testing.v1 import AppTest
    detect(station)
    station.incidents.events.join()
    row = service.active()[0]
    app = AppTest.from_string("""
import streamlit as st
from src.two_level_ui import panel
panel(st.session_state.station, st.session_state.session)
""")
    app.session_state.station = station
    app.session_state.session = users[1]
    app.run()
    assert not app.exception and "CẤP 1" in app.warning[0].value
    assert len(app.button) == 3
    app.run()
    assert service.active()[0]["deadline"] == row["deadline"]
    app.text_input[0].input("reflection")
    app.button[2].click().run()
    assert not app.exception
    assert not service.active()


def test_real_queues_isolated_from_network(station, service, users, monkeypatch):
    from src.notifications import NotificationManager
    from src.telegram_alerts import TelegramAlertDispatcher, format_telegram_alert
    tg = station.telegram_alerts
    tg.enabled, tg.token, tg.chat_id = True, "fixture", "fixture"
    assert tg.thread is None
    push = station.notification_manager
    push.enabled = push.webpush.configured = True
    tg.enqueue = TelegramAlertDispatcher.enqueue.__get__(tg)
    push.enqueue_event = NotificationManager.enqueue_event.__get__(push)
    station.voice.settings = VoiceSettings(enabled=True, approved=True, auto_operational_playback=True)
    service.configure(users[0], "LIVE", b"mock-only")
    detect(station)
    station.incidents.events.join()
    row = service.active()[0]
    service.decide(users[1], row["id"], "CONFIRM")
    wait(lambda: sum(r["detail"] == "handoff" for r in service.outcomes()) == 2)
    for channel in ("push", "telegram"):
        service.send([dict(service.active()[0], channel=channel)])
    with closing(service.store._connect()) as db:
        assert db.execute("SELECT count(*) FROM notification_jobs").fetchone()[0] == 1
        assert db.execute("SELECT count(*) FROM alert_deliveries").fetchone()[0] == 1
    tg.retry_ambiguous = True
    monkeypatch.setattr("src.telegram_alerts.urlopen", Mock(side_effect=TimeoutError()))
    delivery, payload, attempt = tg._claim_next()
    assert "Người trực xác nhận cháy" in format_telegram_alert(payload)
    tg._deliver(delivery, payload, attempt)
    with closing(service.store._connect()) as db:
        assert db.execute("SELECT status FROM alert_deliveries").fetchone()[0] == "AMBIGUOUS"
        tg._recover_interrupted(db)
    assert tg._claim_next() is None
