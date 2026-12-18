# Hồi quy FireWatch

| Nguồn | Lệnh | Kết quả | Exit | Log |
|---|---|---|---|---|
| c3bc813cb7979af326df898c1e525b0bcf0c00af | pytest | 890 đạt, 9 bỏ qua, 83 subtest đạt, 1 cảnh báo | 0 | PYTEST_C3.log |
| c3bc813cb7979af326df898c1e525b0bcf0c00af | unittest | 391 lượt, 3 bỏ qua, 0 lỗi | 0 | UNIT_C3.log |
| 14036aa2c0a1bfc1ccf71c179aa52814bdaaadea | pytest | 892 đạt, 9 bỏ qua, 83 subtest đạt, 1 cảnh báo | 0 | PYTEST.log |
| 14036aa2c0a1bfc1ccf71c179aa52814bdaaadea | unittest | 391 lượt, 3 bỏ qua, 0 lỗi | 0 | UNIT.log |
| c3bc813c + hai tệp replay bổ sung trước commit 14036aa2 | pytest RTSP riêng | 4 đạt | 0 | LIVE.log |

Pytest và unittest có test trùng nhau. Lần pytest đầu trong lúc triển khai đạt 883, bỏ qua 11. Hai test về ONNX và CUDA đã chạy sau khi cấu hình model và torch CUDA. Nhóm D-Fire thiếu dữ liệu mặc định (3 trường hợp ở cả hai lệnh), Windows không có quyền symlink (1), thiếu checkpoint chiến lược C (1), tích hợp RTSP và đo hiệu năng yêu cầu bật riêng (4). Bốn trường hợp cuối đã chạy trong LIVE.log. Cảnh báo Pydantic liên quan validator kiểu V1 trong week7_api.py.

Hai lỗi GT Studio (test_bbox_page_renders_actual_synthetic_pixels_and_controls và test_login_frame_seek_mark_and_save_draft) tái hiện trên Windows Streamlit 1.66.1. AppTest nhận ImageList qua image, trong khi mã cũ chỉ tra imgs. Hai test tìm cả hai tên và vẫn yêu cầu đúng một phần tử, URL ảnh và các điều khiển thật. BEFORE.log ghi lỗi, TARGET.log ghi lần chạy lại. [CI Ubuntu đầu tiên](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/50219378370) và [CI bản tích hợp runtime](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/50219855187) đã thành công.

Phép đo RTSP riêng dùng MediaMTX native, 4 publisher nhân tạo, thêm client cùng lúc với soak. Test 9 client dùng lại bốn publisher. Các FPS ghi ở LIVE.log là snapshot tại cuối bài thử. Các điều kiện được assert là nhận frame, xử lý được và nạp được model theo từng test. Không dùng các giá trị này thay cho thông lượng trong cửa sổ đo. Docker smoke chỉ xác nhận Dashboard và API trong container. Chưa kiểm chứng cảnh báo đến điện thoại hoặc tọa độ thực địa.
