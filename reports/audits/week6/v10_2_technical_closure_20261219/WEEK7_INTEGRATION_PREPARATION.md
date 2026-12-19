# TASK 4 — WEEK 7 INTEGRATION PREPARATION (READ-ONLY PROPOSAL)

- **Audit Date (UTC):** 2026-12-19
- **Mode:** Proposal Only — **KHÔNG merge, KHÔNG cherry-pick, KHÔNG sửa `main`**.
- **Branches Audited:**
  - `origin/main`: `cdb403f8a04036c33702c6ac0b8f73de0d707e0b`
  - `week6/technical-closure-20261208`: `e4294343c78aeff228b326f3904e0c9fed189e47`
  - `merge-base`: `3f9ee7d8858c18059e56915224c8f3715382bdb3`
  - **Divergence:** `origin/main` ahead **21 commits**, `week6` ahead **120 commits** (tính cả V10.1 `e4294343`).
- **Selective Patch Proposal:** `patches/week7_selective_openvino_trt_integration.patch`

---

## 1. Ma trận Kiểm tra Xung đột 2 Chiều (Logic & Git)

Đối chiếu đầy đủ 2 chiều (`origin/main..HEAD` và giao tập file từ `merge-base = 3f9ee7d8`):

| Thành phần | Tệp | Thay đổi trên `origin/main` | Thay đổi trên `week6` | Xung đột Git / Logic | Chiến lược Tích hợp |
|---|---|---|---|---|---|
| **Camera Manager** | `src/camera_manager.py` | +709 / -118 (V2.2/V2.3 FramePacket, RTSP profiler, micro-batch submit, multi-client visibility) | +10 / -2 (POSIX `CAP_ANY` filter + `cap.release()` leak fix) | **OVERLAP (LOW)** | Giữ `origin/main`, port chọn lọc 2 fix nhỏ của `week6`. |
| **Detector & Scheduler** | `src/detector.py` | +553 (thêm `InferenceStatus`, `DetectionResult`, `_BatchPacket`, `GpuMicroBatchScheduler`, ONNX CPU thread tuning, explicit error status) | +43 (`getattr` guard cho `_inference_condition`) | **OVERLAP (LOW-MED)** | Giữ `origin/main` làm nền (`GpuMicroBatchScheduler`), gắn thêm `OpenVINOSharedBatchBackend` & `TensorRTNativeBatchBackend` qua patch đề xuất. |
| **Config** | `src/config.py` | +128 (cấu hình V2.2/V2.3 micro-batch, FPS persistence) | +6 (`dotenv` ImportError fallback) | **OVERLAP (TRIVIAL)** | Giữ `origin/main`, port fallback `dotenv`. |
| **Tracker** | `src/bytetrack_adapter.py`, `src/temporal_features.py` | 0 | 0 | **ZERO CONFLICT** | Giữ nguyên; bảo đảm `tracker_state` & `feature_extractor` vẫn cô lập 100% per-camera. |
| **Temporal Verifier** | `src/temporal_verifier.py` | +45 / -... | 0 | **ZERO GIT CONFLICT** | Giữ nguyên bản `origin/main` (chỉ sửa trên `origin/main`). |
| **SQLite & Alert** | `src/database.py`, `src/alert_manager.py` | 0 | 0 | **ZERO CONFLICT** | Giữ nguyên. |
| **Telegram** | `src/telegram_alerts.py` | 0 | 0 | **ZERO CONFLICT** | Giữ nguyên; đo độ trễ end-to-end ≤ 5 s trong soak test Tuần 7. |
| **API & Dashboard** | `src/week7_api.py`, `web_app.py` | +9 (`week7_api.py`), +243 (`web_app.py`) | 0 | **ZERO GIT CONFLICT** | Giữ nguyên bản `origin/main`. |
| **GT Studio & Tests** | `ground_truth_studio/app.py`, `tests/test_gt_studio_ui.py` | +13 / +5 | +440 / +224 | **OVERLAP (MEDIUM)** | Giữ bản `week6` cho GT Studio (có Geometry149/D-Fire V9.2), đối chiếu 13 dòng của `origin/main`. |

---

## 2. Thiết kế Tích hợp Chọn lọc: OpenVINO Shared Batch & TensorRT Native

Chi tiết code mẫu nằm trong `patches/week7_selective_openvino_trt_integration.patch`, tuân thủ chặt 6 yêu cầu kiến trúc:

1. **Backend Interface thống nhất (`BatchInferenceBackend`):**
   - `backend_name: str`, `device_target: str`, `max_batch: int`, `fixed_imgsz: int`
   - `infer_batch(packets: List[_BatchPacket]) -> List[DetectionResult]`
   - `close() -> None`
   - Cắm trực tiếp vào `GpuMicroBatchScheduler._detect_scheduled_batch()` của `origin/main` (mở rộng hỗ trợ cả GPU TensorRT và CPU OpenVINO micro-batching).

2. **Batch Mapping & Camera Isolation:**
   - `_BatchPacket` đã gắn chặt `(camera_id, frame_seq, imgsz, conf_thresh, letterbox_meta)`.
   - Khi đóng gói batch kích thước `B <= max_batch` (ví dụ `B=4`), backend giữ nguyên thứ tự chỉ mục `0..B-1`, giải mã hộp bao theo `letterbox_meta[i]` riêng của từng camera và trả `List[DetectionResult]` đúng độ dài `B`, mapping 1-1 về `packet[i].future`.
   - Không chia sẻ bất kỳ trạng thái tracker, ROI, hay buffer output giữa các camera.

