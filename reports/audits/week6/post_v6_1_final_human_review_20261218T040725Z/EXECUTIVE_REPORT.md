# FireWatch Week 6 · Xác minh kết quả human review sau V6.1

Nhánh `week6/technical-closure-20261208`. GitHub và local HEAD lúc kiểm tra cùng SHA `2b8a650f235b835fd72087611acb54126bb11bc9`. Đã đọc các gói V6, post-V6 và V6.1/V6.1.1 đã commit. Đối chiếu 25 checksum source/evidence của hotfix.

- **14/14 video có hồ sơ SUBMITTED đã khóa**, gồm 13 head SUBMITTED và một bản khóa lịch sử cho VN_NEG_46. Head hiện tại của VN_NEG_46 là DRAFT Revision 0, được tạo từ thao tác mở lượt B mới. 14/14 hồ sơ khóa khớp SHA-256 nguồn và audit hash theo owner/revision.
- **VN_NEG_45** SUBMITTED Revision 2, quyết định CONTAINS_SMOKE. SMOKE 35.320–49.960 s, frame 883–1249. **VN_NEG_49** SUBMITTED Revision 2, quyết định UNCERTAIN. Interval UNCERTAIN 12.000–24.960 s, frame 300–624. Xem audit UTC, hash và PTS trong CSV.
- **VN_NEG_47** có hai interval SMOKE 50–62 s và 447–470 s; đối chiếu bản cũ và PTS ghi trong biên bản. Hồ sơ hiện có chưa đủ để kết luận có đoạn nào khác bị bỏ sót. **VN_NEG_50** có ba mốc onset 6.960, 19.960 và 117.960 s; cần người xem xác nhận frame biểu thị bắt đầu khói. Kiểm tra PTS xác minh frame đã lưu, còn nội dung cảnh cần con người xác nhận.
- **Kiểm định chéo:** 3 đồng thuận quan sát (VN_NEG_01, VN_NEG_03, VN_NEG_51), 10 bất đồng trên các bản đã khóa, 1 thiếu cặp (VN_NEG_21). Trong các bất đồng có 1 hồ sơ lịch sử. Có 0 cặp đạt hợp đồng lượt độc lập A/B và 0 quyết định phân xử.
- **Cohort:** 12/14 video thuộc cohort chuẩn. Ngoài cohort: VN_NEG_01, VN_NEG_21. VN_NEG_48 thuộc cohort chuẩn và nằm ngoài 14 video kiểm toán lần này. Hai head DRAFT hiện tại của Reviewer 2 gồm VN_NEG_20 ngoài nhóm 14 và VN_NEG_46 trong nhóm 14.
- **Exposure:** 3976.613333 s từ các cặp âm tính đồng thuận sơ bộ, trong đó 102.580000 s thuộc cohort. Scientifically admissible **0/18.000 s**, còn thiếu 18000 s. FAR chưa xác định.
- **Bảo toàn:** 25/25 hồ sơ khóa và 208/208 audit rows của bàn giao hotfix vẫn khớp. M0 giữ 64/64 revisions. Đọc qua snapshot nhất quán.
- **Gate** chạy mới exit 0, verdict **BLOCKED**, `phase_3_eligible=false`. Positive 0/5, negative 0/13. Hai input theo Git blobs và ba input local khớp hash receipt V6. Báo cáo Gate dùng input đã pin nên vẫn ghi hồ sơ trong cohort là PENDING_HUMAN_REVIEW và kỹ thuật ở trạng thái đầu vào FAIL_TRUNCATED_STREAM hoặc PROBE_OK_EOF_UNVERIFIED. Snapshot SQLite chưa được nạp vào Gate. Phase 3 chưa chạy.

Kết luận khoa học **BLOCKED**. Bằng chứng chuẩn bị cho chủ dự án hoặc adjudicator có quyền truy cập.
