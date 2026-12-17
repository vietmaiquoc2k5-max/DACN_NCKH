# FireWatch Week 6 · Đối soát human review sau V5

Nhánh `week6/technical-closure-20261208` tại `08cb34cec09d40c07e3103f6bbca1487f0052252`. Dữ liệu Studio được đọc qua SQLite `mode=ro`, `query_only=ON` và `immutable=1` sau khi xác nhận không có WAL hoặc journal. File và trạng thái sidecar ổn định trong lần đọc.

| Video | V5 → hiện tại | Semantic đã lưu | Interval trong payload | Nguồn đã xác minh |
|---|---|---|---|---|
| VN_NEG_44 | DRAFT r6 → DRAFT r6 | CONTAINS_FIRE | 0. Thiếu FIRE và SMOKE. | 322,00 s, 8.050 frame, 25 FPS |
| VN_NEG_45 | DRAFT r9 → DRAFT r10 | CONTAINS_SMOKE | 0. Chưa thấy SMOKE khoảng 36–46 s. | 187,80 s, 4.695 frame, 25 FPS |

Cả hai revision do slot `annotator_01` lưu, có xác nhận xem toàn bộ nguồn và xác nhận đánh giá độc lập. `SAVE_DRAFT` theo từng revision khớp SHA-256 payload. Evidence reference tương ứng là `FULL_VIDEO_REVIEW_VN_NEG_44` và `FULL_VIDEO_REVIEW_VN_NEG_45`. VN_NEG_45 tăng revision nhưng không đổi payload so với bản r9 trong backup. Cả hai review thiếu `SUBMIT_REVIEW` tại head và chưa sinh `submitted_at`.

SHA-256 nguồn hiện hành khớp catalog và payload source. ffprobe đọc trực tiếp timeline của cả hai nguồn, native time base `1/12800`, native PTS đầu `512`, tương ứng `0,04 s`. Studio ghi timestamp theo thời gian đã trôi từ frame đầu. Do payload chưa có interval, chưa có onset/offset để xác minh theo PTS hoặc đối chiếu với quan sát của reviewer. [Receipt từng video](TARGET_REVIEW_RECEIPTS.json)

## Bảo toàn và kế toán

Đối chiếu backup V5 đã pin SHA-256. Đủ 19 phiên GT, không mất phiên nào. Tất cả 11 phiên đã submit ở V5 và 120 audit rows đã đối chiếu đều giữ nguyên nội dung. M0 giữ đủ 64 revision, khớp backup. Studio cập nhật draft dưới cùng review ID và giữ digest các bản lưu trong audit. Backup V5 vẫn giữ đầy đủ payload cũ.

Trong 15 video âm tính có review head, có **4 DRAFT**, **11 SUBMITTED**, **0 cặp reviewer độc lập đã submit**, **0 consensus được phê duyệt**, **0 adjudication**. Có **11 video chờ reviewer 2** gồm 10 trong cohort và VN_NEG_01 thuộc phạm vi đề xuất amendment. Chỉ chia sẻ CSV hàng đợi cho reviewer độc lập; receipt theo video này dành cho owner/auditor. [Hàng đợi blind](REVIEWER_2_QUEUE_BLIND.csv)

Chạy mới riêng validator Gate với đầu vào khớp V5 và thư mục output tạm. Validator exit 0, Gate **BLOCKED**, `phase_3_eligible=false`, 0/5 positive agreement và 0/13 negative verified. Snapshot Studio không có consensus âm tính hay adjudication để tạo exposure mới. Exposure admissible **0/18.000 giây**, FAR `null`. [Gate receipt](SCIENTIFIC_GATE_RECEIPT.json)

## Hành động tiếp theo

- Mở draft VN_NEG_44 và thêm riêng FIRE, SMOKE theo các frame thực sự quan sát được. Dùng Mark Start → Mark End → Add Event cho từng interval.
- Mở draft VN_NEG_45 và thêm SMOKE khoảng 36–46 s sau khi xác nhận đúng frame đầu/cuối trên nguồn. Kiểm tra interval xuất hiện trong danh sách, rồi lưu hoặc submit bằng chính tài khoản owner.
- Sau khi hai video đã submit, cập nhật hàng đợi blind. Việc đồng thuận và phê duyệt exposure theo protocol vẫn chờ reviewer thứ hai và bằng chứng ký hợp lệ.
