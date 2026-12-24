# Task 4 — Four-Camera RTSP & 2-Hour Soak Test Report (2026-12-24)

## 1. Verified Archived Staging Soak Evidence (Reused Without Fabrication)

Per `reports/audits/final_closure_v7_1/SOAK_V71.json` and `reports/audits/final_closure_v7_2/SYSTEM_ACCEPTANCE_REPORT.md` (verified against 52 Git blobs; runtime capture/inference/worker paths unchanged by V2 fixes):

- **Duration:** `7,200.140 s` (2.00 hours) across **4 concurrent synthetic RTSP streams** (`CAM-10`..`CAM-13`, MediaMTX loopback, H.264 320×240, PyTorch FP16 `imgsz=416`).
- **FPS:** Slowest stream **`22.876 FPS`** (≥ 15 FPS target), aggregate **`92.248 FPS`**, coverage `76.88%`, zero H.264 slow-reader errors.
- **Latency:** `p50 = 47 ms`, `p95 = 63–63.75 ms`.
- **Resources & Lifecycle:** Queue depth max `1`/stream (`4` GPU), peak RSS `1,900.11 MiB`, peak VRAM `1,027 MiB`, `0` leaked capture/inference/scheduler workers on cleanup, SQLite `ok`.
- **Docker ONNX CPU 4-RTSP (`DOCKER_ONNX_CPU_BENCHMARK_RECEIPT.json`):** Slowest stream **`9.727–10.044 FPS`** (≥ 5 FPS target), RAM `398.5–636.3 MiB`.

## 2. Status on Current V2 Revision (`audit/continuation-20261224`)

- **Unit & Isolation Regression (`PASS` in `full_regression_v2.log`):**
  - Per-camera tracker & temporal verifier isolation (`test_camera_tracker_isolation.py`): `PASS`.
  - Dashboard refresh without restarting camera workers (`test_web_app_ui_v3.py`, `test_voice_v1.py::test_tc31_33_refresh_and_close`): `PASS`.
  - Reconnect & error isolation (`test_dashboard_system.py`, `test_week7_camera_lifecycle.py`): `PASS`.
- **New 7,200 s Soak on `audit/continuation-20261224`:** **`NOT_RUN`** in this interactive session (requires a dedicated 2-hour unattended window with `mediamtx.exe` + FFmpeg + GPU). Local `mediamtx.exe` is present at `.tools/week6-scientific-blocker-20261224/staging-rtsp/mediamtx.exe` when owner schedules a fresh 2-hour soak.
- **AVI benchmarks are strictly NOT substituted for RTSP acceptance.**
