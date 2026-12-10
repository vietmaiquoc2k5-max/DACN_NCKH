# WEEK 6 EXPORT & BACKEND PARITY REPORT — `week6/technical-closure-20261208` (V2)

- **Repository:** `vietmaiquoc2k5-max/DACN_NCKH`
- **Branch:** `week6/technical-closure-20261208` (`base HEAD: 70a2e950...`)
- **Code Improvements V2:** Đã vá `_compare_outputs()` trong `scripts/week6/run_export_parity_and_bench.py` để trả kết quả có cấu trúc (`shape_mismatch=True, parity_pass_fp32=False`) thay vì crash `ValueError` khi sai shape tensor, vá `_display_path()` hỗ trợ `--work-dir` ngoài `ROOT`, và bổ sung `tests/test_week6_export_parity_unit.py` (`4/4 PASSED`).

---

## 1. Contract & Checkpoint M0
- **Source Checkpoint (`M0`):** `runs\detect\runs\benchmarks\yolov8n_seed42\weights\best.pt` (`SHA-256: f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`)
- **Contract:** `LetterBox(640x640, auto=False, pad=114)`, `BGR->RGB`, `NCHW`, `float32 / 255.0`; Input `[1, 3, 640, 640]` -> Output `[1, 6, 8400]`; `0 = smoke`, `1 = fire`; Class-wise greedy NMS (`conf=0.35`, `iou=0.70`, `max_det=25`).

## 2. Trạng thái từng Backend (Phân tách chạy live trên `.venv` mặc định vs Receipt lịch sử `55941296`)

| Backend | Live Run trên `.venv` hiện tại (`70a2e950`, `live_export_receipt.json`) | Receipt lịch sử đã commit (`week6_export_parity_receipt_20261208.json`, `55941296`) | Kết luận từng Backend |
|---|---|---|---|
| **PyTorch FP32 / FP16 Baseline** | Khả dụng (`torch 2.5.1+cu121`, RTX 4050 GPU), chạy làm tham chiếu (`exit 0`) | Tham chiếu `48/48` frames (`42` detections) | **PASS** *(Baseline)* |
| **ONNX Runtime CPU (`CPUExecutionProvider`)** | **`BLOCKED_ENVIRONMENT`** (`exit_code: 3` — `.venv` mặc định thiếu `onnx`, `onnxruntime`) | `PARITY_VERIFIED`: `48/48` frames, `42/42` dets, min IoU `0.999997`, `coord_max=0.00235`, `score_max=5.66e-6` (`onnxruntime 1.20.1`, ONNX SHA `7866f0f6...`) | **PASS** *(trên receipt `55941296`)* / **`BLOCKED_ENVIRONMENT`** *(trong `.venv` mặc định)* |
| **OpenVINO CPU (`CPU`)** | **`BLOCKED_ENVIRONMENT`** (`exit_code: 3` — `.venv` mặc định thiếu `openvino`) | `PARITY_VERIFIED`: `48/48` frames, `42/42` dets, min IoU `0.999997`, `coord_max=0.00458`, `score_max=8.73e-6` (`openvino 2024.6.0`, XML SHA `b8de997a...`) | **PASS** *(trên receipt `55941296`)* / **`BLOCKED_ENVIRONMENT`** *(trong `.venv` mặc định)* |
| **ONNX Runtime CUDA EP** | **`BLOCKED_ENVIRONMENT`** (`exit_code: 3`) | **`BLOCKED_ENVIRONMENT`** (`no CUDAExecutionProvider` trong ORT `1.20.1`) | **`BLOCKED_ENVIRONMENT`** |
| **OpenVINO GPU** | **`BLOCKED_ENVIRONMENT`** (`exit_code: 3`) | **`BLOCKED_ENVIRONMENT`** (`available_devices=['CPU']`) | **`BLOCKED_ENVIRONMENT`** |
| **TensorRT FP16** | **`BLOCKED_ENVIRONMENT`** (`exit_code: 3`) | **`BLOCKED_ENVIRONMENT`** (`No module named 'tensorrt'`) | **`BLOCKED_ENVIRONMENT`** |

> Không có hiện tượng fallback âm thầm sang PyTorch ở bất kỳ backend nào; trường hợp sai shape tensor, đảo class `0/1`, lệch box và đổi NMS IoU đã được unit test khóa tại `tests/test_week6_export_parity_unit.py`.
