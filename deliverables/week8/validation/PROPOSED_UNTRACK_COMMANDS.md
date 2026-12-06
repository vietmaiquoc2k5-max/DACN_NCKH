# Danh sách gỡ khỏi index — HOLD

V5 thay danh sách lệnh dự thảo V4 bằng điều kiện phát hành có thể kiểm chứng. **Hiện đủ điều kiện đề xuất: 0/6.** Chưa có archive hạn chế được duyệt hoặc restore receipt. Không chạy các lệnh dự thảo V4.

Sáu đường dẫn xem tại [ma trận quyết định](PUBLICATION_DECISION_MATRIX.csv). Với từng dòng đã được chủ dữ liệu duyệt và restore đúng SHA-256/size, duyệt lại tham chiếu khoa học và thay bằng manifest/bản đã che khi cần. Sau đó lập lệnh riêng dạng `git rm --cached -- '<path được duyệt>'`, kiểm preview thay đổi index. Quyền chạy là quyết định riêng. Tệp trên lịch sử công khai vẫn cần phương án riêng.

## V6

Run W8V6-3643d511-1a436694 xác minh kỹ thuật copy và restore 6/6. Cửa duyệt quyền/custody vẫn mở. Số tệp đủ điều kiện untrack vẫn 0/6.

## V8 — đề xuất có điều kiện

Các dòng bên dưới chỉ để xét riêng từng hiện vật. Chưa có phê duyệt gỡ theo dõi. Xem TRACKED_ARTIFACT_REVIEW.csv và hồ sơ restore trước khi duyệt.

```powershell
git rm --cached -- "runs/benchmarks/week7/rtsp_phase2.db"
git rm --cached -- "runs/benchmarks/week7/rtsp_phase2_metrics.db"
git rm --cached -- "telegram_test_error.txt"
git rm --cached -- "telegram_test_result.txt"
git rm --cached -- "uploads/VN_POS_07.mp4"
git rm --cached -- "uploads/VN_POS_10.mp4"
```
