# Kiểm định nhóm làm tròn trong Ground Truth Studio

Từ workspace `D:\DACN_NCKH`, mở Studio bằng PowerShell.

```powershell
Set-Location -LiteralPath 'D:\DACN_NCKH'
& '.\.venv\Scripts\python.exe' -m streamlit run ground_truth_studio/app.py
```

1. Đăng nhập tài khoản reviewer được cấp quyền, mở **Kiểm định bbox D-Fire**, giữ nhóm **Đề xuất làm tròn** rồi bật **Phân tích làm tròn và duyệt theo lô**.
2. Mở **Đề xuất kỹ thuật chờ xác nhận**. Gõ tên ảnh hoặc chọn ảnh trong danh sách, rồi đổi **Xem trước ảnh đã chọn** để đối chiếu nét đứt gốc, nét liền đề xuất, lớp và độ dịch chuyển. **Kiểm tra phạm vi lô** hiện đúng danh sách và số ảnh.
3. Nếu đồng ý sửa tọa độ cho các ảnh đã chọn, đánh dấu ô xác nhận và bấm **Lưu quyết định cho cả lô**. Mã lô xuất hiện sau khi giao dịch đã lưu thành công. Nếu nguồn hoặc revision thay đổi, phân tích lại và kiểm tra danh sách trước khi thử lại.
4. Chọn **Cần kiểm định trực quan** hoặc **Xung đột với bản nháp** để xử lý từng ảnh. Kiểm tra bản nháp hiện có trước khi lưu chỉnh sửa. Dùng **Ảnh tiếp theo** để chuyển mà giữ nguyên ảnh hiện hành, hoặc **Lưu nháp và chuyển ảnh tiếp theo** để lưu một revision mới trước khi chuyển.

8 ảnh chờ duyệt kỹ thuật nằm trong `BATCH_APPROVAL_READINESS.json`. 85 ảnh cần xử lý thủ công nằm trong `HUMAN_REVIEW_REQUIRED.csv`. Hoàn tất và xác nhận nhóm 95 ảnh trước giai đoạn kiểm định hình học.
