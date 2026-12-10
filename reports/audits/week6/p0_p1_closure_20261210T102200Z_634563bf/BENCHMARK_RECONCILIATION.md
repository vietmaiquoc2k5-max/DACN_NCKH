# Benchmark Reconciliation Report (P1.3)

- **Run ID:** `week6_p0_p1_closure_20261210T102200Z_634563bf`
- **Branch:** `fix/week6-eof-auditor-closure-20261208`
- **Source Commit SHA:** `634563bfda03fab08ad61f78ff5e038177b9d67f`
- **Hardware Observed (`command_receipts.json`):** NVIDIA GeForce RTX 4050 Laptop GPU, driver `617.42`, CUDA `12.1`, cuDNN `90100`, Windows 10, PyTorch `2.5.1+cu121`, OpenCV `5.0.0`
- **Proposal MT5 Targets:** `>= 4` RTSP streams, GPU `>= 15 FPS/stream`, CPU `>= 5 FPS/stream` (ONNX/OpenVINO), Phone alert `<= 5s`, `>= 2h` continuous soak
- **Overall MT5 Benchmark Status:** `PARTIAL` (M0 `>=15 FPS/stream` GPU & `>=5 FPS/stream` CPU **NOT MET** end-to-end on 4-stream batch=1 sequential; real RTSP `NOT_RUN`; V2.3 `23.022 FPS` on `optimization/firewatch-v2` uses a DIFFERENT checkpoint `b9163379...` + batch=4 micro-batching + `COMPLETED_MEMORY_REVIEW_REQUIRED`)
- **Primary Evidence Paths:**
  - `D:\DACN_NCKH\deliverables\week6\week6_runtime_benchmark_receipt_20261208.json`
  - `D:\DACN_NCKH\reports\audits\week6\final_closure_20261210_144000\week6_benchmark_summary.csv` (SHA-256 `e033bee260e192a15f3af22017dd427b1e7368942f5bda88c8ad202c0d5a1490`)
  - `D:\DACN_NCKH\reports\audits\week6\final_closure_20261210_144000\week6_performance_blockers.md`
  - `D:\DACN_NCKH\reports\audits\week6\next_blocker_execution_20261210_150030\P1_EXPORT_RUNTIME.md`

## 1. Strict Apples-to-Apples Benchmark Separation

| Mode / Tier | Source Branch / Artifact | Checkpoint SHA | Resolution / Batch / Precision | Source Type | Warmup / Duration | Result (FPS & Latency) | Meets MT5 `>=15 GPU / >=5 CPU per stream`? |
|---|---|---|---|---|---|---|---|
| **1. Model-Only Synthetic** (`PyTorch CUDA FP16`) | `fix/week6` (`week6_runtime_benchmark_receipt_20261208.json`) | M0 `f3631798...` | `640x640`, batch=1, FP16 | Synthetic tensor | Controlled warmup/repeat | `20.746 / 24.982 FPS` (`p50 = 46.639 / 39.367 ms`) | Single-stream model-only only (cannot divide across 4 cams) |
| **1. Model-Only Synthetic** (`PyTorch CPU FP32`) | Same receipt | M0 `f3631798...` | `640x640`, batch=1, FP32 | Synthetic tensor | Same | `7.097 / 7.220 FPS` | Single-stream model-only |
| **1. Model-Only Synthetic** (`ORT CPU FP32` 1.20.1) | Same receipt | M0 `f3631798...` | `640x640`, batch=1, FP32 | Synthetic tensor | Same | `13.522 / 13.226 FPS` | Single-stream model-only |
| **1. Model-Only Synthetic** (`OpenVINO CPU FP32` 2024.6.0) | Same receipt | M0 `f3631798...` | `640x640`, batch=1, FP32 | Synthetic tensor | Same | `16.943 / 17.469 FPS` | Single-stream model-only |
| **2. Staged 4-Stream File E2E** (`ORT CPU FP32`) | Same receipt | M0 `f3631798...` | `640x640`, batch=1 | Local AVI file replay | Bounded replay | Slowest stream: **`2.798 / 2.662 FPS`** | **FAIL** (`< 5.0 FPS/stream` CPU target) |
| **2. Staged 4-Stream File E2E** (`OpenVINO CPU FP32`) | Same receipt | M0 `f3631798...` | `640x640`, batch=1 | Local AVI file replay | Bounded replay | Slowest stream: **`3.381 / 3.434 FPS`** | **FAIL** (`< 5.0 FPS/stream` CPU target) |
| **2. Staged 4-Stream File E2E** (`PyTorch CUDA FP16`) | Same receipt | M0 `f3631798...` | `640x640`, batch=1 | Local AVI file replay | Bounded replay | Slowest stream: **`4.479 / 4.418 FPS`** | **FAIL** (`< 15.0 FPS/stream` GPU target) |
| **2. Application 4-Stream Local AVI E2E** (`CUDA` / `CPU`) | `final_closure_20261210_144000/week6_benchmark_summary.csv` | M0 `f3631798...` | `640x640`, batch=1, conf=0.35 | Local AVI replay | 8 frames warmup, 2 repeats, ~6s | CUDA slowest **`5.65 / 6.33 FPS`** (`p50 = 62–63 ms`); CPU slowest **`1.50 / 2.00 FPS`** (`p50 = 140–188 ms`) | **FAIL** on both GPU & CPU |
| **3. V2.3 MediaMTX Loopback 2h Soak** (`CUDA FP16` Micro-batching) | `optimization/firewatch-v2` (`FINAL_V23_SOAK_REPORT.md`) | **`b9163379...`** (**NOT M0**) | `batch=4`, CUDA FP16 | Synthetic MediaMTX localhost RTSP | `7200s` (2h) | Slowest stream **`23.022 FPS`**, Total `92.672 FPS`, E2E `p50/p95 = 46.0/63.0 ms` | **NON-COMPARABLE / DO NOT SUBSTITUTE** (`COMPLETED_MEMORY_REVIEW_REQUIRED`, different weights & batch=4, synthetic localhost loopback) |
| **4. Physical Camera RTSP 4-Stream** | `N/A` | `N/A` | `N/A` | Physical RTSP | `N/A` | **`NOT_RUN`** | **`NOT_RUN`** |

## 2. Critical Reconciliation Findings
1. **No False Interpolation Allowed:** Model-only OpenVINO CPU (`17.47 FPS` on 1 synthetic stream) and PyTorch CUDA (`24.98 FPS` on 1 synthetic stream) drop below `3.5 FPS/stream` (CPU) and `6.4 FPS/stream` (GPU) when serving 4 concurrent cameras sequentially (`batch=1`).
2. **Why V2.3 (`23.022 FPS`) Cannot Be Claimed for M0 on `fix/week6`:** It ran on `optimization/firewatch-v2` with different checkpoint SHA (`b9163379...`), CUDA micro-batching `batch=4`, localhost loopback RTSP, AND flagged `COMPLETED_MEMORY_REVIEW_REQUIRED` (late RSS / private bytes growth).
3. **Next Action:** Re-run the M0 checkpoint (`f3631798...`) / approved MT2+MT4 checkpoint with bounded micro-batching + ORT/OpenVINO after integration AND capture a 4-stream physical/MediaMTX RTSP + 2-hour soak receipt with RAM/VRAM leak check and real Telegram/SQLite alert latency `<= 5s`.
