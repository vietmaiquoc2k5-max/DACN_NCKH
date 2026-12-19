# Week 6 — Geometry149 Proposals & Technical Execution Summary

- **Branch:** `week6/technical-closure-20261208`
- **Baseline HEAD:** `dc45de4fe175e600ce25c613f561df0e184d0e76`
- **Scientific Gate:** `BLOCKED` (`phase_3_eligible=false`) — giữ nguyên hoàn toàn, không chạy Phase 3, không thay đổi Ground Truth hay dataset split.
- **Bảo toàn dữ liệu & tiến độ:** Giữ nguyên toàn bộ 95/95 ảnh nhóm làm tròn đã `CONFIRM` (`182` revisions, `53` quyết định lô), giữ khóa chỉ đọc 27/27 ảnh `Test`, không tự phê duyệt bất kỳ ảnh nào trong 149 ảnh `MANUAL_GEOMETRY`.

## 1. Đề xuất Bounding Box cho 149 ảnh (`MANUAL_GEOMETRY`)

- **Phạm vi:** 149/149 ảnh thuộc tập `train`, toàn bộ khớp SHA-256 ảnh và nhãn đã pin.
- **Kết quả sinh đề xuất (`GEOMETRY149_PROPOSALS.csv`, `GEOMETRY149_PREVIEW_MANIFEST.json`):**
  - 149/149 ảnh có đề xuất clipping giao hình học chính xác (`Fraction` trên `[0, 1] × [0, 1]`), tổng `196` bbox vượt biên, toàn bộ mang hành động `HUMAN_VALIDATE_PROPOSAL` (`0` ảnh tự động phê duyệt, `0` bbox bị mất/rỗng).
  - 149/149 ảnh preview so sánh gốc/đề xuất đã lưu cục bộ tại `%TEMP%\firewatch-geometry149-bcae4d176b3d4e4187c7b2f0fb3fc547\geometry149-previews` (ngoài repository).
  - Bảo toàn kho reviewer đã xác minh (`PRESERVATION_RECEIPT.json`): `integrity_check = ok`, `reviewer_rows = 182`, `prior_182_byte_identical = true`, `confirmed_round_trip = 95/95`.
- **Tích hợp Annotation Studio (opt-in):**
  - Module mới: `ground_truth_studio/dfire_geometry.py`; cập nhật `ground_truth_studio/dfire_review.py` và `ground_truth_studio/dfire_page.py`.
  - Kích hoạt chế độ hỗ trợ kiểm định hình học bằng biến môi trường `GT_DFIRE_GEOMETRY_ASSIST=1`. Khi bật, nhóm **Kiểm định hình học** hiển thị cạnh vượt biên màu đỏ, bảng vượt biên/IoU, nút radio chọn giữ tọa độ gốc hoặc dùng đề xuất clipping (chỉ đọc cho tới khi người dùng bấm lưu + tích xác nhận) và nút **Xác nhận và chuyển ảnh tiếp theo**.
- **Lệnh mở Annotation Studio (PowerShell tại `D:\DACN_NCKH`):**

```powershell
Set-Location D:\DACN_NCKH
$env:GT_DFIRE_GEOMETRY_ASSIST = "1"
.\.venv\Scripts\python.exe -B -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1 --server.port 8514
```

## 2. Export Parity (Non-Empty Detections) & TensorRT 11.2.1.2

Nguồn checkpoint pin: `runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt` (`SHA-256: f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`, `0=smoke`, `1=fire`).

### 2.1. ONNX Runtime CPU, OpenVINO CPU & PyTorch CUDA (`raw/NONEMPTY_PARITY.json`)
Fixture độc lập: `flames-closeup.jpg` + bản lật ngang (`2` detection lửa sau NMS, `conf=0.35`, `iou=0.70`), tham chiếu `PyTorch CPU FP32`:

| Backend | Provider / Thiết bị | Khớp Detection | `min_matched_iou` | `coord_max_abs_diff` | `score_max_abs_diff` | Strict FP32 Parity |
| --- | --- | :---: | :---: | :---: | :---: | :---: |
| ONNX Runtime 1.20.1 | `CPUExecutionProvider` | 2/2 | 0.999999 | 0.000793 | 9.24e-07 | **PASS** |
| OpenVINO 2024.6 | `CPU` | 2/2 | 0.999999 | 0.001007 | 1.09e-06 | **PASS** |
| PyTorch CUDA (`TF32=True`) | RTX 4050 Laptop GPU | 2/2 | 0.999621 | 0.651367 | 2.51e-04 | FAIL (lệch TF32) |
| PyTorch CUDA (`TF32=False`) | RTX 4050 Laptop GPU | 2/2 | 0.999999 | 0.001068 | 1.40e-06 | **PASS** |

