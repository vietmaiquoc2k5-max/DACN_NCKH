# TASK 2 — V10.1 EVIDENCE CONSISTENCY CORRECTIONS (FORMAL ERRATA)

- **Audit Date (UTC):** 2026-12-19
- **Branch:** `week6/technical-closure-20261208`
- **Baseline HEAD:** `e4294343c78aeff228b326f3904e0c9fed189e47`
- **Preservation Policy:** Toàn bộ raw logs và báo cáo lịch sử V10.0 / V10.1 được **bảo toàn nguyên vẹn (immutable)**. Tài liệu này ghi nhận chính thức các điểm sai lệch phát hiện trong văn bản tổng hợp V10.1 và đính chính theo bằng chứng gốc.

---

## 1. Đính chính Danh sách Random Seeds Chính thức

| Nguồn bằng chứng | Giá trị ghi nhận | Trạng thái |
|---|---|---|
| `scripts/train_benchmarks.py` (line 45) | `DEFAULT_SEEDS = [42, 123, 456]` | **CANONICAL / OFFICIAL** |
| `deliverables/week6/mt2_standardized_eval_20261208.json` (`yolov8n.seeds_verified`) | `[42, 123, 456]` (`yolo11n`: `[123, 456]`) | **CANONICAL / MEASURED** |
| `reports/audits/week6/v10_1_final_independent_tasks_20261219/POST_GEOMETRY149_PIPELINE_CONFIG.json` | `"seeds": [42, 123, 456]` | **CONSISTENT** |
| `reports/audits/week6/v10_1_final_independent_tasks_20261219/WEEK6_V10_1_EXECUTION_REPORT.md` | `42, 123, 2026` | **ERRATUM (TYPO)** |

- **Kết luận đính chính:** Bộ 3 seed chính thức của dự án là **`[42, 123, 456]`** (đã cố định trong code và các run đã đo của YOLOv8n/YOLO11n). Giá trị `2026` trong văn bản tóm tắt `WEEK6_V10_1_EXECUTION_REPORT.md` là lỗi chính tả biên tập và bị thu hồi thay bằng **`[42, 123, 456]`**.

---

## 2. Đính chính Tên GPU Thực tế Trong Benchmark & Week 7 Handoff

| Nguồn bằng chứng | Giá trị ghi nhận | Trạng thái |
|---|---|---|
| `reports/audits/week6/v10_parallel_blocker_closure_20261219/raw/GPU_4STREAM_BENCHMARK.json` | `"gpu": "NVIDIA GeForce RTX 4050 Laptop GPU"`, `"torch": "2.5.1+cu121"`, `"tensorrt": "11.2.1.2"` | **CANONICAL / MEASURED** |
| `deliverables/week6/mt2_standardized_eval_20261208.json` | `"gpu_name": "NVIDIA GeForce RTX 4050 Laptop GPU"` | **CANONICAL / MEASURED** |
| `reports/audits/week6/v10_1_final_independent_tasks_20261219/WEEK7_INTEGRATION_HANDOFF.md` | `RTX 4060 Laptop GPU` | **ERRATUM (WRONG GPU MODEL)** |

- **Kết luận đính chính:** Toàn bộ benchmark GPU TensorRT 11 và đánh giá MT2 được thực thi trên **`NVIDIA GeForce RTX 4050 Laptop GPU`** (`CUDA 12.1`, `TensorRT 11.2.1.2`). Ghi chú `RTX 4060 Laptop GPU` trong `WEEK7_INTEGRATION_HANDOFF.md` là sai sót biên tập và được đính chính thành **`NVIDIA GeForce RTX 4050 Laptop GPU`**. Mọi TensorRT engine biên dịch trên máy này chỉ tương thích với đúng GPU kiến trúc Ada Lovelace / RTX 4050 + TensorRT 11.2.1.2 (không tái sử dụng chéo máy khác).

---

## 3. Đính chính Phạm vi Tuyên bố (Scope Boundaries)

| Tuyên bố cần hiệu đính | Phạm vi bằng chứng thực tế | Tuyên bố chính xác thay thế |
|---|---|---|
| **"Đạt MT5 CPU / GPU"** | Benchmark V10.0 chỉ đo **4-stream local AVI playback** (`decode + letterbox + B4 infer + NMS`): OpenVINO CPU `6.813 FPS/stream` (3/3 runs ≥ 5 FPS) và TensorRT GPU `42.95 FPS/stream` FP32 / `37.97 FPS/stream` FP16 (≥ 15 FPS). **KHÔNG** bao gồm RTSP network ingest, MediaMTX, Telegram alert ≤ 5s, SQLite, dashboard, Docker hay chạy thử soak ≥ 2 giờ. | **"Đạt ngưỡng tốc độ suy luận detector 4 luồng (local AVI benchmark) trên RTX 4050 Laptop GPU và OpenVINO CPU; nghiệm thu toàn bộ MT5 vẫn ở trạng thái `PARTIAL` (chờ RTSP 4 luồng + soak ≥ 2 giờ + Telegram ≤ 5s ở Tuần 7)."** |
| **"1,278 passed, 0 errors" (V10.1)** | Là phép gộp giữa V10.0 full run (`1,277 passed, 6 failed`) và V10.1 targeted run (`1 passed, 5 failed`). | **"Chưa có một lần chạy full suite duy nhất đạt `exit 0`. Full Regression ở trạng thái `BLOCKED_REQUIRES_LINUX_CI_OR_WINDOWS_DEV_MODE` do 5 test symlink `WinError 1314`."** |
| **`origin/main` vs `week6` chỉ khác 5 file ở `src/` (V10.1)** | Lệnh 3-chấm `origin/main...HEAD` chỉ hiện thay đổi của nhánh `week6`, che mất thay đổi riêng trên `origin/main` ở `web_app.py`, `src/temporal_verifier.py`, `src/week7_api.py`. | **Đính chính bằng diff 2 chiều (`origin/main..HEAD`) trong `WEEK7_INTEGRATION_PREPARATION.md`**: có 5 tệp giao nhau sửa trên cả 2 nhánh (`camera_manager.py`, `detector.py`, `config.py`, `ground_truth_studio/app.py`, `test_gt_studio_ui.py`), còn `web_app.py`, `src/temporal_verifier.py`, `src/week7_api.py` chỉ thay đổi trên `origin/main` (0 xung đột Git nếu giữ `origin/main` làm nền). |
| **`POST_GEOMETRY149_PIPELINE_CONFIG.json` liệt kê `"mobilenetv3_b2"` chung mảng `mt2_models`** | `MobileNetV3` (B2) là **frame-level classifier**, KHÔNG phải object detector. | **Tách rạch ròi** `mt2_detectors` (`yolov8n`, `yolov8s`, `yolo11n`, `yolo11s`, `rtdetr-l`) khỏi `mt2_baselines` (`B1` color+motion, `B2` MobileNetV3 classifier). Không bao giờ đếm B2 vào chỉ tiêu ≥ 4 detector. |
