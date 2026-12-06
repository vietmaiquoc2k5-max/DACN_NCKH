# Smoke kỹ thuật — W8V4-20261130-7d6cb0ac

**PASS cho fixture.** Candidate 7d6cb0ac38006d9028e0ce0fdc85c8297f766916, patch SHA-256 4e45293f8c83dab1c26adf6cd42b1e61eba27957ada5f662e2641cc6b9b93e66. Chạy .venv-test/Scripts/python.exe -X utf8 temp_pytest/v4_test/smoke_runner_refresh.py trong môi trường loopback và lọc credential, timeout 65 giây, exit 0. Log temp_pytest/v4_test/smoke_refresh.log, SHA-256 450b775299d1fe62e726dd44f970cfd119190512c0fe3df3ea0e58ec99886bf1.

Streamlit AppTest render UI thực và khởi chạy API loopback. API không token trả 401. Add video tổng hợp không tự start; Connect mở fixture AVI MJPG. Detector và tracker thay fixture deterministic, TemporalVerifier chạy thật với tham số của fixture. Đã xử lý 6 frame, ghi sự kiện FIRE id=1 vào SQLite tạm và gọi mock Telegram cùng event/camera. Rerun dashboard giữ chính worker/thread đang chạy. Disconnect kết thúc capture và inference thread.

Hai lần chuẩn bị runner exit 1 vì AppTest đường dẫn tương đối và gọi thiếu tham số update_params; sửa runner tạm rồi chạy lại, không sửa ứng dụng. Đây là kiểm tra plumbing/lifecycle. Không đo YOLO thật, GPU, RTSP, phone receipt hoặc nghiên cứu. Không có screenshot hoặc video demo mới.
