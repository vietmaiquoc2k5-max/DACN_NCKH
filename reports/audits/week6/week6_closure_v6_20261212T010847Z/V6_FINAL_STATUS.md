# FireWatch Week 6 · V6 Closure Final Status (`week6_closure_v6_20261212T010847Z`)

**Overall Disposition:** **WEEK 6 TECHNICAL PARTIAL · SCIENTIFIC BLOCKED**

Run ID: `week6_closure_v6_20261212T010847Z` · Branch: `week6/technical-closure-20261208` · Base V5 SHA: `ad1a92f926b9cc3c7a003ab6f33d1b71d73b9a99`.

## 1. V5 → V6 Technical Advances Achieved

1. **Objective A — CUDA ONNX Runtime GPU Parity & Speed (`CUDA_EP_V6_AUDIT.md`):**
   - Verified `onnxruntime-gpu==1.20.2` (`wheel SHA-256 = 75a7557292b2741e63fb73236ee84faa08075cead52d9a8d302a67036fc64f16`) in an isolated scratch directory outside `.venv`, linked read-only to PyTorch's CUDA 12.1 + cuDNN 9.1.0 runtime.
   - Confirmed **522/522 nodes** executed strictly on `CUDAExecutionProvider` with CPU fallback disabled (`disable_cpu_ep_fallback=1`).
   - Identified RTX 4050 SM 8.9 TF32 precision drift (`43` vs `42` detections under default TF32) and verified **strict FP32 parity (`use_tf32="0"`) PASS**: **`48/48` frames, `42/42` detections matched, `min_matched_iou = 0.999997`, `coord_max_abs_diff = 0.009583`, `score_max_abs_diff = 8.523e-06`** across both B=1 and B=4.
   - Measured RTX 4050 ORT CUDA FP32 throughput: `95.95–98.78 FPS` (B=1 model-only), `273.19–277.87 FPS` total (B=4 model-only), and **`20.795–25.483 FPS/stream`** (`83.18–101.93 FPS` total, p50 `37.34–39.98 ms`) on 4-stream E2E AVI + NMS (`>= 15 FPS/stream` MT5 GPU target met).
   - OpenVINO GPU and TensorRT FP16 remain `BLOCKED_ENVIRONMENT`.
2. **Objective B — CPU 4-Stream Optimization (`CPU_OPTIMIZATION_V6.md`):**
   - Optimized `scripts/week6/run_export_parity_and_bench.py` (`--fast-letterbox` via `cv2.dnn.blobFromImage` within `5.96e-08` numerical delta, `--ov-streams 1 --ov-threads 11`, `--cv-threads 1 --torch-threads 1`), keeping `imgsz=640`, FP32, exact class mapping, `conf=0.35`, NMS, and zero frame drops intact.
   - Matched sequential `60s × 3 repeats` E2E + NMS benchmark improved OpenVINO CPU B=4 from **`3.495 FPS/stream` (BEFORE mean)** to **`5.091 FPS/stream` (AFTER mean, `+45.7%`, `-90.5 ms` p50, `-102.6 MiB` RSS)**: Repeat 1 `5.380`, Repeat 2 `5.061`, Repeat 3 `4.833` (sustained laptop thermal throttle dips Repeat 3 below 5.0 → **PARTIAL**).
   - ORT CPU FP32 and OpenVINO CPU FP32 both pass `48/48` parity (`min_matched_iou = 0.999997`).

## 2. Status Summary by Project Milestone (MT1–MT5)

| Area | V6 Status | Key Evidence | Report |
|---|---|---|---|
| **Git & CI Preflight** | `PASS` | Clean V5 baseline `ad1a92f9...`, CI Run `48750991692` green | [GIT_CI_AUDIT.md](GIT_CI_AUDIT.md) |
| **ORT CUDA EP (GPU)** | `PASS` | Strict 522 CUDA nodes, 48/48 parity, 20.80–25.48 FPS/stream E2E | [CUDA_EP_V6_AUDIT.md](CUDA_EP_V6_AUDIT.md) |
| **OpenVINO GPU & TensorRT** | `BLOCKED_ENVIRONMENT` | No OpenVINO GPU device, no TensorRT/trtexec | [CUDA_EP_V6_AUDIT.md](CUDA_EP_V6_AUDIT.md) |
| **CPU 4-Stream (`>= 5 FPS`)** | `PARTIAL` | Mean `5.091 FPS/stream` (R1 `5.380`, R2 `5.061`, R3 `4.833`) across 60s × 3 | [CPU_OPTIMIZATION_V6.md](CPU_OPTIMIZATION_V6.md) |
| **Regression & POSIX** | `PARTIAL` / `NOT_RUN` | Windows broad: `1,068 passed, 11 failed (OS symlink/handle), 7 skipped`; WSL/Docker absent | [POSIX_REGRESSION_V6.md](POSIX_REGRESSION_V6.md) |
| **RTSP 4-Stream Readiness** | `PARTIAL` / `BLOCKED` | V6 MediaMTX 15s loopback PASS (`30.0 FPS` cap / `5.60–5.67 FPS` serial B=1 infer); 2h physical RTSP `NOT_RUN` | [RTSP_READINESS_V6.md](RTSP_READINESS_V6.md) |
| **MT1 & Scientific Gate** | `BLOCKED` | `phase_3_eligible=false`, 0/5 pos consensus, 0/13 neg verified, 0.0h exposure, FAR `UNDEFINED` | [GATE_READ_ONLY_V6.md](GATE_READ_ONLY_V6.md) |
| **MT2 Detectors & Baselines** | `PARTIAL` | 5 historical YOLO checkpoints verified; 10 runs + 4th family + B2 `mobilenetv3_b2.pt` missing (`NOT_RUN`) | [MT2_READINESS_V6.md](MT2_READINESS_V6.md) |
| **MT3 Temporal & Ablation** | `NOT_RUN` | Operating point `PROVISIONAL`; Phase 3 locked by Gate | [GATE_READ_ONLY_V6.md](GATE_READ_ONLY_V6.md) |
| **MT4 Domain Adaptation** | `PARTIAL` | Seed 42 Replay pilot (`+1.58 pp` VN, `-3.05 pp` D-Fire) missed targets; seeds 123/456 & Test `NOT_RUN` | [MT4_READINESS_V6.md](MT4_READINESS_V6.md) |
| **Failure Catalog (50 Cases)** | `BLOCKED` | 60/60 integrity `PASS`, 0/50 human-verified, 14 PTS holds open | [FAILURE_CATALOG_V6_AUDIT.md](FAILURE_CATALOG_V6_AUDIT.md) |

## 3. Source Modifications in V6

- `scripts/week6/run_export_parity_and_bench.py`: Added opt-in CPU profiling/optimization flags (`--fast-letterbox`, `--include-nms`, `--cv-threads`, `--torch-threads`, `--ov-streams`, `--ov-threads`, `--ort-threads`, `--backends`), validated property builder `_build_openvino_cpu_properties`, `_apply_cpu_thread_limits`, and `cpu_tuning` receipt provenance.
- `tests/test_week6_export_parity_unit.py`: Added 3 unit tests for `fast_blob` numerical equivalence (`<= 1e-6`), OpenVINO property validation, and async batched NMS timing (`15/15` pass).
