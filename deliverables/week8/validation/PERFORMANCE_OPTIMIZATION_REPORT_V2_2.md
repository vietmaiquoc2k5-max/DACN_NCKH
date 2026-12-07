# FireWatch V2.2 — GPU Acceleration, Pipeline Correctness, and TensorRT Report

- **Branch:** `optimization/firewatch-v2`
- **Base Commit (V2.1):** `d9cbce80421eace1fec2d847362c78a8c50be216`
- **Tested Source Commit:** `7b05c84e223140545705aac9f5d5d1ff52c0a435`
- **Main Base:** `3f9ee7d8858c18059e56915224c8f3715382bdb3` (`origin/main`)
- **Benchmark Receipt (V2.2):** [PERFORMANCE_BENCHMARK_RECEIPT_V2_2.json](PERFORMANCE_BENCHMARK_RECEIPT_V2_2.json) (`run_id`: `fw-v21-full-v22-1796645921`)
- **Historical Receipts (Preserved Unmodified):** [PERFORMANCE_BENCHMARK_RECEIPT.json](PERFORMANCE_BENCHMARK_RECEIPT.json), [PERFORMANCE_BENCHMARK_RECEIPT_V2_1.json](PERFORMANCE_BENCHMARK_RECEIPT_V2_1.json)

## 1. Scientific Gate & Scope

- **Scientific Gate:** `BLOCKED` | `phase_3_eligible`: `false` | **OP:** `PROVISIONAL` | **MT5:** `PARTIAL` | **Telegram:** `DEFERRED_BY_USER`
- **Detection Accuracy:** `NOT_RUN` (no retraining, no threshold tuning on Test, no ground-truth edits).

## 2. Targeted Correctness Fixes

1. **Atomic `FramePacket` & Non-Overlapping Frame Accounting (`src/camera_manager.py`):** Introduced frozen `FramePacket(frame, frame_id, captured_monotonic)` read/written atomically under `self.lock`; separated terminal outcomes from attempt counters with zero double-counting.
2. **Custom FPS Persistence (`src/config.py`, `src/camera_manager.py`):** Added `CameraConfig.custom_inference_fps` + SQLite `cameras.custom_inference_fps` column; preserved across restarts and protected from global `apply_performance_preset()`.
3. **Race-Free Multi-Client Display Visibility (`src/camera_manager.py`):** Locked union calculation + worker `is_displayed` updates under `self._display_clients_lock` and added passive `prune_expired_display_clients()` called on snapshot reads even without new heartbeats.
4. **Explicit EOF / Read-Failure Semantics (`src/camera_manager.py`):** Distinguished `capture_loop_rewinds`, `capture_verified_eof`, `capture_read_failures`, and `capture_decode_errors`.

## 3. Verified GPU Profiling Bottlenecks (RTX 3060 Laptop GPU, CUDA 12.6, FP16, `imgsz=640`)

- `letterbox+blob`: `4.059 ms` | `h2d`: `0.809 ms` | `gpu_fwd_b1`: `10.598 ms` | `nms_b1`: `0.558 ms` | `d2h_b1`: `0.030 ms`
- `ultralytics_b1`: `11.198 ms` (`89.3 FPS` total) | `ultralytics_b2`: `11.633 ms` (`171.9 FPS` total) | `ultralytics_b4`: `12.996 ms` (**`307.8 FPS` total**)
- `raw_gpu_b1`: `8.812 ms` | `raw_gpu_b4`: `8.399 ms`
- `bytetrack`: `0.482 ms` | `temporal_features`: `0.202 ms` | `temporal_verifier`: `0.039 ms` | `jpeg_q80`: `1.158 ms`
- PyTorch VRAM: `23.40 MiB` allocated / `80.00 MiB` reserved (out of `6144 MiB` total device VRAM).
- **Finding:** The 4-cam GPU ceiling (`~18.9–20.4 FPS/stream`) came from `batch=1` GPU launch serialization across 4 threads, NOT ByteTrack or TemporalFeatures. Bounded `GpuMicroBatchScheduler` (`batch=4`, `wait=2ms`, per-camera FIFO deduplication, automatic fallback to `batch=1`) was implemented in `src/detector.py`.

