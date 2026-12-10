# Export & Backend Parity Report (P1.2)

- **Run ID:** `week6_p0_p1_closure_20261210T102200Z_634563bf`
- **Branch:** `fix/week6-eof-auditor-closure-20261208`
- **Source Commit SHA:** `634563bfda03fab08ad61f78ff5e038177b9d67f`
- **Model Scope:** M0 `runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt` (`f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`)
- **Pinned ONNX Artifact:** `runs/benchmarks/week6_closure_20261208_r1/m0_fp32_b1_fresh.onnx` (SHA-256 `7866f0f6ea2c5c91c642f509604737a84df64eab218c8fe800952d95d88c8faf`)
- **Overall Export Readiness:** `PARTIAL` (**Live Default `.venv` is `BLOCKED_ENVIRONMENT`**; isolated temp dependency runtime verified for ORT CPU / ORT CUDA / OpenVINO CPU; OpenVINO GPU & TensorRT **`BLOCKED_ENVIRONMENT`**)
- **Raw Receipts:**
  - Live `.venv` check: `D:\FireWatch_Audit\week6_p0_p1_closure_20261210T102200Z_634563bf\live_venv_probe.json`
  - Live isolated probe: `D:\FireWatch_Audit\week6_p0_p1_closure_20261210T102200Z_634563bf\isolated_backend_probes.json`
  - Historical pinned parity (`5b81e5e2`): `reports/audits/week6/next_blocker_execution_20261210_150030/{fresh_export_parity.json,export_artifact_reconciliation.json,P1_EXPORT_RUNTIME.md}`

## 1. Live Default `.venv` Environment Verification (`634563bf`)
Running `D:\DACN_NCKH\.venv\Scripts\python.exe -B -c "import onnx, onnxruntime, openvino, tensorrt, fastapi"` shows:
- `torch`: `2.5.1+cu121`, `ultralytics`: `8.4.190`, `cv2`: `5.0.0`, `pytest`: `9.2.0`.
- `onnx`: **`MISSING`** (`ModuleNotFoundError`) -> fresh PyTorch→ONNX live export in default `.venv` is `BLOCKED_ENVIRONMENT`.
- `onnxruntime`: **`MISSING`** (`ModuleNotFoundError`) -> ORT CPU & ORT CUDA in default `.venv` are `BLOCKED_ENVIRONMENT`.
- `openvino`: **`MISSING`** (`ModuleNotFoundError`) -> OpenVINO CPU/GPU in default `.venv` are `BLOCKED_ENVIRONMENT`.
- `tensorrt`: **`MISSING`** (`ModuleNotFoundError`), `fastapi`: **`MISSING`**.

## 2. Live Isolated Dependency Runtime Check (`634563bf`, Pinned ONNX `7866f0f6...`)
Probed using existing isolated packages (`TEMP\firewatch-week6-v5-20261210-023915\export-deps` and `TEMP\firewatch-week6-v6-20261210-120901\ort-gpu-1202`) without modifying `.venv`:
- **ONNX Runtime CPU `1.20.1`:** `exit 0`, providers `['CPUExecutionProvider']`, input `[1, 3, 640, 640]` (NCHW FP32), output `[1, 6, 8400]`.
- **OpenVINO CPU `2024.6.0-17404-4c0f47d2335-releases/2024/6`:** `exit 0`, available `['CPU']`, input `[1,3,640,640]`, output `[1,6,8400]`.
- **ONNX Runtime CUDA `1.20.2` (`disable_cpu_ep_fallback=1`):** `exit 0`, active `CUDAExecutionProvider`, `[1, 3, 640, 640] -> [1, 6, 8400]`.
- **OpenVINO GPU:** `exit 1` (`RuntimeError: [GPU] Context was not initialized for 0 device`) -> **`BLOCKED_ENVIRONMENT`**.
- **TensorRT (via ORT `1.20.2`, prior receipt):** `exit 3` (missing `onnxruntime_providers_tensorrt.dll` native TensorRT runtime, explicit CPU fallback rejected) -> **`BLOCKED_ENVIRONMENT`**.

## 3. Numerical Parity Contract & Preprocessing Consistency (`scripts/week6/run_export_parity_and_bench.py`)
Verified on `5b81e5e2` using 48 pinned technical video tensors (4 non-Val calibration clips × 12 frames; zero scientific Val/Test leakage), deterministic `_letterbox` (`640x640`), RGB NCHW `/255.0` FP32, greedy class-wise NMS (`conf=0.35`, `iou=0.70`, `max_det=25`), mapping `{0: smoke, 1: fire}`:
- **ORT CPU `1.20.1` (`FP32`):** `48/48` fully matched frames, `42/42` matched detections, min IoU `0.999997`, max conf delta `1.67e-6`, coord max abs diff `0.00235`, score max abs diff `5.28e-6` -> **`VERIFIED`** (`parity_pass_fp32=true`, `fresh_export_parity.json`).
- **OpenVINO CPU `2024.6.0` (`FP32`):** `48/48` frames, `42/42` detections, min IoU `0.999997`, max conf delta `9.54e-7`, coord diff `0.00427`, score diff `8.34e-6` -> **`VERIFIED`**.
- **ORT CUDA `1.20.2` (`FP32`, CPU fallback disabled):** `48/48` frames, `42/42` detections, `8,352` CUDA node events (`0` CPU fallback), min IoU `0.999997`, max conf delta `1.73e-6`, coord diff `0.00977`, score diff `8.14e-6` -> **`VERIFIED`**.

## 4. Limitations & Next Actions
- Fresh end-to-end decode+export live run in default `.venv` is blocked until `requirements-week6-export.txt` (`onnx`, `onnxruntime`/`onnxruntime-gpu`, `openvino`) is installed in `.venv` (and TensorRT native libs + Intel GPU OpenCL runtime if those optional targets are pursued).
- No silent fallback is permitted (`session.disable_cpu_ep_fallback=1` enforced on CUDA probe).
