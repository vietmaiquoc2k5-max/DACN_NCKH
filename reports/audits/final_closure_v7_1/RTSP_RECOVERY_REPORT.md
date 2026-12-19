# Khôi phục RTSP tự động

[Biên nhận](RTSP_RECOVERY.json) ghi run v71rt1, SHA 231d26a8, SHA của ONNX 416, FFmpeg và MediaMTX. Lệnh và biến môi trường trong COMMANDS_AND_EXIT_CODES.md. Bốn luồng testsrc2 320×240, 12 FPS qua TCP trên loopback. CAM đầu dùng broker riêng, ba CAM khác chung broker thứ hai. Giữ nguyên yêu cầu 6 inference/s. Không gọi reconnect từ ứng dụng trong lúc thử.

| Lỗi chủ động | Đến RECONNECTING (s) | Từ khởi động publisher đến thêm 6 frame xử lý (s) | Frame xử lý thêm của ba luồng còn lại trong 2 giây |
|---|---:|---:|---|
| Dừng publisher | 0,172 | 5,219 | 8 / 8 / 9 |
| Treo publisher | 10,047 | 6,734 | 3 / 4 / 4 |
| Dừng broker đầu | 0,172 | 5,875 | 8 / 8 / 8 |

OpenCV ghi timeout đọc 5.094,778 ms. Thời gian từ khi treo publisher còn gồm bộ đệm và thời gian chờ tới lần đọc bị ngắt. Khi broker chết, phục hồi broker trước khi khởi động lại publisher. Đơn vị đo kết thúc sau sáu frame mới. Các kết nối lại trả 404 trong khoảng publisher chưa trở lại là tín hiệu gián đoạn dự kiến.

Cả ba lần đều về RUNNING. Bốn tracker và bốn verifier là các đối tượng khác nhau trước và sau mỗi sự cố. Kiểm tra cách ly với dữ liệu track nằm trong tests/test_camera_tracker_isolation.py. Mẫu video tổng hợp không chứng minh theo dõi đúng một đám cháy. Sau manager.close không còn thread capture/inference đã ghi nhận, các tiến trình con đã dừng, SQLite integrity_check trả ok. Mất một broker chung cho cả bốn camera sẽ ảnh hưởng cả bốn. Bài thử này chỉ xác nhận tính độc lập khi tách miền lỗi.
