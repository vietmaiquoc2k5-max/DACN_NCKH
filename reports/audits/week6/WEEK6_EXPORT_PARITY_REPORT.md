# FIREWATCH — BÁO CÁO EXPORT & BACKEND PARITY TUẦN 6 (WEEK6_EXPORT_PARITY_REPORT)

- **Ngày kiểm chứng:** 05/12/2026 (UTC+7)
- **RUN ID:** `week6_closure_20261205_ebf22804`
- **Source Commit:** `ebf228043e1b7049821c0fbbd5acc35f032df123` (nhánh `fix-4`)
- **Bằng chứng raw:**
  - [p1_export_and_parity_report.json](../../../runs/week6_closure_20261205_ebf22804/p1_export_parity/p1_export_and_parity_report.json)
  - [p1_parity_rows.jsonl](../../../runs/week6_closure_20261205_ebf22804/p1_export_parity/p1_parity_rows.jsonl)
- **Kết luận hạng mục Export & Parity:** **`PARTIAL`** — **ONNX Runtime CPU FP32 (B4)** và **OpenVINO CPU FP32 (B1 & B4)** đạt **`PASS`** thực tế trên 96 khung hình thật (61/61 detections khớp tuyệt đối); **ONNX Runtime CUDA EP**, **OpenVINO GPU** và **TensorRT FP16** ở trạng thái **`BLOCKED_ENVIRONMENT`**.

---

## 1. CHECKPOINT, PREPROCESSING, POSTPROCESSING & CLASS MAPPING

- **Checkpoint gốc đối chứng:** `runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt` (Baseline M0 — YOLOv8n seed 42)
  - **SHA-256:** `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`
  - **Kích thước:** `6,247,332 bytes`
- **Class Mapping đã xác minh trực tiếp trên model:** `{0: "SMOKE", 1: "FIRE"}` *(nhất quán giữa `src/detector.py`, `scripts/benchmark_week6_runtime.py`, và export manifest)*.
- **Lưu ý khác biệt checkpoint production:** Tệp `best.pt` ở thư mục gốc (`b91633799ceb052c...`) khác SHA với M0 (`f3631798de1c...`) và Strategy C (`356a288f045d...`). Toàn bộ export & parity hiện tại được pin trên M0.
- **Preprocessing dùng chung cho mọi backend trong phép đo parity:**
  - `LetterBox(new_shape=(640, 640), auto=False)` (vuông 640×640)
  - Đảo kênh `BGR → RGB`, chuyển layout `HWC → NCHW`, chuẩn hóa chia `255.0` (FP32; FP16 cho PyTorch CUDA).
  - Xác minh đẳng thức tensor đầu vào giữa PyTorch CPU FP32 và ONNX/OpenVINO: **96/96 khung hình khớp bit-exact (`np.array_equal == True`)**.
- **NMS & Postprocessing dùng chung:**
  - Ultralytics `non_max_suppression(conf=0.35, iou=0.70, max_det=25, nc=2)` (class-aware NMS).
  - `ops.scale_boxes((640, 640), xyxy, frame.shape)`.

---

## 2. KIỂM ĐỊNH CẤU TRÚC FILE EXPORT (SHAPE, DTYPE, OPSET, SHA-256)

Nguồn các tệp export đã được kiểm chứng lại bằng `onnx.checker.check_model(..., full_check=True)` và `openvino.Core().read_model(...)` trong phiên `week6_closure_20261205_ebf22804`:

