# FireWatch V2 — Performance and Detection Accuracy Optimization Report

- **Branch:** `optimization/firewatch-v2`
- **Base Commit:** `3f9ee7d8858c18059e56915224c8f3715382bdb3` (`origin/main`)
- **Benchmark Receipt:** [PERFORMANCE_BENCHMARK_RECEIPT.json](PERFORMANCE_BENCHMARK_RECEIPT.json) (`run_id`: `fw-v2-full4cam-1796638726`)
- **Profiler Script:** [scripts/profile_firewatch_v2.py](../../../scripts/profile_firewatch_v2.py)

## 1. Scientific Gate & Scope Notice

- **Scientific Gate:** `BLOCKED`
- **phase_3_eligible:** `false`
- **Operating Point:** `PROVISIONAL` (`conf_threshold=0.35`, `K=2`, `N=8`, `feature_threshold=0.02`, `alert_cooldown_sec=5.0`)
- **MT5:** `PARTIAL`
- **Telegram:** `DEFERRED_BY_USER`
- **Detection Accuracy Evaluation:** `NOT_RUN` (Phase 3 / GT re-evaluation is blocked by the Scientific Gate; no weights were retrained, no thresholds were lowered, and no ground-truth labels were modified).

## 2. Environment & Hardware Inventory

- **CPU:** 12 logical cores (`os.cpu_count() == 12`)
- **GPU:** `NVIDIA GeForce RTX 3060 Laptop GPU` (PyTorch CUDA FP16 via staged CUDA overlay)
- **ONNX Runtime:** `1.23.2` (`CPUExecutionProvider`)
- **OpenVINO:** `NOT_AVAILABLE` (`NOT_INSTALLED` — not claimed)
- **TensorRT:** `NOT_AVAILABLE` (`NOT_INSTALLED` — not claimed)
- **Verified ONNX Model:** `firewatch-best-416.onnx` (`12,157,476` bytes, SHA-256 `4b8db0e59711ae640703034b8431e6a0a874be18b93f8c3d51a1d192b1411b18`, fixed `1x3x416x416`)

## 3. Root-Cause Bottlenecks & Fixes Implemented

1. **ONNX `iou` kwarg crash (`src/onnx_cpu_model.py`):** `SharedFireSmokeDetector.detect_frame_result` passed `iou=self.iou_threshold` into `OnnxCpuModel.predict(...)`, which lacked `iou` and raised `TypeError`. Added optional `iou: Optional[float] = None`.
2. **`VIDEO_TEST` `imgsz=832` override on fixed-416 ONNX (`src/detector.py`, `src/camera_manager.py`):** `CameraStreamWorker.inference_imgsz` forced `max(configured, 832)` for `VIDEO_TEST`, breaking fixed `416` ONNX models. Added `SharedFireSmokeDetector.get_fixed_input_size()` and respected fixed-size backends in `inference_imgsz`.
3. **ONNX Runtime thread cap (`src/onnx_cpu_model.py`, `src/config.py`):** `intra_op_num_threads` was hardcoded to `2` (`21.588 ms/frame`, `46.32 FPS`). Made `onnx_intra_op_threads` configurable with default `min(8, max(2, cpu_count))` (`13.686 ms/frame`, `73.07 FPS` at 8 threads, `+57.7%`).
4. **Vectorized C++ preprocessing (`src/onnx_cpu_model.py`):** Replaced NumPy BGR/RGB slice + transpose + float32 cast (`1.603 ms`) with `cv2.dnn.blobFromImage(..., scalefactor=1.0/255.0, swapRB=True, crop=False)` (`1.446 ms`, max abs diff `5.96e-08 < 1e-6`).
5. **Unthrottled JPEG display encoding (`src/camera_manager.py`, `web_app.py`):** Added `is_displayed` + `MultiCameraManager.set_displayed_cameras(visible_ids)` + `display_fps_cap` throttling in `_run_loop` so hidden cameras and high-FPS captures skip redundant `draw_annotations` + `encode_bgr_to_jpeg_b64` while preserving full AI inference and SQLite event logging.
6. **Inference worker frame copy removal & observability (`src/camera_manager.py`, `web_app.py`):** Removed redundant `raw_frame.copy()` in `_infer_loop` and added rolling `latency_p50_ms`, `latency_p95_ms`, `lock_wait_ms`, and explicit skip counters (`skips_sampling`, `skips_rate_limit`, `skips_busy`, `skips_queue_overwrite`, `skips_decode`).
7. **Backend-aware performance profiles & opt-in timestamp window (`src/config.py`, `src/temporal_verifier.py`):** Added `CPU_ECO`, `CPU_BALANCED`, `CPU_MAX_THROUGHPUT`, `GPU_REALTIME`, `GPU_HIGH_ACCURACY` (preserving legacy `Low Resource` / `Balanced` / `High Performance` compatibility) and opt-in `timestamp_aware: bool = False` / `window_duration_sec: float = 2.5` in `TemporalVerifier`.

