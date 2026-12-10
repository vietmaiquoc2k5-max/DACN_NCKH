# Kế hoạch gửi 60 ca cho hai reviewer

Run \`20261210_150030\` · commit \`5b81e5e244073f3498a61597c026334592a005cf\`


1. Dùng \`human_review_missing_fields.csv\` để chia 46 ca \`READY_FOR_HUMAN_REVIEW\` và 14 ca \`HOLD_FRAME_MAPPING\`. Điều phối viên xử lý từng HOLD bằng video theo SHA, ảnh chứng cứ, frame index và native PTS. Ghi chứng cứ ràng buộc và lý do phân xử.
2. Với mỗi ca được phép gửi, tạo một hồ sơ chung cho hai reviewer gồm ID, nguồn video SHA-256, ảnh frame SHA-256, frame index, native PTS, ngữ cảnh và phiên bản SOP. Ghim SHA của hồ sơ, chuyển riêng cùng một bản cho mỗi người và lưu biên nhận. Ẩn dự đoán và kết quả của reviewer còn lại theo hướng dẫn gốc.
3. Mỗi reviewer ghi phán quyết độc lập, xác nhận đã xem đủ ngữ cảnh, ID, giờ UTC, SHA hồ sơ và ký theo trust policy được duyệt. Với bất đồng, người phân xử giữ liên kết tới cả hai phiếu gốc và ghi lý do. Trạng thái hiện tại của 60 ca vẫn \`PENDING\` hoặc \`HOLD\`.
4. Với năm positive, giữ nguyên nhãn và mốc lưu trữ. Ba ca POS_07/POS_08 cần export annotation gốc gắn đúng phiên bản video, định nghĩa trim/offset và chuyển đổi timebase được duyệt. Hai ca còn lại cần phán quyết độc lập trên frame nguồn.
5. Với negative, loại VN_NEG_48 khỏi exposure, điều tra 11 trạng thái \`UNKNOWN_EOF\`, lấy biên bản xem đủ video cho nguồn kỹ thuật đã đạt. Exposure chỉ được ghi sau khi Gate xác nhận cả kỹ thuật và nội dung.

Nguồn chung là \`final_closure_20261210_144000/HUMAN_REVIEW_GUIDE.md\` và các bảng được ghim tại \`prior_input_sha_verification.json\`. Hai phiếu V6 có cùng 60 ID, đường dẫn nguồn, video SHA và timestamp. Hai phiếu dùng chung schema và còn trống. Chưa có xác nhận hai reviewer đã nhận cùng frame, SHA hồ sơ và phiên bản SOP. Phiếu V6 thiếu trường định danh ảnh frame và SHA của hồ sơ. Lần giao chính thức cần ghi cả hai.
