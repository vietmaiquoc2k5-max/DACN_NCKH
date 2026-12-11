# WEEK 6 EXPORT & BACKEND PARITY FINAL (`week6_closure_v4_20261211`)

- **Run ID:** `week6_export_bench_v4_20261211` (`2026-12-11T07:22:43Z`)
- **Base Source Commit:** `a65b343af9a7a49b19f704722a5311d8784461c3` (chạy trên `scripts/week6/run_export_parity_and_bench.py` V4 với vendored `export_deps`)
- **Raw Receipt:** `D:\FireWatch_Audit\week6_closure_v4_20261211\v4_export_receipt.json` (`exit 0`, log `v4_export_bench.log`)

---

## 1. Checkpoint, Preprocessing, Postprocessing & Input Provenance
- **Checkpoint `M0`:** `runs\detect\runs\benchmarks\yolov8n_seed42\weights\best.pt` (`SHA-256: f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`)
- **Class Mapping:** `{"0": "smoke", "1": "fire"}` (khớp 100% giữa PyTorch, ONNX, OpenVINO)
- **Preprocessing:** `LetterBox(640x640, auto=False, pad=114), BGR->RGB, NCHW, float32 / 255.0`
- **Postprocessing / NMS:** Deterministic class-wise greedy NMS (`conf=0.35`, `iou=0.70`, `max_det=25`, `nc=2`)
- **Input Tensor SHA-256 (`48` frames từ 4 AVI parity):** `7a83a3ab97eb22f1a94bad07eb636e64ba7aef980399ee677a0015b10898abb7`
- **Environment:** `Python 3.10.11`, `torch 2.5.1+cu121`, `cv2 5.0.0`, `onnx 1.17.0`, `onnxruntime 1.20.1` (`['AzureExecutionProvider', 'CPUExecutionProvider']`), `openvino 2024.6.0` (`['CPU']`), `tensorrt: null`

---

## 2. Kết quả từng Backend (không silent fallback)

| Backend | Shape Mode & Tensor Shape | Export Artifact & SHA-256 | Frames / Dets Matched | Numerical Parity (`coord_max` / `score_max` / `min_IoU`) | Trạng thái |
|---|---|---|---|---|---|
| **PyTorch FP32/FP16 Baseline** | Static `[1,3,640,640]->[1,6,8400]` | M0 `f3631798...` | `48 / 48` (`42` ref dets) | Reference (`0.0`) | **PASS** *(Baseline)* |
| **ONNX Runtime CPU (`B=1`)** (`CPUExecutionProvider`, `disable_fallback()`) | Static opset 17 `[1,3,640,640]->[1,6,8400]` | `m0_fp32_b1_fresh.onnx` (`7866f0f6ea2c5c91c642f509604737a84df64eab218c8fe800952d95d88c8faf`) | `48 / 48` (`42 / 42`) | `coord_max=0.00235`, `score_max=5.662e-6`, `conf_delta=1.848e-6`, `IoU=0.999997` | **PASS** (`PARITY_VERIFIED`) |
| **ONNX Runtime CPU (`B=4`)** (`CPUExecutionProvider`, `disable_fallback()`) | Static opset 17 `[4,3,640,640]->[4,6,8400]` | `m0_fp32_b4_fresh.onnx` (`b4717b2a4ebfa4b60268cd85b4c50fce7b358f9985cdf722e8ddad389e30eaaf`) | `48 / 48` (`42 / 42`) | `coord_max=0.00235`, `score_max=5.662e-6`, `conf_delta=1.848e-6`, `IoU=0.999997` | **PASS** (`PARITY_VERIFIED`) |
| **OpenVINO CPU (`B=1`)** (`execution_device=['CPU']`) | Static FP32 `[1,3,640,640]->[1,6,8400]` | `.xml` (`b8de997a...`) / `.bin` (`dda61314...`) | `48 / 48` (`42 / 42`) | `coord_max=0.00458`, `score_max=8.732e-6`, `conf_delta=9.537e-7`, `IoU=0.999997` | **PASS** (`PARITY_VERIFIED`) |
| **OpenVINO CPU (`B=4` `THROUGHPUT`)** (`execution_device=['CPU']`) | Static FP32 `[4,3,640,640]->[4,6,8400]` | `.xml` (`425b1355...`) / `.bin` (`03410085...`) | `48 / 48` (`42 / 42`) | `coord_max=0.00458`, `score_max=8.732e-6`, `conf_delta=9.537e-7`, `IoU=0.999997` | **PASS** (`PARITY_VERIFIED`) |
| **ONNX Runtime CUDA EP** | — | — | `NOT_RUN` | `Available ORT providers=['AzureExecutionProvider', 'CPUExecutionProvider']` | **`BLOCKED_ENVIRONMENT`** (`exit 3`) |
| **OpenVINO GPU** | — | — | `NOT_RUN` | `OpenVINO available_devices=['CPU']` | **`BLOCKED_ENVIRONMENT`** (`exit 3`) |
| **TensorRT FP16** | — | — | `NOT_RUN` | `No module named 'tensorrt'; trtexec/nvcc unavailable on host` | **`BLOCKED_ENVIRONMENT`** (`exit 3`) |

> Lưu ý: `.venv` mặc định của repo chưa cài `onnx`/`onnxruntime`/`openvino` (chỉ có trong vendored `export_deps` / `requirements-week6-export.txt`), khi chạy thiếu package sẽ từ chối fallback và báo `BLOCKED_ENVIRONMENT`. Bộ kiểm thử unit `tests/test_week6_export_parity_unit.py` + `tests/test_week6_export_safety.py` đạt **`10/10 PASSED` (`exit 0`)**.
