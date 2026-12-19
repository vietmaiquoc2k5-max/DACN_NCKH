# WEEK 7 INTEGRATION HANDOFF (READ-ONLY AUDIT)

- **Audit Date (UTC):** 2026-12-19
- **Mode:** Strictly Read-Only (NO merge, NO rebase, NO cherry-pick, NO edit to `main`)
- **Research Branch:** `week6/technical-closure-20261208` (`HEAD = 81e79760f15972d6b1129121cfd2b03bdfcd523f`)
- **Remote Main:** `origin/main` (`cdb403f8a04036c33702c6ac0b8f73de0d707e0b`)
- **Local Main:** `main` (`2f768050edb8e5bbd062ff20747df1df2673de51`, stale — `0` ahead / `208` behind `week6`)
- **Merge Base (`origin/main` ↔ `week6`):** `3f9ee7d8858c18059e56915224c8f3715382bdb3`
- **Divergence:** `origin/main` has **21 commits** not in `week6`; `week6` has **119 commits** not in `origin/main`.
- **Raw Evidence:** `raw/MAIN_VS_WEEK6_DIFF_STAT.txt`

---

## 1. Phân tích Xung đột Git & Logic (File-Level Conflict Matrix)

Qua đối chiếu `git diff --name-only 3f9ee7d8..origin/main` và `git diff --name-only 3f9ee7d8..HEAD`, toàn bộ hai nhánh chỉ giao nhau ở đúng **5 tệp**:

| File | `origin/main` (`3f9ee7d8..origin/main`) | `week6` (`3f9ee7d8..HEAD`) | Mức độ xung đột | Chiến lược tích hợp khuyến nghị cho Tuần 7 |
|---|---|---|---:|---|
| `src/camera_manager.py` | +709 / -118 (V2.2/V2.3 CUDA micro-batch scheduler, FramePacket, RTSP 4-cam profiler, multi-client visibility) | +10 / -2 (lọc backend POSIX `CAP_ANY` + đóng `cap.release()` khi bỏ qua frame đen trong `open_opencv_capture`) | **LOW (Textual/Logic)** | **Giữ `origin/main` làm nền**, port chọn lọc 2 fix nhỏ của `week6` (lọc `CAP_DSHOW`/`CAP_MSMF` trên non-Windows và `cap.release()` chống rò rỉ handle). |
| `src/detector.py` | +553 / -... (V2.2/V2.3 GPU micro-batching, ONNX CPU thread tuning, explicit failure signaling) | +43 / -... (guard phòng thủ `getattr(self, "_inference_condition", None)` trong `acquire_inference_slot` / `release_inference_slot`) | **LOW–MEDIUM** | **Giữ `origin/main` làm nền**, kiểm tra xem `origin/main` còn dùng `_inference_condition` hay đã chuyển hoàn toàn sang micro-batch scheduler; chỉ port guard nếu hàm FIFO slot vẫn tồn tại. |
| `src/config.py` | +128 / -0 (cấu hình V2.2/V2.3 micro-batch, custom FPS persistence) | +6 / -1 (`try/except ImportError` fallback cho `python-dotenv`) | **TRIVIAL** | **Giữ `origin/main` làm nền**, port fallback `try/except ImportError` cho `load_dotenv`. |
| `ground_truth_studio/app.py` | +13 / -... (refactor nhỏ từ `cdb403f8`) | +440 / -... (toàn bộ UI duyệt D-Fire V9.2, Geometry149, Rounding95, BBox QA, single/dual reviewer) | **MEDIUM (Semantic)** | **Giữ bản `week6` làm nền** cho Studio (đã có đầy đủ tính năng duyệt GT/Geometry149), sau đó đối chiếu 13 dòng thay đổi của `origin/main` để tránh mất tương thích. |
| `tests/test_gt_studio_ui.py` | +5 / -... | +224 / -... | **LOW** | **Giữ bản `week6`**, gộp 5 dòng điều chỉnh của `origin/main` nếu vẫn áp dụng. |

### Tệp lõi hệ thống KHÔNG có xung đột (Zero Overlap)
- `web_app.py`: **0 thay đổi** trên `week6` kể từ `origin/main` → an toàn 100%, giữ nguyên bản `origin/main`.
- `Dockerfile` & `docker-compose.yml`: **0 thay đổi** trên `week6` → an toàn 100%, giữ nguyên bản `origin/main`.
- Các module mới/nâng cấp chỉ tồn tại trên `week6` (0 xung đột với `origin/main`):
  - `src/training_guard.py` (chốt chặn `require_training_permit` bảo vệ Scientific Gate)
  - `src/week6_ablation_io.py`, `src/week6_event_metrics.py`
  - `src/video_audit_v2.py`, `src/negative_video_ingestion.py`
  - `src/domain_adaptation/train_da.py` (tích hợp permit guard)
  - `scripts/audit_negative_video_technical_integrity.py` (EOF Auditor V6)

---

## 2. Module TensorRT & OpenVINO Có Thể Tái Sử Dụng Cho Tuần 7 (MT5)

