# MT5 · nghiệm thu từng phần

[Soak V7.1](../final_closure_v7_1/SOAK_V71.json), [bảng camera](../final_closure_v7_1/RUNTIME_COVERAGE_REPORT.md), [recovery](../final_closure_v7_1/RTSP_RECOVERY_REPORT.md) và [Compose](../final_closure_v7_1/DOCKER_E2E_REPORT.md) giữ nguyên sau xác minh 52 blob. V7.2 chỉ bổ sung công cụ chạy riêng, kiểm thử và bằng chứng. Không đổi luồng capture, inference, worker, bộ nhớ runtime, API, service hoặc Docker. Không chạy lại soak hai giờ hay Compose.

|Nguồn tổng hợp|FPS|Coverage|Thu trừ xử lý|Latency p50/p95 ms|
|---|---:|---:|---:|---|
|CAM-10|23,135|77,12%|49.432|47 / 63|
|CAM-11|23,123|77,08%|49.515|47 / 63,75|
|CAM-12|23,114|77,05%|49.579|47 / 63|
|CAM-13|22,876|76,25%|51.290|47 / 63|

7.200,140 s, tổng 92,248 FPS, coverage 76,88%, zero deprecated half. Chênh lệch thu và xử lý gồm giới hạn tốc độ và ghi đè, không cộng hai bộ đếm thành drop. Không đo mất gói trước capture. Queue từng stream tối đa 1, GPU 4. CPU tiến trình chuẩn hóa trung vị 6,96% và p95 8,10% trên 639 mẫu. Trong cửa sổ cuối từ giây 6.300 GPU trung vị 20%, p95 28%. Cực đại toàn lượt RSS 1.900,11 MiB, private 2.676,52 MiB, device VRAM 1.027 MiB. Không thiếu worker trong mẫu, còn 0 capture/inference/scheduler lúc cleanup. SQLite ok. Ngưỡng GPU đạt trong staging. CPU AVI bên Tuần 6 có phạm vi riêng.

[Compose V7.1](../final_closure_v7_1/COMPOSE_FINAL.json) trên 12 giây ghi FPS hiển thị frame duy nhất 5,583 / 5,750 / 5,583 / 5,500. Từ nhận tới callback animation thứ hai p50/p95 25,05/37,30 ms, server tới browser 43,53/63,72 ms. Dashboard chỉ kết nối theo yêu cầu. Kiểm thử refresh, hiển thị, tracker, đóng worker và ACK dùng test_week7_dashboard, test_v71_display, test_camera_tracker_isolation, test_week7_api và test_week7_database. Chưa đo dashboard thực địa khi ẩn tab kéo dài.

[Chrome fixture V7.2](DEMO.json) lấy timestamp monotonic khớp frame ID của gói đã mã hóa và phản hồi CDP sau decode + hai animation frame. Chỉ lấy ID mới có timestamp tương ứng. Mẫu lần lượt 294/370/361/367, có reset ID khi reconnect nên có thể bỏ sót ID tái sử dụng. Render p50/p95 22,2/34,6 ms, capture tới ACK 94/375 ms. Bao gồm polling và CDP ở nhịp ghi 4 FPS. Không đo photon màn hình hay SLA của Streamlit.

## Kênh cảnh báo

[Kiểm thử](SYSTEM.log) dùng mock. Telegram, snapshot tọa độ và provenance, khử trùng, ACK và SQLite được kiểm tra qua các test tương ứng. Không gắn GPS khi thiếu nguồn. API ACK và SMTP_ACCEPTED chỉ là phản hồi dịch vụ.

EmailNotifier trong service cũ chưa cấu hình. [Dispatcher riêng](../../../scripts/dispatch_email.py) chạy theo event ID, mặc định preview, chỉ CONFIRMED có timestamp, is_demo=0 và JPEG trong thư mục cho phép. Chỉ dùng DB sản xuất đã được xác thực nguồn. Dùng ledger riêng, mỗi event/người nhận giữ một trạng thái. SMTP_SSL 465, timeout socket 8 s, tối đa 3 lần với lỗi SMTP tạm thời rõ ràng, chờ 1/2 s. UNKNOWN hoặc IN_FLIGHT cần đối soát trước xử lý để tránh gửi lặp. Không có worker nền mới.

```powershell
python -m scripts.dispatch_email --db $db --snapshots $alerts --event $eventId --ledger $separateLedger
```

Preview cần FIREWATCH_SMTP_FROM và FIREWATCH_SMTP_TO. Khi có quyền gửi cụ thể mới dùng --send cùng FIREWATCH_SMTP_ENABLED=1 và các biến FIREWATCH_SMTP_HOST, FIREWATCH_SMTP_USER, FIREWATCH_SMTP_PASSWORD qua kho bí mật. Không truyền mật khẩu qua CLI. Chưa kiểm tra mail server thật hoặc ảnh tới điện thoại ≤5 s.
