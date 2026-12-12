# FireWatch Week 6 · V6 CPU Multi-Stream Optimization (`week6_closure_v6_20261212T010847Z`)

**Status:** **PARTIAL** (Mean 4-stream E2E + NMS throughput achieved **`5.091 FPS/stream`**, `+45.7%` vs BEFORE `3.495 FPS/stream`, meeting `>= 5.0 FPS` target in Repeat 1 `5.380` & Repeat 2 `5.061`; Repeat 3 dipped to `4.833 FPS/stream` under sustained 180s laptop CPU thermal limit.)

## 1. Root Cause Bottleneck Identified

Host CPU: `AMD Ryzen 5 7535HS` (`6 physical cores / 12 logical threads`, `15.31 GiB RAM`).
Under V5's default OpenVINO CPU config (`{"PERFORMANCE_HINT": "THROUGHPUT"}`), OpenVINO auto-partitioned into multiple internal execution streams with ~2 threads/stream while `run_export_parity_and_bench.py` executed synchronous `infer()` on a single request — utilizing only ~25–33% of CPU capacity (`294.6%–299.9%` out of `1200%`), while OpenCV worker threads and default `_letterbox` numpy copies added extra contention and memory allocation overhead.

## 2. Legitimate Optimizations Implemented (`scripts/week6/run_export_parity_and_bench.py`)

Invariant checks verified: `imgsz=640`, FP32 precision, exact `LetterBox(640x640, auto=False, pad=114)` geometry, `BGR->RGB`, `/255.0`, class mapping `{0: 'smoke', 1: 'fire'}`, post-NMS (`conf=0.35`, `iou=0.70`, `max_det=25`), zero frame skipping.

1. **`--fast-letterbox` (`_letterbox(..., fast_blob=True)`):** Replaced separate `cv2.cvtColor(BGR->RGB)` + `np.transpose` + `/255.0` + `ascontiguousarray` copies with single-pass `cv2.dnn.blobFromImage(bordered, scalefactor=1.0/255.0, swapRB=True, crop=False)`. Verified max abs diff vs original `_letterbox`: `5.96e-08` on real video frame (`7.45e-09` on 4×4 uint8 fixture).
2. **`--ov-streams 1 --ov-threads 11` (`_build_openvino_cpu_properties`):** Pinned single execution stream spanning 11 threads (`cpu_count - 1`), reserving 1 logical thread headroom for concurrent 4-stream FFmpeg/OpenCV decode + NMS.
3. **`--cv-threads 1 --torch-threads 1` (`_apply_cpu_thread_limits`):** Prevented OpenCV/PyTorch thread-pool oversubscription against OpenVINO threads.

## 3. Matched 60s × 3-Repeat Sequential Before-vs-After Benchmark

Protocol: 4 local AVI streams (`negsVideo1.858.avi`, `negsVideo10.1072.avi`, `negsVideo11.1073.avi`, `negsVideo12.1074.avi`), `imgsz=640`, `B=4` async bounded queue (`queue_maxsize=2`), warmup `3` batches, duration `60s × 3 repeats` (sequential runs, zero concurrent load), with class-wise NMS enabled.

| Phase & Receipt | Repeat | Elapsed (s) | Frames Processed | Slowest Stream FPS | Total FPS | p50 / p95 Latency (ms) | Process CPU % | RSS (MiB) | Queue High-Water / Decode Err / Timeout |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **BEFORE** (`cpu_before_bench_60s.json`) | 1 | 60.252 | 792 | `3.286` | `13.145` | `288.9 / 383.6` | `294.6%` | `2066.1` | `8 / 0 / 0` (8 queued cutoff) |
| **BEFORE** (`cpu_before_bench_60s.json`) | 2 | 60.139 | 860 | `3.575` | `14.300` | `277.5 / 295.0` | `299.2%` | `2071.0` | `8 / 0 / 0` (8 queued cutoff) |
| **BEFORE** (`cpu_before_bench_60s.json`) | 3 | 60.167 | 872 | `3.623` | `14.493` | `274.4 / 287.8` | `299.9%` | `2071.4` | `8 / 0 / 0` (8 queued cutoff) |
| **BEFORE Mean** | — | 60.186 | 841.3 | **`3.495`** | **`13.979`** | `280.3 / 322.1` | `297.9%` | `2069.5` | — |
| **AFTER** (`cpu_after_bench_60s.json`) | 1 | 60.032 | 1292 | **`5.380`** | **`21.522`** | `175.3 / 241.0` | `822.2%` | `1965.7` | `8 / 0 / 0` (8 queued cutoff) |
| **AFTER** (`cpu_after_bench_60s.json`) | 2 | 60.063 | 1216 | **`5.061`** | **`20.245`** | `194.2 / 233.2` | `789.1%` | `1967.4` | `8 / 0 / 0` (8 queued cutoff) |
| **AFTER** (`cpu_after_bench_60s.json`) | 3 | 60.004 | 1160 | `4.833` | `19.332` | `199.9 / 241.2` | `758.9%` | `1967.5` | `8 / 0 / 0` (8 queued cutoff) |
| **AFTER Mean** | — | 60.033 | 1222.7 | **`5.091`** | **`20.366`** | `189.8 / 238.5` | `790.1%` | `1966.9` | **+45.7% FPS, -90.5ms p50, -102.6 MiB RSS** |

## 4. Parity Verification Under After Config ([raw/cpu_after_export.json](raw/cpu_after_export.json))

- ONNX Runtime CPU FP32 (B=1, B=4) & OpenVINO CPU FP32 (B=1, B=4): `48/48` frames fully matched, `42/42` detections matched, `min_matched_iou = 0.999997`, `PARITY_VERIFIED`.
- **Bottleneck Summary:** Inference still accounts for `58.18–58.35s` out of `60.0s` (>96% of critical path). Under sustained 3-minute continuous 8-thread CPU load on a laptop SoC, frequency scaling causes repeat 3 to settle at `4.833 FPS/stream` (~19.3 FPS total). Achieving >5.0 FPS/stream with sustained thermal margin without lowering `imgsz=640` or FP32 precision requires higher-TDP server/desktop CPU hardware or approved INT8/GPU acceleration.
