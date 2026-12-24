# FireWatch — Benchmark & Training Metrics Summary (2026-12-24)

All metrics below are strictly separated by scope, hardware, backend, and source commit. No benchmark was re-run unnecessarily when valid archived receipts already exist.

## 1. MT5 Multi-Stream System Benchmarks (Staging / Archived Receipts)

| Scope | Backend / Precision | Hardware / Runtime | Source Commit | Slowest Stream FPS | Target | Status | Artifact / Reference |
|---|---|---|---|---:|---:|---|---|
| **4-RTSP Synthetic 2h Soak (`7,200.14 s`)** | PyTorch GPU FP16 (`imgsz=416`) | RTX 3060 Laptop, MediaMTX loopback | `cd404ea4` / V7.1 | **22.876 FPS** (total `92.248 FPS`, VRAM peak `1,027 MiB`, 0 worker leaks) | ≥ 15 FPS | `PASS_STAGING` | `reports/audits/final_closure_v7_1/SOAK_V71.json` |
| **4-RTSP Synthetic Docker (`3×60 s`, cap 12 FPS)** | ONNX Runtime CPU (`CPUExecutionProvider`, `imgsz=416`) | Docker Desktop Linux (`29.10.1`, 12 vCPU, 8 GB RAM) | `1805836e` (base `a829ced6`) | **9.727–10.044 FPS** (total `39.024–41.074 FPS`, RAM `398.5–636.3 MiB`) | ≥ 5 FPS | `PASS_STAGING` | `deliverables/week8/validation/DOCKER_ONNX_CPU_BENCHMARK_RECEIPT.json` |
| **4-RTSP Synthetic Local** | ONNX Runtime CPU (`imgsz=416`) | Windows host, MediaMTX loopback | `b8309c89` | **10.65–10.86 FPS** | ≥ 5 FPS | `PASS_STAGING` | `deliverables/week8/validation/CLOSURE_BENCHMARK_RESULTS.csv` |
| **4-AVI Detector/Scheduler (`3×60 s`)** | OpenVINO CPU FP32 Shared Batch 4 | Windows host (Week 6) | `c144fe52` (cited in `6bde974f`) | **7.599 FPS** (`parity_pass: true`) | ≥ 5 FPS | `VERIFIED` (AVI scope) | `6bde974f:docs/week6/execution-20261224/EVIDENCE.json` |
| **4-AVI Detector/Scheduler (`3×60 s`)** | TensorRT GPU FP32 Native Batch 4 | RTX 4050 Laptop (Week 6) | `c144fe52` (cited in `6bde974f`) | **15.693 FPS** (`parity_pass: true`) | ≥ 15 FPS | `VERIFIED` (AVI scope) | `6bde974f:docs/week6/execution-20261224/EVIDENCE.json` |
| **4-AVI Detector/Scheduler (`3×60 s`)** | TensorRT GPU FP16 Strongly Typed Batch 4 | RTX 4050 Laptop (Week 6) | `c144fe52` (cited in `6bde974f`) | **41.733 FPS** (`parity_pass: true`) | ≥ 15 FPS | `VERIFIED` (AVI scope) | `6bde974f:docs/week6/execution-20261224/EVIDENCE.json` |
| **Integrated OpenVINO / TensorRT 4-RTSP** | Full RTSP pipeline | — | — | `NOT_RUN` | ≥ 5 / ≥ 15 FPS | `NOT_RUN` | Pending selective Week 6 → `main` integration |
| **Field Telegram Photo Latency** | Live Telegram Bot → Phone | — | — | `UNVERIFIED` | ≤ 5 s | `DEFERRED_BY_USER` | Requires owner bot token, chat ID & live phone receipt |

## 2. Portable `YOLO11s` Training Run on `dfire_clean_v1` (Provisional / Val-Only)

- **Run ID:** `dfire_20261222_025042` (`D:\DACN_NCKH\FireWatch_Training\runs\dfire_20261222_025042`)
- **Dataset:** `dfire_clean_v1` (`9,037` train / `1,793` val, `split_fingerprint` `7e53482953202c6a1e60d95396612661c491c4fa58516f2c82673f4a1e4a76c1`; **Test split untouched**)
- **Config:** `yolo11s.pt`, `epochs=100`, `imgsz=640`, `batch=4`, `device=0` (RTX 4050 Laptop 6 GB VRAM), `amp=True`, `patience=30`, `workers=2`, `names={0: smoke, 1: fire}`
- **Checkpoint (`best.pt`):** `19,160,154` bytes, SHA-256 `e2f4c75d6cdb02d3866f468b1f6842316a695279d4cb78170396ce703575c559` (CPU & GPU inference smoke verified `exit 0` on `2026-12-24`)
- **Validation Results (1,793 images, 2,909 instances):**
  - **All:** Precision `0.748` · Recall `0.683` · **mAP@0.5 `0.732`** *(peak Epoch 91: `0.7349`)* · **mAP@0.5:0.95 `0.419`**
  - **`0: smoke`:** Precision `0.803` · Recall `0.768` · **mAP@0.5 `0.810`** · mAP@0.5:0.95 `0.509`
  - **`1: fire`:** Precision `0.694` · Recall `0.598` · **mAP@0.5 `0.655`** · mAP@0.5:0.95 `0.329`
  - **Inference Speed (RTX 4050):** `3.9 ms/image` (`0.2 ms` preprocess + `2.4 ms` postprocess)
- **Scientific Disposition:** `PROVISIONAL` (single-seed, Validation-only; does not substitute for official 3-seed MT2 Test evaluation after Scientific Gate PASS).
