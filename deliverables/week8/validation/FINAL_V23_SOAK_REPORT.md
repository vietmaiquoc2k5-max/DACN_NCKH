# FireWatch V2.3 — Nghiệm thu soak RTSP staging

**COMPLETED_MEMORY_REVIEW_REQUIRED** · Run `final-v23-soak-20261208T080346Z-6754d8` · Source `dacac7ae4e148476d5ceae740409e94430cb9521`

- Controller chạy từ 2026-12-08 15:03:46 +0700 tới 2026-12-08 17:04:36 +0700. Cửa sổ đo 7200.234 s. Bốn nguồn FFmpeg 30 FPS độc lập dùng H.264 qua TCP trên MediaMTX native loopback. Cấu hình CUDA FP16 640, batch 4, wait 2 ms.
- Base `5bebec60323445f3970b367fc8889eb4d314c1d0`. `origin/main` lúc fetch `6ced87ad7090d694f8e0bfc17aeface7581b1a2d`. Checkpoint `b91633799ceb052c814b4f8b77a37efc9a40f002d528df97d74463585fa4f28f`.
- Telemetry có 1440 mẫu. Khoảng cách giữa các mẫu median 4.937 s, p95 5.187 s, lớn nhất 5.234 s. Latency trong bảng là p50/p95 rolling ở cuối cửa sổ, lấy theo từng camera.

| Camera | Capture frames | Completed | FPS | Coverage | Frame age p95 ms | Detector median ms | E2E p50/p95 ms | Max inference gap s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| CAM-10 | 216006 | 167037 | 23.199 | 77.33% | 32.0 | 5.5 | 46.0/63.0 | 1.093 |
| CAM-11 | 216006 | 167237 | 23.227 | 77.42% | 32.0 | 5.5 | 46.0/63.0 | 1.093 |
| CAM-12 | 216006 | 167221 | 23.224 | 77.41% | 32.0 | 5.6 | 46.0/63.0 | 1.078 |
| CAM-13 | 216007 | 165761 | 23.022 | 76.74% | 32.0 | 5.7 | 46.0/63.0 | 1.109 |

Luồng chậm nhất **23.022 FPS**. Tổng **92.672 FPS**. Queue GPU cao nhất trong mẫu 4. Max E2E p50/p95 theo camera 46.0/63.0 ms.

## Độ ổn định và tài nguyên

- Số batch theo kích thước trong cửa sổ đo `{'1': 118659, '2': 103638, '3': 63075, '4': 38024}`. Trạng thái kết thúc request theo bộ đếm scheduler `{'COMPLETED': 667256}`.
- Scheduler stalled 0 mẫu, worker shortfall 0 mẫu. Log ghi 0 dòng lỗi scheduler, 0 dòng chẩn đoán H.264 và 0 dòng MediaMTX slow reader/write queue.
- GPU utilization median/p95 18.0/26.0%. So bộ nhớ theo median cửa sổ 10 phút. Bốn cửa sổ cuối cùng cùng tăng và chênh vượt nhiễu trong cửa sổ thì giữ kết luận memory để review.
- `rss_mib` nằm trong 664.32–1960.09 MiB. Chênh median cửa sổ cuối và đầu -1190.3 MiB. Cờ tăng cuối kỳ `True`.
- `torch_vram_allocated_mib` nằm trong 5.78515625–30.47265625 MiB. Chênh median cửa sổ cuối và đầu 3.92 MiB. Cờ tăng cuối kỳ `False`.
- `torch_vram_reserved_mib` nằm trong 54.0–54.0 MiB. Chênh median cửa sổ cuối và đầu 0.0 MiB. Cờ tăng cuối kỳ `False`.
- `device_vram_used_sample_mib` nằm trong 423.0–529.0 MiB. Chênh median cửa sổ cuối và đầu 40.0 MiB. Cờ tăng cuối kỳ `False`.
- Observer ngoài profiler lấy 57 mẫu private bytes trong phần cuối. RSS 702.34 → 737.95 MiB. Private memory đầu/cuối 2855.12/2912.1 MiB, khoảng 2855.12–2912.1 MiB. Loạt đo này chỉ bao phủ phần cuối cửa sổ.
- Đọc SQLite giữa cửa sổ tại khoảng 6325.187 s cho thấy {'alert_logs': 0, 'alert_deliveries': 0}. Các bộ đếm này giúp loại trừ số bản ghi cảnh báo tăng trước mốc kiểm tra. Bộ nhớ tracker và feature theo từng track chưa được đo trực tiếp.
- Sau khi RSS giảm giữa lượt đo, median các cửa sổ cuối tăng liên tục. Private bytes cũng tăng trong đoạn có quan sát riêng. Chưa có bằng chứng phân bổ để quy khoản tăng cho detector, capture, tracker, feature history hoặc profiler. Tiêu chí bộ nhớ vẫn mở. Để xác định nguồn tăng, một lượt chẩn đoán riêng cần đo private bytes và phân bổ bộ nhớ theo giai đoạn, kèm số track mới, số mục còn giữ trong ByteTrack và lịch sử đặc trưng. Sau khi giải thích hoặc sửa nguyên nhân, kiểm lại trên run ID mới.
- Reconnect thủ công sau cửa sổ đo `True` trong 1.734 s. Các camera khác hoàn tất thêm {'CAM-11': 41, 'CAM-12': 41, 'CAM-13': 42}. SQLite integrity `['ok']`. Cleanup `{'capture': 0, 'inference': 0, 'scheduler': 0}`.

## Phạm vi bàn giao

- Tiêu chí chưa đạt hoặc chưa xác minh `no_unresolved_sustained_memory_increase`.
- Kết quả áp dụng cho RTSP tổng hợp trên một máy. Fixture chưa kiểm chứng churn nhiều track xuyên suốt hoặc nguồn camera hiện trường. Scientific Gate `BLOCKED`, Accuracy `BLOCKED_PROVENANCE`, OP `PROVISIONAL`, MT5 `PARTIAL`, Telegram `DEFERRED_BY_USER`.
- Raw telemetry và log giữ cục bộ. Receipt công khai lưu byte và SHA-256 của từng tệp, kèm thống kê và trạng thái tiêu chí. [Receipt](FINAL_V23_SOAK_RECEIPT.json) · [Protocol huấn luyện](REPRODUCIBLE_TRAINING_PROTOCOL.md)
