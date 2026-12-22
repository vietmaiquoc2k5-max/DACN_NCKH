"""Engineering fixtures only. No T5, camera, network or real speaker required."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import shutil
import socket
import sqlite3
import threading
import time
from unittest.mock import Mock

import pytest

from src.config import VoiceSettings
from src.multi_floor_incident import Building, Camera, DEMO, REAL
from src.telegram_alerts import format_telegram_alert
from src.voice_audio import DIRECTORY, prepare
from src.voice_dispatcher import MockAudioBackend, VoiceDispatcher
from src.voice_policy import WORDS, announcement
from src.web_access import Accounts
from test_alarm_response import detect, station

ROOT = Path(__file__).resolve().parents[1]


def event(i, demo=True):
    return dict(id=i, incident_id=i, camera_name=f"CAM-{i:02d}", detection_floor=f"Tầng {(i-1)//3+1}",
                detection_area=f"Zone {i}", is_demo=int(demo), status="UNREAD", label="SMOKE")


def wait(check):
    deadline = time.monotonic() + 6
    while not check():
        assert time.monotonic() < deadline
        time.sleep(.02)


@pytest.fixture
def voice(station):
    v = station.voice
    assert v.ready
    v.enable_fixture(MockAudioBackend())
    return v


@pytest.fixture
def users(station):
    store = station.web_accounts = Accounts(station.event_db.db_path)
    import secrets
    phrase = secrets.token_hex(12)
    store.save(None, True, "admin", phrase, "admin")
    owner = store.login("admin", phrase)
    store.save(owner, True, "manager", phrase, "manager")
    return owner, store.login("manager", phrase)


@pytest.mark.parametrize("ids,count", [([2], 1), ([2, 8], 2), ([2, 4, 9], 3), ([1, 2, 3], 1)])
def test_tc01_04_11_single_multi_and_same_floor(ids, count):
    b = Building()
    for key in ids:
        snap = b.add(event(key))
    assert snap.ids == tuple(ids) and snap.revision == len(ids)
    assert len(snap.confirmed) == count and snap.select(REAL).ids == ()


def test_tc05_06_07_12_out_of_order():
    b = Building()
    b.transition(3, "DISMISSED")
    assert b.add(event(3)) is None
    first = b.add(event(8))
    assert not b.add(event(8))
    b.add(event(1))
    b.transition(8, "ACKNOWLEDGED")
    b.transition(8, "RECEIVED")
    assert b.snapshot().cases[1].state == "HUMAN_CONFIRMED"
    b.transition(8, "CLOSED")
    assert not b.add(event(8)) and b.snapshot().ids == (1,)
    assert first.ids == (8,) and first.cases[0].state == "AI_CONFIRMED"


def test_tc08_09_10_unknown_offline_stale(voice):
    voice.observe(dict(event(1), detection_floor=""), time.monotonic() - 40)
    snap = voice.snapshot()
    assert snap.unlocated == (1,) and not snap.confirmed and not voice.thread
    assert replace(snap, timestamp=time.time()-11).status == "STALE"
    cam = dict(cam_id="CAM-01", floor="Tầng 2", name="room", source_type=DEMO, is_connected=False)
    offline = voice.building.snapshot([Camera.read(cam)])
    assert offline.offline == ("CAM-01",) and offline.unknown == {"Tầng 2"} and offline.ids == (1,)
    assert Camera.read(dict(cam, is_connected=True, last_successful_inference_age_seconds=11)).state == "STALE"


def test_tc13_move_during_persistence(station, monkeypatch):
    ready, release = threading.Event(), threading.Event()
    original = station.event_db.record_event

    def save(*args, **kwargs):
        ready.set()
        assert release.wait(4)
        return original(*args, **kwargs)

    monkeypatch.setattr(station.event_db, "record_event", save)
    station.set_camera_floors(["CAM-01"], "Tầng 1")
    detect(station)
    assert ready.wait(3)
    station.set_camera_floors(["CAM-01"], "Tầng 2")
    release.set()
    detect(station)
    wait(lambda: len(station.voice.building.snapshot().ids) == 2)
    assert station.voice.building.snapshot().confirmed == ("Tầng 1", "Tầng 2")


def test_tc14_15_35_preemption_and_siren(voice, station):
    voice.backend.delay = .6
    voice.observe(event(2), time.monotonic())
    wait(lambda: voice.backend.starts)
    alarm = station.alert_manager
    alarm.trigger_live("CAM-01", "FIRE")
    voice.observe(event(4, False), time.monotonic())
    wait(lambda: len(voice.backend.starts) == 2)
    assert not alarm.alarm_playing and alarm.active_sirens()
    wait(lambda: not voice.current and alarm.alarm_playing)
    rows = voice.store.history()
    assert [r["status"] for r in rows] == ["COMPLETED", "PREEMPTED"]
    assert rows[1]["ended"] <= rows[0]["started"]
    assert voice.building.snapshot().ids == (2, 4)


def test_tc16_30_37_burst(voice):
    with ThreadPoolExecutor(9) as pool:
        list(pool.map(lambda i: voice.observe(event(i), time.monotonic()), list(range(1, 10))*2))
    thread = voice.thread
    wait(lambda: voice.current is None and not voice.depth())
    for _ in range(10):
        assert len(voice.snapshot().ids) == 9 and voice.thread is thread
    rows = voice.store.history(status="COMPLETED")
    assert len(rows) == len(voice.backend.starts) == 1
    assert json.loads(rows[0]["incident_ids"]) == list(range(1, 10))
    assert rows[0]["kind"] == "B"


def test_tc17_queue_limit(voice):
    voice.settings = replace(voice.settings, queue_capacity=1)
    with voice.condition:
        view = voice.building.snapshot()
        assert voice._schedule(view, DEMO, (), 6, "operator", "admin", "test") == "QUEUED"
        assert voice._schedule(view, DEMO, (), 6, "operator", "admin", "preview") == "QUEUE_FULL"
        assert voice.depth() == 1


def test_tc18_timeout():
    with pytest.raises(TimeoutError):
        MockAudioBackend(.1).play(b"", threading.Event(), .01, lambda: None)


def test_tc19_20_21_missing_corrupt_modified(tmp_path):
    shutil.copy(DIRECTORY / "manifest.json", tmp_path)
    with pytest.raises(FileNotFoundError):
        prepare(["test_audio"], tmp_path)
    for raw in (b"not a WAV", (DIRECTORY / "floor_01.wav").read_bytes()):
        (tmp_path / "test_audio.wav").write_bytes(raw)
        with pytest.raises(ValueError, match="ASSET_HASH"):
            prepare(["test_audio"], tmp_path)


def test_tc22_44_device_failure(voice, station):
    voice.backend.initialize = Mock(side_effect=OSError())
    detect(station)
    wait(lambda: voice.store.history(status="FAILED"))
    detect(station, "CAM-02")
    wait(lambda: len(voice.building.snapshot().ids) == 2)
    wait(lambda: station.telegram_alerts.enqueue.call_count >= 2)
    assert voice.thread.is_alive() and not voice.backend.starts


def test_tc23_no_network(monkeypatch, voice):
    monkeypatch.setattr(socket, "socket", Mock(side_effect=AssertionError("network")))
    assert prepare(tuple(WORDS)).startswith(b"RIFF")
    voice.observe(event(2), time.monotonic())
    wait(lambda: voice.store.history(status="COMPLETED"))


def test_tc24_25_32_migration_restart(station):
    station.event_db.record_event(None, "CAM-02", "SMOKE", .9, detection_floor="Tầng 1")
    store = station.voice.store
    assert store.restore() == store.restore()
    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(lambda _: store.history(), range(12)))
    assert not any(rows)
    restarted = VoiceDispatcher(station)
    assert restarted.building.snapshot().confirmed == ("Tầng 1",) and not restarted.thread
    restarted.close()


def test_tc26_db_fault(voice, monkeypatch):
    monkeypatch.setattr(voice.store, "save", Mock(side_effect=sqlite3.OperationalError()))
    voice.observe(event(1), time.monotonic())
    wait(lambda: voice.db_error and not voice.current)
    assert not voice.store.history() and voice.backend.starts


def test_tc27_28_29_45_access(users, voice, station):
    owner, manager = users
    for invalid in (None, ("admin", 1, time.time()+3600), (*owner[:3], "forged"), manager):
        with pytest.raises(PermissionError):
            voice.control(invalid, "configure", settings=VoiceSettings())
    voice.control(owner, "configure", settings=VoiceSettings(True, True, False, True))
    assert voice.control(manager, "stop") == "STOPPED"
    assert voice.control(owner, "test") == "QUEUED"
    wait(lambda: voice.store.history(status="COMPLETED"))
    assert voice.store.history()[0]["actor"] == "admin"
    station.web_accounts.logout(owner)
    with pytest.raises(PermissionError):
        voice.control(owner, "test")
    assert any(a[2] == "voice.denied" for a in station.web_accounts.history())


def test_tc31_33_refresh_and_close(voice, station):
    workers = dict(station.workers)
    voice.observe(event(2), time.monotonic())
    for _ in range(5):
        voice.status()
        voice.snapshot()
    assert workers == station.workers
    voice.close()
    assert not voice.thread.is_alive() and voice.depth() == 0


def test_tc34_multi_caption(voice):
    items = [event(2), event(8), event(4, False)]
    for item in items:
        voice.observe(item, time.monotonic())
    assert "Tầng 1, Tầng 3" in format_telegram_alert(items[1])
    assert "Diễn tập" not in format_telegram_alert(items[2])
    assert len(format_telegram_alert(items[1], 60)) <= 60


def test_tc36_40_41_42_policy(voice, station):
    station.floor_plans.set_route("Tầng 1", "Hướng dẫn thử nghiệm", "Điểm tập trung")
    assert station.floor_plans.route("Tầng 1")
    assert announcement(REAL, ["Tầng 1"]).kind == "C"
    assert announcement(DEMO, ["Tầng 1", "Tầng 3"]).kind == "B"
    assert announcement(REAL, ["Tầng 1", "Tầng 3"]).kind == "D"
    assert announcement(REAL, ["Tầng 1"], True).kind == "E"
    assert announcement(REAL, ["Tầng 12"]).kind == "GENERAL"
    assert "tầng trệt" in announcement(REAL, ["Tầng trệt"]).text
    for unsafe in ("đã an toàn", "hết cháy", "rẽ trái", "hướng dẫn thử nghiệm", "quay lại"):
        assert unsafe not in " ".join(WORDS.values()).casefold()
    voice.observe(event(1), time.monotonic())
    voice.transition(1, "DISMISSED")
    assert not voice.depth() and not voice.building.snapshot().ids


def test_tc38_39_scientific_artifacts():
    gate = json.loads((ROOT / "deliverables/week8/validation/FINAL_RELEASE_GATE.json").read_text("utf8"))
    assert gate["verdicts"]["scientific_acceptance"] == "BLOCKED"
    assert '"phase_3_eligible": false' in json.dumps(gate)
    op = ROOT / "configs/runtime/week7_baseline_provisional.json"
    assert hashlib.sha256(op.read_bytes()).hexdigest() == "96bf7adf55e924f0b589a9a438d48c84f09b5e58de19cedc46ed5459f9d680c2"


def test_tc43_off(station):
    voice = station.voice
    voice.observe(event(1, False), time.monotonic())
    assert not voice.settings.enabled and not voice.thread and not voice.depth()
    for changes in (dict(queue_capacity=0), dict(debounce_ms=501), dict(auto_operational_playback=True)):
        with pytest.raises(ValueError):
            VoiceSettings(**changes)


def test_archive_does_not_erase_other_cases(station, users):
    owner, _ = users
    for cid in ("CAM-01", "CAM-02"):
        detect(station, cid)
    v = station.voice
    wait(lambda: len(v.building.snapshot().ids) == 2)
    first, second = v.building.snapshot().ids
    with pytest.raises(ValueError):
        v.control(owner, "finish", case=first)
    assert station.event_db.confirm_event(first)
    assert v.building.snapshot().cases[0].state == "HUMAN_CONFIRMED"
    assert v.control(owner, "finish", case=first) == "CLOSED"
    assert v.building.snapshot().ids == (second,)
    assert [row["id"] for row in v.store.restore()] == [second]


def test_closure_requeues_remaining_incident(voice):
    with voice.condition:
        voice.observe(event(2), time.monotonic())
        voice.observe(event(8), time.monotonic())
        voice.transition(8, "DISMISSED")
    wait(lambda: voice.store.history(status="COMPLETED"))
    assert voice.store.history(incident_ids=2, status="COMPLETED")[0]["kind"] == "A"
    assert not voice.store.history(incident_ids=8, status="COMPLETED")


def test_manual_drill_stop_and_override(voice, users, station):
    owner, manager = users
    station.set_camera_floors(["CAM-01"], "Tầng 2")
    voice.control(owner, "configure", settings=VoiceSettings(True, True, True, True))
    voice.backend.delay = .4
    assert voice.control(owner, "start", floors=["Tầng 2"]) == "QUEUED"
    wait(lambda: voice.backend.starts)
    voice.observe(event(4, False), time.monotonic())
    assert voice.control(manager, "stop") == "STOPPED"
    with pytest.raises(PermissionError):
        voice.control(manager, "override")
    with pytest.raises(ValueError):
        voice.control(owner, "test")
    assert voice.control(owner, "override") == "QUEUED"
    wait(lambda: voice.store.history(status="COMPLETED", mode=REAL))
    assert voice.store.history(status="COMPLETED")[0]["priority"] == 0
    assert voice.control(manager, "manual") == "COOLDOWN"


def test_policy_scopes_stale_history_and_rejects_free_text(voice):
    voice.building.add(event(1))
    voice.observe(event(8), time.monotonic())
    wait(lambda: voice.store.history(status="COMPLETED"))
    assert voice.store.history()[0]["incident_ids"] == "[8]"
    with pytest.raises(ValueError):
        announcement(DEMO, ("anything",), action="preview")
    for key in "ABCDEFG":
        assert announcement(DEMO, (key,), action="preview").text.startswith(WORDS["demo_intro"])


def test_selected_voice_and_approved_sentence():
    meta = json.loads((DIRECTORY / "manifest.json").read_bytes())
    assert meta["voice"] == "Mỹ Duyên" and meta["approval"] == "PENDING"
    assert hashlib.sha256(prepare(("test_audio",))).hexdigest() == (
        "4c00b659d4114dab2f0dbc97dd54995717e6428822ffcea41f5da1fc467fa25e")
    for key in WORDS:
        assert .1 <= meta["files"][key]["seconds"] <= 20


def test_history_filters_and_policy_update(voice):
    voice.backend.delay = .4
    voice.settings = replace(voice.settings, cooldown_seconds=1)
    voice.observe(event(2, False), time.monotonic())
    wait(lambda: voice.current and voice.current.started)
    voice.observe(event(8, False), time.monotonic())
    wait(lambda: len(voice.store.history(status="COMPLETED")) == 2)
    rows = voice.store.history(actor="system", mode=REAL, floors="Tầng 3", kind="F", incident_ids=8)
    assert len(rows) == 1 and rows[0]["priority"] == 2
    assert not voice.store.history(page=1)
    assert not voice.store.history(since=time.time()+60)
    assert not voice.store.history(actor="' OR 1=1 --")


def test_live_siren_before_voice_and_video_is_silent(station, voice):
    station.set_camera_floors(["CAM-01"], "Tầng 7")
    worker = station.workers["CAM-02"]
    worker.config.source_type = DEMO
    detect(station, "CAM-02")
    station.incidents.events.join()
    assert not voice.thread and not station.alert_manager.active_sirens()
    start = time.monotonic()
    detect(station)
    station.incidents.events.join()
    assert station.alert_manager.active_sirens() and voice.depth() == 1
    assert not voice.backend.starts
    wait(lambda: voice.store.history(status="COMPLETED"))
    assert time.monotonic() - start >= 5
    assert not station.alert_manager.active_sirens()
    row = voice.store.history()[0]
    assert row["mode"] == REAL and "tầng bảy" in row["content"]
    assert "Không sử dụng thang máy" in row["content"] and "thang bộ" in row["content"]
    assert "diễn tập" not in row["content"]
    assert station.telegram_alerts.enqueue.call_count == 1


def test_old_video_events_stay_in_history(station):
    saved = station.event_db.record_event(None, "CAM-03", "FIRE", .92, is_demo=1)
    assert not station.voice.store.restore()
    assert station.event_db.query_events(limit=1, demo_only=True)[0]["id"] == saved["id"]


def test_admin_preview_required_before_arming(station, users):
    owner, limited = users
    v = station.voice
    v.backend = MockAudioBackend()
    settings = VoiceSettings(enabled=True, approved=True, auto_operational_playback=True)
    with pytest.raises(ValueError):
        v.control(owner, "configure", settings=settings)
    with pytest.raises(PermissionError):
        v.control(limited, "preview", floors=("Tầng 9",))
    assert v.control(owner, "preview", floors=("Tầng 9",)) == "QUEUED"
    wait(lambda: v.store.history(status="COMPLETED", kind="PREVIEW"))
    content = v.store.history()[0]["content"]
    assert content.startswith(WORDS["test_audio"]) and "tầng chín" in content
    assert not v.settings.enabled
    assert v.control(owner, "configure", settings=settings) == "CONFIGURED"
    assert v.settings.auto_operational_playback


def test_alert_without_approved_route_keeps_floor_and_gps(station):
    from src.voice_policy import live_message
    plan = station.floor_plans
    with sqlite3.connect(plan.db_path) as db:
        db.execute("INSERT INTO evacuation_routes VALUES ('Tầng 1','placeholder','X',CURRENT_TIMESTAMP)")
    assert not plan.route("Tầng 1")
    assert plan.route("Tầng 1", for_review=True)["directions"] == "placeholder"
    text = format_telegram_alert(dict(event(1, False), location=dict(
        latitude=10.1, longitude=106.2, address="X"*1500), timestamp="2026-01-01"))
    for value in ("Tầng 1", "Zone 1", "CAM-01", "2026-01-01", "maps?q=10.100000,106.200000"):
        assert value in text
    assert len(text) <= 1024 and "placeholder" not in text
    for floor in [f"Tầng {i}" for i in range(1, 11)] + ["Nhà xe"]:
        msg = live_message((floor,))
        assert msg.kind == "C" and "Không sử dụng thang máy" in msg.text
        assert prepare(msg.parts).startswith(b"RIFF")
    assert "Chưa xác định" in live_message(()).text
