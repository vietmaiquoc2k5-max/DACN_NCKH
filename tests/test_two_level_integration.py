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
    assert service.mode == "ALERT"
    service.configure(admin, "DRILL")
    detect(station, level="SUSPECT")
    detect(station, level="SUSPECT")
    detect(station, level="SUSPECT")
    detect(station, "CAM-02", level="SUSPECT")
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
    detect(station, level="SUSPECT")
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


@pytest.mark.parametrize("level,label", [("SUSPECT", "FIRE"), ("SUSPECT", "SMOKE")])
def test_operator_only_then_automatic_broadcast(station, service, users, level, label):
    import numpy as np
    station.voice.settings = VoiceSettings(enabled=True, approved=True, auto_operational_playback=True)
    service.configure(users[0], "LIVE", b"mock-only")
    now = [service.clock()]
    service.clock = service.store.clock = lambda: now[0]
    worker = station.workers["CAM-01"]
    worker._respond_to_detection(
        dict(alert_level=level, primary_label=label, should_trigger_db_alert=level == "FIRE", max_confidence=.95),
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


@pytest.mark.parametrize("suspect_first", [False, True])
@pytest.mark.parametrize("labels", [("FIRE",), ("SMOKE",), ("FIRE", "SMOKE")])
def test_default_fire_immediate_with_latest_photo(station, service, suspect_first, labels):
    label = labels[0]
    import numpy as np
    worker = station.workers["CAM-01"]
    fixed = service.clock()
    service.clock = service.store.clock = lambda: fixed
    if suspect_first:
        detect(station, level="SUSPECT")
        station.incidents.events.join()
        pending, = service.active()
        assert pending["state"] == "PENDING" and not service.outcomes()
        fixed += 3
    worker._respond_to_detection(
        dict(alert_level="FIRE", primary_label=label, should_trigger_db_alert=not suspect_first,
             triggered_labels=list(labels) if not suspect_first else [], max_confidence=.96),
        "SUSPECT" if suspect_first else "SAFE", worker._inference_generation(),
        time.monotonic(), np.zeros((96, 128, 3), dtype=np.uint8), [], 10)
    station.incidents.events.join()
    event, = service.active()
    assert event["state"] == "ESCALATED" and event["label"] == label
    assert service.store.get(event["id"])["decision_at"] == fixed
    with closing(service.store._connect()) as db:
        assert db.execute("SELECT action FROM two_level_audit WHERE action LIKE '%VERIFIED'").fetchall()[0][0] == label + "_VERIFIED"
    if suspect_first:
        assert pending["id"] == event["id"] and pending["image_path"] != event["image_path"]
    worker._respond_to_detection(
        dict(alert_level="FIRE", primary_label=label, should_trigger_db_alert=True, max_confidence=.96),
        "FIRE", worker._inference_generation(), time.monotonic(), np.zeros((96, 128, 3), dtype=np.uint8), [], 10)
    station.incidents.events.join()
    wait(lambda: station.telegram_alerts.enqueue.called and len(station.voice.backend.starts) == 2)
    station.telegram_alerts.enqueue.assert_called_once()
    photo = station.telegram_alerts.enqueue.call_args.args[0]["image_path"]
    assert photo == event["image_path"] and Path(photo).is_file()
    assert not service.store.escalate_due()


def test_expiry_race_and_recovery(station, service, users):
    detect(station, level="SUSPECT")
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
        wait(lambda: {r["channel"]: r["status"] for r in restarted.outcomes()} ==
             {"telegram": "QUEUED", "push": "SIMULATED", "audio": "UNKNOWN"})
        station.telegram_alerts.enqueue.assert_called_once()
        assert not station.voice.backend.starts
    finally:
        restarted.close()


def test_restart_without_browser(station, service, users):
    detect(station, level="SUSPECT")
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


def test_long_siren_stops_before_voice_without_timeout():
    import os
    import threading
    from src.voice_audio import LocalAudioBackend
    if os.getenv("SDL_AUDIODRIVER") != "dummy":
        pytest.skip("Requires isolated dummy audio")
    audio = LocalAudioBackend()
    audio.initialize()
    clip = (Path(__file__).resolve().parents[1] / "alarm.wav").read_bytes()
    started = time.monotonic()
    audio.play(clip, threading.Event(), 8, lambda: None, limit_ms=5000)
    assert time.monotonic() - started < 7
    assert not audio.mixer.get_busy()


@pytest.mark.parametrize("operation,stage", [("mute", 1), ("stop_all", 2), ("button", 1), ("finish", 2),
                                             ("disable_voice", 2)])
def test_stop_interrupts_playback(station, service, users, operation, stage):
    audio = station.voice.backend
    audio.delay = .3 if stage == 2 else 5
    detect(station, level="SUSPECT")
    station.incidents.events.join()
    key = service.active()[0]["id"]
    service.decide(users[1], key, "CONFIRM")
    wait(lambda: len(audio.starts) == stage)
    if operation == "mute":
        station.alert_manager.update_config(True)
    elif operation == "disable_voice":
        station.voice.control(users[0], "configure", settings=VoiceSettings(enabled=False))
        assert station.settings.mute_audio and station.alert_manager.mute_alarm
    elif operation == "stop_all":
        station.stop_monitoring()
    elif operation == "finish":
        service.finish(users[0], key)
    else:
        service.stop_audio(users[1])
    wait(lambda: any(r["channel"] == "audio" and r["status"] == "CANCELLED" for r in service.outcomes()))
    assert len(audio.starts) == stage and not audio.playing.locked()
    wait(lambda: station.telegram_alerts.enqueue.called)


def test_stop_camera_silences_its_countdown_only(station, service, users):
    detect(station, level="SUSPECT")
    detect(station, "CAM-02", level="SUSPECT")
    station.incidents.events.join()
    first, other = service.active()
    station.stop_camera("CAM-01")
    service.decide(users[1], first["id"], "CONFIRM")
    wait(lambda: any(r["channel"] == "audio" and r["status"] == "CANCELLED" for r in service.outcomes()))
    assert not station.voice.backend.starts
    service.decide(users[1], other["id"], "CONFIRM")
    wait(lambda: len(station.voice.backend.starts) == 2)


def test_dashboard_separates_previous_sessions(station, service, users, monkeypatch):
    from streamlit.testing.v1 import AppTest
    rows = [dict(id=i, camera_name="CAM-01", state="ESCALATED", created=station.start_time-60,
                 is_demo=i > 8, detection_floor=f"Tầng {i}", detection_area="Kho",
                 label="SMOKE", confidence=.95, event_confirmed_at="2026-12-22T16:49:52+00:00",
                 escalation_source="AUTO", image_path="", mode="VIDEO" if i > 8 else "ALERT")
            for i in range(1, 35)]
    monkeypatch.setattr(service, "active", lambda: rows)
    station.workers["CAM-01"].running = False
    app = AppTest.from_string("""
import streamlit as st
from src.two_level_ui import panel
panel(st.session_state.station, st.session_state.session, st.session_state.history)
""")
    app.session_state.station = station
    app.session_state.session = users[0]
    app.session_state.history = False
    app.run()
    assert not app.exception and not app.error and not app.warning and not app.button
    assert "8 hồ sơ" in app.caption[0].value
    app.session_state.history = True
    app.run()
    assert not app.exception and len(app.selectbox[0].options) == 34
    app.selectbox[0].set_value(34).run()
    assert not app.exception and len(app.error) == 1 and "#34" in app.error[0].value
    assert not app.warning and "23:49:52" in app.text[0].value
    station.workers["CAM-01"].running = True
    rows[0]["created"] = rows[1]["created"] = station.start_time + 1
    app.session_state.history = False
    app.run()
    assert not app.exception and len(app.error) == 1 and len(app.selectbox[0].options) == 2


def test_dashboard_refresh_and_false_alarm(station, service, users):
    from streamlit.testing.v1 import AppTest
    detect(station, level="SUSPECT")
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
    detect(station, level="SUSPECT")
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
    assert "[DIỄN TẬP]" not in format_telegram_alert(payload)
    tg._deliver(delivery, payload, attempt)
    with closing(service.store._connect()) as db:
        assert db.execute("SELECT status FROM alert_deliveries").fetchone()[0] == "AMBIGUOUS"
        tg._recover_interrupted(db)
    assert tg._claim_next() is None


def test_video_audio_excludes_previous_open_video(station, service, users):
    for camera, floor in [("CAM-01", "Tầng 6"), ("CAM-02", "TẦNG 2")]:
        station.set_camera_floors([camera], floor)
        station.workers[camera].config.source_type = "VIDEO_TEST"
        detect(station, camera)
        station.incidents.events.join()
        event = next(r for r in service.active() if r["camera_name"] == camera)
        assert event["mode"] == "VIDEO"
        wait(lambda: any(r["incident"] == event["id"] and r["channel"] == "audio"
                         and r["status"] == "COMPLETED" for r in service.outcomes()))
        result = next(r for r in service.outcomes()
                      if r["incident"] == event["id"] and r["channel"] == "audio")
        assert result["detail"] == two_level_message([floor], True).text
    assert len(service.active()) == 2


def test_video_timeout_sends_one_marked_photo_and_keeps_camera_separate(station, service, users, monkeypatch):
    from unittest.mock import MagicMock
    from src.telegram_alerts import TelegramAlertDispatcher
    tg = station.telegram_alerts
    tg.enabled, tg.token, tg.chat_id = True, "fixture", "fixture"
    tg.enqueue = TelegramAlertDispatcher.enqueue.__get__(tg)
    assert tg.thread is None
    now = [service.clock()]
    service.clock = service.store.clock = lambda: now[0]
    worker = station.workers["CAM-01"]
    worker.config.source_type = "VIDEO_TEST"
    detect(station, level="SUSPECT")
    detect(station, level="SUSPECT")
    station.incidents.events.join()
    video, = service.active()
    assert video["is_demo"] and video["mode"] == "VIDEO"
    assert service.decide(users[1], video["id"], "RECEIVED") == "PENDING"
    now[0] += 9.99
    service.tick()
    assert tg._claim_next() is None and not station.voice.backend.starts
    worker.config.source_type = "WEBCAM"
    detect(station, level="SUSPECT")
    station.incidents.events.join()
    camera = next(r for r in service.active() if not r["is_demo"])
    assert camera["id"] != video["id"]
    now[0] = video["deadline"]
    wait(lambda: any(r["status"] == "QUEUED" for r in service.outcomes()))
    wait(lambda: any(r["status"] == "COMPLETED" and "diễn tập" in r["detail"] for r in service.outcomes()))
    assert service.store.get(camera["id"])["state"] == "PENDING"
    key, payload, attempt = tg._claim_next()
    assert payload["is_demo"] and payload["id"] == video["id"]
    response = MagicMock()
    response.__enter__.return_value.status = 200
    response.__enter__.return_value.read.return_value = b'{"ok":true,"result":{"message_id":7}}'
    send = Mock(return_value=response)
    monkeypatch.setattr("src.telegram_alerts.urlopen", send)
    tg._deliver(key, payload, attempt)
    request = send.call_args.args[0]
    assert request.full_url.endswith("/sendPhoto")
    assert "[DIỄN TẬP]".encode() in request.data
    assert any(r["channel"] == "telegram" and r["status"] == "DELIVERED" for r in service.outcomes())
    assert tg._claim_next() is None
    assert not station.notification_manager.enqueue_event.called
    service.decide(users[1], camera["id"], "CONFIRM")
    wait(lambda: sum(r["status"] == "COMPLETED" for r in service.outcomes()) == 2)
    assert all("diễn tập" not in r["detail"] for r in service.outcomes() if r["incident"] == camera["id"])
