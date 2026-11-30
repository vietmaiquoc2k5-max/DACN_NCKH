# Danh sách gỡ khỏi index — HOLD

V5 thay danh sách lệnh dự thảo V4 bằng điều kiện phát hành có thể kiểm chứng. **Hiện đủ điều kiện đề xuất: 0/6.** Chưa có archive hạn chế được duyệt hoặc restore receipt. Không chạy các lệnh dự thảo V4.

Sáu đường dẫn xem tại [ma trận quyết định](PUBLICATION_DECISION_MATRIX.csv). Với từng dòng đã được chủ dữ liệu duyệt và restore đúng SHA-256/size, duyệt lại tham chiếu khoa học và thay bằng manifest/bản đã che khi cần. Sau đó lập lệnh riêng dạng `git rm --cached -- '<path được duyệt>'`, kiểm preview thay đổi index. Quyền chạy là quyết định riêng. Tệp trên lịch sử công khai vẫn cần phương án riêng.

## V6

Run W8V6-3643d511-1a436694 xác minh kỹ thuật copy và restore 6/6. Cửa duyệt quyền/custody vẫn mở. Số tệp đủ điều kiện untrack vẫn 0/6.
