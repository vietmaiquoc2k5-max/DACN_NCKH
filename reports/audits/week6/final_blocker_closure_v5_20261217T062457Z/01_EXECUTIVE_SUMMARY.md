# FireWatch Tuần 6 · V5

- **Review được bảo toàn.** Hai bản sao lưu SQLite mở được và qua kiểm tra toàn vẹn. Đối chiếu với nguồn sau audit cho thấy 19 phiên GT và 64 revision M0 giữ nguyên. M0 có 22 SUBMITTED, 1 DRAFT trên HOLD và 37 ca HOLD chưa review.
- **PTS đã có bằng chứng kỹ thuật.** Đối chiếu hai ordinal và PTS lân cận xác định cùng một nguyên nhân ở 38/38 ca. Mốc thời gian trong archive dùng clock bắt đầu tại 0. Các stream này có native start PTS dương, đúng bằng sai lệch một bước frame. Giữ nguyên 38 HOLD cho tới khi ledger sửa đổi được duyệt độc lập.
- **Negative exposure còn thiếu.** 60 SHA nguồn khớp và có receipt kỹ thuật A3 cho 19.044,435984 giây. Review đã đối chiếu bao phủ 8.921,120001 giây, gồm các quyết định tạm thời. Exposure hợp lệ bằng 0 giây; Gate hiện hành `BLOCKED`.
- **Studio có hướng dẫn xung đột revision và hàng đợi rõ ràng hơn.** Thử nghiệm chủ đích giữ quyền reviewer, khóa sau submit, kiểm tra SHA và PTS HOLD. Đo lọc và metadata nhanh hơn trên fixture; mở video vẫn phải tính hash nguồn.
- **Chưa đạt chỉ tiêu 50 lỗi.** Có 22 lượt submit của một reviewer và 0 lỗi được nghiệm thu. Đã tạo 59 đề xuất bổ sung từ archive Train để đánh giá; cần native frame/evidence và independent review trước khi tính.
