# Test27 — PA1 đã được chủ dự án phê duyệt

Chủ dự án trả lời **“Phê duyệt PA1, giữ Test gốc bất biến”** trong lượt bàn giao Geometry149. Đây là xác nhận chính sách trực tiếp trong cuộc trao đổi. Phạm vi là giữ nguyên toàn bộ Test D-Fire gốc và công bố giới hạn của 27 ca vượt biên. Bằng chứng không chứa chữ ký số hoặc giấy phép huấn luyện.

- Giữ nguyên ảnh, nhãn, split và tư cách Test của 27 ứng viên. Kho bbox có 0 revision Test. Việc xuất lần này chỉ tạo 149 file nhãn dẫn xuất thuộc Train. `TEST27_LOCK_RECEIPT.csv` đối chiếu SHA-256 ảnh và nhãn trước/sau ở cả 27 ca.
- Chính sách PA1 giữ nguyên tập Test tham chiếu gồm 2.153 ảnh trong manifest ứng viên. Lượt này kiểm tra trực tiếp 27 cặp thuộc chính sách. Số 2.153 và hành vi dataloader là bằng chứng V10.1, không phải một lượt xác minh toàn bộ Test mới.
- Phụ lục công bố cần ghi 27 ảnh có bbox vượt biên theo audit V10.1. Trong kiểm tra đã commit, Ultralytics đọc 103/103 bbox, 0 ảnh bị gắn cờ corrupt. Tám ca liên quan sai số float và 19 ca vượt biên ở cấp pixel. Đọc được bởi loader không giải quyết sai lệch nhãn trong diễn giải khoa học.
- PA2 là phương án tạo bộ Test song song phục vụ phân tích độ nhạy sau khi khóa mô hình và Operating Point. Chủ dự án đã chọn PA1 nên gói này không có bộ Test song song.

Tham chiếu `reports/audits/week6/v10_1_final_independent_tasks_20261219/TEST27_PA1_APPROVAL_SHEET.md` tại `e4294343`. Xác nhận PA1 không mở Phase 3, không cấp permit và không thay phê duyệt manifest dataset sạch.
