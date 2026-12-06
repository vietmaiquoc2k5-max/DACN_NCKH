"""Tests for Telegram receipt collection, strict timing verification, and DB compatibility."""

from __future__ import annotations

import hashlib
import json
import logging
import sqlite3
import time
from io import BytesIO
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pytest

from scripts.collect_telegram_receipt import collect_receipt_from_db
from scripts.verify_telegram_receipt import verify_receipt
from src.telegram_alerts import TelegramAlertDispatcher


def _create_base_db(db_path: Path, *, legacy_schema: bool = False) -> None:
    """Create a temporary SQLite database with alert_logs and optional legacy alert_deliveries."""
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """CREATE TABLE alert_logs(
                id INTEGER PRIMARY KEY, timestamp TEXT, camera_name TEXT, label TEXT,
                confidence REAL, alert_level TEXT, image_path TEXT, status TEXT,
                event_confirmed_at TEXT)"""
        )
        if legacy_schema:
            conn.execute(
                """CREATE TABLE alert_deliveries(
                    delivery_id TEXT PRIMARY KEY,
                    event_id INTEGER NOT NULL REFERENCES alert_logs(id),
                    channel TEXT NOT NULL,
                    status TEXT NOT NULL,
                    queued_at TEXT NOT NULL,
                    event_confirmed_at TEXT,
                    attempt_started_at TEXT,
                    telegram_acknowledged_at TEXT,
                    next_attempt_at TEXT,
                    attempt_count INTEGER NOT NULL DEFAULT 0,
                    payload_json TEXT NOT NULL DEFAULT '{}',
                    error_category TEXT,
                    error_message TEXT,
                    UNIQUE(event_id, channel))"""
            )


def _insert_event(
    db_path: Path,
    *,
    event_id: int = 1,
    camera_id: str = "CAM-01",
    confirmed_at: str = "2026-12-05T10:00:00+00:00",
    with_snapshot: bool = True,
) -> dict[str, Any]:
    """Insert one confirmed event row and optional JPEG snapshot."""
    image_path = db_path.parent / f"snap-{event_id}.jpg"
    if with_snapshot:
        ok, encoded = cv2.imencode(".jpg", np.zeros((16, 16, 3), dtype=np.uint8))
        assert ok
        image_path.write_bytes(encoded.tobytes())
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "INSERT INTO alert_logs VALUES(?,?,?,?,?,?,?,?,?)",
            (event_id, confirmed_at, camera_id, "FIRE", 0.92, "FIRE", str(image_path), "UNREAD", confirmed_at),
        )
    return {
        "id": event_id,
        "timestamp": confirmed_at,
        "event_confirmed_at": confirmed_at,
        "camera_name": camera_id,
        "label": "FIRE",
        "confidence": 0.92,
        "alert_level": "FIRE",
        "image_path": str(image_path),
        "status": "UNREAD",
    }


def _valid_receipt(tmp_path: Path, **overrides: Any) -> dict[str, Any]:
    """Build a valid PASS receipt backed by a real temporary evidence file."""
    evidence_file = tmp_path / "phone_evidence.png"
    evidence_file.write_bytes(b"redacted-phone-screenshot-bytes")
    evidence_sha = hashlib.sha256(evidence_file.read_bytes()).hexdigest()
    receipt: dict[str, Any] = {
        "schema_version": "1.0.0",
        "run_id": "trial-001",
        "source_sha": "0a48dfcc0de9be0fe2d359bac523d34aa6a2cc4e",
        "checkpoint_sha256": "b91633799ceb052c814b4f8b77a37efc9a40f002d528df97d74463585fa4f28f",
        "camera_id": "CAM-01",
        "event_id": 1,
        "delivery_id": "deliv-001",
        "delivery_status": "DELIVERED",
        "event_label": "FIRE",
        "event_origin": "APPROVED_VIDEO_PLAYBACK",
        "confirmed_timestamp_utc": "2026-12-05T10:00:00+00:00",
        "queued_timestamp_utc": "2026-12-05T10:00:00.100000+00:00",
        "attempt_started_timestamp_utc": "2026-12-05T10:00:00.200000+00:00",
        "telegram_acknowledged_timestamp_utc": "2026-12-05T10:00:01.000000+00:00",
        "phone_received_timestamp_utc": "2026-12-05T10:00:03.000000+00:00",
        "telegram_message_id": 42,
        "delivery_method": "sendPhoto",
        "photo_received": True,
        "photo_evidence_path": str(evidence_file),
        "photo_evidence_sha256": evidence_sha,
        "recording_evidence_sha256": None,
        "timestamp_evidence_source": "external_synced_camera",
        "clock_offset_ms": 10.0,
        "timing_uncertainty_ms": 100.0,
        "queue_latency_s": 0.1,
        "api_latency_s": 0.8,
        "phone_delivery_latency_s": 3.0,
        "phone_delivery_latency_upper_bound_s": 3.1,
        "reviewer_confirmation": True,
        "evidence_status": "VERIFIED",
        "acceptance_status": "PASS",
    }
    receipt.update(overrides)
    return receipt


