# Task 5 — Alert Delivery Verification Report (2026-12-24)

## 1. Pipeline Verification (`Detection → TemporalVerifier → SQLite → Dispatcher → Telegram/Email`)

All unit and integration paths were verified in `full_regression_v2.log` (`1,690 passed, 0 failed, exit 0`):

- **Snapshot with bounding box, Event ID, Camera ID, Timestamp:** `VERIFIED` (`test_dashboard_system.py`, `test_alarm_response.py`).
- **Deduplication & SQLite persistence:** `VERIFIED` (`test_week7_database.py`, `test_alarm_response.py`).
- **Per-camera GPS & floor isolation (no cross-camera leakage):** `VERIFIED` (`test_telegram_event_floor.py`, `test_two_level_integration.py`, `test_week7_api.py`).
- **Level-2 vs Voice V1 caption fix applied in V2:** Restored `with_summary()` in `src/telegram_alerts.py` for non-Level-2 events while keeping Level-2 (`AUTO`/`HUMAN`) strictly scoped to the event's own floor (`test_voice_v1.py` + `test_telegram_event_floor.py` both `PASS`).
- **Bounded timeout, retry, non-blocking dispatch, explicit `SENT`/`FAILED`/`AMBIGUOUS` states:** `VERIFIED` via mocked transport tests (`test_week7_telegram_alerts.py`, `test_web_app_ui_v3.py`, `scripts/dispatch_email.py` tests).

## 2. Live Field Delivery to Phone (`≤ 5 s` Target)

- **Status:** **`BLOCKED` (`DEFERRED_BY_USER` — Missing Live Credentials & Phone Receipt)**
- **Distinction maintained:** API acknowledgment (`HTTP 200` / `test_id`) is NOT treated as proof of photo arrival on a physical phone within `≤ 5 s`.
- **Owner Action Required to Unblock:**
  1. Configure `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` in local `.env` (never commit).
  2. Start FireWatch web (`python firewatch.py web`), open **Kết nối Telegram**, click **Kiểm tra kết nối và bật cảnh báo**, and trigger one authorized test event.
  3. Record both the `event_confirmed_at` UTC timestamp in SQLite and the observed arrival time on the phone (screenshot + elapsed seconds ≤ 5.0 s).