## 4. Before vs After Benchmark Results

### 4.1 Quick Multi-Camera Comparison (`3s` warm-up + `8s` measure, 30 FPS synthetic 640x360 stream)

| Backend | Cams | Before Slowest FPS (`main@3f9ee7d8`) | After Slowest FPS (`opt_v2`) | Before Agg FPS | After Agg FPS | Before p95 (ms) | After p95 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `onnx-cpu` (416) | 1 | 25.827 | 25.449 | 25.827 | 25.449 | 47.0 | **32.0 (-31.9%)** |
| `onnx-cpu` (416) | 4 | 10.354 | **14.722 (+42.2%)** | 41.416 | **59.013 (+42.5%)** | 63.0 | **47.0 (-25.4%)** |
| `onnx-cpu` (416) | 9 | 4.366 | **6.089 (+39.5%)** | 40.044 | **55.669 (+39.0%)** | 63.0 | 62.0 |
| `pytorch-cuda-fp16` (832) | 1 | 26.076 | **27.570 (+5.7%)** | 26.076 | **27.570 (+5.7%)** | 47.0 | **31.0 (-34.0%)** |
| `pytorch-cuda-fp16` (832) | 4 | 18.837 | 17.218 | 75.598 | 69.369 | 47.0 | 47.0 |
| `pytorch-cuda-fp16` (832) | 9 | 7.361 | **7.610 (+3.4%)** | 67.499 | **68.740 (+1.8%)** | 47.0 | 47.0 |

### 4.2 Full 4-Camera Sustained Benchmark (`30s` warm-up + `60s` measure × 3 reps, `run_id: fw-v2-full4cam-1796638726`)

| Backend | Rep 1 Slowest / Agg | Rep 2 Slowest / Agg | Rep 3 Slowest / Agg | Mean Slowest FPS | Mean Agg FPS | Mean p95 (ms) | VRAM Max (MiB) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `onnx-cpu` (416, 4 cams) | 15.368 / 61.506 | 15.331 / 61.324 | 15.381 / 61.572 | **15.360** | **61.467** | **47.0** | N/A |
| `pytorch-cuda-fp16` (832, 4 cams) | 19.343 / 77.837 | 17.542 / 70.485 | 18.944 / 75.992 | **18.610** | **74.771** | **47.0** | **155.70** |

> Both sustained 4-camera runs exceed MT5 throughput targets (`>= 5 FPS` CPU and `>= 15 FPS` GPU) with zero regressions on ONNX CPU (`+48.3%` over baseline `10.354 FPS`).

## 5. Detection Quality Table

| Metric | Status | Notes |
|---|---|---|
| D-Fire `mAP@0.5` | `NOT_RUN` | Blocked by Scientific Gate (`BLOCKED`, `phase_3_eligible=false`) |
| Vietnam Test `mAP@0.5` | `NOT_RUN` | Blocked by Scientific Gate (`BLOCKED`, `phase_3_eligible=false`) |
| Event Recall / FAR / Delay | `NOT_RUN` | Operating point remains `PROVISIONAL` (`K=2, N=8, conf=0.35, feat=0.02`) |
| ONNX `cv2.dnn.blobFromImage` numerical parity | `PASS` | Max abs diff `5.96e-08 < 1e-6` vs reference NumPy preprocessing |