def test_01_valid_receipt_passes(tmp_path: Path) -> None:
    res = verify_receipt(_valid_receipt(tmp_path))
    assert res.valid_structure is True
    assert res.acceptance_status == "PASS"


def test_02_exact_five_seconds_zero_uncertainty_passes(tmp_path: Path) -> None:
    res = verify_receipt(
        _valid_receipt(
            tmp_path,
            phone_received_timestamp_utc="2026-12-05T10:00:05.000000+00:00",
            timing_uncertainty_ms=0.0,
            phone_delivery_latency_s=5.0,
            phone_delivery_latency_upper_bound_s=5.0,
        )
    )
    assert res.valid_structure is True
    assert res.acceptance_status == "PASS"


def test_03_latency_greater_than_five_seconds_fails(tmp_path: Path) -> None:
    res = verify_receipt(
        _valid_receipt(
            tmp_path,
            phone_received_timestamp_utc="2026-12-05T10:00:05.200000+00:00",
            timing_uncertainty_ms=0.0,
            phone_delivery_latency_s=5.2,
            phone_delivery_latency_upper_bound_s=5.2,
        )
    )
    assert res.valid_structure is True
    assert res.acceptance_status == "FAIL"


def test_04_missing_phone_receipt_timestamp_not_pass(tmp_path: Path) -> None:
    res = verify_receipt(
        _valid_receipt(
            tmp_path,
            phone_received_timestamp_utc=None,
            phone_delivery_latency_s=None,
            phone_delivery_latency_upper_bound_s=None,
            evidence_status="USER_CONFIRMED",
        )
    )
    assert res.valid_structure is True
    assert res.acceptance_status == "USER_CONFIRMED"


def test_05_api_acknowledgment_only_is_blocked(tmp_path: Path) -> None:
    res = verify_receipt(
        _valid_receipt(
            tmp_path,
            phone_received_timestamp_utc=None,
            phone_delivery_latency_s=None,
            phone_delivery_latency_upper_bound_s=None,
            evidence_status="PENDING",
        )
    )
    assert res.valid_structure is True
    assert res.evidence_status == "API_ACKNOWLEDGED_ONLY"
    assert res.acceptance_status == "BLOCKED"


def test_06_negative_latency_rejected(tmp_path: Path) -> None:
    res = verify_receipt(
        _valid_receipt(
            tmp_path,
            phone_received_timestamp_utc="2026-12-05T09:59:59.000000+00:00",
            phone_delivery_latency_s=-1.0,
            phone_delivery_latency_upper_bound_s=-1.0,
        )
    )
    assert res.valid_structure is False
    assert res.acceptance_status == "FAIL"


def test_07_timezone_naive_timestamp_rejected(tmp_path: Path) -> None:
    res = verify_receipt(
        _valid_receipt(
            tmp_path,
            confirmed_timestamp_utc="2026-12-05T10:00:00",
        )
    )
    assert res.valid_structure is False
    assert any("timezone-aware" in err for err in res.errors)