| Batch | Format | Tệp | Opset / IR | Input Shape & Dtype | Output Shape & Dtype | Static/Dynamic | Checker | SHA-256 |
| :---: | :--- | :--- | :---: | :--- | :--- | :---: | :---: | :--- |
| **B1** | ONNX | `runs/week6_finalization/.../m0_fp32_b1.onnx` | Opset 17 | `images: [1, 3, 640, 640]` FLOAT | `predictions: [1, 6, 8400]` FLOAT | Static | **PASS** | `93e63f4261db8c436c0721eff83bec9f7a7fcb74b4c5a69900890a44437add86` |
| **B1** | OpenVINO | `m0_fp32_b1.xml` / `.bin` | IR FP32 | `[1, 3, 640, 640]` f32 | `[1, 6, 8400]` f32 | Static | **PASS** | XML: `3c6da38c...` / BIN: `448e2a56...` |
| **B2** | ONNX | `runs/week6_finalization/.../m0_fp32_b2.onnx` | Opset 17 | `images: [2, 3, 640, 640]` FLOAT | `predictions: [2, 6, 8400]` FLOAT | Static | **PASS** | `1dd9ce76380783b10a175efa0b3bfb9f4ae5689d91c418a04adab2ddd5b2588a` |
| **B2** | OpenVINO | `m0_fp32_b2.xml` / `.bin` | IR FP32 | `[2, 3, 640, 640]` f32 | `[2, 6, 8400]` f32 | Static | **PASS** | XML: `1c6d4b23...` / BIN: `f156e7e5...` |
| **B4** | ONNX | `runs/week6_finalization/.../m0_fp32_b4.onnx` | Opset 17 | `images: [4, 3, 640, 640]` FLOAT | `predictions: [4, 6, 8400]` FLOAT | Static | **PASS** | `35ad5933449bbdb8f3b0d145f7e72fc51402b8e36f1be0772fe4d6c54bbc96ef` |
| **B4** | OpenVINO | `m0_fp32_b4.xml` / `.bin` | IR FP32 | `[4, 3, 640, 640]` f32 | `[4, 6, 8400]` f32 | Static | **PASS** | XML: `00498db2...` / BIN: `1cf35cf3...` |
| **—** | TensorRT | *(Chưa tạo)* | — | — | — | — | **BLOCKED_ENVIRONMENT** | — |

---

## 3. KẾT QUẢ PARITY THỰC TẾ TRÊN 96 KHUNG HÌNH (24 ROUNDS × 4 VIDEO AVI)

- **Nguồn dữ liệu đầu vào:** 4 tệp AVI đã pin SHA-256 (`FireSmokeLabeler/videos/posVideo1.868.avi`..`posVideo4.873.avi`), 24 khung hình liên tiếp mỗi video = **96 khung hình** (trong đó PyTorch CPU FP32 tạo ra tổng cộng **61 detections**).
- **Baseline đối chứng:** `PyTorch CPU FP32` (batch 1).
- **Ngưỡng tolerance định nghĩa trước:**
  - FP32 raw tensor: `coord_max_abs <= 0.1`, `score_max_abs <= 0.0001`
  - FP16 raw tensor: `coord_max_abs <= 2.0`, `score_max_abs <= 0.01`
  - Detection matching: cùng `cls_id`, `IoU >= 0.98`, `|Δconf| <= 0.01`.

| Backend & Precision | Execution Provider / Device thực tế | Frames Khớp Input | Frames Khớp Full Det | Detections (Ref / Run / Matched) | Raw Coord Max Abs | Raw Score Max Abs | Max ΔConf (Matched) | Min Matched IoU | Trạng thái |
| :--- | :--- | :---: | :---: | :---: | ---: | ---: | ---: | ---: | :---: |
| **ONNX Runtime CPU FP32 (B4)** | `['CPUExecutionProvider']` | 96 / 96 | 96 / 96 | 61 / 61 / **61** | `0.005257` | `3.76e-06` | `1.55e-06` | `1.0000` | **PASS** |
| **OpenVINO CPU FP32 (B4)** | `['CPU']` | 96 / 96 | 96 / 96 | 61 / 61 / **61** | `0.005264` | `5.72e-06` | `2.15e-06` | `1.0000` | **PASS** |
| **OpenVINO CPU FP32 (B1)** | `['CPU']` | 96 / 96 | 96 / 96 | 61 / 61 / **61** | `0.005264` | `5.72e-06` | `2.15e-06` | `1.0000` | **PASS** |
| **PyTorch CUDA FP16 (B1)** *(so với FP32 CPU)* | `cuda:0` (RTX 4050 Laptop) | 96 / 96 (`atol=1e-3`) | 92 / 96 | 61 / 61 / **57** | `6.0353` *(raw 8400 anchors)* | `0.006631` | `0.001348` | `0.9818` | **FAIL (ngưỡng chặt FP32/IoU≥0.98)** *(ghi chú 1)* |
| **ONNX Runtime CUDA EP** | *Không khả dụng* | — | — | — | — | — | — | — | **BLOCKED_ENVIRONMENT** |
| **OpenVINO GPU** | *Không khả dụng* | — | — | — | — | — | — | — | **BLOCKED_ENVIRONMENT** |
| **TensorRT FP16** | *Không khả dụng* | — | — | — | — | — | — | — | **BLOCKED_ENVIRONMENT** |

