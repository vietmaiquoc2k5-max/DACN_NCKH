# FireWatch V2.1 — Runtime Correctness, GPU Optimization, and Benchmark Validation Report

- **Branch:** `optimization/firewatch-v2`
- **Base Commit (V2):** `a7a4d83a2cf9024ad3623885d167b1e45a1bb93c`
- **Main Base:** `3f9ee7d8858c18059e56915224c8f3715382bdb3` (`origin/main`)
- **Benchmark Receipt (V2.1):** [PERFORMANCE_BENCHMARK_RECEIPT_V2_1.json](PERFORMANCE_BENCHMARK_RECEIPT_V2_1.json) (`run_id`: `fw-v21-full-v21-1796641666`)
- **Historical Receipt (Preserved Unmodified):** [PERFORMANCE_BENCHMARK_RECEIPT.json](PERFORMANCE_BENCHMARK_RECEIPT.json)

## 1. Scientific Gate & Compliance

- **Scientific Gate:** `BLOCKED`
- **phase_3_eligible:** `false`
- **Operating Point:** `PROVISIONAL` (runtime provisional `K=2, N=8`; research provisional `K=3, N=8`, `conf_threshold=0.35`, `feature_threshold=0.02`, `alert_cooldown_sec=5.0`)
- **MT5:** `PARTIAL` (synthetic & local MediaMTX RTSP throughput verified; production field soak & Telegram delivery remain out of scope)
- **Telegram:** `DEFERRED_BY_USER`
- **Detection Accuracy Evaluation:** `NOT_RUN` (no retraining, no threshold tuning on Test, no ground-truth edits)
- **OpenVINO / TensorRT:** `NOT_AVAILABLE` (`NOT_INSTALLED`)

## 2. V2.1 Runtime & Correctness Fixes

1. **Unified Profile Schema & Effective Runtime (`src/config.py`, `src/camera_manager.py`, `web_app.py`):**
   - Separated `requested_profile` vs `effective_profile`, `effective_backend`, `effective_device`, and `warnings`.
   - Downgrades `GPU_*` profiles to `CPU_MAX_THROUGHPUT` with an explicit warning when CUDA is inactive or ONNX CPU is loaded (never claims CUDA on CPU).
   - `apply_performance_preset()` syncs `worker.config.inference_fps` for cameras without custom per-camera overrides (`_custom_fps_cameras`), persists the active profile to SQLite (`runtime_preferences`), and reloads the ORT session via `SharedFireSmokeDetector.reconfigure_onnx_threads()` **only** when `onnx_intra_op_threads` actually changes (never on JPEG quality or UI refresh edits).
2. **`VIDEO_TEST` Resolution Policy (`src/config.py`, `src/camera_manager.py`):**
   - Added `SystemSettings.high_res_video_test_demo` (default `True` for legacy compatibility; `False` for V2 profiles and controlled benchmarks).
   - Fixed-shape backends (`get_fixed_input_size() == 416` for ONNX) always stay at `416` even on `VIDEO_TEST`.
3. **Multi-Client Display & Frame Ownership Safety (`src/camera_manager.py`, `web_app.py`):**
   - `set_displayed_cameras(visible_cam_ids, client_id=..., ttl_sec=30.0)` tracks per-session visibility and applies the union across active clients; `clear_display_client()` removes disconnected clients; hidden cameras continue full AI inference and SQLite alert recording.
   - Alert snapshots in `_infer_loop` use `draw_annotations(..., inplace=False)` directly on the triggering `infer_input` frame so shared `latest_raw_bgr` is never mutated in place and alert snapshots never use stale throttled JPEGs.
4. **Telemetry Correctness (`src/detector.py`, `src/camera_manager.py`, `scripts/profile_firewatch_v2.py`):**
   - Added per-call `DetectionResult.lock_wait_ms` so concurrent cameras do not overwrite each other's lock-wait metric.
   - Separated `capture_normal_eof_loops` (looping video rewind) from `capture_frames_skipped_decode` (real decode failure), eliminated double-counting between `capture_frames_skipped_sampling` and `capture_frames_overwritten`, reset rolling latency/gap state on reconnect, and added `latency_sampling_method = "completed_inference_rolling_deque_120"`.
   - Fixed 64-bit Windows RSS measurement (`GetCurrentProcess.restype = wintypes.HANDLE` + `K32GetProcessMemoryInfo`); unavailable RSS reports `null` + reason instead of `0.0`.
5. **Experimental Temporal Mode (`src/temporal_verifier.py`):**
   - `timestamp_aware` remains `False` by default (preserving legacy `K/N` equivalence) and is tested for duplicate timestamps, out-of-order timestamps, long gaps, multi-track expiry, bounded history, and reconnect reset.

## 3. ONNX Output Parity & NMS Semantics (`firewatch-best-416.onnx`)

