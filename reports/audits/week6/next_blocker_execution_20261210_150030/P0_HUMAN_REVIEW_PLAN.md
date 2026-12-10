# P0 · Human review

Run \`20261210_150030\` · commit \`5b81e5e244073f3498a61597c026334592a005cf\`


**BLOCKED.** Đã kiểm 60 ID duy nhất, SHA nguồn và ảnh, 46 ca sẵn hồ sơ và 14 ca cần xử lý mapping. Có 0/60 ca được người duyệt xác minh. Các trường còn thiếu được ghi cho từng ca trong \`human_review_missing_fields.csv\`. Dùng quy trình giao hồ sơ tại \`human_review_execution_plan.md\`.

- **Positive.** \`positive_timestamp_investigation.csv\` liên kết dòng GT, SHA video và receipt. FFprobe exit 0 cho hai video vật lý. PTS đầu/cuối cộng duration frame cuối cho 73,880000 giây ở POS_07 (timebase 1/12800) và 10,706088889 giây ở POS_08 (1/90000). Offset FIRE 80,28 vượt 6,40 giây ở POS_07. Hai offset FIRE/SMOKE 25,80 vượt 15,093911111 giây ở POS_08. JSONL hiện tại ghi annotation sơ bộ trên một người. Export annotation gốc theo media và đổi timebase chưa có. Hai ca POS_17/POS_18 có mốc PTS lưu trữ, chờ independent review.
- **Negative.** \`negative_eof_reconciliation.csv\` ghép 13 receipt strict FFmpeg/ffprobe của run \`20261210_133912\` với SHA nguồn hiện tại và verdict của Gate mới. VN_NEG_03 là \`NORMAL_EOF\`, 11 \`UNKNOWN_EOF\`, VN_NEG_48 \`DECODE_ERROR\`. Gate vẫn ghi VN_NEG_03 \`PASS_OPENCV_PROBE_UNVERIFIED_EOF\`. 35,1 giây chỉ là thời lượng kỹ thuật của strict receipt. 0/13 được Gate xác minh, 0 giây admissible.
- **Kiểm toán.** Gate và hai lệnh FFprobe có exit 0 và SHA stdout trong \`command_receipts.json\`. \`evidence_index.json\` ghi SHA của nguồn. Giá trị annotation, nhãn và review verdict được giữ theo hồ sơ gốc.
