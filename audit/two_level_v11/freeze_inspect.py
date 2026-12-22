"""Read-only local counts and isolated observations. No station writes or sends."""
from pathlib import Path
import sys
import sqlite3
from contextlib import closing
from unittest.mock import Mock
import time

root = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(root), str(root / "tests")]
with closing(sqlite3.connect("file:alerts.db?mode=ro", uri=True)) as db:
    db.execute("BEGIN")
    print("quick_check", db.execute("PRAGMA quick_check").fetchall())
    for sql in (
        "SELECT mode,closed IS NULL,count(*) FROM fw_cases GROUP BY 1,2",
        """SELECT o.channel,coalesce(t.status,o.status),count(*) FROM fw_outbox o
           LEFT JOIN alert_deliveries t ON t.channel='telegram' AND o.channel='telegram'
           AND t.event_id=o.incident GROUP BY 1,2""",
        "SELECT channel,status,count(*) FROM alert_deliveries GROUP BY 1,2",
    ):
        print(sql, db.execute(sql).fetchall())

import numpy as np
import tempfile
import pytest
from test_alarm_response import station, detect
from src.voice_audio import MockAudioBackend
from test_voice_v1 import wait
with tempfile.TemporaryDirectory() as tmp, pytest.MonkeyPatch.context() as mp:
    fixture = station.__wrapped__(Path(tmp), mp)
    mgr = next(fixture)
    try:
        service = mgr.incidents.two_level = mgr.two_level
        mgr.voice.backend = MockAudioBackend()
        mgr.alert_manager.operator_tone = Mock()
        mgr.web_accounts = Mock()
        mgr.web_accounts.role.return_value = "admin"
        mp.setattr("src.incident_monitor.save_clip", lambda *args: None)
        print("default mode", service.mode)
        def fire(cid):
            worker = mgr.workers[cid]
            worker.alert_level = "FIRE"
            worker._respond_to_detection(
                dict(alert_level="FIRE", primary_label="FIRE", should_trigger_db_alert=True,
                     max_confidence=.96), "FIRE", worker._inference_generation(),
                time.monotonic(), np.zeros((96,128,3), dtype=np.uint8), [], 10)
            mgr.incidents.events.join()
            assert not mgr.incidents.alert_error
        mgr.workers["CAM-01"].config.floor = "Floor A"
        mgr.workers["CAM-02"].config.floor = "Floor B"
        detect(mgr)
        mgr.incidents.events.join()
        key = service.active()[0]["id"]
        service.decide(("test",), key, "FALSE_ALARM", "fixture")
        fire("CAM-01")
        print("same session smoke dismissed then verified fire", service.store.get(key)["state"],
              "active", [(row["state"],row["label"]) for row in service.active()])
        mgr.alert_manager.begin_camera_session("CAM-01")
        fire("CAM-01")
        wait(lambda: mgr.telegram_alerts.enqueue.called)
        mgr.workers["CAM-01"].running = False
        mgr.start_time = service.clock()
        mgr.telegram_alerts.enqueue.reset_mock()
        fire("CAM-02")
        wait(lambda: mgr.telegram_alerts.enqueue.called)
        print("new session B only running, mock Telegram summary",
              mgr.telegram_alerts.enqueue.call_args.args[0]["building_summary"])
    finally:
        next(fixture, None)
