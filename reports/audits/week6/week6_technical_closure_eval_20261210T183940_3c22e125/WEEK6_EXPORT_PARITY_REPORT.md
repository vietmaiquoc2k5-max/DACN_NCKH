# WEEK 6 EXPORT & BACKEND PARITY REPORT — `week6/technical-closure-20261208` (V3 CLOSURE)

- **Repository:** `vietmaiquoc2k5-max/DACN_NCKH`
- **Branch:** `week6/technical-closure-20261208`
- **Source Run ID (Live V3 với vendored `export_deps`):** `week6_export_bench_20261210_144554` (`v3_export_receipt.json`, base SHA `6106ca68167c6cefff0ed1057cfe76da22f40d1d`)
- **Code Improvements V3:** Bổ sung `ort_sess.disable_fallback()`, xuất/đối soát đồng thời `batch=1` và `batch=4` (`--include-batched`), OpenVINO `PERFORMANCE_HINT=THROUGHPUT`, và mở rộng `tests/test_week6_export_parity_unit.py` lên `5/5 PASSED` (bao gồm kiểm thử contract `_bench_batched` và out-of-repo `--work-dir` tương thích đa nền tảng).

---

## 1. Contract & Checkpoint M0
- **Source Checkpoint (`M0`):** `runs\detect\runs\benchmarks\yolov8n_seed42\weights\best.pt` (`SHA-256: f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`)
- **Preprocessing & Postprocessing:** `LetterBox(640x640, auto=False, pad=114)`, `BGR->RGB`, `NCHW`, `float32 / 255.0`; `0 = smoke`, `1 = fire`; Class-wise greedy NMS (`conf=0.35`, `iou=0.70`, `max_det=25`).
- **Input Tensor Hash (`48` frames từ 4 video parity):** `7a83a3ab97eb22f1a94bad07eb636e64ba7aef980399ee677a0015b10898abb7`.

## 2. Trạng thái từng Backend (Live Run V3 trên `export_deps` vs `.venv` mặc định)

| Backend | Trạng thái trong `.venv` mặc định | Live Run V3 (`week6_export_bench_20261210_144554`, vendored `export_deps`) | Export Artifact & SHA-256 | Kết luận từng Backend |
|---|---|---|---|---|
| **PyTorch FP32 / FP16 Baseline** | Khả dụng (`torch 2.5.1+cu121`, RTX 4050) | Reference `48/48` frames (`42` detections), `exit 0` | `m0` `f3631798...` | **PASS** *(Baseline)* |
| **ONNX Runtime CPU (`B=1`, `CPUExecutionProvider`)** | `BLOCKED_ENVIRONMENT` (`exit 3`, thiếu `onnx`/`ort`) | **`PARITY_VERIFIED` (`exit 0`)**: `48/48` frames, `42/42` dets, `min_iou=0.999997`, `coord_max=0.00235`, `score_max=5.662e-6`, `conf_delta=1.848e-6` (`ort 1.20.1`) | `m0_fp32_b1_fresh.onnx` (`7866f0f6...`, opset 17, `[1,3,640,640]->[1,6,8400]`) | **PASS** *(CPU `B=1`)* |
| **ONNX Runtime CPU (`B=4`, `CPUExecutionProvider`)** | `BLOCKED_ENVIRONMENT` (`exit 3`) | **`PARITY_VERIFIED` (`exit 0`)**: `48/48` frames, `42/42` dets, `min_iou=0.999997`, `coord_max=0.00235`, `score_max=5.662e-6` | `m0_fp32_b4_fresh.onnx` (`b4717b2a...`, `[4,3,640,640]->[4,6,8400]`) | **PASS** *(CPU `B=4`)* |
| **OpenVINO CPU (`B=1`, `CPU`)** | `BLOCKED_ENVIRONMENT` (`exit 3`, thiếu `openvino`) | **`PARITY_VERIFIED` (`exit 0`)**: `48/48` frames, `42/42` dets, `min_iou=0.999997`, `coord_max=0.00458`, `score_max=8.732e-6`, `conf_delta=9.537e-7` (`ov 2024.6.0`) | `m0_fp32_b1_fresh.xml` (`b8de997a...`) / `.bin` (`dda61314...`) | **PASS** *(CPU `B=1`)* |
| **OpenVINO CPU (`B=4`, `THROUGHPUT`)** | `BLOCKED_ENVIRONMENT` (`exit 3`) | **`PARITY_VERIFIED` (`exit 0`)**: `48/48` frames, `42/42` dets, `min_iou=0.999997`, `coord_max=0.00458`, `score_max=8.732e-6` | `m0_fp32_b4_fresh.xml` (`425b1355...`) / `.bin` (`03410085...`) | **PASS** *(CPU `B=4`)* |
| **ONNX Runtime CUDA EP** | `BLOCKED_ENVIRONMENT` (`exit 3`) | **`BLOCKED_ENVIRONMENT` (`exit 3`)** (`ort_providers=['AzureExecutionProvider', 'CPUExecutionProvider']`) | — | **`BLOCKED_ENVIRONMENT`** |
| **OpenVINO GPU** | `BLOCKED_ENVIRONMENT` (`exit 3`) | **`BLOCKED_ENVIRONMENT` (`exit 3`)** (`openvino_devices=['CPU']`) | — | **`BLOCKED_ENVIRONMENT`** |
| **TensorRT FP16** | `BLOCKED_ENVIRONMENT` (`exit 3`) | **`BLOCKED_ENVIRONMENT` (`exit 3`)** (`No module named 'tensorrt'`) | — | **`BLOCKED_ENVIRONMENT`** |

> Không có fallback âm thầm sang PyTorch ở bất kỳ backend nào; ONNX Runtime tắt fallback tường minh qua `disable_fallback()`, và các lỗi shape/class/bbox/NMS được khóa trong `tests/test_week6_export_parity_unit.py` (`5/5 PASSED`).
