# V9.2.3 — Đối chiếu bản nháp làm tròn D-Fire

Preflight trên nhánh `week6/technical-closure-20261208`, local và remote HEAD cùng ở `cddf22cf3f1e7eba398b1d9328d5e66068295e07`.

| Hạng mục | V9.2.2 | V9.2.3 |
| --- | ---: | ---: |
| Ảnh có kết quả phân tích | 95 | 95 |
| Chờ reviewer duyệt theo lô | 8 | 53 |
| Xung đột giữa bản nháp và đề xuất | 45 | 0 |
| Cần xem trực quan | 40 | 40 |
| Bản nháp có thể tiếp tục trong Studio | 80 | 80 |
| Bản nháp có thể dùng để duyệt lô | 0 | 45 |
| Đã xác nhận từ trước | 2 | 2 |
| Chưa có revision | 13 | 13 |
| Bị chặn vì nguồn hoặc provenance | 0 | 0 |
| Revision cũ bảo toàn | 85 | 85 |

45 bản nháp từng bị báo xung đột đều khớp chính xác đề xuất V9.1 về tọa độ, lớp, số lượng và thứ tự. Bằng chứng hiện có không xác định được người kiểm định đã thao tác gì trước lần lưu. Mức lệch biên lớn nhất giữa các bản nháp này và đề xuất hiện hành là khoảng 0,0000128 px. Tất cả qua điều kiện tương đương kỹ thuật. Nhóm duyệt lô gồm 45 bản nháp và 8 ảnh chưa có revision, trong đó có `WEB08592.jpg`. Nhóm trực quan có 35 bản nháp và 5 ảnh chưa có revision.

Toàn bộ 85 revision khớp bản sao nhất quán và phiên bản trước; SHA-256 kho SQLite gốc khớp preflight. Ảnh và nhãn của 95 ca đều khớp SHA-256 đã pin qua các lần đọc kiểm tra. Phạm vi xử lý và kiểm thử dữ liệu thật chỉ gồm nhóm 95. Dữ liệu quyết định mới trong các test thuộc fixture riêng. Receipt Scientific Gate đã công bố vẫn là **BLOCKED**.

Đối chiếu bàn giao bằng cách đọc SHA-256 của 24.074 ảnh và 24.074 nhãn D-Fire với hai manifest đã commit. Tất cả khớp, cùng đúng đường dẫn Train 17.221, Validation 4.700 và Test 2.153. Kiểm tra này bao gồm nhóm 149 ảnh hình học và 27 ca Test chỉ đọc. Xem `DATASET_SCOPE_VERIFICATION.json`. Trạng thái Gate dựa trên receipt đã công bố; các đường dẫn mã và dữ liệu Gate nằm ngoài diff bàn giao.

**IMPLEMENTED** — Tái sử dụng bản nháp đã chứng minh tương đương, chọn toàn bộ ảnh đủ điều kiện, đối chiếu lớp phủ, duyệt theo lô có kiểm tra nguồn và revision, và xác nhận rồi chuyển ảnh trong hàng đợi trực quan.

**VERIFIED** — Kiểm kê 95 ảnh, đối chiếu 45 bản nháp cũ, phân tích lại 41 bản ghi nguồn trực quan (40 còn chờ), và bảo toàn 85 revision.

**TESTED** — Targeted regression đạt 31 ca, 4 ca trình duyệt được chạy riêng, exit 0. Edge đạt cả 4 ca, exit 0. Một lượt AppTest riêng xác nhận giảm tập ảnh sẽ vô hiệu hóa xác nhận cũ và ảnh đã quyết định không còn trong nút chọn tất cả. Full regression Windows đạt 1.272 ca, 12 skip, 83 subtest đạt và exit 0. SHA-256 của cả bốn tệp source/test khớp trước/sau lượt full và khớp bản bàn giao. Lỗi camera PAUSED/CONNECTED không tái hiện.

**HUMAN_APPROVAL_PENDING** — Chủ dự án cần duyệt 53 đề xuất và xử lý 40 ảnh trực quan trong Studio. Nhóm 95 vẫn đang chờ nghiệm thu.

Xem `TEST_RECEIPT.json` cho kết quả từng lượt kiểm thử, `HUMAN_REVIEW_REQUIRED.csv` cho danh sách trực quan và `QUICKSTART_VI.md` cho các bước thao tác.
