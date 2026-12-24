"""Durable, asynchronous Telegram photo delivery with explicit ambiguity handling."""
from __future__ import annotations

import json
import logging
import math
import os
import sqlite3
import ssl
from contextlib import contextmanager
from functools import partial
import threading
import time
from typing import Any, Dict, Optional
import uuid
from urllib.parse import urlencode
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen as _urlopen

import cv2
import numpy as np
from requests.certs import where as requests_ca_bundle

LOGGER = logging.getLogger(__name__)

# Keep the platform's trusted CAs and include the bundle used by Requests.
_telegram_tls = ssl.create_default_context()
_telegram_tls.load_verify_locations(cafile=requests_ca_bundle())
urlopen = partial(_urlopen, context=_telegram_tls)


class TelegramTestError(RuntimeError):
    """Sanitized test-message error with a stable operator-facing category."""

    def __init__(self, category: str, message: str, ambiguous: bool = False):
        super().__init__(message)
        self.category = category
        self.ambiguous = ambiguous


def send_test_message(token: str, chat_id: str, timeout: float = 8.0) -> str:
    """Verify bot identity and send a labeled non-event test message.

    Credentials are accepted only for this call and are never persisted or logged.
    Returns the UTC timestamp of Telegram's successful API acknowledgment.
    """
    safe_token = str(token or "").strip()
    safe_chat_id = str(chat_id or "").strip()
    if not safe_token:
        raise TelegramTestError("MISSING_TOKEN", "Bot token is not configured")
    if not safe_chat_id:
        raise TelegramTestError("MISSING_CHAT_ID", "Chat ID is not configured")
    try:
        with urlopen(f"https://api.telegram.org/bot{safe_token}/getMe", timeout=timeout) as response:
            bot_payload = json.loads(response.read().decode("utf-8"))
        if not isinstance(bot_payload, dict) or bot_payload.get("ok") is not True:
            raise TelegramTestError("INVALID_TOKEN", "Telegram could not authenticate this bot token")
    except HTTPError as exc:
        category = "INVALID_TOKEN" if exc.code in (401, 403) else "TELEGRAM_HTTP_ERROR"
        raise TelegramTestError(category, f"Telegram getMe returned HTTP {exc.code}") from None
    except (TimeoutError, URLError, OSError) as exc:
        raise TelegramTestError("NETWORK_TIMEOUT" if "timeout" in type(exc).__name__.lower() else "NETWORK_ERROR",
                                "Telegram API request failed; check network access and timeout") from None
    except TelegramTestError:
        raise
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise TelegramTestError("INVALID_RESPONSE", "Telegram returned an unreadable response") from None
    except Exception:
        raise TelegramTestError("NETWORK_ERROR", "Telegram API request failed; check network access and timeout") from None

    timestamp = datetime.now(timezone.utc)
    message = (
        "FIREWATCH — KIỂM TRA KẾT NỐI\n\n"
        "Bot Telegram đã gửi thành công tin nhắn kiểm tra của FireWatch.\n\n"
        "Loại: TIN NHẮN KIỂM TRA\n"
        "Nguồn: Bảng điều khiển FireWatch\n"
        f"Thời gian: {timestamp.isoformat(timespec='seconds')}\n\n"
        "Đây không phải cảnh báo cháy thật."
    )
    body = urlencode({"chat_id": safe_chat_id, "text": message}).encode("utf-8")
    request = Request(f"https://api.telegram.org/bot{safe_token}/sendMessage", data=body,
                      headers={"Content-Type": "application/x-www-form-urlencoded"}, method="POST")
    try:
        with urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
        result = payload.get("result") if isinstance(payload, dict) else None
        if not isinstance(payload, dict) or payload.get("ok") is not True or not isinstance(result, dict) or not isinstance(result.get("message_id"), int):
            raise TelegramTestError("DESTINATION_REJECTED", "Bot is valid, but Telegram did not acknowledge the destination")
    except HTTPError as exc:
        category = "DESTINATION_REJECTED" if exc.code in (400, 403) else "TELEGRAM_HTTP_ERROR"
        raise TelegramTestError(category, f"Telegram sendMessage returned HTTP {exc.code}") from None
    except (TimeoutError, URLError, OSError) as exc:
        raise TelegramTestError("NETWORK_TIMEOUT" if "timeout" in type(exc).__name__.lower() else "NETWORK_ERROR",
                                "Telegram message outcome is unknown; check the destination before retrying",
                                ambiguous=True) from None
    except TelegramTestError:
        raise
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise TelegramTestError("INVALID_RESPONSE", "Telegram returned an unreadable response") from None
    except Exception:
        raise TelegramTestError("NETWORK_ERROR", "Telegram message outcome is unknown; check the destination before retrying",
                                ambiguous=True) from None
    return utc_now()


