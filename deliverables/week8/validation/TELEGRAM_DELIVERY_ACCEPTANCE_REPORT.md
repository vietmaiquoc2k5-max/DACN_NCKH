# Telegram Real-Photo Delivery Acceptance Report

- **Branch & Source SHA:** `week8/final-integration-closure` @ `0a48dfcc0de9be0fe2d359bac523d34aa6a2cc4e`
- **Base `main` / Merge Base:** `5b0034aea227a8832ee8b84840d3a8f70a3d34b0` (`ahead 8, behind 0`)
- **Final Telegram Verdict:** `USER_CONFIRMED / BLOCKED` (no live staging trials executed without explicit user authorization and service credentials)
- **Scientific Gate:** Unchanged (`BLOCKED`, `phase_3_eligible = false`, `OP = PROVISIONAL`, `MT5 = PARTIAL`)

---

## 1. Phase A — Existing Implementation Audit & Root Cause

Audited `src/telegram_alerts.py`, `src/database.py`, `alert_manager.py`, `src/notifications.py`, `src/camera_manager.py`, `src/temporal_verifier.py`, `src/week7_api.py`, and `web_app.py`:
- **Preserved correctly:** `event_id` (`alert_logs.id`) and `camera_id` (`camera_name`) remain stable; `event_confirmed_at`, `queued_at`, `attempt_started_at`, and `telegram_acknowledged_at` are recorded separately; `sendPhoto` is used when JPEG snapshot decodes cleanly (`sendMessage` fallback when absent); `event_location_records` stores an immutable per-event location snapshot; credentials are never logged or stored in SQLite; `AMBIGUOUS` outcomes are withheld from automatic retry.
- **Root Cause of Missing Receipt:**
  1. `alert_deliveries` previously parsed Telegram's `result.message_id` only to validate `200 OK`, discarding `telegram_message_id` and `delivery_method` (`sendPhoto` vs `sendMessage`) instead of persisting them.
  2. No receipt collector/verifier tooling or phone-side timing protocol existed, and `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` are unset in this environment (`HAS_TOKEN=False, HAS_CHAT_ID=False`), leaving only an uninstrumented user statement (`USER_CONFIRMED`).

---

## 2. Phase B — Additive Persistence & Receipt Tooling

- **`src/telegram_alerts.py`:** Added nullable columns `telegram_message_id INTEGER` and `delivery_method TEXT` to `alert_deliveries` (with `ALTER TABLE` backward-compatible migration) and persisted both on delivery updates without altering retry, ambiguity, or redaction behavior.
- **`scripts/collect_telegram_receipt.py`:** Read-only SQLite extractor (`mode=ro`) producing 29-field receipts conforming to [TELEGRAM_RECEIPT_SCHEMA.json](TELEGRAM_RECEIPT_SCHEMA.json) without fabricating missing timestamps.
- **`scripts/verify_telegram_receipt.py`:** Enforces timezone-aware ISO 8601, timestamp ordering (`confirmed <= queued <= attempt_started`), non-negative durations, latency arithmetic, read-only DB cross-check, evidence SHA-256 verification, `sendPhoto` requirement, duplicate `run_id` rejection, `AMBIGUOUS` -> `BLOCKED`, and `INCONCLUSIVE_TIMING` when uncertainty crosses `5.0s`.

---

## 3. Automated Test Results (Mocked Telegram Network)

Executed on `0a48dfcc0de9be0fe2d359bac523d34aa6a2cc4e`:
```text
pytest -v -rs tests/test_telegram_receipt.py tests/test_week7_telegram.py tests/test_week7_telegram_management.py tests/test_telegram_location_alerts.py tests/test_telegram_reconnect.py tests/test_notifications.py tests/test_week7_database.py tests/test_week7_camera.py
```
- **Result:** `84 passed, 1 warning in 8.07s`, **exit code `0`** (`0` failed, `0` skipped; includes all 19 new cases in `tests/test_telegram_receipt.py` + 65 existing Telegram, notification, database, and camera regression tests).

---

## 4. Live Device Metrics Summary (Pre-Authorization)

- **Total attempted events:** `0`
- **Photo deliveries verified:** `0`
- **Failed deliveries:** `0`
- **Ambiguous deliveries:** `0`
- **Inconclusive timing trials:** `0`
- **Mean / Median / Max latency / Proportion <= 5s:** `null` (`0 / 0` — awaiting human authorization and credentials to execute the 5-trial protocol in [TELEGRAM_LIVE_TEST_PLAN.md](TELEGRAM_LIVE_TEST_PLAN.md)).

