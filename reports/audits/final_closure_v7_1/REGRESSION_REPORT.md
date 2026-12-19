# Hồi quy 19/12/2026

Mã nguồn cuối cho kiểm thử e3a04c7ec39039d757737d7a302bc98e6060ec45. [GitHub CI](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/50427379266) thành công. Windows Python 3.11.9, FFmpeg trên PATH, CUDA torch 2.7.1+cu126 và model ONNX 416 qua FIREWATCH_ONNX_MODEL_PATH. Xem COMMANDS_AND_EXIT_CODES.md để tái lập. Tệp log công khai đã ẩn đường dẫn riêng và dòng có dữ liệu nhận dạng. Các nhóm có thể trùng test, không cộng dồn.

| Bài thử | Kết quả | Exit | Log |
|---|---|---:|---|
| Tương thích precision, detector, rollback | 19 đạt | 0 | PRECISION.log |
| Bảo vệ khoa học, tracker, API và precision | 43 đạt | 0 | GUARDS.log |
| Huấn luyện, baseline, Gate | 101 đạt, 3 bỏ qua, 40 subtest đạt | 0 | SCIENCE_TESTS.log |
| Đăng ký WebSocket, API | 6 đạt | 0 | WEBSOCKET.log |
| EOF và ghi phiếu riêng | 55 đạt | 0 | EOF.log |
| Pytest toàn bộ | 916 đạt, 9 bỏ qua, 83 subtest đạt, 1 cảnh báo | 0 | PYTEST.log |
| Unittest discovery | 394 lượt, 3 bỏ qua, 0 lỗi | 0 | UNIT.log |
| RTSP và 1/4/9 camera bật riêng | 4 đạt | 0 | LIVE.log |

Trước tích hợp EOF, pytest có 909 đạt, 9 bỏ qua. Lần chạy sau bao gồm test mới. Ba lượt bỏ qua chung cho pytest và unittest do checkout cô lập không có cây dữ liệu D-Fire mặc định. Pytest còn thiếu quyền tạo symlink Windows và checkpoint strategy_c_best.pt. Bốn lượt cần bật biến RTSP và hiệu năng đã chạy riêng trên MediaMTX với 4 nguồn nhân tạo. Cấu hình 9 client lặp qua 4 nguồn. FPS trong LIVE.log là snapshot, không dùng thay số đếm toàn cửa sổ. Cảnh báo Pydantic V1 còn tại validator tọa độ. Thông báo decode từ fixture chủ ý làm lỗi video trong hồi quy tách biệt với log soak.

Hai lần đo browser trước sửa phát hiện chỉ có ảnh ban đầu. Lần yêu cầu đủ bốn luồng cập nhật thất bại tại assertion. DISPLAY_BEFORE.json giữ ảnh chụp trạng thái và mã thoát 1. Sau commit 3c62c037, vẫn giữ yêu cầu cả bốn luồng có nhiều frame mới và kết quả đạt. Xem DOCKER_E2E_REPORT.md.
