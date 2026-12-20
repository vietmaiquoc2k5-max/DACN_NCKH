# Video kỹ thuật 03:10

[MP4](DEMO.mp4) · [Bốn thời điểm](DEMO.jpg) · [Biên nhận](DEMO.json) · [Mã ghi hình](../../../scripts/record_fixture_demo.py)

Bản ghi thật trang giám sát thử nghiệm Chrome dùng snapshot của MultiCameraManager. Trang này dành riêng cho kiểm thử, khác bản Streamlit. Không thu âm. MediaMTX và FFmpeg tạo bốn luồng testsrc2 trên loopback. Box FIRE và confidence 0,91 được bơm tại giao diện detector. Tracker, xác minh thời gian, worker, snapshot, sự kiện và SQLite dùng mã tích hợp. Không đánh giá YOLO, độ chính xác, cháy thật, vị trí hoặc điện thoại.

|Thời gian|Quan sát|
|---|---|
|00:00–00:06|Khởi tạo manager với DB mới, camera STOPPED, chưa xử lý frame.|
|00:06–00:30|Script gọi Connect cho bốn camera.|
|00:30–01:25|Box fixture, SUSPECT, FIRE, lịch sử alert_logs.|
|01:25–01:47|Dừng publisher đầu tiên. Ba luồng còn lại tăng bộ đếm. CAM-10 chuyển RECONNECTING rồi ERROR khi hết lượt thử.|
|01:47–02:25|Bật lại publisher và gọi reconnect_camera tại giây 112. CAM-10 RUNNING, bộ đếm phiên mới tăng.|
|02:25–03:10|Bơm box lần hai, quan sát DB sau khi box biến mất.|

Lượt đầu dừng ở ERROR dù publisher trở lại. Lượt công bố có lệnh kết nối lại rõ ràng. Không dùng video làm bằng chứng tự phục hồi sau khi đã hết lượt. 404 của RTSP trong khoảng ngắt là lỗi dự kiến. Cơ sở dữ liệu riêng có 3 sự kiện CONFIRMED, 3 đường dẫn ảnh tồn tại và PRAGMA integrity_check trả ok. Worker gốc ghi is_demo=0 cho IP_CAMERA kể cả nguồn tổng hợp. Không nhập DB này vào kho thực, không đưa vào dispatcher hay GT. Chỉ công bố MP4, ảnh đại diện và số liệu kỹ thuật. Không gửi Telegram/email.

H.264 1280×760, 760 frame, 4 FPS, 190 giây. Bản ghi gốc 792da98307a9597441f7636e5396192dace1eb7a418a8664255dd5bcbf9445b4. Phụ đề giây 112–140 ghi rõ lệnh Reconnect. MP4 sau phụ đề 08ec9dbafbe11eb146360be784fb063833ec8d5b836f05e143d02d7c97800649. FFmpeg giải mã toàn bộ với -xerror, exit 0.
