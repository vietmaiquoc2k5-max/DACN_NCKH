# Remaining Human Actions for Week 8 Closure

Branch: `week8/final-integration-closure` (CI SHA: `1fb3ce73b31b7e07bb74cf6663431b2718498f78`, Document Head: `521d01fd31aff0b028dda9fa3e3cf4365065d1bf`)
Base `main`: `5b0034aea227a8832ee8b84840d3a8f70a3d34b0`

---

## 1. MediaMTX Local Teammate Check, `auto.key` ACL & History Decision
- **Production scope:** `PRODUCTION_NOT_APPLICABLE` (`USER_CONFIRMED` — FireWatch never deployed MediaMTX to VPS, production servers, or external systems).
- **This workstation:** `NOT_FOUND_LOCALLY` ([MEDIAMTX_DEPLOYMENT_INVENTORY.json](MEDIAMTX_DEPLOYMENT_INVENTORY.json)); V6 staging loopback cert replaced (`b50de704...`).
- **Remaining actions:**
  1. Any teammate who ran MediaMTX on another personal machine must run the short check in [MEDIAMTX_HUMAN_CONFIRMATION.md](MEDIAMTX_HUMAN_CONFIRMATION.md) (`external_member_devices: NOT_VERIFIED`, not auto-PASS).
  2. Decide whether Git history filtering for `cfb69aac` is required and approve untracking `telegram_test_error.txt` / `telegram_test_result.txt`. (Local unused `auto.key`/`auto.crt` cleanup is already `COMPLETED` per [MEDIAMTX_LOCAL_KEY_CLEANUP_RECEIPT.json](MEDIAMTX_LOCAL_KEY_CLEANUP_RECEIPT.json).)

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

## 5. ONNX Binary Internal Distribution & Supervisor Sign-Off
- Internal ZIP prepared (not public, `drive_uploaded: false`, `cross_machine_verified: false`): `D:\workspace\FIREWATCH_PRIVATE_ARCHIVE\firewatch-onnx-416-internal-v1.zip` (`10,548,205` B, SHA-256 `ccfd2c3f19d9c1ff70554406578dda09785904ac51e231500594f2ece664fa25`, containing the 5 verified files including `firewatch-best-416.onnx` `4b8db0e5...`). Verify on target machines with `python verify_onnx_package.py` or `python scripts/export_verified_onnx.py --verify-only <path>`.
- Obtain GVHD review and signature on [SUPERVISOR_ACCEPTANCE.md](../SUPERVISOR_ACCEPTANCE.md).
- Complete independent scientific Gate prerequisites before any Phase 3 run or OP promotion.

