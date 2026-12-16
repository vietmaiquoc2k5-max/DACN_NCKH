# Giai đoạn 2 · Review video âm tính

Chạy từ thư mục repository với tài khoản Studio đã được cấp.

```powershell
.\.venv\Scripts\python.exe -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1
```

1. Mở [hàng đợi cohort](NEGATIVE_REVIEW_QUEUE.csv). Bắt đầu với VN_NEG_47, VN_NEG_46, VN_NEG_44 và VN_NEG_42, rồi tiếp tục theo thứ tự. VN_NEG_48 cần quyết định kỹ thuật trước.
2. Trong Studio, dùng Negative Review và mở đúng Video ID. Đối chiếu SHA-256 trước khi xem. Xem toàn bộ nguồn. Nếu xuất hiện lửa/khói hoặc khoảng chưa rõ, ghi thời điểm và lý do trong phiên review. Lưu draft rồi submit bằng tài khoản riêng khi bằng chứng và quyết định đã đầy đủ.
3. Reviewer thứ hai thực hiện review độc lập. Điều phối viên xử lý bất đồng trong Adjudication. Tài khoản có quyền dùng Export Report để lưu gói receipt tại vùng lưu trữ private. Giữ cả hai receipt và receipt adjudication nếu có. Hàng đợi CSV là chỉ mục cho người review.
4. Theo dõi tiến độ phiên trong Review Progress. Đối chiếu acceptance tại [receipt snapshot](SCIENTIFIC_GATE_RECEIPT.json) và gói xuất Studio. Receipt Gate mới cần signed eligible interval ledger, phê duyệt cohort, source rights/split và coverage ghép cặp. [Mẫu thu thập khóa interval](NEGATIVE_INTERVAL_LEDGER_TEMPLATE.csv) để trống chữ ký và phục vụ bàn giao cho điều phối viên. Mẫu này chưa phải Gate input có chữ ký.
5. Xác nhận DAY, NIGHT, MIXED hoặc UNKNOWN trong [hàng đợi ánh sáng](DAY_NIGHT_REVIEW_QUEUE.csv), kèm nguồn, reviewer và evidence reference. Giữ cả MIXED và UNKNOWN để điều phối viên xử lý theo protocol đã phê duyệt.

Snapshot ghi 32.806,447 giây footage âm trong inventory, 32.276,804 giây ứng viên kỹ thuật, 5.046,887 giây ứng viên kỹ thuật trong cohort và 0 giây admissible. Mục tiêu còn thiếu 18.000 giây admissible. [Chênh lệch cohort và đề xuất](COHORT_AMENDMENT_PROPOSAL.md)