def utc_now() -> str:
    """Return a UTC timestamp with microsecond precision."""
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def format_telegram_alert(event: dict, max_length: int = 1024) -> str:
    """Build a confirmed-event Telegram caption with camera location and Google Maps link.

    Respects the Telegram 1024-character caption limit for sendPhoto. Essential alert
    identifiers, event label, and the Google Maps link are prioritized and preserved.
    """
    from src.evacuation import EXIT_GUIDE, EMERGENCY, route_text
    event_id = event.get("id", "?")
    raw_label = str(event.get("label", "unknown")).strip().upper()
    if "FIRE" in raw_label or raw_label in ("LỬA", "CHÁY"):
        event_label = "CHÁY (FIRE)"
        header_icon = "🚨"
        label_icon = "🔥"
    elif "SMOKE" in raw_label or raw_label == "KHÓI":
        event_label = "KHÓI (SMOKE)"
        header_icon = "🚨"
        label_icon = "💨"
    else:
        event_label = raw_label
        header_icon = "⚠️"
        label_icon = "⚠️"

    cam_id = str(event.get("camera_name", "unknown")).strip()
    cam_display = str(event.get("camera_display_name", "")).strip()
    if cam_display and cam_display != cam_id:
        camera_str = f"{cam_id} / {cam_display}"
    else:
        camera_str = cam_id

    floor = event.get("detection_floor") or ""
    area = event.get("detection_area")
    route = event.get("evacuation_route")
    guidance = ""
    if area or floor:
        camera_str = f"{cam_id}\n📍 Tầng phát hiện: {floor or 'Chưa gán tầng'}"
        if area and str(area).strip().casefold() != str(floor).strip().casefold():
            camera_str += f"\nKhu vực: {str(area)[:100]}"
        guidance = route_text(floor, route) + "\n"

    conf = float(event.get("confidence", 0.0))
    if event.get("alert_level") == "SUSPECT" and event.get("escalation_source") != "HUMAN":
        event_label = "NGHI NGỜ · " + event_label
    confirmed_at = str(event.get("event_confirmed_at") or event.get("timestamp") or "Chưa rõ")

    def with_summary(text: str) -> str:
        # Level-2 alerts (AUTO/HUMAN escalation) stay scoped to the event's own floor.
        if event.get("escalation_source") in ("AUTO", "HUMAN"):
            return text[:max_length]
        extra = event.get("building_summary")
        if extra and len(text) + len(extra) + 1 <= max_length:
            return text + "\n" + extra
        return text[:max_length]

    if event.get("is_demo"):
        source = {"AUTO": "AI tự nâng cấp", "HUMAN": "Người trực xác nhận cháy"}.get(
            event.get("escalation_source"), "Video kiểm thử")
        level = " · CẤP 2" if event.get("escalation_source") in ("AUTO", "HUMAN") else ""
        return with_summary((
            f"[DIỄN TẬP] FIREWATCH · VIDEO KIỂM THỬ #{event_id}{level} · {source}\n"
            f"{label_icon} {event_label}\n📷 Camera: {camera_str}\n"
            f"🎯 Độ tin cậy: {conf:.1%}\n⏰ {confirmed_at}\n"
            f"Đây là cảnh báo mô phỏng.\nDiễn tập · {EXIT_GUIDE}\n{guidance}"
        ).rstrip())
    status_str = str(event.get("status") or "ĐÃ XÁC NHẬN").upper()
    if status_str in ("CONFIRMED", "UNREAD"):
        status_str = "AI phát hiện · Chờ người trực tiếp nhận"

    loc = event.get("location")
    has_location_data = False
    loc_name = ""
    address = ""
    has_gps = False
    flat: Optional[float] = None
    flon: Optional[float] = None
    verified = False
    maps_url: Optional[str] = None

    if isinstance(loc, dict):
        loc_name = str(loc.get("location_name") or "").strip()
        address = str(loc.get("address") or "").strip()
        verified = bool(loc.get("location_verified", False))

        lat_val = loc.get("latitude")
        lon_val = loc.get("longitude")
        if lat_val is not None and lon_val is not None and not isinstance(lat_val, bool) and not isinstance(lon_val, bool):
            try:
                candidate_lat = float(lat_val)
                candidate_lon = float(lon_val)
                if (math.isfinite(candidate_lat) and math.isfinite(candidate_lon) and
                        -90.0 <= candidate_lat <= 90.0 and -180.0 <= candidate_lon <= 180.0):
                    flat = candidate_lat
                    flon = candidate_lon
                    has_gps = True
                    maps_url = f"https://www.google.com/maps?q={flat:.6f},{flon:.6f}"
            except (TypeError, ValueError):
                has_gps = False
                flat, flon = None, None

        if loc_name or address or has_gps:
            has_location_data = True

    header = f"{header_icon} FIREWATCH — CẢNH BÁO ĐÃ XÁC NHẬN #{event_id} (AI)\n\n"
    if event.get("escalation_source") in ("AUTO", "HUMAN"):
        status_str = ("AI tự nâng cấp" if event["escalation_source"] == "AUTO"
                      else "Người trực xác nhận cháy")
        header = f"{header_icon} FIREWATCH · CẤP 2 #{event_id} · {status_str}\n\n"
    info = (
        f"{label_icon} Loại sự kiện: {event_label}\n"
        f"📷 Camera: {camera_str}\n"
        f"🎯 Độ tin cậy: {conf:.1%}\n"
        f"⏰ Thời điểm xác nhận: {confirmed_at}\n"
        f"📊 Trạng thái: {status_str}\n\n"
        f"{EMERGENCY}\n{EXIT_GUIDE}\n{guidance}\n"
    )
    if route and len(header + info) > max_length:
        # Never truncate the middle of an evacuation instruction.
        info = (f"{label_icon} {event_label}\n📷 {camera_str}\n{EMERGENCY}\n"
                "Theo biển EXIT. Dùng thang bộ, không dùng thang máy.\n" + guidance)
        if len(header + info) > max_length:
            info = f"{label_icon} {event_label}\n📷 {camera_str}\n{EMERGENCY}\n{EXIT_GUIDE}\n"

    if not has_location_data:
        location_sec = "📍 Vị trí camera: Chưa cấu hình\n"
    else:
        verify_tag = " (Đã xác minh)" if verified else " (Chưa xác minh)"
        lines = ["📍 VỊ TRÍ CAMERA"]
        if loc_name:
            lines.append(f"🏢 Khu vực: {loc_name}")
        if address:
            lines.append(f"🏠 Địa chỉ: {address}")
        if has_gps and flat is not None and flon is not None:
            lines.append(f"🌐 GPS: {flat:.6f}, {flon:.6f}{verify_tag}")
            lines.append(f"🗺️ Google Maps:\n{maps_url}")
        location_sec = "\n".join(lines) + "\n"

    full_message = header + info + location_sec

    if len(full_message) > max_length and has_gps:
        # Keep the floor, timestamp and map together, never split an instruction.
        essential = (f"{header}{label_icon} {event_label}\n📷 {camera_str}\n⏰ {confirmed_at}\n"
                     f"🌐 GPS camera: {flat:.6f}, {flon:.6f}{verify_tag}\n🗺️ Google Maps:\n{maps_url}\n")
        if len(essential) <= max_length:
            for extra in (EMERGENCY, EXIT_GUIDE, guidance):
                if extra and len(essential) + len(extra) + 1 <= max_length:
                    essential += extra + "\n"
            remaining = max_length - len(essential)
            if address and remaining > 12:
                line = "🏠 " + address
                essential += line if len(line) <= remaining else line[:remaining-3] + "..."
            return with_summary(essential.strip())

    # Safeguard against Telegram caption limit (1024 characters for sendPhoto)
    if len(full_message) > max_length:
        overflow = len(full_message) - max_length + 3  # for '...'
        if address and len(address) > overflow + 20:
            trimmed_addr = address[:max(10, len(address) - overflow)] + "..."
            lines = ["📍 VỊ TRÍ CAMERA"]
            if loc_name:
                lines.append(f"🏢 Khu vực: {loc_name}")
            lines.append(f"🏠 Địa chỉ: {trimmed_addr}")
            if has_gps and flat is not None and flon is not None:
                lines.append(f"🌐 GPS: {flat:.6f}, {flon:.6f}{verify_tag}")
                lines.append(f"🗺️ Google Maps:\n{maps_url}")
            location_sec = "\n".join(lines) + "\n"
            full_message = header + info + location_sec
        elif loc_name and len(loc_name) > overflow + 20:
            trimmed_loc = loc_name[:max(10, len(loc_name) - overflow)] + "..."
            lines = ["📍 VỊ TRÍ CAMERA"]
            lines.append(f"🏢 Khu vực: {trimmed_loc}")
            if address:
                lines.append(f"🏠 Địa chỉ: {address}")
            if has_gps and flat is not None and flon is not None:
                lines.append(f"🌐 GPS: {flat:.6f}, {flon:.6f}{verify_tag}")
                lines.append(f"🗺️ Google Maps:\n{maps_url}")
            location_sec = "\n".join(lines) + "\n"
            full_message = header + info + location_sec
        else:
            full_message = full_message[:max_length - 3] + "..."

    return with_summary(full_message.strip())


