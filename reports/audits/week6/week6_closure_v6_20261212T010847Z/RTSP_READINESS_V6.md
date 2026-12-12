# FireWatch Week 6 · V6 RTSP 4-Stream Readiness Audit (`week6_closure_v6_20261212T010847Z`)

**Status:**
- **Architecture & Loopback RTSP Integration:** `PASS (TESTED — FILE_REPUBLISHED_OVER_LOOPBACK_RTSP)`
- **Physical 4-Camera Production Deployment & >= 2h Continuous Soak:** `BLOCKED / NOT_RUN` (No 4 authorized physical RTSP streams provided; `inference_fps` under `CameraManager`'s current serial B=1 `infer_lock` architecture reached `5.60–5.67 FPS/cam` on GPU loopback vs `>= 15 FPS/cam` MT5 GPU target).

## 1. Source Audit of Production Multi-Stream Pipeline

Audited `src/camera_manager.py`, `src/detector.py`, `src/database.py`, `src/telegram_alerts.py`, `src/week7_api.py`, and associated unit tests:
- **RTSP Connection & Timeouts (`open_opencv_capture`, lines 404–453):** Forces TCP transport & low-delay FFmpeg capture options (`rtsp_transport;tcp|fflags;nobuffer|flags;low_delay|stimeout;5000000|rw_timeout;5000000`) plus OpenCV `OPEN/READ_TIMEOUT_MSEC = 5000` and `BUFFERSIZE = 1`; credentials masked via `mask_rtsp_credentials`.
- **Worker Lifecycle & Cleanup (`CameraStreamWorker._start` / `_stop` / `_run_loop`):** Distinct `capture` (`_run_loop`) and `inference` (`_infer_loop`) threads; `_stop()` joins both threads with timeout escalation and releases `cv2.VideoCapture` deterministically while raising if orphaned threads remain live.
- **Disconnect / Reconnect:** Live RTSP loss resets `verifier`, `tracker`, and `features_extractor`, enters `RECONNECTING` with bounded `reconnect_attempts <= max_reconnect_attempts`, and cancels waits promptly via `stop_event`.
- **Per-Camera Isolation & Queue Bounding:** Each `CameraStreamWorker` owns isolated `ByteTrackAdapter(per_class=True)`, `TemporalFeatureExtractor(history_size=12)`, and `TemporalVerifier` state. Latest-frame overwrite avoids unbounded backlog (`queue_depth <= 1`), gated by FIFO `InferenceAdmission` + `SharedFireSmokeDetector.infer_lock`.
- **Persistence & Alerts:** Event rows write to SQLite via `EventDatabase` / `AlertManager` with unique IDs (verified up to 32 concurrent threads in `tests/test_week7_database.py`), snapshot location binding, and durable `TelegramAlertDispatcher` delivery states (`alert_deliveries` foreign-key constraint).
- **Important Architectural Bottleneck for MT5 (`>= 15 FPS/cam` GPU):** `CameraManager._infer_loop` acquires `infer_lock` serially one frame at a time (`B=1` PyTorch `predict()`), yielding `~22.5 FPS` total (`~5.6 FPS/cam` across 4 streams in V6 loopback). Reaching `>= 15 FPS/cam` concurrently across 4 RTSP cameras on GPU (like V6's `20.80–25.48 FPS/cam` ORT CUDA B=4 E2E result) requires batch-4 shared inference integration or faster B=1 runtime binding before 2h physical soak.

## 2. Fresh V6 4-Stream Loopback Verification ([camera_metrics.json](raw/rtsp_v6/rtsp_metrics_20261212_084652_5231074c/camera_metrics.json))

- **Command Scope:** `ALERTS_ENABLED=false` (isolated DB + notifications disabled), `MediaMTX v1.21.4` on `127.0.0.1:8554`, 4 FFmpeg TCP publishers looping `datasets/negative_videos/VN_NEG_03.mp4` (`SHA-256 = 25fda9ea...`), checkpoint M0 `best.pt` on `RTX 4050 GPU FP16`, measured `15.0s` (`exit=0`, `status=PASS_METRICS`).
- **Per-Stream Metrics:**
  - `CAM-10` (`cam1`): decoded `450` (`30.00 FPS`), inferred `84` (`5.60 FPS`), E2E latency `63.0 ms`, reconnects `0`, final state `CONNECTED`.
  - `CAM-11` (`cam2`): decoded `450` (`30.00 FPS`), inferred `85` (`5.67 FPS`), E2E latency `79.0 ms`, reconnects `0`, final state `CONNECTED`.
  - `CAM-12` (`cam3`): decoded `450` (`30.00 FPS`), inferred `85` (`5.67 FPS`), E2E latency `78.0 ms`, reconnects `0`, final state `CONNECTED`.
  - `CAM-13` (`cam4`): decoded `450` (`30.00 FPS`), inferred `84` (`5.60 FPS`), E2E latency `62.0 ms`, reconnects `0`, final state `CONNECTED`.

## 3. Physical Deployment Gaps (`NOT_RUN` / `BLOCKED`)

1. Four real physical RTSP cameras (distinct outdoor/indoor scenes) via secret references.
2. Live network disconnect/reconnect cable-pull & timeout chaos test on physical streams.
3. Full `>= 2h` soak tracking memory RSS/VRAM stability, SQLite WAL growth, Telegram alert latency `<= 5s`, and batch-4 GPU throughput optimization if targeting `>= 15 FPS/cam` via `MultiCameraManager`.