> **Ghi chú 1 (Độ nhạy FP16 vs FP32 trên PyTorch CUDA):** Phép so sánh thực nghiệm giữa `PyTorch CUDA FP16` và `PyTorch CPU FP32` cho thấy tổng số đối tượng phát hiện hoàn toàn trùng khớp (**61 vs 61**) và độ lệch xác suất rất nhỏ (`max_conf_delta = 0.001348`, `score_max_abs = 0.006631 <= 0.01`). Tuy nhiên, trên 4/61 hộp nhỏ sau bước làm tròn tọa độ `int(x1,y1,x2,y2)`, chỉ số IoU giữa FP16 và FP32 thấp hơn một chút so với ngưỡng cực chặt `0.98`, và `coord_max_abs` trên toàn bộ 8.400 raw anchor chưa lọc đạt `6.035 px` (thường rơi vào các anchor background confidence ≈ 0). Đây là đặc tính lượng tử hóa FP16 thực tế cần báo cáo trung thực thay vì bỏ qua.

---

## 4. XÁC MINH CHỐNG FALLBACK ÂM THẦM & BLOCKER MÔI TRƯỜNG

1. **ONNX Runtime CUDA EP (`BLOCKED_ENVIRONMENT`):**
   - Vendored `onnxruntime 1.20.1` chỉ có `["AzureExecutionProvider", "CPUExecutionProvider"]`.
   - Khi chạy `scripts/week6/benchmark_exported_runtime.py --backend ort --device gpu ...`, tiến trình chủ động dừng fail-closed với **exit code `3`** và ghi `{"scope": "BLOCKED", "reason": "Requested native GPU provider/device is unavailable"}` — **không có fallback âm thầm sang CPU**.
2. **OpenVINO GPU (`BLOCKED_ENVIRONMENT`):**
   - `openvino 2024.6.0` chỉ nhận diện `Core.available_devices = ['CPU']` (không có Intel iGPU/dGPU driver tương thích OpenVINO trên phiên thực thi; GPU rời là NVIDIA RTX 4050).
   - Chạy `--backend openvino --device gpu` trả **exit code `3`** (fail-closed, không fallback CPU).
3. **TensorRT FP16 (`BLOCKED_ENVIRONMENT`):**
   - Phần cứng có `NVIDIA GeForce RTX 4050 Laptop GPU` (SM 8.9, Driver `617.42`, VRAM `6141 MiB`).
   - Lệnh tái hiện blocker:
     - `.\.venv\Scripts\python.exe -B -c "import tensorrt"` → Exit `1` (`ModuleNotFoundError: No module named 'tensorrt'`).
     - `where.exe trtexec nvcc` → Exit `1` (không có TensorRT SDK và CUDA Toolkit CLI trên PATH).
4. **Main `.venv` thiếu gói export:**
   - Lệnh `.\.venv\Scripts\python.exe -B -c "import onnx, onnxruntime, openvino"` trả `ModuleNotFoundError` nếu không gắn `sys.path` tới thư mục vendor `runs/benchmarks/week6_sprint/sprint_20261129_cbb0ad36/blocker_unlock_20261129_cbb0ad36/export_deps`. Cần ghi nhận rõ điều kiện tái lập này.

---

## 5. LỆNH TÁI LẬP KIỂM CHỨNG EXPORT & PARITY

```powershell
# Tái lập kiểm định cấu trúc ONNX/OpenVINO và parity 96 khung hình
.\.venv\Scripts\python.exe -B C:\Users\Admin\.gemini\antigravity\brain\86e9e1b1-4916-4007-9190-84e742284f02\scratch\p1_run_export_parity.py

# Xác minh fail-closed cho GPU native (kỳ vọng exit 3)
$env:OPENVINO_TELEMETRY_OPTOUT="1"; $env:PYTHONPATH="."
.\.venv\Scripts\python.exe -B -m scripts.week6.benchmark_exported_runtime --backend ort --device gpu --output runs/<NEW_RUN_ID>/ort_gpu
.\.venv\Scripts\python.exe -B -m scripts.week6.benchmark_exported_runtime --backend openvino --device gpu --output runs/<NEW_RUN_ID>/openvino_gpu
```
