# Công việc còn thiếu theo thứ tự phụ thuộc

1. Chủ dự án duyệt các quyết định trong [checklist](PROJECT_OWNER_APPROVAL_CHECKLIST.md). Bắt đầu với phương án D-Fire, quyền sử dụng và nguồn chuẩn từng positive, phân công reviewer độc lập và trust.
2. Chủ dữ liệu thu thập held-out mới chưa dùng cho Train/Test. Kiểm quyền, cách ly nhóm nguồn, EOF và thời lượng. Xử lý VN_NEG_48 cùng các EOF HOLD. Hiện còn thiếu **18.000 giây** admissible.
3. Điều phối viên khôi phục chứng cứ độc lập và blind cho lượt đã khóa. Sau khi nguồn được duyệt, Reviewer 1 dùng annotator_01 tiếp tục bản nháp của mình trong **Positive Review**. Giữ năm lần SUBMITTED của Reviewer 2, gồm hai phiên POS_08 riêng.
4. Reviewer gốc xác nhận phần nghi vấn VN_NEG_47 và VN_NEG_50. Chỉ giao annotator_02 tiếp tục bản nháp B của VN_NEG_46 nếu xác định đúng phiên. Adjudicator xử lý các cặp đạt điều kiện đầu vào.
5. Chủ mô hình khôi phục source, split, replay và config theo từng run trước khi xin phép thực nghiệm. Chủ dự án bố trí Windows runner có quyền symlink để xác minh năm lỗi còn lại.

Thao tác và điều kiện hoàn tất có trong [hàng đợi CSV](HUMAN_ACTION_QUEUE.csv).
