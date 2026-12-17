# Việc reviewer và chủ dự án cần làm

## Âm tính

- **VN_NEG_44** và **VN_NEG_45** cần bổ sung interval khớp với quyết định đã lưu. Hai draft đã có metadata bối cảnh và xác nhận xem. Dùng đúng frame/PTS nguồn và submit bằng tài khoản owner sau khi kiểm tra.
- **VN_NEG_47** và **VN_NEG_49** đã submit UNCERTAIN. Chuyển cho reviewer độc lập qua hàng đợi mù, không yêu cầu owner mở lại phiên đã khóa.
- **VN_NEG_03, VN_NEG_42, VN_NEG_43, VN_NEG_46, VN_NEG_47, VN_NEG_49, VN_NEG_50, VN_NEG_51, VN_NEG_52, VN_NEG_53** cần một reviewer thứ hai độc lập trong cohort hiện hành. **VN_NEG_01** đã submit và ở hàng đợi xem xét amendment. Duyệt membership riêng trước khi tính interval vào cohort chính thức. [Hàng đợi reviewer 2](07_REVIEWER_2_QUEUE.csv)
- **VN_NEG_48** giữ technical HOLD vì nguồn hiện hành có receipt DECODE_ERROR. **VN_NEG_04** thuộc Test và chỉ dùng cho audit mô tả lỗi.
- Với các positive **POS_07, POS_08, POS_17, POS_18**, đối chiếu lại bằng chứng đang có và cung cấp các interval/receipt độc lập còn thiếu theo SOP. Gate mới chạy vẫn ghi nhận 0/5 agreement.

## Error Catalog

- 22 ca handoff đã submit được giữ để reviewer thứ hai đánh giá. Bàn giao từ nguồn/frame/PTS và prediction gốc, tránh gửi decision/notes của reviewer đầu.
- Duyệt độc lập các mapping trong hàng đợi 38 ca HOLD trước khi đưa vào ledger có phiên bản. **ERR_044** vẫn là draft revision 3 và cần owner rà đúng ngữ cảnh đã hiệu chỉnh từ `42,000 s` sang `42,040 s` sau khi ledger được duyệt. **ERR_009** và 36 ca HOLD khác chưa có draft đang mở. [Hồ sơ PTS](10_PTS_RECONCILIATION_RESULTS.csv)
- Chỉ xử lý ca mâu thuẫn sau khi cả hai reviewer submit. Chuyển adjudication theo quy trình người có thẩm quyền; submissions hiện tại vẫn là provisional.
- Xem [hàng đợi ứng viên bổ sung](16_ADDITIONAL_REVIEW_QUEUE.csv) và phê duyệt nguồn/case provenance trước khi đưa vào Catalog nghiên cứu.

## Bàn giao kỹ thuật

- Duyệt phạm vi [commit V5](26_COMMIT_PROPOSAL.md) để xuất bản. Hai backup SQLite và dữ liệu owner-specific ở kho cục bộ riêng.
- Sau khi có đủ chữ ký, source/split provenance và signed interval ledger, chạy lại Gate. Giai đoạn đo chính thức chỉ thực hiện khi Gate cấp eligibility.
