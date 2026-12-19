# V9.2.5 Final Closure

Baseline `67769c2fdde4038db30f72f709811a21ebafcd2b`. Local HEAD và remote HEAD khớp tại preflight trên `week6/technical-closure-20261208`. Hồ sơ này chuẩn bị bàn giao và chờ phê duyệt commit/push.

## Browser và an toàn lưu

| Lượt | Kết quả | Exit |
| --- | --- | --- |
| Edge 1, baseline | 5/5 | 0 |
| Edge 2 | 4/5, lỗi khởi động trace lặp ở bộ thu | 1 |
| Edge 3 | 5/5 | 0 |
| Edge 4 | 5/5 | 0 |
| Edge 5 | 5/5 | 0 |
| Targeted | 40 passed, 5 skip | 0 |
| Full, token Windows thường | 1.275 passed, 5 lỗi symlink WinError 1314, 14 skip | 1 |
| Full, quyền symlink sẵn có | 1.281 passed, 13 skip, 83 subtest | 0 |

Edge đạt ba lượt liên tiếp trên snapshot cuối. Timeout chuyển ảnh lịch sử không tái hiện trong năm lượt chẩn đoán, nên nguyên nhân giữ `NOT_RESOLVED`. Chỉ sửa bộ thu trace và thêm hai ca AppTest cho an toàn lưu. Các ca kiểm tra một revision duy nhất, đọc lại sau lỗi ở ảnh đích, conflict fail-closed, attestation sau rerun và cách ly reviewer. Runtime Studio giữ nguyên. Lượt full có quyền dùng token quản trị hiện có; không thay đổi policy Windows và không bỏ assertion.

## Review và dữ liệu

- Kho SQLite bbox được mở read-only trên bản không có sidecar. `integrity_check` đạt. Đối chiếu đủ 141 revision với bản sao đã pin, gồm 53 quyết định lô và 3 quyết định Chưa chắc chắn. SHA nguồn khớp snapshot đã công bố.
- Nhóm 95 hiện có 55 CONFIRM, 32 DRAFT, 3 UNCERTAIN, 5 PENDING. Hàng đợi nội dung còn 40 ảnh. Tận dụng các tọa độ đã qua kiểm tra hình học trong hồ sơ V9.2.5 vì cả phiên bản nguồn và SQLite vẫn khớp pin.
- Triage nhóm 149 chỉ đọc. Toàn bộ 149 ảnh thuộc Train, khớp pin ảnh/nhãn và cần kiểm định trực quan. Mỗi ảnh có bbox vượt biên ngoài phạm vi quy tắc làm tròn. Không phát hiện bbox diện tích không dương, bbox trùng chính xác, class không hợp lệ, hoặc thiếu nguồn trong nhóm này. Chưa mở lượt kiểm định hoặc ghi quyết định.
- Cả 27 ảnh Test ở chế độ khóa. Đề xuất giữ benchmark lịch sử và chỉ tạo benchmark sạch phiên bản riêng nếu protocol và Test đã được phê duyệt. Bảng nguồn ghi mẹo đối chiếu theo SHA-256 và loại lỗi, không phải hàng đợi thực thi.

## Scientific Gate

Receipt đã commit tại `2c4a3f50fc57a3ee34da22cb993c330a1d627a23`, `reports/audits/week6/targeted_evidence_closure_v9_2_20261218/SCIENTIFIC_GATE_RECEIPT.json`, ghi `BLOCKED`, `phase_3_eligible=false`, 0/5 sự kiện dương tính đồng thuận, 0/13 video âm tính verified và 0/18.000 giây exposure đủ điều kiện. Đợt này đối chiếu receipt đã tồn tại. Status khoa học và dataset gốc giữ nguyên. Xem `WEEK6_REMAINING_BLOCKERS.csv` để truy xuất commit, evidence, công việc kỹ thuật, quyết định cần người và điều kiện nghiệm thu.
