# Duyệt nhóm làm tròn D-Fire trong Studio

Nếu Studio chưa chạy, mở từ workspace bằng PowerShell.

```powershell
Set-Location -LiteralPath 'D:\DACN_NCKH'
& '.\.venv\Scripts\python.exe' -m streamlit run ground_truth_studio/app.py
```

1. Đăng nhập tài khoản đã lập bản nháp. Mở **Kiểm định bbox D-Fire → Đề xuất làm tròn** và bật **Phân tích làm tròn và duyệt theo lô**. Nếu vừa review từ cửa sổ khác, bấm **Phân tích lại nguồn** rồi dùng số đếm mới trên màn hình.
2. Mở **Đề xuất kỹ thuật chờ xác nhận**. Bấm **Chọn tất cả ảnh đủ điều kiện** để chọn một lần. Theo snapshot bàn giao, danh sách này có 53 ảnh gồm 45 bản nháp cũ và 8 ảnh chưa có revision. Có thể bỏ chọn ảnh muốn xem riêng. Trong **Xem trước ảnh đã chọn**, nét đứt là nhãn gốc. Với ảnh có bản nháp, đổi lớp phủ giữa bản nháp và đề xuất để đối chiếu; Studio hiện revision và lý do tương đương.
3. Bấm **Kiểm tra phạm vi lô**, đối chiếu danh sách và số ảnh, đánh dấu ô xác nhận rồi bấm **Lưu quyết định cho cả lô**. Ghi lại mã lô hiện trong thông báo thành công nếu cần truy xuất audit. Nếu số ảnh, revision hoặc hash đổi, chuẩn bị lại phạm vi và xác nhận lại với số đếm mới. Lô lỗi được rollback toàn bộ.
4. Chọn **Cần kiểm định trực quan**. Dùng ô **Ảnh cần kiểm định** để tìm bằng tên hoặc đi lần lượt. Có 35 ảnh đã có bản nháp và 5 ảnh chưa có revision trong snapshot. Với ảnh từng lưu, Studio mở tọa độ bản nháp; dùng **Thu phóng** để nhìn rõ cạnh box. Chọn **Giữ bản nháp** nếu đã đúng, **Dùng đề xuất kỹ thuật** nếu Studio có đề xuất hợp lệ, hoặc **Tiếp tục chỉnh sửa bản nháp** để sửa. Ghi lý do và đánh dấu đã kiểm tra. Chọn **Xác nhận và chuyển ảnh tiếp theo** để lưu rồi mở ảnh còn chờ, hoặc **Lưu nháp và chuyển ảnh tiếp theo** nếu cần quay lại. Dùng **Từ chối** hoặc **Chưa chắc chắn** khi đó là quyết định của reviewer.
5. Nếu cần ngắt phiên, lưu nháp trước khi đóng trang. Khi quay lại cùng URL, đăng nhập và mở trang bbox để khôi phục bộ lọc và ảnh trực quan còn hợp lệ. Cũng có thể mở mục **Bản nháp của tôi**. Sau khi lưu hết lô, xử lý 40 ảnh trực quan và giải quyết mọi mục chưa chắc chắn, kiểm tra Studio hiện thông báo hoàn tất nhóm làm tròn. Hai ảnh đã xác nhận trước đợt bàn giao đã được tính trong tổng 95.

Đối chiếu danh sách ảnh theo đường dẫn trong `BATCH_APPROVAL_READINESS.json` và `HUMAN_REVIEW_REQUIRED.csv`. Khi không có thay đổi đồng thời, luồng ngắn nhất là duyệt một lô rồi dùng **Xác nhận và chuyển ảnh tiếp theo** cho các ảnh trực quan có thể xác nhận.
