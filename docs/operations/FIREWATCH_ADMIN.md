# Tài khoản, sao lưu và báo cáo FireWatch

## Bật đăng nhập

1. Mở `chay_giao_dien_web.bat` trên máy chủ. Trình khởi chạy chỉ lắng nghe tại địa chỉ 127.0.0.1.
2. Vào **Quản trị trạm → Tài khoản**. Tạo quản trị viên đầu tiên bằng tên đăng nhập riêng và mật khẩu từ 12 đến 256 ký tự. Lưu thông tin đăng nhập ở nơi an toàn.
3. Đăng nhập lại và tạo từng tài khoản theo vai trò. Nên có quản trị viên dự phòng để cấp lại mật khẩu khi cần.

Trước khi có tài khoản, bất kỳ ai truy cập được web chạy ở địa chỉ loopback đều có quyền quản trị. Không chuyển tiếp cổng hoặc đưa dịch vụ ra Internet. Nếu máy chủ lắng nghe trên mọi giao diện mạng, quá trình tạo tài khoản đầu tiên bị chặn. Hãy dùng trình khởi chạy cục bộ.

| Vai trò | Chức năng trên web |
|---|---|
| Admin | Toàn bộ quyền của Quản lý, điều khiển và cấu hình camera, Telegram, cài đặt hệ thống, tài khoản, sao lưu và nhật ký |
| Quản lý | Xem tổng quan, xem camera đang chạy, xác nhận hoặc bỏ qua cảnh báo, tắt còi, xem lịch sử và xuất CSV, PDF, Excel |

Sau tài khoản Admin đầu tiên, vai trò mặc định khi thêm người dùng là **Quản lý**. Tài khoản Quản lý hiện có được dùng các quyền trên. Tài khoản cũ thuộc nhóm Trực ca hoặc Chỉ xem sẽ chờ Admin phân quyền lại. Để kích hoạt, vào **Quản trị trạm → Tài khoản**, chọn tài khoản, chọn vai trò mới, bật **Cho phép đăng nhập** rồi lưu.

Phiên đăng nhập có hiệu lực tối đa 8 giờ. Sau 5 lần sai mật khẩu liên tiếp, tài khoản tạm khóa 60 giây. Thay đổi tài khoản sẽ làm mất hiệu lực phiên cũ. Đăng xuất không dừng camera. Quyền trên web không thay đổi cơ chế xác thực API bằng token, các công cụ độc lập hoặc quyền truy cập tệp của Windows.

**Nhật ký** hiển thị 100 thao tác gần nhất theo UTC, gồm đăng nhập thành công, thay đổi tài khoản, xử lý cảnh báo, tắt còi, tạo PDF/Excel và sao lưu. Nhật ký này không bao phủ mọi thao tác cấu hình, API hoặc thao tác trực tiếp trên ổ đĩa.

## Tạo và kiểm tra bản sao

Vào **Quản trị trạm → Sao lưu**. Có thể bỏ chọn ảnh và video nếu chỉ cần cơ sở dữ liệu. ZIP lưu trong thư mục `backups` bên cạnh SQLite hoặc thư mục đặt bởi biến môi trường `FIREWATCH_BACKUP_DIR`. Đây là sao lưu theo yêu cầu. Không tự xóa bản cũ.

ZIP chứa thông tin nhạy cảm bao gồm mật khẩu đã băm, cấu hình, lịch sử và có thể có ảnh camera. ZIP không mã hóa. Chỉ lưu trong thư mục giới hạn quyền truy cập. Sao lưu cùng ổ đĩa không bảo vệ được khi ổ đĩa hỏng. Cần bảo quản riêng mã nguồn, mô hình, biến môi trường và khóa dịch vụ.

SQLite được sao lưu trực tuyến. Chỉ video đã ghi xong tại thời điểm sao lưu được kèm theo. Đối chiếu số bản ghi, số tệp và danh sách thiếu trong `manifest.json`. Nếu một sự cố vừa xảy ra, chờ video hoàn thành trước khi tạo bản sao tiếp theo.

Để kiểm tra bản sao tin cậy, dùng PowerShell tại thư mục dự án. Thay tên ZIP mẫu bằng tên thực tế. Thư mục đích phải chưa tồn tại.

```powershell
.\.venv\Scripts\python.exe tools\restore_firewatch.py .\backups\FireWatch_YYYYMMDD_HHMMSS_ffffff.zip .\phuc_hoi_thu
```

Công cụ tạo bản riêng chứa `alerts.db` cùng thư mục `alerts` nếu có minh chứng. Công cụ không thay thế dữ liệu đang chạy. Chỉ dùng cho bản sao tin cậy. Trước khi chuyển dữ liệu khôi phục sang trạm thật, dừng ứng dụng, giữ lại bản hiện hành và kiểm tra tài khoản, cấu hình camera, hàng đợi thông báo cũ. Không trộn các tệp WAL/SHM của cơ sở dữ liệu cũ với bản phục hồi.

## Báo cáo

Mở **Cảnh báo & lịch sử → Lịch sử sự kiện**. Lọc camera, loại, trạng thái, thời gian và giao nhận Telegram. Chọn **Tạo PDF** hoặc **Tạo Excel** rồi tải tệp. CSV vẫn được hỗ trợ. Danh sách web hiện tối đa 100 dòng. Báo cáo dùng tối đa 500 bản ghi gần nhất trước khi lọc trạng thái Telegram. Chọn khoảng ngày nhỏ hơn nếu có nhiều sự kiện. Dữ liệu kiểm thử được tách khỏi báo cáo vận hành.

PDF dùng phông Arial trên Windows hoặc DejaVu Sans trên Linux. Excel có bộ lọc và giữ nguyên nội dung ghi chú dạng văn bản.

