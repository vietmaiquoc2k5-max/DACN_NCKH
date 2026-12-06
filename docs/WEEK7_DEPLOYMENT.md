# Week 7 Deployment Guide

## Local run

1. Copy `.env.example` to `.env`. Replace the sample API token with a long random
   secret, choose an existing checkpoint with `FIREWATCH_MODEL_PATH`, and
   configure exact `FIREWATCH_RTSP_HOSTS` entries for any RTSP sources. Local
   Python entry points load this project-root `.env`; variables already present
   in the process environment take precedence. Docker Compose reads `.env` using
   its `env_file` setting.
2. Install `requirements-dev.txt` when running tests.
3. Launch the Streamlit dashboard with `streamlit run web_app.py`. It creates one
   shared `MultiCameraManager` and starts an embedded FastAPI service on
   `FIREWATCH_API_HOST:FIREWATCH_API_PORT` (default `127.0.0.1:8000`). The API and
   dashboard therefore read and control the same manager, workers, detector, and
   database within that process. Do not also launch a standalone API process on
   the same port/database expecting shared in-memory workers.
4. Dashboard startup leaves camera workers disconnected. Configure and explicitly
   Connect each camera. WebSocket clients first obtain a short-lived ticket via
   the authenticated management API; the long-lived bearer token stays out of
   WebSocket URLs.

For authenticated RTSP cameras, set a variable such as
`CAMERA_RTSP_CAM01=rtsp://user:password@camera.internal/live` in `.env`, allowlist
`camera.internal`, and save the camera source as `env:CAMERA_RTSP_CAM01`. Do not
enter credential-bearing URLs in the dashboard. Local video paths must remain
inside the repository for API registration.

## Telegram alerts

Set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` in `.env` or the service
environment. The Telegram dashboard page never saves a bot token; restart the
service after changing credentials. The enabled/disabled switch is a nonsecret
SQLite setting. On the Telegram page, one button tests the service credentials
and enables event notifications. Test messages use a separate history table and
never create fire events. Tests are rate-limited to one request every 30 seconds
and send an explicitly labeled Telegram message.

The page uses `FIREWATCH_API_TOKEN` from the service environment internally, so
operators do not have to re-enter it. Keep the dashboard bound to localhost or
behind an authenticated reverse proxy when accessed remotely.
The status indicator reports `READY` only after an event delivery API
acknowledgment; merely setting a token is not a connection check.

Per-camera Telegram switches control notification delivery only. Confirmed event
rows and detector behavior remain unchanged when a camera or the global Telegram
dispatcher has alerts disabled.

## Docker and MediaMTX simulation

1. Set `FIREWATCH_MODEL_HOST_PATH` in `.env` to a verified checkpoint. Compose
   mounts it read-only as `/models/firewatch.pt` by default. For the approved
   ONNX CPU export set `FIREWATCH_MODEL_FILENAME=firewatch-best-416.onnx`.
2. Use a staging-only `.env` and project name. See the
   [Docker commands and readiness checks](../README.md#kiểm-checkpoint-và-chạy-docker-staging).
   Open the dashboard before checking the embedded API. For the ONNX smoke run,
   require `status=ok`, `model.loaded=true` and `model.backend=onnx-cpu`.
3. The dashboard listens on 8501 and embedded API on 8000. MediaMTX listens on
   8554. SQLite data and snapshots use named volumes. Compose binds these ports
   to localhost by default; for remote access, put the dashboard behind an
   authenticated TLS reverse proxy and adjust the host bindings deliberately.
4. Publish four authorized local test-video replays using FFmpeg, for example:

   ```powershell
   ffmpeg -re -stream_loop -1 -i videovietnam\VN_POS_01.mp4 -c copy -f rtsp rtsp://127.0.0.1:8554/cam1
   ffmpeg -re -stream_loop -1 -i videovietnam\VN_POS_01.mp4 -c copy -f rtsp rtsp://127.0.0.1:8554/cam2
   ffmpeg -re -stream_loop -1 -i videovietnam\VN_POS_01.mp4 -c copy -f rtsp rtsp://127.0.0.1:8554/cam3
   ffmpeg -re -stream_loop -1 -i videovietnam\VN_POS_01.mp4 -c copy -f rtsp rtsp://127.0.0.1:8554/cam4
   ```

5. Allowlist `mediamtx`, register `rtsp://mediamtx:8554/cam1` through `cam4`,
   and explicitly connect each. These are simulated RTSP streams, not physical
   camera validation.

## CPU and GPU

The image uses its installed PyTorch/Ultralytics runtime. GPU use requires a
compatible NVIDIA container runtime and CUDA-enabled PyTorch build. Measure CPU
and GPU throughput on the target deployment; application settings and FPS caps
do not demonstrate throughput.

## Tests and stability run

Run `python -m compileall src scripts web_app.py alert_manager.py` and
`python -m pytest -q`. RTSP and performance tests are opt-in and marked in
`pytest.ini`. Real Telegram tests require authorized credentials and must be run
separately from mocked unit tests.

The stability acceptance harness requires four source references and at least
7,200 seconds:

```powershell
python scripts/benchmark_week7_stability.py --duration-seconds 7200 `
  --source env:CAMERA_RTSP_CAM01 --source env:CAMERA_RTSP_CAM02 `
  --source env:CAMERA_RTSP_CAM03 --source env:CAMERA_RTSP_CAM04
```

It writes environment metadata, camera metric samples, event timing samples, and
a summary under `runs/benchmarks/week7/`. An interrupted run is recorded as
incomplete. Do not infer physical-camera validation from replay streams or claim
two-hour completion without the generated summary.
