# Telegram Live Photo Delivery Test Plan & Device Timing Protocol

- **Source SHA:** `0a48dfcc0de9be0fe2d359bac523d34aa6a2cc4e`
- **Checkpoint SHA-256:** `b91633799ceb052c814b4f8b77a37efc9a40f002d528df97d74463585fa4f28f` (`best.pt`, provisional OP)
- **Live Test Status:** `PENDING_HUMAN_AUTHORIZATION` (`TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` unset; zero real messages sent)

---

## 1. Device Timing Protocol (Phase C)

1. **Clock Synchronization:** Synchronize both the Windows host (`w32tm /query /status`) and the designated phone (network/NTP automatic time) immediately before the test window. Record timezone, clock source, measured `clock_offset_ms`, and conservative `timing_uncertainty_ms`.
2. **Acceptable Arrival Evidence:**
   - Use an external synchronized camera/recording showing both the host clock/confirmation boundary and the phone screen, OR approved device-side instrumentation with sub-second timestamps.
   - **Insufficient Evidence:** A Telegram screenshot showing only `HH:MM` (minute-level) cannot establish a `<= 5.0s` threshold.
   - **Server vs Device Distinction:** `telegram_acknowledged_timestamp_utc` and Telegram server message `date` are API/server timestamps, **not** physical phone receipt.
   - **Conservative Upper Bound:** If human observation/ACK is used as an upper bound, include reaction delay + clock uncertainty in `timing_uncertainty_ms`. If `phone_delivery_latency_s <= 5.0` but `phone_delivery_latency_upper_bound_s > 5.0`, the trial verdict is `INCONCLUSIVE_TIMING`.

---

## 2. Live Staging Test Procedure (Phase D — 5 Independent Trials)

> **Authorization Gate:** Do NOT run until the user explicitly approves the test destination, test window, and 5-message count. Never paste tokens into chat or commit them.

1. **Isolated Staging Environment:**
   - Load `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` from the authorized service environment only.
   - Use an isolated SQLite DB (`FIREWATCH_DB_PATH` temporary path) and approved video fixtures (no real fires; label synthetic fixtures `SYNTHETIC_INTEGRATION_TEST` and prefix all test captions with `FIREWATCH TEST — NOT A REAL FIRE`).
2. **Pre-Flight Connection Check:** Run the built-in service-credential connection test (`send_test_message`) before enabling alerts.
3. **Execute 5 Independent Trials & Collect Receipts:**
   - Record all 5 attempted trials (including failures or `AMBIGUOUS` outcomes; never silently resend `AMBIGUOUS` deliveries).
   - For each trial `i = 1..5`, collect and verify:
     ```powershell
     python scripts/collect_telegram_receipt.py --db <isolated_alerts.db> --event-id <id> --run-id telegram-live-0<i > --checkpoint-sha256 b91633799ceb052c814b4f8b77a37efc9a40f002d528df97d74463585fa4f28f --phone-received-utc <ISO8601_UTC> --photo-received true --photo-evidence <redacted_screenshot.png> --timestamp-evidence-source <source> --clock-offset-ms <offset> --timing-uncertainty-ms <uncertainty> --reviewer-confirmation --output <receipt_i.json>
     python scripts/verify_telegram_receipt.py --receipt <receipt_i.json> --db <isolated_alerts.db>
     ```
   - Store raw screenshots/recordings in `D:\workspace\FIREWATCH_PRIVATE_ARCHIVE\` (redacting chat IDs, tokens, GPS, personal chats) and commit only sanitized receipts.

