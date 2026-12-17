# FireWatch Week 6 · Xác minh human review sau V5.1

**Kết luận.** `VN_NEG_44` và `VN_NEG_45` đều có `SUBMITTED` revision 14. Các nhãn và cả ba interval khớp nội dung reviewer báo, với điểm đầu và cuối đều khớp native PTS tại frame tương ứng. Đây là xác minh dữ liệu đã lưu và vị trí interval trên nguồn. Việc nghiệm thu nội dung annotation còn chờ reviewer thứ hai.

Nhánh `week6/technical-closure-20261208`, mã nguồn đã đọc tại `b89a4ac93e36d99b91d96a42746641d7c8d07f43`.

| Video | Semantic | Interval theo thời gian Studio (s) | Ordinal gốc | Native PTS ticks |
|---|---|---|---|---|
| VN_NEG_44 | CONTAINS_FIRE | FIRE 143.960–151.960 | 3599–3799 | 1843200–1945600 |
| VN_NEG_44 | CONTAINS_FIRE | SMOKE 173.520–236.960 | 4338–5924 | 2221568–3033600 |
| VN_NEG_45 | CONTAINS_SMOKE | SMOKE 36.000–45.960 | 900–1149 | 461312–588800 |

Cả hai nguồn dùng time base `1/12800` và native PTS đầu `512`. Thời gian Studio tính từ frame đầu. Timeline ffprobe xác nhận lần lượt 8.050 frame / 322,00 s và 4.695 frame / 187,80 s. Source SHA-256 được kiểm tra trước/sau probe và khớp catalog, payload nguồn lẫn từng event.

- **VN_NEG_44:** `submitted_at=2026-12-17T09:07:29.363556Z`. Evidence `FULL_VIDEO_REVIEW_VN_NEG_44`. Post-V5 r6 vẫn có audit digest. Có các lượt lưu draft r7–r13 và `SUBMIT_REVIEW` r14.
- **VN_NEG_45:** `submitted_at=2026-12-17T09:11:43.225638Z`. Evidence `FULL_VIDEO_REVIEW_VN_NEG_45`. Post-V5 r10 vẫn có audit digest. Có các lượt lưu draft r11–r13 và `SUBMIT_REVIEW` r14.

Cả hai review thuộc slot `annotator_01`. Đã đối chiếu ID owner với registry và actor của từng receipt submit, cùng SHA-256 payload. Hai attestation xem toàn bộ video và đánh giá độc lập đều `true`. Giữ ID tài khoản chi tiết trong cơ sở dữ liệu riêng. [Receipt từng review](TARGET_REVIEW_RECEIPTS.json)

## Bảo toàn dữ liệu

SQLite được mở bằng `mode=ro`, `query_only=ON` và `immutable=1` khi không có WAL/SHM/journal. Bytes ổn định trong lần đọc và `integrity_check` trả `ok`. Đối chiếu SHA backup V5, đủ 19 phiên GT. Nội dung **11 bản submit cũ, 120 bản ghi audit đã kiểm tra và 64 revision M0** khớp. Hai thay đổi trên giữ cùng review head và owner. [Receipt bảo toàn](REVIEW_PRESERVATION_RECEIPT.json)

## Hàng đợi và Scientific Gate

Có 15 video âm tính với review head, gồm **13 SUBMITTED, 2 DRAFT, 0 cặp người review độc lập đã submit, 0 consensus/adjudication**. Hàng đợi blind có 13 video, 12 trong cohort và `VN_NEG_01` thuộc đề xuất amendment. Chỉ chia sẻ CSV blind cho reviewer thứ hai. [Hàng đợi blind](REVIEWER_2_QUEUE_BLIND.csv)

Hai bản submit mới có semantic hazard. Không có consensus hay signed intervals đủ điều kiện để tính chúng vào exposure. Validator chạy riêng trên các đầu vào Gate hiện hành, exit `0`. Kết quả **BLOCKED**, `phase_3_eligible=false`, **0/18.000 giây** exposure hợp lệ, FAR `null`; 0/5 positive agreement, 0/13 negative verified. Đầu vào Gate khớp lần audit trước và không đổi qua lần chạy. [Gate receipt](SCIENTIFIC_GATE_RECEIPT.json) · [Blocker và đề xuất V6](REMAINING_BLOCKERS.md)
