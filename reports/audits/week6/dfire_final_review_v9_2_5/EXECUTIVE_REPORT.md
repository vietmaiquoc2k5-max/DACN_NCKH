# V9.2.5 — Kiểm định nhanh D-Fire

Baseline `2b206a7d8145fe1b71c72969aede12382bc1f75d` trên `week6/technical-closure-20261208`. Local HEAD và remote HEAD khớp lúc preflight.

| Phạm vi nhóm 95 ảnh | Số ảnh |
| --- | ---: |
| Đã xác nhận từ trước | 55 |
| Bản nháp đang chờ kiểm định nội dung | 32 |
| Chưa có bản nháp, dùng đề xuất V9.1 để kiểm định | 5 |
| Đã lưu Chưa chắc chắn, cần xem lại | 3 |
| Hình học của dữ liệu hiện hành qua kiểm tra | 40/40 |
| Ảnh cần sửa hình học theo kiểm tra tọa độ | 0 |

Kho kiểm định có 141 revision, khớp từng dòng với bản sao trước khi sửa. 53 quyết định lô và 3 head Chưa chắc chắn được đối chiếu. 95 ảnh và nhãn nguồn khớp SHA-256. Tất cả 40 ảnh trong danh sách đọc lại giữ số lượng và chuỗi lớp so với nguồn. Hai ca serialize của V9.2.4 vẫn qua kiểm tra chính xác. Những kiểm tra này xác minh tọa độ, lớp mã hóa và dữ liệu lưu; quyết định nội dung thuộc reviewer.

**Kiểm định nhanh** chỉ lấy các ảnh cần xem nội dung, gồm ca trực quan, xung đột thực sự và Chưa chắc chắn. **Thư viện ảnh** mở tối đa bốn ảnh mỗi trang. Mỗi ô có ảnh, bbox, số Khói/Lửa, nhận xét so với nguồn, revision và ghi chú hiện hành. Người kiểm định phải chọn quyết định và đánh dấu đã trực tiếp xem riêng ảnh trước khi lưu. **Mở ảnh đầy đủ** giữ độ phân giải gốc trong canvas để xem lớp phủ nhãn nguồn và bbox hiện tại, nhận xét hình học và dùng xác nhận/từ chối/chưa chắc chắn rồi chuyển ảnh.

Ở phép đo AppTest trên bốn ảnh fixture, mở tổng quan mất một thao tác thay vì chuyển ảnh ba lần sau ảnh đầu. Các quyết định nội dung vẫn ghi riêng từng ảnh. Xem `PERFORMANCE_REPORT.md`.

V9.2.5 thay popup của **Kết quả phân tích** bằng radio hiển thị cố định. Cơ chế nghe phím rồi chờ option popup đã được loại. Chưa truy nguyên được điều kiện gây timeout lịch sử trên baseline trong lượt tái hiện cô lập.

Targeted regression đạt 38 ca, 5 skip. Full regression đạt 1.279 ca, 13 skip và 83 subtest, exit `0`. Ba lượt Edge trên cùng snapshot lần lượt đạt 5/5, 5/5 và 4/5. Lượt thứ ba thất bại trước khi refresh, khi đợi ảnh kế tiếp xuất hiện sau nút **Xác nhận và chuyển ảnh tiếp theo**. Độ ổn định Edge còn `NOT_RESOLVED`. Xem `BROWSER_ROOT_CAUSE.md`, `BROWSER_STABILITY_RECEIPT.json` và `BROWSER_SEALED_3.log`.

Kiểm tra localhost:8501 không kết nối được trước triển khai. Các lượt Studio có giao diện dùng fixture riêng, không dùng SQLite thật. Phạm vi xử lý là nhóm 95 ảnh. Scientific Gate được tham chiếu theo báo cáo đã công bố với trạng thái `BLOCKED`. Commit/push chờ chủ dự án cho phép.
