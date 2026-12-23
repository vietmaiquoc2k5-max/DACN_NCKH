# Vận hành FireWatch trên Windows

Mở `chay_giao_dien_web.bat` để chạy web nội bộ tại `http://127.0.0.1:8501`. Giữ cửa sổ khởi chạy mở trong ca trực. Dùng Ctrl+C trong cửa sổ đó để kết thúc trình giám sát và web. Không có bước huấn luyện trong quy trình này.

## Kiểm tra trước ca trực

1. Vào **Cài đặt hệ thống → Chẩn đoán hệ thống → Kiểm tra hệ thống**. Báo cáo đọc trạng thái hiện tại của SQLite, mô hình, tệp còi, ổ đĩa, Telegram và camera thật đã bật. Camera đang dừng sẽ hiện cần kiểm tra.
2. Xác minh hình camera và FPS sau khi bắt đầu giám sát. Các ô CPU, RAM, GPU NVIDIA đầu tiên và dung lượng ổ đĩa cập nhật mỗi 5 giây khi mở trang chẩn đoán.
3. Xác minh còi nghe được tại nơi trực và kiểm tra Telegram theo quy trình của cơ sở. Nút chẩn đoán chỉ kiểm tra sự hiện diện của tệp còi và trạng thái phần mềm, không phát âm thanh hoặc gửi tin.
4. Theo dõi cảnh báo kỹ thuật trên web. Khi hệ thống đã kiểm tra thành công thông tin Telegram, bật gửi và camera cho phép gửi, lỗi thiết bị và phục hồi được xếp hàng riêng. Thông báo cùng trạng thái không lặp. Các thay đổi liên tiếp trên một camera cách nhau tối thiểu 60 giây giữa hai lần xếp hàng. Nguồn VIDEO_TEST bị loại trừ. Kiểm tra 5 lần gần nhất ở trang chẩn đoán.

## Tự phục hồi

- Trình khởi chạy kiểm tra phản hồi web mỗi 10 giây. Nếu tiến trình thoát, hết thời gian mở web hoặc 3 lần kiểm tra liên tiếp thất bại, trình khởi chạy thử lại tối đa 3 lần trong 10 phút. Kiểm tra này không chứng minh AI hoạt động.
- Khi luồng camera thật vẫn có hình nhưng AI ở trạng thái AI_STALLED liên tục ít nhất 60 giây, FireWatch thử kết nối lại camera có bật tự kết nối. Tối đa một lần mỗi 10 phút cho mỗi camera. Việc khôi phục chờ ghi video xong. Nếu bộ xử lý dùng chung hoặc trình điều khiển GPU treo, khởi động lại camera có thể không đủ.
- Ứng dụng và trạm camera được tạo khi có trình duyệt kết nối với Streamlit. Chế độ mặc định vẫn cần nhấn Bắt đầu giám sát sau khi ứng dụng khởi động lại. Tự khởi động lại web không khắc phục tình trạng mất điện hay lỗi toàn bộ hệ điều hành.

## Tùy chọn chủ động bật

Các biến dưới đây phải có trong môi trường của tiến trình khởi chạy. Ví dụ PowerShell cho một phiên, chỉ dùng sau khi kiểm tra ID camera và chính sách lưu trữ.

```powershell
$env:FIREWATCH_START_CAMERAS = 'CAM-01,CAM-02'
$env:FIREWATCH_CLIP_DAYS = '30'
.\chay_giao_dien_web.bat
```

- Để trống FIREWATCH_START_CAMERAS để khởi động thủ công. Khi đặt danh sách, camera thật có cấu hình hợp lệ và đang bật sẽ kết nối lúc tạo trạm, kể cả sau khi khởi động lại. Việc dừng camera trong giao diện không xóa cấu hình tự mở ở lần khởi động tiếp theo.
- Đặt FIREWATCH_CLIP_DAYS bằng 0 hoặc bỏ biến để giữ toàn bộ video. Với giá trị dương, khi dịch vụ giám sát đang chạy, lần kiểm tra đầu có thể xóa ngay clip đã hết hạn, sau đó kiểm tra mỗi giờ. Chỉ áp dụng cho tệp WebM đánh dấu sẵn sàng của hồ sơ được xác nhận hoặc bỏ qua. Không xóa ảnh, mô hình, bản ghi SQLite hoặc hồ sơ chờ xử lý. Ngày lưu tính theo thời điểm ghi sự cố và lần sửa tệp gần nhất. Dùng **Ước tính dung lượng có thể dọn** trước khi bật. Cảnh báo ổ đĩa xuất hiện khi còn ít hơn mức nhỏ hơn giữa 5 GiB và 10% dung lượng.
- Thiết lập trong một cửa sổ PowerShell không tự chuyển sang lần đăng nhập tiếp theo. Nếu cần duy trì, cấu hình biến môi trường của tài khoản Windows sử dụng trạm.

## Khởi động khi đăng nhập Windows

Tùy chọn này chỉ tạo lối tắt của tài khoản hiện tại, không chạy trước khi đăng nhập. Mở PowerShell tại thư mục dự án. Chọn đúng lệnh cần dùng.

| Tác vụ | Lệnh |
|---|---|
| Xem trạng thái | `.\tools\firewatch_startup.ps1` |
| Bật | `.\tools\firewatch_startup.ps1 -Enable` |
| Tắt | `.\tools\firewatch_startup.ps1 -Disable` |

Sau khi đăng nhập lại, kiểm tra số camera thực sự có hình, trạng thái AI và Telegram. Đọc thêm [hướng dẫn xử lý sự cố và chuyển tiếp](FIREWATCH_INCIDENTS.md).