class TelegramAlertDispatcher:
    """Persist and deliver confirmed snapshots without claiming exactly-once delivery.

    Timeouts have an ambiguous outcome: Telegram may have accepted the request even
    though its response did not reach this process. Such attempts become AMBIGUOUS
    and are not retried unless TELEGRAM_RETRY_AMBIGUOUS=true is explicitly set.
    """

    def __init__(self, db_path: str):
        self.db_path = str(db_path)
        self.token = os.getenv("TELEGRAM_BOT_TOKEN", "")
        self.chat_id = os.getenv("TELEGRAM_CHAT_ID", "")
        self.suspect_check = None
        self.route_lookup = None
        self.escalation_chat = os.getenv("FIREWATCH_ESCALATION_CHAT_ID", "").strip()
        try:
            self.escalation_delay = max(0, int(os.getenv("FIREWATCH_ESCALATE_SECONDS", "0")))
        except ValueError:
            self.escalation_delay = 0
            LOGGER.warning("Invalid FIREWATCH_ESCALATE_SECONDS")
        self.enabled = os.getenv("ALERTS_ENABLED", "false").lower() in ("1", "true", "yes", "on")
        self.timeout = max(1.0, float(os.getenv("TELEGRAM_TIMEOUT_SEC", "8")))
        self.retries = max(0, min(8, int(os.getenv("TELEGRAM_RETRIES", "3"))))
        self.max_pending = max(1, int(os.getenv("TELEGRAM_QUEUE_MAX", "256")))
        self.retry_ambiguous = os.getenv("TELEGRAM_RETRY_AMBIGUOUS", "false").lower() in ("1", "true", "yes", "on")
        self.poll_sec = max(0.05, float(os.getenv("TELEGRAM_QUEUE_POLL_SEC", "0.5")))
        # A successful test of the currently loaded service credentials is
        # process-local so old test rows cannot authorize a later credential set.
        self.service_credentials_tested = False
        self.stop_event = threading.Event()
        self.wakeup = threading.Event()
        self.thread_lock = threading.Lock()
        self.accepting = True
        self.thread: threading.Thread | None = None
        self._initialize()
        # A persisted/environment enabled flag is only intent. Require a
        # successful service-credential test in this process before delivery.

    @property
    def configured(self) -> bool:
        """Whether Telegram delivery is enabled and credentials are present."""
        return bool(self.enabled and self.token and self.chat_id)

    def _connect(self) -> sqlite3.Connection:
        """Create a short-lived SQLite connection with safe concurrency defaults."""
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.execute("PRAGMA busy_timeout=10000")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    @contextmanager
    def _connection(self):
        """Own one short-lived connection, including transaction and close."""
        conn = self._connect()
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _initialize(self) -> None:
        """Create or migrate the delivery table and recover interrupted work."""
        with self._connection() as conn:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("""CREATE TABLE IF NOT EXISTS alert_deliveries (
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
                telegram_message_id INTEGER,
                delivery_method TEXT,
                UNIQUE(event_id, channel))""")
            conn.execute("""CREATE TABLE IF NOT EXISTS telegram_settings (
                setting_id INTEGER PRIMARY KEY CHECK(setting_id=1),
                enabled INTEGER NOT NULL,
                updated_at TEXT NOT NULL)""")
            conn.execute("""CREATE TABLE IF NOT EXISTS telegram_test_deliveries (
                test_id INTEGER PRIMARY KEY AUTOINCREMENT,
                requested_at TEXT NOT NULL,
                acknowledged_at TEXT,
                status TEXT NOT NULL,
                error_category TEXT,
                used_service_credentials INTEGER NOT NULL DEFAULT 0)""")
            test_columns = {row[1] for row in conn.execute("PRAGMA table_info(telegram_test_deliveries)")}
            if "used_service_credentials" not in test_columns:
                conn.execute("ALTER TABLE telegram_test_deliveries ADD COLUMN used_service_credentials INTEGER NOT NULL DEFAULT 0")
            # Do not turn an initial environment-default false into a durable
            # operator override. The first explicit UI action creates the row.
            if self.enabled:
                conn.execute("INSERT OR IGNORE INTO telegram_settings(setting_id,enabled,updated_at) VALUES(1,1,?)",
                             (utc_now(),))
            persisted_enabled = conn.execute(
                "SELECT enabled FROM telegram_settings WHERE setting_id=1"
            ).fetchone()
            if persisted_enabled is not None:
                self.enabled = bool(persisted_enabled[0])
            columns = {row[1] for row in conn.execute("PRAGMA table_info(alert_deliveries)")}
            additions = {
                "event_confirmed_at": "TEXT",
                "attempt_started_at": "TEXT",
                "telegram_acknowledged_at": "TEXT",
                "next_attempt_at": "TEXT",
                "attempt_count": "INTEGER NOT NULL DEFAULT 0",
                "payload_json": "TEXT NOT NULL DEFAULT '{}'",
                "error_category": "TEXT",
                "telegram_message_id": "INTEGER",
                "delivery_method": "TEXT",
            }
            for column, sql_type in additions.items():
                if column not in columns:
                    conn.execute(f"ALTER TABLE alert_deliveries ADD COLUMN {column} {sql_type}")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_alert_delivery_pending ON alert_deliveries(status,next_attempt_at,queued_at)")
            self._recover_interrupted(conn)
            # Equipment incidents never enter the fire log or its counters.
            conn.execute("""CREATE TABLE IF NOT EXISTS equipment_deliveries (
                delivery_id TEXT PRIMARY KEY, status TEXT NOT NULL, queued_at TEXT NOT NULL,
                payload_json TEXT NOT NULL, attempt_count INTEGER DEFAULT 0,
                next_attempt_at TEXT, attempt_started_at TEXT, telegram_acknowledged_at TEXT,
                error_category TEXT, error_message TEXT, telegram_message_id INTEGER,
                delivery_method TEXT)""")
            conn.execute("""UPDATE equipment_deliveries SET status='AMBIGUOUS',
                error_category='PROCESS_INTERRUPTED' WHERE status='SENDING'""")

    def _start_worker(self) -> None:
        """Start the single delivery worker if it is not already running."""
        with self.thread_lock:
            if not self.accepting:
                raise RuntimeError("Telegram dispatcher is shutting down")
            if self.thread is None or not self.thread.is_alive():
                self.thread = threading.Thread(target=self._run, name="telegram-alerts", daemon=True)
                self.thread.start()
            self.wakeup.set()

    def set_enabled(self, enabled: bool) -> None:
        """Persist the nonsecret enabled setting and update the one dispatcher."""
        enabled = bool(enabled)
        if enabled and not (self.token and self.chat_id):
            raise ValueError("Configure TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in the service environment first")
        if enabled and not self.service_credentials_tested:
            raise ValueError("Run Test Connection using the service environment credentials before enabling alerts")
        if not self.accepting:
            raise RuntimeError("Telegram dispatcher is shutting down")
        with self._connection() as conn:
            conn.execute("""INSERT INTO telegram_settings(setting_id,enabled,updated_at) VALUES(1,?,?)
                ON CONFLICT(setting_id) DO UPDATE SET enabled=excluded.enabled,updated_at=excluded.updated_at""",
                         (int(enabled), utc_now()))
        self.enabled = enabled
        if enabled:
            self._start_worker()
        else:
            self.wakeup.set()

    def set_runtime_credentials(self, token: str, chat_id: str) -> None:
        """Keep explicitly tested credentials in process memory, never SQLite."""
        token = str(token or "").strip()
        chat_id = str(chat_id or "").strip()
        if not token or not chat_id:
            raise ValueError("Telegram bot token and chat ID are required")
        self.token = token
        self.chat_id = chat_id
        self.service_credentials_tested = True

    def _lookup_event_location(self, event_id: int, camera_id: str) -> Optional[dict]:
        """Query existing event snapshot, or snapshot current camera location if missing."""
        try:
            with self._connection() as conn:
                tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                if "event_location_records" in tables:
                    snap = conn.execute(
                        "SELECT camera_id, location_name, address, latitude, longitude, "
                        "location_verified, accuracy_meters, location_source, verified_at, maps_url "
                        "FROM event_location_records WHERE event_id=?", (event_id,)
                    ).fetchone()
                    if snap:
                        return {
                            "camera_id": snap[0], "location_name": snap[1], "address": snap[2],
                            "latitude": snap[3], "longitude": snap[4], "location_verified": bool(snap[5]),
                            "accuracy_meters": snap[6], "location_source": snap[7], "verified_at": snap[8],
                            "maps_url": snap[9]
                        }
                if "camera_location_records" in tables and camera_id:
                    cam_row = conn.execute(
                        "SELECT location_name, address, latitude, longitude, "
                        "location_verified, accuracy_meters, location_source, verified_at "
                        "FROM camera_location_records WHERE camera_id=?", (camera_id,)
                    ).fetchone()
                    if cam_row:
                        from src.notifications import CameraLocation
                        loc_source = cam_row[6] or "MANUAL_COORDINATES"
                        if cam_row[2] is None and loc_source != "MANUAL_ADDRESS":
                            if cam_row[1]:
                                loc_source = "MANUAL_ADDRESS"
                        try:
                            loc_obj = CameraLocation(
                                camera_id, cam_row[0], cam_row[1], cam_row[2], cam_row[3],
                                bool(cam_row[4]), cam_row[5], loc_source, cam_row[7],
                                zero_zero_confirmed=(cam_row[2] == 0 and cam_row[3] == 0)
                            )
                            maps_url = loc_obj.maps_url
                        except ValueError:
                            maps_url = None
                        if "event_location_records" in tables:
                            conn.execute(
                                "INSERT OR IGNORE INTO event_location_records"
                                "(event_id, camera_id, location_name, address, latitude, longitude, "
                                "location_verified, maps_url, accuracy_meters, location_source, verified_at) "
                                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                                (event_id, camera_id, cam_row[0], cam_row[1], cam_row[2], cam_row[3],
                                 cam_row[4], maps_url, cam_row[5], loc_source, cam_row[7])
                            )
                        return {
                            "camera_id": camera_id, "location_name": cam_row[0], "address": cam_row[1],
                            "latitude": cam_row[2], "longitude": cam_row[3], "location_verified": bool(cam_row[4]),
                            "accuracy_meters": cam_row[5], "location_source": loc_source, "verified_at": cam_row[7],
                            "maps_url": maps_url
                        }
        except Exception as exc:
            LOGGER.debug("Could not lookup location for event %s: %s", event_id, exc)
        return None

    def _recover_interrupted(self, conn: sqlite3.Connection) -> None:
        """Recover queued rows; mark interrupted network attempts as ambiguous."""
        now = utc_now()
        conn.execute("""UPDATE alert_deliveries SET status='AMBIGUOUS', error_category='PROCESS_INTERRUPTED',
            error_message='Process stopped during a Telegram request; automatic retry withheld', next_attempt_at=NULL
            WHERE status='SENDING'""")
        if self.retry_ambiguous:
            conn.execute("""UPDATE alert_deliveries SET status='RETRY_PENDING', error_category='AMBIGUOUS_RETRY_OPT_IN',
                error_message='Retrying an ambiguous outcome by explicit operator policy', next_attempt_at=?
                WHERE status='AMBIGUOUS' AND payload_json NOT LIKE '%"two_level":true%'""", (now,))
        pending = conn.execute("SELECT delivery_id,event_id,payload_json FROM alert_deliveries WHERE status IN ('QUEUED','RETRY_PENDING')").fetchall()
        for delivery_id, event_id, payload_json in pending:
            try:
                payload = json.loads(payload_json or "{}")
            except (TypeError, json.JSONDecodeError):
                payload = {}
            if (isinstance(payload, dict) and payload.get("two_level")
                    and isinstance(payload.get("expires"), (int, float)) and time.time() >= payload["expires"]):
                conn.execute("""UPDATE alert_deliveries SET status='CANCELLED',error_category='EXPIRED',
                                next_attempt_at=NULL WHERE delivery_id=?""", (delivery_id,))
                continue
            if not payload:
                row = conn.execute("SELECT timestamp,camera_name,label,confidence,alert_level,image_path,status FROM alert_logs WHERE id=?", (event_id,)).fetchone()
                if row is None:
                    conn.execute("UPDATE alert_deliveries SET status='FAILED',error_category='EVENT_MISSING',error_message='Referenced event no longer exists' WHERE delivery_id=?", (delivery_id,))
                    continue
                keys = ("timestamp", "camera_name", "label", "confidence", "alert_level", "image_path", "status")
                payload = dict(zip(keys, row))
                payload["id"] = event_id
                payload["location"] = self._lookup_event_location(event_id, payload.get("camera_name", ""))
                conn.execute("UPDATE alert_deliveries SET payload_json=?,event_confirmed_at=COALESCE(event_confirmed_at,?) WHERE delivery_id=?",
                             (json.dumps(payload, separators=(",", ":")), payload.get("timestamp"), delivery_id))

    def _eligible_video(self, event):
        if not event.get("id") or event.get("escalation_source") not in ("AUTO", "HUMAN"):
            return False
        with self._connection() as conn:
            return bool(conn.execute("""SELECT 1 FROM fw_cases c
                JOIN two_level_incidents s ON s.incident_id=c.incident
                JOIN alert_logs a ON a.id=c.incident
                WHERE c.incident=? AND c.mode='VIDEO' AND c.telegram=1 AND a.is_demo=1
                  AND s.state='ESCALATED' AND s.escalation_source=?""",
                (event["id"], event["escalation_source"])).fetchone())

    def enqueue(self, event: dict, *, escalation: bool = False) -> bool:
        """Persist a confirmed event, or persist a visible failure.

        Returns true only when accepted into the durable pending queue. Duplicate
        event/channel rows are ignored without creating another Telegram send.
        """
        if not self.configured or not self.accepting or not event or not event.get("id"):
            return False
        if escalation and (not self.escalation_delay or not self.escalation_chat or event.get("is_demo")):
            return False
        if event.get("is_demo") and not self._eligible_video(event):
            return False
        channel = "escalation" if escalation else "telegram"
        event_id = int(event["id"])
        image_path = Path(str(event.get("image_path") or ""))
        loc = event.get("location")
        if loc is None and event_id and not event.get("is_demo"):
            loc = self._lookup_event_location(event_id, str(event.get("camera_name", "")))

        payload_loc = None
        if isinstance(loc, dict):
            payload_loc = {
                "camera_id": str(loc.get("camera_id") or event.get("camera_name") or ""),
                "location_name": str(loc.get("location_name") or ""),
                "address": str(loc.get("address") or ""),
                "latitude": loc.get("latitude"),
                "longitude": loc.get("longitude"),
                "location_verified": bool(loc.get("location_verified", False)),
                "accuracy_meters": loc.get("accuracy_meters"),
                "location_source": str(loc.get("location_source") or "MANUAL_COORDINATES"),
                "verified_at": loc.get("verified_at"),
                "maps_url": loc.get("maps_url"),
            }

        payload = {
            "id": event_id,
            "is_demo": bool(event.get("is_demo")),
            "timestamp": str(event.get("timestamp", "")),
            "event_confirmed_at": event.get("event_confirmed_at"),
            "camera_name": str(event.get("camera_name", "unknown")),
            "camera_display_name": str(event.get("camera_display_name") or event.get("zone_name") or ""),
            "detection_floor": event.get("detection_floor"),
            "two_level": bool(event.get("escalation_source")),
            "escalation_source": event.get("escalation_source"),
            "detection_area": event.get("detection_area"),
            "label": str(event.get("label", "unknown")),
            "confidence": float(event.get("confidence", 0.0)),
            "alert_level": str(event.get("alert_level", "CONFIRMED")),
            "image_path": str(image_path),
            "status": str(event.get("status", "UNREAD")),
            "location": payload_loc,
        }
        if escalation:
            payload["escalation"] = True
        if payload["two_level"]:
            payload["expires"] = time.time() + 60
        confirmed_at = str(event.get("event_confirmed_at") or payload["timestamp"] or utc_now())
        queued_at = utc_now()
        delivery_id = ("demo-" if event.get("is_demo") else "") + uuid.uuid4().hex
        with self._connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            # Test traffic must not consume capacity reserved for real alerts.
            pending_count = conn.execute("""SELECT COUNT(*) FROM alert_deliveries
                WHERE status IN ('QUEUED','SENDING','RETRY_PENDING')
                AND (? OR delivery_id NOT LIKE 'demo-%')""", (bool(event.get("is_demo")),)).fetchone()[0]
            if pending_count >= self.max_pending:
                conn.execute("""INSERT OR IGNORE INTO alert_deliveries
                    (delivery_id,event_id,channel,status,queued_at,event_confirmed_at,payload_json,error_category,error_message)
                    VALUES(?,?,?,'FAILED',?,?,?,'QUEUE_FULL','Persistent Telegram queue capacity reached')""",
                    (delivery_id, event_id, channel, queued_at, confirmed_at, json.dumps(payload, separators=(",", ":"))))
                return False
            cursor = conn.execute("""INSERT OR IGNORE INTO alert_deliveries
                (delivery_id,event_id,channel,status,queued_at,event_confirmed_at,payload_json)
                VALUES(?,?,?,'QUEUED',?,?,?)""",
                (delivery_id, event_id, channel, queued_at, confirmed_at, json.dumps(payload, separators=(",", ":"))))
            if cursor.rowcount == 0:
                return False
        self.wakeup.set()
        return True

    def _insert_failure(self, event: dict, category: str, message: str) -> None:
        """Persist a preflight failure when the referenced event exists."""
        if not event.get("id"):
            LOGGER.error("Telegram preflight failed without an event id (%s)", category)
            return
        payload = {"id": int(event["id"]), "image_path": str(event.get("image_path") or "")}
        with self._connection() as conn:
            conn.execute("""INSERT OR IGNORE INTO alert_deliveries
                (delivery_id,event_id,channel,status,queued_at,event_confirmed_at,payload_json,error_category,error_message)
                VALUES(?,?,'telegram','FAILED',?,?,?,?,?)""",
                (uuid.uuid4().hex, int(event["id"]), utc_now(),
                 str(event.get("event_confirmed_at") or event.get("timestamp") or utc_now()),
                 json.dumps(payload), category, message))

    @staticmethod
    def _read_snapshot(path: Path) -> bytes | None:
        """Read a decodable snapshot once, or return None for text fallback."""
        try:
            content = path.read_bytes()
            image = cv2.imdecode(np.frombuffer(content, dtype=np.uint8), cv2.IMREAD_COLOR)
            return content if image is not None else None
        except (OSError, cv2.error):
            return None

    def equipment_history(self):
        with self._connection() as conn:
            records = conn.execute("""SELECT queued_at, payload_json, status FROM equipment_deliveries
                ORDER BY queued_at DESC LIMIT 5""").fetchall()
        return [(stamp, json.loads(payload).get("equipment", "").rsplit("\n", 1)[0], status)
                for stamp, payload, status in records]

    def enqueue_equipment(self, camera_id, reasons):
        detail = ", ".join(reasons) if reasons else "Đã phục hồi tín hiệu và phân tích"
        return self._enqueue_notice(f"FireWatch · Thiết bị {camera_id}\n{detail}")

    def enqueue_suspect(self, camera_id, label):
        kind = "khói" if "SMOKE" in str(label).upper() else "lửa"
        return self._enqueue_notice(
            f"🟡 FireWatch · NGHI VẤN · {camera_id}\nCó dấu hiệu {kind}. AI đang xác minh.",
            expires=time.time() + 15, suspect_camera=camera_id,
        )

    def _enqueue_notice(self, text, expires=None, suspect_camera=None):
        if not (self.configured and self.accepting and self.service_credentials_tested):
            return False
        stamp = utc_now()
        payload = {"equipment": f"{text}\n{stamp}", "expires": expires, "suspect_camera": suspect_camera}
        with self._connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            size = conn.execute("""SELECT COUNT(*) FROM equipment_deliveries
                WHERE status IN ('QUEUED','SENDING','RETRY_PENDING')""").fetchone()[0]
            if size >= self.max_pending:
                return False
            conn.execute("""INSERT INTO equipment_deliveries
                (delivery_id,status,queued_at,payload_json) VALUES(?,'QUEUED',?,?)""",
                ("equipment-" + uuid.uuid4().hex, stamp, json.dumps(payload)))
        self.wakeup.set()
        return True

    def _claim_next(self) -> tuple[str, dict, int] | None:
        """Atomically claim one eligible delivery from the persistent queue."""
        now = utc_now()
        with self._connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            for table in ("alert_deliveries", "equipment_deliveries"):
                row = conn.execute(f"""SELECT delivery_id,payload_json,attempt_count FROM {table}
                    WHERE status IN ('QUEUED','RETRY_PENDING') AND (next_attempt_at IS NULL OR next_attempt_at<=?)
                    ORDER BY (delivery_id LIKE 'demo-%'), queued_at LIMIT 1""", (now,)).fetchone()
                if row is not None:
                    break
            else:
                return None
            delivery_id, payload_json, attempts = row
            try:
                payload = json.loads(payload_json)
            except (TypeError, json.JSONDecodeError):
                conn.execute(f"UPDATE {table} SET status='FAILED',error_category='PAYLOAD_INVALID',error_message='Stored delivery payload is invalid' WHERE delivery_id=?", (delivery_id,))
                return None
            attempts = int(attempts or 0) + 1
            conn.execute(f"""UPDATE {table} SET status='SENDING',attempt_count=?,attempt_started_at=?,
                next_attempt_at=NULL,error_category=NULL,error_message=NULL WHERE delivery_id=?""",
                (attempts, now, delivery_id))
            return delivery_id, payload, attempts

    def _run(self) -> None:
        """Poll the bounded SQLite queue and deliver off the inference threads."""
        while not self.stop_event.is_set():
            claim = self._claim_next() if self.configured else None
            if claim is None:
                self.wakeup.wait(self.poll_sec)
                self.wakeup.clear()
                continue
            delivery_id, payload, attempts = claim
            try:
                self._deliver(delivery_id, payload, attempts)
            except Exception as exc:
                # Exception strings and tracebacks can contain the bot token URL.
                LOGGER.error("Unhandled Telegram worker error for delivery %s (%s)",
                             delivery_id, type(exc).__name__)
                self._update(delivery_id, "FAILED", error_category="WORKER_ERROR",
                             error_message="Unhandled delivery worker error")

    def _deliver(self, delivery_id: str, event: dict, attempt: int) -> None:
        """Send an event snapshot, falling back to text when it is unavailable."""
        destination = self.chat_id
        suspect = event.get("suspect_camera")
        if ((event.get("is_demo") and not self._eligible_video(event))
                or (delivery_id.startswith("demo-") and not event.get("is_demo"))
                or (event.get("expires") and time.time() >= event["expires"])
                or (suspect and (not self.suspect_check or not self.suspect_check(suspect)))):
            self._update(delivery_id, "CANCELLED")
            return
        if event.get("escalation"):
            destination = self.escalation_chat
            with self._connection() as conn:
                pending = conn.execute(
                    "SELECT 1 FROM alert_logs WHERE id=? AND status='UNREAD' AND is_demo=0",
                    (event["id"],),
                ).fetchone()
            if not pending or not destination or not self.escalation_delay or not self.service_credentials_tested:
                self._update(delivery_id, "CANCELLED")
                return
        image = Path(str(event.get("image_path") or ""))
        snapshot = None if event.get("equipment") else self._read_snapshot(image)
        prefix = "CHUYỂN TIẾP · Chưa có người tiếp nhận\n" if event.get("escalation") else ""
        if self.route_lookup and event.get("detection_floor"):
            try:
                event = dict(event, evacuation_route=self.route_lookup(event["detection_floor"]))
            except sqlite3.Error:
                LOGGER.warning("Evacuation plan unavailable; sending alert with general guidance")
        caption = event.get("equipment") or prefix + format_telegram_alert(event, max_length=1024 - len(prefix))
        delivery_method = "sendPhoto" if snapshot is not None else "sendMessage"
        if snapshot is not None:
            boundary = "----firewatch" + uuid.uuid4().hex
            body = bytearray()
            for key, value in (("chat_id", destination), ("caption", caption)):
                body.extend(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{key}\"\r\n\r\n{value}\r\n".encode())
            body.extend(f"--{boundary}\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"snapshot.jpg\"\r\nContent-Type: image/jpeg\r\n\r\n".encode())
            body.extend(snapshot)
            body.extend(f"\r\n--{boundary}--\r\n".encode())
            request = Request(f"https://api.telegram.org/bot{self.token}/sendPhoto", data=bytes(body),
                              headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}, method="POST")
        else:
            # The confirmed event remains useful when its snapshot was not saved,
            # was removed, or could not be decoded. Never lose the alert for that reason.
            body = urlencode({"chat_id": destination, "text": caption}).encode("utf-8")
            request = Request(f"https://api.telegram.org/bot{self.token}/sendMessage", data=body,
                              headers={"Content-Type": "application/x-www-form-urlencoded"}, method="POST")
        try:
            with urlopen(request, timeout=self.timeout) as response:
                status_code = int(response.status)
                response_text = response.read().decode("utf-8")
        except HTTPError as exc:
            if exc.code in (401, 403):
                self._update(delivery_id, "FAILED", error_category="INVALID_CREDENTIALS",
                             error_message=f"Telegram HTTP {exc.code}", delivery_method=delivery_method)
            elif exc.code >= 500 and event.get("two_level"):
                self._update(delivery_id, "AMBIGUOUS", error_category="HTTP_OUTCOME_UNKNOWN",
                             error_message=f"Telegram HTTP {exc.code}", delivery_method=delivery_method)
            elif exc.code == 429 or exc.code >= 500:
                self._retry_or_fail(delivery_id, attempt, "HTTP_TRANSIENT", f"Telegram HTTP {exc.code}",
                                    delivery_method=delivery_method)
            else:
                self._update(delivery_id, "FAILED", error_category="HTTP_REJECTED",
                             error_message=f"Telegram HTTP {exc.code}", delivery_method=delivery_method)
            return
        except (TimeoutError, URLError, OSError) as exc:
            category = "NETWORK_TIMEOUT" if isinstance(exc, TimeoutError) or "timeout" in type(exc).__name__.lower() else "NETWORK_OUTCOME_UNKNOWN"
            if self.retry_ambiguous and not event.get("two_level") and attempt <= self.retries:
                self._retry_or_fail(delivery_id, attempt, "AMBIGUOUS_RETRY_OPT_IN", category,
                                    ambiguous=True, delivery_method=delivery_method)
            else:
                self._update(delivery_id, "AMBIGUOUS", error_category=category,
                             error_message="Telegram outcome is unknown; automatic retry withheld to avoid duplicates",
                             delivery_method=delivery_method)
            return
        except Exception as exc:
            self._update(delivery_id, "FAILED", error_category="REQUEST_ERROR",
                         error_message=type(exc).__name__, delivery_method=delivery_method)
            return
        try:
            payload = json.loads(response_text)
        except json.JSONDecodeError:
            self._update(delivery_id, "AMBIGUOUS", error_category="ACK_INVALID",
                         error_message="Telegram response could not be parsed; automatic retry withheld",
                         delivery_method=delivery_method)
            return
        message_id = payload.get("result", {}).get("message_id") if isinstance(payload, dict) else None
        if status_code == 200 and isinstance(payload, dict) and payload.get("ok") is True and isinstance(message_id, int):
            self._update(delivery_id, "DELIVERED", telegram_acknowledged_at=utc_now(),
                         telegram_message_id=message_id, delivery_method=delivery_method)
            return
        api_code = payload.get("error_code") if isinstance(payload, dict) else None
        message = f"Telegram API rejected delivery (code {api_code})" if api_code else "Telegram API rejected delivery"
        self._update(delivery_id, "FAILED", error_category="TELEGRAM_REJECTED", error_message=message,
                     delivery_method=delivery_method)

    def _retry_or_fail(self, delivery_id: str, attempt: int, category: str, message: str,
                       ambiguous: bool = False, delivery_method: str = "") -> None:
        """Schedule bounded exponential retry or mark terminal failure."""
        if attempt > self.retries:
            self._update(delivery_id, "FAILED", error_category=category, error_message=message,
                         delivery_method=delivery_method)
            return
        delay = min(300.0, 0.5 * (2 ** max(0, attempt - 1)))
        retry_at = datetime.fromtimestamp(time.time() + delay, timezone.utc).isoformat(timespec="microseconds")
        status = "RETRY_PENDING"
        if ambiguous and not self.retry_ambiguous:
            status, retry_at = "AMBIGUOUS", ""
        self._update(delivery_id, status, error_category=category, error_message=message,
                     next_attempt_at=retry_at, delivery_method=delivery_method)
        if status == "RETRY_PENDING":
            self.wakeup.set()

    def _update(self, delivery_id: str, status: str, *, telegram_acknowledged_at: str = "",
                error_category: str = "", error_message: str = "", next_attempt_at: str = "",
                telegram_message_id: Optional[int] = None, delivery_method: str = "") -> None:
        """Update one delivery state atomically."""
        with self._connection() as conn:
            table = "equipment_deliveries" if delivery_id.startswith("equipment-") else "alert_deliveries"
            conn.execute(f"""UPDATE {table} SET status=?,telegram_acknowledged_at=?,
                error_category=?,error_message=?,next_attempt_at=?,
                telegram_message_id=COALESCE(?, telegram_message_id),
                delivery_method=COALESCE(?, delivery_method) WHERE delivery_id=?""",
                (status, telegram_acknowledged_at or None, error_category or None,
                 error_message[:500] or None, next_attempt_at or None,
                 telegram_message_id, delivery_method or None, delivery_id))

    def close(self, timeout: float = 10.0) -> bool:
        """Stop accepting work and wait boundedly for an active request to finish.

        Pending work remains in SQLite for startup recovery. Return false if a network
        request did not finish within the shutdown timeout.
        """
        self.accepting = False
        self.stop_event.set()
        self.wakeup.set()
        if self.thread is None:
            return True
        self.thread.join(timeout=max(0.0, timeout))
        return not self.thread.is_alive()