## 4. TensorRT & OpenVINO Feasibility

- **TensorRT:** `BLOCKED_ENVIRONMENT` (`tensorrt` not installed; PyPI `tensorrt==11.5.0.63` targets CUDA 13 `tensorrt_cu13_libs` while host PyTorch `2.7.1+cu126` uses CUDA 12.6 and `C:` had `8.36 GB` free).
- **OpenVINO:** `NOT_INSTALLED` (`NOT_AVAILABLE`).

## 5. Controlled RTSP 4-Camera Benchmark (`30s` warm-up + `60s` measure × `3` reps, `rtsp://127.0.0.1:8554/cam1..cam4` @ 30 FPS)

| Backend | `imgsz` | Batch | Visible Cams | Slowest FPS | Aggregate FPS | Frame Coverage | p50 / p95 (ms) | RSS Max (MiB) | VRAM Alloc / Reserved / Dev Used (MiB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `pytorch-cuda-fp16` (Baseline) | 640 | 1 | 4 | 18.870 | 75.930 | 0.6327 | 31.0 / 47.0 | 1689.33 | 159.58 / 172.0 / 434.0 |
| `pytorch-cuda-fp16` (Candidate) | 640 | 4 (`2ms`) | 4 | **23.972 (+27.0%)** | **96.336 (+26.9%)** | **0.8027** | 39.17 / 63.0 | 1622.86 | 176.86 / 188.0 / 475.0 |
| `pytorch-cuda-fp16` (Headless) | 640 | 4 (`2ms`) | 0 (1 rep) | **24.004** | **96.167** | **0.8014** | 46.0 / 63.0 | 1621.57 | 182.65 / 206.0 / 491.0 |
| `onnx-cpu` (8 threads) | 416 | 1 | 4 | **14.024** | **56.142** | 0.4678 | 31.67 / 62.33 | 1737.52 | N/A |

- **1-Cam & 9-Cam Quick Sweep (`5s`+`10s`):** 1-cam GPU 640 `batch=4` achieved `23.962 FPS` (`cov=0.7973`); 9-cam RTSP sharing 4 `ffmpeg` sources hit `69.588 FPS` aggregate (`slowest=0.0`, `cov=0.2919`) due to MediaMTX/CPU contention across 9 simultaneous RTSP clients.
- **Stretch Goal Note:** GPU 4-cam reached `23.972 FPS/stream` (up `+27.0%` from `18.870 FPS`), just short of the `25 FPS` stretch target due to `ffmpeg` RTSP decode + Python scheduling overhead.

## 6. Output Parity, Docker V2.2 Smoke, & Regression

- **Output Parity:**
  - **ONNX 416 (`4b8db0e5...`):** Tensor diff `< 1e-6`, raw ORT coords `< 1e-3`, class probs `< 1e-5`, NMS parity exact at `iou=0.7` (`iou=0.45` aligns with `SystemSettings`).
  - **GPU `batch=1` vs `batch=4` (`best.pt`, `640`, FP16):** Verified identical class IDs, matching box counts, `|Δconf| < 1e-3`, `|Δxyxy| <= 2 px` across empty, noise, and fire-colored frames (`test_gpu_micro_batch_parity_and_concurrent_mapping`).
- **Docker V2.2 Smoke (`firewatch-v22-smoke`):** Build OK, `pip check`: `No broken requirements found`, `:8000/health` `status=ok` (`onnx-cpu`, `CPUExecutionProvider`, `onnx_intra_op_threads=8`, `fixed_input_size=416`), container `healthy`, `/models/firewatch-best-416.onnx` `RW: false`, `/data/alerts.db` (`118,784` bytes), cleaned up (`down -v`).
- **Regression:** Targeted `tests/test_firewatch_v2_optimization.py`: `11 passed in 8.87s`; Broad (`-m "not hardware and not external_service and not stability" --ignore=temp_pytest --ignore=runs`): `827 passed, 5 skipped, 4 deselected, 1 warning in 135.96s` (exit code `0`).

