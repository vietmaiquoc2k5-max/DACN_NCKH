# WEEK 6 EXPORT & BACKEND PARITY REPORT — `week6/technical-closure-20261208`

- **Repository:** `vietmaiquoc2k5-max/DACN_NCKH`
- **Audited Branch / HEAD:** `week6/technical-closure-20261208` @ `3c22e125d2786d1590feb8918c1c9d0e1740ff29`
- **Primary Evidence Receipt:** [week6_export_parity_receipt_20261208.json](../../../deliverables/week6/week6_export_parity_receipt_20261208.json) (`run_id = week6_closure_20261208_r1`, `git_sha = 559412965dc98e6134c652fa1e514e6e21c15598`)

---

## 1. Contract Preprocessing, Shape, Class Mapping & NMS

- **Source Checkpoint (`M0`):** `runs\detect\runs\benchmarks\yolov8n_seed42\weights\best.pt` (`SHA-256: f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`)
- **Preprocessing:** `LetterBox(640x640, auto=False, pad=114)`, `BGR->RGB`, `NCHW`, `float32 / 255.0`
- **Input / Output Shape (Static Batch-1):** `[1, 3, 640, 640]` -> `[1, 6, 8400]`
- **Class Mapping:** `0 = smoke`, `1 = fire`
- **Postprocessing:** Deterministic class-wise greedy NMS (`conf = 0.35`, `iou = 0.70`, `max_det = 25`, `nc = 2`)
- **Input Parity Videos (`SHA-256` tensor `7a83a3ab97eb22f1a94bad07eb636e64ba7aef980399ee677a0015b10898abb7`):**
  `posVideo1.868.avi`, `posVideo10.869.avi`, `negsVideo1.858.avi`, `negsVideo10.1072.avi`

---

## 2. Export Artifacts & Parity Matrix (trên `3c22e125`)

| Backend | Export Status & Artifact SHA-256 | Frames / Dets Matched | Min Matched IoU | Max Conf / Score Delta | Coord Max Abs Diff | Status |
|---|---|---:|---:|---:|---:|---|
| **ONNX CPU (`onnxruntime 1.20.1`, `CPUExecutionProvider`)** | `PASS` (`opset 17`, `12,246,943 bytes`, `7866f0f6ea2c...`) | `48 / 48` frames, `42 / 42` dets | `0.999997` | `1.848e-6` / `5.662e-6` | `0.002350` | **VERIFIED (`PASS`)** |
| **OpenVINO CPU (`openvino 2024.6.0`, `CPU`)** | `PASS` (`xml: b8de997a4538...`, `bin: dda613148fba...`) | `48 / 48` frames, `42 / 42` dets | `0.999997` | `9.537e-7` / `8.732e-6` | `0.004578` | **VERIFIED (`PASS`)** |
| **ONNX Runtime CUDA EP** | N/A trên receipt `3c22e125` (`no CUDAExecutionProvider` in ORT 1.20.1; exit `3`) | `NOT_RUN` trên `3c22e125` *(Isolated ORT `1.20.2` verified riêng trên `fix/week6` ở `WEEK6_CLOSURE_V6.md`)* | — | — | — | **BLOCKED_ENVIRONMENT** *(trên env mặc định)* |
| **OpenVINO GPU** | Exit `3` (`available_devices = ['CPU']`, no GPU device) | `NOT_RUN` | — | — | — | **BLOCKED_ENVIRONMENT** |
| **TensorRT FP16** | Exit `3` (`No module named 'tensorrt'; trtexec/nvcc unavailable`) | `NOT_RUN` | — | — | — | **BLOCKED_ENVIRONMENT** |

---

## 3. Khoảng trống Môi trường & Provenance

1. Môi trường `.venv` mặc định của workspace hiện thiếu `onnx`, `onnxruntime`, `openvino`, `tensorrt`, `fastapi` nên việc export/benchmark phụ thuộc môi trường cài tách biệt (isolated deps).
2. Receipt `week6_export_parity_receipt_20261208.json` ghi `git_sha = 55941296` (trước commit `55604b3c` thêm script `run_export_parity_and_bench.py`) và chưa lưu raw tensor output từng frame trên `3c22e125`.
3. Không có fallback âm thầm sang PyTorch ở bài kiểm tra parity. **Kết luận Export: `PARTIAL`.**
