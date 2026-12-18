# Bốn luồng RTSP trên máy staging

Mã runtime c3bc813cb7979af326df898c1e525b0bcf0c00af. Thay đổi sau đó thuộc runner đánh giá offline, test và báo cáo. Không có diff trong src hay scripts/profile_firewatch_v2.py. Hai biên nhận CPU.json và SOAK.json chứa model, SHA, phiên bản, lệnh, cấu hình, trạng thái ban đầu và cuối, số liệu từng camera. Tệp JSONL là telemetry thực. Hai phép đo không dùng camera hiện trường, browser hay dịch vụ nhắn tin. Các test bổ sung, Docker và client phụ dùng chung máy trong giai đoạn đầu, nên đây là số đo dưới tải hỗn hợp.

| Phép đo | Cửa sổ | Tổng FPS | Thấp nhất | Coverage trung bình | Mức yêu cầu |
|---|---:|---:|---:|---:|---:|
| ONNX CPU 416 | 60,219 s | 48,556 | 12,139 | 40,46% | 5 |
| PyTorch CUDA FP16 640 | 7.200,172 s | 94,257 | 23,516 | 78,55% | 15 |

Nguồn testsrc2 30 FPS 640×360 H.264/TCP. Thông lượng suy luận đạt mức yêu cầu trong hai cấu hình này. Không so trực tiếp hiệu suất hai backend vì khác kích thước đầu vào và cửa sổ đo. Queue ưu tiên frame mới. Bộ đếm bỏ frame có thể chồng lấn, dùng tỷ số processed/captured cho coverage. Tỷ lệ trên chưa đo ảnh hưởng tới phát hiện sự kiện.

| Camera CUDA | FPS | p50 ms | p95 ms | Coverage | Ghi đè queue |
|---|---:|---:|---:|---:|---:|
| CAM-10 | 23,577 | 47 | 63 | 78,59% | 46.230 |
| CAM-11 | 23,516 | 46,5 | 63 | 78,39% | 46.665 |
| CAM-12 | 23,550 | 32 | 63 | 78,50% | 46.422 |
| CAM-13 | 23,614 | 46 | 63 | 78,71% | 45.967 |

Latency là thống kê trượt 120 inference hoàn tất cuối kỳ. Đây không phải độ trễ phát hiện cháy. Không thấy lỗi giải mã trong bộ đếm luồng và bộ lọc runtime. Profiler ghi 317.735 dòng cảnh báo Ultralytics về tham số half đã deprecated, cần kiểm tra tương thích quantize trước khi chuyển API. Không tự thay precision trong lần đo.

## Soak CUDA

Kết quả PASS_STAGING_2H, controller và profiler exit 0, nguồn sạch đầu và cuối. 1.440 mẫu telemetry. Không có timeout, lỗi inference hay restart scheduler. Queue GPU lấy mẫu tối đa 4. CAM-10 dừng và mở lại trong 1,75 giây, publisher tiếp tục hoạt động. Ba camera khác xử lý thêm 43, 43 và 44 frame. SQLite integrity_check trả ok. Sau đóng còn 0 worker capture, inference và scheduler.

Bản sửa V2.3 giới hạn bộ nhớ giữ tham chiếu khi profiler lấy mẫu và dọn lịch sử track đã hết hạn. So sánh trung vị theo cửa sổ 900 giây trong SOAK.json. Private memory tăng từ 2.690,38 lên 2.692,51 MiB giữa cửa sổ đầu và cuối. Trong hai cửa sổ cuối, private memory tăng 0,01 MiB và RSS từ 404,45 xuống 404,07 MiB. Chưa thấy xu hướng tăng nhanh kéo dài ở cuối phép đo. Không đặt ngưỡng nghiệm thu bộ nhớ mới. Chưa cô lập riêng decoder, snapshot sự kiện, thông báo, browser hoặc xác nhận hoạt động nhiều ngày.

CPU_SAMPLES.csv bắt đầu sau khi profiler chạy, lấy mẫu khoảng 10 giây, 716 mẫu. CPU tiến trình chia theo số CPU logic, trung vị 7,18%, toàn máy 21,9%. Trung vị 128 luồng. VRAM toàn thiết bị lấy mẫu tối đa 1.227 MiB, tách khỏi VRAM tensor trong JSONL. Không có phép đo CPU utilization riêng cho bài ONNX ngắn. Nhật ký gốc và cấu hình controller giữ trên máy, hash trong biên nhận. Dùng run_id làm khóa tra cứu.
