# Remaining Human Actions for Week 8 Closure

Branch: `week8/final-integration-closure` (`1fb3ce73b31b7e07bb74cf6663431b2718498f78`)  
Base `main`: `5b0034aea227a8832ee8b84840d3a8f70a3d34b0`

---

## 1. MediaMTX Production Key Retirement & History Decision (Security Blocker)
- **Staging status:** New loopback TLS key/cert verified in V6 (`b50de70411263c73ddbc8e25d0a51859781fcaeb3ee1d2b989479d819885cc21`).
- **Production status:** `NOT_VERIFIED` — exposed `auto.key` / `auto.crt` from historical commit `cfb69aac` (`49033b7da0365d4c726520f1895a2b76cacb451e579f027f52395ed0cf97cad6`) still requires administrator evidence:
  1. Inventory all production/staging hosts, proxies, and RTSP/HLS/WebRTC clients.
  2. Rotate certificates/keys, remove trust/pinning for the exposed cert, and record sanitized UTC verification (`openssl s_client ... -verify_return_error`).
  3. Decide whether Git history filtering is required and approve untracking of `telegram_test_error.txt` and `telegram_test_result.txt` if desired.

## 2. Docker Build & Smoke Test (Host with Docker Engine)
Docker Engine is **not installed** on this Windows host (`DOCKER_NOT_INSTALLED`, status `BLOCKED_ENVIRONMENT`).  
Note also that `Dockerfile` installs `requirements.txt` only; if ONNX CPU mode is used inside the container, include `requirements-onnx.txt` or mount/install `onnxruntime==1.23.2`.

Run on a host with Docker Engine + Compose v2:
```bash
export FIREWATCH_MODEL_HOST_PATH=/path/to/best.pt
docker compose config
docker compose build
docker compose up -d
# Open http://127.0.0.1:8501 in a browser or headless session to initialize the station
curl -fsS http://127.0.0.1:8000/health
docker compose ps
docker compose down
```

## 3. Demo Video Recording (180–300 Seconds)
Status: `PENDING_RECORDING`. Follow [DEMO_VIDEO_PLAN.md](../DEMO_VIDEO_PLAN.md):
- Record 180–300s in an isolated DB (`FIREWATCH_DB_PATH` clean) showing SHA, `MANUAL START`, 1/4/9 layout, `TemporalVerifier` `SUSPECT -> FIRE`, SQLite ACK/dismiss, disconnect/reconnect, mock/approved alert, and `CLOSURE_INTEGRATION_RECEIPT.json` metrics (`Gate = BLOCKED`, `OP = PROVISIONAL`).
- Verify duration and hash after recording:
```powershell
ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 <demo.mp4>
Get-FileHash <demo.mp4> -Algorithm SHA256
```

## 4. Machine-Verifiable Telegram Delivery Receipt
Status: `USER_CONFIRMED` (user confirmed real photo received within 5s, but no machine receipt exists on disk).  
When authorized to run a live staging test (never commit tokens/chat IDs):
1. Save a sanitized receipt JSON (e.g., `deliverables/week8/validation/TELEGRAM_RECEIPT.json`) containing:
```json
{
  "event_id": 1,
  "camera_id": "CAM-01",
  "confirmed_timestamp_utc": "2026-12-05T16:00:00Z",
  "phone_received_timestamp_utc": "2026-12-05T16:00:03Z",
  "latency_s": 3.0,
  "screenshot_sha256": "<sha256-of-redacted-screenshot>"
}
```
2. Verify offline:
```bash
python -c "import json, datetime as dt; d=json.load(open('deliverables/week8/validation/TELEGRAM_RECEIPT.json')); t1=dt.datetime.fromisoformat(d['confirmed_timestamp_utc'].replace('Z','+00:00')); t2=dt.datetime.fromisoformat(d['phone_received_timestamp_utc'].replace('Z','+00:00')); lat=(t2-t1).total_seconds(); assert 0 <= lat <= 5.0 and abs(lat-d['latency_s'])<0.5; print('RECEIPT_OK latency_s=', lat)"
```

## 5. ONNX Binary Distribution & Supervisor Sign-Off
- Publish `firewatch-best-416.onnx` (`12,157,476` B, SHA-256 `4b8db0e59711ae640703034b8431e6a0a874be18b93f8c3d51a1d192b1411b18`) via an approved release asset channel (do not commit raw `.onnx` to Git) and verify on target machines with `python scripts/export_verified_onnx.py --verify-only <path>`.
- Obtain GVHD review and signature on [SUPERVISOR_ACCEPTANCE.md](../SUPERVISOR_ACCEPTANCE.md).
- Complete independent scientific Gate prerequisites before any Phase 3 run or OP promotion.