Các thành phần đã được kiểm chứng ở V10.0 (`week6/technical-closure-20261208`) có thể đưa thẳng vào pipeline đa luồng Tuần 7 mà không cần viết lại từ đầu:

1. **OpenVINO CPU 4-Stream Shared Batch Tensors (`6.813 FPS/stream` ≥ 5 FPS MT5):**
   - **Nguồn:** `scripts/week6/benchmark_exported_runtime.py` (`--ov-share-batch-tensors`, `LATENCY` / `THROUGHPUT` hint, `INFERENCE_NUM_THREADS`, `NUM_STREAMS`, reuse `InferRequest` + preallocated input/output tensor).
   - **Tích hợp Tuần 7:** Áp dụng pattern `shared batch tensor` + `batch=4` vào `src/detector.py` (nhánh OpenVINO CPU backend) để thay thế vòng lặp suy luận tuần tự từng frame khi chạy 4 luồng RTSP trên CPU.
   - **Bằng chứng:** `reports/audits/week6/v10_parallel_closure_20261219/CPU_STABILITY_3RUNS_REPORT.md` (`[6.857, 6.800, 6.782] FPS/stream`, 3/3 PASS).

2. **TensorRT 11 Native Engine (`42.95 FPS/stream` FP32, `37.97 FPS/stream` FP16 ≥ 15 FPS MT5):**
   - **Nguồn:** `scripts/week6/run_v10_benchmarks.py` (`TrtB4Runner`, TensorRT 11 `STRONGLY_TYPED` flag cho FP16, `execute_async_v3` trên CUDA stream, zero-copy `torch.Tensor` device pointers).
   - **Tích hợp Tuần 7:** Bọc `TrtB4Runner` thành một inference backend trong `src/detector.py` (tương thích với CUDA micro-batch scheduler của `origin/main` ở commit `7b05c84e`).
   - **Lưu ý tương thích:** Khi chạy trên RTX 4060 Laptop GPU với TensorRT 11.x, ưu tiên FP32 engine (`42.95 FPS/stream`) hoặc FP16 `STRONGLY_TYPED` (`37.97 FPS/stream`) đã đạt parity `max_abs_diff <= 1e-3` ở V9/V10.

3. **Export & Parity Harness:**
   - **Nguồn:** `scripts/week6/run_export_parity_and_bench.py` và `tests/test_week6_export_parity_unit.py`.
   - **Tích hợp Tuần 7:** Dùng làm bước kiểm tra bắt buộc trong CI trước khi đóng gói Docker image triển khai.

---

## 3. Kế Hoạch Tích Hợp & Regression Test Cho Tuần 7 (Đề xuất — Chưa Thực Thi)

> **Quy tắc an toàn:** KHÔNG merge trực tiếp `week6` vào `main`. Tạo một nhánh tích hợp mới từ `origin/main` (ví dụ `integration/week7-from-week6`) khi chủ dự án cho phép.

### Bước tích hợp từng pha
1. **Pha 1 — Đồng bộ nền `origin/main`:** Tạo nhánh mới từ `origin/main` (`cdb403f8`), giữ nguyên toàn bộ runtime V2.2/V2.3 (`web_app.py`, `Dockerfile`, `docker-compose.yml`, `src/camera_manager.py`, `src/detector.py`).
2. **Pha 2 — Port 3 patch nhỏ từ `week6`:** Áp dụng chọn lọc các fix nhỏ ở `src/camera_manager.py` (POSIX backend + `cap.release()`), `src/config.py` (`dotenv` fallback), và `src/detector.py` (nếu còn dùng FIFO lock).
3. **Pha 3 — Đưa module khoa học & tối ưu độc lập:** Thêm `src/training_guard.py`, `src/video_audit_v2.py`, `src/week6_event_metrics.py`, `src/week6_ablation_io.py`, `scripts/audit_negative_video_technical_integrity.py`, và `ground_truth_studio/` từ `week6`.
4. **Pha 4 — Gắn OpenVINO Shared-Batch & TensorRT 11 Backend:** Tích hợp vào `src/detector.py` dưới cờ cấu hình rõ ràng (`backend=openvino|tensorrt|onnx|pytorch`), cấm silent fallback từ CUDA/TensorRT xuống CPU.

### Bộ Regression Test Bắt Buộc Sau Tích Hợp
1. **Unit & Contract:** `pytest tests/test_webcam_capture.py tests/test_webcam_capture_regression.py tests/test_week6_export_parity_unit.py tests/test_week6_export_safety.py tests/test_negative_video_audit.py`
2. **Scientific Gate & Guard:** `pytest tests/test_validation_gate.py tests/test_dfire_v9_2_review.py tests/test_domain_adaptation.py` (chạy trên Linux CI để xác minh 5 test symlink `WinError 1314`).
3. **Multi-stream Runtime & RTSP Soak (Tuần 7):** Chạy MediaMTX ≥ 4 luồng RTSP trong ≥ 2 giờ với `web_app.py` + Telegram Alert Dispatcher, xác minh FPS ≥ 15/luồng (GPU) hoặc ≥ 5/luồng (CPU OpenVINO) và độ trễ gửi ảnh cảnh báo ≤ 5 s.
