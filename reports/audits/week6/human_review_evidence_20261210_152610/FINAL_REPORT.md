# FireWatch Week 6 · Human Review Evidence Pack

Run \`20261210_152610\` · nhánh \`fix/week6-eof-auditor-closure-20261208\` · commit \`ae30901aee51a49804f4d4c9a61a4af4266a89c4\`

**Scientific Gate \`BLOCKED\` và \`phase_3_eligible=false\`. Human approval \`HUMAN_APPROVAL_REQUIRED\`.**

## Video forensic

- 332 đường dẫn trong inventory, gồm 322 đọc và băm được, 217 SHA khác nhau và 10 đường dẫn không đọc được. Có receipt probe/decode cho 217 SHA, dùng lại receipt cho các alias byte giống nhau.
- Theo đường dẫn, FFprobe đọc được metadata có video stream ở 322 dòng. Decode \`NORMAL_EOF\` 129, \`UNKNOWN_EOF\` 189, \`DECODE_ERROR\` 4, \`BLOCKED\` 10. Có 0 đường dẫn mang diagnostic truncation rõ ràng; chỉ số này có thể trùng nhóm decode error. \`video_decode_audit.csv\` ghi lý do từng dòng.
- \`NORMAL_EOF\` yêu cầu FFmpeg strict exit 0, số frame khớp khai báo, PTS tăng, contiguous index, timebase đúng, start PTS và duration ticks khớp. Lỗi hoặc thiếu đối chiếu được giữ nguyên. Phân loại sử dụng stream video đầu tiên và không đọc nội dung để kết luận âm tính.
- Cohort Gate 13 video, kết quả kỹ thuật mới DECODE_ERROR 1, NORMAL_EOF 1, UNKNOWN_EOF 11. Tổng exposure kỹ thuật 35.100000 giây, admissible 0.000000/18000 giây. Gate lưu 0/13 verified. Danh mục negative rộng hơn có 113 đường dẫn khai báo và 17111.512451 giây kỹ thuật khử trùng SHA. Số này chỉ dùng để lập danh mục, chưa được Gate chấp nhận.

## Hồ sơ người duyệt

- 60 ca. Readiness nguồn giữ 46 READY và 14 HOLD. Có 46 ảnh mới, 4 contact sheet và 14 ca chưa có ảnh trích xuất ở lượt này. HOLD cần hòa giải liên kết ảnh với native PTS. Lý do từng ca nằm ở \`human_review_missing_fields.csv\`.
- Nhãn, split, các mốc review và phê duyệt giữ theo manifest gốc. Chưa có human approval trong catalog này. Hai reviewer phải xem video nguồn và ghi phán quyết độc lập, sau đó điều phối viên xử lý bất đồng.
- VAL_POS_07_FIRE · NEEDS_HUMAN_INVESTIGATION, overrun 6.400000000 giây.
- VAL_POS_08_FIRE · NEEDS_HUMAN_INVESTIGATION, overrun 15.093911111 giây.
- VAL_POS_08_SMOKE · NEEDS_HUMAN_INVESTIGATION, overrun 15.093911111 giây.

Cần export annotation gốc cùng SHA media tại thời điểm gán nhãn, lịch sử trim/retime và chuyển đổi để xem xét ba offset. Cần xác nhận nội dung và đầy đủ chữ ký trước khi ghi exposure admissible.

## Đường dẫn bị chặn

- \`datasets/negative_videos/VN_POS_51.mp4\` · FileNotFoundError.
- \`datasets/test_videos/neg/testneg01.807.avi\` · FileNotFoundError.
- \`datasets/test_videos/neg/testneg02.808.avi\` · FileNotFoundError.
- \`datasets/test_videos/neg/testneg03.809.avi\` · FileNotFoundError.
- \`datasets/test_videos/neg/testneg04.810.avi\` · FileNotFoundError.
- \`datasets/test_videos/neg/testneg05.811.avi\` · FileNotFoundError.
- \`datasets/test_videos/neg/testneg06.812.avi\` · FileNotFoundError.
- \`datasets/test_videos/neg/testneg07.813.avi\` · FileNotFoundError.
- \`datasets/test_videos/neg/testneg08.814.avi\` · FileNotFoundError.
- \`datasets/test_videos/neg/testneg09.815.avi\` · FileNotFoundError.

\`evidence_index.json\` liên kết SHA của từng artifact tới nguồn và command. \`SHA256SUMS.txt\` kiểm tra cả index, ảnh và receipts. Gate được đọc từ artifact nguồn đã băm; lượt này lập gói review.