- **Verified ONNX SHA-256:** `4b8db0e59711ae640703034b8431e6a0a874be18b93f8c3d51a1d192b1411b18`
- **Preprocessing Tensor Parity (`cv2.dnn.blobFromImage` vs NumPy):** max abs diff `< 1e-6` (`5.96e-08`).
- **Raw ORT Output Tensor Parity:** pixel-scale bbox coordinates (`[0, 416]`) max abs diff `< 1e-3` (`4.88e-4` px rounding); class confidences (`[0, 1]`) max abs diff `< 1e-5`.
- **NMS Output Parity (`conf=0.35, iou=0.7, max_det=25`):** identical detections (`atol=1e-3`).
- **API Compatibility vs NMS Semantics:** Passing `iou=self.iou_threshold` (`0.45` in `SystemSettings`) into `OnnxCpuModel.predict()` fixed the `TypeError` API bug and aligned ONNX NMS suppression with `SystemSettings.iou_threshold` (`0.45`) instead of the old implicit `0.7` (verified on overlapping synthetic predictions: `2` boxes kept at `iou=0.7` vs `1` box kept at `iou=0.45`).

## 4. Controlled Performance Benchmarks (Same-Hardware RTX 3060 Laptop GPU / 12-vCPU Host)

### 4.1 Model-Only Inference Latency (`quick-sweep`, 80 iters, `640x360` input)

| Backend | Effective `imgsz` | Mean (ms) | p50 (ms) | p95 (ms) | Throughput (FPS) |
|---|---:|---:|---:|---:|---:|
| `onnx-cpu` | 416 | 15.683 | 15.729 | 16.430 | 63.77 |
| `pytorch-cuda-fp16` | 416 | 9.552 | 9.061 | 15.101 | 104.69 |
| `pytorch-cuda-fp16` | 640 | **9.218** | **9.039** | **9.877** | **108.49** |
| `pytorch-cuda-fp16` | 832 | 10.766 | 10.291 | 13.498 | 92.89 |

### 4.2 Full 4-Camera Sustained Benchmark (`30s` warm-up + `60s` measure × 3 reps, `run_id: fw-v21-full-v21-1796641666`)

| Backend | Effective `imgsz` | Slowest FPS Mean | Aggregate FPS Mean | p50 Mean (ms) | p95 Mean (ms) | RSS Max (MiB) | VRAM Max (MiB) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `onnx-cpu` | 416 | 15.273 | 61.119 | 31.67 | 47.0 | 675.26 | N/A |
| `pytorch-cuda-fp16` (Baseline) | 832 | 18.445 | 74.179 | 31.0 | 47.0 | 1834.98 | 172.99 |
| `pytorch-cuda-fp16` (Candidate) | 640 | **20.380 (+10.5%)** | **81.785 (+10.3%)** | 31.0 | 47.0 | **1732.84** | **159.58** |

- **GPU 25 FPS Target Assessment:** `pytorch-cuda-fp16` at `imgsz=640` improved 4-camera slowest-stream FPS from `18.445` (`832` baseline) to `20.380` (`+10.5%`), but did **not** reach `>= 25 FPS/stream` because per-frame Python `ByteTrack` + `TemporalFeatureExtractor` + shared `infer_lock` serialization across 4 worker threads caps end-to-end throughput well below `model_only` (`108.49 FPS`).

### 4.3 Live 4-Stream RTSP Benchmark via MediaMTX (`10s` warm-up + `30s` measure × 1 rep)

| Backend | Effective `imgsz` | Slowest FPS | Aggregate FPS | p50 (ms) | p95 (ms) | RSS Max (MiB) | VRAM Max (MiB) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `onnx-cpu` | 416 | 8.445 (1 stream had 5s initial RTSP reconnect; healthy stream 15.726) | 55.689 | 32.0 | 62.0 | 570.81 | N/A |
| `pytorch-cuda-fp16` | 640 | **19.991** | **80.663** | 31.0 | 47.0 | 1696.29 | 148.01 |

## 5. Docker V2 Staging Verification (`firewatch-v21-smoke`)

- **Build & Dependencies:** `docker compose -p firewatch-v21-smoke build` succeeded; `python -m pip check` inside container reported `No broken requirements found`.
- **Health & API:** `http://127.0.0.1:8501` returned `200`; `http://127.0.0.1:8000/health` returned `status: "ok"`, `model.loaded: true`, `backend: "onnx-cpu"`, `device: "CPU (ONNX Runtime CPUExecutionProvider)"`, `onnx_intra_op_threads: 8`, `fixed_input_size: 416`; `docker compose ps` reported `(healthy)`.
- **Security & Persistence:** Model bind mount `/models/firewatch-best-416.onnx` verified read-only (`RW: false`); SQLite `/data/alerts.db` (`118,784` bytes) persisted across `docker compose restart firewatch-api`.
- **Cleanup:** Staging stack `firewatch-v21-smoke` and temporary `.env` removed cleanly (`down -v`).

## 6. Detection Accuracy & Regression

- **Detection Accuracy:** `NOT_RUN` (Scientific Gate `BLOCKED`).
- **Regression:** See final pytest results in commit verification.