Ngoài ra, trong `raw/CPU_BEFORE_EXPORT.json` và `raw/CPU_AFTER_EXPORT.json`, cả ONNX Runtime CPU (B1 & B4) và OpenVINO CPU (B1 & B4 THROUGHPUT) đều đạt `48/48` khung, `42/42` detection khớp (`min_matched_iou = 0.999997`, `PARITY_VERIFIED`).

### 2.2. TensorRT 11.2.1.2 Native CUDA (`raw/TENSORRT_PROBE.json`)
Cài đặt cô lập trong `%TEMP%\firewatch-geometry149-bcae4d176b3d4e4187c7b2f0fb3fc547\trt-cu12-11.2.1.2` (không thay đổi `.venv`). Ghi chú API: TensorRT 11.2.1.2 loại bỏ `BuilderFlag.FP16` kiểu yếu; engine FP16 được build bằng `NetworkDefinitionCreationFlag.STRONGLY_TYPED` từ ONNX FP16 opset 17 đã qua `onnx.checker`.

| TensorRT Engine | Input/Output Dtype | Khớp Detection | `min_matched_iou` | `coord_max_abs_diff` | `p50` (ms) | `p95` (ms) | Trạng thái |
| --- | --- | :---: | :---: | :---: | :---: | :---: | --- |
| FP32 (`TF32 disabled`) | `FLOAT` | 2/2 | 0.999999 | 0.000793 | 3.615 | 7.012 | **PASS (Strict FP32)** |
| FP16 (`STRONGLY_TYPED`) | `HALF` | 2/2 | 0.992657 | 6.153442 (raw 8400 anchors) | 4.443 | 5.107 | **PASS (NMS IoU ≥ 0.99)** |

> Lưu ý phạm vi: Số đo latency trên là `single-stream model-only` trên ảnh fixture độc lập, **không phải** nghiệm thu 4 luồng RTSP vật lý. `onnxruntime_cuda_ep` và `openvino_gpu` giữ `BLOCKED_ENVIRONMENT`.

## 3. Tối ưu CPU đa luồng (`scripts/week6/run_export_parity_and_bench.py`)

- **Thay đổi:** Thêm tùy chọn opt-in `--ov-share-batch-tensors` dùng `ov_b4_req.infer({0: inp}, share_inputs=True, share_outputs=True)` cho bộ đệm batch 4 liên tục.
- **Kết quả đo 4 luồng phát lại AVI cục bộ (3 lượt × 60s, `imgsz=640`, `ov_streams=1`, `ov_threads=11`, `cv_threads=1`, `torch_threads=1`, `fast_letterbox=True`, `include_nms=True`, `decode_errors=0`, `timed_out_streams=0`):**
  - **Trước (`raw/CPU_BEFORE.json`):** slowest-stream FPS = `[4.356, 4.779, 4.831]` (trung bình `4.655 FPS/luồng`, tổng `17.426–19.322 FPS`).
  - **Sau (`raw/CPU_AFTER.json`):** slowest-stream FPS = `[4.917, 5.006, 5.255]` (trung bình **`5.059 FPS/luồng`**, tổng `19.668–21.022 FPS`, `p50 = 179.45–195.90 ms`, `p95 = 248.81–260.16 ms`).
- **Đánh giá trung thực:** Trung bình 3 lượt vượt `5.0 FPS/luồng` (`+8.7%`) và 2/3 lượt đạt ≥ `5.0 FPS/luồng`, riêng lượt 1 đạt `4.917 FPS/luồng` (`< 5.0`). Phạm vi vẫn là `LOCAL_AVI_FILE_PLAYBACK`, chưa thay thế nghiệm thu 4 camera RTSP vật lý.

## 4. Kiểm thử hồi quy & vệ sinh Repository

- **Browser Acceptance (`raw/BROWSER_SUITE.log`, `raw/BROWSER_GEOMETRY.log`):** `6 passed` (`exit 0`), bao gồm `test_browser_geometry_clipping_explicit_save_next_and_refresh`.
- **Targeted Regression (`raw/TAKEOVER_TARGETED.log`):** `140 passed, 6 skipped in 32.85s` (`exit 0`) trên `test_dfire_v9_2_review.py`, export parity/safety, fail-closed Gate, ablation guard, event eval và M0 catalog. (Lần chạy đầu `TAKEOVER_TARGETED_INITIAL.log` chạm timeout cold-start 3s của Streamlit `AppTest` và đã đạt 140/140 khi chạy lại).
- **Codex `raw/FULL.log` (`exit 1`):** Lỗi setup `WinError 3` do thư mục cha `D:\DACN_NCKH\.tools` chưa tồn tại khi truyền `--basetemp`; không phải lỗi logic code.
- **Vệ sinh staging:** Đã gỡ stage `DACN_NCKH.bundle` (`3.69 GB`), `branches.txt` và `commits.txt` (giữ nguyên file trên đĩa, không commit vào Git). Hai file receipt cục bộ ở root (`week6_v9_2_5_*_publication_receipt.json`) cũng được giữ nguyên untracked ngoài repository.
