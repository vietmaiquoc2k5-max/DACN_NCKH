# BÁO CÁO THỰC THI FIREWATCH — V10.3 IMPLEMENTATION & REGRESSION CLOSURE

- **Ngày thực thi (UTC):** 2026-12-19
- **Nhánh làm việc:** `week6/technical-closure-20261208` (độc lập, chưa tạo nhánh integration candidate / chưa chạm `main`)
- **Baseline HEAD:** `4d3687fab8de6fe2ca73b7f3b6cc816b4a826b9a`
- **Scientific Gate:** `BLOCKED` (`phase_3_eligible=false`) — bảo toàn nguyên vẹn.
- **Thư mục bằng chứng:** `reports/audits/week6/v10_3_implementation_closure_20261219/`

---

## 1. Kết quả 5 Nhiệm vụ V10.3

| Nhiệm vụ | Trạng thái | Mã nguồn & Bằng chứng thực thi |
|---|---|---|
| **TASK 1 — Full Regression (WinError 1314)** | **`BLOCKED_SYMLINK_PRIVILEGE`** | Kiểm tra thực tế `os.symlink` trên host Windows (`raw/TASK1_SYMLINK_CHECK.log`): `SYMLINK_CAPABLE=FALSE (OSError 22: A required privilege is not held by the client)`. Windows Developer Mode vẫn chưa được bật trên máy này; không tự nâng quyền, không sửa/skip test, không cộng dồn kết quả để tuyên bố Full PASS. |
| **TASK 2 — Fix Dynamic Backbone Freeze** | **`PASS (IMPLEMENTED & TESTED)`** | Cập nhật `src/domain_adaptation/train_da.py`: thêm `resolve_backbone_freeze_count()` (đọc động `model.yaml['backbone']`: `YOLOv8n/s=10`, `YOLO11n/s=11`, `RT-DETR-L=10`, từ chối fallback cứng `freeze=10`), `apply_backbone_freeze()` (đặt `requires_grad=False` + đóng băng BatchNorm `.eval()`), `build_trainable_optimizer()`, đổi `STRATEGIES_CONFIG['freeze'/'replay']['freeze'] = 'auto_backbone'`. Cập nhật `tests/test_domain_adaptation.py` & `tests/test_week6_training_matrix_and_freeze.py` xác minh `requires_grad` và **bất biến bit-for-bit trọng số backbone sau `optimizer.step()`** cho cả `YOLOv8n` (`10`) và `YOLO11n` (`11`). Không huấn luyện dataset chính thức. |
| **TASK 3 — Implement Real Backends** | **`PASS (EXECUTABLE CODE)`** | Triển khai `src/detector_backends.py` (0 `NotImplementedError`): `BatchInferenceBackend` với reference-counted safe `close()` (chờ in-flight inference kết thúc trước khi giải phóng), `letterbox_bgr()`, `decode_and_nms_single()`, `OpenVINOSharedBatchBackend` (`openvino.Core`, `ov.Tensor(..., shared_memory=True)`, batch `1..4` & partial batch, copy ra dict độc lập trước khi nhả lock), `TensorRTNativeBatchBackend` (`TensorRT 11 execute_async_v3`, CUDA stream, `verify_tensorrt_engine_binding()` khóa GPU + compute capability + TRT major.minor + engine SHA-256 + checkpoint SHA-256), `MicroBatchBackendScheduler` (mapping 1-1 `camera_id/frame_seq`, `cancel_camera`, `reconnect_camera`, timeout, cô lập lỗi giữa batch), **cấm silent fallback**. |
| **TASK 4 — Backend Regression & Numerical Parity** | **`PASS (52/52 PASSED, EXIT 0)`** | Chạy `pytest -v tests/test_week6_training_matrix_and_freeze.py tests/test_domain_adaptation.py tests/test_week6_detector_backends.py` (`raw/TASK2_AND_TASK4_ALL_TESTS.log`): **`52 passed, 40 subtests passed in 21.29s, exit 0`**. Bao gồm test parity thật giữa `OpenVINOSharedBatchBackend` và checkpoint khóa `yolov8n_seed42/weights/best.pt` (`f3631798...`) trên video thật (`posVideo1.868.avi`): phát hiện & sửa lỗi thật `shared_memory=True`, đạt sai số box `0.00143 px <= 5e-3 px`, sai số class `<= 1e-3`, nhất quán 100% giữa partial batch `B=1,2,3` và full batch `B=4`. *(Không dùng số liệu FPS V10.0 làm bằng chứng hiệu năng cho `src/detector_backends.py` khi chưa benchmark trực tiếp implementation mới).* |
| **TASK 5 — Corrected Integration Acceptance** | **`DONE`** | Xuất `INTEGRATION_ACCEPTANCE_CRITERIA_V10_3.md`: tách rạch ròi detector benchmark vs MT5 hệ thống, Telegram API `ok=true` vs mobile device receipt, và thay ngưỡng RSS < 5% bằng bộ đo slope RAM/VRAM + handles/threads + GC/tracemalloc. |

---

## 2. Danh sách Blocker Thực sự Còn lại (Cần Chủ Dự Án)

1. **Mở khóa Full Regression (`exit 0` trong 1 lần chạy):** Bật **Windows Developer Mode** trên máy này hoặc cho phép push nhánh `week6/technical-closure-20261208` để Linux CI chạy 5 test `tests/test_validation_gate.py`.
2. **Mở khóa Training Permit (MT2/MT4):** Ký duyệt `TEST27_PA1_APPROVAL_SHEET.md` + hoàn tất duyệt `Geometry149` (149 ảnh) trong Annotation Studio.
3. **Mở khóa Scientific Gate (Phase 3 / MT3):** Ký `AVI_CANONICAL_APPROVAL_PACKAGE.md`, quyết định `POS_08_AMENDMENT_BRIEF.md`, hoàn tất exposure âm tính còn thiếu (≥ 5 giờ hợp lệ), duyệt `M0_PTS_LEDGER_V1_PROPOSAL.json` và kiểm định ≥ 50/60 lỗi M0.
4. **Mở khóa Integration Candidate (Tuần 7):** Cho phép tạo nhánh tích hợp riêng từ `origin/main` để nối `src/detector_backends.py` vào `SharedFireSmokeDetector`, chạy benchmark mới trên implementation mới và chạy RTSP soak ≥ 2 giờ + đo mobile device receipt ≤ 5 s.