def test_08_cross_midnight_utc_timestamp_passes(tmp_path: Path) -> None:
    res = verify_receipt(
        _valid_receipt(
            tmp_path,
            confirmed_timestamp_utc="2026-12-05T23:59:58+00:00",
            queued_timestamp_utc="2026-12-05T23:59:58.100000+00:00",
            attempt_started_timestamp_utc="2026-12-05T23:59:58.200000+00:00",
            telegram_acknowledged_timestamp_utc="2026-12-05T23:59:59.000000+00:00",
            phone_received_timestamp_utc="2026-12-06T00:00:02.000000+00:00",
            timing_uncertainty_ms=50.0,
            phone_delivery_latency_s=4.0,
            phone_delivery_latency_upper_bound_s=4.05,
        )
    )
    assert res.valid_structure is True
    assert res.acceptance_status == "PASS"


def test_09_mismatched_event_id_rejected(tmp_path: Path) -> None:
    db_path = tmp_path / "alerts.db"
    _create_base_db(db_path)
    TelegramAlertDispatcher(str(db_path)).close()
    _insert_event(db_path, event_id=1, camera_id="CAM-01")
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "INSERT INTO alert_deliveries(delivery_id,event_id,channel,status,queued_at) VALUES(?,?,?,?,?)",
            ("deliv-001", 1, "telegram", "DELIVERED", "2026-12-05T10:00:00.100000+00:00"),
        )
    res = verify_receipt(_valid_receipt(tmp_path, event_id=999), db_path=db_path)
    assert res.valid_structure is False
    assert any("event_id mismatch" in err for err in res.errors)


def test_10_mismatched_camera_id_rejected(tmp_path: Path) -> None:
    db_path = tmp_path / "alerts.db"
    _create_base_db(db_path)
    TelegramAlertDispatcher(str(db_path)).close()
    _insert_event(db_path, event_id=1, camera_id="CAM-01")
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "INSERT INTO alert_deliveries(delivery_id,event_id,channel,status,queued_at) VALUES(?,?,?,?,?)",
            ("deliv-001", 1, "telegram", "DELIVERED", "2026-12-05T10:00:00.100000+00:00"),
        )
    res = verify_receipt(_valid_receipt(tmp_path, camera_id="CAM-99"), db_path=db_path)
    assert res.valid_structure is False
    assert any("camera_id mismatch" in err for err in res.errors)


def test_11_text_only_fallback_fails(tmp_path: Path) -> None:
    res = verify_receipt(_valid_receipt(tmp_path, delivery_method="sendMessage", photo_received=False))
    assert res.valid_structure is True
    assert res.acceptance_status == "FAIL"


def test_12_incorrect_evidence_sha256_rejected(tmp_path: Path) -> None:
    res = verify_receipt(_valid_receipt(tmp_path, photo_evidence_sha256="0" * 64))
    assert res.valid_structure is False
    assert any("SHA-256 mismatch" in err for err in res.errors)


def test_13_missing_evidence_file_rejected(tmp_path: Path) -> None:
    res = verify_receipt(_valid_receipt(tmp_path, photo_evidence_path=str(tmp_path / "missing.png")))
    assert res.valid_structure is False
    assert any("missing" in err for err in res.errors)


def test_14_timing_uncertainty_crossing_threshold_is_inconclusive(tmp_path: Path) -> None:
    res = verify_receipt(
        _valid_receipt(
            tmp_path,
            phone_received_timestamp_utc="2026-12-05T10:00:04.800000+00:00",
            timing_uncertainty_ms=400.0,
            phone_delivery_latency_s=4.8,
            phone_delivery_latency_upper_bound_s=5.2,
        )
    )
    assert res.valid_structure is True
    assert res.acceptance_status == "INCONCLUSIVE_TIMING"


def test_15_duplicate_trial_id_rejected(tmp_path: Path) -> None:
    seen: set[str] = set()
    first = verify_receipt(_valid_receipt(tmp_path, run_id="trial-dup"), seen_run_ids=seen)
    second = verify_receipt(_valid_receipt(tmp_path, run_id="trial-dup"), seen_run_ids=seen)
    assert first.valid_structure is True
    assert second.valid_structure is False
    assert any("Duplicate trial run_id" in err for err in second.errors)


