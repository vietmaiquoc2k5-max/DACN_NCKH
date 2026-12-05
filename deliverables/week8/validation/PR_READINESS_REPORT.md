# PR Readiness Report: `week8/final-integration-closure` → `main`

- **Source Branch:** `week8/final-integration-closure` (`1fb3ce73b31b7e07bb74cf6663431b2718498f78`)
- **Target Branch:** `origin/main` (`5b0034aea227a8832ee8b84840d3a8f70a3d34b0`)
- **Merge Base:** `5b0034aea227a8832ee8b84840d3a8f70a3d34b0`
- **Divergence:** `ahead 6, behind 0` (clean fast-forward / 0 textual merge conflicts)
- **PR Compare URL:** https://github.com/vietmaiquoc2k5-max/DACN_NCKH/compare/main...week8/final-integration-closure

---

## 1. Integration Scope Across Subsystems

Compared `origin/main@5b0034ae` against `origin/week8/final-integration-closure@1fb3ce73` (`14` non-deliverable files changed: `+714 / -58` lines):
- **Inference Admission & Detector (`src/inference_admission.py`, `src/detector.py`):** Unified `InferenceAdmission` (FIFO, `max_waiting=16`, `cancel_event`) inside `SharedFireSmokeDetector.acquire_inference_slot` / `release_inference_slot`, avoiding stacked schedulers, deadlocks, or double releases.
- **Camera Lifecycle (`src/camera_manager.py`):** Kept `CameraStreamWorker` start-to-start sleep pacing restricted to local files (`if is_file:`), eliminating live RTSP `slow-reader` stalls (`0` H.264 errors and `0` MediaMTX discards over `7200.384s` soak on `cd404ea4`).
- **ONNX CPU Backend (`src/onnx_cpu_model.py`, `requirements-onnx.txt`, `scripts/export_verified_onnx.py`):** Explicit `CPUExecutionProvider` with strict SHA-256 verification (`4b8db0e5...`), `disable_fallback()`, `416x416` LetterBox, `{0: "SMOKE", 1: "FIRE"}`, and `setuptools>=77.0.3` dependency lock.
- **CI & Hygiene (`.github/workflows/ci.yml`, `.gitignore`):** Preserved both `unittest` jobs, added `setuptools>=77.0.3` + `pip check` + `pytest -v -rs` for scheduler, detector, ONNX, webcam, camera, API, and Week 6 infra; added `*.onnx` ignore rule.
- **Unchanged vs `main` (`5b0034ae`):** `src/temporal_verifier.py`, `src/week7_api.py`, `src/database.py`, `src/telegram_alerts.py`, `web_app.py`, `Dockerfile`, and `docker-compose.yml` have 0 conflicting edits.

---

## 2. CI & Provenance Status
- **Remote GitHub Actions on `1fb3ce73`:** `0` runs (`ci.yml` triggers on `push`/`pull_request` to `main`/`master`; opening the PR will trigger GitHub Actions automatically).
- **Local Verification:** All local CI `unittest` and `pytest` suites pass on `1fb3ce73` (see [FINAL_CI_RECEIPT.json](FINAL_CI_RECEIPT.json)); runtime code (`src/`, `best.pt`) is identical to `cd404ea4` (`git diff cd404ea4..1fb3ce73 -- src/ best.pt` empty).

---

## 3. Proposed PR Description

```markdown
## Summary
Week 8 final integration closure merging verified `InferenceAdmission` scheduling, `OnnxCpuModel` CPU backend, RTSP `CameraStreamWorker` H.264 pacing fix, CI pytest coverage, and synchronized Week 8 deliverables/receipts onto `main`.

## Technical Acceptance Scope
- **Technical Integration:** `READY_FOR_PR_REVIEW` (ahead 6 / behind 0 vs `main@5b0034ae`, 0 conflicts).
- **Tested Runtime SHA (`cd404ea4` -> `1fb3ce73` runtime diff = 0):**
  - 4-RTSP GPU FP16: `20.74–20.97 FPS` (30 FPS source); ONNX CPU (`416x416`): `10.65–10.86 FPS`.
  - 7,200.384s soak: `21.036 FPS` slowest stream, `0` H.264 errors, `0` MediaMTX discards, `sqlite_quick_check = ok`.

## Explicit Scientific & Release Blockers (Unchanged)
- **Scientific Gate:** `BLOCKED` (`phase_3_eligible = false`, `OP = PROVISIONAL`, `MT5 = PARTIAL`).
- **MediaMTX Production Key Retirement:** `NOT_VERIFIED` (staging key rotated in V6; production admin evidence & history decision pending).
- **Docker:** `BLOCKED_ENVIRONMENT` (no Docker Engine on build host).
- **Demo Video:** `PENDING_RECORDING` (180–300s).
- **Telegram Phone Receipt:** `USER_CONFIRMED` (machine-verifiable receipt with event/camera/timestamps/latency pending).
- **ONNX Binary (`firewatch-best-416.onnx`):** Verified locally (`4b8db0e5...`), `.gitignore`d; requires approved release asset channel.
- **Supervisor Acceptance:** `PENDING_SIGNATURE`.
```

