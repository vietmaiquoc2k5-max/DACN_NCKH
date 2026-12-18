# V9.2.2 — Đề xuất làm tròn và duyệt theo lô D-Fire

Nhánh `week6/technical-closure-20261208`. Local HEAD và remote HEAD lúc preflight cùng ở `40ab7a2c254cfa6a941ab41b10e01bba2f14f36d`.

| Kết quả đối chiếu | Số ảnh |
| --- | ---: |
| Có nguồn ảnh và nhãn khớp SHA-256, đã phân tích | 95 |
| Có đề xuất đủ điều kiện kỹ thuật trước khi xét bản nháp | 54 |
| Đang chờ reviewer xác nhận tọa độ theo lô | 8 |
| Cần kiểm định trực quan | 40 |
| Có xung đột giữa đề xuất và bản nháp | 45 |
| Đã có quyết định xác nhận trước đợt kiểm tra | 2 |
| Đang bị chặn vì thiếu nguồn hoặc provenance | 0 |

Theo revision mới nhất của tài khoản `annotator_02`, 13 ảnh chưa có revision, 80 có bản nháp, 2 đã xác nhận, 0 từ chối và 0 chưa chắc chắn. Hàng đợi can thiệp thủ công có 85 ảnh gồm 40 ảnh cần xem trực quan và 45 bản nháp cần đối chiếu; không có quyết định cũ được tự mở lại. `WEB08592.jpg` thuộc 8 ảnh đủ điều kiện để reviewer duyệt theo lô và chưa có bản nháp.

Bản sao SQLite trước khi sửa qua `integrity_check`; đối chiếu giữ nguyên 85 revision và hash database gốc. Không có quyết định được ghi tự động. Hash ảnh và nhãn của cả 95 ảnh khớp manifest qua hai lượt đọc. Nhóm 149 ảnh hình học và 27 ảnh Test nằm ngoài phạm vi phân tích V9.2.2. Dataset và Scientific Gate giữ nguyên trạng thái.

Regression mục tiêu có 29 ca đạt, 3 ca trình duyệt chạy riêng, exit 0. Full regression trên mã triển khai cuối có 1.270 ca đạt, 11 skip và 83 subtest đạt, exit 0. Lỗi camera PAUSED/CONNECTED không tái hiện. Hash ba tệp triển khai khớp trước và sau lượt full; các chỉnh sửa locator trong bài kiểm thử opt-in được kiểm riêng trên Edge.

Trên Edge, cả ba ca đạt trong 108,11 giây, exit 0. Ca duyệt lô kiểm hai ảnh bằng thao tác trình duyệt, từ chối lần lưu chưa xác nhận, đọc lại hai quyết định chung mã lô sau khi xác nhận và mở lại bản nháp xung đột. Hai ca còn lại kiểm giữ tiến độ khi mở lại Studio, chuyển ảnh và khóa Test.

Xem `HUMAN_REVIEW_REQUIRED.csv` cho danh sách thao tác thủ công, `BATCH_APPROVAL_READINESS.json` cho đúng 8 ảnh chờ xác nhận, `PRESERVATION_RECEIPT.json` cho đối chiếu lịch sử và `TEST_RECEIPT.json` cho kết quả kiểm thử.
