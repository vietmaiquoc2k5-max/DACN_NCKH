# TASK 5 — CORRECTED INTEGRATION ACCEPTANCE CRITERIA (V10.3)

- **Audit Date (UTC):** 2026-12-19
- **Branch:** `week6/technical-closure-20261208`
- **Scientific Gate Status:** `BLOCKED` (`phase_3_eligible=false`) — không hạ tiêu chí MT1–MT5.

---

## 1. Phân biệt Rạch ròi Detector Benchmark vs Nghiệm thu Toàn bộ Hệ thống (MT5)

| Phạm vi | Những gì đã đo thực tế | Những gì CHƯA được chứng minh (bắt buộc ở Tuần 7) |
|---|---|---|
| **Detector 4-Stream Benchmark (V10.0 local AVI)** | Decode AVI cục bộ + LetterBox 640 + B4 inference + NMS trên RTX 4050 (`42.95 FPS/luồng` TRT FP32, `37.97 FPS/luồng` TRT FP16) và OpenVINO CPU (`6.813 FPS/luồng`). | Không phải RTSP thực tế; không chạy kèm ByteTrack + Temporal Verifier + SQLite + Dashboard + Telegram + Docker; thời lượng ngắn (không phải soak ≥ 2 giờ). |
| **New Backend Implementation (`src/detector_backends.py`)** | Đã kiểm thử unit/concurrency/lifecycle/fail-closed + **numerical parity thật** (`max_abs_diff <= 1e-3`) với `yolov8n_seed42/weights/best.pt` và OpenVINO B4 IR. | **KHÔNG tái sử dụng số liệu FPS của V10.0 làm bằng chứng hiệu năng cho `src/detector_backends.py`** cho đến khi chạy benchmark trực tiếp trên implementation mới này khi tích hợp vào Tuần 7. |
| **Nghiệm thu Đầy đủ MT5 (Tuần 7)** | Chưa hoàn tất (`PARTIAL`). | ≥ 4 luồng RTSP (MediaMTX), ≥ 15 FPS/luồng GPU hoặc ≥ 5 FPS/luồng CPU, chạy thử liên tục ≥ 2 giờ, Dashboard + SQLite + Docker + cảnh báo ảnh tới điện thoại ≤ 5 s. |

---

## 2. Phân biệt Telegram API Acknowledgment vs Mobile Device Receipt

- **Sai lầm cần loại bỏ:** Không được coi phản hồi HTTP `200 OK` với JSON `{"ok": true}` từ Telegram Bot API (`sendPhoto`) là bằng chứng thiết bị di động của người dùng đã nhận được ảnh cảnh báo trong ≤ 5 s.
- **Hai mốc độ trễ bắt buộc tách biệt trong báo cáo MT5:**
  1. **`T_api_ack` (Server-side dispatch latency):** Khoảng thời gian từ thời điểm `TemporalVerifier` phát sự kiện `FIRE` đến khi Telegram Bot API trả `ok: true` (kèm `message_id` và `date`). Đây là độ trễ gửi phía hệ thống FireWatch.
  2. **`T_device_receipt` (End-to-end phone receipt latency):** Khoảng thời gian từ thời điểm phát sự kiện `FIRE` đến khi **điện thoại thực tế hiển thị thông báo kèm ảnh** (đo bằng đồng hồ đồng bộ NTP + ảnh chụp màn hình/log thiết bị trên mẫu thử nghiệm). Chỉ mốc này (cộng với `T_api_ack`) mới cấu thành bằng chứng đầy đủ cho chỉ tiêu *"cảnh báo kèm ảnh tới điện thoại ≤ 5 s"*.

---

## 3. Tiêu chí Kiểm chứng Memory Leak Trong Soak Test ≥ 2 Giờ

- **Sai lầm cần loại bỏ:** Không được coi việc *RSS tăng < 5% sau 2 giờ* là bằng chứng tuyệt đối không có memory leak (vì tiến trình có RSS nền lớn vẫn có thể rò rỉ tuyến tính hàng chục MB/giờ dưới ngưỡng 5%, hoặc rò rỉ GPU VRAM / file descriptor / OpenCV handle mà RSS không phản ánh ngay).
- **Bộ chỉ số bắt buộc thu thập theo chuỗi thời gian (mỗi 60 giây trong ≥ 120 phút):**
  1. **Slope xu hướng tuyến tính (Linear Regression Slope)** của `RAM RSS (MiB/giờ)` và `GPU VRAM allocated/reserved (MiB/giờ)` sau giai đoạn warm-up 15 phút đầu (yêu cầu không tăng đơn điệu liên tục sau warm-up).
  2. **Số lượng File Descriptor / Windows Handle & Thread Count** theo thời gian (`psutil.Process.num_handles()`, `num_threads()` — phải ổn định, không tăng dần sau reconnect).
  3. **Python GC & Object Growth (`tracemalloc` / `gc.get_count()`):** Chụp snapshot đầu/giữa/cuối để xác nhận không có hàng đợi frame hoặc `DetectionResult` tích tụ.
  4. **Queue Depth & Dropped Frames:** Ghi nhận đầy đủ không che giấu.