3. **Tensor Lifetime Safety:**
   - **OpenVINO Shared Batch:** Preallocated input tensor (`share_batch_tensors=True`) và `InferRequest` duy nhất chỉ được ghi/đọc bên trong `self._infer_lock`. Mọi mảng numpy detection được copy thành `DetectionResult` bất biến trên CPU **trước khi nhả lock**, loại trừ hoàn toàn race condition ghi đè tensor giữa các batch.
   - **TensorRT Native (`execute_async_v3`):** Preallocated device input/output `torch.Tensor` trên `torch.cuda.Stream` riêng; đồng bộ `stream.synchronize()` và chuyển hậu xử lý về CPU `DetectionResult` trước khi nhả lock cho batch kế tiếp.

4. **Worker Lifecycle:**
   - Khi `camera_manager.stop_monitoring()` hoặc dừng 1 camera: gọi `scheduler.cancel_camera(camera_id)` để hủy các `_BatchPacket` đang chờ, không chặn các camera còn lại.
   - Khi `detector.close()`: gọi `scheduler.stop(timeout=2.0)` → chờ worker thread thoát hẳn → giải phóng `InferRequest` / TensorRT `IExecutionContext` / CUDA stream (`backend.close()`).

5. **No Silent Fallback (Fail-Closed):**
   - Nếu cấu hình yêu cầu `backend="tensorrt"` nhưng thiếu `tensorrt`, thiếu CUDA, engine lỗi, hoặc sai GPU/runtime → **trả lỗi tường minh (`RuntimeError` lúc load, `InferenceStatus.ERROR` lúc chạy)**, TUYỆT ĐỐI KHÔNG tự hạ xuống PyTorch hay CPU.
   - Tương tự, nếu cấu hình yêu cầu `backend="openvino"` nhưng thiếu `openvino` hoặc lỗi biên dịch IR → fail tường minh, không tự quay về ONNX/PyTorch.

6. **TensorRT Engine GPU & Runtime Compatibility Binding:**
   - Mỗi file `.engine` bắt buộc đi kèm metadata sidecar `.engine.meta.json` lưu:
     - `gpu_name` (ví dụ `NVIDIA GeForce RTX 4050 Laptop GPU`)
     - `cuda_compute_capability` (ví dụ `8.9`)
     - `tensorrt_version` (ví dụ `11.2.1.2`)
     - `checkpoint_sha256`, `engine_sha256`, `precision` (`fp32` / `fp16_strongly_typed`), `max_batch`, `imgsz`.
   - Lúc nạp engine, `TensorRTNativeBatchBackend.verify_engine_compatibility()` kiểm tra khớp **GPU name + compute capability + TensorRT major.minor + engine SHA-256**. Nếu khác môi trường đích → **từ chối nạp engine và yêu cầu rebuild tại máy đích**.

---

## 3. Kế hoạch Kiểm thử Tích hợp, Parity & RTSP Soak 2 Giờ (Tuần 7)

### A. Targeted Regression & Parity Tests (Bắt buộc trước khi bật Soak)
1. **Contract & No-Silent-Fallback:** Unit test xác minh TensorRT từ chối engine sai `gpu_name`/`tensorrt_version`/`engine_sha256` và không fallback CPU; OpenVINO copy xong `DetectionResult` trước khi nhả shared tensor lock.
2. **Numerical Parity:** Chạy `scripts/week6/run_export_parity_and_bench.py` trên cùng ảnh mẫu xác minh PyTorch vs ONNX vs OpenVINO vs TensorRT (`max_abs_diff <= 1e-3` FP32 / `<= 5e-3` FP16, IoU box match ≥ 0.99).
3. **Core Runtime Regression:**
   ```powershell
   pytest tests/test_webcam_capture.py tests/test_webcam_capture_regression.py tests/test_week6_export_parity_unit.py tests/test_week6_export_safety.py tests/test_negative_video_audit.py tests/test_week6_training_matrix_and_freeze.py
   ```
4. **Linux CI Symlink Gate:** Chạy `pytest tests/test_validation_gate.py` + full suite trên `ubuntu-latest` (`exit 0` trong 1 lần chạy duy nhất).

### B. Kế hoạch Chạy Thử RTSP Soak ≥ 2 Giờ (Nghiệm thu Đầy đủ MT5)
- **Nguồn giả lập:** MediaMTX phát ≥ 4 luồng RTSP đồng thời (`scripts/simulate_multicam_rtsp.py`) dùng các video kiểm định đã khóa SHA-256.
- **Thời lượng:** ≥ 120 phút liên tục, ghi telemetry mỗi 60 giây (FPS từng luồng, slowest stream FPS, VRAM/RAM RSS, queue depth, dropped frames, reconnect count, SQLite row count).
- **Tiêu chí Đạt MT5 Đầy đủ:**
  - GPU backend (TensorRT/PyTorch trên RTX 4050): **slowest stream ≥ 15 FPS/luồng**, 0 memory leak (RSS/VRAM tăng < 5% sau 2 giờ), 0 worker crash.
  - CPU backend (OpenVINO Shared Batch): **slowest stream ≥ 5 FPS/luồng** liên tục ≥ 2 giờ.
  - Cảnh báo Telegram/email kèm ảnh bounding box sau xác nhận Temporal Verifier: **p95 latency ≤ 5.0 s** (đo bằng timestamp xác nhận vs Telegram API `ok: true` response).
  - Dashboard (`web_app.py`) + SQLite hoạt động ổn định, nút xác nhận/bỏ qua tắt còi và ghi audit log chính xác.