def test_16_ambiguous_delivery_is_blocked(tmp_path: Path) -> None:
    res = verify_receipt(_valid_receipt(tmp_path, delivery_status="AMBIGUOUS"))
    assert res.valid_structure is True
    assert res.acceptance_status == "BLOCKED"


def test_17_missing_credentials_does_not_enqueue(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    monkeypatch.setenv("ALERTS_ENABLED", "false")
    db_path = tmp_path / "alerts.db"
    _create_base_db(db_path)
    event = _insert_event(db_path)
    dispatcher = TelegramAlertDispatcher(str(db_path))
    assert dispatcher.configured is False
    assert dispatcher.enqueue(event) is False
    dispatcher.close()


def test_18_secret_redaction_in_logs_and_receipt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    secret_token = "999999:AAFakeSecretTokenValue"
    secret_chat = "-1009988776655"
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", secret_token)
    monkeypatch.setenv("TELEGRAM_CHAT_ID", secret_chat)
    monkeypatch.setenv("ALERTS_ENABLED", "false")
    db_path = tmp_path / "alerts.db"
    _create_base_db(db_path)
    event = _insert_event(db_path)

    class FakeResponse:
        status = 200

        def __init__(self, payload: dict[str, Any]) -> None:
            self._data = json.dumps(payload).encode("utf-8")

        def read(self) -> bytes:
            return self._data

        def __enter__(self) -> "FakeResponse":
            return self

        def __exit__(self, *args: Any) -> bool:
            return False

    monkeypatch.setattr(
        "src.telegram_alerts.urlopen",
        lambda req, timeout=8: FakeResponse({"ok": True, "result": {"message_id": 777}}),
    )

    with caplog.at_level(logging.DEBUG):
        dispatcher = TelegramAlertDispatcher(str(db_path))
        dispatcher.set_runtime_credentials(secret_token, secret_chat)
        dispatcher.set_enabled(True)
        assert dispatcher.enqueue(event) is True
        deadline = time.time() + 5.0
        while time.time() < deadline:
            with sqlite3.connect(db_path) as conn:
                row = conn.execute(
                    "SELECT status, telegram_message_id, delivery_method FROM alert_deliveries WHERE event_id=1"
                ).fetchone()
            if row and row[0] == "DELIVERED":
                break
            time.sleep(0.05)
        dispatcher.close()

    assert row == ("DELIVERED", 777, "sendPhoto")
    receipt = collect_receipt_from_db(db_path, event_id=1, run_id="trial-redact")
    serialized = json.dumps(receipt)
    assert secret_token not in serialized and secret_chat not in serialized
    assert secret_token not in caplog.text and secret_chat not in caplog.text


def test_19_legacy_database_backward_compatibility(tmp_path: Path) -> None:
    db_path = tmp_path / "legacy_alerts.db"
    _create_base_db(db_path, legacy_schema=True)
    _insert_event(db_path, event_id=1, camera_id="CAM-LEGACY")
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "INSERT INTO alert_deliveries(delivery_id,event_id,channel,status,queued_at,event_confirmed_at) "
            "VALUES(?,?,?,?,?,?)",
            ("deliv-legacy", 1, "telegram", "DELIVERED", "2026-12-05T10:00:00.100000+00:00", "2026-12-05T10:00:00+00:00"),
        )
    # Collector works read-only on unmigrated legacy DB
    pre_receipt = collect_receipt_from_db(db_path, event_id=1, run_id="trial-legacy-ro")
    assert pre_receipt["telegram_message_id"] is None
    assert pre_receipt["delivery_method"] is None
    assert pre_receipt["acceptance_status"] == "BLOCKED"

    # Dispatcher migrates legacy DB cleanly without losing rows
    dispatcher = TelegramAlertDispatcher(str(db_path))
    dispatcher.close()
    with sqlite3.connect(db_path) as conn:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(alert_deliveries)")}
    assert {"telegram_message_id", "delivery_method"}.issubset(cols)
